#!/usr/bin/env bash
# Plays a game's effects, measures them and saves pictures of them.
# Usage: run_vfx_audit.sh <code folder> <vfx_cases.gd>
# Optional: GODOT=/path/to/godot, VFX_SIZE=1280x720
# Each run writes to a new folder, printed at the end.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ $# -eq 2 ] || { echo "Usage: $0 <code folder> <vfx_cases.gd>" >&2; exit 2; }
project="$1"
godot="${GODOT:-godot}"
size="${VFX_SIZE:-1280x720}"

[ -f "$project/project.godot" ] || { echo "No Godot project in '$project'." >&2; exit 2; }
[ -f "$2" ] || { echo "Missing $2: it lists the effects to check." >&2; exit 2; }
cases="$(realpath "$2")"
command -v "$godot" >/dev/null || { echo "Godot not found. Set GODOT=/path/to/godot." >&2; exit 2; }
out="$(mktemp -d "${TMPDIR:-/tmp}/vfx_audit.XXXXXX")" || exit 2
[ -d "$project/.godot/imported" ] || "$godot" --headless --path "$project" --import >"$out/import.log" 2>&1

run=()
if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  command -v xvfb-run >/dev/null || { echo "No display. Install xvfb." >&2; exit 2; }
  run=(xvfb-run -a -s "-screen 0 2560x1440x24")
fi

# A fixed frame rate makes every run play the same, however slow the computer is.
timeout "${VFX_TIMEOUT:-900}" "${run[@]}" "$godot" --path "$project" --audio-driver Dummy \
  --rendering-driver opengl3 --fixed-fps 60 --disable-vsync \
  --script "$here/vfx_audit.gd" -- "$out" "$size" "$cases" >"$out/audit.log" 2>&1
status=$?
grep -E '^(ERROR|WARN|INFO|AUDIT) ' "$out/audit.log"
if grep -A2 'SCRIPT ERROR\|SHADER ERROR' "$out/audit.log"; then status=1; fi
if ! grep -q '^AUDIT ' "$out/audit.log"; then
  echo "The audit did not finish. Last lines of $out/audit.log:"
  tail -15 "$out/audit.log"
  [ "$status" -ne 0 ] || status=1
fi
echo "Pictures and findings: $out"
exit "$status"
