"""Makes the models and the picture in assets/: a brass vase, a glazed bowl, a glass ball, and the tiles of the floor."""
import json, math, os, random, struct, zlib

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def png(name, side, dot):
    rows = b"".join(b"\0" + bytes(c for x in range(side) for c in dot(x, y)) for y in range(side))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    open(os.path.join(ASSETS, name), "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def turned(name, outline, material, around=48):
    """A model as from a potter's wheel. `outline` has the radius and the height of points, from the bottom outside to the end."""
    at, normals, corners = [], [], []
    for i, (r, y) in enumerate(outline):
        (r0, y0), (r1, y1) = outline[max(i - 1, 0)], outline[min(i + 1, len(outline) - 1)]
        long = math.hypot(r1 - r0, y1 - y0) or 1
        nr, ny = (y1 - y0) / long, (r0 - r1) / long
        for k in range(around + 1):
            a = k / around * 2 * math.pi
            at.append((r * math.cos(a), y, -r * math.sin(a))); normals.append((nr * math.cos(a), ny, -nr * math.sin(a)))
    for i in range(len(outline) - 1):
        for k in range(around):
            a, b = i * (around + 1) + k, (i + 1) * (around + 1) + k
            corners += [a, a + 1, b + 1, a, b + 1, b]
    parts = [b"".join(struct.pack("<3f", *v) for v in at), b"".join(struct.pack("<3f", *v) for v in normals), struct.pack(f"<{len(corners)}H", *corners)]
    data = b"".join(parts); data += b"\0" * (-len(data) % 4)
    views = [{"buffer": 0, "byteOffset": sum(map(len, parts[:i])), "byteLength": len(p)} for i, p in enumerate(parts)]
    low, high = [min(c) for c in zip(*at)], [max(c) for c in zip(*at)]
    j = {
        "asset": {"version": "2.0", "generator": "make_things.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "materials": [material],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2, "material": 0}]}], "buffers": [{"byteLength": len(data)}], "bufferViews": views,
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(at), "type": "VEC3", "min": low, "max": high}, {"bufferView": 1, "componentType": 5126, "count": len(at), "type": "VEC3"}, {"bufferView": 2, "componentType": 5123, "count": len(corners), "type": "SCALAR"}],
    }
    if "extensions" in material: j["extensionsUsed"] = list(material["extensions"])
    text = json.dumps(j, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(data), 0x004E4942) + data
    open(os.path.join(ASSETS, name), "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)


def curve(points, steps=8):
    """A smooth line through points."""
    p, out = [points[0], *points, points[-1]], []
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            out.append(tuple(max(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3), 0 if k == 0 else -9) for k, (a, b, c, d) in enumerate(zip(p[i - 1], p[i], p[i + 1], p[i + 2]))))
    return out + [points[-1]]


def tile(x, y):
    # Four by four stones, each a little lighter or darker than the others.
    n = (x // 32) + (y // 32) * 4
    base = 176 + random.Random(n).randint(-18, 18) + random.Random(x * 997 + y).randint(-5, 5)
    if min(x % 32, y % 32) < 1: base = 104
    return base, int(base * 0.93), int(base * 0.83)


paint = lambda color, metal, rough: {"pbrMetallicRoughness": {"baseColorFactor": color, "metallicFactor": metal, "roughnessFactor": rough}}
os.makedirs(ASSETS, exist_ok=True)
png("tiles.png", 128, tile)
turned("vase.glb", curve([(0, 0), (0.17, 0), (0.18, 0.03), (0.13, 0.1), (0.27, 0.42), (0.24, 0.66), (0.1, 0.84), (0.11, 0.94), (0.17, 1.0), (0.15, 1.0), (0.08, 0.9), (0.0, 0.8)]), paint([0.95, 0.68, 0.32, 1], 1, 0.28))
turned("bowl.glb", curve([(0, 0), (0.16, 0), (0.16, 0.05), (0.36, 0.2), (0.46, 0.38), (0.44, 0.38), (0.33, 0.22), (0.15, 0.1), (0, 0.08)]), paint([0.03, 0.2, 0.3, 1], 0, 0.12))
turned("ball.glb", [(max(math.sin(a / 24 * math.pi), 0) * 0.36, 0.36 - math.cos(a / 24 * math.pi) * 0.36) for a in range(25)], {**paint([0.86, 0.97, 0.93, 1], 0, 0.04), "extensions": {"KHR_materials_transmission": {"transmissionFactor": 0.92}}})
