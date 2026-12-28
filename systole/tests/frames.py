#!/usr/bin/env python3
"""How fast a game's first scene is, or another one: tests/frames.py FOLDER [WIDTH HEIGHT [SCENE]]. Needs `bin/systole` and `blood`
on the PATH. It also counts what the GPU gets to draw. FRAMES says how often the picture is drawn. Without a graphics card, 40 is
plenty, and 1 is enough for the counting."""
import json, os, subprocess, sys, tempfile, time
import wire

folder = os.path.abspath(sys.argv[1]); size = sys.argv[2:4] or ["2560", "1440"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); S = wire.program(ROOT)
with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "TMPDIR": tmp}; env.pop("XDG_RUNTIME_DIR", None)
    run = lambda *a: json.loads(subprocess.run([S, *a], capture_output=True, text=True, env=env).stdout)
    name = run("start", folder)["data"]["session"]
    if len(sys.argv) > 4: run("load", sys.argv[4])["data"]
    def ask(what):
        c = wire.connect(tmp, name); c.sendall((json.dumps(what) + "\n").encode()); data = [c.recv(1 << 20)]
        while not data[-1].endswith(b"\n"): data.append(c.recv(1 << 20))
        c.close(); return b"".join(data)
    def often(what, n=60):
        t = []
        for _ in range(n): a = time.perf_counter(); r = ask(what); t.append(time.perf_counter() - a)
        return sorted(t)[n // 2] * 1000, r
    print("a tick: usually %.3f ms" % often({"ask": "game", "request": {"do": "step", "ticks": 1}})[0])
    beat = lambda known: {"ask": "beat", "beat": {"seen": 0, "known": known, "pressed": [], "released": [], "point": None, "typed": [], "gone": False}}
    # The first picture brings the meshes that the game makes. A window says which ones it has, so the others don't.
    took, r = often(beat([]), 3)
    first = json.loads(r)["data"]["picture"]; made = [m["key"] for m in first["models"]]
    picture = json.dumps(first, separators=(",", ":"))
    if made: print("the first picture, with %d meshes made in code: %.3f ms, %d KB" % (len(made), took, len(picture) // 1024))
    took, r = often(beat(made))
    print("describing the picture: usually %.3f ms, %d KB" % (took, len(json.dumps(json.loads(r)["data"]["picture"], separators=(",", ":"))) // 1024))
    run("stop"); open(tmp + "/picture.json", "w").write(picture)
    subprocess.run(["blood", "build", "--release", "frames.main", "-o", tmp + "/frames"], check=True, capture_output=False, stdout=subprocess.DEVNULL)
    subprocess.run([tmp + "/frames", tmp + "/picture.json", folder + "/assets", *size], check=True)
