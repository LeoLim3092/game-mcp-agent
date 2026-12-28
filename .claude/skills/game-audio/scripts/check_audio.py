#!/usr/bin/env python3
"""Measure a game's music and effects. Needs ffmpeg.

    python3 check_audio.py FOLDER --loop 'music_*' --loop 'loop_*'

Exits with 1 when there is an ERROR. It cannot tell whether a sound is good.
"""

import argparse
import re
import subprocess
import sys
from array import array
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
from itertools import pairwise
from pathlib import Path

RATE = 48000
KINDS = {".ogg", ".wav", ".mp3", ".flac", ".opus"}
QUIET = 0.001  # -60 dBFS
UNREADABLE = (subprocess.CalledProcessError, IndexError)


def decode(path: Path) -> array:
    """All samples as one channel, from -1 to 1."""
    run = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE)]
        + ["-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    samples = array("f")
    samples.frombytes(run.stdout)
    if sys.byteorder == "big":
        samples.byteswap()
    return samples


def loudness(path: Path) -> tuple[float, float]:
    """Loudness in LUFS and true peak in dBFS."""
    run = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path)]
        + ["-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    level = re.findall(r"I:\s+(\S+) LUFS", run.stderr)[-1]
    peak = re.findall(r"Peak:\s+(\S+) dBFS", run.stderr)[-1]
    return float(level), float(peak)


def lead_in(samples) -> int:
    """How many samples pass before something can be heard."""
    return next((i for i, v in enumerate(samples) if abs(v) > QUIET), len(samples))


def join_step(samples) -> tuple[float, float]:
    """The step from the last sample to the first, and the largest step near it."""
    near = 2400
    end, start = samples[-near:], samples[:near]
    steps = [abs(b - a) for part in (end, start) for a, b in pairwise(part)]
    return abs(samples[0] - samples[-1]), max(steps, default=0.0)


def judge(samples, level, peak, *, loop, song, lufs, max_peak) -> list[str]:
    """The findings for one file."""
    before = lead_in(samples)
    if before == len(samples):
        return ["ERROR silent"]
    found = []
    if peak >= max_peak:
        found.append(f"ERROR clipping: peak {peak:.1f} dBFS, limit {max_peak:.1f}")
    if loop:
        after = lead_in(samples[::-1])
        if max(before, after) > 0.02 * RATE:
            gap = 1000 * (before + after) / RATE
            found.append(f"WARN loop_gap: {gap:.0f} ms of silence at the join")
        step, usual = join_step(samples)
        if step > max(0.02, 1.5 * usual):
            found.append(f"ERROR loop_click: step {step:.3f}, nearby {usual:.3f}")
    elif not song and before > 0.03 * RATE:
        found.append(f"WARN late_start: {1000 * before / RATE:.0f} ms of silence")
    if song and abs(level - lufs) > 2:
        found.append(f"WARN loudness: {level:.1f} LUFS, target {lufs:.1f}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--loop", action="append", default=[], metavar="PATTERN")
    parser.add_argument("--song", action="append", metavar="PATTERN")
    parser.add_argument("--lufs", type=float, default=-20.0)
    parser.add_argument("--max-peak", type=float, default=-1.0)
    args = parser.parse_args(argv)
    songs = args.song or ["music_*"]
    if not args.folder.is_dir():
        parser.error(f"{args.folder} is not a folder")
    paths = sorted(p for p in args.folder.iterdir() if p.suffix.lower() in KINDS)
    if not paths:
        parser.error(f"no audio files in {args.folder}")

    def check(path: Path) -> tuple[str, list[str]]:
        try:
            samples, (level, peak) = decode(path), loudness(path)
        except UNREADABLE:
            return "", ["ERROR unreadable: ffmpeg could not read it"]
        found = judge(
            samples,
            level,
            peak,
            loop=any(fnmatch(path.stem, p) for p in args.loop),
            song=any(fnmatch(path.stem, p) for p in songs),
            lufs=args.lufs,
            max_peak=args.max_peak,
        )
        return f"{len(samples) / RATE:6.1f} s  peak {peak:5.1f} dBFS", found

    errors = warnings = 0
    with ThreadPoolExecutor() as pool:
        for path, (size, found) in zip(paths, pool.map(check, paths), strict=True):
            print(f"{path.name:32} {size}  {'; '.join(found) or 'ok'}")
            errors += sum(f.startswith("ERROR") for f in found)
            warnings += sum(f.startswith("WARN") for f in found)
    print(f"{len(paths)} files, {errors} errors, {warnings} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
