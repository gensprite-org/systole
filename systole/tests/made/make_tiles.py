"""Makes assets/tiles.png: 4 by 4 tiles of 8 by 8 dots. Tiles next to each other have loud colors, so that it shows if one of them gets
onto another."""
import os, struct, zlib

SIDE, COUNT = 8, 4
# stone, loud, grass, loud ...; a plant with holes; and the rest is loud.
STONE, GRASS, PLANT = 5, 7, 8


def dot(x, y):
    n, u, v = y // SIDE * COUNT + x // SIDE, x % SIDE, y % SIDE
    speck = (u * 7 + v * 13 + u * v * 3) % 5 * 6
    if n == STONE: return (105, 105, 112, 255) if v in (0, 4) or u == (0 if v < 4 else 4) else (150 + speck, 150 + speck, 156 + speck, 255)
    if n == GRASS: return (96 + speck, 170 + speck, 70 + speck, 255)
    if n == PLANT: return (70, 160 - v * 8, 60, 255) if abs(u - 3.5) + 0.5 <= v * 0.5 + 1 and (u + v) % 3 else (255, 0, 200, 0)
    return [(255, 0, 60, 255), (0, 255, 255, 255), (255, 240, 0, 255)][(n + n // COUNT) % 3]


wide = SIDE * COUNT
rows = b"".join(b"\0" + bytes(c for x in range(wide) for c in dot(x, y)) for y in range(wide))
chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tiles.png"), "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, wide, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
