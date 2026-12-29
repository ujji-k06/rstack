# Performance reference

Budgets and levers for the perf playbook. Most of it comes from Peter McNeill's (MrChickenRocket) DevForum article "Real World Building and Scripting Optimization for Roblox" (2024) and the Roblox engineer replies under it: https://devforum.roblox.com/t/real-world-building-and-scripting-optimization-for-roblox/3127146. The budgets are his mid-2024 numbers for low-end phones, and Roblox's docs still point there for them (checked December 2026). Roblox's own [scene-analysis skill](https://github.com/Roblox/creator-docs/blob/f87f739374a9775368de1e23e42d05098ec89e3d/skills/scene-analysis/SKILL.md) of May 2026 sets a looser line: most devices hold 60 FPS at about 800,000 triangles and 600 draw calls, with shadows left out. It puts the GPU cost of one draw call at roughly 20,000 triangles, so cut draw calls first.

## Budgets

Set them before building, split them across zones and systems, and write them in GAME.md under Decisions. His example: 300k triangles and 300 draw calls for the map, 200k and 200 for players, pets and effects; at most 8 zones in view, so 40k and 40 per zone.

| Metric | Budget (per client view) | `measure.luau` field |
|---|---|---|
| Scene triangles | 500,000 | `views[].triangles` |
| Scene draw calls | 500 | `views[].drawcalls` |
| UI draw calls | about 150 | `views[].uiDrawcalls` |
| Network receive | well under 50 KB/s (physics updates throttle above about 40) | `recvKBps` |
| Client memory | under 1.3 GB, to run on 2 GB phones | none: device only |
| CPU | as low as you can; old phones are far slower than a PC | `jobsMs`, `scopes` |

Staying under these keeps phones on graphics quality 10. Above them, Roblox lowers quality by itself: shadows go, draw distance shrinks, and particles, beams and water get simpler.

## Reading the numbers

- Counts (draw calls, triangles, KB/s) carry over to phones; milliseconds measured on this PC don't. Studio's device simulator sets the screen, and its [Performance button](https://devforum.roblox.com/t/4979313) (November 2026) sets the graphics level a device usually runs at and how much streams in with its memory. Neither slows the CPU or GPU down.
- `frameMs` is the frame interval, capped by the monitor's refresh rate, so it only shows a problem once work exceeds the cap. Use `jobsMs` (scripts and physics) and `scopes` for CPU work.
- In Studio Play, client and server run in one process, so `frameMs` and `jobsMs` read the same from both datamodels. Use labels to tell them apart.
- `views` are sampled first; everything under `capture` comes from the starting camera afterwards, so it isn't per view.
- CPU work far above `gpuMsLastFrame` means CPU-bound (scripts or physics); the reverse means too much is being drawn. A GPU time close to the CPU time doesn't prove GPU-bound (Roblox's rbx-perf-profiling skill).
- Studio can't measure client memory: `Stats` reports the whole editor, the same from both datamodels. Read it on a device in the Developer Console (F9).
- EditableImage and EditableMesh share one client memory budget, about 75 MB in Studio's Play mode and less as Studio's own memory grows. Past it, creating one fails (`Failed to create empty EditableMesh ... memory budget limits`), so keep editable art small and upload anything static.

## Render levers

- **Batching.** Parts with the same MeshId and material share one draw call, whatever their colour, scale, rotation or position. Reuse a few meshes everywhere ("kitbashing") and keep the material count low. In Studio, a wall of 2,000 identical parts drew in 3 draw calls.
- **Bake part-built models.** Union the parts per material, Export Selection, reimport the meshes, then anchor them and set collision. His townhouses went from 12 draw calls and 100 instances to 6 and 6.
- **Things that cost a draw call each:** ParticleEmitter, Beam, every unique texture or decal id. SurfaceGui and BillboardGui add up fast, so set their MaxDistance. Transparency, many terrain materials in one area and heavy skinned bones add more.
- **Shadows.** Turn CastShadow off on small details. `LightingStyle` and `PrioritizeLightingQuality` have replaced `Technology`: Soft with that setting on uses shadow maps, which his article calls cheaper than Future (now Realistic), especially on phones. In Realistic, use few shadow-casting lights, keep light ranges small, and keep them off moving geometry.
- **Hidden geometry still renders.** Tag each zone and list which zones are visible from it. When the player changes zone, parent the hidden ones to nil on the client. Reparenting many instances (unions especially) costs CPU, so do it only on a zone change.
- **Distance culling.** Tag small details and parent them to nil beyond about 300 studs from the camera (measure from the camera, not the character). Recheck only after the camera moves, at most about 50 checks per frame.
- **StreamingEnabled** for large maps: it cuts load time and memory, and mixes fine with manual culling.
- **[SLIM](https://create.roblox.com/docs/en-us/workspace/streaming/slim)** for static models on a streaming map. With `Model.LevelOfDetail` set to `SLIM`, Roblox's cloud merges the model into one light mesh with several levels, and the client draws that once the model has streamed out, or sooner if it's cheaper. Every part must be anchored and in the place at edit time: models that code builds or changes while the game runs can't use it, nor can animated ones. It also needs Team Create and a place saved to Roblox, so a local `.rbxl` shows nothing. Group neighbours into one model of up to about 64 studs across and leave out small props, because thousands of SLIM models can slow a game down. After the first play or publish, wait a minute or two and rejoin.
- If a mesh looks the same in wireframe, it has too many triangles.

## CPU levers

- Profile first. Wrap suspect code in `debug.profilebegin("feature.fn")` and `debug.profileend()` (typed in roblox-ts) and read `scopes`. Look for loops that call engine APIs, such as raycasts, many times a frame.
- Spread a big loop across frames with a cap per frame, and skip work when nothing changed (no raycast or PivotTo for a thing that didn't move).
- Many proximity checks: a spatial hash keyed by Vector3 cells (10 studs, check the 9 cells around the player) beat GetPartBoundsInRadius in his tests.
- Moving many non-physics objects (Roblox engineer tnavarts): use PivotTo until it shows up in a profile. Then weld each object into one assembly (root anchored, the rest unanchored) and BulkMoveTo the roots; for assorted objects, set CFrame on the roots.
- Anchor physics objects once they stop moving.
- React: per-frame values go through bindings, never state, and components read narrow selectors. Check with a label on the hot component.

## Network levers

- Each moving physics assembly costs about 0.4 to 0.9 KB/s, so a client can take roughly 40 to 60.
- Many moving things (coins, pets, NPCs): the server keeps records and sends create, destroy and target events; each client builds and moves them locally. Pickups carry a server-issued serial number, and the server validates every claim. One team in the thread cut 15 AI from 135 KB/s to 5 KB/s this way.
- The Reflex broadcaster sends every action to every player. A slice that changes k times a second per player costs about k times the player count in actions per client per second. Filter per player (`beforeDispatch`), or keep the hot value out of shared state.
- Measure a feature's traffic as `recvKBps` while it runs minus `recvKBps` idle, then scale it to a full server.
