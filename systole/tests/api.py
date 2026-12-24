#!/usr/bin/env python3
"""Compares every signature in API.md with the engine's code, so that the two can't drift apart."""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
code = set()
for path in glob.glob(os.path.join(ROOT, "systole/pkg/systole/*.blood")):
    for line in open(path):
        line = re.sub(r"^(@\S+(\([^)]*\))? )+(?=pub )", "", line.rstrip())
        if not line.startswith("pub "): continue
        code.add(line)
        if line.startswith("pub const "): code.add(line.split(" = ")[0])
        # A function without its body, which starts at the last ` {` that closes on this line or not at all.
        for at in [m.start() for m in re.finditer(r" \{", line)]: code.add(line[:at])
named = [line for line in open(os.path.join(ROOT, "API.md")).read().splitlines() if re.match(r"pub (fn|struct|const) ", line) and "systole." not in line]
wrong = [line for line in named if line not in code]
for line in wrong: print("WRONG: the engine has no", line)
print(f"api: {len(named)} signatures, {len(wrong)} wrong")
sys.exit(len(wrong) > 0 or len(named) == 0)
