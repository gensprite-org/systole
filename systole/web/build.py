#!/usr/bin/env python3
"""Builds a game for browsers: web/build.py GAME OUT, as in web/build.py demos/coins /tmp/coins

OUT gets a page with the game's files, and any web server can serve it. `web/build.py GAME OUT --serve` does that too, on
http://localhost:8000. Needs `blood` on the PATH, and on a Mac `brew install llvm lld`.

A game and what draws it are two programs on a computer and one here. The game's own code doesn't change for that: this
makes a workspace of copies in GAME/.systole/web, in which `bgpu` is the one from web/bgpu, and adds the functions that
the page calls to the copy of the game.
"""
import functools, html, http.server, json, os, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ENGINE = HERE.parent
PACKAGES = ["pkg/systole", "pkg/box", "pkg/bbox3d", "pkg/type", "pkg/view", "pkg/web", "bgpu/bgpu-types", "bgpu/bnaga", "web/bgpu"]
# What a game can have beside its code.
FOLDERS = ["scenes", "assets", "data"]
# Files that a page can't use yet, and what comes of it.
MISSING = {".glb": "won't be seen", ".gltf": "won't be seen", ".wav": "won't be heard", ".ogg": "won't be heard"}

CALLS = '''/// What the page calls. web/build.py wrote this.
namespace NAMESPACE

/// Shows the player why the game can't go on.
extern service SystolePage { fn say(text: [u8]) = "systole_say" }

fn systole_trouble(why: systole.Refusal) needs { SystolePage } { SystolePage.say(std.bytes.of_str(systole_web.explained(why))) }

/// Makes a game that has nothing yet. The other functions want the number that this gives.
@export("systole_open")
pub fn systole_open() -> u64 { std.hot.box_new<systole_web.Page<PARTS>>(systole_web.Page.new<PARTS>()) }

/// Brings a file, by its path from the game's folder.
@export("systole_file")
pub fn systole_file(page: u64, path: [u8], data: [u8]) {
    let .Some(p) = std.hot.try_box_take<systole_web.Page<PARTS>>(page) else { return }
    p.add_file((try std.text.from_utf8_slice(path)).ok() ?? "", data)
    std.hot.box_put<systole_web.Page<PARTS>>(page, move p)
}

/// Starts the game, when all files are there. Gives 0 if it can't.
@export("systole_start")
pub fn systole_start(page: u64) -> u32 {
    let .Some(p) = std.hot.try_box_take<systole_web.Page<PARTS>>(page) else { return 0 }
    let good: u32 = 1
    provide { std.Unsafe } { provide { SystolePage } {
        try { p.start(TICK, DRAW)? } catch { why => { systole_trouble(why); good = 0 } }
    } }
    std.hot.box_put<systole_web.Page<PARTS>>(page, move p)
    good
}

/// A key went down, or up if `pressed` is 0.
@export("systole_key")
pub fn systole_key(page: u64, name: [u8], pressed: u32) {
    let .Some(p) = std.hot.try_box_take<systole_web.Page<PARTS>>(page) else { return }
    p.key((try std.text.from_utf8_slice(name)).ok() ?? "", pressed != 0)
    std.hot.box_put<systole_web.Page<PARTS>>(page, move p)
}

/// The page doesn't hear of keys any more.
@export("systole_let_go")
pub fn systole_let_go(page: u64) {
    let .Some(p) = std.hot.try_box_take<systole_web.Page<PARTS>>(page) else { return }
    p.let_go()
    std.hot.box_put<systole_web.Page<PARTS>>(page, move p)
}

/// Plays for as long as has passed since the last time, in seconds, and draws on the canvas, which has this size. Gives 1 if
/// there is a new picture.
@export("systole_beat")
pub fn systole_beat(page: u64, passed: f64, width: u32, height: u32) -> u32 {
    let .Some(p) = std.hot.try_box_take<systole_web.Page<PARTS>>(page) else { return 0 }
    let drew: u32 = 0
    provide { std.Unsafe } { provide { SystolePage, bgpu.Gpu, std.Log.Null } {
        let d = bgpu.Device.of_page()
        try { if p.beat(d, (width, height), passed, |d| d.canvas(), TICK, DRAW)? { drew = 1 } } catch { why => systole_trouble(why) }
        d.close()
    } }
    std.hot.box_put<systole_web.Page<PARTS>>(page, move p)
    drew
}
'''


def fail(why):
    sys.exit(f"web/build.py: {why}")


def found(pattern, text, why):
    return re.search(pattern, text) or fail(why)


def copy(source, target):
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target, ignore=shutil.ignore_patterns(".*", "*_tests.blood", "__pycache__"))


def version():
    """The version of Blood that the engine needs."""
    return found(r'toolchain:\s*"([^"]*)"', (ENGINE.parent / "workspace.blood").read_text(encoding="utf-8"), "workspace.blood names no toolchain")[1]


def licenses(to):
    """The engine and Blood are in every page, and their licenses ask to be passed on. `systole export` does the same."""
    blood = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Programs/Blood" if os.name == "nt" else pathlib.Path.home() / f".blood/toolchains/v{version()}"
    to.mkdir()
    for folder, prefix, deep in [(ENGINE.parent, "", False), (ENGINE / "bgpu", "systole-bgpu-", True), (ENGINE / "pkg", "systole-pkg-", True), (blood, "blood-", False)]:
        for path in sorted(folder.rglob("*") if deep else folder.glob("*")):
            if path.is_file() and (path.name.startswith("LICENSE") or path.name in ["THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"]):
                shutil.copy(path, to / (prefix + "-".join(path.relative_to(folder).parts)))


def stage(game):
    """Makes the workspace of copies, and gives its folder and the name of the game's package."""
    work = game / ".systole" / "web"
    for path in PACKAGES:
        copy(ENGINE / path, work / "engine" / path.replace("/", "-"))
    manifest = (game / "package.blood").read_text(encoding="utf-8")
    if others := [d for d in re.findall(r'\bDep\s*\{\s*name:\s*"([^"]*)"', manifest) if d != "systole"]:
        fail(f"the game uses other packages, which pages can't have yet: {', '.join(others)}")
    code = work / "game"
    copy(game / found(r'\bsrc:\s*"([^"]*)"', manifest, "the game's package.blood has no `src`")[1], code)
    main = r"\bfn main\(\)[^{]*(?:\{[^}]*\}\s*)?\{\s*systole\.run(_drawn)?<([\w.]+)>\((\w+)(?:,\s*(\w+))?\)"
    for path in sorted(code.rglob("*.blood")):
        text = path.read_text(encoding="utf-8")
        if start := re.search(main, text):
            break
    else:
        fail("the game has no `main` that calls `systole.run<Parts>(tick)` or `systole.run_drawn<Parts>(tick, draw)`")
    draw = start[4] or "|_, _| {}"
    words = {"NAMESPACE": found(r"(?m)^namespace ([\w.]+)", text, f"{path.name} has no namespace")[1], "PARTS": start[2], "TICK": start[3], "DRAW": draw}
    path.with_name("systole_page.blood").write_text(re.sub("|".join(words), lambda m: words[m[0]], CALLS), encoding="utf-8")
    name = found(r'\bname:\s*"([^"]*)"', manifest, "the game's package.blood has no `name`")[1]
    (code / "package.blood").write_text(f'''Package {{
    name: "{name}"
    src: "."
    caps: [.Env, .Fs, .Clock, .Stdio, .Scheduler]
    deps: [
        Dep {{ name: "systole", caps: [.Stdio] }}
        Dep {{ name: "systole_web", allow_ffi: true, caps: [.Env, .Fs, .Clock, .Stdio, .Scheduler] }}
        Dep {{ name: "bgpu", allow_ffi: true, caps: [.Env] }}
    ]
    ffi: Ffi {{ symbols: ["systole_*"], common: Link {{ ld_flags: ["--allow-undefined"] }} }}
}}
''', encoding="utf-8")
    (work / "workspace.blood").write_text(f'Workspace {{ members: ["engine/*", "game"], toolchain: "{version()}" }}\n', encoding="utf-8")
    return work, name


def build(game, out):
    if not (game / "project.json").exists():
        fail(f"{game} has no project.json, so it isn't a game's folder")
    if out.exists() and any(out.iterdir()) and not (out / "files.json").exists():
        fail(f"{out} has other things in it, so name a new folder")
    project = json.loads((game / "project.json").read_text(encoding="utf-8"))
    work, name = stage(game)
    out.mkdir(parents=True, exist_ok=True)
    if subprocess.run(["blood", "build", name, "--target", "wasm32-unknown-unknown", "--emit", "cdylib", "-o", str(work / "game.wasm")], cwd=work).returncode != 0:
        fail("the game didn't build")
    shutil.copy(work / "game.wasm", out)
    for path in ["page.js", "gpu.js"]:
        shutil.copy(HERE / "page" / path, out)
    page = (HERE / "page" / "index.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(page.replace("GAME_TITLE", html.escape(project.get("title") or name)), encoding="utf-8")
    files = ["project.json"]
    for folder in FOLDERS:
        files += sorted(p.relative_to(game).as_posix() for p in (game / folder).rglob("*") if p.is_file() and not p.name.startswith("."))
    for old in ["files", "licenses"]:
        if (out / old).exists():
            shutil.rmtree(out / old)
    licenses(out / "licenses")
    for path in files:
        (out / "files" / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(game / path, out / "files" / path)
    (out / "files.json").write_text(json.dumps(files), encoding="utf-8")
    for path in files:
        if what := MISSING.get(pathlib.Path(path).suffix.lower()):
            print(f"warning: {path} {what}, because browsers don't get models and sounds yet")


def main():
    words = [w for w in sys.argv[1:] if w != "--serve"]
    if len(words) != 2:
        sys.exit(__doc__)
    game, out = (pathlib.Path(w).resolve() for w in words)
    build(game, out)
    print(f"built {out}")
    if "--serve" in sys.argv:
        print("playing on http://localhost:8000, until Control-C")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=out)
        try:
            http.server.ThreadingHTTPServer(("localhost", 8000), handler).serve_forever()
        except KeyboardInterrupt:
            pass


main()
