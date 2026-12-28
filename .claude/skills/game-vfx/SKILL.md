---
name: game-vfx
description: Design, build and check visual effects, lighting effects and animation effects for a 2D game - timing, readability, effect sheets, particles, glow and day/night, shake and hit-stop, flash safety - with an automatic audit for Godot 4. Use when creating, changing or reviewing any effect in a game.
---

# Game VFX

The method works for any 2D game. The steps for building and checking are for Godot 4.
The look, palette, limits and effect player of one game come from its record:

```bash
python3 scripts/game_meta.py show CODE --type decision --type art-direction --type protocol --type code
```

## Design an effect

Every effect answers one question for the player: what just happened, what is about to
happen, or what state is this in?

**Beats.** Starting values, to tune by eye:

| Beat | Job | Usual length |
| --- | --- | --- |
| Warning | Shows where and when danger lands. Fills up or closes in, so it can be timed | As the design says |
| Build-up | Movement gathers towards the source | 0.1 to 0.3 s |
| Hit | Brightest and largest frame, on the exact frame the hit counts | 1 to 3 frames |
| Fade | Breaks into pieces, drifts, shrinks | 0.2 to 0.5 s |

Start fast and end slow. An effect that grows and fades evenly feels weak. Shrink or
break a shape apart at the end: a plain fade of the whole picture looks like a fault.

**Layers.** Build in this order and stop as soon as it reads: one main shape, a bright
core, a few secondary pieces that travel, light on the surroundings, then dust or smoke
that stays a moment.

**Importance.** Give the strongest contrast, size and screen effects to rare, important
moments. If every hit shakes the screen, a big hit has nothing left. From most to least
visible: danger to the player, the player's own hits, other players, ambience.

**Shape and movement** carry the meaning, and colour supports it. Test it in greyscale:
can you still tell which effect it is? Give each element its own motion, such as rising
and licking, or jagged and instant.

## Choose the technique

| Need | Use |
| --- | --- |
| A shape with character that matches drawn art | Effect sheet |
| Many small pieces, never the same twice | `CPUParticles2D`. It works on every renderer |
| Hundreds of pieces, on a target computer that you have measured | `GPUParticles2D` |
| A line that follows something | `Line2D` with a width curve, or a drawn polygon |
| Flash, dissolve, outline, ripple on a sprite | `canvas_item` shader |
| The hit area itself | Draw it from the same data that the rules use, never a separate picture |

- Pixel art stays on whole-number scales with nearest filtering. Turning a pixel sheet to
  a free angle breaks its pixels. Draw 5 or 8 directions if it shows.
- Test shaders on the renderer that the game ships with. The Compatibility renderer lacks
  some features, and a missing one can fail without an error.
- A shader that reads the screen (`hint_screen_texture`) forces a copy of the screen. Use
  at most one or two at a time.
- `one_shot` particles need `emitting = true`, and must be freed on `finished`.
- `local_coords = false` leaves a trail behind a moving source. `true` carries the whole
  cloud along with it.

**Effect sheets.** Use the game's format if it has one. Otherwise put one JSON file next
to the PNG:

```json
{"set": "SET", "pieces": {"burst": {"rect": [0, 0, 64, 64], "frames": 5, "fps": 14, "loop": false, "pivot": [32, 32]}}}
```

`rect` is the first frame, the others follow to its right, and `pivot` is measured from
the frame's top left. Draw directional pieces facing east. Leave an empty border of 1 px
in every frame.

## Light

- **Decide what the light says** before how it is made: safe place, danger, time of day,
  something to pick up. Keep one main light colour for a place and one accent.
- **Cheap light:** a full-screen tint (`CanvasModulate`) with soft additive pictures on top
  (`CanvasItemMaterial.BLEND_MODE_ADD`). It has no shadows and costs one extra picture per
  lamp. Items under the tint are darkened too, so glow that must stay bright goes on its
  own `CanvasLayer` that follows the viewport, or is made brighter.
- **Real 2D lights** (`PointLight2D`) light every item they reach again. Measure them on
  the weakest target computer first, and check whether the game's rules allow them.
- **Additive glow turns white** when several overlap, and hardly shows on a bright
  ground. Lower each one, and give an effect a darker rim so it also reads by day.
- **Night is a colour, not black.** Move towards a cool hue and keep enough contrast to
  see the ground, enemies and exits.
- Flicker with two slow waves of different length. Random values per frame look like a
  fault and can be a flash hazard.

## Animation effects in code

These add weight to frames the artist has drawn. They never replace a drawn pose.

| Effect | Start from | Watch out |
| --- | --- | --- |
| Hit flash | Full, gone in 0.1 s | Tint less when many are hit at once |
| Squash and stretch | 10 to 20 %, back in 0.15 s | Keep the width x height the same, scale from the feet. Uneven scale can break pixel art |
| Knockback lean, recoil | 2 to 6 px | Move the picture, not the body the rules use |
| Hit-stop | 0.04 to 0.1 s | Freeze only the pictures involved. Do not stop `Engine.time_scale` or the tree in online play |
| Screen shake | 2 to 6 px, gone in 0.2 s | Follow the setting. Strongest first, then fade. Only for the player concerned |
| Trail, afterimage | 3 to 5 copies | Fainter for other players |

Use a `Tween` for one-off motion and stop the old one before starting the next, or fast
hits leave the sprite at a wrong scale.

## Online play

The event is sent, never the effect. Each computer plays its own copy from the event, so
nothing waits for the network. Draw other players' effects fainter, and cap how many play
at once: drop ambience first and danger warnings never.

## Flash safety

The audit uses the public web and console guidance: a flash is a pair of opposite
brightness changes of 10 % or more with the darker side below 0.8, or a change to or from
saturated red. More than three in one second over a large enough area can cause seizures.
[WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
sets the area at a quarter of a 341 x 256 patch on a 1024 x 768 screen, about 2.8 % of the
screen. [Xbox guideline 118](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118)
uses about 20 %. The audit fails at the stricter one. It is an aid, not a medical test, and
effects that are safe alone can add up in a fight.

## Check your work

```bash
.claude/skills/game-vfx/scripts/run_vfx_audit.sh <code folder> <effects notes>/vfx_cases.gd
```

Set `GODOT` if Godot is not on your PATH. With no display it uses `xvfb-run`. It needs
bash, so on Windows run it in WSL. The cases file lists the effects to check. **Add every
new effect to it.** The top of `scripts/vfx_audit.gd` shows the format.

| Finding | Meaning |
| --- | --- |
| `bad_sheet`, `overlap` | The JSON does not fit the picture, or two pieces share pixels |
| `empty_frame` | Nothing is drawn in a frame before the last one |
| `flashes` | More than three flashes in one second over too large an area |
| `never_ends` | Something is still drawn after the time a one-off effect should take |
| `not_visible` | Nothing was drawn at all |
| `cut_off` (WARN) | The picture touches its frame's edge, so it may look sliced |
| `pops_off` (WARN) | The last frame is still over half the largest one |
| `low_contrast` (WARN) | Hard to see against one of the backgrounds |
| `off_beat` (WARN) | Under half of its full strength at the moment the hit lands |
| `too_many_particles`, `too_many_lights` (WARN) | Above the case file's limit |

Then open the pictures and check what a script cannot:
- In greyscale and at game size, is it clear what happened and where?
- Can you still see the danger warning, the player and the enemies through it?
- Does it match the outline, shading and colours of the art around it?
- With flashes and shake off, does the player still get the message?

**Limits.** The audit plays one effect at a time over flat backgrounds or scenes you pass
in. It does not measure speed. For that, play the busiest fight on the weakest target
computer, and say "not measured" until someone has.

## Review format

```
# VFX review: <scope> (<date>)
Verdict: APPROVED | APPROVED WITH FIXES | REJECTED
Checked: <commit>, <audit errors/warnings>, <what was seen in the running game>

| # | Severity | Effect | Rule | Finding | Fix |
```

- **Blocker:** a flash hazard, a hidden or wrong danger warning, or an effect that changes
  a rule's result.
- **Major:** misread as another effect, off the beat, off the art direction, or too costly.
- **Minor:** polish.

Any Blocker means REJECTED. Majors with no Blocker mean APPROVED WITH FIXES. Give one
concrete fix per finding, naming the file and the value.
