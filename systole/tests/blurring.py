#!/usr/bin/env python3
"""Turns a camera and looks at what motion blur does: the world gets a trace, and what the camera holds gets none, whatever it is.
`systole shot` can't show that, because it draws a single moment. Needs `blood` on the PATH and a graphics driver."""
import json, os, subprocess, sys, tempfile
import wire

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
WIDE, HIGH, PICTURE = 480, 270, "half tiles.png"
wrong = checks = 0
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:300])

def at(x, y, z): return {"x": x, "y": y, "z": z}
def there(name, parent, x, y, size=1, **parts): return {"id": name, "parent": parent, "transform": {"pos": at(x, y, -3), "rot": at(0, 0, 0), "scale": at(size, size, size)}, **parts}
# One that hangs in the air. Nothing ticks here, so it says itself that it has come out.
DOT = {"attached": True, "speed": 0, "life": 1000, "sizes": [.4], "size_varies": 0, "colors": ["red"], "dot": "round", "time": 1, "born": 1, "path": [{"time": .5, "born": 0}, {"time": .5, "born": 1}]}
# All of them are in front of an empty sky, so that a trace can't be missed. The last one belongs to the player, who turns too.
THINGS = [there("mesh", "camera", -2.2, 1, mesh={"shape": "cube", "size": at(.4, .4, .4), "color": "red"}), there("model", "hand", -1.2, .8, .3, model={"file": "table.gltf"}),
    there("clear-mesh", "camera", -.5, 1, mesh={"shape": "cube", "size": at(.4, .4, .4), "color": "#ff000060"}), there("sprite", "camera", .1, 1, sprite={"image": PICTURE, "width": .4, "height": .4}),
    there("glowing-sprite", "camera", .7, 1, sprite={"image": PICTURE, "width": .4, "height": .4, "glow": True, "color": "#ff8000"}), there("text", "camera", 1.3, 1, text={"value": "TEXT", "size": .3}), there("particles", "camera", -2.75, 1, particles=DOT),
    there("not-held", "player", 2.4, 1, mesh={"shape": "cube", "size": at(.4, .4, .4), "color": "red"})]
# A thin pane covers little of the pole behind it.
WORLD = [{"id": "pole", "transform": {"pos": at(0, 1.6, -12)}, "mesh": {"shape": "cube", "size": at(.5, 3, .5), "color": "blue"}}]
PANE = [there("pane", "camera", 0, 0, mesh={"shape": "plane", "size": at(1.4, 1, 1), "color": "#ff000040"})]
PANE[0]["transform"]["rot"]["x"] = 90

# Shaders of a game: a solid one, one that leaves holes, and a clear one.
def shaded(name, x, shape, shader): return there(name, "camera", x, 1, mesh={"shape": shape, "size": at(.45, .45, .45), "material": {"shader": f"materials/{shader}.wgsl"}})
SHADED = [shaded("toon-shader", -2, "sphere", "toon"), shaded("holes-shader", -1, "cube", "lattice"), shaded("clear-shader", 0, "sphere", "ghost"), there("particles-shader", "camera", .8, 1, particles={**DOT, "material": {"shader": "materials/puff.wgsl"}}),
    {**shaded("shader-not-held", 1.5, "sphere", "toon"), "parent": "player"}]
SHADERS = [{"file": f"materials/{name}.wgsl", "clear": name == "ghost"} for name in ("toon", "lattice", "ghost", "puff")]

def scene(strength, more, effects):
    return json.dumps({"version": 1, "entities": [
        {"id": "look", "tones": {"curve": "camera"}, "surroundings": {}}, {"id": "sun", "transform": {"rot": at(-45, 40, 0)}, "light": {}},
        {"id": "player", "transform": {"pos": at(0, 1.6, 0)}}, {"id": "camera", "parent": "player", "transform": {}, "camera": {}, "effects": [{"kind": "motion_blur", "strength": strength}, *effects]},
        {"id": "hand", "parent": "camera", "transform": {}}, *more]})

END = ".exe" if wire.WINDOWS else ""
with tempfile.TemporaryDirectory() as tmp:
    # One after the other: two builds at once sometimes take the sources away from each other.
    for name in ("models", "film"):
        b = subprocess.run(["blood", "build", name + ".main", "-o", f"{tmp}/{name}{END}"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if b.returncode: print("WRONG: a program doesn't build:", b.stdout[-3000:]); sys.exit(1)

    def last_picture(strength, more, effects=[], assets="tests/models/assets"):
        """The third picture of a camera that turns by 3 degrees from each to the next, 4 bytes for each dot."""
        game = subprocess.Popen([tmp + "/models" + END], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        def ask(**what):
            game.stdin.write(json.dumps(what) + "\n"); game.stdin.flush(); r = json.loads(game.stdout.readline())
            if not r["ok"]: print("WRONG:", what["do"], r); sys.exit(1)
            return r["data"]
        ask(do="open", actions=[], width=WIDE, height=HIGH)
        ask(do="assets", models=[{"file": "table.gltf", "low": at(-1, 0, -1), "high": at(1, 1, 1), "clips": []}], fonts=[], sounds=[], materials=SHADERS)
        ask(do="load", scene=scene(strength, more, effects))
        for i in range(3):
            ask(do="patch", id="player", change={"transform": {"rot": {"y": 3 * i - 6}}})
            with open(f"{tmp}/{i}.json", "w") as f: json.dump(ask(do="picture", known=[]), f)
        game.stdin.close(); game.wait()
        r = subprocess.run([tmp + "/film" + END, tmp, assets, str(WIDE), str(HIGH)], capture_output=True)
        size = WIDE * HIGH * 4
        if len(r.stdout) != size * 3: print("WRONG: it can't be drawn:", r.stderr.decode()[-3000:]); sys.exit(1)
        return r.stdout[size * 2:]

    def differ(a, b, left, right, top=0, bottom=HIGH):
        """How many dots of a part differ clearly."""
        return sum(max(abs(a[i + k] - b[i + k]) for k in range(3)) > 10 for y in range(top, bottom) for x in range(left, right) for i in [(y * WIDE + x) * 4])
    def column(x): return round(WIDE / 2 + x / 3 / 0.57735 * HIGH / 2)

    for effects in ([], [{"kind": "steady"}]):
        also = " with steady pictures" if effects else ""
        empty = last_picture(0, [], effects)
        for t, sharp, blurred in [(t, a, b) for things, assets in ((THINGS, "tests/models/assets"), (SHADED, "tests/materials/assets"))
                for a, b in [[last_picture(strength, things, effects, assets) for strength in (0, 1)]] for t in things]:
            x = t["transform"]["pos"]["x"]; half = .4 if t["id"] == "text" else .3; left, right = column(x - half), min(column(x + half), WIDE)
            seen, moved = differ(empty, sharp, left, right), differ(sharp, blurred, left, right)
            check(f"{t['id']} can be seen{also}", seen > 100, seen)
            if t["id"].endswith("not-held"): check(f"{t['id']} leaves a trace{also}", moved > seen * 0.3, (moved, seen))
            # Steady pictures leave a few dots of their own at edges, and these letters are hardly more than edges.
            else: check(f"{t['id']} leaves no trace{also}", moved <= seen * (0.2 if effects and t["id"] == "text" else 0.05), (moved, seen))

    without, sharp, blurred = last_picture(0, WORLD), last_picture(0, WORLD + PANE), last_picture(1, WORLD + PANE)
    # The pane is about 109 dots wide and 78 high. The pole is in its middle.
    middle, half = WIDE // 2, column(.7) - WIDE // 2
    check("the pane can be seen", differ(without, sharp, middle - half, middle + half) > 1000)
    check("the pole leaves a trace behind a thin pane", differ(sharp, blurred, middle - 30, middle + 30, HIGH // 2 - 25, HIGH // 2 + 25) > 100)
    check("the edges of the pane leave none", sum(differ(sharp, blurred, a, a + 20, HIGH // 2 - 45, HIGH // 2 + 45) for a in (middle - half - 10, middle + half - 10)) == 0)

print(f"blurring: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
