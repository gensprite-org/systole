"""Makes the pictures in assets/: the ship, and a sheet with three meteors next to each other."""
import math, os, random, struct, zlib

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SIDE, FINE = 96, 4


def png(name, wide, high, dot):
    rows = b"".join(b"\0" + bytes(c for x in range(wide) for c in dot(x, y)) for y in range(high))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    open(os.path.join(ASSETS, name), "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def smooth(color):
    """`color` answers red, green and blue for a place from -1 to 1, or None. Each dot is looked at in 16 places."""
    def dot(x, y):
        seen = [c for i in range(FINE) for k in range(FINE) if (c := color(x // SIDE, ((x % SIDE) + (i + .5) / FINE) / SIDE * 2 - 1, 1 - (y + (k + .5) / FINE) / SIDE * 2))]
        if not seen: return 0, 0, 0, 0
        return *(round(sum(c[j] for c in seen) / len(seen)) for j in range(3)), round(255 * len(seen) / FINE ** 2)
    return dot


def ship(_, x, y):
    x = abs(x)
    if x * x + ((y - .1) / 1.7) ** 2 < .03: return 125, 211, 252
    if y < .9 and x < (.9 - y) * .42 and y > -.75 + x * .5 - .25 * (x < .2): return (226, 232, 240) if x < .3 else (148, 163, 184)


rng = random.Random(5)
BUMPS = [[(rng.uniform(.02, .07), n, rng.uniform(0, 6.28)) for n in (2, 3, 5, 7)] for _ in range(3)]
HOLES = [[(rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(.1, .22)) for _ in range(5)] for _ in range(3)]


def meteor(which, x, y):
    a = math.atan2(y, x)
    if math.hypot(x, y) > .8 + sum(s * math.sin(n * a + p) for s, n, p in BUMPS[which]): return None
    light = 120 + 45 * (y - x) / 1.4
    if any(math.hypot(x - hx, y - hy) < r for hx, hy, r in HOLES[which]): light *= .7
    return light * 1.05, light * .92, light * .8


os.makedirs(ASSETS, exist_ok=True)
png("ship.png", SIDE, SIDE, smooth(ship))
png("meteors.png", SIDE * 3, SIDE, smooth(meteor))
