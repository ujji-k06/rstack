"""Runs every tool on small models with known faults, and builds the example in kit/. Do this after a Blender update, or when an answer
looks wrong. It takes a minute or two, and needs Blender, resvg, rojo, lune, and Python 3.14 with numpy and Pillow.

python3 -I selftest.py ["nice blender"]

The last word is the command that starts Blender. It runs twice, one after the other."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
SPOTS = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]


def models(tmp):
    """Blender's half: makes good.glb, bad.glb and a photo of a cube that match.py can be asked about."""
    import bmesh
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector

    def look(name, tiled=1):
        """A material with a colour sheet that isn't square, half rough by its texture, and no metal."""
        m = bpy.data.materials.new(name)
        t = m.node_tree
        image = bpy.data.images.new('squares', 2048, 1024)
        y, x = np.mgrid[0:1024, 0:2048] // 128
        image.pixels.foreach_set(np.dstack([(x + y) % 2 * .6 + .2, x / 16, y / 8, np.ones_like(x)]).astype('f4').ravel())
        rough = bpy.data.images.new('rough', 64, 64)
        rough.generated_color, rough.colorspace_settings.name = (.5, .5, .5, 1), 'Non-Color'
        shader = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED')
        where, scale = t.nodes.new('ShaderNodeUVMap'), t.nodes.new('ShaderNodeMapping')
        scale.inputs['Scale'].default_value = (tiled,) * 3
        t.links.new(where.outputs[0], scale.inputs[0])
        for im, slot in ((image, 'Base Color'), (rough, 'Roughness')):
            im.pack()
            n = t.nodes.new('ShaderNodeTexImage')
            n.image = im
            t.links.new(n.outputs[0], shader.inputs[slot])
            if tiled != 1:
                t.links.new(scale.outputs[0], n.inputs[0])
        return m

    def add(name, x, change=None, make=bmesh.ops.create_cube, **k):
        """A shape with a UV map, standing at x. change gets its bmesh."""
        b = bmesh.new()
        b.loops.layers.uv.new('UVMap')
        make(b, calc_uvs=True, **k)
        if change:
            change(b)
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        me.materials.append(bpy.data.materials[0])
        o = bpy.data.objects.new(name, me)
        o.location.x = x
        bpy.context.scene.collection.objects.link(o)
        return o

    def start():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        look('Sheet')

    def save(name):
        bpy.ops.export_scene.gltf(filepath=f'{tmp}/{name}.glb', export_format='GLB')

    def uvs(change):
        def run(b):
            u = b.loops.layers.uv.active
            for f in b.faces:
                for q in f.loops:
                    q[u].uv = change(q[u].uv)
        return run

    def card(b):
        """One upright face written both ways round, which the game shows from both sides."""
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.y < .9], context='FACES')
        twin = bmesh.ops.duplicate(b, geom=b.verts[:] + b.edges[:] + b.faces[:])['geom']
        bmesh.ops.reverse_faces(b, faces=[f for f in twin if isinstance(f, bmesh.types.BMFace)])

    start()
    box = add('Boîte', 0)
    box.data.materials.append(look('Lid'))
    box.data.polygons[5].material_index = 1  # two materials, so two meshes that only close together
    add('Card', 40, card)
    rail = add('Rail', 0, size=.2, matrix=Matrix.Diagonal((400, 1, 1, 1)))
    rail.location.y, rail.rotation_euler.z = -40, .8
    rail.data.materials.clear()
    save('good')

    start()
    add('Flipped', 0, lambda b: b.faces.ensure_lookup_table() or bmesh.ops.reverse_faces(b, faces=[max(b.faces, key=lambda f: f.calc_center_median().y)]))
    add('Outside', 3, uvs(lambda q: q * 2))
    add('Squeezed', 6, uvs(lambda q: (.5, .5)))
    add('Sliver', 9, lambda b: b.faces.new([b.verts.new((0, 0, z)) for z in (.6, .7, .8)]))
    add('Mirrored', 12).scale.x = -1
    add('Heavy', 15, make=bmesh.ops.create_grid, x_segments=101, y_segments=101, size=1)
    add('Maps', 18).data.uv_layers.new(name='Second')
    add('Tiled', 24).data.materials[0] = look('Tiles', 4)
    dark = add('Dark', 21).data
    dark.normals_split_custom_set([-Vector(n.vector) for n in dark.corner_normals])
    save('bad')

    start()  # a small pin that could jump through a thin sheet, an arm that leaves one block of the frame and ends in the other, and a
    # sledge that slides along its rail and then into a stop as wide and high as itself
    add('Sheet', 0, matrix=Matrix.Diagonal((.002, .5, .5, 1)))
    add('Pin', -.55, size=.01)
    add('Frame', 0, lambda b: bmesh.ops.create_cube(b, size=.1, matrix=Matrix.Translation((1.5, 0, 0)), calc_uvs=True), size=.1).location.y = 3
    add('Arm', 0, matrix=Matrix.Diagonal((1, .02, .02, 1))).location.y = 3
    add('Sledge', 0, size=.2).location.y = 6
    add('Rail', 0, matrix=Matrix.Translation((0, 0, -.15)) @ Matrix.Diagonal((3, .2, .1, 1))).location.y = 6
    add('Stop', 1, size=.2).location.y = 6
    save('moves')

    start()
    eye = bpy.data.objects.new('eye', bpy.data.cameras.new('eye'))
    bpy.context.scene.collection.objects.link(eye)
    eye.location, eye.data.lens = (4, 5, 2), 60  # a portrait photo, whose longer side is its height
    eye.rotation_euler = (Vector((0, 0, .3)) - eye.location).to_track_quat('-Z', 'Y').to_euler()
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y = 800, 1200
    bpy.context.view_layer.update()
    seen = lambda p: (lambda q: [q.x * 800, (1 - q.y) * 1200])(world_to_camera_view(bpy.context.scene, eye, Vector(p)))
    blank = bpy.data.images.new('photo', 800, 1200)
    blank.filepath_raw, blank.file_format = f'{tmp}/photo.png', 'PNG'
    blank.save()
    # Only the cube's height is known, and match.py has to find the rest. Without the height it has to say that it can't.
    points = {str(p): [['wide / 2' if p[0] > 0 else '-wide / 2', 'deep / 2' if p[1] > 0 else '-deep / 2', p[2]], seen(p)] for p in SPOTS}
    job = dict(photo='photo.png', model='good.glb', lens=60, points=points, unknown=dict(wide=.7, deep=1.4), measure=dict(plane=[seen((.2, .5, .1)), 'y', .5], model=[seen((.5, .1, .2))]))
    loose = dict(photo='photo.png', points={k: [[*p[:2], 'tall / 2' if p[2] > 0 else '-tall / 2'], q] for k, (p, q) in points.items()}, unknown=dict(wide=.7, deep=1.4, tall=.8))
    for name, j in dict(job=job, loose=loose).items():
        with open(f'{tmp}/{name}.json', 'w') as h:
            json.dump(j, h)


if 'bpy' in sys.modules:
    models(sys.argv[-1])
    sys.exit()

blender, tmp = shlex.split(sys.argv[1] if len(sys.argv) > 1 else 'nice blender'), tempfile.mkdtemp()
kit = f'{tmp}/kit'
os.mkdir(kit)
for f in os.scandir(f'{here}/../kit'):
    if f.is_file():
        shutil.copyfile(f.path, f'{kit}/{f.name}')
with open(f'{kit}/parts.py') as h:
    parts = h.read()
with open(f'{kit}/parts.py', 'w') as h:  # the example on a small sheet, with an open piece of sheet metal, a ring and a cone of it round the pipe
    h.write(parts.replace('sheet=1024', 'sheet=256').replace("\nwheel = Part(", """
for name, arc, x, r in (('hood', range(0, 181, 15), 60, 30), ('ring', range(0, 361, 15), 90, 30), ('cone', range(0, 361, 15), 260, 0)):
    body.skin([[(q, k * math.cos(math.radians(a)), k * math.sin(math.radians(a))) for a in arc] for q, k in ((x + 20, r), (x, 30))], [[(a / 2, q) for a in arc] for q in (0, 20)], 'steel', name, thick=2)
wheel = Part("""))


def run(*command, ok=0):
    r = subprocess.run(command, cwd=kit, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert r.returncode == ok and 'Traceback' not in r.stdout, r.stdout
    return r.stdout


def tools(*jobs, ok=0):
    """Several jobs in one start of Blender, and what each of them printed."""
    words = [w for job in jobs for w in ('+', *job)][1:]
    return re.split(r'\n== .*\n', run(*blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', f'{here}/run.py', '--', *words, ok=ok))[1:]


_, good, bad, _, _, moved, photo, loose, *_ = tools(
    (f'{here}/selftest.py', tmp), ('check', f'{tmp}/good.glb', '--apart', '--below'), ('check', f'{tmp}/bad.glb'), ('look', f'{tmp}/good.glb', tmp, '--from', '35,15'),
    ('look', f'{tmp}/good.glb', tmp, '--at', '0,0,0', '40,0,0', '--from', '35,15'), ('move', f'{tmp}/moves.glb', f'{tmp}/moved.glb', 'Pin:slide:1.2,0,0', 'Arm:slide:1,0,0', 'Sledge:slide:.9,0,0'),
    ('match', f'{tmp}/job.json', tmp), ('match', f'{tmp}/loose.json', tmp),
    ('parts.py',), ('uv.py',), ('bake.py',), ok=1)
assert '0 problems, 0 small openings' in good, good
want = dict(Flipped='1 holes', Outside='UVs from', Squeezed='squeezed', Sliver='no area', Mirrored='mirrored', Heavy='20402 triangles', Maps='2 UV maps', Dark='lit from behind')
told = bad.split(' problems')[-1]
missed = [k for k, v in want.items() if not re.search(f'{k}: .*{v}', told)]
assert not missed and 'scales its texture' in told, f'check.py missed {missed}\n{bad}'
place = re.search(r'Flipped: \d+ rays, --at \S+ --from (\d+),', bad)
assert place and min(int(place[1]), 360 - int(place[1])) < 80 and bad.count('Flipped: ') == 3, f'the one hole is in front, and check.py says {bad}'
assert all(os.path.exists(f'{tmp}/{f}.png') for f in ('good_1', 'good_close_1', 'good_close_2', 'match_job_1')), os.listdir(tmp)
assert sorted(re.findall(r'(\w+ cuts into \w+)', moved)) == ['Arm cuts into Frame', 'Pin cuts into Sheet', 'Sledge cuts into Stop'], moved
for line in ('found wide = 1.0000 m', 'found deep = 1.0000 m', 'error 0.0 px', 'camera at 4.00, 5.00, 2.00, lens 60 mm', 'measured plane: 0.200, 0.500, 0.100', 'measured model: 0.500, 0.100, 0.200'):
    assert line in photo, photo
assert "wide, deep, tall can't be found from this" in loose, loose

run('python3', '-I', f'{here}/pack.py', f'{tmp}/good.glb', f'{tmp}/good.rbxm', '--studs', '2', '--name', 'Tést "1"')
built = json.loads(run('lune', 'run', f'{here}/selftest.luau', f'{tmp}/good.rbxm'))
assert built['name'] == 'Tést "1"' and {p['name'] for p in built['parts']} == {'Boîte.1', 'Boîte.2', 'Card', 'Rail'}, built
for name, area, pieces in (('Boîte', 6, 5), ('Card', 2, 1), ('Rail', 4 * 80 * .2 + 2 * .2 ** 2, 1)):
    mine = [p for p in built['parts'] if p['name'].startswith(name)]
    # The sheet is cut into four, which overlap a little.
    assert len(mine) >= pieces and abs(sum(p['area'] for p in mine) / (area * 2 ** 2) - 1) < .04, f'{name} came out with {mine}'
    assert name == 'Rail' or all(p['red']['MetalnessMap'] == 0 and abs(p['red']['RoughnessMap'] - 128) < 2 for p in mine), mine

run('resvg', '-z', '10', 'plate.svg', 'build/plate.png')
run('python3', '-I', '-B', 'paint.py')
run('python3', '-I', f'{here}/ruler.py', 'textures/color.png', '40', '60', '80', '50', 'piece.png')
_, valve, _ = tools(('export.py',), ('check', 'GateValve.glb', '--below'), ('move', 'GateValve.glb', 'turned.glb', 'Wheel:turn:0,0,-90'))
assert '0 problems, 0 small openings' in valve, valve
shutil.rmtree(tmp)
print('every tool passed')
