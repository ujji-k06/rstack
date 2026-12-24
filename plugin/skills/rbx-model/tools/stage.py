"""A lit scene for look.py and match.py, in which the back of a face is clear, as it is in Roblox."""
import math
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector


def load(path, skip='', pink=False):
    """Opens a GLB or a .blend and returns the corners of what it shows. skip names the parts to leave out, and pink paints the
    backs of faces instead of clearing them."""
    if path.endswith('.blend'):
        bpy.ops.wm.open_mainfile(filepath=path)
        for o in [o for o in bpy.context.scene.objects if o.type in ('LIGHT', 'CAMERA')]:
            bpy.data.objects.remove(o)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=path)
    for o in [o for o in bpy.context.scene.objects if o.name in skip.split(',')]:
        bpy.data.objects.remove(o)
    bare = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not any(o.data.materials)]
    if bare:
        plain = bpy.data.materials.new('plain')
        next(n for n in plain.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.3, .3, .3, 1)
        for o in bare:
            o.data.materials.clear()
            o.data.materials.append(plain)
    for m in bpy.data.materials:
        one_sided(m, pink)
    seen = bpy.context.evaluated_depsgraph_get()
    shown = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.visible_get() and not o.hide_render]
    points = [np.empty(len(o.evaluated_get(seen).data.vertices) * 3, 'f4') for o in shown]
    for o, p in zip(shown, points):
        o.evaluated_get(seen).data.vertices.foreach_get('co', p)
    return np.concatenate([p.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3] for o, p in zip(shown, points)])


def one_sided(material, pink):
    tree = material.node_tree
    out = next((n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) if tree else None
    if not out or not out.inputs['Surface'].links:
        return
    side, back, mix = (tree.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'Emission' if pink else 'BsdfTransparent', 'MixShader'))
    if pink:
        back.inputs[0].default_value = (1, 0, .5, 1)
    tree.links.new(side.outputs['Backfacing'], mix.inputs[0])
    tree.links.new(out.inputs['Surface'].links[0].from_socket, mix.inputs[1])
    tree.links.new(back.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs['Surface'])


def light(floor=None):
    """Blender's own courtyard sky without its colour, and a sun that camera() turns. floor is the height of a grey ground."""
    s = bpy.context.scene
    s.world = bpy.data.worlds.new('sky')
    t = s.world.node_tree
    ground, sky, plain, lens, grey, mix = (t.nodes.new('ShaderNode' + k) for k in ('Background', 'TexEnvironment', 'RGBToBW', 'LightPath', 'Background', 'MixShader'))
    sky.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource('DATAFILES'), 'studiolights', 'world', 'courtyard.exr'))
    grey.inputs[0].default_value = (.3, .32, .35, 1)
    t.links.new(sky.outputs[0], plain.inputs[0])
    t.links.new(plain.outputs[0], ground.inputs[0])
    t.links.new(lens.outputs['Is Camera Ray'], mix.inputs[0])
    t.links.new(ground.outputs[0], mix.inputs[1])
    t.links.new(grey.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_WORLD').inputs['Surface'])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.angle = 2.5, .02
    s.collection.objects.link(sun)
    if floor is not None:
        me = bpy.data.meshes.new('floor')
        me.from_pydata([(-500, -500, floor), (500, -500, floor), (500, 500, floor), (-500, 500, floor)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new('floor')
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = (.12, .12, .125, 1), 1, 0
        me.materials.append(m)
        s.collection.objects.link(bpy.data.objects.new('floor', me))


def cycles(samples=48):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices()
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'
            break
    s.cycles.samples, s.cycles.use_denoising, s.cycles.transparent_max_bounces = samples, True, 32
    s.view_settings.view_transform, s.view_settings.look = 'Standard', 'None'  # so a colour can be compared with a photo's
    s.render.image_settings.file_format = 'PNG'
    for k in s.render.bl_rna.properties.keys():
        if k.startswith('use_stamp'):  # or the picture carries the path of the file it came from
            setattr(s.render, k, False)


def out_of(az, el):
    """The way to the viewer: az 0 is in front of the model (+y), 90 on its right (+x), 180 behind it."""
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def camera(points, az, el, wide, high, lens=70):
    """A camera that looks from az, el and holds every point in its frame."""
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = wide, high, 100
    c = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    s.collection.objects.link(c)
    s.camera = c
    c.data.lens, c.data.clip_start, c.data.clip_end = lens, .001, 1e5
    out = out_of(az, el)
    bpy.data.objects['sun'].rotation_euler = out_of(az - 40, 45).to_track_quat('Z', 'Y').to_euler()
    c.matrix_world = (-out).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    bpy.context.view_layer.update()
    where, _ = c.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), np.asarray(points, float).ravel().tolist())
    c.location = where + out * (where - Vector(np.mean(points, axis=0))).length * .04
    return c


def shoot(samples=None):
    """Renders, and returns the picture as rows of RGBA from the top."""
    s = bpy.context.scene
    path = os.path.join(bpy.app.tempdir, 'shot.png')
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return read(path)


def read(path):
    image = bpy.data.images.load(path, check_existing=False)
    w, h = image.size
    out = np.empty(w * h * 4, 'f4')
    image.pixels.foreach_get(out)
    bpy.data.images.remove(image)
    return out.reshape(h, w, 4)[::-1]


def save(picture, folder, stem):
    """Writes under the next free number, so a picture is never mistaken for an older one."""
    os.makedirs(folder, exist_ok=True)
    k = 1 + max([int(f[len(stem) + 1:-4]) for f in os.listdir(folder) if f.startswith(stem + '_') and f[len(stem) + 1:-4].isdigit()], default=0)
    h, w = picture.shape[:2]
    image = bpy.data.images.new('sheet', w, h)
    image.pixels.foreach_set(picture[::-1].astype('f4').ravel())
    image.filepath_raw, image.file_format = os.path.abspath(os.path.join(folder, f'{stem}_{k}.png')), 'PNG'
    image.save()
    print('saved', image.filepath_raw)
