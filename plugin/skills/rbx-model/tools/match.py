"""Fits a camera to a photo from points you know on the model, measures the photo, and lays the model over it.

blender -b --factory-startup --python-exit-code 1 -P match.py -- side.json [front.json ...] folder

A job holds positions in metres on Blender's axes, and pixels counted from the photo's top left:
{"photo": "side.jpg",
 "points": {"front axle": [[0.07, "base", 0.33], [412, 690]], "seat back": [[0, -0.4, 0.82], [655, 512]]},
 "unknown": {"base": 1.6},
 "measure": {"tank top": [[812, 244], "x", 0], "badge": [[530, 300]]},
 "model": "model.glb", "crop": [300, 200, 900, 700], "lens": 85}

points   six or more, spread over the thing and not all on one plane. A symmetrical part gives two. Read each pixel with ruler.py.
unknown  sizes to find, each with a guess. A coordinate can be a name from here or a sum, such as "-base / 2". Something has to stay a
         number, or nothing sets the scale. Jobs in one command share them, so two photos can settle what one can't. The "give or take"
         behind each allows for a pixel of error in what you read.
measure  where a pixel is on the thing, once you name a plane it lies on: here x = 0, the middle. With no plane, it's the spot on the
         model that shows under the pixel.
crop     the piece of the photo to show: left, top, right, bottom.
lens     the photo's focal length on full frame film, for a photo with too few points to settle it. If the file kept it, this prints
         it: magick identify -format '%[EXIF:FocalLengthIn35mmFilm]' side.jpg

Only photo and points are needed. Paths are relative to the job's folder.

Measure from a photo only when its error is under 2 pixels and the lens has a small "give or take". Up to 5 will do for comparing
shapes. A wrong lens can hide behind 3 or 4 pixels and put things out by several times that, so give a photo more points, or fit it
together with another. When the worst points are all on one part, that part sat differently in the photo: fit without it.

The picture shows the photo with a green cross where you put each point and a pink one where the fit puts it. Once there is a model,
it shows the model over the photo and by itself as well."""
import json
import math
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np


def camera(p):
    """Where it stands, the ways right, up and forward in its picture, and its focal length in pixels."""
    x, y, z, yaw, pitch, roll, zoom = p
    F = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    R = np.array([math.sin(yaw), -math.cos(yaw), 0])
    U = np.cross(R, F)
    c, s = math.cos(roll), math.sin(roll)
    return np.array([x, y, z]), c * R + s * U, c * U - s * R, F, math.exp(min(zoom, 30))


def project(p, X, size):
    """Where points land in the photo, and how far each is in front of the camera."""
    C, R, U, F, f = camera(p)
    d = X - C
    w = np.maximum(d @ F, 1e-3)
    return np.stack([size[0] / 2 + f * (d @ R) / w, size[1] / 2 - f * (d @ U) / w], -1), w


def settle(miss, p, ease):
    """Levenberg-Marquardt: walks p to where the squares of miss(p) add up to least. ease is a small step in each number. Returns what
    is left, the numbers, and the give or take in each."""
    r, damp = miss(p), 1e-2
    slope = lambda: np.stack([(miss(p + ease * 1e-5 * (np.arange(len(p)) == k)) - r) / 1e-5 for k in range(len(p))], 1)
    for _ in range(200):
        J = slope()
        A = J.T @ J
        q = p + np.linalg.solve(A + damp * np.diag(np.diag(A) + 1e-9), -J.T @ r) * ease
        s = miss(q)
        if s @ s < r @ r:
            done, p, r, damp = r @ r - s @ s < 1e-9 * (r @ r), q, s, max(damp / 3, 1e-9)
            if done:
                break
        elif damp > 1e9:
            break
        else:
            damp *= 4
    J = slope()
    size = np.maximum(np.linalg.norm(J, axis=0), 1e-12)
    _, s, V = np.linalg.svd(np.vstack([J / size, np.zeros((len(p), len(p)))]), full_matrices=False)
    noise = max(1, math.sqrt(r @ r / max(1, len(r) - len(p))))  # nobody reads a pixel better than to one, however well the fit comes out
    return r @ r, p, noise * np.linalg.norm(V.T / np.maximum(s, 1e-9), axis=1) / size * ease


class Job:
    def __init__(self, path):
        with open(path) as h:
            self.job = json.load(h)
        self.path, self.near = path, lambda p: os.path.join(os.path.dirname(os.path.abspath(path)), p)
        self.photo = stage.read(self.near(self.job['photo']))
        self.size, self.names, self.lens = self.photo.shape[1::-1], list(self.job['points']), self.job.get('lens')
        assert len(self.names) > 5 or self.lens and len(self.names) > 3, f'{path}: the fit needs six points, or four and a lens'
        self.P = np.array([self.job['points'][n][1] for n in self.names], float)

    def places(self, sizes):
        return np.array([[eval(q, {}, sizes) if isinstance(q, str) else q for q in self.job['points'][n][0]] for n in self.names], float)

    def miss(self, p, X, use=slice(None)):
        out = (project(p, X, self.size)[0] - self.P)[use].ravel()
        return np.append(out, (p[6] - math.log(self.lens / 36 * max(self.size))) * 60) if self.lens else out

    def fits(self, sizes):
        """Every place the camera could be, best first. It starts from all round the model, because a poor start ends in the wrong one.
        Points with a size still to find are left for later when there are six without."""
        X = self.places(sizes)
        sure = np.array([not any(isinstance(q, str) for q in self.job['points'][n][0]) for n in self.names])
        if sure.sum() < 6:
            sure[:] = True
        mid, reach = X.mean(0), np.linalg.norm(X - X.mean(0), axis=1).max()
        self.ease = np.array([reach, reach, reach, .1, .1, .1, .5])
        starts = [(math.radians(az), math.radians(el), zoom) for az in range(0, 360, 45) for el in (5, 35) for zoom in (1, 2.5, 6)]
        return sorted((settle(lambda p: self.miss(p, X, sure), np.array([*(mid + reach * zoom * 2 * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])),
                                                                          a + math.pi, -e, 0, math.log(self.size[0] * zoom)]), self.ease) for a, e, zoom in starts), key=lambda q: q[0])


import bpy
from mathutils import Matrix, Vector
import stage

*paths, folder = sys.argv[sys.argv.index('--') + 1:]
jobs = [Job(p) for p in paths]
guess = {k: v for j in jobs for k, v in j.job.get('unknown', {}).items()}
fits, n = [j.fits(guess) for j in jobs], 7 * len(jobs)
if guess:
    every = lambda p: np.concatenate([j.miss(p[7 * i:7 * i + 7], j.places(dict(zip(guess, p[n:])))) for i, j in enumerate(jobs)])
    ease = np.concatenate([j.ease for j in jobs] + [[max(abs(v), .01) * .1 for v in guess.values()]])
    _, found, spread = min((settle(every, np.concatenate([f[k][1] for f in fits] + [list(guess.values())]), ease) for k in range(8)), key=lambda q: q[0])
else:
    found, spread = (np.concatenate([f[0][k] for f in fits]) for k in (1, 2))
sizes = dict(zip(guess, found[n:].tolist()))
print()
reach = max(np.ptp(j.places(sizes), axis=0).max() for j in jobs)
lost = [k for k, q in zip(sizes, spread[n:]) if q > reach]
if lost:
    print(f"{', '.join(lost)} can't be found from this. Give a real length as a number, add a photo from another side, or check that a point uses it")
    sys.exit(1)
for k, q in zip(sizes, spread[n:]):
    print(f'found {k} = {sizes[k]:.4f} m, give or take {q:.4f}')


def show(j, p, loose):
    job, size, X = j.job, j.size, j.places(sizes)
    put, depth = project(p, X, size)
    C, R, U, F, f = camera(p)
    off = np.linalg.norm(put - j.P, axis=1)
    mm = off * depth / f * 1000
    lens = f / max(size) * 36
    print(f"\n{j.path}: error {math.sqrt((off ** 2).mean()):.1f} px or {math.sqrt((mm ** 2).mean()):.1f} mm, camera at {', '.join(f'{q:.2f}' for q in C)}, lens {lens:.0f} mm, give or take {lens * loose[6]:.1f}")
    for k in np.argsort(-off):
        print(f'  {j.names[k]}: {off[k]:.1f} px, {mm[k]:.1f} mm')
    x0, y0, x1, y1 = job.get('crop', (0, 0, *size))
    wide = x1 - x0 > y1 - y0
    zoom = (1200 if wide else 800) / (x1 - x0)
    w, h = round((x1 - x0) * zoom), round((y1 - y0) * zoom)
    at = np.clip(((np.arange(h) + .5) / zoom + y0).astype(int), 0, size[1] - 1), np.clip(((np.arange(w) + .5) / zoom + x0).astype(int), 0, size[0] - 1)
    shown = [j.photo[np.ix_(*at)][:, :, :3]]
    if 'model' in job:
        stage.load(j.near(job['model']))
    for n, ((u, v), *plane) in job.get('measure', {}).items():
        ray = F + (u - size[0] / 2) / f * R - (v - size[1] / 2) / f * U
        if plane:
            k = 'xyz'.index(plane[0])
            spot = C + ray * (plane[1] - C[k]) / ray[k]
        else:
            hit, spot, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(C), Vector(ray).normalized())
            assert hit and 'model' in job, f'{n}: no model under that pixel. Name a plane it lies on'
        print(f"measured {n}: {', '.join(f'{q:.3f}' for q in spot)}")
    if 'model' in job:
        stage.light()
        stage.cycles()
        s, c = bpy.context.scene, bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        s.collection.objects.link(c)
        s.camera = c
        c.matrix_world = Matrix.Translation(C) @ Matrix((R, U, -F)).transposed().to_4x4()
        c.data.sensor_fit, c.data.sensor_width, c.data.clip_start, c.data.clip_end = 'HORIZONTAL', 36, .01, 1e5
        c.data.lens = f / (x1 - x0) * 36
        # The camera takes the crop alone, so its middle moves over to where the photo's was.
        c.data.shift_x, c.data.shift_y = ((x0 + x1) / 2 - size[0] / 2) / (x1 - x0), (size[1] / 2 - (y0 + y1) / 2) / (x1 - x0)
        bpy.data.objects['sun'].rotation_euler = stage.out_of(math.degrees(math.atan2(-F[0], -F[1])) - 40, 45).to_track_quat('Z', 'Y').to_euler()
        r = s.render
        r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.image_settings.color_mode = w, h, 100, True, 'RGBA'
        model = stage.shoot()
        a = model[:, :, 3:]
        shown += [shown[0] * (1 - a / 2) + model[:, :, :3] * a / 2, model[:, :, :3] * a + .35 * (1 - a)]
    for spots, colour in ((j.P, (0, 1, 0)), (put, (1, 0, 1))):
        for u, v in ((spots - (x0, y0)) * zoom).round().astype(int):
            for dy, dx in [(k, 0) for k in range(-7, 8)] + [(0, k) for k in range(-7, 8)]:
                if 0 <= v + dy < h and 0 <= u + dx < w:
                    for picture in shown[:2]:
                        picture[v + dy, u + dx] = colour
    sheet = (np.vstack if wide else np.hstack)(shown)
    stage.save(np.dstack([sheet, np.ones(sheet.shape[:2])]), folder, 'match_' + os.path.splitext(os.path.basename(j.path))[0])


for i, j in enumerate(jobs):
    show(j, found[7 * i:7 * i + 7], spread[7 * i:7 * i + 7])
