"""Packs a GLB into one .rbxm that uploads nothing. It holds the meshes and pictures as text, and builds the model from them when
Play starts, so anyone can look at it in Studio before a single asset exists.

python3 -I pack.py model.glb out.rbxm [--studs 3.571] [--name "Fire engine"]

--studs is how many studs the game gives a metre. It's 3.571 unless you say, which is Roblox's own scale. Needs Python 3.14, numpy, Pillow and rojo."""
import argparse
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
from compression import zstd
from xml.sax.saxutils import escape
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import numpy as np
from PIL import Image
from glb import Glb

arg = argparse.ArgumentParser()
arg.add_argument('model')
arg.add_argument('out')
arg.add_argument('--studs', type=float, default=1 / .28)
arg.add_argument('--name')
arg = arg.parse_args()
name = arg.name or os.path.splitext(os.path.basename(arg.model))[0]
# A picture made in Studio holds 1024 pixels a side, so a larger sheet is cut into four tiles and the meshes with it. All of them
# share one budget of about 80 MB, less when Studio is busy: the first of these plans to stay under ROOM is used. Each is the tiles
# along a side, and the most pixels in a tile of the colour and of the other maps.
PLANS = [(2, 1024, 1024), (2, 1024, 512), (2, 1024, 256), (2, 512, 256), (1, 1024, 512), (1, 1024, 256), (1, 512, 256), (1, 256, 128)]
ROOM = 56 * 2 ** 20
LAP = 1 / 256  # how far a tile reaches past its quarter, so that nothing bleeds in from its far edge
PIECE = 180000  # a StringValue holds 200,000 characters
MAPS = ('ColorMap', 'NormalMap', 'RoughnessMap', 'MetalnessMap')


def columns(a):
    """Each column as 16 bit steps from the row above, low bytes first and then the high ones."""
    a = np.rint(a).astype('i8')
    assert a.min() >= 0 and a.max() < 65536
    d = np.diff(a, axis=0, prepend=0) % 65536
    return b''.join((c % 256).astype('u1').tobytes() + (c // 256).astype('u1').tobytes() for c in d.T)


def clip(t, axis, edge, above):
    """Keeps the side of the triangles past an edge of the sheet. Each row is three corners of xyz, normal and UV."""
    side = (t[:, :, axis] > edge) == above
    count = side.sum(1)

    def turned(n, lone):
        """The triangles with n corners inside, turned so that the lone one is first."""
        m, k = t[count == n], lone[count == n].argmax(1)
        return (m[np.arange(len(m)), (k + i) % 3] for i in range(3))

    def at(p, q):
        r = p + (q - p) * ((edge - p[:, axis]) / (q[:, axis] - p[:, axis]))[:, None]
        r[:, axis] = edge
        return r

    a, b, c = turned(1, side)
    d, e, f = turned(2, ~side)
    de, df = at(d, e), at(d, f)
    return np.concatenate([t[count == 3], np.stack([a, at(a, b), at(a, c)], 1), np.stack([de, e, f], 1), np.stack([de, f, df], 1)])


def pictures(m):
    """A material's four maps as arrays of 8 bit planes. One it lacks is a flat picture of the plain value."""
    look = m.get('pbrMetallicRoughness', {}) if m else dict(baseColorFactor=(.3, .3, .3, 1), metallicFactor=0, roughnessFactor=.7)

    def find(t):
        im = t and Image.open(io.BytesIO(model.picture(t['index']))).convert('RGBA')
        return im and np.asarray(im.resize((max(im.size),) * 2) if im.width != im.height else im)

    flat = lambda *v: np.full((8, 8, len(v)), v, 'f8').round().astype('u1')
    colour, both, normal = find(look.get('baseColorTexture')), find(look.get('metallicRoughnessTexture')), find(m.get('normalTexture'))
    tint, clear = np.array(look.get('baseColorFactor', (1, 1, 1, 1)), float), m.get('alphaMode', 'OPAQUE') != 'OPAQUE'
    tint[:3] = np.where(tint[:3] <= .0031308, tint[:3] * 12.92, 1.055 * tint[:3] ** (1 / 2.4) - .055)
    colour = flat(*tint * 255) if colour is None else colour if (tint == 1).all() else (colour * tint).round().astype('u1')
    rough, metal = look.get('roughnessFactor', 1), look.get('metallicFactor', 1)
    both = flat(0, rough * 255, metal * 255) if both is None else (both[:, :, :3] * (1, rough, metal)).round().astype('u1')
    return dict(ColorMap=colour[:, :, :4 if clear else 3], NormalMap=flat(127, 127) if normal is None else normal[:, :, :2],
                RoughnessMap=both[:, :, 1:2], MetalnessMap=both[:, :, 2:3])


def window(q, cut):
    """Where a tile starts on the sheet, and how much of the sheet it covers."""
    return (0, 1) if cut == 1 else (q / 2 - LAP, .5 + 2 * LAP)


def shrunk(im, q, cut, most):
    """One tile of a map, at most so many pixels a side."""
    size, pad = im.shape[0], int(im.shape[0] * LAP) + 2 if cut > 1 else 0
    px = 2 ** min(int(np.log2(most)), int(np.log2(max(8, size // cut))))
    im = np.pad(im, [(pad, pad), (pad, pad), (0, 0)], 'edge')
    (x, w), (y, h) = window(q % cut, cut), window(q // cut, cut)
    box = tuple(pad + v * size for v in (x, y, x + w, y + h))
    return np.dstack([np.asarray(Image.fromarray(im[:, :, k]).resize((px, px), Image.Resampling.BOX if size * w > 1.5 * px else Image.Resampling.LANCZOS, box)) for k in range(im.shape[2])])


model = Glb(arg.model)
shapes = list(model.parts())
sheets = []
for p in shapes:
    if p['material'] not in sheets:
        sheets.append(p['material'])
maps = [pictures(m) for m in sheets]
for cut, most, rest in PLANS:
    cuts = [cut if m['ColorMap'].shape[0] > 1024 else 1 for m in maps]
    made = [[[shrunk(v, q, c, most if k == 'ColorMap' else rest) for k, v in m.items()] for q in range(c * c)] for m, c in zip(maps, cuts)] if sum(
        c * c * 4 * min(v.shape[0] // c, most if k == 'ColorMap' else rest) ** 2 for m, c in zip(maps, cuts) for k, v in m.items()) <= ROOM else None
    if made:
        break
assert made, f'{len(sheets)} materials need more memory than Studio gives. Put them on fewer sheets'
items, looks = {}, []
for i, (tiles, c, m) in enumerate(zip(made, cuts, sheets)):
    for q, four in enumerate(tiles):
        for key, a in zip(MAPS, four):
            a = a.astype('i2')
            if key == 'ColorMap':  # red and blue as their distance from green, which packs smaller
                a[:, :, 0::2][:, :, :2] -= a[:, :, 1:2]
            items[f'{key}_{i + 1}_{q + 1}'] = (np.diff(a, axis=1, prepend=0) % 256).astype('u1').transpose(2, 0, 1).tobytes()
    looks.append(f"{{ tiles = {c * c}, clear = {str(m.get('alphaMode', 'OPAQUE') != 'OPAQUE').lower()}, sizes = {{ {', '.join(f'{k} = {a.shape[0]}' for k, a in zip(MAPS, tiles[0]))} }} }}")

vec = lambda v: 'Vector3.new(' + ', '.join(f'{x:.7g}' for x in v) + ')'
low, high, parts = np.full(3, np.inf), np.full(3, -np.inf), []
span = max(np.linalg.norm(np.ptp(p['v'] @ p['at'][:3, :3].T, axis=0)) for p in shapes) * arg.studs  # whichever way a part is turned
GRID = 2 ** min(11, int(np.log2(65000 / span)))  # Steps in a stud. Every mesh keeps its corners on the same ones, so shared edges meet.
for i, p in enumerate(shapes):
    M, f = p['at'][:3, :3], p['f']
    turn = M / np.cbrt(np.linalg.det(M))
    if not np.allclose(turn @ turn.T, np.eye(3), atol=1e-4) or np.linalg.det(M) < 0:
        turn = np.eye(3)  # a stretched or mirrored part keeps its place and loses its own axes
    keep = turn.T @ M
    v = p['v'] @ keep.T * arg.studs
    n = p['n'] @ np.linalg.inv(keep) if p['n'] is not None else np.zeros_like(v)
    if p['n'] is None:
        f = np.arange(f.size).reshape(-1, 3)
        v = v[p['f'].ravel()]
        n = np.repeat(np.cross(v[1::3] - v[::3], v[2::3] - v[::3]), 3, 0)
    uv = np.zeros((len(v), 2)) if p['uv'] is None else p['uv'] if p['n'] is not None else p['uv'][p['f'].ravel()]
    assert uv.min() > -1e-3 and uv.max() < 1.001, f"{p['name']}: UVs outside 0 to 1"
    if np.linalg.det(M) < 0:
        f = f[:, ::-1]
    whole = np.hstack([v, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], uv.clip(0, 1)])[f]
    at = p['at'][:3, 3] * arg.studs
    world = v @ turn.T + at
    low, high = np.minimum(low, world.min(0)), np.maximum(high, world.max(0))
    look, tiles = next(k for k, m in enumerate(sheets) if m == p['material']), []
    cut = cuts[look]
    for q in range(cut * cut):
        t = whole
        if cut > 1:  # neighbouring tiles overlap by half a lap each, so no crack shows between them
            for axis, above in ((6, q % 2 == 1), (7, q // 2 == 1)):
                t = clip(t, axis, .5 + (-LAP if above else LAP) / 2, above)
        if not len(t):
            continue
        assert len(t) <= 20000, f"{p['name']}: {len(t)} triangles, and a mesh can have 20000"
        t[:, :, :3] = np.rint(t[:, :, :3] * GRID) / GRID
        c, g = np.unique(t.reshape(-1, 8).round(7), axis=0, return_inverse=True)
        # The corners in the order the faces use them, which packs smaller.
        _, first, g = np.unique(g, return_index=True, return_inverse=True)
        order = np.argsort(first)
        c, g = c[order], np.argsort(order)[g].reshape(-1, 3)
        base, size = c[:, :3].min(0), np.ptp(c[:, :3], axis=0)
        o = c[:, 3:6] / np.abs(c[:, 3:6]).sum(1)[:, None]
        fold = (1 - np.abs(o[:, 1::-1])) * np.where(o[:, :2] < 0, -1, 1)
        o = np.where(o[:, 2:] < 0, fold, o[:, :2])
        (x, w), (y, h) = window(q % cut, cut), window(q // cut, cut)
        items[f'Mesh_{i + 1}_{q + 1}'] = columns((c[:, :3] - base) * GRID) + columns((o + 1) * 2047.5) + columns((c[:, 6:] - (x, y)) / (w, h) * 65535) + columns(g)
        tiles.append(f'{{ tile = {q + 1}, corners = {len(c)}, faces = {len(g)}, size = {vec(size)}, middle = {vec(base + size / 2)} }}')
    frame = ', '.join(f'{v:.7g}' for v in (*at, *turn.ravel()))
    parts.append(f"\t\t{{ name = {json.dumps(p['name'], ensure_ascii=False)}, look = {look + 1}, frame = CFrame.new({frame}), tiles = {{ {', '.join(tiles)} }} }},")

ref = iter(range(10 ** 6))


def item(kind, name, props='', inside=''):
    return f'<Item class="{kind}" referent="R{next(ref)}"><Properties><string name="Name">{escape(str(name))}</string>{props}</Properties>{inside}</Item>'


def source(text):
    return f'<ProtectedString name="Source">{escape(text)}</ProtectedString>'


folders, pieces = '', {}
for key, raw in items.items():
    text = base64.b64encode(zstd.compress(raw, level=19)).decode()
    split = [text[i:i + PIECE] for i in range(0, len(text), PIECE)]
    pieces[key] = len(split)
    folders += item('Folder', key, '', ''.join(item('StringValue', i + 1, f'<string name="Value">{c}</string>') for i, c in enumerate(split)))
size = high - low
line = ',\n\t\t'
info = f"""return {{
\tname = {json.dumps(name, ensure_ascii=False)},
\tgrid = {GRID},
\tground = CFrame.new({-(low[0] + high[0]) / 2:.7g}, {.1 - low[1]:.7g}, {-(low[2] + high[2]) / 2:.7g}),
\tpieces = {{ {', '.join(f'{k} = {v}' for k, v in pieces.items())} }},
\tlooks = {{
\t\t{line.join(looks)},
\t}},
\tparts = {{
""" + '\n'.join(parts) + '\n\t},\n}\n'
box = lambda kind, x, y: f'<UDim2 name="{kind}"><XS>{x}</XS><XO>0</XO><YS>{y}</YS><YO>0</YO></UDim2>'
label = item('TextLabel', 'Label', box('Size', .9, .3) + box('Position', .5, .5) + '<Vector2 name="AnchorPoint"><X>0.5</X><Y>0.5</Y></Vector2><float name="BackgroundTransparency">1</float><bool name="TextScaled">true</bool>'
             f'<Color3 name="TextColor3"><R>1</R><G>1</G><B>1</B></Color3><string name="Text">{escape("Press Play to load " + name)}</string>')
sign = item('SurfaceGui', 'Sign', '<token name="Face">1</token><token name="SizingMode">1</token><float name="PixelsPerStud">50</float>', label)
stand = item('Part', 'Stand', f'<bool name="Anchored">true</bool><Vector3 name="size"><X>{size[0] + 2:.3f}</X><Y>0.2</Y><Z>{size[2] + 2:.3f}</Z></Vector3><token name="Material">272</token><Color3uint8 name="Color3uint8">4280953386</Color3uint8>'
             '<token name="TopSurface">0</token><token name="BottomSurface">0</token>', sign)
with open(f'{here}/Build.luau', encoding='utf-8') as h:
    build = item('ModuleScript', 'Build', source(h.read()), item('ModuleScript', 'Info', source(info)) + item('Folder', 'Data', '', folders))
play = item('Script', 'Play', '<token name="RunContext">2</token>' + source('require(script.Parent:WaitForChild("Build"))()\n'))
# Persistent keeps the whole model on the client in a place that streams.
everything = item('Model', name, '<token name="ModelStreamingMode">2</token>', stand + build + play)
with tempfile.TemporaryDirectory() as tmp:
    with open(f'{tmp}/model.rbxmx', 'w', encoding='utf-8') as h:
        h.write(f'<roblox version="4">{everything}</roblox>')
    with open(f'{tmp}/default.project.json', 'w', encoding='utf-8') as h:
        json.dump({'name': name, 'tree': {'$path': 'model.rbxmx'}}, h)
    subprocess.run(['rojo', 'build', tmp, '-o', os.path.abspath(arg.out)], check=True)
for m, c, sheet, tiles in zip(maps, cuts, sheets, made):
    print(f"{sheet.get('name', 'plain')}: " + (', '.join(f"{k} {a.shape[0] * c} px" + (f' of {v.shape[0]}' if a.shape[0] * c < v.shape[0] else '') for (k, v), a in zip(m.items(), tiles[0]) if v.shape[0] > 8) or 'no pictures'))
print(f'{arg.out}: {os.path.getsize(arg.out) / 1e6:.1f} MB, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} studs, {sum(p.count("tile = ") for p in parts)} meshes, {sum(a.shape[0] ** 2 * 4 for t in made for four in t for a in four) / 2 ** 20:.0f} MB of pictures')
