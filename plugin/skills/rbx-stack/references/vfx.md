# VFX reference

For the vfx playbook. Most of the timings come from artists' breakdowns, Valve's public Half-Life 2 code and frames counted in real footage. The engine facts come from Roblox's docs and from staff and creator posts, as they stood on 2026-12-29. rstack hasn't built an effect from this in Studio yet, so treat each number as a place to start, and read Not settled before you rely on the engine.

## Why effects look cheap

| What you see | Usual cause | Fix |
|---|---|---|
| Grey haze | Every puff is about one tone, or so see-through that its shading is lost | A sheet with light tops and dark undersides, nearly opaque at its peak |
| Cotton balls | Puffs of one size at even gaps | Mix the sizes, overlap them, and break the outline with quick jets at the source |
| A sticker on the screen | Nothing in the world reacts | Light on the ground, dust along it, a mark left behind, debris that flies the way the hit went |
| A white blob | Additive layers piled on each other | One small additive core, with alpha-blended layers round it |
| The same star every time | The whole flash is one picture | A burst of separate streaks, each with its own angle, length and life |
| It floats | Speed and size change evenly | Throw things out fast and brake them with `Drag`. Grow them fast, then slowly |
| It pops out of existence | Every layer ends together | End them one at a time, smoke last |
| Good at dusk, gone at noon | One colour and brightness for every light | Set both for each lighting preset |
| Fizz | Many tiny particles and no large shape | A few big shapes carry it, and small ones are accents |

To put a number on haze, take the brightness of the pixels in a box over the smoke, from 0 to 255, and the gap between the 5th and the 95th percentile. Real [drift smoke](https://www.youtube.com/watch?v=Gb6D-qYJV90) filmed close up gives about 150, and flat game smoke about 40.

## Layers for a hit or a blast

Every number here is a starting estimate. Sizes are shares of the width of whatever was hit. Start the layers a frame or two apart.

| Layer | Tells the player | Life, seconds | Count | Size | How it moves |
|---|---|---|---|---|---|
| Flash | When and where | 0.03 to 0.05, its glow to 0.1 | 1 | Half | Full size from the first frame, and stays on what was hit |
| Light | It's in this world | 0.1 to 0.2 | 1 `PointLight` | Reaches 2 or 3 times the blast's radius | Brightest in its first frame |
| Streaks | Which way | 0.06 to 0.15 | 8 to 16 | Up to a fifth long | Out from the hit, with high `Drag` |
| Sparks | How hard | 0.15 to 0.4, slow ones up to 1 | 10 to 40 | Up to a quarter long | One narrow, fast fan and one wide, slow one that falls |
| Debris | What broke | 0.7 to 1.3 | 1 to 3 large, 8 to 16 small | A tenth, and a thirtieth | Keeps most of the speed of what it came off |
| Ground dust | What it stands on | 0.5 to 1 | 5 to 10 | Grows to a third | Low and outwards, and stops quickly |
| Smoke | How big it was | 0.5 to 1.4, wisps 2 to 3 | 6 to 12 | Grows to a half | Thrown out, brakes hard, then rises |
| Mark | It happened | Stays | 1 decal | As big as the flash | |
| Shake | Weight | 0.3 to 0.5 | | | Turns the camera without shifting it, by the [square of the time left](https://www.youtube.com/watch?v=tu-Qe66AvtY), and less with distance |

Try giving smoke and dust the flash's colour for their first 0.1 to 0.2 s, so that they look lit by it. Something wrecked should smoke for 5 s or more.

## Real things, timed

Each row is one or two events, counted frame by frame in the clip.

| Thing | What it does, in seconds |
|---|---|
| [Smoke off a locked wheel](https://www.youtube.com/watch?v=ZlPWnEMY0j0) | Thickest from 0.1 to 0.3, a thin low band by 0.7, gone after 2 |
| [Metal sparking on a road](https://www.youtube.com/watch?v=M_Xb-DeML5Q) | A solid white plume to 0.1, separate orange streaks to 0.5, a low skittering line to 0.9 |
| [Exhaust flame](https://www.youtube.com/watch?v=jk71JJzDY6g) | Pulses of 0.03 to 0.37, small and red, then yellow, each a different shape |
| [Spray behind a car](https://www.youtube.com/watch?v=il7i8FYOcqw) | Hangs for 1 to 1.5 |
| [Gravel thrown up by a car](https://www.youtube.com/watch?v=UQreavf_b1g) | As high as the car at 0.6, two or three times that by 4, still there at 11 |

## What the engine can't do

| Emitters can't | Do this |
|---|---|
| Hit the ground or bounce | Throw a second, weaker set of sparks up from the ground 0.1 s later. Use real parts for the one to three pieces that people follow by eye |
| Mirror a picture | Give a second emitter a mirrored sheet |
| Vary colour, `Drag` or `VelocityInheritance` between particles | Use two or three emitters. A wide `Speed` range also covers different shares of a moving source's speed |
| Shade a puff from the sun's side | Paint soft light from above into the sheet, and set `Color` for each lighting preset |
| Light the scene, even at `LightEmission` 1 | Add a `PointLight` |
| Fade where they meet the ground on phones, or at low graphics levels | Set `ZOffset` to about 1, which draws the puff in front of the ground |
| Use `Detail`, `Warp` or `AlphaErosion` in a published game yet | Leave them alone, though the types have `AlphaErosion` ([Studio beta](https://devforum.roblox.com/t/5016333)) |

## Settings that catch people out

- `LightInfluence` is 0 on an emitter made in code and 1 on one inserted in Studio, so set it on purpose. At 0 the smoke keeps its colour in every light. At 1 the light tints the whole card, and pale smoke under a strong lamp can burn out to white.
- `LightEmission` 1 adds to what's behind, for flashes, sparks and glows. Keep smoke and dust at 0, because above that their dark parts turn see-through.
- Use `Emit()` for one-off events and `Rate` for what lasts. `Rate` stops at 400 a second, or 100 on phones, and a particle's life at 20 s.
- On something fast, set `LockedToPart` for the flash, or it's left behind within a frame. `VelocityInheritance` reads the part's velocity. A part that code moves by `CFrame` has none, so put the source's speed into `Speed`.
- For streaks, set `Orientation` to `VelocityParallel` with a negative `Squash`. The right-hand end of the picture flies first.
- `FlipbookStartRandom` with `FlipbookFramerate` 0 holds one random frame for each particle, which suits debris and dust. `OneShot` spreads the frames over the particle's life.
- `Color`, `Size`, `Transparency` and `Acceleration` change particles already in the air. `Speed`, `Rotation` and `Lifetime` change only new ones.
- A picture loads when something first shows it, and by then a flash is over. Pass the emitters to `ContentProvider:PreloadAsync` while the game loads. Staff say that Roblox can still [drop a preloaded ImageLabel's picture](https://devforum.roblox.com/t/4039525/16) while nothing shows it. Particles may be the same, so watch the first hit after a fresh join.

## Cost

- Most of it is overdraw, where see-through cards are drawn on top of each other. In [one test](https://devforum.roblox.com/t/3051577/13) with the camera inside smoke, halving `Rate` took a fast graphics card from 56% to 17%. Thin smoke out as the camera gets close.
- Staff say that each emitter is [one draw call](https://devforum.roblox.com/t/5016333/23), however many particles it has. One emitter can serve several places: move its attachment, then call `Emit()`. Everything it emits in a frame comes out where the attachment was moved last, so that's one place a frame.
- An idle emitter still costs time. In [one test](https://devforum.roblox.com/t/4993053), 5,000 of them added 1.4 ms a frame when disabled, and 5.9 ms when enabled at `Rate` 0. Disable them, and take pooled effects out of Workspace.
- Clients turn flipbooks off when memory is short, so give the plain version still pictures.
- Choose the plain version by a player setting or a measured frame rate. Roblox advises [against `SavedQualityLevel`](https://create.roblox.com/docs/performance-optimization/design), because it gets in the way of the engine's own scaling.

## Pictures

- A 1,024 px sheet gives 256 px a frame at 4×4 and 128 px at 8×8. Leave about 8 px clear round each frame.
- Draw smoke in greys, because `Color` tints it. Light it softly from above, keep to the middle tones, and break up the edge. Blur it heavily, and there should still be a shape.
- Two sheets, or one and its mirror image, hide repeats.
- For a glow, use an opacity of `(exp(-5r²) - exp(-5)) / (1 - exp(-5))`, where r runs from 0 in the middle to 1 at the edge. It reaches 0 at the edge, so the square never shows.
- [Unity's image sequences](https://unity.com/blog/engine-platform/free-vfx-image-sequences-flipbooks), [JangaFX's free VDBs](https://jangafx.com/software/embergen/download/free-vdb-animations) and [Kenney's sprites](https://kenney.nl/assets/smoke-particles) are CC0. Read the licence on the page before you use anything else.

## Flashes and reduced motion

- With `GuiService.ReducedMotionEnabled` on, drop the flash and the shake and halve what moves. The smoke, the mark and the sound still say what happened.
- For everyone, keep flashes to three a second and under a fifth of the screen, and avoid saturated red ([Xbox guideline 118](https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-118-photosensitivity)).

## Score sheet

Score each check 0 for no, 1 for partly and 2 for yes. An effect is ready at 20 of 24 with no 0. For one that lasts, such as rain or a trail, judge checks 5 and 7 on how it starts and stops.

1. Someone who hasn't read the brief can say what happened, where and which way it went.
2. One thing leads at the peak. Everything else is dimmer, fainter or smaller.
3. In greyscale the main shape stands out, with three or more tones in it and hardly any pure black or white.
4. Its shapes survive a heavy blur.
5. The main action is over in the first quarter, and the flash within 0.1 s.
6. Nothing grows, moves or fades at an even rate, and whatever is thrown slows down.
7. The layers start and end at different times, smoke last.
8. Every layer would be missed if it went, and a few large puffs carry the smoke.
9. Smoke and dust have a light and a dark side, and suit the time of day.
10. It touches the world, with light, dust, a mark, or debris that flies the way the hit went.
11. Ten in a row look like ten different events.
12. It works from the game's cameras at game speed, in the brightest and the darkest place, and hides nothing the player needs.

## Not settled

Check these in Studio when an effect depends on one.

- Whether `Emit()` makes fewer particles at low graphics levels. Creators disagree. `Rate` used to fall with the level, and [staff are changing how](https://devforum.roblox.com/t/4834736).
- Draw calls. One game read all its emitters as a single call, against what staff say above.
- How `LightInfluence` between 0 and 1 looks under a lamp.
- Whether a flat ring (`VelocityPerpendicular`) stays level when its parent turns. [Staff have a fix](https://devforum.roblox.com/t/4943213/11) that isn't out, so emit it from a part that stays upright.
- Whether a card is drawn at its `Size`, as the docs say, or at twice that, as one creator measured.
- The graphics level from which puffs fade where they meet the ground. One post says 7 and another 16, perhaps on different scales.

## Sources

- Roblox: [particle emitters](https://create.roblox.com/docs/effects/particle-emitters) and the [ParticleEmitter class](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter.md).
- Riot's [VFX style guide](https://drive.google.com/file/d/1YMb8s--CUbASfQbL1mQ_YXc3cv5j7V52/view), for contrast, value and shape.
- Talks on [Forza Horizon 5](https://www.youtube.com/watch?v=8Pk-yAp7J_8), [Need for Speed Unbound](https://www.youtube.com/watch?v=YKLxovwmUOs) and [Diablo III](https://www.youtube.com/watch?v=UJI7vPiu-g4), for smoke, cost and layers.
- Valve's [explosion code](https://raw.githubusercontent.com/ValveSoftware/source-sdk-2013/master/src/game/client/fx_explosion.cpp) and [an artist's critique of an explosion](https://realtimevfx.com/t/looking-for-feedback-on-explosion-vfx/29528), for layers and timing.
