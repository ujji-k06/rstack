"""Puts the maps on the model and writes the GLB, with every part where the game will put it."""
import os
import bpy

bpy.ops.wm.open_mainfile(filepath=os.path.abspath('build/uv.blend'))
s = bpy.context.scene
m = bpy.data.materials.new(s['name'])
m.use_backface_culling = True  # without this the GLB asks for both sides of every face
nodes, links = m.node_tree.nodes, m.node_tree.links
shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
bump = nodes.new('ShaderNodeNormalMap')
links.new(bump.outputs[0], shader.inputs['Normal'])
for name, socket in (('color', shader.inputs['Base Color']), ('normal', bump.inputs['Color']), ('roughness', shader.inputs['Roughness']), ('metalness', shader.inputs['Metallic'])):
    node = nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(os.path.abspath(f'textures/{name}.png'))
    node.image.colorspace_settings.name = 'sRGB' if name == 'color' else 'Non-Color'
    links.new(node.outputs['Color'], socket)
for o in s.objects:
    o.data.materials.clear()
    o.data.materials.append(m)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(f"{s['name']}.glb"), export_format='GLB')
print('saved', f"{s['name']}.glb")
