"""The painter that paint.py uses. It works out every texel from its place on the model, in millimetres, so a stripe runs on across parts
and dirt gathers where it would. Colours are as a picture shows them, from 0 to 1. A sheet of 1024 or 2048 takes about 20 seconds and
700 MB of memory, and one of 4096 four times that."""
import json
import os
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def step(low, high, x):
    """0 below low and 1 above high, with a soft change between them."""
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def spread(values, known, rounds):
    """Carries what is known outwards, a pixel a round. Returns the values and what is known by then."""
    values, (high, wide) = values.copy(), known.shape
    for _ in range(rounds):
        edge = ~known & (np.roll(known, 1, 0) | np.roll(known, -1, 0) | np.roll(known, 1, 1) | np.roll(known, -1, 1))
        j, i = np.nonzero(edge)
        if not len(j):
            break
        total, weight = 0, 0
        for down, right in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            near = (j + down) % high, (i + right) % wide
            total, weight = total + values[near] * known[near][:, None], weight + known[near]
        values[j, i], known = total / weight[:, None], known | edge
    return values, known


class Sheet:
    """Every texel in use, as one long list. For each of them:

    P, N     its place in millimetres and the way it faces
    shade    how open its spot is, from 0 deep in a corner to 1 in the open
    worn     1 on an outer edge, which hands and tools reach first, and 0 away from it
    color, rough, metal, height   what you paint. It starts as each zone's own look. height is in millimetres and ends up in the normal map."""

    def __init__(self):
        layout, bakes = (dict(np.load(f'build/{n}.npz')) for n in ('uv', 'bakes'))
        S = self.wide = bakes['normal'].shape[0]
        self.over, self.names, self.zones = S // int(layout['sheet']), layout['names'].tolist(), json.loads(str(layout['zones']))
        # The triangle over each texel. Texels up to three quarters of a pixel outside are taken in too.
        owner, best = np.full((S, S), -1, 'i4'), np.full((S, S), -.75, 'f4')
        place, normal = (np.zeros((S, S, 3), 'f4') for _ in range(2))
        for i, p in enumerate(layout['uv'] * S * (1, -1) + (0, S)):
            (x0, y0), (x1, y1) = (np.clip(q, 0, S).astype(int) for q in (np.floor(p.min(0) - 1), np.ceil(p.max(0) + 1)))
            q = np.stack(np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5), -1)
            sides = [(p[(k + 1) % 3], p[(k + 2) % 3] - p[(k + 1) % 3]) for k in range(3)]
            w = np.stack([d[0] * (q[..., 1] - c[1]) - d[1] * (q[..., 0] - c[0]) for c, d in sides], -1)
            area = sides[0][1][0] * sides[1][1][1] - sides[0][1][1] * sides[1][1][0]
            if abs(area) < 1e-9:
                continue
            inside = (w * np.sign(area) / [max(np.hypot(*d), 1e-6) for _, d in sides]).min(-1)
            win = inside > best[y0:y1, x0:x1]
            best[y0:y1, x0:x1][win], owner[y0:y1, x0:x1][win] = inside[win], i
            w = w[win] / area
            place[y0:y1, x0:x1][win], normal[y0:y1, x0:x1][win] = w @ layout['at'][i], w @ layout['normal'][i]
        self.used = owner >= 0
        tri = owner[self.used]
        self.P, self.N = place[self.used], normal[self.used] / np.maximum(np.linalg.norm(normal[self.used], axis=1), 1e-6)[:, None]
        # The bakes stop at the edge of each island, and the texels in use go a little further.
        known = bakes['normal'][..., 2] > .02
        shade, _ = spread(bakes['ao'].astype('f4'), known, 3)
        self.bumps, near = spread(bakes['normal'].astype('f4') * 2 - 1, known, 3)
        self.bumps[~near], shade[~near] = (0, 0, 1), 1
        self.shade = shade[self.used][:, 0]
        self.worn = step(.06, .3, np.linalg.norm(self.bumps[self.used][:, :2], axis=1)) * step(.75, .92, self.shade)
        self.island, zone = layout['island'][tri], layout['zone'][tri]
        a, b = (layout['uv'][:, k] - layout['uv'][:, 0] for k in (1, 2))
        u, v = (layout['at'][:, k] - layout['at'][:, 0] for k in (1, 2))
        flat, solid = (np.bincount(layout['island'], q, len(self.names)) for q in (np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]), np.linalg.norm(np.cross(u, v), axis=1)))
        self.dense = np.sqrt(flat / np.maximum(solid, 1e-9)) * S  # texels a millimetre, for each island
        look = np.array([[*colour, rough, metal] for colour, rough, metal in self.zones.values()], 'f4')[zone]
        self.color, self.rough, self.metal, self.height, self.of = look[:, :3].copy(), look[:, 3].copy(), look[:, 4].copy(), np.zeros(len(tri), 'f4'), zone
        self.dice = np.random.default_rng(3).random((64, 64, 64)).astype('f4')

    def zone(self, *names):
        """The texels made of these."""
        return np.isin(self.of, [list(self.zones).index(n) for n in names])

    def on(self, *names):
        """The texels of these islands, which are named Part/island. A * at the end stands for any ending."""
        found = [k for k, n in enumerate(self.names) if any(n == w or w[-1] == '*' and n.startswith(w[:-1]) for w in names)]
        assert found, f'no island is called {names}. There are {self.names}'
        return np.isin(self.island, found)

    def noise(self, size, octaves=1):
        """Lumps about `size` millimetres across, from 0 to 1. More octaves add finer ones."""
        total = 0
        for o in range(octaves):
            q = self.P * (2 ** o / size) + 11.7 * o
            i = np.floor(q).astype('i4')
            f = q - i
            f = f * f * (3 - 2 * f)
            for c in np.ndindex(2, 2, 2):
                w = np.prod([f[:, k] if c[k] else 1 - f[:, k] for k in range(3)], 0)
                total = total + w * self.dice[tuple((i[:, k] + c[k]) % 64 for k in range(3))] * .5 ** o
        return total / (2 - .5 ** (octaves - 1))

    def picture(self, path, width, where, x, y):
        """A drawing `width` millimetres wide, read at x, y millimetres from its top left corner by the texels in `where`. It's black
        everywhere else, so draw in white on black and use each channel as a mask."""
        im, k = Image.open(path).convert('RGB'), float(np.median(self.dense[self.island[where]]))
        w, h = max(2, round(width * k)), max(2, round(width * k * im.height / im.width))
        im = np.pad(np.asarray(im.resize((w, h), Image.Resampling.BOX if w < im.width else Image.Resampling.BICUBIC), 'f4') / 255, ((1, 2), (1, 2), (0, 0)))
        x, y = np.clip(x[where] * k + .5, 0, w + 1.99), np.clip(y[where] * k + .5, 0, h + 1.99)
        i, j = x.astype(int), y.astype(int)
        f, g = (x - i)[:, None], (y - j)[:, None]
        out = np.zeros((len(self.P), 3), 'f4')
        out[where] = (im[j, i] * (1 - f) + im[j, i + 1] * f) * (1 - g) + (im[j + 1, i] * (1 - f) + im[j + 1, i + 1] * f) * g
        return out

    def lay(self, mask, color, rough=None, metal=None):
        """Puts a colour over what is there, as thickly as the mask says."""
        mask = np.asarray(mask, 'f4')
        self.color += (np.asarray(color, 'f4') - self.color) * mask[:, None]
        if rough is not None:
            self.rough += (rough - self.rough) * mask
        if metal is not None:
            self.metal += (metal - self.metal) * mask

    def flat(self, values):
        out = np.zeros((self.wide, self.wide, values.shape[-1] if values.ndim > 1 else 1), 'f4')
        out[self.used] = values if values.ndim > 1 else values[:, None]
        return out

    def small(self, values):
        """Down to the sheet's size without the texels that hold nothing, and carried on 16 pixels past each island, or the smaller
        copies that Roblox makes would pull in the background."""
        n = self.wide // self.over
        cut = lambda q: q.reshape(n, self.over, n, self.over, -1).mean((1, 3))
        weight = cut(self.used[..., None].astype('f4'))
        known, values = weight[..., 0] > 0, cut(values * self.used[..., None]) / np.maximum(weight, 1e-6)
        out, near = spread(values, known, 16)
        return np.where(near[..., None], out, values[known].mean(0))

    def save(self):
        """Writes the four maps to textures/."""
        raised, scale = spread(self.flat(self.height), self.used, 3)[0][..., 0], self.flat(self.dense[self.island])[..., 0]
        slope = self.bumps[..., :2] / np.maximum(self.bumps[..., 2:], .2) * self.used[..., None]
        slope[..., 0] -= (np.roll(raised, -1, 1) - np.roll(raised, 1, 1)) / 2 * scale
        slope[..., 1] -= (np.roll(raised, 1, 0) - np.roll(raised, -1, 0)) / 2 * scale
        bumps = np.concatenate([np.clip(slope, -1.5, 1.5), np.ones((*slope.shape[:2], 1), 'f4')], -1)
        bumps = self.small(bumps / np.linalg.norm(bumps, axis=-1, keepdims=True))
        bumps /= np.linalg.norm(bumps, axis=-1, keepdims=True)
        color = np.clip(self.color, 0, 1)
        light = self.small(self.flat(np.where(color <= .04045, color / 12.92, ((color + .055) / 1.055) ** 2.4)))  # colours mix as light
        color = np.where(light <= .0031308, light * 12.92, 1.055 * np.maximum(light, 1e-6) ** (1 / 2.4) - .055)
        os.makedirs('textures', exist_ok=True)
        for name, m in dict(color=color, normal=bumps / 2 + .5, roughness=self.small(self.flat(np.clip(self.rough, .08, 1))), metalness=self.small(self.flat(self.metal))).items():
            m = np.clip(m * 255 + .5, 0, 255).astype('u1')
            Image.fromarray(m if m.shape[-1] == 3 else m[..., 0]).save(f'textures/{name}.png', optimize=True)
        print('saved four maps in textures')
