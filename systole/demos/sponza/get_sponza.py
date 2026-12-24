#!/usr/bin/env python3
"""Fetches what the engine can use of Intel's Sponza (2022, CC BY 4.0) into assets/: python3 get_sponza.py

The whole package is 4 GB. Only its glTF file, its triangles and its pictures of color, bumps, roughness and metal are fetched out
of it, about 2 GB. Then sponza.gltf is written, which names only those pictures and has glass that light gets through.
With --scenes it also writes scenes/, with the cameras, the sun and the lamps where Intel put them."""
import concurrent.futures, io, json, math, os, struct, sys, urllib.error, urllib.parse, urllib.request, zipfile, zlib

SOURCE = "https://cdrdv2.intel.com/v1/dl/getContent/830833"
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, "assets"); TOP = "main_sponza/"; MODEL = "NewSponza_Main_glTF_003"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_): return None


def signed():
    """Intel answers with a link that is valid for a short time."""
    try: urllib.request.build_opener(NoRedirect).open(SOURCE, timeout=40)
    except urllib.error.HTTPError as e:
        if e.headers["Location"] and urllib.parse.urlparse(e.headers["Location"]).scheme == "https": return e.headers["Location"]
        raise
    sys.exit("Intel's download page has changed")


def get(first, end):
    for left in (3, 2, 1, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(signed(), headers={"Range": f"bytes={first}-{end - 1}"}), timeout=120) as r:
                data = r.read()
                if r.status == 206 and len(data) == end - first: return data
                raise OSError("the server sent something else")
        except OSError:
            if not left: raise


class Remote(io.RawIOBase):
    """The package as a file, of which only the parts that are read are fetched."""
    def __init__(self):
        with urllib.request.urlopen(urllib.request.Request(signed(), headers={"Range": "bytes=0-0"}), timeout=40) as r: self.size = int(r.headers["Content-Range"].split("/")[1])
        self.at = 0; self.start = 0; self.kept = b""
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.at
    def seek(self, offset, whence=0): self.at = offset + (0, self.at, self.size)[whence]; return self.at
    def read(self, n=-1):
        n = self.size - self.at if n < 0 else min(n, self.size - self.at)
        if not (self.start <= self.at and self.at + n <= self.start + len(self.kept)): self.start = self.at; self.kept = get(self.at, min(self.size, self.at + max(n, 1 << 20)))
        out = self.kept[self.at - self.start:][:n]; self.at += n; return out


def fetch(entry):
    """`name` comes from the package, so it must not lead out of assets/."""
    out = os.path.realpath(os.path.join(ASSETS, entry.filename[len(TOP):]))
    assert out.startswith(os.path.realpath(ASSETS) + os.sep)
    if not (os.path.exists(out) and os.path.getsize(out) == entry.file_size):
        head = get(entry.header_offset, entry.header_offset + 30); a = entry.header_offset + 30 + sum(struct.unpack("<HH", head[26:30])); end = a + entry.compress_size
        raw = b"".join(get(x, min(x + (16 << 20), end)) for x in range(a, end, 16 << 20)); data = zlib.decompress(raw, -15) if entry.compress_type else raw
        assert zlib.crc32(data) == entry.CRC, f"{entry.filename} is damaged"
        os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "wb").write(data)
    print(out[len(HERE) + 1:], flush=True)
    return out


def slim(g):
    """Leaves only the pictures that the engine uses, and lets light through the glass, which the file has as solid and black."""
    names = []
    def keep(holder, key):
        if key in holder:
            uri = g["images"][g["textures"][holder[key]["index"]]["source"]]["uri"]
            if uri not in names: names.append(uri)
            holder[key]["index"] = names.index(uri)
    for m in g["materials"]:
        s = m.setdefault("pbrMetallicRoughness", {}); m.pop("occlusionTexture", None)
        keep(s, "baseColorTexture"); keep(s, "metallicRoughnessTexture"); keep(m, "normalTexture")
        through = {"glass": 0.9, "lamp_glass_01": 0.7}.get(m.get("name"))
        if through: s["baseColorFactor"] = [0.9, 0.95, 0.93, 1]; m["extensions"] = {"KHR_materials_transmission": {"transmissionFactor": through}}
    g["extensionsUsed"] = sorted({*g.get("extensionsUsed", []), "KHR_materials_transmission"})
    g["images"] = [{"uri": n} for n in names]; g["textures"] = [{"source": i, "sampler": 0} for i in range(len(names))]
    return names


def turns(q):
    """A glTF rotation as the engine's: around y, then x, then z, in degrees."""
    x, y, z, w = q
    zx, zy, zz = 2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y); xy, yy = 2 * (x * y + z * w), 1 - 2 * (x * x + z * z)
    d = lambda v: round(math.degrees(v), 3)
    return {"x": d(math.asin(max(-1, min(1, -zy)))), "y": d(math.atan2(zx, zz)), "z": d(math.atan2(xy, yy))}


LOOK = {"corners": {}, "tones": {}}


def scenes(g):
    spot = lambda n: dict(zip("xyz", (round(v, 3) for v in n["translation"])))
    cameras = [{"id": f"view-{i + 1}", "visible": i == 0, "transform": {"pos": spot(n), "rot": turns(n["rotation"])}, "camera": {"fov": round(math.degrees(g["cameras"][n["camera"]]["perspective"]["yfov"]), 2)}} for i, n in enumerate(n for n in g["nodes"] if "camera" in n)]
    building = {"id": "sponza", "model": {"file": "sponza.gltf", "surface": "full"}}
    def write(name, back, rest):
        out = [{**c, "camera": {**c["camera"], "background": back}} for c in cameras] + [building] + rest
        open(os.path.join(HERE, "scenes", name), "w").write('{\n  "version": 1,\n  "entities": [\n' + ",\n".join("    " + json.dumps(e) for e in out) + "\n  ]\n}\n")
    # The sun in the file isn't the one in Intel's own pictures (Render_Main_A.png and so on). This one was fitted to them, and so was how
    # much light comes from the sky.
    write("main.json", "#dfe8f2", [{"id": "air", "surroundings": {"top": "#7f8794", "bottom": "#5a554e", "strength": 15, "sky_shadows": True, "inside": 0.05}, "sky": {"top": "#9dbde2", "horizon": "#e6edf4"}, **LOOK}, {"id": "sun", "transform": {"rot": {"x": -75, "y": 34}}, "light": {"color": "#fff4e4", "strength": 18, "shadows": True}}])
    lamps = [{"id": n["name"].replace("_", "-"), "transform": {"pos": spot(n)}, "light": {"kind": "point", "color": "#ffb46e", "strength": 6, "range": 9, "falloff": 1.2, "shadows": True}} for n in g["nodes"] if n.get("name", "").startswith("lamp_light")]
    write("night.json", "#05070d", [{"id": "air", "surroundings": {"top": "#4a4238", "bottom": "#4a3826", "strength": 2, "sky_shadows": True, "inside": 0.5}, "sky": {"top": "#04060c", "horizon": "#10162a", "ground": "#05060a", "sun": False}, **LOOK}, *lamps])


if __name__ == "__main__":
    entries = {e.filename: e for e in zipfile.ZipFile(Remote()).infolist()}
    path = fetch(entries[f"{TOP}{MODEL}.gltf"]); g = json.load(open(path)); names = slim(g)
    with concurrent.futures.ThreadPoolExecutor(12) as pool: list(pool.map(lambda n: fetch(entries[TOP + n]), [f"{MODEL}.bin", "credits_license.txt", *names]))
    json.dump(g, open(os.path.join(ASSETS, "sponza.gltf"), "w"), separators=(",", ":"))
    if "--scenes" in sys.argv: scenes(g)
