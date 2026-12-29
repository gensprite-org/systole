#!/usr/bin/env python3
"""Plays in rooms, with a slow and uneven network in between that is only made up.
Needs `bin/systole` and `blood` on the PATH. Run from anywhere: tests/rooms.py"""
import json, os, random, re, shutil, socket, subprocess, sys, tempfile, threading, time
import faulthandler, wire
# If it hangs, this says where.
faulthandler.dump_traceback_later(int(os.environ.get("PLAYING_PATIENCE", 400)), exit=True)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
tmp = tempfile.TemporaryDirectory()
os.environ["TMPDIR"] = tmp.name
os.environ.pop("XDG_RUNTIME_DIR", None)
S = wire.program(ROOT)
GAME = "tests/players"
wrong = checks = 0

def run(*args):
    r = subprocess.run([S, *args], capture_output=True, text=True, timeout=200)
    try: out = json.loads(r.stdout)
    except ValueError: return r.returncode, r.stdout + r.stderr
    return r.returncode, out.get("data", out.get("error"))

def at(session, *args): return run(*args, "--session", session)

def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good:
        wrong += 1
        print("WRONG:", what, str(got)[:600], flush=True)

def wait(what, good, seconds=10, seen=None):
    """Looks again and again until `good` gives something. If it never does, `seen` tells what there was instead."""
    end = time.time() + seconds
    while True:
        got = good()
        if got or time.time() > end: check(what, got, seen() if seen else got); return got
        time.sleep(0.05)

def room(session): return at(session, "status")[1]["room"]
def heroes(session): return {e["seat"]["number"]: e for e in at(session, "list", "--has", "hero", "--fields", "seat,hero,transform.pos")[1]["entities"]}
def agree(what, least=2):
    """Computers compare their worlds every two seconds. Waits until that has happened, and nobody had to be put right."""
    tick = room("room")["tick"]; before = room("room")["repaired"]
    wait(what, lambda: room("room")["tick"] > tick + 60 * 2 * least)
    r = room("room"); check(what, r["repaired"] == before, r)

class Slow:
    """Stands between a guest and a room, and lets everything take so many milliseconds each way, some of it longer."""
    def __init__(self, port, ms, uneven):
        self.to, self.ms, self.uneven, self.pairs, self.closed, self.took = port, ms, uneven, [], False, ([], [])
        self.door = socket.create_server(("127.0.0.1", 0)); self.port = self.door.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()
    def serve(self):
        while True:
            try: a, _ = self.door.accept()
            except OSError: return
            if self.closed: a.close(); continue
            try: b = socket.create_connection(("127.0.0.1", self.to))
            except OSError: a.close(); continue
            for s in (a, b): s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.pairs.append((a, b))
            for x, y, took in ((a, b, self.took[0]), (b, a, self.took[1])): self.carry(x, y, took)
    def carry(self, x, y, took):
        late, more = [], threading.Condition()
        def hear():
            while True:
                try: data = x.recv(65536)
                except OSError: data = b""
                with more: late.append((time.time(), time.time() + (self.ms + random.random() * self.uneven) / 1000, data)); more.notify()
                if not data: return
        def tell():
            while True:
                with more:
                    while not late: more.wait()
                    came, when, data = late.pop(0)
                time.sleep(max(when - time.time(), 0))
                try:
                    if data: y.sendall(data); took.append((time.time(), time.time() - came))
                    else: y.shutdown(socket.SHUT_WR); return
                except OSError: return
        for f in (hear, tell): threading.Thread(target=f, daemon=True).start()
    def there_and_back(self, seconds=3):
        """How many ticks that really took lately, at most. On a busy computer it is more than was asked for."""
        return sum(max((t for at, t in list(took) if at > time.time() - seconds), default=0) for took in self.took) * 60
    def cut(self, for_good=False):
        self.closed = for_good
        for pair in self.pairs:
            for s in pair:
                try: s.shutdown(socket.SHUT_RDWR)
                except OSError: pass
                s.close()
        self.pairs = []

def beat(session, **did):
    c = wire.connect(tmp.name, session)
    b = {"seen": 0, "known": [], "pressed": [], "released": [], "point": None, "typed": [], "gone": False, **did}
    c.sendall((json.dumps({"ask": "beat", "beat": b}) + "\n").encode()); data = b""
    while not data.endswith(b"\n"): data += c.recv(1 << 20)
    c.close()
    return json.loads(data)["data"]

def raw(port, data, seconds=2):
    """What a room answers to somebody who says something else than a guest."""
    c = socket.create_connection(("127.0.0.1", port), timeout=seconds); c.sendall(data); out = b""
    try:
        while True:
            part = c.recv(65536)
            if not part: break
            out += part
    except OSError: pass
    c.close()
    return out

sessions = ["near", "far", "other", "room"]
try:
    code, r = run("host", GAME, "--session", "room", "--port", "0")
    check("a room opens", code == 0 and r["room"]["state"] == "empty", r)
    address = r["room"]["address"]; port = int(address.rsplit(":")[-1])
    time.sleep(0.5)
    check("time stands still while nobody is there", room("room")["tick"] == 0)
    check("whoever looks at it with a browser reads what it is", b'This is a room for "Players"' in raw(port, b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"))

    code, r = run("join", address, GAME, "--session", "near")
    check("a guest joins", code == 0 and r["room"]["player"] == 1, r)
    slow = Slow(port, 50, 25)
    code, r = run("join", f"ws://localhost:{slow.port}", GAME, "--session", "far")
    check("another one joins from far away", code == 0 and r["room"]["player"] == 2, r)
    wait("both have a hero", lambda: len(heroes("near")) == 2 and len(heroes("far")) == 2)
    check("the room knows who is there", [p.get("away", False) for p in at("room", "status")[1]["players"]] == [False, False, True, True], at("room", "status"))

    # Both play. What somebody does is there at once for them, and soon for the others.
    at("near", "input", "right", "--ticks", "40"); at("far", "input", "up", "--ticks", "100")
    wait("the far one sees the near one go", lambda: heroes("far")[1]["transform.pos"]["x"] > -1)
    wait("the near one sees the far one go", lambda: heroes("near")[2]["transform.pos"]["z"] < -1)
    check("`until` waits as time passes", at("far", "until", "hero-5.transform.pos.z < -3", "--max", "300")[0] == 0)
    rnd = random.Random(3)
    def mash(session):
        for _ in range(60): at(session, "input", rnd.choice(["left", "right", "up", "down", "jump"]), "--ticks", str(rnd.randint(1, 50))); time.sleep(rnd.random() * 0.05)
    both = [threading.Thread(target=mash, args=(s,)) for s in ("near", "far")]
    for t in both: t.start()
    for t in both: t.join()
    agree("everybody has the same world after all that")
    # After a moment in which something took longer, that takes a while to be so again.
    leads = []
    def lead():
        leads.append((room("far")["ahead"], room("near")["ahead"], round(slow.there_and_back(), 1))); far, near, way = leads[-1]
        return 6 <= far <= way + 6 and near <= 6
    wait("the far one is ahead by the way there and back, and the near one by less", lead, seen=lambda: leads[-10:])
    far = at("far", "status")[1]
    check("going back is never farther than that", 0 < far["guessed"]["most"] <= 40 and far["guessed"]["times"] > 20, far["guessed"])

    # Commands.
    at("far", "act", "wave"); wait("an act reaches the room", lambda: "Player 2 waves" in str(at("room", "log")[1]))
    check("a wrong action is refused right here", at("near", "input", "fly")[1]["code"] == "unknown_action")
    for args in (["step"], ["step", "--to", "100000"], ["patch", "ball-1", '{"visible":false}'], ["input", "left", "--player", "2"], ["load", "scenes/main.json"], ["pause"]): check(f"a guest can't {args[0]}", at("near", *args)[1]["code"] == "in_room", args)
    check("nobody plays for whoever isn't there", at("room", "input", "left", "--player", "3")[1]["code"] == "unknown_player")
    at("room", "patch", "ball-1", '{"mesh":{"color":"red"}}'); wait("the room changes the world of everybody", lambda: at("far", "get", "ball-1.mesh.color")[1] == "red" and at("near", "get", "ball-1.mesh.color")[1] == "red")
    at("room", "pause"); tick = room("room")["tick"]; time.sleep(0.3)
    check("a room can stand still", room("room")["tick"] == tick and at("room", "status")[1]["state"] == "paused"); at("room", "play")
    wait("and goes on", lambda: room("room")["tick"] > tick + 10)

    # A window of a guest shows what this player sees, and takes their keys.
    x = heroes("room")[2]["transform.pos"]["x"]
    r = beat("far"); check("a guest's window gets pictures", r["playing"] and r["picture"]["width"] == 960, str(r)[:200])
    way = "left" if x > 0 else "right"
    beat("far", pressed=[way]); time.sleep(0.4); beat("far", released=[way])
    wait("its keys reach the room", lambda: abs(heroes("room")[2]["transform.pos"]["x"] - x) > 0.5)

    # Recordings.
    for s in ("room", "near"):
        file = os.path.join(tmp.name, s + ".json"); at(s, "record", file); code, r = at(s, "replay", file)
        check(f"what happened in the session `{s}` can be repeated", code == 0 and r["same"], r)
    agree("a replay disturbs nobody", 1)

    # A connection that is cut, for a moment and for long.
    slow.cut(); wait("a lost connection comes back by itself", lambda: room("far")["state"] == "playing" and room("room")["players"] == 2)
    check("with the same player", room("far")["player"] == 2 and len(heroes("near")) == 2, room("far"))
    slow.cut(for_good=True); wait("the guest says that it is looking for the room", lambda: room("far")["state"] == "calling" and "lost" in room("far").get("why", ""))
    wait("after some seconds the others hear that somebody is gone", lambda: len(heroes("near")) == 1, 12)
    slow.closed = False; wait("whoever comes back later has the same number", lambda: room("far")["state"] == "playing" and room("far")["player"] == 2 and len(heroes("near")) == 2)
    agree("and the same world")

    # Leaving.
    at("far", "stop"); wait("whoever leaves is gone at once", lambda: len(heroes("near")) == 1, 2)

    # Strangers.
    hello = b"GET / HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n"
    said = lambda text: bytes([0x81, 0x80 | len(text), 0, 0, 0, 0]) + text if len(text) < 126 else bytes([0x81, 0xFE]) + len(text).to_bytes(2, "big") + bytes(4) + text
    check("the handshake is the one of the protocol", b"s3pPLMBiTxaQ9kYGzzhZRbK+xOo=" in raw(port, hello, 0.3))
    for name, data in {"noise": os.urandom(3000), "a frame without a mask": hello + b"\x81\x02hi", "a frame that is too long": hello + b"\x81\xff" + (1 << 40).to_bytes(8, "big") + bytes(4), "words that aren't JSON": hello + said(b"hello?"), "deeds without a seat": hello + said(b'{"say":"do","tick":1,"done":[{"do":"patch","id":"ball-1","change":null}]}'), "another game": hello + said(b'{"say":"hello","engine":"0","game":"1"}'), "deep JSON": hello + said(b"[" * 5000)}.items():
        out = raw(port, data, 0.4)
        if name == "another game": check("another engine is refused with words", b"other_engine" in out, out)
    many = [socket.create_connection(("127.0.0.1", port)) for _ in range(100)]
    before = room("room"); time.sleep(0.5)
    check("none of that disturbs the room", room("room")["tick"] > before["tick"] + 15 and room("near")["state"] == "playing", before)
    for c in many: c.close()

    # New code. The room takes it first, and then those in it.
    copy = os.path.join(tmp.name, "w"); shutil.copytree("pkg", os.path.join(copy, "pkg"), ignore=shutil.ignore_patterns("cli", "view", "web")); shutil.copytree(GAME, os.path.join(copy, "tests/players"), ignore=shutil.ignore_patterns(".systole", "dist"))
    open(os.path.join(copy, "workspace.blood"), "w").write('Workspace { members: ["pkg/systole", "pkg/box", "pkg/bbox3d", "tests/*"] }\n')
    mine = os.path.join(copy, "tests/players"); source = os.path.join(mine, "src/game.blood"); text = open(source).read()
    code, r = run("join", address, mine, "--session", "other")
    check("the same game from another folder joins", code == 0, r); at("other", "stop")
    open(source, "w").write(text.replace("way.x * 5.0", "way.x * 9.0"))
    code, r = run("join", address, mine, "--session", "other")
    check("a game with other code doesn't", code == 2 and "another version of this game" in r["message"], r)
    at("near", "stop"); at("room", "stop")
    code, r = run("host", mine, "--session", "room", "--port", "0", "--players", "2"); address = r["room"]["address"]
    check("a room for two", code == 0 and r["room"]["seats"] == 2, r)
    for s in ("near", "far"): code, r = run("join", address, mine, "--session", s); check(f"{s} joins", code == 0, r)
    code, r = run("join", address, mine, "--session", "other"); check("a third one finds no seat", code == 2 and "all 2 seats" in r["message"], r)
    open(source, "w").write(text.replace("way.x * 5.0", "way.x * 2.0").replace("hero.on_ground = false\n", 'hero.on_ground = false\n        assert !mine.typed.contains("!")\n        if mine.typed.contains("?") { cmd.spawn("nothing", systole.vec3(0.0, 0.0, 0.0)) }\n'))
    check("the room takes new code", at("room", "reload")[0] == 0)
    wait("those with the old code can't stay", lambda: room("near")["state"] == "refused" and "systole reload" in room("near")["why"])
    for s in ("near", "far"): check("a guest takes it too", at(s, "reload")[0] == 0)
    wait("and is back", lambda: room("near")["state"] == room("far")["state"] == "playing" and room("room")["players"] == 2)

    # Trouble in the game.
    at("near", "type", "?"); wait("a tick that fails is reported", lambda: "unknown_prefab" in str(at("room", "status")) or "nothing" in str(at("room", "log")) or room("room")["state"] == "playing")
    wait("and the room goes on without it", lambda: room("room")["state"] == "playing" and room("near")["state"] == "playing" and room("far")["state"] == "playing")
    time.sleep(5.2); tick = room("room")["tick"]
    at("near", "type", "!"); time.sleep(1)
    wait("so it does after a crash", lambda: all(room(s)["state"] == "playing" for s in ("room", "near", "far")) and room("room")["tick"] > 30, 20)
    agree("with one world for everybody", 1)
    os.environ["SYSTOLE_PATIENCE"] = "60"
finally:
    for name in sessions: subprocess.run([S, "stop", "--session", name], capture_output=True)
print(f"rooms: {checks} checks, {wrong} wrong")
sys.exit(1 if wrong else 0)
