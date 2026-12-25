#!/usr/bin/env python3
"""Writes the letters of the theme `graphite` into the program: systole/pkg/view/theme_fonts.blood.

    tools/theme_fonts.py SANS.ttf MONO.ttf

Needs fonttools. Only what Systole reads is kept: outlines, widths and weights from 400 to 700, of the letters
of Latin, Greek and Cyrillic alphabets, digits and signs. The names are changed, because the license of IBM Plex
reserves its own for the fonts as IBM made them."""
import base64, io, os, sys, textwrap
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

RANGES = [(0x20, 0x7E), (0xA0, 0x17F), (0x391, 0x3C9), (0x400, 0x45F), (0x490, 0x491), (0x2010, 0x2026), (0x2190, 0x2193)]
SIGNS = [0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x20AC, 0x20BD, 0x2116, 0x2122, 0x2212, 0x221E, 0x2248, 0x2260, 0x2264, 0x2265]

def small(path, name):
    font = TTFont(path)
    if "fvar" in font:
        keep = {a.axisTag: (400, 700) if a.axisTag == "wght" else a.defaultValue for a in font["fvar"].axes}
        whole = io.BytesIO(); instancer.instantiateVariableFont(font, keep).save(whole)
        font = TTFont(whole)
    o = Options(); o.hinting = False; o.layout_features = []; o.notdef_outline = True; o.name_IDs = [0, 13, 14]; o.glyph_names = False
    o.drop_tables += ["GDEF", "GPOS", "GSUB", "STAT", "MVAR", "DSIG", "gasp", "meta"]
    s = Subsetter(o); s.populate(unicodes=[c for a, b in RANGES for c in range(a, b + 1)] + SIGNS); s.subset(font)
    for i, text in {1: name, 2: "Regular", 4: name, 6: name.replace(" ", "")}.items(): font["name"].setName(text, i, 3, 1, 0x409)
    font.recalcTimestamp = False
    out = io.BytesIO(); font.save(out); return out.getvalue()

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(here, "systole/pkg/view/theme_fonts.blood"), "w") as f:
    f.write("/// The letters of the theme `graphite`. Written by tools/theme_fonts.py: don't change them here.\nnamespace systole_view\n")
    for const, name, path in [("SANS", "Systole Sans", sys.argv[1]), ("MONO", "Systole Mono", sys.argv[2])]:
        data = small(path, name)
        print(name, len(data), "bytes")
        f.write('\nconst %s: str = r#"\n%s\n"#\n' % (const, "\n".join(textwrap.wrap(base64.b64encode(data).decode(), 200))))
