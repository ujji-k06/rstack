"""Bakes rounded edges into a normal map and the shade of the corners into another. Each part is baked by itself, so that no shadow stays
behind when it moves."""
import os
import bpy
import numpy as np

bpy.ops.wm.open_mainfile(filepath=os.path.abspath('build/uv.blend'))
s = bpy.context.scene
objects = [o for o in s.objects if o.type == 'MESH']
size = s['sheet'] * (2 if s['sheet'] < 2048 else 1)  # small sheets are painted at twice their size and halved
box = np.array([o.matrix_world @ v.co for o in objects for v in o.data.vertices])
across = np.linalg.norm(np.ptp(box, axis=0))
EDGE, REACH = across * .001, across * .09  # the radius of an edge and how far shade reaches, in metres
s.render.engine = 'CYCLES'
cards = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
    try:
        cards.compute_device_type = kind
    except TypeError:
        continue
    cards.get_devices()
    if any(d.type == kind for d in cards.devices):
        s.cycles.device = 'GPU'
        break
s.world = s.world or bpy.data.worlds.new('world')
s.world.light_settings.distance = REACH
m = bpy.data.materials.new('bake')
nodes, links = m.node_tree.nodes, m.node_tree.links
bevel, target = nodes.new('ShaderNodeBevel'), nodes.new('ShaderNodeTexImage')
bevel.samples, bevel.inputs['Radius'].default_value = 16, EDGE
links.new(bevel.outputs[0], next(n for n in nodes if n.type == 'BSDF_PRINCIPLED').inputs['Normal'])
nodes.active = target
for o in objects:
    o.data.materials.clear()
    o.data.materials.append(m)
    copy, uv = np.empty(len(o.data.polygons), 'i4'), np.empty(len(o.data.loops) * 2, 'f4')
    o.data.attributes['copy'].data.foreach_get('value', copy)
    o.data.uv_layers[0].uv.foreach_get('vector', uv)
    uv.reshape(-1, 3, 2)[copy > 0, :, 0] += 1  # repeats go off the sheet, so that only the first of them is baked
    o.data.uv_layers[0].uv.foreach_set('vector', uv)
made = {}
for kind, samples in (('NORMAL', 32), ('AO', 256)):
    image = bpy.data.images.new(kind, size, size, float_buffer=True, is_data=True)
    image.generated_color = (0, 0, 0, 0)
    target.image, s.cycles.samples = image, samples
    for o in objects:
        for q in objects:
            q.hide_render = q is not o
            q.select_set(q is o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=kind, margin=0, use_clear=False, **({'normal_space': 'TANGENT'} if kind == 'NORMAL' else {}))
    a = np.empty(size * size * 4, 'f4')
    image.pixels.foreach_get(a)
    made[kind.lower()] = a.reshape(size, size, 4)[::-1, :, :3 if kind == 'NORMAL' else 1].astype('f2')  # rows from the top
np.savez_compressed(os.path.abspath('build/bakes.npz'), **made)
print(f'\nbaked at {size} px, edges {EDGE * 1000:.2g} mm round, shade reaching {REACH * 1000:.0f} mm')
