---
name: rbx-model
description: Models a prop, vehicle, building or any other 3D asset for Roblox in headless Blender, from reference photos through UVs, textures and checks to a file that opens in Studio. Use when the user wants a 3D model made, rebuilt, fixed, textured, made lighter or packed for Roblox, or names /rstack:rbx-model.
argument-hint: "<what to model> [reference images]"
---

# rbx-model

`tools/`, `kit/` and `references/` are in this skill's own folder, which is `<skill>` below. Models, photos and pictures go in a work folder of your own, so stay there and call the tools by their full path. Copy the steps into the todo list word for word and work them in order. If one doesn't apply, mark it done with the reason.

Work headless, from scripts. Touch a Blender the user has open only when they ask to watch.

## Tools

Starting Blender is slow on a busy machine, so give one start every job that's ready, with a `+` between them (written on Blender 5.3):

```sh
nice blender -b --factory-startup --python-exit-code 1 -P <skill>/tools/run.py -- check model.glb --below + look model.glb pictures
python3 -I <skill>/tools/pack.py model.glb Model.rbxm
```

| Tool | Arguments | What it does |
| --- | --- | --- |
| `match` | `side.json front.json folder` | Fits a camera to each photo, finds sizes nobody published, measures, and lays the model over the photo |
| `look` | `model folder` | Takes pictures with the back of every face clear, as the game draws it |
| `check` | `model.glb` | Names what Roblox would reject or draw wrong, and where the holes are |
| `move` | `model.glb moved.glb Door:turn:0,0,90` | Moves parts to the other end of their travel and names what they cut into |
| `ruler.py` | `photo.jpg x y width height piece.png` | Enlarges a piece of a photo under a ruler, to read off a pixel |
| `pack.py` | `model.glb out.rbxm` | Makes one file for Studio that uploads nothing. Needs Python 3.14, numpy, Pillow and rojo |
| `selftest.py` | `"nice blender"` | Proves all of these and the kit in a minute or two, and starts Blender with the command you give it. Run it after a Blender update. Needs lune and resvg as well |

The first four are jobs for `run.py`, and the rest run with `python3 -I`. The first lines of each file list its options. Run one Blender at a time, through the project's queue for heavy jobs if it has one, and look at `free -m` and `df -h /tmp` first.

`kit/` builds a model from code: shapes with their UVs, packing, baking, a painter and the export. Its example is a pipe with a gate valve whose wheel turns, 2,510 triangles on one 1,024 px sheet. `BLENDER="nice blender" sh build.sh` makes it in about a minute, and needs resvg, numpy and Pillow.

## Steps

1. **Write the job down** in your first reply: what it is and where it's used, how real it should look beside the rest of the game, how close the camera gets in studs, how many are in view at once, what moves, how many studs the game gives a metre (Roblox's own scale is 3.571), a budget of triangles, meshes and textures, and what you'll hand over. In a game, take the budgets from GAME.md, and read the art folder's README for the kit, sheets and names to reuse. Ask the user once, and only what would change the model: real logos or invented ones, how heavy it may be. Search for an invented name before you draw it, because many are taken. To change a model that exists, run `check` and `look` on it now and keep the results to compare. For a change of proportion, show at least four versions in plain grey on one numbered page, and let the user pick before you repaint. Keep every version you've shown in the work folder, because the user may go back to an earlier one.
2. **Find a photo for every part.** Look first for a shop that shows one unit from every side in large pictures, so that its details agree with each other. List the parts, each with the picture that shows it best, and search for those with none, which tend to be the back, the underside and anything folded or packed away. Keep each photo with its address, outside the game's repo, and use it only to look at, never as a texture. Where photos show different builds, write down which one wins. A part that still has no photo is a guess: find out how the real thing works, build that, and name it in the reply. The guesses are what people call wrong first.
3. **Measure.** Published sizes of one product often disagree, so test one against another. Read pixels with `ruler.py` and fit two or three photos with `match`. It needs one real length and finds the others from a name and a guess for each. Believe a size only when its "give or take" is small: a photo can't show how far something reaches towards the camera, and one from the side can. Sizes judged by eye come out wrong, and dividing one length by another in a shop's photo was 5% out, because the camera stood a metre away.
4. **Block it out** in plain shapes and colours at the measured sizes, and lay it over every fitted photo with `match`. Do this for the front, the side, the rear and the top. When no photo shows one of them, fit a photo of the same kind of thing or ask the user for one. Measure the gap between the outlines in pixels, and fix the outline before you add any detail or paint. A loose or moving part can hang differently in each photo, so fit without it and then find its angle.
5. **Build it part by part** from the kit, as `references/blender.md` says. Every pipe, hose and rod ends in a fitting. Panels have thickness. The back and underside get the same care as the front. Nothing passes through anything else: run `move` on each moving part to both ends of its travel, and look at what it uncovers. Look at every part close up beside its photo while it's still plain, because a gap costs more to close after the paint.
6. **Lay out the UVs and paint the textures** as `references/blender.md` says, at the sizes in `references/roblox.md`. Compare every sign and label with its photo at the size a player sees it.
7. **Make lighter levels** only if the game swaps models itself, or if the copies within 250 studs would break the budget. Roblox makes its own levels of an uploaded mesh.
8. **Export and check.** Write one GLB for each level, with every part where the game will put it, and run `check` with the game's `--studs`, and with `--below` unless it never leaves the ground. Do the same to the files that `move` wrote. Fix each problem or write down why it can stay. Then open every hole and small opening with `look --pink` and the `--at`, `--from` and `--size` that `check` prints. It lists a dozen at a time, so run it again once those are closed. Most are real gaps, and a closed prop can get to none.
9. **Look at it.** Run `look` and start with the last picture of the second sheet, which is as small as players often see the model. It has to read as the thing at once. Then go through the other views, a close-up of each part beside its photo, and the model with each part moved. Wait for the script to end, and see that the time it prints for the model is the one you just built.
10. **Have it reviewed** by an agent that hasn't seen the work. Give it the photos and which of them win, your pictures, the GLB, these tools and how to start Blender here, the user's answers, the budget, how near players get, what differs from the photos on purpose, what isn't made yet, and the one folder it may write in. Ask for an ordered list of fixes with the picture that shows each one, and a last line of `ship` or `fix`. Fix them, export, check and ask again, for three rounds at most. Paste its last report verbatim, and name whatever is left.
11. **Hand it over.** For someone to look at, make a `.rbxm` with `pack.py` and the game's `--studs`. If Studio is free, insert it into an empty place (right-click Workspace, Insert from File) and press Play. Otherwise say it wasn't tried. Importing or uploading puts the model on Roblox with every logo in it, so do that only once the user has agreed.
12. **Write it down.** A README holds the command that rebuilds the model, what was measured and what was guessed, and each moving part's pivot and travel on Roblox's axes. CREDITS.md holds the source and licence of every font, sky, scan and logo. In a repo, commit the scripts, textures and GLBs, and leave the photos out.

**Reply:** the size in studs; triangles, meshes and textures against the budget; the fit error of each photo; the pictures, with what each one shows; `check`'s problems and small openings, with the reason for any that stay; the reviewer's last report; every guess; what wasn't tested.
