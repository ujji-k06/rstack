# Building, unwrapping and painting in Blender

## Scripts

- Start from the game's own kit, or copy `kit/` into the work folder and put your parts in `parts.py` and your paint in `paint.py`. It has a turned part, a pipe or rod along a line, a plate with holes, a nut, a net of points for anything curved (with a lining, if it's sheet metal or cloth), and `repeat` for copies. Add the shapes you need to it. A game with several models keeps one copy of the general files.
- Use one script a stage, each reading what the last one wrote: the parts, the UV layout, the bakes, the paint, then the export and the pictures. New paint then needs no new bake.
- Pass `--python-exit-code 1`. Without it Blender exits 0 after a script has failed.
- Seed every random number, so that two runs give the same model.
- Judge shapes in flat colours at a small size first. `parts.py` writes them to `build/plain.glb`. On a large model a full run with bakes can take ten minutes.
- Look nodes up by type. Their names change with the language.
- Delete a draft once a newer one replaces it, unless the user has seen it: keep those in the work folder. `/tmp` is often held in memory, and a day of drafts can fill it.
- Turn every `use_stamp` option off before a render leaves the machine. The stamp holds the path of the file.

## Shapes

- A round part that is r pixels in radius on screen needs about 3 x sqrt(r) sides to stay within half a pixel of a circle: 10 for a 10 px pipe, 30 for a 100 px wheel.
- Model what shows as two pixels or more. Put anything smaller in the normal map or the colour.
- Weight the normals by area. A narrow band between two wide faces then shades as a rounded edge.
- Split the quads of a skin and its lining along the same diagonal, or one pokes through the other. Triangulate before the export, so nothing else picks the diagonals.
- To put a part on the other side, turn it, or build it inside the kit's `repeat(MIRROR)`. A negative scale on the object turns its faces inside out. Mirrored lettering reads backwards either way.
- End a tube on the surface it meets by finding the spot with a ray or the nearest point on the other tube's line.
- Drop faces that no ray from outside can reach, as the kit's `hidden` does. Try each face from places all over it, because a strip of it may show between two others, and leave each moving part out of the test for the others, or a hole opens when it moves.
- Two round shapes with different numbers of sides leave slits where they meet. Let one run on inside the other.
- Cloth needs a lumpy outline, a top that sags and a fine weave. Smooth cloth looks like plastic.

## UVs

- One map, named the same on every part.
- Give parts that repeat, such as screws, spokes and the two legs of a fork, the same place on the sheet.
- Give more room to what the camera gets near, and less to what is deep inside.
- Cut long strips, as the kit's `uv.py` does. One that runs the length of the sheet sets the scale for everything else and leaves most of it empty.
- `uv.unwrap` also moves islands you didn't select, and can crush them. Save their UVs first and put them back.
- Before you pack, leave out the triangles that have no area on the sheet, because they can hang Blender's packer.
- Pack with `shape_method='CONCAVE'` and at least 6 px between islands, then print how much of the sheet is used and the texels to a metre.

## Bakes

- Rounded edges: put a Bevel node into the shader's Normal and bake the normal in tangent space.
- Bake ambient occlusion with each moving part by itself, or its shadow stays behind when it moves.
- Where parts share a place on the sheet, bake one and move the others' UVs over by a whole unit while you do it.
- A bake stops at the edge of each island and leaves the texels on its border empty. Carry it 3 px outwards before you paint, or every island gets a dark, ragged edge.
- Keep bakes as float or 16 bit arrays, so that paint can be redone without them.

## Paint

- Work out each texel from its place on the model. Stripes then run on across panels, and dirt gathers where it would.
- Draw lettering and logos as SVG at their real size, white on black, and use the picture as a mask. Keep them clear of bolts and of the edges of panels.
- Render the SVG with resvg and name the font. It leaves out text whose font it can't find, and only warns.
- Wear belongs on outer edges. In an inside corner the bake shows an edge too, but dirt gathers there.
- To match a colour in a photo, compare it with something white beside it. The light changes both.
- Chips along an edge look like a dashed line from a distance. Use few, of uneven size.
- Bleed the colour 16 px past every island, or the smaller copies of the texture pull in the background. On cut-outs, keep each texel fully solid or fully clear.
- Save colour as sRGB. Load normal, roughness and metalness as Non-Color.

## Export

- Turn on Backface Culling in every material, or the GLB asks for both sides of each face to be drawn.
- Blender's x, y, z are x, z, -y in the GLB and in Roblox. A turn about Blender's y has the opposite sign about Roblox's Z.
- `MeshOptimizer is not available` and `More than one shader node tex image` are harmless.

## Lighter levels

- Build round parts again with fewer sides. Decimate opens holes and crushes pipes.
- Leave out small loose pieces first, then thin the rest.
- With the kit, copy the work folder, take out the small pieces, lower the sides and the sheet in `parts.py`, and give `finish()` another name. The paint goes by places on the model, so it only loses the names of what you took out. The example comes down to 1,126 triangles and a 256 px sheet that way, and looks the same 150 px high.
- Run `check` and `look` on each level by itself, at the distance it's for.
