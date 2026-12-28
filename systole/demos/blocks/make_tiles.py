"""Makes assets/blocks.png: 4 by 4 tiles of 16 by 16 dots, for the blocks of the game."""
import math, os, random, struct, zlib

SIDE, COUNT = 16, 4
rng = random.Random(3)
SPECKS = [[[rng.random() for _ in range(SIDE)] for _ in range(SIDE)] for _ in range(COUNT * COUNT)]


def near(n, u, v):
    """Specks that hang together with those next to them, and go on at the other side of the tile."""
    return sum(SPECKS[n][(v + b) % SIDE][(u + a) % SIDE] for a in (0, 1) for b in (0, 1)) / 4


def shaded(color, by): return tuple(min(255, max(0, round(c * by))) for c in color) + (255,)
def earth(n, u, v): return shaded((134, 96, 67), .82 + .36 * near(n, u, v))
def grass(n, u, v): return shaded((104, 168, 72), .84 + .32 * near(n, u, v))


def grass_side(n, u, v): return grass(n, u, v) if v < 3 + (SPECKS[n][0][u] > .5) + (SPECKS[n][1][u] > .75) else earth(n, u, v)
def stone(n, u, v): return shaded((128, 130, 136), .8 + .4 * near(n, u // 2 * 2, v) - .12 * (SPECKS[n][v][u] > .93))
def sand(n, u, v): return shaded((222, 206, 152), .92 + .14 * SPECKS[n][v][u])
def bark(n, u, v): return shaded((104, 78, 48), (.72 if u % 4 == 3 else 1) * (.86 + .26 * SPECKS[n][v // 3][u]))


def rings(n, u, v):
    far = max(abs(u - 7.5), abs(v - 7.5))
    return bark(5, u, v) if far > 7 else shaded((178, 142, 92), .84 if int(far) % 3 == 1 else 1.02)


def leaves(n, u, v): return (60, 110, 45, 0) if near(n, u, v) < .4 else shaded((66, 128, 52), .7 + .6 * near(n, u, v))


def flower(n, u, v):
    x, y = u - 7.5, v - 5.5
    if math.hypot(x, y) < 1.3: return 250, 205, 70, 255
    if math.hypot(x, y) < 3.6 and (abs(x) < 1.6 or abs(y) < 1.6): return shaded((232, 84, 96), .9 + .2 * SPECKS[n][v][u])
    if v > 8 and u in (7, 8): return shaded((74, 140, 58), .85 + .3 * SPECKS[n][v][u])
    if v > 10 and abs(abs(x) - (15.5 - v) * .8) < 1: return 84, 152, 64, 255
    return 90, 140, 70, 0


def planks(n, u, v): return shaded((186, 146, 92), .68 if v % 4 == 3 or (u + v // 4 * 7) % SIDE == 0 else .9 + .16 * SPECKS[n][v][u // 4])


def bricks(n, u, v):
    if v % 4 == 3 or (u + v // 4 % 2 * 4) % 8 == 7: return shaded((196, 188, 178), .95)
    return shaded((168, 82, 66), .84 + .3 * SPECKS[n][v // 4][(u + v // 4 % 2 * 4) % SIDE // 8])


def water(n, u, v): return shaded((62, 122, 196), .92 + .2 * near(n, u // 2 * 2, v))


TILES = [grass, grass_side, earth, stone, sand, bark, rings, leaves, flower, planks, bricks, water]


def dot(x, y):
    n = y // SIDE * COUNT + x // SIDE
    return TILES[n](n, x % SIDE, y % SIDE) if n < len(TILES) else (255, 0, 200, 255)


wide = SIDE * COUNT
rows = b"".join(b"\0" + bytes(c for x in range(wide) for c in dot(x, y)) for y in range(wide))
chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "blocks.png"), "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, wide, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
