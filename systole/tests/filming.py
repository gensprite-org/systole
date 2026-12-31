"""What the tests share that move a game by hand, tick by tick, and look at the pictures of it as a window draws them."""
import json, os, subprocess, sys, tempfile
import wire

WIDE, HIGH = 480, 270
MODELS = [{"file": "table.gltf", "low": {"x": -1, "y": 0, "z": -1}, "high": {"x": 1, "y": 1, "z": 1}, "clips": []},
    {"file": "post.glb", "low": {"x": -1, "y": 0, "z": -1}, "high": {"x": 1, "y": 3, "z": 1}, "clips": [{"name": "Bend", "seconds": 1}, {"name": "Hop", "seconds": .5}]}]
SHADERS = [{"file": f"materials/{name}.wgsl", "clear": name == "ghost"} for name in ("toon", "lattice", "ghost", "puff")]
programs = {}

def build(folder):
    """Builds the game and the program that draws. One after the other: two builds at once sometimes take the sources away from each other."""
    for name in ("models", "film"):
        programs[name] = f"{folder}/{name}{'.exe' if wire.WINDOWS else ''}"
        b = subprocess.run(["blood", "build", name + ".main", "-o", programs[name]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if b.returncode: print("WRONG: a program doesn't build:", b.stdout[-3000:]); sys.exit(1)

class Game:
    def __init__(self, entities):
        self.p = subprocess.Popen([programs["models"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.number, self.pictures = 0, []
        self.ask(do="open", actions=[], width=WIDE, height=HIGH)
        self.ask(do="assets", models=MODELS, fonts=[], sounds=[], materials=SHADERS)
        self.load(entities)

    def ask(self, **what):
        self.p.stdin.write(json.dumps(what) + "\n"); self.p.stdin.flush(); r = json.loads(self.p.stdout.readline())
        # The game tells which tick is about to run.
        while "ok" not in r: r = json.loads(self.p.stdout.readline())
        if not r["ok"]: print("WRONG:", what["do"], r); sys.exit(1)
        return r["data"]

    def load(self, entities): self.ask(do="load", scene=json.dumps({"version": 1, "entities": entities}))

    def step(self, changes={}, ticks=1):
        for name, change in changes.items(): self.ask(do="patch", id=name, change=change)
        if ticks: self.ask(do="step", ticks=ticks)

    def look(self, follows=True):
        """Takes a picture, which says how it follows the last one."""
        s = self.ask(do="picture", known=[], **({"after": self.number} if follows else {}))
        self.number = s.get("number", 0); self.pictures.append(s)
        return s

    def end(self): self.p.stdin.close(); self.p.wait(); return self.pictures

def drawn(pictures, between=1, assets="tests/models/assets", size=(WIDE, HIGH), **env):
    """The dots of these pictures, `between` times for each: first what lies between the last one and it."""
    with tempfile.TemporaryDirectory() as folder:
        for i, s in enumerate(pictures):
            with open(f"{folder}/{i}.json", "w") as f: json.dump(s, f)
        r = subprocess.run([programs["film"], folder, assets, *map(str, size)], capture_output=True, env={**os.environ, "BETWEEN": str(between), **env})
    one = size[0] * size[1] * 4
    if len(r.stdout) != one * len(pictures) * between: print("WRONG: it can't be drawn:", r.stderr.decode()[-3000:]); sys.exit(1)
    return [r.stdout[i * one:(i + 1) * one] for i in range(len(pictures) * between)]

def differ(a, b, left=0, right=WIDE, top=0, bottom=HIGH, much=10, wide=WIDE):
    """How many dots of a part differ clearly."""
    return sum(max(abs(a[i + k] - b[i + k]) for k in range(3)) > much for y in range(top, bottom) for x in range(left, right) for i in [(y * wide + x) * 4])

def column(picture, color):
    """In which column the middle of everything red, green or blue is."""
    k = "red green blue".split().index(color); others = [n for n in range(3) if n != k]
    found = [i // 4 % WIDE for i in range(0, len(picture), 4) if picture[i + k] > 60 and all(picture[i + k] > picture[i + n] * 2 for n in others)]
    return sum(found) / len(found) if found else None
