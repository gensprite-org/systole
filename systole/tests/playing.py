#!/usr/bin/env python3
"""Plays the part of the window: sends a session what a window sends, without opening one.
Needs `bin/systole` and `blood` on the PATH. Run from anywhere: tests/playing.py"""
import json, os, subprocess, sys, tempfile, time
import faulthandler, wire
# If it hangs, this says where.
faulthandler.dump_traceback_later(int(os.environ.get("PLAYING_PATIENCE", 240)), exit=True)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
tmp = tempfile.TemporaryDirectory()
os.environ["TMPDIR"] = tmp.name
os.environ.pop("XDG_RUNTIME_DIR", None)
S = wire.program(ROOT)
wrong = checks = 0

def run(*args):
    r = subprocess.run([S, *args], capture_output=True, text=True)
    out = json.loads(r.stdout)
    return r.returncode, out.get("data", out.get("error"))

def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good:
        wrong += 1
        print("WRONG:", what, str(got)[:400])

def beat(pressed=(), released=(), point=None, typed=(), gone=False, seen=0, window=None, pads=None, session="trouble"):
    c = wire.connect(tmp.name, session)
    b = {"seen": seen, "known": [], "pressed": list(pressed), "released": list(released), "point": point, "typed": list(typed), "gone": gone}
    if window: b["window"] = {"width": window[0], "height": window[1]}
    if pads is not None: b["pads"] = pads
    c.sendall((json.dumps({"ask": "beat", "beat": b}) + "\n").encode())
    data = b""
    while not data.endswith(b"\n"):
        part = c.recv(1 << 20)
        if not part: raise ConnectionError("the session hung up")
        data += part
    c.close()
    return json.loads(data)

def keep_going(seconds, **first):
    """Beats like a window does, 100 times a second."""
    end = time.time() + seconds
    last = beat(**first)
    rest = {k: v for k, v in first.items() if k in ("window", "session")}
    while time.time() < end:
        time.sleep(0.01)
        last = beat(**rest)
    return last

def mouse(x, y, press=False, release=False, right=False, scroll=0):
    return {"x": x, "y": y, "press": press, "release": release, "right": right, "scroll": scroll}

try:
    code, _ = run("start", "tests/trouble")
    check("the game starts", code == 0)
    # Once something has beaten, `play` takes it for the window and opens none.
    r = beat()
    check("a paused game shows a picture", r["ok"] and r["data"]["picture"]["width"] == 800 and not r["data"]["playing"], r)
    check("the same picture isn't sent twice", beat(seen=r["data"]["stamp"])["data"]["picture"] is None)
    beat(pressed=["c"]); beat(released=["c"])
    check("keys do nothing while paused", run("get", "match.run.presses")[1] == 0)
    run("snapshot", "begin")

    beat()
    check("it plays", run("play") == (0, {"state": "playing"}))
    keep_going(0.5)
    tick = run("status")[1]
    check("a half second is about 30 ticks", run("expect", "exists eye")[0] == 0 and tick["state"] == "playing", tick)
    ticks = json.loads(subprocess.run([S, "status"], capture_output=True, text=True).stdout)["tick"]
    check("a half second is about 30 ticks", 24 <= ticks <= 40, ticks)

    # A tap that is over before any tick has run still counts.
    beat(pressed=["c"], released=["c"])
    keep_going(0.1)
    held = run("get", "match.run")[1]
    check("a quick tap is one press", held["presses"] == 1 and 1 <= held["held"] <= 4, held)
    # Two keys for the same action: it is held until both are up.
    keep_going(0.1, pressed=["c", "up"])
    beat(released=["c"]); keep_going(0.1)
    a = run("get", "match.run.held")[1]
    keep_going(0.1)
    b = run("get", "match.run.held")[1]
    keep_going(0.1, released=["up"])
    c = run("get", "match.run.held")[1]
    keep_going(0.1)
    check("two keys for one action", b > a and run("get", "match.run.held")[1] == c, (a, b, c))

    keep_going(0.1, point=mouse(100, 50, press=True, release=True, scroll=2), typed=["h", "i"])
    keep_going(0.1, point=mouse(120, 50, press=True))
    keep_going(0.1, point=mouse(300, 60))
    keep_going(0.1, point=mouse(400, 60, release=True))
    st = run("get", "match.run")[1]
    check("click, drag, scroll and typing", (st["clicks"], st["drag"], st["scrolled"], st["words"]) == (1, 300, 2, "hi"), st)

    # A gamepad: A, and the stick to the right, which presses once however it trembles.
    def pad(a=0.0, x=0.0): return [{"buttons": [a] + [0.0] * 16, "axes": [x, 0.0, 0.0, 0.0]}]
    presses = lambda: run("get", "match.run.presses")[1]
    before = presses()
    keep_going(0.1, pads=pad(a=1.0)); keep_going(0.1, pads=pad())
    check("a button of a gamepad is one press", presses() == before + 1, (before, presses()))
    for x in (0.3, 0.9, 0.55, 0.52, 0.58, 1.0): beat(pads=pad(x=x)); keep_going(0.05)
    check("a stick is one press, too", presses() == before + 2, (before, presses()))
    keep_going(0.1, pads=[]); check("a gamepad that is gone holds nothing", run("status")[1]["held"] == [], run("status"))

    # Commands work while it plays, and everything can be repeated.
    check("patching while playing", run("patch", "match", '{"run": {"level": 5}}')[0] == 0)
    there = json.loads(subprocess.run([S, "step", "--to", "1000"], capture_output=True, text=True).stdout)
    check("a step ends at a certain tick while playing", there["tick"] == 1000 and 0 < there["data"]["steps"] < 1000, there)
    keep_going(1.3, pressed=["c"])
    run("pause")
    check("pausing lets go of keys", run("status")[1]["held"] == [], run("status"))
    file = os.path.join(tmp.name, "play.json")
    check("recording", run("record", file)[0] == 0)
    code, r = run("replay", file)
    check("a played game can be replayed exactly", code == 0 and r["same"] and r["tick"] > 100, r)
    check("a recording of playing is short", len(json.load(open(file))["commands"]) < 60, len(json.load(open(file))["commands"]))
    check("going back", run("restore", "begin")[0] == 0 and run("get", "match.run.presses")[1] == 0)

    # What a game wants of its window is said once. F11 is a key like others.
    beat(); run("play"); keep_going(0.1)
    wishes = [beat(pressed=["f11"], released=["f11"])["data"]["wish"]]
    for _ in range(20):
        time.sleep(0.01); wishes.append(beat()["data"]["wish"])
    check("full screen is asked for once", [w for w in wishes if w] == ["full-screen"], wishes)
    run("input", "quit"); wishes = [beat()["data"]["wish"]]
    for _ in range(20):
        time.sleep(0.01); wishes.append(beat()["data"]["wish"])
    check("closing is asked for once", [w for w in wishes if w] == ["close"], wishes)
    run("pause"); run("restore", "begin")

    # Trouble while playing pauses the game on the last good moment.
    beat(); run("play")
    keep_going(0.2)
    r = keep_going(0.2, pressed=["v"])
    st = run("status")[1]
    check("a broken number stops it", not r["data"]["playing"] and st["state"] == "paused" and "eye.transform.pos" in st.get("stopped_playing", ""), st)
    run("restore", "begin")
    beat(); run("play")
    keep_going(0.2)
    keep_going(0.2, pressed=["x"])
    st = run("status")[1]
    check("a crash stops it", st["state"] == "paused" and "crashed" in st["stopped_playing"], st)
    check("and it can still be recorded and replayed", run("record", file)[0] == 0 and run("replay", file)[0] == 0)

    run("restore", "begin")
    beat(); run("play"); keep_going(0.2)
    beat(gone=True)
    st = run("status")[1]
    check("closing the window pauses", st["state"] == "paused" and not st["window"], st)
    beat(); run("play"); keep_going(0.2); time.sleep(2.2)
    st = run("status")[1]
    check("a window that vanished pauses too", st["state"] == "paused" and not st["window"], st)

    # A project that always looks the same has bars in a window of another shape, and the mouse is found all the same.
    run("restore", "begin"); wide = {"window": (1600, 600)}
    r = beat(**wide)["data"]["picture"]
    check("a picture that keeps its shape stays as large", (r["width"], r["height"]) == (800, 600) and "stretch" not in r, (r["width"], r["height"]))
    run("play"); keep_going(0.1, point=mouse(500, 50, press=True), **wide); keep_going(0.1, point=mouse(700, 50, release=True), **wide)
    check("the mouse is found beside bars", run("get", "match.run.drag")[1] == 100, run("get", "match.run"))
    run("pause"); run("stop")

    # One that may grow shows more in a wide window, and so has its buttons elsewhere.
    menu = {"session": "menu", "window": (900, 360)}
    check("the menu starts", run("start", "tests/menu")[0] == 0)
    size = lambda r: (r["data"]["picture"]["width"], r["data"]["picture"]["height"])
    before = run("hash"); r = beat(**menu)
    check("a paused game shows more in a wide window", size(r) == (1800, 720), size(r))
    check("but not twice", beat(seen=r["data"]["stamp"], **menu)["data"]["picture"] is None)
    r = beat(seen=r["data"]["stamp"], session="menu", window=(360, 360))
    check("another size is another picture", size(r) == (1280, 1280), size(r))
    check("looking changes nothing", run("hash") == before)
    run("play"); keep_going(0.1, **menu)
    page = run("get", "data.menu.page")[1]
    keep_going(0.1, point=mouse(499, 16, press=True, release=True), **menu)
    check("a click finds the button where it is shown", (page, run("get", "data.menu.page")[1]) == ("settings", "shop"), page)
    keep_going(0.1, session="menu", window=(1280, 720)); keep_going(0.1, point=mouse(640, 32, press=True, release=True), session="menu", window=(1280, 720))
    check("and in a window of the usual size again", run("get", "data.menu.page")[1] == "settings")
    run("pause"); run("record", file); commands = [c["request"] if "request" in c else c for c in json.load(open(file))["commands"]]
    check("the size is recorded only when it changes", json.dumps(commands).count('"canvas"') == 2, commands)
    code, r = run("replay", file)
    check("a game in a window that was resized can be replayed exactly", code == 0 and r["same"], r)
    # A world that is loaded while it plays has to hear of the window again.
    beat(**menu); run("play"); keep_going(0.1, **menu); run("load", "scenes/main.json"); beat(**menu); run("play"); keep_going(0.1, **menu)
    check("a new world has the size of the window", size(beat(**menu)) == (1800, 720))
    run("stop")

    # Two players at one keyboard, of whom the second is heard of 150 milliseconds late. That is 9 ticks.
    pair = {"session": "players"}
    check("a game with a lag starts", run("start", "tests/players", "--lag", "150")[0] == 0)
    beat(**pair); run("play"); keep_going(0.5, **pair)
    keep_going(0.4, pressed=["d", "left"], **pair)
    late = run("status")[1]["guessed"]
    keep_going(0.3, released=["d"], pressed=["space"], **pair); keep_going(0.3, released=["space", "left"], pressed=["enter"], **pair); keep_going(0.3, released=["enter"], **pair)
    r = run("status")[1]
    check("it goes back for what player 2 does", late["times"] >= 1 and r["guessed"]["times"] > late["times"] and r["guessed"]["most"] <= 9, r)
    run("pause"); check("both have moved", run("expect", "hero-4.transform.pos.x < -4")[0] == 0 and run("expect", "hero-5.transform.pos.x > 0")[0] == 0, run("list", "--has", "hero"))
    run("record", file); code, r = run("replay", file)
    check("a game with a lag can be replayed exactly without one", code == 0 and r["same"], r)
finally:
    for name in ("trouble", "menu", "players"): subprocess.run([S, "stop", "--session", name], capture_output=True)
print(f"playing: {checks} checks, {wrong} wrong")
sys.exit(1 if wrong else 0)
