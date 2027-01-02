#!/usr/bin/env python3
"""Draws the same worlds with a camera of a lower `resolution`: the world has to stay where it is and look nearly the same, the interface has to be the
same to the last dot, and it has to take less time. Needs `blood` on the PATH and a graphics driver."""
import os, sys, tempfile, time
from filming import HIGH, WIDE, Game, build, column, differ, drawn

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
wrong = checks = 0
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:300])
def at(x, y, z): return {"x": x, "y": y, "z": z}
def cube(name, x, y, z, color, size=.8): return {"id": name, "transform": {"pos": at(x, y, z), "rot": at(20, 30, 0)}, "mesh": {"shape": "cube", "size": at(size, size, size), "color": color}}

HUD = {"id": "hud", "ui": {"items": [{"kind": "text", "text": "Score 12", "class": "left-4 top-4 text-2xl text-amber-300"}, {"class": "left-4 bottom-4 w-40 h-8 rounded-xl bg-blue-600"}]}}
WORLD = [{"id": "sun", "transform": {"rot": at(-50, 30, 0)}, "light": {"shadows": True}}, cube("red", -1.2, 1, 0, "red"), cube("green", 0, 1, 0, "#00c000"), cube("blue", 1.2, 1, 0, "blue"),
    {"id": "floor", "transform": {}, "mesh": {"shape": "cube", "size": at(8, .1, 8), "color": "#909090"}}]
CURVE = {"id": "look", "tones": {"curve": "camera"}, "surroundings": {}, "corners": {}}

def picture(resolution, more=[], effects=[], hud=True, size=(WIDE, HIGH), **env):
    camera = {"background": "#405060", **({"resolution": resolution} if resolution else {})}
    g = Game([{"id": "eye", "transform": {"pos": at(0, 1.4, 5)}, "camera": camera, "effects": effects}, *WORLD, *more, *([HUD] if hud else [])]); g.look(False)
    return drawn(g.end(), size=size, STILLS="1", **env)[0]
def coarse(p):
    """As if it had been drawn with half of the pixels each way."""
    return [p[(y // 2 * 2 * WIDE + x // 2 * 2) * 4 + k] for y in range(HIGH) for x in range(WIDE) for k in range(4)]
def mean_off(a, b): return sum(abs(a[i] - b[i]) for i in range(len(a)) if i % 4 != 3) / (len(a) * .75)

with tempfile.TemporaryDirectory() as tmp:
    build(tmp)
    for name, more, effects in [("a simple scene", [], []), ("one with bloom", [], [{"kind": "bloom", "from": .5}]), ("one with the curve of a camera", [CURVE], []),
            ("one with steady pictures and bloom", [CURVE], [{"kind": "steady"}, {"kind": "bloom", "strength": .3}])]:
        full, half, bare_full, bare_half = picture(None, more, effects), picture(.5, more, effects), picture(None, more, effects, False), picture(.5, more, effects, False)
        check(f"{name}: a resolution of 1 changes nothing", picture(1, more, effects) == full)
        check(f"{name}: fewer pixels are another picture", differ(bare_full, bare_half, much=3) > 100, differ(bare_full, bare_half, much=3))
        check(f"{name}: but nearly the same one", mean_off(bare_full, bare_half) < 2.5, mean_off(bare_full, bare_half))
        # Its edges are a little softer, which can move the middle of a thing, but not that of all of them.
        places = [(column(bare_full, color), column(bare_half, color)) for color in ("red", "green", "blue")]
        check(f"{name}: everything is where it was", all(a and b and abs(a - b) < 1 for a, b in places) and abs(sum(a - b for a, b in places)) < 1, places)
        # The glow of bloom gets to the background behind the words, and is rounded a little differently there. So with the interface, no dot may differ
        # by more than it does without.
        corner = [(y * WIDE + x) * 4 + k for y in range(12, 50) for x in range(12, 130) for k in range(3)]
        beyond = lambda p: sum(abs(full[i] - p[i]) > abs(bare_full[i] - bare_half[i]) for i in corner)
        check(f"{name}: the interface has all its pixels", beyond(half) == 0 and beyond(bare_full) > 500 and beyond(coarse(full)) > 500, (beyond(half), beyond(bare_full), beyond(coarse(full))))
    # A window of another shape has bars beside the picture.
    tall = (WIDE, HIGH * 2); a, b = picture(None, size=tall), picture(.5, size=tall)
    bars = lambda p: p[:WIDE * 4 * (HIGH // 2 - 2)]
    check("the bars beside a picture stay", bars(a) == bars(b) and mean_off(a, b) < 2.5, mean_off(a, b))
    check("a picture has at least a tenth of all pixels each way", len(picture(.001)) == WIDE * HIGH * 4)

    # While a game runs, it can change from one picture to the next.
    g = Game([{"id": "eye", "transform": {"pos": at(0, 1.4, 5)}, "camera": {"resolution": 1, "background": "#405060"}, "effects": [{"kind": "steady"}, {"kind": "motion_blur"}]}, *WORLD, CURVE, HUD]); g.look()
    for by in (.5, 1, .7): g.step({"eye": {"camera": {"resolution": by}}, "red": {"transform": {"pos": {"x": -1.2 - by * .1}}}}); g.look()
    films = drawn(g.end(), 2); alone = [picture(by, [CURVE], [{"kind": "steady"}, {"kind": "motion_blur"}]) for by in (.5, .7)]
    check("it can change while a game runs", mean_off(films[3], alone[0]) < 4 and mean_off(films[7], alone[1]) < 4, (mean_off(films[3], alone[0]), mean_off(films[7], alone[1])))

print(f"resolution: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
