#!/usr/bin/env python3
"""How fast a game's first scene is: tests/frames.py FOLDER [WIDTH HEIGHT]. Needs `bin/systole` and `blood` on the PATH."""
import json, os, socket, subprocess, sys, tempfile, time

folder = os.path.abspath(sys.argv[1]); size = sys.argv[2:4] or ["2560", "1440"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); S = os.path.join(ROOT, "bin", "systole")
with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "TMPDIR": tmp}; env.pop("XDG_RUNTIME_DIR", None)
    run = lambda *a: json.loads(subprocess.run([S, *a], capture_output=True, text=True, env=env).stdout)
    name = run("start", folder)["data"]["session"]
    def ask(what):
        c = socket.socket(socket.AF_UNIX); c.connect(os.path.join(tmp, f"systole-{os.getuid()}", name + ".sock")); c.sendall((json.dumps(what) + "\n").encode()); data = b""
        while not data.endswith(b"\n"): data += c.recv(1 << 20)
        c.close(); return data
    def often(what, n=60):
        t = []
        for _ in range(n): a = time.perf_counter(); r = ask(what); t.append(time.perf_counter() - a)
        return sorted(t)[n // 2] * 1000, r
    print("a tick: usually %.3f ms" % often({"ask": "game", "request": {"do": "step", "ticks": 1}})[0])
    took, r = often({"ask": "beat", "beat": {"seen": 0, "known": [], "pressed": [], "released": [], "point": None, "typed": [], "gone": False}})
    picture = json.dumps(json.loads(r)["data"]["picture"], separators=(",", ":"))
    print("describing the picture: usually %.3f ms, %d KB" % (took, len(picture) // 1024))
    run("stop"); open(tmp + "/picture.json", "w").write(picture)
    subprocess.run(["blood", "build", "--release", "frames.main", "-o", tmp + "/frames"], check=True, capture_output=False, stdout=subprocess.DEVNULL)
    subprocess.run([tmp + "/frames", tmp + "/picture.json", folder + "/assets", *size], check=True)
