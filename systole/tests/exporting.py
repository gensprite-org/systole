#!/usr/bin/env python3
"""Exports a game, moves it somewhere else, and plays it there without Blood and without `systole`. Its window is open for a few
seconds, silently. Needs `bin/systole`, `blood` on the PATH, and a screen."""
import glob, json, os, shutil, socket, subprocess, sys, tempfile, time
import wire

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
MAC, WINDOWS = sys.platform == "darwin", wire.WINDOWS
tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); T = os.path.realpath(tmp.name)
S = wire.program(ROOT); wrong = checks = 0
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:600])
def export(*a):
    r = subprocess.run([S, "export", *a], capture_output=True, text=True, encoding="utf-8"); reply = json.loads(r.stdout)
    return r.returncode, reply.get("data") or reply["error"]
def read(path):
    try: return open(path, encoding="utf-8").read()
    except OSError as e: return f"({e})"
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(text)

# A copy inside this repository, so that it finds the engine.
G = os.path.join(ROOT, "tests", f"exported-{os.getpid()}"); NAME = "Salz & Übung the test"; H = os.path.join(ROOT, "tests", f"visitors-{os.getpid()}"); running = []
try:
    shutil.copytree("tests/exported", G, ignore=shutil.ignore_patterns(".*", "dist"))
    # Blood wants each name only once in a repository.
    for f in ("package.blood", "src/exported.blood"): write(f"{G}/{f}", read(f"{G}/{f}").replace("exported", "taken"))
    write(G + "/assets/.hidden", "x"); write(G + "/notes.txt", "x"); write(G + "/assets/deep/er/Übung.txt", "x")

    # Copies name their models in a file of their own.
    plants = ["few.copies.json", "spruce.glb", "spruce-far.glb", "rock.glb", "rock-far.glb", "fern.glb"]
    for f in plants: shutil.copy(f"tests/forest/assets/{f}", G + "/assets/" + f)
    write(G + "/scenes/plants.json", '{ "version": 1, "entities": [{ "id": "eye", "camera": {} }, { "id": "plants", "copies": { "file": "few.copies.json" } }] }')

    code, d = export(G); short = os.path.basename(G)
    check("it exports", code == 0, d)
    if code: sys.exit(1)
    dist = os.path.join(G, "dist"); folder = d["folder"]
    check("it is in dist/", os.path.realpath(os.path.dirname(folder)) == os.path.realpath(dist) and os.path.basename(folder) == f"{short}-{d['system']}", d)
    check("only the export is there", sorted(os.listdir(dist)) == [".gitignore", os.path.basename(folder)], os.listdir(dist))
    check("the built program is gone", not glob.glob(G + "/.systole/*export*"), glob.glob(G + "/.systole/*"))
    inside = f"{NAME}.app/Contents/Resources/game.data" if MAC else "game.data"
    has = {os.path.relpath(os.path.join(a, f), os.path.join(folder, inside)).replace("\\", "/") for a, _, fs in os.walk(os.path.join(folder, inside)) for f in fs}
    check("what the game needs is in it", {"project.json", "scenes/main.json", "scenes/two.json", "data/words.json", "assets/ship.png", "assets/beep.wav", "assets/deep/er/Übung.txt"} <= has, has)
    check("so are copies and all of their models", {"scenes/plants.json", *("assets/" + f for f in plants)} <= has, has)
    check("nothing else is in it", not [f for f in has if f.endswith(("notes.txt", ".hidden", ".blood", ".lock", "dist"))], has)
    ours = subprocess.run(["git", "ls-files", "..", "--full-name"], capture_output=True, text=True).stdout.split("\n")
    ours = {f.replace("/", "-") for f in ours if os.path.basename(f).startswith("LICENSE") or f.endswith("THIRD-PARTY-NOTICES.md")}
    check("so are all licenses", {f"licenses/{f}" for f in ours} <= has and "licenses/blood-LICENSE" in has, ours)

    # Exporting again replaces it, and mistakes leave it as it is.
    write(folder + "/old.txt", "x")
    code, d = export(G); check("it exports again", code == 0 and not os.path.exists(folder + "/old.txt"), d)
    write(G + "/scenes/later/bad.json", '{ "version": 1, "entities": [{ "id": "x", "transform_2d": {}, "sprite": { "image": "gone.png" } }] }')
    code, d = export(G); check("a mistake in any scene is found", code == 2 and "scenes/later/bad.json" in d["message"] and "gone.png" in str(d), d)
    check("and the last export stays", sorted(os.listdir(dist)) == [".gitignore", os.path.basename(folder)] and os.path.exists(folder), os.listdir(dist))
    shutil.rmtree(G + "/scenes/later")
    shutil.move(G + "/assets/spruce-far.glb", T + "/away.glb")
    code, d = export(G); check("so is a model that only copies need", code == 2 and "scenes/plants.json" in d["message"] and "spruce-far.glb" in str(d), d)
    shutil.move(T + "/away.glb", G + "/assets/spruce-far.glb")
    code, d = export(G, "--to", G + "/assets"); check("it can't be in what is packed", code == 2 and d["code"] == "bad_path", d)
    write(f"{T}/mine/{os.path.basename(folder)}/letter.txt", "dear")
    code, d = export(G, "--to", T + "/mine"); check("a folder of somebody else stays", code == 2 and d["code"] == "conflict" and read(f"{T}/mine/{os.path.basename(folder)}/letter.txt") == "dear", d)

    # On another computer: elsewhere, and with nothing of ours to be found.
    there = os.path.join(T, "a player's games"); shutil.move(folder, there)
    start = os.path.join(there, f"{NAME}.app/Contents/MacOS/game" if MAC else f"{NAME}.exe" if WINDOWS else short)
    check("people start a file that is there", os.path.exists(start), os.listdir(there))
    if WINDOWS:
        b = open(start, "rb").read(); at = int.from_bytes(b[60:64], "little") + 92
        check("no console opens beside it", b[at:at + 2] == b"\2\0", b[at:at + 2])
    if MAC:
        r = subprocess.run(["codesign", "--verify", "--deep", "--strict", "--verbose=4", f"{there}/{NAME}.app"], capture_output=True, text=True); check("the app is signed", r.returncode == 0, r.stderr)
    home = os.path.join(T, "home"); os.makedirs(home)
    env = {k: v for k, v in os.environ.items() if k not in ("SYSTOLE_BLOOD", "XDG_DATA_HOME", "XDG_RUNTIME_DIR", "TMPDIR")}
    env.update(HOME=home, APPDATA=home, SYSTOLE_SOUND="off")
    if not WINDOWS: env["PATH"] = "/usr/bin:/bin"
    kept = os.path.join(home, NAME if WINDOWS else f"Library/Application Support/{NAME}" if MAC else f".local/share/{NAME}")
    def play(*a): return subprocess.Popen([start, *a], env=env, cwd=T, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    p = play("--proof", T + "/first.png")
    try: out = p.communicate(timeout=40)[0]
    except subprocess.TimeoutExpired: p.kill(); out = "it never ended: " + p.communicate()[0]
    check("the first run ends by itself", p.returncode == 0, (p.returncode, out, read(kept + "/trouble.txt")))
    check("it prints nothing for programs", '"ok"' not in out, out)
    check("it has shown a picture", os.path.exists(T + "/first.png") and os.path.getsize(T + "/first.png") > 200)
    check("it remembers for its player", read(kept + "/saves/runs.json") == "1", read(kept + "/saves/runs.json"))
    check("it goes to other scenes and reads its files", "from a file" in read(kept + "/saves/words.json"), read(kept + "/saves/words.json"))
    check("it leaves nothing else", os.listdir(kept) == ["saves"], os.listdir(kept))

    # The second run crashes, and says so until its window is closed.
    p = play(); end = time.time() + 40
    while not os.path.exists(kept + "/trouble.txt") and p.poll() is None and time.time() < end: time.sleep(0.1)
    time.sleep(0.5); why = read(kept + "/trouble.txt")
    check("the second run remembers the first", read(kept + "/saves/runs.json") == "2", read(kept + "/saves/runs.json"))
    check("a crash leaves its reason in a file", "crashed during tick 29" in why and "this is run 2" in why, why)
    check("and the window stays", p.poll() is None, p.poll())
    p.kill(); p.communicate()

    # A game for several people. The exported program is a room, too, and joins the one that project.json names by itself.
    shutil.copytree("tests/players", H, ignore=shutil.ignore_patterns(".*", "dist"))
    for f in ("package.blood", "src/game.blood"): write(f"{H}/{f}", read(f"{H}/{f}").replace("players", "visitors"))
    with socket.create_server(("127.0.0.1", 0)) as x: port = x.getsockname()[1]
    write(H + "/project.json", read(H + "/project.json").replace('"scene":', f'"room": {{ "players": 3, "address": "ws://localhost:{port}" }}, "scene":'))
    code, d = export(H, "--to", T + "/visitors"); check("it exports", code == 0, d)
    start = os.path.join(d["folder"], "Players.app/Contents/MacOS/game" if MAC else "Players.exe" if WINDOWS else os.path.basename(H))
    room = play("--host", "--port", str(port)); running = [room]
    line = room.stdout.readline(); check("an exported game can be a room", json.loads(line or "{}").get("seats") == 3, line)
    def cli(*a):
        r = subprocess.run([S, *a, "--session", "visitor"], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "TMPDIR": T}); reply = json.loads(r.stdout)
        return reply.get("data", reply.get("error"))
    d = cli("join", f"ws://localhost:{port}", H); check("whoever has its code can join it", d.get("room", {}).get("state") == "playing", d)
    running.append(play()); end = time.time() + 40
    while cli("list", "--has", "hero").get("count") != 2 and time.time() < end: time.sleep(0.2)
    check("so does the exported game, by itself", cli("list", "--has", "hero").get("count") == 2, (cli("list", "--has", "hero"), running[1].poll()))
    running.append(play("--alone")); time.sleep(3); check("unless it is to play alone", cli("list", "--has", "hero").get("count") == 2 and running[2].poll() is None)
    tick = cli("status")["room"]["sure"]
    while cli("status")["room"]["sure"] < tick + 250 and time.time() < end + 20: time.sleep(0.2)
    d = cli("status")["room"]; check("both have the same world as the room", d["state"] == "playing" and d["sure"] >= tick + 250, d)
    cli("stop")
finally:
    for p in running: p.kill(); p.communicate()
    for folder in (G, H): shutil.rmtree(folder, ignore_errors=True)
print(f"exporting: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
