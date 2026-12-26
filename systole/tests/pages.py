#!/usr/bin/env python3
"""Exports a game as a page and asks for its files as a browser would. tests/browser.cjs plays one in a real browser.
Needs `bin/systole`, `blood` on the PATH, and the clang and lld that it makes WebAssembly with."""
import json, os, shutil, socket, stat, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
import wire

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); T = os.path.realpath(tmp.name)
S = wire.program(ROOT); wrong = checks = 0
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:900])
def export(*a):
    r = subprocess.run([S, "export", *a], capture_output=True, text=True, encoding="utf-8"); reply = json.loads(r.stdout)
    return r.returncode, reply.get("data") or reply["error"]
def read(path):
    with open(path, encoding="utf-8") as f: return f.read()
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(text)
def below(dir): return {os.path.relpath(os.path.join(a, f), dir).replace("\\", "/") for a, _, fs in os.walk(dir) for f in fs}

# A copy inside this repository, so that it finds the engine.
G = os.path.join(ROOT, "tests", f"paged-{os.getpid()}"); server = None
try:
    shutil.copytree("tests/exported", G, ignore=shutil.ignore_patterns(".*", "dist"))
    # Blood wants each name only once in a repository.
    for f in ("package.blood", "src/exported.blood"): write(f"{G}/{f}", read(f"{G}/{f}").replace("exported", "paged"))
    write(G + "/assets/.hidden", "x"); write(G + "/assets/deep/er/Übung 1.txt", "Übung")
    short = os.path.basename(G); dist = os.path.join(G, "dist"); folder = os.path.join(dist, short + "-web")

    code, d = export(G, "--serve"); check("only a page can be served", code == 2 and d["code"] == "bad_request", d)
    write(f"{T}/{short}-web/letter.txt", "dear")
    code, d = export(G, "--web", "--to", T); check("a folder of somebody else stays", code == 2 and d["code"] == "conflict" and read(f"{T}/{short}-web/letter.txt") == "dear", d)

    about = read(G + "/package.blood"); write(G + "/package.blood", about.replace("deps: [", 'deps: [Dep { name: "regex" }, '))
    code, d = export(G, "--web"); check("other packages can't be in a page", code == 2 and d["code"] == "not_in_browsers" and d["message"].endswith(": regex"), d)
    write(G + "/package.blood", about)

    code, d = export(G, "--web"); check("it exports", code == 0, d)
    if code: sys.exit(1)
    check("it is in dist/", os.path.realpath(d["folder"]) == os.path.realpath(folder) and d["system"] == "web" and sorted(os.listdir(dist)) == [".gitignore", short + "-web"], d)
    check("sounds are named that nobody will hear", [(w["code"], w["at"]) for w in d["warnings"]] == [("not_in_browsers", "assets/beep.wav")], d["warnings"])
    has = below(folder); files = below(folder + "/files")
    check("the page is whole", {"index.html", "page.js", "program.js", "keys.js", "gpu.js", "game.wasm", "files.json", "licenses/systole-pkg-box-LICENSE-Box2D", "licenses/blood-LICENSE"} <= has, has)
    check("the game's files are in it, and no others", files == {"project.json", "scenes/main.json", "scenes/two.json", "data/words.json", "assets/ship.png", "assets/beep.wav", "assets/deep/er/Übung 1.txt"}, files)
    check("the page knows them", set(json.loads(read(folder + "/files.json"))) == files, read(folder + "/files.json"))
    check("it has the game's name", "<title>Salz &amp; Übung" in read(folder + "/index.html"), read(folder + "/index.html"))
    with open(folder + "/game.wasm", "rb") as f: check("the program is one for browsers", f.read(8) == b"\0asm\1\0\0\0")
    if not wire.WINDOWS: check("a web server may read all of it", all(os.stat(os.path.join(folder, f)).st_mode & stat.S_IROTH for f in has))

    # Exporting again replaces it, and then it can be looked at.
    write(folder + "/old.txt", "x")
    server = subprocess.Popen([S, "export", G, "--web", "--serve"], stdout=subprocess.PIPE, text=True, encoding="utf-8")
    line = server.stdout.readline(); d = json.loads(line).get("data", {})
    check("it exports again", d.get("url", "").startswith("http://localhost:") and not os.path.exists(folder + "/old.txt"), line)
    port = urllib.parse.urlsplit(d["url"]).port
    # A browser opens more connections than it uses at first, and those say nothing.
    silent = [socket.create_connection(("127.0.0.1", port), 10) for _ in range(3)]
    ask = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get(path):
        try:
            with ask.open(f"http://127.0.0.1:{port}/{path}", timeout=20) as r: return r.status, r.headers["content-type"], r.read()
        except urllib.error.HTTPError as e: return e.code, "", b""
    def kept(path):
        with open(os.path.join(folder, path), "rb") as f: return f.read()
    for path, name, kind in [("", "index.html", "text/html"), ("page.js", "page.js", "text/javascript"), ("game.wasm", "game.wasm", "application/wasm"),
                             ("files/assets/deep/er/%C3%9Cbung%201.txt?x", "files/assets/deep/er/Übung 1.txt", "application/octet-stream")]:
        got = get(path); check(f"/{path} is served", got == (200, kind, kept(name)), (got[0], got[1], len(got[2])))
    for path in ["old.txt", "files", "../.gitignore", "%2e%2e/.gitignore", "..%5C.gitignore", "/etc/hosts", "C:/Windows/win.ini"]:
        got = get(path); check(f"/{path} is not", got[0] == 404, got)
finally:
    if server: server.kill(); server.wait()
    shutil.rmtree(G, ignore_errors=True)
print(f"pages: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
