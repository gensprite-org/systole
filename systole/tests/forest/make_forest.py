#!/usr/bin/env python3
"""Makes the models of this test and the files with the places of their copies. Everything is the same every time.

`make_forest.py entities` also makes the two forests with an entity for each plant, as they were before there was `copies`. The
large one is not in the repository."""
import json, math, os, random, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def png(side, dot):
    rows = b"".join(b"\0" + bytes(c for x in range(side) for c in dot(x, y)) for y in range(side))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def model(name, parts, picture=None, turns=False):
    """`parts` are pairs of a material and triangles, each of three corners with a place, a direction and a spot on the picture. One that
    `turns` has a clip that does that."""
    data, views, accessors, primitives, materials = b"", [], [], [], []
    def view(b):
        nonlocal data
        data += b"\0" * (-len(data) % 4); views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(b)}); data += b
        return len(views) - 1
    for material, triangles in parts:
        seen, order = {}, []
        for t in triangles:
            for p, n, uv in t:
                key = tuple(round(x, 4) for x in (*p, *n, *uv)); order.append(seen.setdefault(key, len(seen)))
        rows = list(seen); use = {}
        for word, a, b, kind in (("POSITION", 0, 3, "VEC3"), ("NORMAL", 3, 6, "VEC3"), ("TEXCOORD_0", 6, 8, "VEC2")):
            own = [r[a:b] for r in rows]
            x = {"bufferView": view(b"".join(struct.pack(f"<{b - a}f", *r) for r in own)), "componentType": 5126, "count": len(own), "type": kind}
            if word == "POSITION": x["min"], x["max"] = [min(c) for c in zip(*own)], [max(c) for c in zip(*own)]
            accessors.append(x); use[word] = len(accessors) - 1
        accessors.append({"bufferView": view(struct.pack(f"<{len(order)}H", *order)), "componentType": 5123, "count": len(order), "type": "SCALAR"})
        primitives.append({"attributes": use, "indices": len(accessors) - 1, "material": len(materials)}); materials.append(material)
    j = {"asset": {"version": "2.0", "generator": "make_forest.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "materials": materials, "meshes": [{"primitives": primitives}]}
    if picture: j.update(images=[{"bufferView": view(picture), "mimeType": "image/png"}], textures=[{"source": 0}])
    if turns:
        accessors.append({"bufferView": view(struct.pack("<2f", 0, 1)), "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0], "max": [1]})
        accessors.append({"bufferView": view(struct.pack("<8f", 0, 0, 0, 1, 0, 1, 0, 0)), "componentType": 5126, "count": 2, "type": "VEC4"})
        j["animations"] = [{"name": "Turn", "channels": [{"sampler": 0, "target": {"node": 0, "path": "rotation"}}], "samplers": [{"input": len(accessors) - 2, "output": len(accessors) - 1}]}]
    data += b"\0" * (-len(data) % 4); j.update(bufferViews=views, accessors=accessors, buffers=[{"byteLength": len(data)}])
    text = json.dumps(j, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(data), 0x004E4942) + data
    open(os.path.join(HERE, "assets", name), "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)
    return sum(len(t) for _, t in parts)


def dull(name, color, **more): return {"name": name, "pbrMetallicRoughness": {"baseColorFactor": [*color, 1], "metallicFactor": 0, "roughnessFactor": 0.9}, **more}
def unit(v): n = math.sqrt(sum(x * x for x in v)) or 1; return tuple(x / n for x in v)
def flat(a, b, c):
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    n = unit((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]))
    return [(p, n, (0, 0)) for p in (a, b, c)]


def cone(low, high, wide, top, around, jag=0.0):
    """A cone from the height `low`, `wide` meters there, to `high`, with its bottom closed. Every second corner is `jag` farther in and higher."""
    out = []
    ring = [(math.cos(k / around * 2 * math.pi) * wide * (1 - jag * (k % 2)), low + (high - low) * jag * 0.6 * (k % 2), math.sin(k / around * 2 * math.pi) * wide * (1 - jag * (k % 2))) for k in range(around)]
    for k in range(around):
        a, b = ring[k], ring[(k + 1) % around]
        if top > 0:
            c, d = [(p[0] / wide * top, high, p[2] / wide * top) for p in (a, b)]
            out += [flat(b, a, c), flat(b, c, d)]
        else: out.append(flat(b, a, (0, high, 0)))
        if jag: out.append(flat(a, b, (0, low + (high - low) * 0.45, 0)))
    return out


def stone(rounds):
    """A ball of triangles, each cut into four `rounds` times, that is pushed in and out."""
    g = (1 + math.sqrt(5)) / 2
    v = [unit(p) for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    t = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    t = [tuple(v[i] for i in x) for x in t]
    for _ in range(rounds):
        middle = lambda a, b: unit([(a[i] + b[i]) / 2 for i in range(3)])
        t = [y for a, b, c in t for m, n, o in [(middle(a, b), middle(b, c), middle(c, a))] for y in ((a, m, o), (b, n, m), (c, o, n), (m, n, o))]
    def pushed(p):
        r = 1 + 0.16 * math.sin(p[0] * 3.1 + 1) * math.cos(p[2] * 2.7) + 0.09 * math.sin(p[1] * 6.3 + p[0] * 5)
        return (p[0] * r * 0.62, p[1] * r * 0.4 + 0.18, p[2] * r * 0.5)
    return [flat(*[pushed(p) for p in x]) for x in t]


def fern():
    """Nine leaves that bend outward, cut out of a picture."""
    out = []
    for k in range(9):
        a = k / 9 * 2 * math.pi; c, s = math.cos(a), math.sin(a)
        line = [(0.02 + 0.62 * x, 0.02 + 0.62 * math.sin(x * 2.1) * (0.85 + 0.15 * (k % 3))) for x in (0, 0.25, 0.5, 0.75, 1)]
        for i in range(4):
            (r0, y0), (r1, y1) = line[i], line[i + 1]
            n = unit((-(y1 - y0) * c, r1 - r0, -(y1 - y0) * s))
            at = lambda r, y, w: (r * c - w * s, y, r * s + w * c)
            q = [(at(r0, y0, -0.13), n, (0, 1 - i / 4)), (at(r0, y0, 0.13), n, (1, 1 - i / 4)), (at(r1, y1, 0.13), n, (1, 1 - (i + 1) / 4)), (at(r1, y1, -0.13), n, (0, 1 - (i + 1) / 4))]
            out += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return out


def leaf(x, y):
    u, v = abs((x + 0.5) / 32 - 1), 1 - (y + 0.5) / 64
    is_there = u < 0.07 or (u < 0.95 * (1 - v) ** 0.7 * min(v * 5, 1) and (v * 13 - u * 1.2) % 1 < 0.62)
    return (70, 128 - int(u * 30), 48, 255) if is_there else (70, 120, 48, 0)


def make_models():
    needles, bark, gray = dull("needles", (0.035, 0.11, 0.04)), dull("bark", (0.12, 0.07, 0.04)), dull("stone", (0.21, 0.2, 0.18))
    tiers = [(0.7 + i * 0.62, 2.0 + i * 0.66, 1.75 * (1 - i / 10.5)) for i in range(9)]
    model("spruce.glb", [(needles, [t for low, high, wide in tiers for t in cone(low, high, wide, 0, 40, 0.22)]), (bark, cone(0, 6.4, 0.16, 0.03, 10))])
    model("spruce-far.glb", [(needles, [t for low, high, wide in ((0.75, 3.3, 1.62), (2.4, 5.0, 1.2), (4.2, 7.1, 0.72)) for t in cone(low, high, wide, 0, 7, 0.01)]), (bark, cone(0, 1.2, 0.15, 0.13, 4))])
    model("rock.glb", [(gray, stone(2))]); model("rock-far.glb", [(gray, stone(0))]); model("mill.glb", [(gray, stone(0))], turns=True)
    leaves = {"name": "leaves", "alphaMode": "MASK", "alphaCutoff": 0.5, "doubleSided": True, "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 0.8}}
    model("fern.glb", [(leaves, fern())], png(64, leaf))


KINDS = [
    {"models": [{"file": "spruce.glb", "until": 28}, {"file": "spruce-far.glb", "until": 90}]},
    {"models": [{"file": "rock.glb", "until": 18}, {"file": "rock-far.glb", "until": 60}]},
    {"models": [{"file": "fern.glb", "until": 26}]},
]


WIND = {"shader": "materials/wind.wgsl"}


def places(n, side, seed):
    """`n` places in a square, with a clearing in the middle for the camera."""
    r, out = random.Random(seed), []
    while len(out) < n:
        x, z = r.uniform(-side / 2, side / 2), r.uniform(-side / 2, side / 2)
        kind = r.choices((0, 1, 2), (14, 12, 74))[0]
        if math.hypot(x, z) < (5, 3.5, 1.5)[kind]: continue
        lean = (4, 180, 10)[kind]
        out.append([kind, round(x, 2), 0, round(z, 2), round(r.uniform(-lean, lean)), round(r.uniform(0, 360)), 0, round(r.uniform(0.7, 1.3), 2)])
    return out


def write(path, text): open(os.path.join(HERE, path), "w").write(text)
def rows(items): return ",\n".join(json.dumps(x, separators=(",", ":")) for x in items)
def copies(path, spots, kinds=KINDS): write("assets/" + path, '{"kinds":[\n%s\n],"places":[\n%s\n]}\n' % (rows(kinds), rows(spots)))
def kind(*models): return {"models": [{"file": f, "until": u} for f, u in models]}
def scene(path, things, folder="scenes/", prefabs=""): write(folder + path, '{"version":1,%s"entities":[\n%s\n]}\n' % (prefabs, rows(things)))


def around(side):
    """What both kinds of forest have: a morning with long shadows, and a lamp in the clearing."""
    return [
        {"id": "camera", "transform": {"pos": {"y": 1.7, "z": 2}, "rot": {"x": -4, "y": 20}}, "camera": {"fov": 60}},
        {"id": "sun", "transform": {"rot": {"x": -32, "y": 55}}, "light": {"color": "#ffe2b8", "strength": 1.4, "shadows": True}},
        {"id": "air", "sky": {"strength": 0.8}, "surroundings": {"sky_shadows": True}, "corners": {}, "tones": {}, "fog": {"color": "#c9d8e4", "near": 30, "far": 110}},
        {"id": "lamp", "transform": {"pos": {"x": -1.2, "y": 1.1, "z": -2.5}}, "light": {"kind": "point", "color": "#ffb060", "strength": 3, "range": 8, "falloff": 1.5, "shadows": True}},
        {"id": "ground", "mesh": {"shape": "plane", "size": {"x": side + 60, "y": 1, "z": side + 60}, "color": "#4c4a30"}},
    ]


def entity(n, row, look={}, **more):
    kind, x, y, z, rx, ry, rz, size = row
    return {"id": f"plant-{n + 1}", **more, "transform": {"pos": {"x": x, "y": y, "z": z}, "rot": {"x": rx, "y": ry, "z": rz}, "scale": {"x": size, "y": size, "z": size}}, "model": {"file": KINDS[kind]["models"][0]["file"], **look}}


def between():
    """Plants at so many meters from the camera that some are between two models, or about to vanish: a whole one, some on the way, and what comes then."""
    spots = []
    for kind, middle, wide, turns, aways in ((0, 0, 3.9, 20, (21, 25, 26, 27, 33)), (1, -2.4, 1.5, 70, (12, 15, 16, 17, 21)), (2, 4.2, 1.3, 40, (10, 23, 24, 25, 27))):
        for i, away in enumerate(aways):
            x = round(middle * away / 20 + (i - 2) * wide * away / 24, 2)
            spots.append([kind, x, 0, -round(math.sqrt(away ** 2 - x ** 2 - 1.6 ** 2), 3), 0, turns * i, 0, 1])
    copies("between.copies.json", spots)
    scene("between.json", [
        {"id": "camera", "transform": {"pos": {"y": 1.6}, "rot": {"x": 3}}, "camera": {"fov": 26}},
        {"id": "sun", "transform": {"rot": {"x": -40, "y": 65}}, "light": {"color": "#ffe2b8", "strength": 1.4, "shadows": True}},
        {"id": "air", "sky": {"strength": 0.8}},
        {"id": "ground", "mesh": {"shape": "plane", "size": {"x": 90, "y": 1, "z": 90}, "color": "#6c6a50"}},
        {"id": "plants", "copies": {"file": "between.copies.json"}},
    ])


def same():
    """The same few plants three times: as copies that an entity moves, turns and colors, as such copies in a prefab, and as entities whose parent moves and turns them."""
    r = random.Random(5)
    spots = [[k % 3, round(r.uniform(-6, 6), 2), round(r.uniform(-0.2, 0.2), 2), round(r.uniform(-7, 3), 2), round(r.uniform(-20, 20)), round(r.uniform(0, 360)), round(r.uniform(-20, 20)), round(r.uniform(0.4, 1), 2)] for k in range(24)]
    copies("same.copies.json", spots, [kind((k["models"][0]["file"], 500)) for k in KINDS])
    moved = {"pos": {"x": 1, "y": 0.1, "z": -9}, "rot": {"y": 35, "z": 4}, "scale": {"x": 1.1, "y": 0.8, "z": 1.1}}
    look = {"color": "#ffd0b0", "surface": "full", "fogless": True}
    all_ = [
        {"id": "camera", "transform": {"pos": {"y": 3.6, "z": 2}, "rot": {"x": -14}}, "camera": {"fov": 50}},
        {"id": "sun", "transform": {"rot": {"x": -35, "y": 50}}, "light": {"color": "#ffe2b8", "strength": 1.2, "shadows": True}},
        {"id": "lamp", "transform": {"pos": {"x": 2, "y": 2.5, "z": -6}}, "light": {"kind": "point", "color": "#80a0ff", "strength": 5, "range": 9, "shadows": True, "only_on": "plant"}},
        {"id": "air", "sky": {}, "surroundings": {"sky_shadows": True}, "corners": {}, "tones": {}, "fog": {"color": "#c9d8e4", "near": 8, "far": 45}},
        {"id": "ground", "mesh": {"shape": "plane", "size": {"x": 60, "y": 1, "z": 60}, "color": "#6c6a50"}},
    ]
    scene("as-copies.json", all_ + [{"id": "plants", "tags": ["plant"], "transform": moved, "copies": {"file": "same.copies.json", **look}}])
    scene("grove.json", [{"id": "grove", "transform": {}}, {"id": "plants", "parent": "grove", "tags": ["plant"], "copies": {"file": "same.copies.json"}}])
    scene("as-prefab.json", all_ + [{"id": "grove", "prefab": "grove", "transform": moved, "parts": {"plants": {"copies": look}}}], prefabs='"prefabs":{"grove":"scenes/grove.json"},')
    entities = lambda look: [{"id": "plants", "transform": moved}] + [entity(i, row, parent="plants", tags=["plant"], look=look) for i, row in enumerate(spots)]
    scene("as-entities.json", all_ + entities(look))
    # Both once more with shaders of the game: one for everything, and others for what has these names in the models. An entity only gets those that its model has.
    windy = {**look, "material": WIND, "materials": [{"of": "leaves", **WIND, "uniforms": {"strength": 2, "through": 0.6}}, {"of": "stone", "shader": "materials/moss.wgsl"}]}
    def fits(e):
        of = {"spruce.glb": "", "rock.glb": "stone", "fern.glb": "leaves"}[e["model"]["file"]]
        e["model"]["materials"] = [m for m in windy["materials"] if m["of"] == of]
        return e
    scene("windy-copies.json", all_ + [{"id": "plants", "tags": ["plant"], "transform": moved, "copies": {"file": "same.copies.json", **windy}}])
    scene("windy-entities.json", all_ + [e if "model" not in e else fits(e) for e in entities(windy)])


def broken():
    """A scene in which everything about copies is wrong that can be. It isn't with the others, because those have to be right for `systole export`."""
    fine = [0, 1, 0, 2, 0, 90, 0, 1]
    copies("wrong-places.copies.json", [fine, fine[:7], fine, [5, *fine[1:]], [0.5, *fine[1:]], [*fine[:7], 0]], [kind(("fern.glb", 26)), kind(("rock.glb", 18), ("rock-far.glb", 12))])
    copies("wrong-models.copies.json", [fine], [kind(("fren.glb", 26)), kind(("mill.glb", 20)), kind(("few.copies.json", 20))])
    write("assets/no-json.copies.json", '{"kinds":[],\n"places":[[1,2,]]}\n')
    scene("broken.json", [{"id": "camera", "camera": {}}] + [{"id": name, "copies": {"file": name + ".copies.json"}} for name in ("wrong-places", "wrong-models", "no-json", "gone")]
          + [{"id": "wrong-name", "copies": {"file": "few.copies.json", "materials": [{"of": "leafs", **WIND}, {"of": "bark", "shader": "materials/wind.wgsl", "uniforms": {"strenght": 1}}]}}], "checks/")


if __name__ == "__main__":
    make_models(); between(); same(); broken()
    for name, n, side, seed in (("few", 100, 24, 1), ("many", 10000, 200, 2)):
        spots = places(n, side, seed)
        copies(name + ".copies.json", spots)
        # In the small one the game counts the plants next to the camera.
        scene(name + ".json", around(side) + [{"id": "undergrowth", "copies": {"file": name + ".copies.json"}}] + ([{"id": "ranger", "parent": "camera", "nearby": {"within": 6}}] if name == "few" else []))
        if sys.argv[1:] == ["entities"]: scene(name + "-entities.json", around(side) + [entity(i, row) for i, row in enumerate(spots)])
