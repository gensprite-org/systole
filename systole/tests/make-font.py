#!/usr/bin/env python3
"""Makes the font of the tests, so that nobody else's is needed: tests/words/assets/fonts/tiny.ttf, and its bytes for
pkg/type/font_tests.blood. It has a space, `A` (a box), `o` (round) and `Я` (the box, put together from another glyph), and
weights from 300 to 900. At 900 the box is wider by 0.2."""
import os, struct
P = lambda f, *a: struct.pack('>' + f, *a)
def glyph(points, ends):
    xs, ys = [p[0] for p in points], [p[1] for p in points]; b = P('5h', len(ends), min(xs), min(ys), max(xs), max(ys)) + b''.join(P('H', e) for e in ends) + P('H', 0) + bytes(p[2] for p in points)
    for v in (xs, ys): b += b''.join(P('h', y - x) for x, y in zip([0] + v, v))
    return b + b'\0' * (-len(b) % 4)
box = glyph([(100, 0, 1), (100, 700, 1), (500, 700, 1), (500, 0, 1)], [3])
# All four points are beside the line, so the ones on it are in the middle between them.
ring = glyph([(100, 100, 0), (100, 500, 0), (500, 500, 0), (500, 100, 0)], [3])
pair = P('5h', -1, 150, 0, 550, 700) + P('HHhh', 0x0003, 2, 50, 0)
glyphs = [b'', b'', box, pair + b'\0' * (-len(pair) % 4), ring]; wide = [500, 300, 600, 700, 600]
loca = b''.join(P('H', sum(map(len, glyphs[:i])) // 2) for i in range(len(glyphs) + 1))
letters = [(0x20, 1), (0x41, 2), (0x6f, 4), (0x42f, 3), (0xffff, 0)]; n = len(letters)
sub = P('4H', 4, 16 + 8 * n, 0, n * 2) + P('3H', 0, 0, 0) + b''.join(P('H', c) for c, _ in letters) + P('H', 0) + b''.join(P('H', c) for c, _ in letters) + b''.join(P('H', (g - c) & 0xffff) for c, g in letters) + P('H', 0) * n
def moves(xs):
    """How far each point moves to the side at the greatest weight; all of them stay at their height."""
    data = b'\0' + bytes([0x40 | len(xs) - 1]) + b''.join(P('h', x) for x in xs) + bytes([0x80 | len(xs) - 1]); b = P('HH', 1, 10) + P('HH', len(data), 0xa000) + P('h', 0x4000) + data; return b + b'\0' * (-len(b) % 4)
bent = [b'', b'', moves([0, 0, 200, 200, 0, 200, 0, 0]), moves([0, 0, 200, 0, 0]), b'']
gvar = P('HHHHIHHI', 1, 0, 1, 0, 20 + 4 * 6, 5, 1, 20 + 4 * 6) + b''.join(P('I', sum(map(len, bent[:i]))) for i in range(6)) + b''.join(bent)
tables = {
    b'cmap': P('HHHHI', 0, 1, 3, 1, 12) + sub, b'fvar': P('HHHHHHHH', 1, 0, 16, 2, 1, 20, 0, 4) + b'wght' + P('iii', 300 << 16, 400 << 16, 900 << 16) + P('HH', 0, 256), b'glyf': b''.join(glyphs), b'gvar': gvar,
    b'head': P('HHIIIHH', 1, 0, 0, 0, 0x5f0f3cf5, 0, 1000) + b'\0' * 16 + P('4h', 100, 0, 550, 700) + P('HHhhh', 0, 8, 2, 0, 0), b'hhea': P('HHhhh', 1, 0, 800, -200, 0) + b'\0' * 24 + P('H', len(wide)),
    b'hmtx': b''.join(P('Hh', w, 0) for w in wide), b'loca': loca, b'maxp': P('IH', 0x5000, len(glyphs))}
at = 12 + 16 * len(tables); head, body = P('IHHHH', 0x10000, len(tables), 0, 0, 0), b''
for name, b in tables.items(): head += name + P('III', 0, at + len(body), len(b)); body += b + b'\0' * (-len(b) % 4)
here = os.path.dirname(os.path.abspath(__file__)); open(here + '/words/assets/fonts/tiny.ttf', 'wb').write(head + body)
path = here + '/../pkg/type/font_tests.blood'; mark = 'const TINY: str = "'
if os.path.exists(path):
    s = open(path).read(); a = s.index(mark) + len(mark); open(path, 'w').write(s[:a] + (head + body).hex() + s[s.index('"', a):])
print(len(head + body), 'bytes')
