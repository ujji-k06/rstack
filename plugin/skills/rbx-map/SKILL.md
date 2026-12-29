---
name: rbx-map
description: Builds a Roblox map, or improves one that exists, so that every part of it looks like the same place. Covers the style sheet, grey box, shared kit, surfaces, joins, dressing, light and budget. Use when the user wants a map, level, track, arena, lobby or town made, dressed, restyled or given more detail, or names /rstack:rbx-map.
argument-hint: "<the map, and what's wrong with it if it exists> [reference images]"
---

# rbx-map

Paths are relative to this skill's own folder. Copy the steps into the todo list word for word and work them in order. If one doesn't apply, mark it done with the reason.

## What Roblox has for maps

These come from Roblox's docs as they stood on 2026-12-18. Read a feature's page before you plan on it: `.md` on the end of its address gives the page as text.

| For | Use |
| --- | --- |
| A surface that tiles | `MaterialVariant`, with colour, normal, roughness, metalness and emissive maps. `StudsPerTile` sets the tile's size, and `MaterialPattern` Organic hides some of the repeats |
| A mark in one place | `Decal`, or `Texture` where it repeats. Both take the same maps, and both add draw calls |
| A large area of ground | Terrain. With Expanded Terrain on, a place has room for 41 materials of its own beside the 21 built in |
| Fences, stairs, rows of seats | `ProceduralModel`, which a module rebuilds to fit the size you give it |
| Models that should still show once they stream out | SLIM, for models that are in the place at edit time (`../rbx-stack/references/performance.md`) |
| Haze that starts further out | `Atmosphere.StartDistance` |
| Lamps with shadows of their own | `Lighting.LightingStyle` Realistic. `Technology` is deprecated |

## Steps

1. **Write the job down** in your first reply: what players do on the map, every camera the game has with how near it comes to the ground and the walls and how far it sees, how many studs the game gives a metre, and the budget for one view. Say how the map is kept as well: edited in Studio, synced from model files, or built by code when the game starts. One edited in Studio isn't in git, so save a copy of the place before you change it. Take the budget from GAME.md, or from `../rbx-stack/references/performance.md` if it has none, and look for a kit, surfaces and a style sheet to reuse. Ask the user once, and only what would change the map: a real place or an invented one, real names and logos or invented ones, and which places or games it should look like. For a map that exists, fix step 3's cameras now and take their stills and numbers before you change anything.
2. **Write the style sheet**, one page in `docs/` laid out like the one below. Collect pictures first and put each one's address in the sheet, but keep the pictures themselves outside the game's repo. For a map that exists, start from what already looks right in its stills. When a game has several maps, one sheet holds what they share, such as scale, kit, joins and wear, and a short one for each map holds its ground, palette, plants, skyline, light and signature props. The test for every still from here on is that someone can name the place with no words in the picture, and can tell the game's maps apart.
3. **Grey box it and fix the cameras.** A map that exists keeps its layout, unless that's what is wrong with it, and only needs the cameras. Build a new one at full size from plain parts and play it until it plays well. Check what players see: where to go next from each turn, and a landmark from most places. For players on foot, Roblox's own sample keeps doorways at least 10 studs wide and walls at least 10 high. Then choose five to eight cameras: the views players have most, the busiest, the farthest, and one low along the ground where surfaces meet. Write each into the sheet as its lens and the six numbers that `../rbx-verify/measure.luau` takes. From each one, save a still as a file and take the numbers, always at the same graphics level, and use the same cameras from here on. If `screen_capture` gives you no file, screenshot the Studio window to one. `VIEWS` can't hold a camera that the game moves every frame. There, pin each view and its `FieldOfView` from a late render step, as rbx-verify's Gotchas do for stills, and run Measure once a view with `VIEWS` empty.
4. **Finish one corner.** Take what one camera sees through steps 5 to 10, and show the user its still beside the sheet's pictures. Once they agree, take the rest of the map through the same steps.
5. **Make the kit.** Use a few pieces everywhere. Make each length a multiple of the smallest piece's, put every pivot at the same corner, and give the kit a straight, both corners, an end, and a piece for every place where two kinds meet. Paint walls, frames and trims from one or two trim sheets, which are textures that tile one way. Keep one-off marks off them, because a stain that comes round again gives the repeat away. Make the pieces with `../rbx-model/SKILL.md`, or in code where code builds the map. Upload only once the user has agreed, and each mesh only once, since the same mesh under two ids can't share a draw call. The game's next map keeps the meshes and changes the colours, textures and signature props.
6. **Cover the surfaces.** Work out each tile's size from the nearest camera. On a screen 1,080 px high, a surface d studs away gets 540 / tan(half the lens angle) / d pixels a stud. Through Roblox's own 70 degree lens that's 771 / d, so a 1,024 px tile stays sharp up to 1.3 times d studs wide. A camera that sees far shows many copies of that tile, so break each large surface up at two sizes bigger than the tile: patches, worn paths or mown stripes first, then slow changes of tone across whole areas. Do that with more `MaterialVariant`s, and keep decals for marks that belong in one place.
7. **Finish every join.** A bare line between two materials makes a map look like separate pieces. List each pair of surfaces that meet, and put something along the line: a kerb, a gravel strip, worn grass, a drain, a skirting board. Do the same where things stand on the ground, so a building gets a plinth with dirt at its foot, a post gets a base, and a rock sits partly under. Follow the joins with the low camera all the way round. Lay strips at least 0.05 studs above the surface, or they flicker from far away, and keep see-through ones narrow, because stacked transparency is slow to draw.
8. **Dress it** from large to small: landmarks, then buildings and trees, then small things. Put small things in groups that belong together, where something happens, and leave gaps between the groups. Give the most detail to places where a camera is slow and near, and keep the far ground plain. Vary the copies by turn, size and tint. If code places them, use a fixed seed, so that every player sees the same map. On small props that nobody touches, turn off CastShadow, CanCollide, CanTouch and CanQuery.
9. **Light it.** Keep a map's sky, sun, ambient colours, `Atmosphere` and colour correction together as one preset. Pick a sky whose lower half is close to the ground's colour and darker than the top, because shiny things reflect it. Use haze to push the far ground back and hide the map's edge, and `StartDistance` to keep the near part clear. Then look from every fixed camera at graphics levels 1 and 21, set with the Performance button on Studio's Device Simulator. If you can't press it, ask the user to. At level 1 there are no shadows and Roblox may draw only the nearest 500 studs, so a map that looks flat there needs some shade painted into its textures, and one that loses its landmark needs a nearer one.
10. **Check the budget.** Run Measure from `../rbx-verify/SKILL.md` at the sheet's cameras, as in step 3, and put the numbers beside the budget and beside the ones you started with. When a view is over, use the levers in `../rbx-stack/references/performance.md`, draw calls first. When one is close, add detail through textures before objects.
11. **Have it reviewed** by an agent that hasn't seen the work. Have it name the place from the stills alone, before it opens anything else. Then give it the sheet and its pictures, the stills from before and after, the numbers and the budget, the user's answers, and what isn't made yet. Ask for an ordered list of fixes, each with the still that shows it: things outside the sheet's style, tiles that show, bare joins, an even scatter, empty ground near a camera. Its last line is `ship` or `fix`. Fix them, take the stills and numbers again and ask again, for three rounds at most. Paste its last report verbatim, and name whatever is left.
12. **Write it down.** Bring the style sheet in line with what was built. CREDITS.md holds the source and licence of every texture, scan, sky and model. In a game, prove the map with rbx-verify's playtest, and put what's left to check in GAME.md.

**Reply:** the stills from before and after, camera by camera; triangles and draw calls against the budget; the joins, with any left bare and why; the reviewer's last report; what wasn't tested.

## A style sheet

```md
# Old harbour
Mood: a working harbour at dawn, wet and quiet
Palette: ground #4A4F52, walls #8C7B6B, trim #2F3E46, accent #F2A541 (only on things players can use)
Materials: wet concrete (a tile every 24 studs), painted steel (16), weathered timber (8)
Shapes: boxy, edges bevelled by 0.2 studs, nothing thinner than 0.3
Wear: rust where steel meets the ground, nothing broken
Joins: concrete to water, a timber edge 2 studs wide; wall to ground, a dark plinth 1 stud high; road to quay, a drain
Signature props: a red gantry crane, stacked containers, gulls on posts
Light: ClockTime 6.4, haze from 250 studs, warm sun, blue shade
Never: palm trees, neon, clean white walls
Cameras (lens 70): spawn { 0, 6, 0, 0, 6, -60 }; low over the quay { 40, 3, -20, 90, 1, -35 }; from the crane { 0, 60, 80, 0, 0, -100 }
Pictures: one address a line
```
