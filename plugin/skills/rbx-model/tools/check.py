"""Checks a GLB against what Roblox takes, and finds every spot where the game would show a hole.

blender -b --factory-startup --python-exit-code 1 -P check.py -- model.glb [--studs 3.571] [--below] [--apart] [--skip Leaves,Glass]

--studs  how many studs the game gives a metre. It's 3.571 unless you say, which is Roblox's own scale.
--below  looks for holes from underneath as well, for anything that can be picked up, tipped over or stood under.
--apart  looks for holes in each part by itself, for a file of separate props or levels that share one spot.
--skip   parts that the search for holes leaves out, such as leaves on single cards.

Positions are in metres on Blender's axes. Exits 1 when there is a problem. Give look.py the --at, --from and --size of a hole to see it.
Small openings are holes a few pixels wide with the whole model on screen. They aren't problems, but most are real gaps that a close
camera shows, and a closed prop can have none."""
import argparse
import math
import os
import sys
from collections import Counter
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from glb import Glb
from stage import out_of

RAYS = 20000  # for each of the views
LEAST = 10  # a hole that fewer rays hit is a small opening
arg = argparse.ArgumentParser(prog='check.py')
arg.add_argument('model')
arg.add_argument('--studs', type=float, default=1 / .28)
arg.add_argument('--below', action='store_true')
arg.add_argument('--apart', action='store_true')
arg.add_argument('--skip', default='')
arg = arg.parse_args(sys.argv[sys.argv.index('--') + 1:])


def size_of(data):
    path = os.path.join(bpy.app.tempdir, 'picture')
    with open(path, 'wb') as h:
        h.write(data)
    image = bpy.data.images.load(path)
    size = tuple(image.size)
    bpy.data.images.remove(image)
    return size


def cross(p):
    return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])


def holes(shapes):
    """Looks from all round. A ray that meets the back of a face first would go straight through it in the game."""
    start = np.cumsum([0] + [len(v) for _, v, _ in shapes])
    V, F = np.concatenate([v for _, v, _ in shapes]), np.concatenate([f + n for (_, _, f), n in zip(shapes, start)])
    own = [name for name, _, f in shapes for _ in f]
    mid, far = (V.min(0) + V.max(0)) / 2, float(np.linalg.norm(np.ptp(V, axis=0)))
    V = V - mid  # near the origin, where a small prop far out in the file keeps its precision
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    cell, found, seen, hits = far / 40, Counter(), {}, 0
    for el in (2, 14, 32, 58, 88) + ((-20, -50, -88) if arg.below else ()):
        for az in range(0, 360, 24 if abs(el) < 80 else 360):
            out = out_of(az + el, el)
            x = Vector((math.cos(math.radians(az + el)), -math.sin(math.radians(az + el)), 0))
            y = out.cross(x)
            flat = V @ np.array([x, y]).T
            a, b = np.abs(flat).max(0)
            step = math.sqrt(max(4 * a * b, 1e-12) / RAYS)
            for i in np.arange(-a + step / 2, a, step):
                row = out * far + x * i
                for k in np.arange(-b + step / 2, b, step):
                    p, n, f, _ = tree.ray_cast(row + y * k, -out)
                    if p is None:
                        continue
                    hits += 1
                    if n.dot(out) > -.02 or any(m.dot(out) > 0 for _, m, _, _ in tree.find_nearest_range(p, far * 1e-6)):
                        continue  # the front of a face, or a card made of two
                    place = (own[f], *(round(q / cell) for q in p))
                    found[place] += 1
                    seen.setdefault(place, (p, az + el, el))
    worst = []
    for place, n in found.most_common():
        p, *way = seen[place]
        if all(place[0] != name or (p - q).length > far / 10 for _, name, q, _ in worst):  # one line for each hole, however wide
            worst.append((n, place[0], p, way))
    print(f'\n{hits} rays, {sum(found.values())} of them on the back of a face', end='')
    return [(n, name, (np.array(p) + mid).round(3).tolist(), [way[0] % 360, way[1]], far / 20) for n, name, p, way in worst]


model = Glb(arg.model)
problems, parts, shapes, sizes = [], [], [], {}
for i, im in enumerate(model.json.get('images', [])):
    start, v = model.span(im['bufferView'])
    sizes[i] = size_of(model.blob[start:start + v['byteLength']])
    if max(sizes[i]) > 4096:
        problems.append(f"picture {im.get('name', i)} is {sizes[i][0]} x {sizes[i][1]}, and 4096 is the most")
if 'KHR_texture_transform' in model.json.get('extensionsUsed', []):
    problems.append('a material moves or scales its texture, which is lost on the way. Do it in the UVs')
for p in model.parts():
    name, f, m = p['name'], p['f'], p['material']
    say = lambda text: problems.append(f'{name}: {text}')
    turn = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ p['at'][:3, :3]  # to Blender's axes
    v = p['v'] @ turn.T + np.array([p['at'][0, 3], -p['at'][2, 3], p['at'][1, 3]])
    if np.linalg.det(turn) < 0:
        say('mirrored by a negative scale. Apply the scale in Blender')
        f = f[:, ::-1]
    face = cross(v[f])
    area = np.linalg.norm(face, axis=1) / 2
    size = np.ptp(v, axis=0)
    solid = area > 1e-9 * max(size) ** 2
    if len(f) > 20000:
        say(f'{len(f)} triangles, and a mesh can have 20000')
    if max(size) * arg.studs > 2048:
        say(f'{max(size) * arg.studs:.0f} studs long, and a part can have 2048')
    if (~solid).any():
        say(f'{(~solid).sum()} faces with no area')
    if p['n'] is not None:
        n = (p['n'] @ np.linalg.inv(turn))[f][solid]
        wrong = (n * face[solid][:, None]).sum(2) < -.4 * np.linalg.norm(n, axis=2) * area[solid][:, None]  # past about 100 degrees
        if wrong.any():
            say(f'{wrong.any(1).sum()} faces lit from behind, because a normal points into them')
    line = dict(name=name, triangles=len(f), size=size, material=m.get('name'), sharp='')
    look = m.get('pbrMetallicRoughness', {})
    sheet = look.get('baseColorTexture') or m.get('normalTexture')
    if p['uvs'] > 1:
        say(f"{p['uvs']} UV maps, and Roblox reads one")
    if sheet and p['uv'] is None:
        say('a texture and no UV map')
    elif sheet:
        uv = p['uv']
        if uv.min() < -1e-4 or uv.max() > 1 + 1e-4:
            say(f'UVs from {uv.min():.2f} to {uv.max():.2f}, and they must stay inside 0 to 1')
        w, h = sizes[model.json['textures'][sheet['index']]['source']]
        t = uv[f] * (w, h)
        a, b = (t[:, 1] - t[:, 0]).T, (t[:, 2] - t[:, 0]).T
        flat = np.abs(a[0] * b[1] - a[1] * b[0]) / 2
        if (flat[solid] < 1e-3).any():
            say(f'{(flat[solid] < 1e-3).sum()} faces squeezed to a point or a line on the texture')
        d = np.sqrt(flat[solid] / area[solid])
        order = np.argsort(d)
        share = np.cumsum(area[solid][order]) / area[solid].sum()
        low, mid = (float(d[order][min(np.searchsorted(share, q), len(d) - 1)]) for q in (.05, .5))
        # One texel fills one pixel at this many studs, on a screen 1080 pixels high through Roblox's 70 degree lens.
        line['sharp'] = f', {mid:.0f} px/m, lowest {low:.0f}, sharp from {771 / max(mid, .01) * arg.studs:.1f} studs'
    parts.append(line)
    shapes.append((p['node'], v, f[solid]))
left = [s for s in shapes if s[0] not in arg.skip.split(',')]
groups = [[s for s in left if s[0] == n] for n in dict.fromkeys(s[0] for s in left)] if arg.apart else [left] if left else []
found = sorted((h for group in groups for h in holes(group)), reverse=True)
for name, n in Counter(h[1] for h in found if h[0] >= LEAST).items():
    problems.append(f'{name}: {n} holes, where the game leaves out the back of a face')
every = np.concatenate([v for _, v, _ in shapes])
by = lambda q, k=1, d=3: ' x '.join(f'{n * k:.{d}f}' for n in q)
print(f"\n{sum(p['triangles'] for p in parts)} triangles in {len(parts)} parts, {by(np.ptp(every, axis=0))} m, {by(np.ptp(every, axis=0), arg.studs, 2)} studs")
for p in parts:
    print(f"  {p['name']}: {p['triangles']} triangles, {by(p['size'])} m, {p['material'] or 'no material'}{p['sharp']}")
print('pictures: ' + (', '.join(f"{im.get('name', i)} {sizes[i][0]}x{sizes[i][1]}" for i, im in enumerate(model.json.get('images', []))) or 'none'))
if found:
    print('holes, worst first:')
listed = [h for i, h in enumerate(found) if sum(q[1] == h[1] for q in found[:i]) < 3][:12]
for n, name, at, way, wide in listed:
    print(f"  {name}: {n} rays, --at {','.join(map(str, at))} --from {','.join(map(str, way))} --size {wide:.2g}")
if len(listed) < len(found):
    print(f'  and {len(found) - len(listed)} more')
print(f'{len(problems)} problems, {sum(h[0] < LEAST for h in found)} small openings')
for p in problems:
    print('  ' + p)
sys.exit(1 if problems else 0)
