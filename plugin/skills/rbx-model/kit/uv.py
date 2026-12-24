"""Packs every island on one sheet, and writes down where each triangle went for the painter."""
import json
import math
import os
import re
import bpy
import numpy as np

bpy.ops.wm.open_mainfile(filepath=os.path.abspath('build/parts.blend'))
s = bpy.context.scene
sheet, shares = s['sheet'], json.loads(s['shares'])
objects = [o for o in s.objects if o.type == 'MESH']


def of_faces(o, name):
    k = np.empty(len(o.data.polygons), 'i4')
    o.data.attributes[name].data.foreach_get('value', k)
    return k


def corners(o):
    uv = np.empty(len(o.data.loops) * 2, 'f4')
    o.data.uv_layers[0].uv.foreach_get('vector', uv)
    return uv.reshape(-1, 3, 2)


def flat(uv):
    """The size of each triangle on the texture."""
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    return np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2


sizes = {o: corners(o) / 1000 for o in objects}
for o, uv in sizes.items():
    for i, n in enumerate(o.data['islands']):
        uv[of_faces(o, 'island') == i] *= next((v for p, v in shares.items() if re.fullmatch(p, f'{o.name}/{n}')), 1)
side = math.sqrt(sum(flat(uv)[of_faces(o, 'copy') == 0].sum() for o, uv in sizes.items()) / .7)  # about how wide the sheet will be
along = 0
for o, uv in sizes.items():
    for i in set(of_faces(o, 'island')):
        this = of_faces(o, 'island') == i
        mine = uv[this]
        size = np.ptp(mine, axis=(0, 1))
        way = size.argmax()
        # A strip that is longer than half the sheet is cut into lengths, or it would set the scale for everything else.
        lengths = math.ceil(size[way] / side * 2) if size[way] > 4 * size[1 - way] else 1
        where = (mine[..., way].min(1) + mine[..., way].max(1)) / 2 - mine[..., way].min()
        for q in set(piece := np.minimum(where / size[way] * lengths, lengths - 1).astype(int)):
            if np.ptp(mine[piece == q][..., way]) > .9 * side:
                print(f'{o.name}/{o.data["islands"][i]} is so long that it sets the scale for the whole sheet. Give it more points along the way, where it can be cut')
            low, high = mine[piece == q][..., 0].min(), mine[piece == q][..., 0].max()
            mine[piece == q] += (along - low, 0)  # set apart, so that none is taken for its neighbour's
            along += high - low + .01
        uv[this] = mine
    o.data.uv_layers[0].uv.foreach_set('vector', uv.astype('f4').ravel())
    o.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
# Three pixels round each island leave six between two of them, and repeats stay on top of each other.
bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, merge_overlap=True, margin_method='FRACTION', margin=3 / sheet, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
rows, names = {n: [] for n in ('uv', 'at', 'normal', 'zone', 'island', 'copy')}, []
for o in objects:
    me = o.data
    v, l, n = np.empty(len(me.vertices) * 3), np.empty(len(me.loops), 'i4'), np.empty(len(me.loops) * 3)
    me.vertices.foreach_get('co', v)
    me.loops.foreach_get('vertex_index', l)
    me.corner_normals.foreach_get('vector', n)
    rows['uv'].append(corners(o))
    rows['at'].append(((v.reshape(-1, 3) + np.array(o.location)) * 1000)[l].reshape(-1, 3, 3))
    rows['normal'].append(n.reshape(-1, 3, 3))
    rows['zone'].append(of_faces(o, 'zone'))
    rows['copy'].append(of_faces(o, 'copy'))
    rows['island'].append(of_faces(o, 'island') + len(names))
    names += [f'{o.name}/{q}' for q in me['islands']]
rows = {k: np.concatenate(v) for k, v in rows.items()}
one = rows.pop('copy') == 0
rows = {k: v[one] for k, v in rows.items()}
used = flat(rows['uv'])
solid = np.linalg.norm(np.cross(rows['at'][:, 1] - rows['at'][:, 0], rows['at'][:, 2] - rows['at'][:, 0]), axis=1) / 2 / 1e6
print(f'\n{used.sum() * 100:.0f}% of the sheet is used')
for k, n in enumerate(names):
    m = rows['island'] == k
    if m.any():
        print(f'  {n}: {math.sqrt(used[m].sum() / solid[m].sum()) * sheet:.0f} texels a metre, {used[m].sum() * 100:.1f}% of the sheet')
np.savez(os.path.abspath('build/uv.npz'), names=np.array(names), sheet=sheet, zones=s['zones'], **rows)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('build/uv.blend'), compress=True)
