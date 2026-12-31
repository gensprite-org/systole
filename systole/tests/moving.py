#!/usr/bin/env python3
"""Looks at what a window on a fast screen shows between two ticks. A picture half of the way has to be the one of a world in which everything is
half of the way, and what was put somewhere else at once must never be on the way. Needs `blood` on the PATH and a graphics driver."""
import os, sys, tempfile
from filming import Game, build, column, differ, drawn

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
wrong = checks = 0
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:300])

def at(x, y, z): return {"x": x, "y": y, "z": z}
def cube(name, x, y, z, color="red", size=.5, **more): return {"id": name, "transform": {"pos": at(x, y, z)}, "mesh": {"shape": "cube", "size": at(size, size, size), "color": color}, **more}
EYE = {"id": "eye", "transform": {"pos": at(0, 1, 6)}, "camera": {"background": "#808080"}}
SUN = {"id": "sun", "transform": {"rot": at(-45, 30, 0)}, "light": {}}
def halfway(what, before, after, much=0):
    """Compares the picture half of the way from one scene to another with that of the scene in the middle."""
    def scene(by):
        def mix(a, b): return {k: mix(a[k], b[k]) for k in a} if isinstance(a, dict) else [mix(x, y) for x, y in zip(a, b)] if isinstance(a, list) else a + (b - a) * by if isinstance(a, (int, float)) and not isinstance(a, bool) else a
        return mix(before, after)
    g = Game(before); g.look(); g.step({e["id"]: {k: v for k, v in e.items() if k != "id"} for e in after}); g.look(); g.end()
    m = Game(scene(.5)); m.look(False); m.end()
    films = drawn(g.pictures, 2); middle = drawn(m.pictures)[0]
    a, b, c = (drawn([x])[0] for x in [{**g.pictures[0]}, {**g.pictures[1], "follows": None}, m.pictures[0]])
    check(f"{what}: it moves at all", differ(a, b) > 100, differ(a, b))
    check(f"{what}: half of the way is in the middle", differ(films[2], middle) <= much, (differ(films[2], middle), differ(films[2], a), differ(films[2], b)))
    check(f"{what}: the tick is shown as it is", films[3] == b, differ(films[3], b, much=0))

with tempfile.TemporaryDirectory() as tmp:
    build(tmp)

    # ---- Everything that can move ----
    base = [EYE, SUN, {**cube("floor", 0, 0, 0, "#606060"), "mesh": {"shape": "cube", "size": at(8, .1, 8), "color": "#606060"}}]
    halfway("a cube", base + [cube("a", -1, 1, 0)], base + [cube("a", -.6, 1.2, 0)])
    halfway("a camera", base + [cube("a", 0, 1, 0)], [{**EYE, "transform": {"pos": at(.3, 1.1, 6)}}, SUN, base[2], cube("a", 0, 1, 0)])
    def model(x, y, turn): return {"id": "m", "transform": {"pos": at(x, y, 1), "rot": at(0, turn, 0), "scale": at(1, 1, 1)}, "model": {"file": "table.gltf"}}
    halfway("a model that also turns", base + [model(0, .5, 0)], base + [model(.3, .7, 10)], 60)
    halfway("a sprite", base + [{"id": "s", "transform": {"pos": at(-1, 1, 1)}, "sprite": {"image": "half tiles.png"}}], base + [{"id": "s", "transform": {"pos": at(-.6, 1.2, 1)}, "sprite": {"image": "half tiles.png"}}])
    halfway("words", base + [{"id": "s", "transform": {"pos": at(-1, 1, 1)}, "text": {"value": "HI"}}], base + [{"id": "s", "transform": {"pos": at(-.6, 1.2, 1)}, "text": {"value": "HI"}}], 5)
    lamp = lambda x: {"id": "lamp", "transform": {"pos": at(x, 2.2, 1)}, "light": {"kind": "point", "range": 8, "strength": 4, "shadows": True}}
    halfway("a lamp and its shadows", [EYE, cube("a", 0, 1.2, 0, "white"), base[2], lamp(-.2)], [EYE, cube("a", 0, 1.2, 0, "white"), base[2], lamp(.25)], 20)

    # ---- Clips and particles, whose time goes by ----
    post = lambda time: [EYE, SUN, {"id": "post-2", "transform": {"pos": at(0, 0, 0)}, "model": {"file": "post.glb"}, "animation": {"clip": "Bend", "time": time, "speed": 0}}]
    halfway("a clip", post(.1), post(.3))
    g = Game([EYE, {"id": "p", "transform": {"pos": at(-1, 1, 0)}, "particles": {"rate": 0, "burst": 1, "life": 100, "speed": 12, "speed_varies": 0, "direction": at(1, 0, 0), "spread": 0, "sizes": [.5], "size_varies": 0, "colors": ["red"], "dot": "round"}}])
    for _ in range(3): g.step(); g.look()
    g.end(); seen = [column(p, "red") for p in drawn(g.pictures, 2)][1:]
    check("a particle is as far in each half of a tick", all(b is not None and abs((b - a) - (seen[-1] - seen[0]) / 4) < 1.1 for a, b in zip(seen, seen[1:])) and seen[-1] - seen[0] > 15, seen)

    # ---- What must not glide ----
    def places(steps, scene, color="red"):
        """Where the thing with this color is in each picture, two for each step."""
        g = Game(scene); g.look()
        for ticks, changes in steps: g.step(changes, ticks); g.look()
        g.end(); return [column(p, color) for p in drawn(g.pictures, 2)]
    to = lambda x: {"transform": {"pos": {"x": x}}}
    p = places([(1, {"a": to(-1)}), (1, {"a": to(2)}), (1, {})], [EYE, SUN, cube("a", -1, 1, 0)])
    check("a teleport has nothing in between", p[4] is not None and abs(p[4] - p[5]) < .01 and abs(p[2] - p[3]) < .01 and p[5] - p[3] > 100, p)
    p = places([(1, {"a": {"visible": True}}), (1, {"a": to(-.6)})], [EYE, SUN, cube("a", -1, 1, 0, visible=False)])
    check("what has just come is where it is, and glides from then on", p[1] is None and p[2] == p[3] is not None and p[3] < p[4] < p[5], p)
    turn = lambda y: {"transform": {"rot": {"y": y}}}
    p = places([(1, {"eye": turn(2)}), (1, {"eye": turn(-18)}), (1, {"eye": turn(30)}), (1, {"eye": turn(28)})], [EYE, SUN, cube("a", 0, 1, 0)])
    check("a camera turns as fast as a mouse does it", p[1] < p[2] < p[3] and p[3] > p[4] > p[5], p)
    check("a camera that is cut to another view has nothing in between", p[6] == p[7] is not None, p)
    other = {**EYE, "id": "eye-2", "transform": {"pos": at(1.5, 1, 6)}}
    p = places([(1, {"eye": {"visible": False}})], [EYE, other, SUN, cube("a", 0, 1, 0)])
    check("another camera is there at once", p[2] == p[3] != p[1], p)
    g = Game([EYE, SUN, cube("a", -1, 1, 0)]); g.look(); g.load([EYE, SUN, cube("a", -.7, 1, 0)]); g.step(); g.look(); g.end()
    p = [column(x, "red") for x in drawn(g.pictures, 2)]
    check("nothing glides from one scene into the next", p[2] == p[3] != p[1], p)
    # Things that go make others move up in the list.
    g = Game([EYE, SUN, cube("a", -1.5, 1, 0, "blue"), cube("b", 0, 1, 0), cube("c", 1.5, 1, 0, "blue")]); g.look(); g.ask(do="delete", id="a"); g.step(); g.look(); g.end()
    p = [(column(x, "red"), column(x, "blue")) for x in drawn(g.pictures, 2)]
    check("nothing takes the place of something that is gone", p[2] == p[3] and p[2][0] == p[1][0], p)

    # ---- What the camera holds ----
    held = {**cube("tool", .6, -.4, -2, size=.4), "parent": "eye"}
    p = [EYE, SUN, held, cube("a", 0, 1, 0, "blue")]
    g = Game(p); g.look()
    for y in (12, 24, 36): g.step({"eye": {"transform": {"rot": {"y": y}, "pos": {"x": y / 40}}}}); g.look()
    g.end(); films = drawn(g.pictures, 2)
    tool = [column(x, "red") for x in films]
    check("what the camera holds stays where it is while the camera turns", max(tool) - min(tool) < .3, tool)

    # ---- Two ticks at once, and none ----
    p = places([(1, {"a": to(-.9)}), (2, {"a": to(-.5)})], [EYE, SUN, cube("a", -1, 1, 0)])
    check("what is two ticks apart has its middle a tick back", abs((p[4] - p[3]) - (p[5] - p[4])) < 1.1 and p[5] > p[3] + 10, p)
    p = places([(1, {"a": to(-.5)}), (0, {})], [EYE, SUN, cube("a", -1, 1, 0)])
    check("the same tick described again still comes after the one before it", p[4] == p[2] and p[5] == p[3] and p[2] < p[3], p)

print(f"moving: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
