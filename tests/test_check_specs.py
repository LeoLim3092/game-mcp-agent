import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / ".claude/skills/spec-driven-feature"
spec = importlib.util.spec_from_file_location(
    "check_specs", SKILL / "scripts/check_specs.py"
)
check_specs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_specs)

PAGE = """# Chests

Status: waiting
Plan approved: no
Result accepted: no

## Why

Players find things.

## Rules

- **CHEST-01** When a player opens a chest, the game shall
  drop one item. (Test)
- **CHEST-02** The chest shall look worth opening. (Owner)

## Will not change

- The bag.

## Questions

1. How many? **Suggested:** one.
"""
BUILD = """# Build notes

Builder: agent a
Checker: agent b

## Checks

| Rule | How it is checked | Result |
| --- | --- | --- |
| CHEST-01 | open 100 chests | pass, 100 items |
| CHEST-02 | the owner plays | not run |
"""
APPROVED = 'Plan approved: 2030-01-02, "yes, build it"'


class CheckSpecsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "changes" / "chests"
        self.folder.mkdir(parents=True)

    def run_on(self, page, build=None, *args):
        (self.folder / "spec.md").write_text(page, encoding="utf-8")
        if build:
            (self.folder / "build.md").write_text(build, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_specs.main([str(self.root), *args])
        return code, out.getvalue()

    def approved(self, status):
        page = PAGE.replace("Plan approved: no", APPROVED)
        self.run_on(page, None, "--stamp", "chests")
        text = (self.folder / "spec.md").read_text(encoding="utf-8")
        return text.replace("Status: waiting", f"Status: {status}")

    def fails(self, words, page, build=None):
        code, out = self.run_on(page, build)
        self.assertEqual(code, 1, out)
        self.assertIn(words, out)

    def test_waiting_page_is_fine(self):
        code, out = self.run_on(PAGE)
        self.assertEqual(code, 0, out)
        self.assertIn("chests: waiting, 2 rules", out)

    def test_page_problems(self):
        self.fails("part 'Why'", PAGE.replace("Players find things.\n", ""))
        self.fails("must end with", PAGE.replace(" (Owner)", ""))
        self.fails("shall do", PAGE.replace("shall look", "looks"))
        self.fails("suggested answer", PAGE.replace("**Suggested:** one.", ""))
        self.fails("more than 450", PAGE.replace("The bag.", "bag " * 450))
        self.fails("used twice", PAGE.replace("CHEST-02", "CHEST-01"))

    def test_nothing_is_built_without_the_owner(self):
        self.fails("owner's words", PAGE.replace("waiting", "approved"))
        with self.assertRaises(SystemExit):
            self.run_on(PAGE, None, "--stamp", "chests")

    def test_rules_cannot_change_after_approval(self):
        page = self.approved("approved")
        self.assertEqual(self.run_on(page)[0], 0)
        self.fails("changed after approval", page.replace("one item", "two items"))

    def test_built_needs_a_check_for_every_rule(self):
        page = self.approved("built")
        self.fails("no build.md", page)
        self.fails("CHEST-02 has no check", page, BUILD.replace("| CHEST-02", "| X"))

    def test_checked_needs_another_agent_and_passes(self):
        page = self.approved("checked")
        self.assertEqual(self.run_on(page, BUILD)[0], 0)
        self.fails("its own builder", page, BUILD.replace("agent b", "agent a"))
        self.fails("CHEST-01 has not passed", page, BUILD.replace("pass,", "fail,"))

    def test_only_the_owner_accepts(self):
        page = self.approved("accepted")
        build = BUILD.replace("not run", "pass")
        self.fails("accepted without", page, build)
        done = page.replace("accepted: no", 'accepted: 2030-01-09, "feels good"')
        self.assertEqual(self.run_on(done, build)[0], 0)

    def test_template_has_every_part(self):
        page = (SKILL / "templates/spec.md").read_text(encoding="utf-8")
        self.assertEqual(self.run_on(page)[0], 0)


if __name__ == "__main__":
    unittest.main()
