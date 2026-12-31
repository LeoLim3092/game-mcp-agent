#!/usr/bin/env python3
"""Check a game's feature specs, and list the open ones.

check_specs.py SPECS_FOLDER                exit 1 on a problem
check_specs.py SPECS_FOLDER --stamp NAME   after the owner approved: fix the rules
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

STATUSES = ("draft", "waiting", "approved", "built", "checked", "accepted")
PARTS = ("Why", "Rules", "Will not change", "Questions")
MAX_WORDS = 450
MAX_QUESTIONS = 3
RULE = re.compile(r"^- \*\*([A-Z]+-\d{2})\*\* (.+)$")
APPROVAL = re.compile(r'\d{4}-\d{2}-\d{2}.*".+"')


def fields(text: str) -> dict[str, str]:
    head = text.split("\n## ", 1)[0]
    return dict(re.findall(r"^([A-Z][\w ]+): *(.*)$", head, re.MULTILINE))


def parts(text: str) -> dict[str, str]:
    found = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
    return {
        name.strip(): body.strip()
        for name, body in zip(found[1::2], found[2::2], strict=True)
    }


def rules(body: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Each rule as (id, text), and the lines that are not rules."""
    good, bad = [], []
    for line in re.sub(r"\n +", " ", body).splitlines():
        if match := RULE.match(line):
            good.append((match[1], match[2]))
        elif line.strip():
            bad.append(line)
    return good, bad


def stamp(text: str) -> str:
    """Covers what the owner approved: the rules and what will not change."""
    page = parts(text)
    agreed = page.get("Rules", "") + "\n" + page.get("Will not change", "")
    return hashlib.sha256(" ".join(agreed.split()).encode()).hexdigest()[:8]


def rows(build: str) -> dict[str, str]:
    """Rule id to result, from the table of checks."""
    out = {}
    for line in parts(build).get("Checks", "").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 3 and re.fullmatch(r"[A-Z]+-\d{2}", cells[0]) and cells[1]:
            out[cells[0]] = cells[2].lower()
    return out


def check(folder: Path) -> list[str]:
    path = folder / "spec.md"
    if not path.is_file():
        return ["has no spec.md"]
    text = path.read_text(encoding="utf-8")
    head, page, problems = fields(text), parts(text), []
    status = head.get("Status", "")
    if status not in STATUSES:
        return [f"status '{status}' must be one of {', '.join(STATUSES)}"]
    step = STATUSES.index(status)

    problems += [f"part '{name}' is missing" for name in PARTS if not page.get(name)]
    if (words := len(text.split())) > MAX_WORDS:
        problems.append(f"has {words} words, more than {MAX_WORDS}")
    found, bad = rules(page.get("Rules", ""))
    problems += [f"not a rule with an id: {line[:60]}" for line in bad]
    if not found:
        problems.append("has no rules")
    for rule, said in found:
        if " shall " not in said:
            problems.append(f"{rule} does not say what the game shall do")
        if not re.search(r"\((Test|Look|Owner)\)$", said):
            problems.append(f"{rule} must end with (Test), (Look) or (Owner)")
    questions = re.findall(
        r"^\d+\. .+(?:\n +.+)*", page.get("Questions", ""), re.MULTILINE
    )
    if len(questions) > MAX_QUESTIONS:
        problems.append(f"asks {len(questions)} questions, more than {MAX_QUESTIONS}")
    problems += [
        f"question {number} has no suggested answer"
        for number, question in enumerate(questions, 1)
        if "**Suggested:**" not in question
    ]

    if step >= STATUSES.index("approved"):
        if not APPROVAL.search(head.get("Plan approved", "")):
            problems.append(f"is {status} without the owner's words and date")
        if head.get("Stamp") != stamp(text):
            problems.append("rules changed after approval, or were never stamped")
    if status == "accepted" and not APPROVAL.search(head.get("Result accepted", "")):
        problems.append("is accepted without the owner's words and date")

    if step >= STATUSES.index("built"):
        problems += check_build(folder / "build.md", found, step)
    return problems


def check_build(path: Path, found: list[tuple[str, str]], step: int) -> list[str]:
    if not path.is_file():
        return ["is built but has no build.md"]
    build = path.read_text(encoding="utf-8")
    results, problems = rows(build), []
    problems += [
        f"{rule} has no check in build.md" for rule, _ in found if rule not in results
    ]
    if step < STATUSES.index("checked"):
        return problems
    names = dict(re.findall(r"(Builder|Checker): *(.+)", build))
    builder, checker = names.get("Builder", ""), names.get("Checker", "")
    if "nobody" in builder + checker or not builder or not checker:
        problems.append("needs a builder and a checker")
    elif builder == checker:
        problems.append("was checked by its own builder")
    for rule, said in found:
        waits = said.endswith("(Owner)") and step < STATUSES.index("accepted")
        if rule in results and not waits and not results[rule].startswith("pass"):
            problems.append(f"{rule} has not passed")
    return problems


def put_stamp(folder: Path) -> str:
    path = folder / "spec.md"
    text = path.read_text(encoding="utf-8")
    if not APPROVAL.search(fields(text).get("Plan approved", "")):
        raise SystemExit(
            "Write the owner's words and the date in 'Plan approved' first."
        )
    text = re.sub(r"^Stamp: .*\n", "", text, flags=re.MULTILINE)
    mark = stamp(text)
    text = re.sub(
        r"^(Plan approved: .*\n)", rf"\g<1>Stamp: {mark}\n", text, flags=re.MULTILINE
    )
    path.write_text(text, encoding="utf-8")
    return mark


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--stamp", metavar="NAME")
    args = parser.parse_args(argv)
    changes = args.folder / "changes"
    if not changes.is_dir():
        print(f"{changes} is not a folder")
        return 1
    if args.stamp:
        print(f"{args.stamp}: stamped {put_stamp(changes / args.stamp)}")

    failed, owner = False, {}
    for folder in sorted(path for path in changes.iterdir() if path.is_dir()):
        problems = check(folder)
        path = folder / "spec.md"
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        for prefix in {
            rule.split("-")[0] for rule, _ in rules(parts(text).get("Rules", ""))[0]
        }:
            if prefix in owner:
                problems.append(f"uses the ids {prefix} of {owner[prefix]}")
            owner[prefix] = folder.name
        ids = [rule for rule, _ in rules(parts(text).get("Rules", ""))[0]]
        problems += [
            f"{rule} is used twice"
            for rule in sorted({r for r in ids if ids.count(r) > 1})
        ]
        print(f"{folder.name}: {fields(text).get('Status', '?')}, {len(ids)} rules")
        for problem in problems:
            failed = True
            print(f"  PROBLEM {problem}")
    print("Problems found" if failed else "All specs are in order")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
