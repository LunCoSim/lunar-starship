"""Drawing for the teaching film: footage of tools/explain_take.sh with the forces the simulation measured laid over it.

Everything is laid out on 1920 x 1080. World coordinates are LunCoSim's: X east, Y up, Z south, metres.
Needs pycairo, numpy, Pillow and ffmpeg.
"""
import csv, math, os, re, struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
conf = Path(tempfile.gettempdir())/f"explain-fonts-{os.getuid()}.conf"          # Inter comes with the twin; the code's typeface with the system
conf.write_text(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>{ROOT}/tools/fonts</dir><dir>/usr/share/fonts</dir><cachedir prefix="xdg">fontconfig</cachedir></fontconfig>')
os.environ["FONTCONFIG_FILE"] = str(conf)
import cairo                                                                    # noqa: E402

W, H, FPS = 1920, 1080, 30
ORANGE, WHITE, SOFT, GREY = (0.945, 0.494, 0.0), (1, 1, 1), (0.80, 0.80, 0.80), (0.60, 0.60, 0.60)
LEFT, COL = 84, 640                 # the column of words: where it starts, how wide it is
OPEN = 15.2908/2/24.0               # half the camera's opening over its focal length: USD's standard opening, lens of 24 mm

def ease(x): x = min(max(x, 0.0), 1.0); return x*x*(3 - 2*x)
def seen(t, a, b=1e9, soft=0.5): return ease((t-a)/soft)*ease((b-t)/soft)
def rot(q, v): u = np.asarray(q[:3]); v = np.asarray(v, float); return v + 2*np.cross(u, np.cross(u, v) + q[3]*v)

# ---------------------------------------------------------------- a take
class Take:
    """The measured ports of a take, by the name after /Landing/, and where the camera and wheels were."""
    def __init__(self, path):
        self.path = str(path); rows = list(csv.reader(open(Path(path).with_suffix(".csv")))); names = [n.replace("/Landing/", "") for n in rows[0]]
        data = np.array([[float(v) if v else np.nan for v in r] for r in rows[1:]]); self.v = dict(zip(names, data.T)); self.sim = self.v["sim_s"]; self.tick = np.round(self.sim*60).astype(int); self.n = len(self.sim)
        self.cams, self.wheels, self.steps = {}, {}, []
        for line in open(self.path + ".log", errors="replace"):
            if "[rhai] [camera] " in line: a = line.split("[camera] ")[1].split(); self.cams[round(float(a[0])*60)] = (a[1], np.array([float(x) for x in a[2:8]]))
            elif "[rhai] [wheel] " in line: a = line.split("[wheel] ")[1].split(); self.wheels.setdefault(round(float(a[0])*60), {})[a[1]] = np.array([float(x) for x in a[2:]])
            elif "[rhai] [mission] " in line:
                m = re.search(r"\[mission\] ([\d.]+) s: (\w+)", line)
                if m: self.steps.append((float(m[1]), m[2]))
        self.step = dict((n, s) for s, n in reversed(self.steps))
    def at(self, sim): return int(min(max(np.searchsorted(self.sim, sim + 1e-4) - 1, 0), self.n-1))
    def get(self, name, i): return float(self.v[name][i])
    def calm(self, name, i, n=4):
        """Mean over a quarter of a second, for numbers people have to read."""
        return float(np.nanmean(self.v[name][max(i-n, 0):i+n+1]))
    def _near(self, table, i):                                                  # a picture shows the tick before its own time
        k = int(self.tick[i])
        for d in (-1, 0, -2, 1, -3, 2, -4, -5, -6):
            if k+d in table: return table[k+d]
    def camera(self, i): c = self._near(self.cams, i); return c and c[1]
    def wheel(self, i): return self._near(self.wheels, i) or {}
    def place(self, body, i): return np.array([self.get(f"{body}.position_{a}", i) for a in "xyz"])
    def turn(self, body, i): return np.array([self.get(f"{body}.quat_{a}", i) for a in "xyzw"])
    def on(self, body, p, i): return self.place(body, i) + rot(self.turn(body, i), p)
    def project(self, i, p):
        c = self.camera(i); eye, look = c[:3], c[3:]; f = look-eye; f = f/np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); d = np.asarray(p, float)-eye; z = d @ f
        return None if z < 0.1 else (W/2 + H/2*(d @ r)/z/OPEN, H/2 - H/2*(d @ u)/z/OPEN)

class Footage:
    """Pictures of a take in rising order, as cairo wants them; a picture asked for again is still there."""
    def __init__(self, take, size): self.take, self.size, self.p, self.i, self.pic = take, size, None, -1, None
    def picture(self, i):
        w, h = self.size
        if self.p is None or i < self.i or i > self.i + 240:
            self.close(); self.i = i-1
            self.p = subprocess.Popen(["ffmpeg", "-v", "fatal", "-ss", f"{max(i/FPS - 0.004, 0):.4f}", "-i", self.take.path, "-vf", f"scale={w}:{h}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "bgra", "-"], stdout=subprocess.PIPE, bufsize=w*h*4)
        while self.i < i:
            b = self.p.stdout.read(w*h*4)
            if len(b) < w*h*4: break                                            # past the end: the last picture stays
            self.pic = b; self.i += 1
        return self.pic
    def close(self):
        if self.p: self.p.kill(); self.p.stdout.close(); self.p.wait(); self.p = None

# ---------------------------------------------------------------- words
class Pen:
    def __init__(self, surface, scale): self.c = cairo.Context(surface); self.c.scale(scale, scale); self.scale = scale
    def face(self, size, weight="Regular"):
        self.c.select_font_face({"Regular": "Inter", "Medium": "Inter Medium", "Code": "Fira Mono"}[weight]); self.c.set_font_size(size)
    def ink(self, color, a=1.0): self.c.set_source_rgba(*color[:3], a)
    def _runs(self, s): return [(m[1] or m[2] or m[3], "sub" if m[1] else "sup" if m[2] else "") for m in re.finditer(r"_\{([^}]*)\}|\^\{([^}]*)\}|((?:(?!_\{|\^\{).)+)", s)]
    def width(self, s, size, weight="Regular"):
        w = 0
        for run, how in self._runs(s): self.face(size*(0.66 if how else 1), weight); w += self.c.text_extents(run).x_advance
        return w
    def text(self, x, y, s, size=26, a=1.0, color=WHITE, weight="Regular", anchor="l", steady=False, halo=0.0):
        """One line; _{below} and ^{above}. `steady`: all digits as wide as a 0, so that live numbers stand still."""
        if a <= 0.003: return x
        if steady: self.face(size, weight); wide = [self.c.text_extents("0" if k.isdigit() else k).x_advance for k in s]; total = sum(wide)
        else: total = self.width(s, size, weight)
        x -= {"l": 0, "m": total/2, "r": total}[anchor]; c = self.c
        if halo: self.plate(x - 10, y - size*0.95, total + 20, size*1.36, a*halo)
        def put(x, y, run): self.ink(color, a); c.move_to(x, y); c.show_text(run); c.new_path()
        if steady:
            for k, w in zip(s, wide): put(x + (w - c.text_extents(k).x_advance)/2, y, k); x += w
            return x
        for run, how in self._runs(s):
            self.face(size*(0.66 if how else 1), weight); put(x, y + {"sub": 0.17, "sup": -0.38, "": 0}[how]*size, run); x += c.text_extents(run).x_advance
        return x
    def spaced(self, x, y, s, size=15, a=1.0, color=SOFT, gap=2.0, anchor="l", weight="Medium"):
        if a <= 0.003: return
        self.face(size, weight); w = [self.c.text_extents(k).x_advance + gap for k in s]; x -= {"l": 0, "m": sum(w)/2, "r": sum(w)-gap}[anchor]
        for k, q in zip(s, w): self.ink(color, a); self.c.move_to(x, y); self.c.show_text(k); self.c.new_path(); x += q
    def lines(self, s, size, width, weight="Regular"):
        out = []
        for part in s.split("\n"):
            line = ""
            for word in part.split(" "):
                if line and self.width(line + " " + word, size, weight) > width: out.append(line); line = word
                else: line = (line + " " + word) if line else word
            out.append(line)
        return out
    def para(self, x, y, s, size=26, width=COL, a=1.0, color=SOFT, lead=1.42, weight="Regular"):
        for line in self.lines(s, size, width, weight): self.text(x, y, line, size, a, color, weight); y += size*lead
        return y
    # ------------------------------------------------------------ marks
    def plate(self, x, y, w, h, a): self.c.new_path(); self.round_box(x, y, w, h, 6); self.ink((0, 0, 0), a); self.c.fill()      # words read on flame and hull alike
    def round_box(self, x, y, w, h, r):
        c = self.c; c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2); c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
    TAGS = {"published": "PUBLISHED", "assumed": "ASSUMED", "computed": "COMPUTED"}
    def tag(self, x, y, kind, a=1.0):
        """Where a number comes from: filled is published, dashed is our assumption, thin is computed."""
        if a <= 0.003: return
        c = self.c; w, h = 116, 25; self.round_box(x, y-18, w, h, h/2)
        if kind == "published": self.ink(WHITE, a*0.95); c.fill()
        else:
            self.ink((0, 0, 0), a*0.35); c.fill_preserve(); self.ink(ORANGE if kind == "assumed" else WHITE, a); c.set_line_width(1.6)
            if kind == "assumed": c.set_dash([5, 3.5])
            c.stroke(); c.set_dash([])
        self.spaced(x+w/2, y-0.6, self.TAGS[kind], 12.5, a, (0, 0, 0) if kind == "published" else ORANGE if kind == "assumed" else WHITE, 0.8, "m")
    def facts(self, y, rows, t, t0, step=1.6, size=24, x=LEFT, width=COL, gap=14):
        """Rows of (kind, words), one after the other."""
        for k, (kind, words) in enumerate(rows):
            a = seen(t, t0 + k*step)
            if kind: self.tag(x, y, kind, a)
            y = self.para(x + (136 if kind else 0), y, words, size, width - (136 if kind else 0), a, WHITE, 1.32) + gap
        return y
    def formula(self, x, y, s, a=1.0, size=34):
        self.ink(ORANGE, a); self.c.rectangle(x, y - size*0.95, 3, size*1.35); self.c.fill(); self.text(x+20, y, s, size, a, WHITE)
    def scrim(self, a=0.82, wide=1050):
        g = cairo.LinearGradient(0, 0, wide, 0)
        for s, q in ((0, 1), (0.45, 0.88), (0.72, 0.5), (1, 0)): g.add_color_stop_rgba(s, 0, 0, 0, a*q)
        self.c.set_source(g); self.c.rectangle(0, 0, wide, H); self.c.fill()
    def dim(self, a): self.ink((0, 0, 0), a); self.c.rectangle(0, 0, W, H); self.c.fill()
    def line(self, pts, color=WHITE, a=1.0, width=2.0, dash=None, close=False):
        pts = [p for p in pts if p is not None]
        if len(pts) < 2 or a <= 0.003: return
        c = self.c; c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
        if close: c.close_path()
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_dash(dash or []); self.ink(color, a); c.set_line_width(width); c.stroke(); c.set_dash([])
    def dot(self, p, r, color=WHITE, a=1.0): self.c.arc(p[0], p[1], r, 0, math.tau); self.ink(color, a); self.c.fill()
    def arrow(self, a, b, color=ORANGE, alpha=1.0, width=7.0, dash=None):
        """From a to b, with a dark edge so that it reads on bright ground."""
        if a is None or b is None or alpha <= 0.003: return
        a, b = np.array(a), np.array(b); d = b-a; n = np.hypot(*d)
        if n < 4: return
        d = d/n; side = np.array([-d[1], d[0]]); head = min(width*3.4, n*0.55); neck = b - d*head; c = self.c; c.set_line_cap(cairo.LINE_CAP_BUTT)
        def shape(): c.move_to(*b); c.line_to(*(neck + side*head*0.46)); c.line_to(*(neck - side*head*0.46)); c.close_path()
        def shaft(w): c.move_to(*a); c.line_to(*(neck + d)); c.set_line_width(w)
        self.ink((0, 0, 0), 0.55*alpha); shaft(width+5); c.stroke(); shape(); c.set_line_width(5); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
        self.ink(color, alpha); shaft(width); c.set_dash(dash or []); c.stroke(); c.set_dash([]); shape(); c.fill()
    def force(self, take, i, at, vector, scale, label="", alpha=1.0, color=ORANGE, width=7.0, dash=None, side=1, big=26, small=""):
        """A vector of the simulation at a point of the simulation, `scale` metres long for each unit, drawn in perspective."""
        at = np.asarray(at, float); p, q = take.project(i, at), take.project(i, at + np.asarray(vector, float)*scale)
        if p is None or q is None: return
        self.arrow(p, q, color, alpha, width, dash)
        if label:
            x, y = q[0] + 26*side, q[1] + 8; anchor = "l" if side > 0 else "r"; wide = max(self.width(label, big, "Medium"), self.width(small, big*0.72) if small else 0) + 4
            self.plate(x - 12 if side > 0 else x - wide - 12, y - big*1.0, wide + 24, big*(2.42 if small else 1.4), 0.62*alpha); self.text(x, y, label, big, alpha, WHITE, "Medium", anchor, steady=True)
            if small: self.text(x, y + big*1.05, small, big*0.72, alpha, SOFT, "Regular", anchor)
    def centre(self, p, r=13, a=1.0):
        """The engineer's mark of a centre of mass."""
        if p is None: return
        c = self.c; c.new_path(); c.arc(p[0], p[1], r, 0, math.tau); self.ink(WHITE, a); c.fill_preserve(); self.ink((0, 0, 0), a); c.set_line_width(2); c.stroke()
        for k in (0, 2): c.move_to(*p); c.arc(p[0], p[1], r, k*math.pi/2, (k+1)*math.pi/2); c.close_path(); c.fill()
    def plot(self, x, y, w, h, xs, ys, upto, label, value, top=None, a=1.0, low=0.0, marks=(), level=None):
        """A line that is drawn as time goes by. xs, ys: all of it; `upto`: how far it has come."""
        if a <= 0.003: return
        top = top or float(np.nanmax(ys))*1.05; X = lambda v: x + w*(v-xs[0])/(xs[-1]-xs[0]); Y = lambda v: y + h - h*(v-low)/(top-low)
        self.ink((0, 0, 0), 0.30*a); self.c.rectangle(x, y, w, h); self.c.fill(); self.line([(x, y+h), (x+w, y+h)], GREY, 0.7*a, 1.2); self.spaced(x, y-14, label, 14, a, SOFT, 1.6); self.text(x+w, y-12, value, 25, a, WHITE, "Regular", "r", steady=True)
        if level: self.line([(x, Y(level[0])), (x+w, Y(level[0]))], ORANGE, 0.9*a, 1.4, [6, 5]); self.text(x+w-8, Y(level[0])-9, level[1], 16, a, ORANGE, "Regular", "r")
        for m, name in marks: self.line([(X(m), y), (X(m), y+h)], WHITE, 0.30*a, 1.0, [3, 5]); self.text(X(m)+7, y+19, name, 15, 0.8*a, SOFT)
        self.line([(X(p), Y(q)) for p, q in zip(xs[::3], ys[::3])], WHITE, 0.22*a, 1.6); k = int(np.searchsorted(xs, upto)); pts = [(X(p), Y(q)) for p, q in zip(xs[:k+1:2], ys[:k+1:2])]; self.line(pts, WHITE, a, 2.6)
        if pts: self.dot(pts[-1], 5.5, ORANGE, a)
    def head(self, t, number, kicker, title, end=1e9):
        a = seen(t, 0.15, end); self.spaced(LEFT, 108, f"{number}   {kicker}", 16, a, ORANGE, 2.6); y = 162
        for line in self.lines(title, 44, COL+60): self.text(LEFT, y, line, 44, a, WHITE); y += 54
        return y + 18
    def image(self, surface, x, y, w, h, a=1.0, crop=None):
        """A picture into a box; crop = (x, y, width, height) in its own pixels."""
        if a <= 0.003: return
        c = self.c; sx, sy, sw, sh = crop or (0, 0, surface.get_width(), surface.get_height()); c.save(); c.rectangle(x, y, w, h); c.clip(); c.translate(x, y); c.scale(w/sw, h/sh); c.set_source_surface(surface, -sx, -sy); c.get_source().set_filter(cairo.FILTER_GOOD); c.paint_with_alpha(a); c.restore()

def picture_of(a):
    """A cairo picture from an array: h x w grey, or h x w x 3 colour, 0 to 1."""
    a = np.asarray(a); a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a; h, w = a.shape[:2]; b = np.full((h, w, 4), 255, "u1"); b[..., :3] = (np.clip(a[..., ::-1], 0, 1)*255 + 0.5).astype("u1"); b = np.ascontiguousarray(b)
    s = cairo.ImageSurface.create_for_data(b, cairo.FORMAT_RGB24, w, h); KEEP.append(b); return s
KEEP = []

# ---------------------------------------------------------------- the ground's maps
def heights(name):
    raw = (ROOT/f".cache/terrain/{name}/materials/textures/heightmap.tif").read_bytes(); at = struct.unpack("<I", raw[4:8])[0]; t = {}
    for k in range(struct.unpack("<H", raw[at:at+2])[0]):
        tag, kind, count, v = struct.unpack("<HHI4s", raw[at+2+12*k:at+14+12*k]); size, code = {2: (1, "B"), 3: (2, "H"), 4: (4, "I"), 5: (8, "Q"), 12: (8, "d")}[kind]; data = v[:size*count] if size*count <= 4 else raw[struct.unpack("<I", v)[0]:][:size*count]; t[tag] = struct.unpack(f"<{count}{code}", data)
    n = t[256][0]; return np.frombuffer(b"".join(raw[a:a+b] for a, b in zip(t[273], t[279])), "<f8").reshape(n, n)
def shaded(h, step, azimuth=315.0, up=32.0, gain=1.0):
    gy, gx = np.gradient(h*gain, step); az, el = math.radians(azimuth), math.radians(up); s = (math.sin(az)*math.cos(el), math.cos(az)*math.cos(el), math.sin(el)); n = np.sqrt(gx*gx + gy*gy + 1)
    return np.clip((-gx*s[0] + gy*s[1] + s[2])/n, 0, 1)**0.9
