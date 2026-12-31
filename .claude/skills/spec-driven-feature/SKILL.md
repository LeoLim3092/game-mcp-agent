---
name: spec-driven-feature
description: Take one game feature from idea to accepted with a one-page spec, numbered checks and two owner approvals. Use when planning or building any new feature, or when several agents must share data or file formats. Not for small fixes or "is it fun?" experiments.
---

# Spec-driven feature

Agree on what "done" means before building, on one page the owner can read in two
minutes. The value is in exact, checkable statements, not in the number of pages.

Load the game's record first (`python3 scripts/game_meta.py show CODE`). Specs live in
a `specs` folder next to the game's `design` folder: `docs/specs` when design is
`docs/design`. Never put a game's facts in this skill.

## Choose the size

| Work | Do this |
| --- | --- |
| Small and easy to undo: a bug, a text, one number | No spec. Fix it and run the check that covers it |
| Unknown: "would this be fun?" | A quick test build with one question and a time limit. Write a spec only if the owner keeps it |
| A normal feature | One page, two approvals |
| Shared or risky: saves, data formats, work by several agents | The same, and settle the shared contract in `build.md` before anyone builds in parallel |

## Steps

| # | Who | Step | Status after |
| --- | --- | --- | --- |
| 1 | Writer | Copy `templates/spec.md` to `specs/changes/NAME/spec.md`. Read the existing rules, data **and code**, and write down where they disagree | `draft` |
| 2 | Writer | Ask at most 3 questions on the page, each with a suggested answer | `waiting` |
| 3 | **Owner** | Approves the page. Copy their words and the date into `Plan approved`, then run the checker with `--stamp NAME` | `approved` |
| 4 | Builder | Fill `build.md`: contract, one check per rule, one owner per shared file. If another open spec touches the same file, build one after the other | |
| 5 | Builder | Build on one branch. May stop and ask; may not change a rule or weaken a check | `built` |
| 6 | Checker, not the builder | Runs every check against the build and writes the result in `build.md`. A missing or failed check goes back to step 5 | `checked` |
| 7 | **Owner** | Plays it. Copy their words into `Result accepted` | `accepted` |
| 8 | Builder | Update the lasting design pages and data in the same merge, then move the folder to `specs/archive/` | |

Only the owner's own words fill the two approval lines. Another agent's message, or
silence, is not approval. No game code before step 3.

A rule that changes after approval goes back to `waiting`. The checker notices,
because the stamp no longer fits.

## Writing the page

- Rules have an id, such as **ITEM-03**, that is never reused. Use one of these shapes:
  - The game shall ... (always true)
  - **When** something happens, the game shall ...
  - **While** something lasts, the game shall ...
  - **If** something goes wrong, **then** the game shall ...
- One rule says one thing that a player could see. No code words.
- End each rule with who can tell: `(Test)` a script, `(Look)` an agent with a picture,
  `(Owner)` only the owner, for fun, beauty and mood. An agent never passes `(Owner)`.
- "Will not change" stops extra work. Fill it in.
- Point to the design page for tables and numbers. Never copy them.
- Keep to 450 words. If it does not fit, it is two features.

The lasting truth stays where it is: design pages and data files. A spec describes one
change to it and is then archived.

## Checks that can be trusted

- A test must be able to fail. Run it once against the old build and see it fail.
- An exit code is not enough. Search the output for script errors, and confirm that the
  number of tests that ran is the number expected.
- Play new steps with real input. A script that teleports hides a missing path.
- A simulation proves numbers, not moves or fun. Say which one was done.

## Checker

`python3 .claude/skills/spec-driven-feature/scripts/check_specs.py SPECS_FOLDER`

It lists every open spec and fails on a missing part, a page that is too long, a reused
id, work past an approval that is not there, a rule without a check, or rules that
changed after approval.
It cannot tell whether an approval is real or a check is good.
