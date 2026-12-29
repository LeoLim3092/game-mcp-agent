# Game records

One JSON file per game, named after the game's project code name. Each record
says where the game's own folder is and lists its art direction, protocols,
proposals, decisions and other documents.

**Git ignores the records, and games live outside this repo**, so neither is
pushed with the studio. By default the game `CODE` lives in `../CODE`, next to this
repo. A fresh clone has no records: copy them over from a backup, or start one
with `new`. Back up your records and game folders yourself.

The record points to documents. It does not copy them, so the document itself is
always the current version.

```
python3 scripts/game_meta.py list
python3 scripts/game_meta.py show CODE
python3 scripts/game_meta.py which ../CODE/art/some-file.md
python3 scripts/game_meta.py new CODE --summary "One line about the game"
python3 scripts/game_meta.py add CODE --id boss-idea --type proposal \
    --title "First boss" --status proposed --summary "One line" \
    --source design/first-boss.md
python3 scripts/game_meta.py sync CODE path/to/other/CODE.json
python3 scripts/game_meta.py rename OLD NEW
python3 scripts/game_meta.py check
```

`add` with an id that already exists replaces that entry.

## One master, on the owner's computer

The record on the owner's computer is the master. Agents work there, or bring their
changes back to it. For work elsewhere, the owner keeps a shared copy in a private
place outside Git.

1. Elsewhere, copy the shared copy to `game-records/CODE.json` and work as usual.
2. Run `sync CODE SHARED_COPY`, so you have what others added meanwhile. Then copy
   your `game-records/CODE.json` over the shared copy.
3. On the owner's computer, run `sync CODE SHARED_COPY`, then `check`. Copy the
   result back over the shared copy.

`sync` changes only the record in this checkout, and saves the old one as
`CODE.json.bak`. For each entry the later date wins. When two versions have the same
date, it keeps the one here and reports a conflict: compare them, then run it again
with `--take ID` to use the other one. It never removes an entry, so mark an old one
`superseded` instead of deleting it. It keeps this computer's `root` and folder paths.

## Keeping games apart

- Every game has its own `root` folder, outside this repo and outside every other
  game's folder. Choose another place with `new CODE --root PATH`.
- `folders` names the parts of that folder, such as `art` or `code`. An entry can
  only point to a file inside one of them, or to a web link.
- `check` fails when two games share a folder, when a record or file of one game
  mentions another game's code name, or when a document is missing. It cannot spot
  copied ideas or art that do not carry a code name.
- Files that no game owns, such as the MCP server and the agents, are shared.

## Generic agents

An agent, skill or role holds professional method: how to rig, balance, write,
lay out or test. Everything about one game comes from its record. So an agent:

- loads the record with `show CODE` before it works, and stops if it has no code
  name or no record;
- names folders by their name in the record, such as "the `design` folder", not
  by path;
- reads classes, setting, sizes, look, engine version and player counts from the
  record's entries and the documents they link to;
- uses neutral examples, such as "class A".

`check` scans `.claude/` and `roles/` and fails on any line with a game's code
name or one of its `private_terms`. Add the words that
only make sense in your game to that list.

One generic agent is preferred over a copy per game, so that an improvement
reaches every game at once.

## MCP server roles

The server's roles cannot see the game folder. Run
`python3 scripts/game_meta.py export CODE ~/game_workspace` after the record
changes. They read it from `studio://memory/architecture`. Use one workspace per
game: `export` refuses a workspace that already holds another game.

## Status

| Status | Meaning |
| --- | --- |
| `approved` | LEO approved it. Follow it. |
| `draft` | In use, but LEO has not approved it. |
| `proposed` | An idea that waits for a decision. |
| `blank` | A place is ready, but there is no content yet. Do not invent it. |
| `superseded` | Replaced. Kept as history only. |
