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

def beat(pressed=(), released=(), point=None, typed=(), gone=False, seen=0):
    c = wire.connect(tmp.name, "trouble")
    b = {"seen": seen, "known": [], "pressed": list(pressed), "released": list(released), "point": point, "typed": list(typed), "gone": gone}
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
    while time.time() < end:
        time.sleep(0.01)
        last = beat()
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

    # Commands work while it plays, and everything can be repeated.
    check("patching while playing", run("patch", "match", '{"run": {"level": 5}}')[0] == 0)
    keep_going(1.3, pressed=["c"])
    run("pause")
    check("pausing lets go of keys", run("status")[1]["held"] == [], run("status"))
    file = os.path.join(tmp.name, "play.json")
    check("recording", run("record", file)[0] == 0)
    code, r = run("replay", file)
    check("a played game can be replayed exactly", code == 0 and r["same"] and r["tick"] > 100, r)
    check("a recording of playing is short", len(json.load(open(file))["commands"]) < 45, len(json.load(open(file))["commands"]))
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
finally:
    subprocess.run([S, "stop", "--session", "trouble"], capture_output=True)
print(f"playing: {checks} checks, {wrong} wrong")
sys.exit(1 if wrong else 0)
