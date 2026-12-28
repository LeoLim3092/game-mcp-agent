import importlib.util
import math
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".claude/skills/game-audio/scripts/check_audio.py"
)
spec = importlib.util.spec_from_file_location("check_audio", SCRIPT)
check_audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_audio)

RATE = check_audio.RATE
# One second of 220 Hz ends exactly where it starts.
WAVE = [0.5 * math.sin(2 * math.pi * 220 * i / RATE) for i in range(RATE)]
SILENCE = [0.0] * (RATE // 10)


def judge(samples, level=-20.0, peak=-6.0, loop=False, song=False):
    return check_audio.judge(
        samples, level, peak, loop=loop, song=song, lufs=-20.0, max_peak=-1.0
    )


class CheckAudioTest(unittest.TestCase):
    def assert_found(self, name, found):
        self.assertEqual(1, len(found), found)
        self.assertIn(name, found[0])

    def test_clean_files_pass(self):
        self.assertEqual([], judge(WAVE))
        self.assertEqual([], judge(WAVE, loop=True, song=True))

    def test_silence_and_clipping(self):
        self.assert_found("ERROR silent", judge(SILENCE))
        self.assert_found("ERROR clipping", judge(WAVE, peak=-0.5))

    def test_loop_that_does_not_meet(self):
        cut = WAVE[: RATE - 55]  # stops near the top of the wave
        self.assert_found("ERROR loop_click", judge(cut, loop=True))
        self.assertEqual([], judge(cut))

    def test_loop_with_a_gap(self):
        self.assert_found("WARN loop_gap", judge(WAVE + SILENCE, loop=True))
        self.assert_found("WARN loop_gap", judge(SILENCE + WAVE, loop=True))

    def test_late_effect_and_uneven_song(self):
        self.assert_found("WARN late_start", judge(SILENCE + WAVE))
        self.assert_found("WARN loudness", judge(WAVE, level=-14.0, song=True))
        self.assertEqual([], judge(WAVE, level=-14.0))


if __name__ == "__main__":
    unittest.main()
