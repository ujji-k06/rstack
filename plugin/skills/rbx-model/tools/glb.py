"""Reads a GLB with numpy alone, so Blender's Python and the system's can both use it."""
import json
import struct
import numpy as np

TYPES = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def local(node):
    if 'matrix' in node:
        return np.array(node['matrix'], float).reshape(4, 4).T
    x, y, z, w = node.get('rotation', (0, 0, 0, 1))
    out = np.eye(4)
    out[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * node.get('scale', (1, 1, 1))
    out[:3, 3] = node.get('translation', (0, 0, 0))
    return out


class Glb:
    def __init__(self, path):
        with open(path, 'rb') as h:
            raw = h.read()
        assert raw[:4] == b'glTF', f'{path} is not a GLB'
        end = 20 + struct.unpack('<I', raw[12:16])[0]
        self.json, self.blob = json.loads(raw[20:end]), raw[end + 8:]
        packed = [e for e in self.json.get('extensionsUsed', []) if any(k in e for k in ('compression', 'texture_webp', 'basisu', 'instancing'))]
        assert not packed, f'{path} uses {packed}. Export it without, as plain meshes with PNG or JPEG pictures'

    def span(self, view):
        v = self.json['bufferViews'][view]
        return v.get('byteOffset', 0), v

    def read(self, i):
        """An accessor, one row for each corner."""
        a = self.json['accessors'][i]
        start, v = self.span(a['bufferView'])
        t, w = np.dtype(TYPES[a['componentType']]), WIDTH[a['type']]
        out = np.ndarray((a['count'], w), t, self.blob, start + a.get('byteOffset', 0), (v.get('byteStride', t.itemsize * w), t.itemsize))
        return out / np.iinfo(t).max if a.get('normalized') else out

    def picture(self, texture):
        """The bytes of a texture's picture."""
        image = self.json['images'][self.json['textures'][texture]['source']]
        start, v = self.span(image['bufferView'])
        return self.blob[start:start + v['byteLength']]

    def parts(self):
        """Every primitive in the scene, which is what Studio makes a MeshPart from: its name and its node's, the node's place in
        the world (metres, y up), its corners in the node's own space, its faces and its material."""
        j = self.json
        todo = [(i, np.eye(4)) for i in j['scenes'][j.get('scene', 0)]['nodes']]
        for i, above in todo:
            node = j['nodes'][i]
            at = above @ local(node)
            todo += [(c, at) for c in node.get('children', [])]
            shapes = j['meshes'][node['mesh']]['primitives'] if 'mesh' in node else []
            for k, p in enumerate(shapes):
                if p.get('mode', 4) != 4:
                    continue
                a = p['attributes']
                v = self.read(a['POSITION']).astype(float)
                f = self.read(p['indices'])[:, 0].astype(int) if 'indices' in p else np.arange(len(v))
                own = node.get('name', f'node{i}')
                yield dict(name=own + (f'.{k + 1}' if len(shapes) > 1 else ''), node=own, at=at, v=v, f=f.reshape(-1, 3),
                           n=self.read(a['NORMAL']).astype(float) if 'NORMAL' in a else None,
                           uv=self.read(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else None,
                           uvs=sum(q.startswith('TEXCOORD') for q in a), material=j['materials'][p['material']] if 'material' in p else {})
