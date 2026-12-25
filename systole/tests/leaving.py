"""Opens a window and ends its session, many times, and looks where a window that stays is stuck. Only for looking into this."""
import glob, json, os, random, subprocess, sys, tempfile, time, wire
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); S = wire.program(ROOT)
tmp = tempfile.mkdtemp(); os.environ["TMPDIR"] = tmp; os.environ.pop("XDG_RUNTIME_DIR", None)
cdb = (glob.glob(r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe") + [""])[0]; print("debugger:", cdb)
def run(*a):
    t = time.time(); r = subprocess.run([S, *a, "--session", "leaving"], capture_output=True, text=True); return r.stdout.strip()[:300], round(time.time() - t, 2)
def views():
    r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*--view leaving*' -and $_.Name -eq 'systole.exe' } | ForEach-Object ProcessId"], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split()]
end = time.time() + int(sys.argv[1]); i = stuck = 0; longest = 0
while time.time() < end and stuck < 3:
    i += 1; os.environ["SYSTOLE_SOUND"] = heard = os.path.join(tmp, f"heard{i}.wav")
    a = run("start", "tests/sounds", "--window"); b = run("play"); time.sleep(random.random() * 1.5); c = run("stop"); t = time.time()
    if '"ok":true' not in a[0] or '"ok":true' not in b[0] or '"ok":true' not in c[0]: print(i, "commands:", a, b, c, flush=True)
    while not os.path.exists(heard) and time.time() < t + 6: time.sleep(0.02)
    longest = max(longest, time.time() - t)
    if os.path.exists(heard): continue
    stuck += 1; left = views(); print(f"{i}: the window is still there after 6 s: {left}", a, b, c, flush=True)
    for f in glob.glob(tmp + "/systole-sessions/*.view"): print("  it printed:", open(f, errors="replace").read()[-1500:])
    for p in left:
        if cdb:
            r = subprocess.run([cdb, "-p", str(p), "-c", ".symopt+ 0x40; ~*k 40; qd"], capture_output=True, text=True, timeout=120, errors="replace"); print(r.stdout[-14000:], flush=True)
        t = time.time()
        while p in views() and time.time() < t + 15: time.sleep(1)
        print("  after 15 more seconds it is", "still there" if p in views() else "gone"); subprocess.run(["taskkill", "/F", "/PID", str(p)], capture_output=True)
print(f"{i} windows, {stuck} stuck, the slowest left after {longest:.2f} s")
