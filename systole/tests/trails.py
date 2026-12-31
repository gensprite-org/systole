#!/usr/bin/env python3
"""Moves things and looks whether each of them leaves the trace of its own way with motion blur, whether somebody whom the camera follows leaves none,
and whether steady pictures find it again. Needs `blood` on the PATH and a graphics driver. `blurring.py` is about what only the camera does."""
import os, sys, tempfile
from filming import HIGH, WIDE, Game, build, differ, drawn

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PICTURE = "half tiles.png"
wrong = checks = 0
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:300])
def at(x, y, z): return {"x": x, "y": y, "z": z}

with tempfile.TemporaryDirectory() as tmp:
    build(tmp)

    def film(entities, change, strength=1, steady=False, ticks=4, between=1, assets="tests/models/assets", linked=True):
        """The last picture after some ticks, in each of which `change` says what is different. Without `linked` nobody knows what moves by itself."""
        effects = [{"kind": "motion_blur", "strength": strength}] + ([{"kind": "steady"}] if steady else [])
        g = Game([{"id": "look", "tones": {"curve": "camera"}, "surroundings": {}}, {"id": "sun", "transform": {"rot": at(-45, 40, 0)}, "light": {}},
            {"id": "eye", "transform": {"pos": at(0, 1.6, 0)}, "camera": {"background": "#404040"}, "effects": effects}, *entities])
        for i in range(ticks): g.step(change(i)); g.look(linked)
        return drawn(g.end(), between, assets)[-1]

    def pos(x, y=1.6, z=-5): return {"transform": {"pos": at(x, y, z)}}
    def box(name, x, y, z, color, size=1, **more): return {"id": name, **pos(x, y, z), "mesh": {"shape": "cube", "size": at(size, size, size), "color": color}, **more}
    # Poles that the camera passes, and somebody whom it follows. The camera and the ship go to the right, side by side.
    POLES = [box(f"pole-{n}", n * 2 - 20, 1.6, -9, "blue", .4) for n in range(40)]
    ship = box("ship", 0, 1.6, -5, "red")
    both = lambda i: {"eye": {"transform": {"pos": {"x": i * .4}}}, "ship": {"transform": {"pos": {"x": i * .4}}}}
    middle, half = WIDE // 2, round(.5 / 5 / 0.57735 * HIGH / 2)
    # Around the edges of the ship, and the poles far away from it.
    def ship_differs(a, b): return differ(a, b, middle - half - 6, middle + half + 6, HIGH // 2 - half - 6, HIGH // 2 + half + 6)
    def poles_differ(a, b): return differ(a, b, 0, middle - half - 40) + differ(a, b, middle + half + 40, WIDE)
    for steady in (False, True):
        also = " with steady pictures" if steady else ""
        alone, before = [film([ship], both, s, steady) for s in (0, 1)]
        check(f"somebody whom the camera follows stays sharp{also}", ship_differs(alone, before) < 12, ship_differs(alone, before))
        sharp, blurred = [film([ship, *POLES], both, s, steady) for s in (0, 1)]
        check(f"the world behind leaves its trace{also}", poles_differ(sharp, blurred) > 800, poles_differ(sharp, blurred))
        inside = differ(sharp, blurred, middle - half + 3, middle + half - 3, HIGH // 2 - half + 3, HIGH // 2 + half - 3)
        check(f"nothing of the world gets into whom the camera follows{also}", inside < 12, inside)
        # Red that isn't the ship's: its trace on the world.
        red = sum(blurred[i] > blurred[i + 2] + 40 for y in range(HIGH // 2 - half, HIGH // 2 + half) for x in (*range(middle - half - 40, middle - half - 8), *range(middle + half + 8, middle + half + 40)) for i in [(y * WIDE + x) * 4])
        # A dot at its edge is a little of both, and what is of the world in it goes on its way.
        check(f"whom the camera follows leaves nothing on the world{also}", red < 12, red)
        old = film([ship, *POLES], both, 1, steady, linked=False)
        check(f"without knowing how it moves it was blurred{also}", ship_differs(sharp, old) > 200, ship_differs(sharp, old))

    # The camera stands still, and something passes it.
    passes = lambda i: {"ship": {"transform": {"pos": {"x": i * .4 - 1.2}}}}
    def trace(entities, change, assets="tests/models/assets"):
        sharp, blurred, blind = film(entities, change, 0, assets=assets), film(entities, change, 1, assets=assets), film(entities, change, 1, assets=assets, linked=False)
        return differ(sharp, blurred), differ(sharp, blind)
    for name, thing, assets in [("a mesh", {"mesh": {"shape": "cube", "color": "red"}}, "models"), ("a model", {"model": {"file": "table.gltf"}}, "models"), ("a sprite", {"sprite": {"image": PICTURE}}, "models"),
            ("words", {"text": {"value": "SHIP", "size": 1}}, "models"), ("a mesh with a shader of the game", {"mesh": {"shape": "sphere", "material": {"shader": "materials/toon.wgsl"}}}, "materials"),
            ("a shader that leaves holes", {"mesh": {"shape": "cube", "material": {"shader": "materials/lattice.wgsl"}}}, "materials")]:
        moved, blind = trace([{"id": "ship", **pos(-1.2), **thing}], passes, f"tests/{assets}/assets")
        check(f"{name} leaves a trace where it passes", moved > 150 and blind < 20, (moved, blind))
    moved, blind = trace([{"id": "ship", **pos(0), "mesh": {"shape": "cube", "size": at(3, .3, .3), "color": "red"}}], lambda i: {"ship": {"transform": {"rot": {"z": i * 9}}}})
    check("something that only turns leaves a trace at its ends", moved > 150 and blind < 20, (moved, blind))
    moved, blind = trace([{"id": "ship", **pos(0, .3), "model": {"file": "post.glb"}, "animation": {"clip": "Bend", "time": 0, "speed": 6}}], lambda i: {})
    check("a model that bends leaves a trace, too", moved > 100 and blind < 20, (moved, blind))
    jumps = lambda i: {"ship": {"transform": {"pos": {"x": -1.2 if i < 3 else 1.2}}}}
    moved, _ = trace([box("ship", -1.2, 1.6, -5, "red")], jumps)
    check("a teleport leaves no trace", moved < 20, moved)
    # In front of a wall, it covers what is there before and after it only for a part of the time.
    wall = box("wall", 0, 1.6, -8, "#00a000", 12)
    wall["mesh"]["size"]["z"] = .1
    blurred = film([wall, box("ship", -1.2, 1.6, -5, "red")], passes, 1)
    row = [(blurred[i], blurred[i + 1]) for x in range(WIDE) for i in [(HIGH // 2 * WIDE + x) * 4]]
    mixed = sum(60 < r < 230 and 40 < g for r, g in row)
    check("its edges go over into the wall behind it", mixed > 8, mixed)
    # A trace is as long on a fast screen as on a slow one.
    one, two = [film([box("ship", -1.2, 1.6, -5, "red")], passes, 1, between=n) for n in (1, 2)]
    check("a trace doesn't depend on how many pictures there are", differ(one, two) < 200, differ(one, two))
    # What steady pictures put together has to be the same thing: a pattern that moves stays as it is.
    fine = {"id": "ship", **pos(-1.2), "sprite": {"image": PICTURE, "width": 2, "height": 2}}
    slow = lambda i: {"ship": {"transform": {"pos": {"x": i * .05 - 1.2}}}}
    good, now, blind = film([fine], slow, 0, False, 12), film([fine], slow, 0, True, 12), film([fine], slow, 0, True, 12, linked=False)
    far = lambda a: sum(abs(a[i] - good[i]) for i in range(len(a)))
    check("steady pictures find again what moves by itself", far(now) < far(blind), (far(now), far(blind)))

print(f"trails: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
