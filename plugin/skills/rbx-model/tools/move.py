"""Moves parts of a GLB to the other end of their travel, lists every place where they cut into something on the way, and writes the
GLB as it ends up.

blender -b --factory-startup --python-exit-code 1 -P move.py -- model.glb moved.glb Door:turn:0,0,-95 Pin:slide:0,-0.06,0 Seal:gone

turn   degrees about Blender's x, y and z, through the part's own origin.
slide  metres along them.
gone   takes the part away, to see what is behind it.

Places that already touch before the move aren't listed. A part that turns in a seat still shows up there, and that's fine. To see a
place, run this again with that much of the travel and give look.py its --at and --size.

What one command names moves together. When things happen in turn, such as a pin and then a lever, run it once for each and start from
the file that the last one wrote. Look at the new file with check.py and look.py as well."""
import math
import sys
import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

path, out, *moves = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
todo = []
for name, kind, *by in (m.split(':') for m in moves):
    o = bpy.data.objects[name]
    if kind == 'gone':
        for q in [*o.children_recursive, o]:
            bpy.data.objects.remove(q)
    else:
        assert kind in ('turn', 'slide'), f'{kind} is not turn, slide or gone'
        todo.append((o, o.matrix_basis.copy(), kind, Vector(map(float, by[0].split(',')))))
shown = [o for o in bpy.context.scene.objects if o.type == 'MESH']
moving = [o for o in shown if any(o in (q, *q.children_recursive) for q, *_ in todo)]


def go(share):
    """Puts every part this share of the way along."""
    for o, rest, kind, by in todo:
        o.matrix_basis = rest
        bpy.context.view_layer.update()
        at = o.matrix_world.to_translation()
        o.matrix_world = (Matrix.Translation(by * share) if kind == 'slide' else Matrix.Translation(at) @ Euler([math.radians(q) * share for q in by]).to_matrix().to_4x4() @ Matrix.Translation(-at)) @ o.matrix_world
    bpy.context.view_layer.update()


def solid(o):
    """The part's corners and faces, joined up. A part that moves is drawn in by a hair, so that it's clear of what it lies against and
    still meets what it shares a side with."""
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
    b.normal_update()
    b.verts.index_update()
    return np.array([p.co - p.normal * (size / 1e4 if o in moving else 0) for p in b.verts]), np.array([[p.index for p in f.verts] for f in b.faces])


def stand(o):
    """The part's faces where it stands now, and the tree that finds what crosses them."""
    m = np.array(o.matrix_world)
    v = own[o][0] @ m[:3, :3].T + m[:3, 3]
    return v[own[o][1]], BVHTree.FromPolygons(v.tolist(), own[o][1].tolist())


def cuts(a, b):
    """Where the faces of two parts cross, a spot for each pair of faces."""
    pairs = np.array(at[a][1].overlap(at[b][1]), int).reshape(-1, 2)
    p, q = at[a][0][pairs[:, 0]], at[b][0][pairs[:, 1]]
    total, n = np.zeros((len(pairs), 3)), np.zeros(len(pairs))
    long, dot = lambda v: np.linalg.norm(v, axis=1), lambda v, w: np.sum(v * w, 1)
    for s, t in ((p, q), (q, p)):  # the edges of one that go through the other
        e, f = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        area = long(np.cross(e, f))
        for i in range(3):
            d, r = s[:, i - 2] - s[:, i], s[:, i] - t[:, 0]
            h, g = np.cross(d, f), np.cross(r, e)
            u, v, k = (dot(x, y) / dot(e, h) for x, y in ((r, h), (d, g), (f, g)))
            # How far that is from the sides of the face and from the ends of the edge. Nothing means that they only touch.
            deep = np.min([u * area / long(f), v * area / long(e), (1 - u - v) * area / long(f - e), np.minimum(k, 1 - k) * np.abs(dot(e, h)) / area], 0)
            hit = deep > size / 1e6
            total[hit] += (s[:, i] + d * k[:, None])[hit]
            n += hit
    return total[n > 0] / n[n > 0, None]


np.seterr(divide='ignore', invalid='ignore')  # an edge that runs along a face never meets it
size = np.linalg.norm(np.ptp([o.matrix_world @ Vector(c) for o in shown for c in o.bound_box], axis=0))
own = {o: solid(o) for o in shown}
at = {o: stand(o) for o in shown}
steps = 1
for o, _, kind, by in todo:
    arm = max(np.linalg.norm(at[q][0] - np.array(o.matrix_world.translation), axis=2).max() for q in moving)
    far = by.length if kind == 'slide' else math.radians(by.length) * arm
    thin = min(min(q.dimensions) for q in moving)
    steps = max(steps, int(np.clip(4 * far / max(thin, 1e-9), 12, 1000)))  # a quarter of the thinnest part at a time jumps over nothing
rest, met = {}, {}
for k in range(steps + 1) if todo else ():
    go(k / steps)
    at.update({o: stand(o) for o in moving})
    for i, a in enumerate(moving):
        for b in [o for o in shown if o not in moving[:i + 1]]:
            spots, back = cuts(a, b), b.matrix_world.inverted()  # on b's own axes, where what touches at rest stays put
            if k == 0:
                rest[a, b] = KDTree(len(spots))
                for n, p in enumerate(spots):
                    rest[a, b].insert(back @ Vector(p), n)
                rest[a, b].balance()
            places = {}
            for p in spots:
                near = rest[a, b].find(back @ Vector(p))[2]
                if near is None or near > size / 200:
                    places.setdefault((a.name, b.name, *(p / size * 20).round()), []).append(p)
            for place, found in places.items():
                if len(found) > met.get(place, (0,))[0]:
                    met[place] = len(found), k, np.mean(found, 0)
worst = []
for (a, b, *_), (n, k, p) in sorted(met.items(), key=lambda q: -q[1][0]):
    if all((a, b) != w[:2] or np.linalg.norm(p - w[4]) > size / 10 for w in worst):  # one line for each place, however wide
        worst.append((a, b, n, k, p))
print()
for a, b, n, k, p in worst:
    print(f"{a} cuts into {b} at {k / steps:.0%} of the way, {n} pairs of faces: --at {','.join(f'{q:.3f}' for q in p)} --size {size / 10:.2g}")
if todo and not worst:
    print('nothing cuts into anything that it did not already touch')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
