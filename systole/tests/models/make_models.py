#!/usr/bin/env python3
"""Makes the models that this test shows. Run it in this folder; the files are the same every time."""
import json, math, struct, zlib, base64, os

def png(w, h, dot):
    rows = b''.join(b'\0' + b''.join(bytes(dot(x, y)) for x in range(w)) for y in range(h))
    def chunk(k, d): return struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b'')

class File:
    def __init__(self): self.bin = b''; self.j = {'asset': {'version': '2.0', 'generator': 'make_models.py'}, 'accessors': [], 'bufferViews': []}
    def view(self, data):
        while len(self.bin) % 4: self.bin += b'\0'
        self.j['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)}); self.bin += data
        return len(self.j['bufferViews']) - 1
    def numbers(self, rows, kind, code='f'):
        flat = [x for r in rows for x in (r if isinstance(r, (list, tuple)) else [r])]
        a = {'bufferView': self.view(struct.pack('<%d%s' % (len(flat), code), *flat)), 'componentType': {'f': 5126, 'B': 5121, 'H': 5123, 'I': 5125}[code], 'count': len(rows), 'type': kind}
        if kind in ('VEC3', 'SCALAR') and code == 'f':
            t = [r if isinstance(r, (list, tuple)) else [r] for r in rows]; a['min'] = [min(c) for c in zip(*t)]; a['max'] = [max(c) for c in zip(*t)]
        self.j['accessors'].append(a); return len(self.j['accessors']) - 1
    def glb(self, name):
        self.j['buffers'] = [{'byteLength': len(self.bin)}]
        t = json.dumps(self.j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); b = self.bin + b'\0' * (-len(self.bin) % 4)
        open('assets/' + name, 'wb').write(struct.pack('<III', 0x46546c67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4e4f534a) + t + struct.pack('<II', len(b), 0x4e4942) + b)

def turn(axis, degrees):
    a = math.radians(degrees) / 2; s = math.sin(a); return [axis[0] * s, axis[1] * s, axis[2] * s, math.cos(a)]

# A soft post, 2 m high and 0.5 m wide, with a bone at the bottom and one in the middle. Its picture is inside of it.
f = File(); P, N, U, J, W, I = [], [], [], [], [], []
for k in range(4):
    a, b = [(1, 1), (-1, 1), (-1, -1), (1, -1)][k], [(-1, 1), (-1, -1), (1, -1), (1, 1)][k]
    n = [(0, 0, 1), (-1, 0, 0), (0, 0, -1), (1, 0, 0)][k]
    for y in range(9):
        for c, u in ((a, 1), (b, 0)):
            h = y / 8; P.append((c[0] * .25, h * 2, c[1] * .25)); N.append(n); U.append((u, 1 - h * 4))
            up = min(max((h - .35) / .3, 0), 1); J.append((0, 1, 0, 0)); W.append((1 - up, up, 0, 0))
        if y: s = len(P) - 4; I += [s, s + 2, s + 1, s + 1, s + 2, s + 3]
s = len(P)
for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1)): P.append((x * .25, 2, z * .25)); N.append((0, 1, 0)); U.append((x * .5 + .5, z * .5 + .5)); J.append((1, 0, 0, 0)); W.append((1, 0, 0, 0))
I += [s, s + 1, s + 2, s, s + 2, s + 3]
stripes = png(16, 16, lambda x, y: (240, 180, 60, 255) if (x // 4 + y // 4) % 2 else (40, 90, 160, 255))
f.j.update(images=[{'bufferView': f.view(stripes), 'mimeType': 'image/png'}], textures=[{'source': 0}], materials=[{'name': 'post', 'pbrMetallicRoughness': {'metallicFactor': 0, 'baseColorTexture': {'index': 0}}}],
    meshes=[{'primitives': [{'attributes': {'POSITION': f.numbers(P, 'VEC3'), 'NORMAL': f.numbers(N, 'VEC3'), 'TEXCOORD_0': f.numbers(U, 'VEC2'), 'JOINTS_0': f.numbers(J, 'VEC4', 'B'), 'WEIGHTS_0': f.numbers(W, 'VEC4')}, 'indices': f.numbers(I, 'SCALAR', 'H'), 'material': 0}]}])
one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; down = one[:13] + [-1] + one[14:]
f.j.update(skins=[{'joints': [1, 2], 'inverseBindMatrices': f.numbers([one, down], 'MAT4')}], scene=0, scenes=[{'nodes': [0, 1]}],
    nodes=[{'name': 'Post', 'mesh': 0, 'skin': 0}, {'name': 'low', 'children': [2]}, {'name': 'high', 'translation': [0, 1, 0]}])
keys = f.numbers([0., .5, 1.], 'SCALAR')
def clip(name, *tracks):
    c = {'name': name, 'channels': [], 'samplers': []}
    for node, path, rows, way in tracks:
        c['channels'].append({'sampler': len(c['samplers']), 'target': {'node': node, 'path': path}})
        c['samplers'].append({'input': keys, 'output': f.numbers(rows, 'VEC4' if path == 'rotation' else 'VEC3'), 'interpolation': way})
    return c
f.j['animations'] = [clip('Bend', (2, 'rotation', [turn((0, 0, 1), 0), turn((0, 0, 1), -90), turn((0, 0, 1), 0)], 'LINEAR')),
    clip('Hop', (1, 'translation', [(0, 0, 0), (0, 1, 0), (0, 0, 0)], 'STEP'), (2, 'scale', [(1, 1, 1), (1, .5, 1), (1, 1, 1)], 'LINEAR'))]
f.glb('post.glb')
# A file that ends too early.
open('assets/cut.glb', 'wb').write(open('assets/post.glb', 'rb').read()[:5000])

# A still thing made of several pieces: a mirrored one, one without directions, one that glows, a clear one, and one that is only
# seen from the front. Its data and its picture are in files next to it.
f = File(); cube, normals, uvs, order = [], [], [], []
for n, r, u in (((0,0,1),(1,0,0),(0,1,0)), ((0,0,-1),(-1,0,0),(0,1,0)), ((1,0,0),(0,0,-1),(0,1,0)), ((-1,0,0),(0,0,1),(0,1,0)), ((0,1,0),(1,0,0),(0,0,-1)), ((0,-1,0),(1,0,0),(0,0,1))):
    s = len(cube)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): cube.append([.5 * (n[i] + r[i] * a + u[i] * b) for i in range(3)]); normals.append(n); uvs.append((a * .5 + .5, .5 - b * .5))
    order += [s, s + 1, s + 2, s, s + 2, s + 3]
at, nr, uv, ix = f.numbers(cube, 'VEC3'), f.numbers(normals, 'VEC3'), f.numbers(uvs, 'VEC2'), f.numbers(order, 'SCALAR', 'I')
gem = f.numbers([(0, 1, 0), (.5, 0, .5), (.5, 0, -.5), (0, 1, 0), (.5, 0, -.5), (-.5, 0, -.5), (0, 1, 0), (-.5, 0, -.5), (-.5, 0, .5), (0, 1, 0), (-.5, 0, .5), (.5, 0, .5)], 'VEC3')
strip = f.numbers([(-.5, 0, 0), (.5, 0, 0), (-.5, 1, 0), (.5, 1, 0)], 'VEC3')
def box(m): return {'primitives': [{'attributes': {'POSITION': at, 'NORMAL': nr, 'TEXCOORD_0': uv}, 'indices': ix, 'material': m}]}
f.j.update(extensionsUsed=['KHR_texture_transform', 'KHR_materials_unlit'], extensionsRequired=['KHR_texture_transform'], images=[{'uri': 'half%20tiles.png'}], samplers=[{'wrapS': 10497, 'wrapT': 10497}], textures=[{'source': 0, 'sampler': 0}],
    materials=[{'pbrMetallicRoughness': {'metallicFactor': 0, 'baseColorTexture': {'index': 0, 'extensions': {'KHR_texture_transform': {'scale': [3, 3]}}}}},
        {'pbrMetallicRoughness': {'metallicFactor': 0, 'baseColorFactor': [.7, .1, .1, 1]}}, {'pbrMetallicRoughness': {'metallicFactor': 0, 'baseColorFactor': [0, 0, 0, 1]}, 'emissiveFactor': [.1, .9, .3]},
        {'pbrMetallicRoughness': {'metallicFactor': 0, 'baseColorFactor': [.3, .6, 1, .4]}, 'alphaMode': 'BLEND'}, {'pbrMetallicRoughness': {'metallicFactor': 0, 'baseColorFactor': [1, .8, 0, 1]}, 'extensions': {'KHR_materials_unlit': {}}}],
    meshes=[box(0), {'primitives': [{'attributes': {'POSITION': gem}, 'material': 1}]}, box(2), box(3), {'primitives': [{'attributes': {'POSITION': strip}, 'mode': 5, 'material': 4}]}],
    scene=0, scenes=[{'nodes': [0]}], nodes=[{'name': 'all', 'children': [1, 2, 3, 4, 5, 6]}, {'mesh': 0, 'translation': [0, .25, 0], 'scale': [2, .5, 1]},
        {'mesh': 1, 'translation': [-.6, .5, 0], 'scale': [-.7, .7, .7]}, {'mesh': 2, 'matrix': [.3, 0, 0, 0, 0, .3, 0, 0, 0, 0, .3, 0, .1, .65, 0, 1]},
        {'mesh': 3, 'translation': [.65, .85, 0], 'rotation': turn((0, 1, 0), 45), 'scale': [.5, .7, .5]}, {'mesh': 4, 'translation': [-.2, .5, -.4], 'scale': [.4, .8, 1]}, {'mesh': 4, 'translation': [.4, .5, -.4], 'rotation': turn((0, 1, 0), 180)}])
open('assets/half tiles.png', 'wb').write(png(16, 16, lambda x, y: (220, 220, 210, 255) if y < 8 else (90, 110, 90, 255)))
open('assets/table.bin', 'wb').write(f.bin); f.j['buffers'] = [{'uri': 'table.bin', 'byteLength': len(f.bin)}]
json.dump(f.j, open('assets/table.gltf', 'w'), indent=1)

# Three boxes that show what surfaces are like: one with bumps, one that is metal on the right and rougher towards the bottom, and one of glass.
f = File(); at, nr, uv, ix = f.numbers(cube, 'VEC3'), f.numbers(normals, 'VEC3'), f.numbers(uvs, 'VEC2'), f.numbers(order, 'SCALAR', 'I')
def bump(x, y):
    a, b = (math.cos(v * math.pi / 8) * .7 for v in (x, y)); high = math.sqrt(1 + a * a + b * b)
    return tuple(round(v / high * 127 + 128) for v in (a, b, 1)) + (255,)
f.j.update(extensionsUsed=['KHR_materials_transmission'], images=[{'bufferView': f.view(png(64, 64, p)), 'mimeType': 'image/png'} for p in (bump, lambda x, y: (0, 30 + y * 3, 255 if x > 31 else 0, 255))], textures=[{'source': 0}, {'source': 1}],
    materials=[{'pbrMetallicRoughness': {'baseColorFactor': [.6, .5, .4, 1], 'metallicFactor': 0, 'roughnessFactor': .5}, 'normalTexture': {'index': 0}},
        {'pbrMetallicRoughness': {'baseColorFactor': [.9, .7, .3, 1], 'metallicRoughnessTexture': {'index': 1}}},
        {'pbrMetallicRoughness': {'baseColorFactor': [.8, 1, .9, 1], 'metallicFactor': 0, 'roughnessFactor': .05}, 'extensions': {'KHR_materials_transmission': {'transmissionFactor': .9}}}],
    meshes=[box(0), box(1), box(2)], scene=0, scenes=[{'nodes': [0, 1, 2]}], nodes=[{'mesh': i, 'translation': [i * 1.4 - 1.4, .5, 0]} for i in range(3)])
f.glb('surfaces.glb')
