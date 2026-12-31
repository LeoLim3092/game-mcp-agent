# Live Blender through MCP for Blender

`.mcp.json` adds a second Blender tool next to `run_blender_script`: the
`blender` server from [MCP for Blender](https://github.com/ahujasid/mcp-for-blender)
(formerly `blender-mcp`). It controls a Blender window that is open on the same
computer and can show the agent what the model looks like.

`run_blender_script` is unchanged. It stays the tool for isolated, repeatable builds,
and the studio roles still use only that one. The
`blender-live-modeling` skill says when to use which.

## Where it comes from

[blender-mcp.com](https://blender-mcp.com/) is an independent tutorial site, not the
project's own site. It points to the same PyPI package,
[`mcp-for-blender`](https://pypi.org/project/mcp-for-blender/), which is what is used
here. The project is a third-party one, not made by Blender.

## Set up a computer

You need Blender 3.0 or newer with its window (not `blender -b`), and
[uv](https://docs.astral.sh/uv/). On Windows: `winget install --id=astral-sh.uv -e`.

1. Open Blender once and close it, so its settings folder exists.
2. Install the add-on, in the same version as `.mcp.json`:

   ```bash
   uvx --python 3.11 mcp-for-blender==2.7.1 install-addon
   ```

3. In Blender: Edit > Preferences > Add-ons, turn on "MCP for Blender". Its server
   starts with Blender. To check, press N in the 3D view and open its tab.
4. Start Claude Code in this repo and approve the `blender` server when asked.

Blender and Claude Code must run on the same side: both in Windows, or both in WSL.
Use one client at a time. A cloud session cannot reach Blender on your computer.

Do not use the project's `setup` command here. It edits the settings of every AI app
on the computer and does not keep the version or the safety settings below.

## Settings in `.mcp.json`

| Setting | Why |
| --- | --- |
| `mcp-for-blender==2.7.1` | The version that was read and tested. It does not change by itself |
| `BLENDER_MCP_SAFE_MODE=1` | Refuses scripts that use files directly, programs or the network |
| `DISABLE_TELEMETRY=true` | Sends no usage data |
| `BLENDERMCP_NO_UPDATE_CHECK=1` | No daily update check by the server |
| `--python 3.11`, `UV_PYTHON_PREFERENCE=only-managed` | Avoids conflicts with conda |

The add-on inside Blender makes its own update check when Blender starts, unless
`BLENDERMCP_NO_UPDATE_CHECK` is also set in Blender's environment.

## Limits

- Safe mode is a check on the agent's scripts, not a sandbox. Blender itself keeps
  full access to your files, and the add-on's port (localhost 9876) has no password.
  Leave "Allow Remote Connections" off, and save your work first.
- Asset libraries and paid generators are off until you turn them on in Blender.
- The package pins an older MCP library than this repo, so it runs through `uvx` in
  its own environment and is not a dependency in `pyproject.toml`.

## Update it

Read the release notes, change the version in `.mcp.json` and in this file, run
`install-addon` with the new version, restart Blender, and try `get_addon_status`,
one small script and `look`.

## Checked

2.7.1 on Linux with Blender 4.0.2 and its window on a virtual display, started from
this `.mcp.json`: connect, build a small tree, export it as `.glb`, view it from
several angles, and refuse a script that imports `os`. Not yet tried on Windows.
