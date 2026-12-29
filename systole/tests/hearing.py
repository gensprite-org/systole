#!/usr/bin/env python3
"""Opens a small window for about three seconds, silently, and listens to a recording of what it would play: a hum that loops
(440 on the left, 660 on the right), a beep, and a knock on the right. Needs `bin/systole`, `blood` on the PATH, and a screen."""
import array, glob, json, math, os, subprocess, sys, tempfile, time, wave
import wire

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
tmp = tempfile.TemporaryDirectory(); heard = os.path.join(tmp.name, "heard.wav")
os.environ.update(TMPDIR=tmp.name, SYSTOLE_SOUND=heard); os.environ.pop("XDG_RUNTIME_DIR", None)
S = wire.program(ROOT); wrong = checks = 0
def run(*a): r = subprocess.run([S, *a, "--session", "hearing"], capture_output=True, text=True); return json.loads(r.stdout)
def check(what, good, got=""):
    global wrong, checks
    checks += 1
    if not good: wrong += 1; print("WRONG:", what, str(got)[:300])

try:
    check("the game starts", run("start", "tests/sounds")["ok"])
    check("it plays in a window", run("play")["ok"])
    time.sleep(1.2); run("input", "beep"); time.sleep(0.6); run("input", "knock"); time.sleep(0.6); run("pause"); time.sleep(0.5)
finally: run("stop")
end = time.time() + 5
while not os.path.exists(heard) and time.time() < end: time.sleep(0.05)
if not os.path.exists(heard):
    print("WRONG: the window left no recording. It printed:", *[open(f, errors="replace").read()[-3000:] for f in glob.glob(tmp.name + "/systole-*/*.view")]); sys.exit(1)
time.sleep(0.3)
w = wave.open(heard); rate, n = w.getframerate(), w.getnframes(); a = array.array("h", w.readframes(n)); w.close(); left, right = a[0::2], a[1::2]
def strength(x, at, tone, long=0.05):
    """How much of a tone there is at a time, by comparing with it."""
    i, k = int(at * rate), int(long * rate); t = 2 * math.pi * tone / rate
    return 2 / k / 32768 * math.hypot(sum(x[i + j] * math.cos(t * j) for j in range(k)), sum(x[i + j] * math.sin(t * j) for j in range(k)))
long = n / rate; times = [i / 20 for i in range(int(long * 20) - 1)]
hum = [t for t in times if strength(left, t, 440) > 0.1]; beep = [t for t in times if strength(left, t, 2000) > 0.02]
check("the recording is about as long as the window was open", 2 < long < 8, long)
check("the hum goes on for longer than its file lasts", len(hum) * 0.05 > 1.7 and max(hum) - min(hum) < len(hum) * 0.05 + 0.1, hum)
# A tone can waver when it is made into an Ogg file, so only the whole of it counts.
sides = [(strength(left, t, 660), strength(right, t, 440), strength(right, t, 660)) for t in hum[2:-2]]
check("each side has its own tone", all(a < 0.03 and b < 0.03 for a, b, _ in sides) and sum(c for _, _, c in sides) / len(sides) > 0.15, sides)
# Its file lasts a second, so it is heard for half of one. A window on a slow computer hears of it late, and leaves out what
# should have been heard by then.
check("the beep is short, and twice as high as its file", 4 <= len(beep) <= 15, beep)
knock = [t for t in times if strength(right, t, 3000) > 0.02]; both = [(strength(left, t, 3000), strength(right, t, 3000)) for t in knock[1:-1]]
check("what is on the right is heard there, and a little on the left", len(both) > 0 and all(0.1 < l / r < 0.3 for l, r in both), both)
check("nothing is heard before and after", max(hum) < long - 0.3 and max(map(abs, left[-rate // 10:])) < 20)
print(f"hearing: {checks} checks, {wrong} wrong"); sys.exit(1 if wrong else 0)
