---
name: game-audio
description: Compose looping game music, make sound effects and ambience from code, and check loudness, clipping, silence and loop joins automatically. Covers style references, instrument licences, mixing and a sound list. Use when creating, replacing or reviewing any music or sound in a game.
---

# Game audio

This skill is the method. Style, references, file names and volume levels of one
game come from its record:

```bash
python3 scripts/game_meta.py show CODE --type decision --type audio --type code
```

## Tools

| Need | Tool |
| --- | --- |
| Play written notes with recorded instruments | `fluidsynth` and a General MIDI SoundFont |
| Shape noise and tones into effects | Python with `numpy` |
| Encode, resample, measure | `ffmpeg` |

On Ubuntu: `apt install fluidsynth fluid-soundfont-gm ffmpeg`. FluidR3
(`fluid-soundfont-gm`) is MIT licensed: read `/usr/share/doc/fluid-soundfont-gm/copyright`
and copy the notice into the credits file. Check the licence of any other set.
"Free download" is not a licence.

## Working from a reference

Write down what you will take: tempo range, instruments, type of drums, form,
mood. Those are style, and free to use. Melodies and recordings are not. If you
cannot hear the reference, look for written reviews, and say so in the report.

## Composing a loop

- **Form.** Write sections of 8 bars, such as A A' B A' C. Bring back the main
  tune, and change who plays it or what is under it. Aim for 90 seconds or more
  for places where players stay long.
- **Tune.** Start from a short idea with a clear rhythm, repeat it, then answer
  it. Leave rests. Put long notes on chord notes.
- **Arrangement.** One lead at a time. Add or drop an instrument at each section.
  Keep a quiet section, so that the return feels like something.
- **The end leads to the start.** Finish on a chord that wants the first one.
- **Human feel.** Shift notes by about 10 ms, vary the strength, let long notes
  swell. Use a fixed random seed.

Mistakes a script can catch, since you cannot hear them:

- A picked note that rings into the next chord. End it when the chord changes.
- A bass that adds a fifth to a slash chord. In D/F# the bass is F#, and its fifth
  C# is not in the chord. Use the octave.
- A long tune note one semitone from a chord note. List them all, and keep only
  the ones you meant, such as a major seventh.
- Two drum parts on MIDI channel 10. They share one kit and volume.

## A loop without a gap

Render the song **twice in a row and keep the second pass**, cut to the exact
sample length of the song. Echoes of the last bar are then already under the first
one. Cross-fade the final 30 ms into the sound that came just before the second
pass. Turn chorus off. Filter the finished loop with an FFT over its whole length,
because a normal filter breaks the join.

Use OGG or WAV for loops. MP3 adds silence at the ends, so use it only for
listening copies.

## Effects

Build each from layers that do one job:

| Layer | Job | Made from |
| --- | --- | --- |
| Snap | Tells the ear when | 5 to 30 ms of bright noise |
| Body | Tells it what | Noise with a moving pitch, or ringing tones |
| Weight | Tells it how big | A low sine that drops in pitch |
| Tail | Tells it where | Sparks, chips, dust, decay |

- Wood and metal ring at several unrelated pitches. High ones die first.
- An effect that follows a press starts within about 20 ms, or the game feels late.
- Small speakers play little under 150 Hz. Weight needs some noise above it too.
- Vary what repeats: a random pitch of about 6%, or 2 to 4 versions.

## Mixing

- Render each instrument alone and measure it. Start with chords and drums 5 to
  8 dB below the lead, and pads about 10 dB below.
- Keep all songs at one loudness, so that a change of place is not a jump. Use the
  level the game already has. If it has none, start at -20 LUFS.
- Keep the tops of effects near one peak, then set each one's volume in the game.

## Checking

```bash
python3 .claude/skills/game-audio/scripts/check_audio.py FOLDER --loop 'music_*' --loop 'loop_*'
```

`--loop` marks the files that repeat. `--song` marks the ones that must share a
loudness (default: `music_*`), and `--lufs` sets it.

| Finding | Meaning |
| --- | --- |
| `clipping` | The peak is at or over the limit (default -1 dBFS) |
| `silent` | Nothing can be heard |
| `loop_click` | The end and the start do not meet |
| `loop_gap` (WARN) | A loop has silence at its start or end. Fine for a beat or a tick, a fault in a song |
| `late_start` (WARN) | An effect starts with more than 30 ms of silence |
| `loudness` (WARN) | A song is more than 2 LU from the target |

**Limits.** The checker does not know if a tune is pleasant, if a loop is boring,
or if an effect fits the picture. A spectrogram (`ffmpeg -lavfi showspectrumpic`)
shows whether the layers are where you meant them. The rest needs a person.

## Sound list

Keep one table in the `audio` folder, or where the record puts it:

| File | Plays when | Purpose | Status | Source and licence |
| --- | --- | --- | --- | --- |

Status is `placeholder`, `sample`, `heard` or `approved`. Only the owner's words
make a sound `approved`.
