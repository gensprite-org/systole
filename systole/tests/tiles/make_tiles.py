#!/usr/bin/env python3
"""Makes the picture and the level of this test. The level is wider than a block of tiles, which is 32, so that somebody who walks through it
gets from one block to the next. Every tile has an edge of another color: where a neighbor on the picture shows through, one can see it."""
import json, os, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE = 16

def tile(kind, x, y):
    edge = x in (0, SIDE - 1) or y in (0, SIDE - 1)
    if kind == "grass": return (90, 200, 80, 255) if y < 5 else (120, 80, 50, 255)
    if kind == "dirt": return (140, 95, 60, 255) if (x * 7 + y * 5) % 11 == 0 else (120, 80, 50, 255)
    if kind == "brick": return (90, 90, 110, 255) if edge else (150, 150, 175, 255)
    if kind == "coin": return (255, 205, 40, 255) if (x - 7.5) ** 2 + (y - 7.5) ** 2 < 25 else (0, 0, 0, 0)
    if kind == "spike": return (230, 230, 240, 255) if abs(x - 7.5) <= y / 2 else (0, 0, 0, 0)
    if kind == "glass": return (160, 220, 255, 90)
    return (255, 0, 255, 255)  # Nothing in the level uses this one, so nobody may see it.

SHEET = [["grass", "dirt", "brick", "bad"], ["coin", "spike", "glass", "bad"]]

def png(path, rows):
    raw = b"".join(b"\0" + b"".join(struct.pack("4B", *p) for p in row) for row in rows)
    part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    with open(path, "wb") as f: f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", len(rows[0]), len(rows), 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 9)) + part(b"IEND", b""))

png(os.path.join(HERE, "assets", "tiles.png"), [[tile(kind, x, y) for kind in line for x in range(SIDE)] for line in SHEET for y in range(SIDE)])

WIDE, HIGH = 72, 12
level = [["."] * WIDE for _ in range(HIGH)]
def fill(x0, x1, y0, y1, letter):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1): level[HIGH - 1 - y][x] = letter
fill(0, WIDE - 1, 0, 1, "d"); fill(0, WIDE - 1, 2, 2, "#")
fill(0, 0, 3, HIGH - 1, "b"); fill(WIDE - 1, WIDE - 1, 3, HIGH - 1, "b")
fill(12, 15, 5, 5, "b"); fill(20, 20, 3, 4, "b"); fill(21, 22, 3, 3, "b")
fill(44, 46, 0, 2, "."); fill(44, 46, 0, 0, "^")
fill(50, 52, 6, 8, "~")
for x in (6, 7, 8, 13, 14, 40): fill(x, x, 6 if x in (13, 14) else 3, 6 if x in (13, 14) else 3, "o")
fill(3, 3, 3, 3, "P")
cave = ["bbbbbb", "b....b", "b.P..b", "bbbbbb"]
kinds = {"#": {"frame": 0, "solid": True}, "d": {"frame": 1, "solid": True}, "b": {"frame": 2, "solid": True}, "o": {"frame": 4}, "^": {"frame": 5}, "~": {"frame": 6}, "P": {}}
lines = lambda items: ",\n".join(items)
maps = lines('    "%s": [\n%s\n    ]' % (name, lines('      "%s"' % "".join(row) for row in rows)) for name, rows in (("main", level), ("cave", cave)))
with open(os.path.join(HERE, "assets", "level.json"), "w") as f:
    f.write('{\n  "image": "tiles.png", "columns": 4, "rows": 2, "size": 1,\n  "kinds": {\n%s\n  },\n  "maps": {\n%s\n  }\n}\n' % (lines("    %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in kinds.items()), maps))
