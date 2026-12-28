#!/usr/bin/env python3
"""Exports a game as a page and asks for its files as a browser would. tests/browser.cjs plays one in a real browser.
Needs `bin/systole`, `blood` on the PATH, and the clang and lld that it makes WebAssembly with."""
import json, os, re, shutil, socket, stat, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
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
    # Copies name their models in a file of their own.
    plants = {"assets/" + f for f in ("few.copies.json", "spruce.glb", "spruce-far.glb", "rock.glb", "rock-far.glb", "fern.glb")}
    for f in plants: shutil.copy(f"tests/forest/{f}", f"{G}/{f}")
    write(G + "/scenes/plants.json", '{ "version": 1, "entities": [{ "id": "eye", "camera": {} }, { "id": "plants", "copies": { "file": "few.copies.json" } }] }')
    short = os.path.basename(G); dist = os.path.join(G, "dist"); folder = os.path.join(dist, short + "-web")

    code, d = export(G, "--serve"); check("only a page can be served", code == 2 and d["code"] == "bad_request", d)
    write(f"{T}/{short}-web/letter.txt", "dear")
    code, d = export(G, "--web", "--to", T); check("a folder of somebody else stays", code == 2 and d["code"] == "conflict" and read(f"{T}/{short}-web/letter.txt") == "dear", d)

    # Two packages of its own, one of which has tests and needs the other. The page's program has to have what they say.
    about = read(G + "/package.blood"); write(G + "/package.blood", about.replace("deps: [", f'deps: [Dep {{ name: "paged_words", source: .Path {{ path: "../{os.path.basename(G)}-words" }} }}, '))
    write(G + "-words/package.blood", 'Package { name: "paged_words", src: "code", caps: [], deps: [Dep { name: "paged_more" }] }')
    write(G + "-words/code/words.blood", 'namespace paged_words\npub fn all(n: u64) -> str { "a word ${n}, ${paged_more.end()}" }\n')
    write(G + "-words/code/words_tests.blood", 'namespace paged_words\ntest "it needs a package that nobody has" { assert nobody.has(this) }\n')
    write(G + "-more/package.blood", 'Package { name: "paged_more", caps: [] }'); write(G + "-more/more.blood", 'namespace paged_more\npub fn end() -> str { "and the one after it" }\n')
    code_of = read(G + "/src/exported.blood"); write(G + "/src/exported.blood", code_of.replace('cmd.log("this is run ${r.number}")', 'cmd.log(paged_words.all(r.number))'))

    code, d = export(G, "--web"); check("it exports", code == 0, d)
    if code: sys.exit(1)
    with open(folder + "/game.wasm", "rb") as f: check("its packages are in it", b"and the one after it" in f.read())
    write(G + "-more/more.blood", 'namespace paged_more\npub fn end() -> str { 1 }\n')
    code, why = export(G, "--web"); check("a mistake in a package is told, and the last page stays", code != 0 and why["code"] == "build_failed" and "more.blood" in why["message"] and os.path.exists(folder), why)
    write(G + "-more/more.blood", 'namespace paged_more\npub fn end() -> str { "and the one after it" }\n')
    check("it is in dist/", os.path.realpath(d["folder"]) == os.path.realpath(folder) and d["system"] == "web" and sorted(os.listdir(dist)) == [".gitignore", short + "-web"], d)
    has = below(folder); files = below(folder + "/files")
    check("the page is whole", {"index.html", "game.wasm", "game.json", "licenses/systole-pkg-box-LICENSE-Box2D", "licenses/blood-LICENSE"} <= has, has)
    # Each script names the others that it needs.
    for f in sorted(f for f in has if f.endswith((".js", ".html"))):
        needs = set(re.findall(r"""(?:from|src=|new Worker\(|addModule\() ?['"]\.?/?([\w.]+)['"]""", read(f"{folder}/{f}"))); check(f"{f} has what it needs", needs <= has and (needs or f != "index.html"), needs - has)
    check("the game's files are in it, and no others", files == {"scenes/main.json", "scenes/two.json", "data/words.json", "assets/ship.png", "assets/beep.wav", "assets/deep/er/Übung 1.txt", "scenes/plants.json"} | plants, files)
    about = json.loads(read(folder + "/game.json")); size = lambda path: os.path.getsize(os.path.join(folder, path))
    check("the page knows them, and how large they are", {f["path"]: f["bytes"] for f in about["files"]} == {f: size("files/" + f) for f in files} and about["program"] == size("game.wasm"), about)
    check("it knows the game", (about["name"], about["width"], about["scene"]) == ("Salz & Übung: the test", 320, "scenes/main.json"), about)
    check("and its keys", '{"name": "crash", "keys": ["c"]}' in json.dumps(about["first"]), about["first"])
    check("and its sounds", "beep.wav" in str(about["first"]), about["first"])
    check("it has the game's name", "<title>Salz &amp; Übung" in read(folder + "/index.html"), read(folder + "/index.html"))
    with open(folder + "/game.wasm", "rb") as f: check("the program is one for browsers", f.read(8) == b"\0asm\1\0\0\0")
    if not wire.WINDOWS: check("a web server may read all of it", all(os.stat(os.path.join(folder, f)).st_mode & stat.S_IROTH for f in has))

    # Exporting again replaces it, and then it can be looked at.
    write(folder + "/old.txt", "x")
    server = subprocess.Popen([S, "export", G, "--web", "--serve"], stdout=subprocess.PIPE, text=True, encoding="utf-8")
    line = server.stdout.readline(); d = json.loads(line).get("data", {})
    check("the same game has the same name for its files", json.loads(read(folder + "/game.json"))["build"] == about["build"])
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
    for g in (G, G + "-words", G + "-more"): shutil.rmtree(g, ignore_errors=True)
print(f"pages: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
