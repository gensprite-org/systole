#!/usr/bin/env python3
"""How long the pictures of a game take while it plays: tests/filmed.py FOLDER [WIDTH HEIGHT [SCENE.json] [ID=CHANGE...] [ACTION...]]. An action is held
all the time, and a change is JSON that is merged into an entity first, for example 'camera={"effects":[{"kind":"motion_blur"}]}'. `frames.py` measures a
single picture again and again, so nothing moves there.

It draws each tick as a window does: as the game is, then without knowing what moves by itself, which is how it was before pictures said so, and
then with a camera of a lower resolution. TICKS says how many ticks, 220 at least. FILMS names other programs like tests/film to compare with, such as that of an
older engine, with a `:` between them. Needs `bin/systole` and `blood` on the PATH."""
import json, os, re, subprocess, sys, tempfile
import wire

folder = os.path.abspath(sys.argv[1]); numbers = [a for a in sys.argv[2:4] if a.isdigit()]; size = numbers if len(numbers) == 2 else ["1920", "1080"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); S = wire.program(ROOT)
ticks = max(int(os.environ.get("TICKS", 220)), 220)
with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "TMPDIR": tmp}; env.pop("XDG_RUNTIME_DIR", None)
    def run(*a):
        r = json.loads(subprocess.run([S, *a], capture_output=True, text=True, env=env).stdout)
        if not r["ok"]: sys.exit(json.dumps(r["error"]))
        return r["data"]
    name = run("start", folder)["session"]
    for word in sys.argv[2 + len(numbers):]:
        if word.endswith(".json"): run("load", word)
        elif "=" in word: run("patch", *word.split("=", 1))
        else: run("input", word, "--ticks", str(ticks))
    def ask(what):
        c = wire.connect(tmp, name); c.sendall((json.dumps(what) + "\n").encode()); data = [c.recv(1 << 20)]
        while not data[-1].endswith(b"\n"): data.append(c.recv(1 << 20))
        c.close(); return json.loads(b"".join(data))["data"]
    pictures, known, number = [], [], 0
    for _ in range(ticks):
        ask({"ask": "game", "request": {"do": "step", "ticks": 1}})
        s = ask({"ask": "game", "request": {"do": "picture", "known": known, "after": number}})
        number = s["number"]; known += [m["key"] for m in s["models"]]; pictures.append(s)
    run("stop")
    film = tmp + "/film"
    subprocess.run(["blood", "build", "--release", "film.main", "-o", film], check=True, stdout=subprocess.DEVNULL)
    def measure(what, change, program=film, **more):
        with tempfile.TemporaryDirectory() as own:
            for i, s in enumerate(pictures):
                with open(f"{own}/{i}.json", "w") as f: json.dump({**s, **change}, f)
            r = subprocess.run([program, own, folder + "/assets", *size], capture_output=True, text=True, env={**os.environ, "TIMES": "1", **more})
        found = re.search(r"usually (\d+) microseconds, slowest hundredth (\d+)", r.stderr)
        print(f"{what}: usually {int(found[1]) / 1000:.2f} ms, slowest hundredth {int(found[2]) / 1000:.2f}" if found else f"{what}: it can't be drawn: {r.stderr[-300:]}", flush=True)
    print(f"{ticks} pictures of {size[0]} by {size[1]}")
    for other in filter(None, os.environ.get("FILMS", "").split(":")): measure(other, {}, other)
    measure("as it is", {})
    measure("without knowing what moves by itself", {"follows": None, "number": None})
    for by in (.75, .5): measure(f"with a resolution of {by}", {"resolution": by})
