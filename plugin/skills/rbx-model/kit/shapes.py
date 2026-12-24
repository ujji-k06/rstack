"""Shape builders for Blender. Lengths are in millimetres, with z up and the front towards +y. Every face also carries its place on the
texture in millimetres, on a named island, so uv.py only has to pack the islands."""
import json
import math
import os
from collections import Counter
from contextlib import contextmanager
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

FRONT, RIGHT, UP = (0, 1, 0), (1, 0, 0), (0, 0, 1)
MIRROR = Matrix.Scale(-1, 4, Vector(RIGHT))  # for repeat(): the other side of a symmetrical thing. Lettering comes out backwards.


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def run(points):
    """How far along a line each of its points is."""
    return np.append(0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1)))


def net(across, along):
    """Places on the texture for a grid of points."""
    return np.stack(np.broadcast_arrays(np.asarray(across, float)[None], np.asarray(along, float)[:, None]), -1)


def spin(degrees, axis=UP, about=(0, 0, 0)):
    """A turn, for repeat()."""
    return Matrix.Translation(about) @ Matrix.Rotation(math.radians(degrees), 4, Vector(axis)) @ Matrix.Translation(-Vector(about))


def smooth(points, n):
    """n points spaced evenly along a curve through the given ones."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    fine = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            for a, b, c, d in zip(p, p[1:], p[2:], p[3:]) for t in np.linspace(0, 1, 24, endpoint=False)]
    fine = np.array(fine + [p[-2]])
    far = run(fine)
    return np.stack([np.interp(np.linspace(0, far[-1], n), far, fine[:, k]) for k in range(p.shape[1])], 1)


def rounded(w, h, r, at=(0, 0), n=3):
    """The outline of a rectangle with rounded corners, n steps to a corner."""
    return [(at[0] + x * (w / 2 - r) + r * math.cos(a), at[1] + y * (h / 2 - r) + r * math.sin(a))
            for q, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in (math.radians(90 * (q + k / n)) for k in range(n + 1))]


def hidden(b, rays=500):
    """The faces that no ray from outside reaches. Only the part's own faces can hide them, so nothing opens up when another part moves.
    Each face is tried from places all over it, a sixtieth of the part apart, because a strip of it may show between two others."""
    tree, step = BVHTree.FromBMesh(b), np.linalg.norm(np.ptp([v.co for v in b.verts], axis=0)) / 60
    k = np.arange(rays) + .5
    z, a = 1 - 2 * k / rays, k * math.pi * (3 - math.sqrt(5))
    ways = [Vector(q) for q in np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)]
    out = []
    for f in b.faces:
        p, q, r = max(([l.vert.co, l.link_loop_next.vert.co, l.link_loop_prev.vert.co] for l in f.loops), key=lambda c: (c[1] - c[0]).length)
        long = (q - p).length
        along, across = (np.linspace(.03, .97, max(2, math.ceil(n / step)) + 1) for n in (long, 2 * f.calc_area() / long))
        near = [w for w in ways if w.dot(f.normal) > .02]
        if not any(tree.ray_cast(p.lerp(q, t).lerp(r, u) + f.normal * 2e-6, w)[0] is None for u in across for t in along for w in near):
            out.append(f)
    return out


class Part:
    """One mesh of the game, with its origin where it turns."""

    def __init__(self, name, origin=(0, 0, 0)):
        self.name, self.origin = name, np.array(origin, float)
        self.at, self.faces, self.uvs, self.zones, self.islands, self.first, self.made = [], [], [], [], [], [], set()

    def face(self, corners, uvs, zone, island):
        """Corners run anticlockwise as seen from outside."""
        n = len(self.at)
        self.at += [tuple(map(float, c)) for c in corners]
        self.faces.append(tuple(range(n, n + len(corners))))
        self.uvs.append([tuple(map(float, q)) for q in uvs])
        self.zones.append(zone)
        self.islands.append(island)
        self.first.append(len(self.first))  # the face it shares its place on the texture with, which is itself until repeat() copies it

    def new(self, island):
        assert island not in self.made, f'{self.name} has two things called {island}, which would share one place on the texture. Name them apart, or build copies with repeat()'
        self.made.add(island)

    @contextmanager
    def repeat(self, *moves):
        """What is built inside this is added again for each matrix, on the same place of the texture. One repeat can hold another."""
        face, corner = len(self.faces), len(self.at)
        yield
        points, new = self.at[corner:], [q[face:] for q in (self.faces, self.uvs, self.zones, self.islands, self.first)]
        for m in moves:
            shift, way = len(self.at) - corner, -1 if m.determinant() < 0 else 1  # a mirrored face runs the other way round
            self.at += [tuple(m @ Vector(p)) for p in points]
            self.faces += [tuple(k + shift for k in f)[::way] for f in new[0]]
            self.uvs += [q[::way] for q in new[1]]
            self.zones += new[2]
            self.islands += new[3]
            self.first += new[4]

    def skin(self, P, U, zone, island, thick=0, inside=None, split=None):
        """A net of points, with a place on the texture for each. Seen from outside, columns run to the right and rows run up. Sheet metal
        and cloth need thick: it adds a lining that far behind, in the zone that inside names, and closes the edges. Their islands end
        in _inside and _edge0 to _edge3."""
        self.new(island)
        P, U = np.asarray(P, float), np.asarray(U, float)
        if split is None:  # each square is cut along its shorter diagonal, and a lining along the same one, or it would poke through
            split = np.linalg.norm(P[:-1, :-1] - P[1:, 1:], axis=2) <= np.linalg.norm(P[:-1, 1:] - P[1:, :-1], axis=2) + 1e-6
        for i, j in np.ndindex(split.shape):
            a, b, c, d = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
            for t in ((a, b, c), (a, c, d)) if split[i, j] else ((a, b, d), (b, c, d)):
                if all(np.linalg.norm(P[t[k]] - P[t[k - 1]]) > 1e-3 for k in range(3)):
                    self.face([P[q] for q in t], [U[q] for q in t], zone, island)
        if thick:
            out, closed = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)), []
            for Q, n in ((P, out), (P.swapaxes(0, 1), out.swapaxes(0, 1))):
                closed.append(np.allclose(Q[0], Q[-1]))
                if closed[-1]:  # a ring
                    n[0] = n[-1] = n[0] + n[-1]
                for end, near in ((0, 1), (-1, -2)):
                    if np.ptp(Q[end], axis=0).max() < 1e-3:  # the tip of a cone
                        n[end] = n[near].sum(0)
            back = P - out / np.linalg.norm(out, axis=2, keepdims=True) * thick
            self.skin(back[:, ::-1], U[:, ::-1], inside or zone, island + '_inside', split=~split[:, ::-1])
            edges = lambda q: (q[0, ::-1], q[::-1, -1], q[-1], q[:, 0])
            for k, (front, rear) in enumerate(zip(edges(P), edges(back))):
                if not closed[k % 2]:
                    self.skin([front, rear], net(run(front), (0, thick)), zone, f'{island}_edge{k}')

    def flat(self, outline, across, up, zone, island, holes=()):
        """A flat face with a straight-edged outline and holes. It faces across x up."""
        self.new(island)
        across, up = unit(across), unit(up)
        rings = [[Vector(p) for p in line] for line in (outline, *holes)]
        every = np.array([p for r in rings for p in r])
        uv = np.stack([every @ across, every @ up], 1)
        for t in tessellate_polygon(rings):
            t = list(t)
            a, b, c = uv[t]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                t.reverse()
            self.face(every[t], uv[t], zone, island)

    def turned(self, runs, sides, base, axis, start, island, first=0, arc=360):
        """A turned part. runs is a list of (kind, zone, [(radius, height), ...]): 'side' unrolls a run into a strip and 'disc' lays it out
        as a disc. The runs go up the outside, in over the top and down the bore, and each begins where the last one ended. Points at
        start are the first of the sides. With several runs each has an island of its own: hub0, hub1 and so on."""
        base, axis, e1 = np.asarray(base, float), unit(axis), unit(start)
        e2 = np.cross(axis, e1)
        turn = np.radians(first + np.linspace(0, arc, sides + 1))
        for k, (kind, zone, line) in enumerate(runs):
            line = np.asarray(line, float)
            P = base + line[:, None, 1:] * axis + line[:, None, :1] * (np.cos(turn)[None, :, None] * e1 + np.sin(turn)[None, :, None] * e2)
            far = run(line)
            if kind == 'side':
                U = net(turn * line[:, 0].max(), far)
            else:
                grows = line[-1, 0] > line[0, 0]
                rho = line[0, 0] + far if grows else line[-1, 0] + far[-1] - far
                U = np.stack([rho[:, None] * np.cos(turn), rho[:, None] * np.sin(turn) * (-1 if grows else 1)], -1)
            self.skin(P, U, zone, f'{island}{k}' if len(runs) > 1 else island)

    def rod(self, path, r, sides, zone, island, ends=(True, True), start=None, turn=0):
        """A round bar or pipe along a line of points. r is one radius or one for each point. ends says which ends are closed: an end that
        sinks into another part needs no lid. The lids' islands end in _end0 and _end1. A long straight one needs a few points on the
        way, because uv.py can only cut it there."""
        p = np.asarray(path, float)
        r = np.broadcast_to(np.asarray(r, float), len(p))
        ahead = np.gradient(p, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1)[:, None]
        side = unit(np.cross(ahead[0], start if start is not None else UP if abs(ahead[0][2]) < .9 else RIGHT))
        phi = math.radians(turn) + np.linspace(0, 2 * math.pi, sides + 1)
        rows = []
        for a, q, rad in zip(ahead, p, r):
            side = unit(side - a * (side @ a))
            rows.append(q + rad * (np.cos(phi)[:, None] * side + np.sin(phi)[:, None] * np.cross(a, side)))
        self.skin(rows, net(np.linspace(0, 2 * math.pi, sides + 1) * r.max(), run(p)), zone, island)
        for on, k, s in ((ends[0], 0, -1), (ends[1], -1, 1)):
            if on:
                e = unit(rows[k][0] - p[k])
                self.flat(rows[k][:-1], e, s * np.cross(ahead[k], e), zone, f'{island}_end{abs(k)}')

    def slab(self, outline, axis, low, high, zone, island, holes=()):
        """An outline given thickness along an axis. Its points are (x, z) for axis y, (x, y) for z and (y, z) for x. The islands end in
        _front for the high side, _back for the low one, and _wall0 for the edge, with the holes after it."""
        A, B, N = (np.array(q, float) for q in dict(y=((-1, 0, 0), UP, FRONT), z=(RIGHT, FRONT, UP), x=(FRONT, UP, RIGHT))[axis])
        loops = []
        for k, line in enumerate([outline, *holes]):
            q = np.asarray(line, float) @ np.stack([abs(A), B])
            a, b = q @ A, q @ B
            anticlockwise = (a * np.roll(b, -1) - np.roll(a, -1) * b).sum() > 0
            loops.append(q if anticlockwise == (k == 0) else q[::-1])
        self.flat(loops[0] + N * high, A, B, zone, island + '_front', [h + N * high for h in loops[1:]])
        self.flat(loops[0] + N * low, -A, B, zone, island + '_back', [h + N * low for h in loops[1:]])
        for k, q in enumerate(loops):
            ring = np.vstack([q, q[:1]])
            self.skin([ring + N * low, ring + N * high], net(run(ring), (low, high)), zone, f'{island}_wall{k}')

    def nut(self, base, axis, start, flats, high, zone, island, bore=0, deep=0, inside=None):
        """A hexagon nut or bolt head with its corners turned off. flats is the size of the spanner. With a bore it has a blind hole, in
        the zone that inside names. The islands end in _flats, _face and _rear, and in _bore and _floor for the hole."""
        base, axis, e1 = np.asarray(base, float), unit(axis), unit(start)
        e2, r, R = np.cross(axis, e1), flats / 2, flats / math.sqrt(3)
        at = lambda rad, deg, h: base + axis * h + rad * (math.cos(math.radians(deg)) * e1 + math.sin(math.radians(deg)) * e2)
        top = lambda q: ((q - base) @ e1, (q - base) @ e2)
        for k in range(6):
            a, u, edge = 60 * k, k * R, high - (R - r) * .6  # 30 degrees, as on a real one
            up0, mid, up1 = at(R, a, edge), at(r, a + 30, high), at(R, a + 60, edge)
            self.face([at(R, a, 0), at(R, a + 60, 0), up1, mid, up0], [(u, 0), (u + R, 0), (u + R, edge), (u + R / 2, high), (u, edge)], zone, island + '_flats')
            for tri in ([up0, mid, at(r, a, high)], [mid, up1, at(r, a + 60, high)]):
                self.face(tri, [top(q) for q in tri], zone, island + '_face')
        P = [[at(q, 30 * k, high) for k in range(13)] for q in (r, bore)]
        self.skin(P, [[top(q) for q in row] for row in P], zone, island + '_face')
        if bore:
            P = [[at(bore, 30 * k, h) for k in range(13)] for h in (high, high - deep)]
            self.skin(P, net(np.radians(30 * np.arange(13)) * bore, (0, deep)), inside or zone, island + '_bore')
            self.flat([at(bore, 30 * k, high - deep) for k in range(12)], e1, e2, inside or zone, island + '_floor')
        self.flat([at(R, 60 * k, 0) for k in range(6)], e1, -e2, zone, island + '_rear')

    def build(self, zones, sharp):
        """The finished mesh in metres round its own origin: joined up, cut into triangles, without the faces nobody can see, and lit as
        if its edges were rounded."""
        b = bmesh.new()
        uv = b.loops.layers.uv.new('UVMap')
        zone, island, copy, mine, first = (b.faces.layers.int.new(q) for q in ('zone', 'island', 'copy', 'mine', 'first'))
        verts = [b.verts.new((np.array(p) - self.origin) / 1000) for p in self.at]
        names = sorted(set(self.islands))
        for k, (f, u, z, i, q) in enumerate(zip(self.faces, self.uvs, self.zones, self.islands, self.first)):
            face = b.faces.new([verts[c] for c in f])
            face[zone], face[island], face[mine], face[first], face.smooth = zones.index(z), names.index(i), k, q, True
            for loop, q in zip(face.loops, u):
                loop[uv].uv = q
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6)
        bmesh.ops.triangulate(b, faces=b.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
        # An island that came out mirrored is turned over, so that lettering reads the right way round.
        size = np.zeros(len(names))
        for f in b.faces:
            p, q, r = (l[uv].uv for l in f.loops)
            size[f[island]] += (q - p).cross(r - p) if f[mine] == f[first] else 0
        for f in b.faces:
            if size[f[island]] < 0:
                for l in f.loops:
                    l[uv].uv.x *= -1
        bmesh.ops.delete(b, geom=hidden(b), context='FACES')
        # Faces that share a place on the texture share one bake. It's taken from the one that has the most left to see.
        left = Counter((f[first], f[mine]) for f in b.faces)
        baked = {q: k for (q, k), n in sorted(left.items(), key=lambda e: (e[1], -e[0][1]))}
        for f in b.faces:
            f[copy] = f[mine] != baked[f[first]]
        me = bpy.data.meshes.new(self.name)
        b.to_mesh(me)
        b.free()
        me['islands'] = names
        o = bpy.data.objects.new(self.name, me)
        o.location = self.origin / 1000
        bpy.context.scene.collection.objects.link(o)
        me.set_sharp_from_angle(angle=math.radians(sharp))
        m = o.modifiers.new('normals', 'WEIGHTED_NORMAL')
        m.mode, m.weight, m.keep_sharp = 'FACE_AREA', 50, True
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
            bpy.ops.object.modifier_apply(modifier='normals')
        return o


def finish(name, parts, zones, sheet=1024, shares={}, sharp=50):
    """Builds the parts and saves build/parts.blend for uv.py, and build/plain.glb in flat colours to lay over the photos.

    zones   what each surface is made of: {name: (colour, roughness, metalness)}, the colour as a picture shows it, from 0 to 1.
    sheet   the size of the texture in pixels.
    shares  how much of the sheet an island gets for its size, as {pattern: share}. An island is named Part/island, and one that no
            pattern matches gets 1. Give more to what the camera gets near, and less to what is deep inside.
    sharp   edges that turn by more than this many degrees are kept sharp."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs('build', exist_ok=True)
    names, s = list(zones), bpy.context.scene
    s['name'], s['sheet'], s['zones'], s['shares'] = name, sheet, json.dumps(zones), json.dumps(shares)
    made = [p.build(names, sharp) for p in parts]
    print()
    for o in made:
        print(f'{o.name}: {len(o.data.polygons)} triangles, {len(o.data["islands"])} islands')
    print(sum(len(o.data.polygons) for o in made), 'triangles in all')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('build/parts.blend'), compress=True)
    for n, (colour, rough, metal) in zones.items():
        m = bpy.data.materials.new(n)
        m.use_backface_culling = True
        look = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs
        look['Base Color'].default_value = (*(q / 12.92 if q <= .04045 else ((q + .055) / 1.055) ** 2.4 for q in colour), 1)
        look['Roughness'].default_value, look['Metallic'].default_value = rough, metal
        for o in made:
            o.data.materials.append(m)
    for o in made:
        o.data.polygons.foreach_set('material_index', np.array([q.value for q in o.data.attributes['zone'].data], 'i4'))
    bpy.ops.export_scene.gltf(filepath='build/plain.glb', export_format='GLB')
