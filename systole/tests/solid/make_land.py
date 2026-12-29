#!/usr/bin/env python3
"""Makes the models of this test: a land with a hill, a dip and a wall, and a bowl. Each triangle has corners of its own, as when a program
exports something with hard edges, so what stands on it has to find out by itself which of them are neighbors."""
import json, math, os, struct

def write(name, triangles, color):
    points = [p for t in triangles for p in t]
    data = b"".join(struct.pack("<3f", *p) for p in points)
    low = [min(p[i] for p in points) for i in range(3)]; high = [max(p[i] for p in points) for i in range(3)]
    f = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "material": 0}]}], "materials": [{"name": name, "pbrMetallicRoughness": {"baseColorFactor": color, "metallicFactor": 0}}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(points), "type": "VEC3", "min": low, "max": high}],
         "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(data)}], "buffers": [{"byteLength": len(data)}]}
    text = json.dumps(f, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", name + ".glb"), "wb") as out:
        out.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(data), b"BIN\0") + data)
    print(name, len(triangles), "triangles")

def sheet(xs, zs, height):
    """Squares between these places, each of two triangles that face up."""
    at = lambda x, z: (x, height(x, z), z); out = []
    for x, x2 in zip(xs, xs[1:]):
        for z, z2 in zip(zs, zs[1:]): a, b, c, d = at(x, z), at(x, z2), at(x2, z2), at(x2, z); out += [(a, b, c), (a, c, d)]
    return out

def hill(x, z): return round(2.5 * math.exp(-((x - 6) ** 2 + z ** 2) / 12) - 1.2 * math.exp(-((x + 7) ** 2 + (z - 3) ** 2) / 9), 4)
steps = [i - 12 for i in range(25)]
wall = [((-12, 0, -9), (12, 0, -9), (12, 4, -9)), ((-12, 0, -9), (12, 4, -9), (-12, 4, -9))]
write("land", sheet(steps, steps, hill) + wall, [0.35, 0.5, 0.25, 1])
rim = [i / 4 - 1.5 for i in range(13)]
write("bowl", sheet(rim, rim, lambda x, z: round((x * x + z * z) * 0.35, 4)), [0.7, 0.45, 0.3, 1])
