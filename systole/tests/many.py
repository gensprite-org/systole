"""Asks a session thousands of things, as a window does, and counts the answers that don't arrive. Only for looking into this."""
import collections, faulthandler, json, os, subprocess, tempfile, time, wire
faulthandler.dump_traceback_later(330, exit=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); S = wire.program(ROOT)
tmp = tempfile.mkdtemp(); os.environ["TMPDIR"] = tmp; os.environ.pop("XDG_RUNTIME_DIR", None)
print(subprocess.run([S, "start", "tests/trouble"], capture_output=True, text=True).stdout[:200])
def ask(what):
    c = wire.connect(tmp, "trouble")
    try:
        c.sendall((json.dumps(what) + "\n").encode()); data = b""
        while not data.endswith(b"\n"):
            part = c.recv(1 << 20)
            if not part: raise ConnectionError("no more")
            data += part
        return len(data)
    finally: c.close()
beat = {"ask": "beat", "beat": {"seen": 0, "known": [], "pressed": [], "released": [], "point": None, "typed": [], "gone": False}}
for name, what, wait in (("status", {"ask": "status"}, 0), ("beat", beat, 0), ("beat, slowly", beat, 0.01)):
    seen = collections.Counter(); slow = 0; end = time.time() + 40; n = 0
    while time.time() < end and n < 6000:
        t = time.time(); n += 1
        try: size = ask(what); seen["ok"] += 1
        except OSError as e:
            code = wire.last_error() if hasattr(wire, "last_error") else ""
            seen[f"{type(e).__name__}: {e} {code}"] += 1
        slow = max(slow, time.time() - t); time.sleep(wait)
    print(name, n, dict(seen), "slowest %.3f s" % slow, "answer", size)
bad = collections.Counter()
for i in range(150): r = subprocess.run([S, "status"], capture_output=True, text=True); bad[r.stdout[:160] if r.returncode else "ok"] += 1
print("commands", dict(bad)); subprocess.run([S, "stop"], capture_output=True)
