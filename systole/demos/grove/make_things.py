"""Makes the models and the picture in assets/: a tree, a patch of grass, and the gusts of the wind."""
import json, math, os, random, struct, zlib

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
R = random.Random(11)
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
sub = lambda a, b: tuple(x - y for x, y in zip(a, b))
mul = lambda a, k: tuple(x * k for x in a)
cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a): long = math.sqrt(sum(x * x for x in a)) or 1; return tuple(x / long for x in a)
def between(x, low, high): return max(low, min(high, x))


def png(side, kind, dot):
    """`kind` is 0 for grey, 2 for colors and 6 for colors with holes."""
    rows = b"".join(b"\0" + bytes(int(between(c, 0, 255)) for x in range(side) for c in dot(x, y)) for y in range(side))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, kind, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def noise(side, cells, seed):
    """Smooth hills between 0 and 1 that go on at the opposite edge."""
    own = random.Random(seed); hill = [[own.random() for _ in range(cells)] for _ in range(cells)]
    ease = lambda t: t * t * (3 - 2 * t)
    def at(x, y):
        x, y = x / side * cells, y / side * cells; i, j = int(x), int(y); s, t = ease(x - i), ease(y - j)
        h = lambda a, b: hill[b % cells][a % cells]
        return (h(i, j) * (1 - s) + h(i + 1, j) * s) * (1 - t) + (h(i, j + 1) * (1 - s) + h(i + 1, j + 1) * s) * t
    return at


def twig(side=384):
    """A twig from the middle of the lower edge, with leaves on both sides."""
    leaves = []
    # Three thin stalks, and along each of them small leaves with some air between.
    for lean, start, long in ((0, .97, .74), (-.75, .80, .46), (.75, .68, .42)):
        for i in range(19):
            t = i / 18; x = side * (.5 + math.sin(lean) * long * t); y = side * (start - math.cos(lean) * long * t)
            way = -math.pi / 2 + lean + (0 if i == 18 else (-1 if i % 2 else 1) * R.uniform(.7, 1.25)); size = R.uniform(.10, .145) * (1 - .25 * t)
            leaves.append((x, y, math.cos(way), math.sin(way), side * size, side * size * .27, R.uniform(.72, 1.18)))
    fine = 3; dots = {}
    for (cx, cy, c, s, long, wide, bright) in leaves:
        for y in range(int((cy - long) * fine), int((cy + long) * fine)):
            for x in range(int((cx - long) * fine), int((cx + long) * fine)):
                dx, dy = (x + 0.5) / fine - cx, (y + 0.5) / fine - cy; along, off = (dx * c + dy * s) / long, dx * -s + dy * c
                if not 0 < along < 1 or abs(off) > wide * math.sin(math.pi * along ** 0.8): continue
                k = bright * (1.2 if abs(off) < 0.6 else 0.88 if off > 0 else 1)
                if 0 <= x < side * fine and 0 <= y < side * fine: dots[x, y] = (98 * k, 142 * k, 52 * k)
    for lean, start, long in ((0, .97, .74), (-.75, .80, .46), (.75, .68, .42)):
        for i in range(int(long * side * fine)):
            x, y = (.5 * side + math.sin(lean) * i / fine) * fine, (start * side - math.cos(lean) * i / fine) * fine
            for a in range(-4, 5):
                for b in range(-4, 5): dots.setdefault((int(x) + a, int(y) + b), (84, 66, 44))
    def dot(x, y):
        own = [dots[p] for p in ((x * fine + i, y * fine + j) for i in range(fine) for j in range(fine)) if p in dots]
        return (*(sum(c[k] for c in own) / len(own) for k in range(3)), 255 * len(own) / fine ** 2) if own else (96, 138, 52, 0)
    return png(side, 6, dot)


def bark(side=128):
    parts = [(noise(side, 4, 1), 1, .4), (noise(side, 16, 2), 1, .3), (noise(side, 32, 3), 4, .3)]
    # Its lines run up the tree.
    def dot(x, y): k = sum(f(x, y / slow) * share for f, slow, share in parts); return 62 + 78 * k, 48 + 62 * k, 36 + 50 * k
    return png(side, 2, dot)


class Mesh:
    def __init__(self): self.at, self.normals, self.uvs, self.colors, self.order = [], [], [], [], []
    def put(self, at, normal, uv, color): self.at.append(at); self.normals.append(normal); self.uvs.append(uv); self.colors.append(color); return len(self.at) - 1


def save(name, meshes, materials, pictures=()):
    data = bytearray(); views, accessors, primitives = [], [], []
    def view(b):
        while len(data) % 4: data.append(0)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(b)}); data.extend(b); return len(views) - 1
    def accessor(b, count, kind, type_, **more): accessors.append({"bufferView": view(b), "componentType": kind, "count": count, "type": type_, **more}); return len(accessors) - 1
    for i, m in enumerate(meshes):
        n = len(m.at); byte = lambda x: round(between(x, 0, 1) * 255)
        primitives.append({"material": i, "attributes": {
            "POSITION": accessor(b"".join(struct.pack("<3f", *v) for v in m.at), n, 5126, "VEC3", min=[min(c) for c in zip(*m.at)], max=[max(c) for c in zip(*m.at)]),
            "NORMAL": accessor(b"".join(struct.pack("<3f", *v) for v in m.normals), n, 5126, "VEC3"),
            "TEXCOORD_0": accessor(b"".join(struct.pack("<2f", *v) for v in m.uvs), n, 5126, "VEC2"),
            "COLOR_0": accessor(b"".join(struct.pack("<4B", *map(byte, v), 255) for v in m.colors), n, 5121, "VEC4", normalized=True)},
            "indices": accessor(struct.pack(f"<{len(m.order)}H", *m.order), len(m.order), 5123, "SCALAR")})
    images = [{"bufferView": view(p), "mimeType": "image/png"} for p in pictures]
    while len(data) % 4: data.append(0)
    j = {"asset": {"version": "2.0", "generator": "make_things.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": primitives}], "materials": materials,
         "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}
    if images: j["images"] = images; j["textures"] = [{"source": i} for i in range(len(images))]
    text = json.dumps(j, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(data), 0x004E4942) + bytes(data)
    open(os.path.join(ASSETS, name), "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)
    print(name, sum(len(m.order) for m in meshes) // 3, "triangles,", len(body) // 1024, "KB")


def tree():
    wood, leaves, high, middle = Mesh(), Mesh(), 5.4, (0, 4.6, 0)
    def tube(path, radii, sides):
        first, up = len(wood.at), 0
        for k, (p, r) in enumerate(zip(path, radii)):
            along = unit(sub(path[min(k + 1, len(path) - 1)], path[max(k - 1, 0)])); a = unit(cross(along, (0.31, 0.05, 0.95))); b = cross(a, along)
            if k: up += math.dist(p, path[k - 1])
            for x in range(sides + 1):
                turn = x / sides * 2 * math.pi; n = add(mul(a, math.cos(turn)), mul(b, -math.sin(turn)))
                wood.put(add(p, mul(n, r)), n, (x / sides * 2, up * 0.8), (0.55 + 0.45 * between(p[1] / 1.2, 0, 1),) * 3)
        for k in range(len(path) - 1):
            for x in range(sides): a = first + k * (sides + 1) + x; b = a + sides + 1; wood.order += [a, a + 1, b + 1, a, b + 1, b]
    def card(at, way, size, tint):
        # Two crossed pictures of a twig. Their normals point out of the crown, so light falls on it as on one soft body.
        a = unit(cross(way, (R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))))
        for side in (a, cross(way, a)):
            first = len(leaves.at)
            for u, v in ((0, 1), (1, 1), (1, 0), (0, 0)):
                p = add(add(at, mul(side, (u - .5) * size)), mul(way, (1 - v) * size)); out = sub(p, middle)
                k = 0.5 + 0.5 * min(1, math.hypot(out[0], out[1] * 1.05, out[2]) / 2.7) ** 1.6
                leaves.put(p, unit((out[0], out[1] * 0.8 + 0.7, out[2])), (u, v), mul(tint, k))
            leaves.order += [first, first + 1, first + 2, first, first + 2, first + 3]
    def trunk(y): t = y / high; return 0.28 * math.sin(t * 2.6), y, 0.2 * math.sin(t * 3.7 + 1) - 0.168
    ys = [-0.25] + [high * k / 16 for k in range(17)]
    tube([trunk(y) for y in ys], [0.30 * (1 - max(y, 0) / high) ** 0.75 + 0.03 + 0.17 * math.exp(-max(y, 0) * 3.2) for y in ys], 12)
    branches, steps = 20, 7
    for i in range(branches):
        part = i / (branches - 1); around = i * 2.39996 + R.uniform(-.25, .25); long = (2.7 - 1.35 * part) * R.uniform(.88, 1.1); lift = 0.38 + 0.8 * part
        at = trunk(1.75 + (high - 1.85) * part ** 0.92); way = unit((math.cos(around) * math.cos(lift), math.sin(lift), math.sin(around) * math.cos(lift))); path = [at]
        for k in range(steps): way = unit(add(way, (R.uniform(-.15, .15), R.uniform(-.02, .15), R.uniform(-.15, .15)))); at = add(at, mul(way, long / steps)); path.append(at)
        tube(path, [0.09 * (1 - 0.5 * part) * (1 - 0.88 * k / steps) + 0.006 for k in range(steps + 1)], 6)
        for s in range(9):
            k = min(2 + s * 5 // 8, steps); a = R.uniform(0, 6.28); p = path[k]
            d = unit(add(mul(unit(sub(p, path[k - 1])), 0.8), (math.cos(a) * 0.8, R.uniform(-.15, .75), math.sin(a) * 0.8))); size = long * R.uniform(.24, .38)
            tube([p, add(p, mul(d, size))], [0.016, 0.004], 4)
            for q in range(8):
                g = R.uniform(.78, 1); tint = (g * R.uniform(.9, 1), g, g * R.uniform(.8, 1))
                card(add(p, mul(d, size * R.uniform(.15, 1.05))), unit(add(d, (R.uniform(-1.1, 1.1), R.uniform(-.7, 1.0), R.uniform(-1.1, 1.1)))), R.uniform(.55, .8), tint)
    save("tree.glb", [wood, leaves], [
        {"name": "Bark", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 0.95}},
        {"name": "Leaves", "pbrMetallicRoughness": {"baseColorTexture": {"index": 1}, "metallicFactor": 0, "roughnessFactor": 0.7}, "alphaMode": "MASK", "alphaCutoff": 0.42, "doubleSided": True}], [bark(), twig()])


def grass(side=2.0, blades=520):
    m = Mesh()
    for _ in range(blades):
        x, z, turn = R.uniform(-side / 2, side / 2), R.uniform(-side / 2, side / 2), R.uniform(0, 6.283); long, wide, lean = R.uniform(.16, .42), R.uniform(.009, .016), R.uniform(0, .13)
        c, s = math.cos(turn), math.sin(turn); g = R.uniform(.75, 1.05); first = len(m.at); n = unit((-s, 0.6, c))
        for t, w in ((0, 1), (.55, .75), (1, 0)):
            for k in ((-1, 1) if w else (0,)): m.put((x + c * k * w * wide - s * lean * t * t, long * t, z + s * k * w * wide + c * lean * t * t), n, (k * .5 + .5, 1 - t), (g * (.10 + .20 * t), g * (.17 + .27 * t), g * (.04 + .05 * t)))
        m.order += [first, first + 1, first + 3, first, first + 3, first + 2, first + 2, first + 3, first + 4]
    save("grass.glb", [m], [{"name": "Grass", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.9}, "doubleSided": True}])


tree()
grass()
hills = [(noise(64, 3, 5), .6), (noise(64, 7, 6), .4)]
open(os.path.join(ASSETS, "gusts.png"), "wb").write(png(64, 0, lambda x, y: (255 * between((sum(f(x, y) * k for f, k in hills) - .5) * 1.7 + .5, 0, 1),)))
