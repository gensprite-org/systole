#!/usr/bin/env python3
"""Compares every signature in API.md, and the game in README.md, with the engine's code, and looks for what the AGENTS.md of new
games names, so that they can't drift apart."""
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
# The game in README.md is the one that `systole new` makes.
new = open(os.path.join(ROOT, "systole/pkg/cli/new.blood")).read()
shown = [text for kind, text in re.findall(r"```(json|blood)\n(.*?)```", open(os.path.join(ROOT, "README.md")).read(), re.S)]
for text in shown:
    if f'r#"{text}"#' not in new: print("WRONG: `systole new` doesn't make what README.md shows:", text.splitlines()[:2]); wrong.append(text)
if len(shown) != 2: print("WRONG: README.md should show a scene and code"); wrong.append("")
# The AGENTS.md of new games leads to files of this repository, and to sections of DESIGN.md.
agents = re.search(r"^fn agents\(.*?^}", new, re.S | re.M).group()
links = re.findall(r"\]\(\$docs/([^)]+)\)", agents)
for path in links:
    if not os.path.isfile(os.path.join(ROOT, path)): print("WRONG: AGENTS.md leads to a file that isn't there:", path); wrong.append(path)
titles = re.findall(r"^## \d+\. (.+)$", open(os.path.join(ROOT, "DESIGN.md")).read(), re.M)
sections = re.findall(r'"([^"]+)"', re.search(r"The sections .*", agents).group())
for title in sections:
    if title not in titles: print("WRONG: AGENTS.md names a section that DESIGN.md doesn't have:", title); wrong.append(title)
if not links or not sections: print("WRONG: AGENTS.md should name files and sections"); wrong.append("")
print(f"api: {len(named)} signatures, {len(wrong)} wrong")
sys.exit(len(wrong) > 0 or len(named) == 0)
