#!/usr/bin/env python3
"""Make the ground of the twin from its sources: tools/make_ground.py [region] (the sources, 160 MB, are fetched once into .cache/sources)

    terrain/site      8 km across, a height every 4 m, and its colour every metre
    terrain/region    65 km across, a height every 32 m, out to the horizon

Measured heights are kept as they are. Where a map is too coarse to show them, craters of the sizes it misses are added,
as many as old lunar ground carries (docs/MODEL.md, "The place"). Needs numpy and Pillow.
"""
import hashlib, math, struct, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LAT, LON, HEIGHT, MOON_R = -84.72672255, 29.14428685, 5187.322, 1737400.0      # as in build_scenes.py
PAD = (540.0, -490.0)        # the landing point, as in build_scenes.py: none of the made-up craters lies within 70 m of it
SITE, SITE_N, REGION, REGION_N = 8192.0, 2049, 65536.0, 2049
Image.MAX_IMAGE_PIXELS = None
LROC = "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/"
SOURCES = {"nobile03/NAC_DTM_NOBILE03.TIF": (LROC + "DATA/SDP/NAC_DTM/NOBILE03/NAC_DTM_NOBILE03.TIF", "952f4b898e03fc10e7cdda5ee8e95c8f7c20ba669b7cd5d3e20589d489081f02"),
    "nobile03/NAC_DTM_NOBILE03_M1101097181_90CM.TIF": (LROC + "EXTRAS/BROWSE/NAC_DTM/NOBILE03/NAC_DTM_NOBILE03_M1101097181_90CM.TIF", "bf825b560c796d8507f9d05f2e646b572b58369ca553d59f407dd305d7d22dbc"),
    "moon/ldem_80s_80m.img": ("https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/lola_gdr/polar/img/ldem_80s_80m.img", "e6591eeea35402ca5e124ca00f5bf0774381a2d4fa919144b455d82b8ff65fdc")}

def fetch(folder):
    for name, (url, want) in SOURCES.items():
        path = folder/name; path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists(): print("fetching", url); part = path.with_name(path.name + ".part"); urllib.request.urlretrieve(url, part); part.rename(path)
        got = hashlib.sha256(path.read_bytes()).hexdigest(); assert got == want, f"{path} is not the file expected: delete it and run again"

def tags(raw):
    at = struct.unpack("<I", raw[4:8])[0]; out = {}
    for i in range(struct.unpack("<H", raw[at:at+2])[0]):
        tag, kind, count, v = struct.unpack("<HHI4s", raw[at+2+12*i:at+14+12*i]); size, code = {2: (1, "B"), 3: (2, "H"), 4: (4, "I"), 5: (8, "Q"), 12: (8, "d")}[kind]
        data = v[:size*count] if size*count <= 4 else raw[struct.unpack("<I", v)[0]:][:size*count]; out[tag] = (kind, count, struct.unpack(f"<{count}{code}", data))
    return out
def read_heights(path):
    raw = Path(path).read_bytes(); t = tags(raw); n = t[256][2][0]
    return np.frombuffer(b"".join(raw[a:a+b] for a, b in zip(t[273][2], t[279][2])), "<f8").reshape(n, n), t
def write_heights(path, h, half, like):
    """A height map in the form LunCoSim prepares: 64-bit, north up, on a plane that touches the Moon at the site."""
    n = h.shape[0]; t = dict(like); t.pop(282, 0); t.pop(283, 0); t.pop(296, 0); t.pop(317, 0); data = h.astype("<f8").tobytes()
    t |= {256: (4, 1, (n,)), 257: (4, 1, (n,)), 273: (4, 1, (8,)), 278: (4, 1, (n,)), 279: (4, 1, (len(data),)), 33550: (12, 3, (2*half/(n-1),)*2 + (0.0,)), 33922: (12, 6, (0.0, 0.0, 0.0, -half, half, 0.0))}
    extra = b""; rows = b""; at = 8 + len(data)
    for tag in sorted(t):
        kind, count, v = t[tag]; b = struct.pack(f"<{count}" + {2: "B", 3: "H", 4: "I", 12: "d"}[kind], *v)
        if len(b) > 4: b, extra = struct.pack("<I", at + len(extra)), extra + b + b"\0"*(len(b) % 2)
        rows += struct.pack("<HHI", tag, kind, count) + b.ljust(4, b"\0")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<2sHI", b"II", 42, at + len(extra)) + data + extra + struct.pack("<H", len(t)) + rows + b"\0"*4)

def plane(half, n):
    """East and north of each node, and its place on the maps of the pole (polar stereographic, m)."""
    g = np.linspace(-half, half, n); e, s = np.meshgrid(g, g); north = -s; a, o = math.radians(LAT), math.radians(LON)
    r = np.array([-math.sin(o), math.cos(o), 0]), np.array([-math.sin(a)*math.cos(o), -math.sin(a)*math.sin(o), math.cos(a)]), np.array([math.cos(a)*math.cos(o), math.cos(a)*math.sin(o), math.sin(a)])
    x, y, z = (e*r[0][i] + north*r[1][i] + np.sqrt(MOON_R**2 - e*e - north*north)*r[2][i] for i in range(3)); k = 2*MOON_R/(MOON_R - z)
    return e, north, y*k, x*k
def cubic(h, col, row):
    """Catmull-Rom between the samples of `h`; whatever has no data stays NaN."""
    c0, r0 = np.floor(col).astype(int), np.floor(row).astype(int); fc, fr = col-c0, row-r0
    def w(f): return 0.5*(-f+2*f*f-f**3), 0.5*(2-5*f*f+3*f**3), 0.5*(f+4*f*f-3*f**3), 0.5*(-f*f+f**3)
    wc, wr = w(fc), w(fr); out = np.zeros_like(col); inside = (c0 >= 1) & (r0 >= 1) & (c0 < h.shape[1]-2) & (r0 < h.shape[0]-2)
    for j in range(4):
        for i in range(4): out += wr[j]*wc[i]*h[np.clip(r0+j-1, 0, h.shape[0]-1), np.clip(c0+i-1, 0, h.shape[1]-1)]
    return np.where(inside, out, np.nan)
def blur(a, k):
    """Mean over a square of 2k+1 nodes, three times: close to a round, soft blur."""
    a = a.astype("f4")
    for _ in range(3):
        for _ in (0, 1):                 # along the rows, then turned round and along the columns
            s = np.cumsum(np.pad(a, ((0, 0), (k+1, k)), "edge"), 1, dtype="f8"); a = ((s[:, 2*k+1:] - s[:, :-2*k-1])/(2*k+1)).astype("f4").T
    return a
def inner(known, k):
    """1 well inside the known ground, 0 at its edge."""
    b = np.clip(2*blur(known.astype(float), k) - 1.05, 0, 0.9)/0.9; return b*b*(3-2*b)
def craters(shape, step, r_min, r_max, share, seed, clear=None):
    """Heights of old and new craters, and how bright their fresh ejecta are. `share` of what a surface in balance carries: 0.08/D² of diameter over D per m²."""
    rng = np.random.default_rng(seed); n = shape[0]; side = step*(n-1); count = int(share*0.08/(2*r_min)**2*side*side); h = np.zeros(shape); glow = np.zeros(shape)
    q = (r_min/r_max)**2; r = r_min/np.sqrt(1 - rng.random(count)*(1-q)); at = rng.random((count, 2))*(n-1); age = rng.random(count)**0.7
    for i in np.argsort(-r):
        if clear and math.hypot(at[i, 0]*step - side/2 - clear[0], at[i, 1]*step - side/2 - clear[1]) < clear[2] + 2.5*r[i]: continue
        R, u = r[i]/step, age[i]; reach = 2.6*R; x0, x1 = int(max(0, at[i, 0]-reach)), int(min(n, at[i, 0]+reach+2)); y0, y1 = int(max(0, at[i, 1]-reach)), int(min(n, at[i, 1]+reach+2))
        dx, dy = np.meshgrid(np.arange(x0, x1)-at[i, 0], np.arange(y0, y1)-at[i, 1]); turn = np.arctan2(dy, dx)
        d = np.hypot(dx, dy)/R*(1 + 0.05*np.sin(2*turn+at[i, 0]) + 0.03*np.sin(3*turn+at[i, 1]))
        depth = r[i]*0.38*(1 - 0.85*u**0.7); lip = depth*0.2*(1-u)**1.5; soft = 0.12 + 0.35*u         # shallower, softer and rimless with age
        bowl = -depth*(1 - np.clip(d, 0, 1)**(2+2*u))*(0.5 - 0.5*np.tanh((d-1)/soft)); edge = lip*np.exp(-((d-1)/(0.22+soft))**2)
        h[y0:y1, x0:x1] += bowl + edge; glow[y0:y1, x0:x1] += max(0, 0.45-u)*np.exp(-np.maximum(d-0.4, 0)*1.3)*(d < 2.6)
    return h, glow

def site(wide, from_wide, dtm, src, out, like):
    half = SITE/2; e, n, px, py = plane(half, SITE_N); base = from_wide(e, n)
    fine = cubic(dtm, (px-75558)/4 - 0.5, (142718-py)/4 - 0.5) - HEIGHT; known = np.isfinite(fine)
    lift = np.where(known, fine - base, 0); share = known.astype(float)         # small holes in the map take the lift of what is round them
    near_by, much = blur(lift, 6), blur(share, 6); hole = ~known & (much > 0.35); fine = np.where(hole, base + near_by/np.maximum(much, 1e-3), fine); solid = known | hole; w = np.where(solid, inner(solid, 14), 0)
    gap = (fine-base)[known & (w > 0.5)]; print("4 m map against 16 m map: mean %.2f m, deviation %.2f m, the 4 m map covers %.0f %%" % (gap.mean(), gap.std(), 100*known.mean()))
    added, glow = craters(base.shape, 4.0, 8.0, 45.0, 0.8, 11); lost, glow2 = craters(base.shape, 4.0, 8.0, 15.0, 0.45, 12, (*PAD, 70))     # stereo pictures blur away most craters under 30 m
    h = w*(np.where(solid, fine, 0) + lost) + (1-w)*(base+added); glow = w*glow2 + (1-w)*glow; steep = max(abs(np.diff(h, axis=0)).max(), abs(np.diff(h, axis=1)).max())/4; print("steepest step of the site: %.0f deg" % math.degrees(math.atan(steep))); write_heights(out/"site/materials/textures/heightmap.tif", h, half, like)
    # Its colour. The photograph shows the ground lit from elsewhere: part of its light and shade is taken out, so that it does not contradict the Sun of the scene.
    N = 8192; e, n, px, py = plane(half - 1, N); photo = np.array(Image.open(src/"nobile03/NAC_DTM_NOBILE03_M1101097181_90CM.TIF"), float); small = blur(photo, 0)
    c, r = ((px-75558)/0.9 - 0.5).round().astype(int), ((142718-py)/0.9 - 0.5).round().astype(int); ok = (c >= 0) & (r >= 0) & (c < photo.shape[1]) & (r < photo.shape[0])
    pic = np.where(ok, small[r.clip(0, photo.shape[0]-1), c.clip(0, photo.shape[1]-1)], 0); ok = pic > 6; hole = blur(ok, 40)
    even = np.where(ok, pic/np.maximum(blur(np.where(ok, pic, 0), 40)/np.maximum(hole, 1e-3), 8), 1.0); wp = inner(ok, 48)
    rng = np.random.default_rng(5); up = lambda a: np.array(Image.fromarray(a.astype("f4")).resize((N, N), Image.BICUBIC))
    patch = up(sum(a*(lambda z: z/z.std())(blur(rng.normal(size=(2048, 2048)), k)) for k, a in ((45, 0.035), (11, 0.025), (2, 0.02))))
    halo = up(glow); tone = 1 + patch + 0.35*np.clip(halo, 0, 1) + wp*0.60*np.clip(even-1, -0.6, 0.6)
    lin = np.clip(0.13*tone, 0.05, 0.3)[..., None]*np.array([1.02, 1.0, 0.965]); srgb = np.where(lin > 0.0031308, 1.055*lin**(1/2.4)-0.055, 12.92*lin)
    Image.fromarray((srgb*255 + rng.random(srgb.shape[:2])[..., None]).clip(0, 255).astype("u1")).save(out/"site/materials/textures/albedo.png")
def main(part=""):
    src = ROOT/".cache/sources"; fetch(src); out = ROOT/"terrain"
    wide, like = read_heights(ROOT/"terrain/nobile_regional/materials/textures/heightmap.tif"); wide = wide + 0.03; wide_half = 8192.0
    dtm = np.array(Image.open(src/"nobile03/NAC_DTM_NOBILE03.TIF"), float); dtm[dtm < -1e30] = np.nan
    lola = np.fromfile(src/"moon/ldem_80s_80m.img", "<i2").reshape(7600, 7600)
    from_wide = lambda e, n: cubic(wide, (e+wide_half)/16, (wide_half-n)/16)
    if part != "region": site(wide, from_wide, dtm, src, out, like)
    # ---- the region
    half = REGION/2; e, n, px, py = plane(half, REGION_N); far = cubic(lola, px/80 + 3799.5, 3799.5 - py/80)*0.5 - HEIGHT; near = from_wide(np.clip(e, -8170, 8170), np.clip(n, -8170, 8170)); inside = np.maximum(abs(e), abs(n))
    f = np.clip((8100-inside)/2500, 0, 1); w = f*f*(3-2*f); both = w > 0.99; print("16 m map against LOLA's 80 m: mean %.1f m, deviation %.1f m" % ((near-far)[both].mean(), (near-far)[both].std()))
    added, _ = craters(far.shape, 32.0, 60.0, 260.0, 0.7, 23); h = w*near + (1-w)*(far+added); assert np.isfinite(h).all()
    write_heights(out/"region/materials/textures/heightmap.tif", h, half, like); print("site and region written to", out)
if __name__ == "__main__": main(*sys.argv[1:2])
