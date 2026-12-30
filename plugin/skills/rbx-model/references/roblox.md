# What Roblox takes, and how it draws it

The numbers come from Roblox's docs as they stood on 2026-12-18: [mesh specifications](https://create.roblox.com/docs/en-us/art/modeling/specifications), [texture specifications](https://create.roblox.com/docs/en-us/art/modeling/texture-specifications), [surface appearance](https://create.roblox.com/docs/en-us/art/modeling/surface-appearance), [the importer](https://create.roblox.com/docs/en-us/studio/importer), [EditableMesh](https://create.roblox.com/docs/en-us/reference/engine/classes/EditableMesh) and [EditableImage](https://create.roblox.com/docs/en-us/reference/engine/classes/EditableImage). Lines marked "Studio" were seen in Studio in December 2026.

## Limits

| | Limit |
| --- | --- |
| Triangles in a mesh | 20,000 |
| A part's longest side | 2,048 studs |
| Materials on a mesh | 1 |
| UV maps | 1, inside 0 to 1. Overlaps are fine |
| Bones on a corner | 4 |
| Texture | 4,096 px, PBR maps included, [since January 2026](https://devforum.roblox.com/t/4316229). The docs page still gives 1,024 for those. A device loads the full size only when the object is large on screen and memory allows |
| Normal map | tangent space, OpenGL (green points up), which is what Blender bakes |
| Pictures | PNG, JPEG, TGA or BMP |

The page also asks for watertight meshes with some volume. Leaving out faces that nobody can see, and using flat cards, go against that on purpose. Both draw well in Studio from local files, but they haven't been through the importer here.

## Texture size

- A texture is sharp while it has a texel for every pixel. On a screen 1,080 px high through Roblox's 70 degree lens, a thing d studs away gets 771 / d pixels a stud. `check` turns that round and prints how near each part stays sharp.
- For things nobody gets close to, the docs' own suggestion is enough: 256 px for a thing 5 studs across, 512 for 10 and 1,024 for 20. A prop in the player's hand needs several times that for its size.
- One sheet for each kind of surface beats one for each part: painted panels with lettering on one, everything mechanical on another.

## How it draws

- **One side of a face.** The back is left out, so a missing or flipped face is a hole. Write a leaf or a flag twice, once each way, or turn on DoubleSided, which costs more.
- **Draw calls.** Copies of one mesh with one look share a draw call whatever their colour and size. Those further than about 600 studs from the camera take a second one, and those past 1,150 a third (Studio).
- **Levels.** RenderFidelity Automatic swaps to lighter meshes at 250 and 500 studs. Set flat cards such as leaves to Precise, because a simpler mesh can lose them. Roblox makes these levels when a mesh is uploaded, so nothing shows them before that.
- **SurfaceAppearance.** It takes colour, normal, roughness, metalness and an emissive mask. With no roughness map the surface comes out glossy (Studio). There's no slot for ambient occlusion, so put a little in the colour.
- **Colour from one sheet.** `SurfaceAppearance.Color` multiplies the colour map at no cost. To let a part's own Color through, clear the map there and keep AlphaMode Overlay. TintMask tints only where the map is solid.
- **Clear things.** AlphaMode Transparency with the part's Transparency at 0 is for cut-outs with hard edges. Smooth fades need at least 0.02. See-through things are drawn furthest first, going by their middles, so a big flat one can cover what stands in front of it (Studio). Cut-outs ignore the mesh's own corner colours (Studio).
- **Flicker.** Keep layers that lie on each other at least 0.05 studs apart. Closer ones flicker from far away.

## The importer

- Every primitive in a GLB becomes a MeshPart, so give each part one material.
- Set Scale Unit to Meter for Roblox's own scale. The default is Studs, which brings in a metre as one stud.
- Leave World Forward on Front, Use Imported Pivot on and Make Double Sided off.
- Upload to Roblox is on by default and adds the model to the account's inventory.

## Looking without uploading

`pack.py` packs the GLB into a `.rbxm` that builds itself from EditableMesh and EditableImage when Play starts.

- It can't be saved with the place, and a published place needs Allow Mesh / Image APIs turned on.
- A mesh holds 20,000 triangles and 60,000 corners, and a picture 1,024 px a side, so a larger sheet is cut into four with its meshes. It prints any map it had to shrink.
- They share 75 to 80 MB on the client in Play, less when Studio is busy (Studio). Past that, creating one fails.
- It leaves out emissive maps and corner colours.
- Studio lights a model differently from a render, so faults in metal, tyres and dark paint can show only there. Give the empty place the game's own Lighting, take the same views in Studio and in the render, and compare them before you hand the model over.