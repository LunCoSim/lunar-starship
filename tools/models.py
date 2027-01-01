"""Shapes of the ship, its cargo gear, the rover and the power station: what they look like. What they weigh and how
they move is in build_scenes.py. Every shape is a layer of its own in sim/components.

The ship follows the pictures SpaceX published in October 2025: plain white hull, landing engines set flush in a black
band, the cargo door above them, four slim legs in black recesses. Sizes that are not published are assumed (docs/MODEL.md).
"""
import math

from usd import Mesh, emissive, layer, looks, num, prim, surface, vec, xform

# ---------------------------------------------------------------- the ship: origin at the centre of mass, +Y the nose, garage to +X
STAND, R = 20.0, 4.5                 # centre of mass above the pads, hull radius
B, TOP = -17.0, 32.0                 # base of the hull and tip of the nose
DECK, LINTEL, DOOR = 15.2, 20.2, 38.0 # garage floor and top of its opening, half the opening (deg)
SHOULDER, BAND, BAND_TOP = 20.4, 12.1, 14.5 # where the nose begins to narrow; the black band of the landing engines
RCS = ((21.25, (52, 142, 218, 308)), (B+3.6, (66, 160, 200, 294)))     # attitude thrusters: height and angles of their blocks
JETS, JET_Y, CANT = 24, 13.4, 0.24    # landing engines: number, height of their ring, tilt outwards (rad)
JET_R = R + 0.12                     # radius of the ring where their gas comes out
LEG_AT = [45, 135, 225, 315]         # the cargo platform passes between the first and the last
E = 0.01

def rad(a): return math.radians(a)
def pol(r, a, y=0.0): return (r*math.cos(rad(a)), y, r*math.sin(rad(a)))
def ogive(y):
    long = TOP - SHOULDER; rho = (R*R + long*long)/(2*R); return max(E, math.sqrt(max(0, rho*rho - (y-SHOULDER)**2)) + R - rho) if y > SHOULDER else R
def run(y0, y1, n): return [(ogive(y0+(y1-y0)*i/n), y0+(y1-y0)*i/n) for i in range(n+1)]
def add(a, b, k=1.0): return tuple(a[i] + k*b[i] for i in range(3))
def unit(v): n = math.sqrt(sum(c*c for c in v)); return tuple(c/n for c in v)
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def lerp(a, b, f): return tuple(a[i] + (b[i]-a[i])*f for i in range(3))

# ---------------------------------------------------------------- pieces
def turned(m, a, b, profile, n=20):
    """A body of revolution along a → b: (distance along, radius). A repeated pair starts a new, sharp-edged piece."""
    ax = unit(add(b, a, -1)); u = unit(cross(ax, (0, 1, 0) if abs(ax[1]) < 0.9 else (1, 0, 0))); v = cross(ax, u); piece = []
    def flush():
        if len(piece) < 2: return
        pts = [tuple(a[i] + t*ax[i] + r*(math.cos(2*math.pi*j/n)*u[i] + math.sin(2*math.pi*j/n)*v[i]) for i in range(3)) for t, r in piece for j in range(n)]
        m.add(pts, [[k*n+j, k*n+(j+1) % n, (k+1)*n+(j+1) % n, (k+1)*n+j] for k in range(len(piece)-1) for j in range(n)])
    for q in profile:
        if piece and q == piece[-1]: flush(); piece = [q]
        else: piece.append(q)
    flush()
def corners(points): return [q for i, p in enumerate(points) for q in ([p] if i in (0, len(points)-1) else [p, p])]
def tube(m, a, b, r, n=14, r1=None):
    """A round bar with closed, sharp-edged ends."""
    l = math.dist(a, b); r1 = r if r1 is None else r1; turned(m, a, b, corners([(0, E/4), (0, r), (l, r1), (l, E/4)]), n)
def ring(m, y, r, h, out, n=72, a0=0.0, a1=2*math.pi):
    """A flat band round the ship's axis, standing `out` from radius r."""
    for p in (((r, y-h/2), (r+out, y-h/2)), ((r+out, y-h/2), (r+out, y+h/2)), ((r+out, y+h/2), (r, y+h/2))): m.lathe(list(p), n, a0, a1)
def bent(m, points, r, n=10):
    """A tube through points, with round joints."""
    for a, b in zip(points, points[1:]): tube(m, a, b, r, n)
    for p in points[1:-1]: ball(m, p, r, n)
def ball(m, c, r, n=12): turned(m, add(c, (0, -r, 0)), add(c, (0, r, 0)), [(r - r*math.cos(math.pi*i/8), max(E/4, r*math.sin(math.pi*i/8))) for i in range(9)], n)
def block(m, c, s, bevel=0.02, turn=None):
    """A box with bevelled edges. `turn` maps its points, for a box that is not square to the axes."""
    h = [q/2 for q in s]; e = min(bevel, 0.45*min(s)); at = {}; pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for face in range(3):
                    p = [sx*(h[0]-e), sy*(h[1]-e), sz*(h[2]-e)]; p[face] = (sx, sy, sz)[face]*h[face]
                    at[sx, sy, sz, face] = len(pts); pts.append(tuple(c[i] + p[i] for i in range(3)))
    f = []; sg = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    def key(axis, value, others, face): q = [0, 0, 0]; q[axis] = value; q[(axis+1) % 3], q[(axis+2) % 3] = others; return at[(*q, face)]
    for axis in range(3):
        for value in (-1, 1): f.append([key(axis, value, o, axis) for o in (sg if value > 0 else sg[::-1])])
        i, j = (axis+1) % 3, (axis+2) % 3
        for o in sg: f.append([key(axis, -1, o, i), key(axis, 1, o, i), key(axis, 1, o, j), key(axis, -1, o, j)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): f.append([at[sx, sy, sz, q] for q in range(3)])
    m.add([turn(p) for p in pts] if turn else pts, f)
def blister(m, a, y0, y1, w, d, r=R, blunt=False, n=10):
    """A fairing on the hull at angle `a`: tapered at both ends, or cut off at the lower one."""
    pts = []; rows = 14
    for i in range(rows+1):
        t = i/rows; y = y0 + (y1-y0)*t; k = math.sqrt(max(0, 1 - (max(0, t-0.35)/0.65)**2)) if blunt else math.sin(math.pi*t)**0.6 if 0 < t < 1 else 0
        for j in range(n+1):
            s = 2*j/n - 1; pts.append(pol(r - 0.02 + (d+0.02)*k*(1 - s**4)**0.5, a + math.degrees(s*w/2*(0.55+0.45*k)/r), y))
    m.add(pts, [[i*(n+1)+j, i*(n+1)+j+1, (i+1)*(n+1)+j+1, (i+1)*(n+1)+j] for i in range(rows) for j in range(n)])
    if blunt: m.add([pts[j] for j in range(n+1)], [list(range(n+1))])
def coil(m, y0, y1, r, wire, turns, n=8, at=(0, 0)):
    """A spring along Y."""
    steps = int(turns*14); pts = []
    for i in range(steps+1):
        a = 2*math.pi*turns*i/steps; c = (at[0] + r*math.cos(a), y0 + (y1-y0)*i/steps, at[1] + r*math.sin(a)); out = (math.cos(a), 0, math.sin(a))
        for j in range(n): b = 2*math.pi*j/n; pts.append(add(add(c, out, wire*math.cos(b)), (0, 1, 0), wire*math.sin(b)))
    m.add(pts, [[i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j] for i in range(steps) for j in range(n)])

class Parts:
    """Named meshes, each with its material."""
    def __init__(self): self.d = {}
    def __call__(self, name, mat, smooth=False): return self.d.setdefault(name, (Mesh(), mat, smooth))[0]
    def usd(self, L, extra=""): return "".join(m.usd(n, f"{L}/{mat}", s, extra) for n, (m, mat, s) in self.d.items())
    def model(self, P, shape_only=False):
        """`shape_only` says to LunCoSim that these parts of a vehicle touch nothing on purpose."""
        return mats(P, *dict.fromkeys(m for _, m, _ in self.d.values())) + self.usd(P + "/Looks", "bool physics:collisionEnabled = false\n" if shape_only else "")

# ---------------------------------------------------------------- what they are made of
def shaded(name, file, **inputs):
    """A material drawn by one of the twin's shaders, or LunCoSim's when `file` starts with lunco://."""
    values = "".join(f"color3f inputs:{k} = {vec(v)}\n" if isinstance(v, tuple) else f"float inputs:{k} = {num(v)}\n" for k, v in inputs.items())
    path = file if "://" in file else f"../shaders/{file}.wesl"
    return prim("Material", name, f"token outputs:surface.connect = <{{looks}}/{name}/Shader.outputs:surface>\n" + prim("Shader", "Shader",
        f'uniform token info:implementationSource = "sourceAsset"\nasset info:wesl:sourceAsset = @{path}@\n{values}token outputs:surface\n'))
def made(name, color, metallic=0.0, rough=0.6, wear=0.5, grain=0.15, dust=0.0, dust_y=0.0):
    return shaded(name, "lunco://shaders/worn_finish.wesl", base_color=color, roughness=rough, metallic=metallic, wear=wear, grain=grain, dust=dust, dust_y=dust_y)
MATS = dict(
    Hull=shaded("Hull", "hull", jet_y=JET_Y, base_y=B, jets=JETS, stain=0.45, base_color=(0.75, 0.75, 0.735)), Coat=made("Coat", (0.022, 0.022, 0.024), 0.1, 0.55, 0.35, 0.1), Strut=made("Strut", (0.05, 0.051, 0.055), 0.45, 0.42, 0.6), White=made("White", (0.76, 0.76, 0.74), rough=0.45, wear=0.25), Warm=made("Warm", (0.60, 0.59, 0.56), rough=0.6),
    Grey=made("Grey", (0.27, 0.28, 0.30), 0.35, 0.5), Dark=made("Dark", (0.035, 0.036, 0.04), 0.2, 0.5), Black=surface("Black", (0.008, 0.008, 0.009), 0.0, 0.9),
    Steel=made("Steel", (0.52, 0.53, 0.55), 0.8, 0.38, 0.6), Alloy=made("Alloy", (0.42, 0.44, 0.47), 0.75, 0.42, 0.6), Chrome=made("Chrome", (0.72, 0.73, 0.75), 0.95, 0.2, 0.3, 0.0), Pad=made("Pad", (0.40, 0.41, 0.43), 0.6, 0.5, 0.8, 0.3, 0.75, -STAND+0.35),
    Bell=made("Bell", (0.20, 0.17, 0.15), 0.9, 0.34, 0.9), Copper=made("Copper", (0.55, 0.30, 0.16), 0.9, 0.35), Foil=shaded("Foil", "lunco://shaders/mli_foil.wesl", foil_color=(0.80, 0.55, 0.17), shade_color=(0.40, 0.25, 0.07), crinkle=16.0, facet_depth=0.5, v_scale=0.6),
    Band=shaded("Band", "lunco://shaders/solar_cells.wesl", radius_m=R, cell_m=0.2, per_panel=6.0, seam_m=0.05), Cells=shaded("Cells", "lunco://shaders/solar_cells.wesl", cell_m=0.16, per_panel=5.0),
    Room=made("Room", (0.50, 0.51, 0.53), 0.1, 0.6), Safety=made("Safety", (0.80, 0.36, 0.02), 0.0, 0.5, 0.7), Cloth=made("Cloth", (0.09, 0.10, 0.12), 0.0, 0.9, 0.5, 0.9), Glass=surface("Glass", (0.01, 0.014, 0.02), 0.0, 0.08),
    Body=made("Body", (0.72, 0.72, 0.70), rough=0.45, wear=0.4, dust=0.55, dust_y=0.75), Under=made("Under", (0.16, 0.17, 0.18), 0.5, 0.5, dust=0.6, dust_y=0.8), Weave=shaded("Weave", "lunco://shaders/woven_tire.wesl"), Tread=made("Tread", (0.33, 0.33, 0.34), 0.7, 0.5, 0.9, 0.5),
    HotGas=shaded("HotGas", "hot_gas", chamber_m=0.45, bell_m=1.70, luminance=9000.0, **{f"glow{k:02d}": 300.0 for k in range(1, 25)}),
    Lamp=emissive("Lamp", (1.0, 0.86, 0.66), 8000.0), Window=emissive("Window", (1.0, 0.8, 0.5), 3500.0), Screen=emissive("Screen", (0.35, 0.75, 1.0), 2500.0), Blue=emissive("Blue", (0.25, 0.6, 1.0), 7000.0), RedLamp=emissive("RedLamp", (1.0, 0.05, 0.03), 20000.0), GreenLamp=emissive("GreenLamp", (0.05, 1.0, 0.25), 20000.0))
def mats(P, *names): return looks(P, *(MATS[n] for n in names))

# ---------------------------------------------------------------- the ship
def arc(cx, cy, rx, ry, a0, a1, n=12): return [(cx + rx*math.cos(rad(a0+(a1-a0)*i/n)), cy + ry*math.sin(rad(a0+(a1-a0)*i/n))) for i in range(n+1)]
# LunCo's wordmark: middle lines of its strokes, each letter in a box 1 wide and 1 high, and the dot after the O.
LETTERS = {"L": [[(0.04, 1.0), (0.04, 0.5)] + arc(0.5, 0.5, 0.46, 0.46, 180, 270)[1:] + [(0.96, 0.04)]], "U": [[(0.04, 1.0), (0.04, 0.5)] + arc(0.5, 0.5, 0.46, 0.46, 180, 360, 24)[1:] + [(0.96, 1.0)]],
    "N": [[(0.04, 0.0), (0.04, 0.5)] + arc(0.5, 0.5, 0.46, 0.46, 180, 0, 24)[1:] + [(0.96, 0.0)]], "C": [[(0.96, 0.96), (0.5, 0.96)] + arc(0.5, 0.5, 0.46, 0.46, 90, 270, 24)[1:] + [(0.96, 0.04)]],
    "O": [arc(0.5, 0.5, 0.46, 0.46, 0, 360, 48)]}
def lettering(m, text, a, top, size, w=0.115):
    """Letters down the hull, one under the other, middle at angle `a`, `size` wide."""
    at = lambda n, x, y: pol(R+0.018, a - math.degrees((x-0.5)*size/R), top - n*1.3*size - (1-y)*size)
    for n, ch in enumerate(text):
        for stroke in LETTERS[ch]:
            line = [stroke[0]]
            for p, q in zip(stroke, stroke[1:]):         # short steps, so that long strokes follow the round hull
                k = max(1, round(math.dist(p, q)/0.12)); line += [(p[0]+(q[0]-p[0])*i/k, p[1]+(q[1]-p[1])*i/k) for i in range(1, k+1)]
            edge = []; closed = math.dist(line[0], line[-1]) < 1e-6
            for i, p in enumerate(line):
                b, c = (line[-2], line[1]) if closed and i in (0, len(line)-1) else (line[max(i-1, 0)], line[min(i+1, len(line)-1)]); l = math.dist(b, c); nx, ny = -(c[1]-b[1])/l*w/2, (c[0]-b[0])/l*w/2
                for s in (-1, 1): edge.append(at(n, p[0]+s*nx, p[1]+s*ny))
            m.add(edge, [[2*i, 2*i+1, 2*i+3, 2*i+2] for i in range(len(line)-1)])
    m.add([at(len(text)-1, x, y) for x, y in arc(1.08, 0.92, 0.095, 0.095, 0, 360, 24)[:-1]], [list(range(24))])

def bell(k, at, y, exit_r, throat, length, skirt="Bell"):
    """An engine standing in the bay: head, manifolds, throat and nozzle, seen from below."""
    x, z = at; P = lambda q: (x, q, z)
    curve = [(length*t, throat + (exit_r-throat)*(1.55*t - 0.55*t*t)) for t in (i/12 for i in range(13))]
    nozzle = k("Nozzles", skirt, True); turned(nozzle, P(y+length), P(y), curve, 40); turned(nozzle, P(y+length), P(y), [(t, max(E, r-0.03)) for t, r in curve], 40)
    lip = k("Lips", "Steel", True); turned(lip, P(y), P(y+0.1), corners([(0, exit_r-0.035), (0, exit_r+0.02), (0.05, exit_r+0.02), (0.05, exit_r-0.03)]), 40)
    for t in (0.3, 0.55, 0.8): q = throat + (exit_r-throat)*(1.55*(1-t) - 0.55*(1-t)**2); turned(lip, P(y+length*t-0.02), P(y+length*t+0.02), corners([(0, q-0.01), (0, q+0.022), (0.04, q+0.018), (0.04, q-0.01)]), 40)
    head = k("Powerheads", "Steel", True); top = y + length; tube(head, P(top-0.02), P(top+0.5), throat*1.5, 20); tube(head, P(top+0.5), P(top+0.75), throat*0.9, 16)
    for a in (20, 200): o = pol(throat*2.6, a); tube(head, add(P(top-0.05), o), add(P(top+0.85), o), throat*0.85, 14); tube(head, add(P(top+0.3), o), P(top+0.35), throat*0.4, 10)
    for a in (110, 290): o = pol(throat*2.2, a); bent(k("Pipes", "Copper", True), [add(P(top+0.9), o), add(P(top+0.1), o), add(P(top-0.15), o, 0.7)], 0.035)

def leg(k, a):
    """What stays with the hull: the outer cylinder, two braces from the skirt, and the black recess the leg folds into. The piston and its foot are foot()."""
    foot = pol(8.4, a, -STAND+0.62); hip = pol(R+0.22, a, -10.2); knee = lerp(hip, foot, 0.60); dark = k("Legs", "Strut", True); steel = k("Braces", "Strut", True)
    # The black recess in the hull: narrow and round at the top, wider at the foot where it runs into the black skirt.
    coat = k("Recesses", "Coat", True); y0, y1 = B+1.75, -9.3; pts = []; rows, n = 40, 14
    for i in range(rows+1):
        y = y0 + (y1-y0)*i/rows; up = y1 - y; low = y - y0; w = 0.86 + 0.62*(1 - low/(y1-y0)) + 0.9*max(0, 1 - low/0.9)**2.2 - (0.55 - math.sqrt(max(0, 0.55**2 - (0.55-up)**2)) if up < 0.55 else 0)
        pts += [pol(R+0.014, a + math.degrees(w*(2*j/n-1)/R), y) for j in range(n+1)]
    coat.add(pts, [[i*(n+1)+j, i*(n+1)+j+1, (i+1)*(n+1)+j+1, (i+1)*(n+1)+j] for i in range(rows) for j in range(n)])
    l = math.dist(hip, knee); turned(dark, hip, knee, corners([(0, E), (0, 0.20), (0.35, 0.29), (l-0.45, 0.29), (l-0.45, 0.35), (l, 0.35), (l, 0.19)]), 28); ball(steel, hip, 0.27, 18)
    for t in (0.22, 0.5, 0.78): turned(k("LegBands", "Alloy", True), lerp(hip, knee, t), lerp(hip, knee, t+0.012), corners([(0, 0.28), (0, 0.305), (0.06, 0.305), (0.06, 0.28)]), 28)
    bent(k("Hoses", "Dark", True), [add(hip, pol(0.31, a-90)), add(knee, pol(0.39, a-90))], 0.035)
    for s in (-15, 15):
        root = pol(R+0.05, a+s, B+0.75); end = brace_end(hip, foot, root); tube(steel, root, end, 0.12, 16); ball(steel, root, 0.2); ball(steel, end, 0.17)

BRACE_AT, LEG_STROKE = 0.57, 0.8     # where the braces hold the cylinder, as a part of the way from hip to foot; travel of the piston (m)
def brace_end(hip, foot, root):
    """Where a brace from `root` holds the cylinder: on its outside, clear of the piston that slides within."""
    on = lerp(hip, foot, BRACE_AT); axis = [foot[i]-hip[i] for i in range(3)]; to = [root[i]-on[i] for i in range(3)]
    f = sum(p*q for p, q in zip(axis, to))/sum(p*p for p in axis); side = [p-f*q for p, q in zip(to, axis)]; n = math.hypot(*side); return tuple(on[i] + 0.37*side[i]/n for i in range(3))
def strut(a):
    """Hip, lower end of the cylinder and foot of the leg at `a` degrees."""
    foot, hip = pol(8.4, a, -STAND+0.62), pol(R+0.22, a, -10.2); return hip, lerp(hip, foot, 0.60), foot
def foot():
    """The piston and a dished foot on a ball joint, of the leg at 0 degrees. It slides into the cylinder of leg()."""
    P = "/Foot"; k = Parts(); hip, knee, foot = strut(0); dark = k("Boots", "Strut", True)
    tube(k("Pistons", "Chrome", True), lerp(hip, foot, 0.48), foot, 0.17, 24); tube(dark, lerp(knee, foot, 0.62), lerp(knee, foot, 0.97), 0.23, 22)
    pad = k("Pads", "Strut", True); y = -STAND; at = (foot[0], foot[2]); ball(k("Joints", "Chrome", True), foot, 0.27, 18)
    pad.lathe([(E, y+0.40), (0.34, y+0.40), (0.42, y+0.32)], 36, at=at); pad.lathe([(0.42, y+0.32), (0.85, y+0.17), (1.05, y+0.20)], 36, at=at); pad.lathe([(1.05, y+0.20), (1.10, y+0.16), (1.02, y+0.05), (0.8, y), (E, y)], 36, at=at)
    ribs = k("PadRibs", "Strut")
    for q in range(8): d = pol(1, 45*q); ribs.beam((at[0]+0.36*d[0], y+0.30, at[1]+0.36*d[2]), (at[0]+0.94*d[0], y+0.21, at[1]+0.94*d[2]), 0.035, 0.14)
    return layer("Foot", prim("Xform", "Foot", k.model(P)), "Piston and foot of a landing leg: shape only. Origin at the ship's centre of mass.")

# ---------------------------------------------------------------- a Raptor cut open: throat at Y = 0, gas downwards, the near half taken away
NOZZLE = dict(throat=0.234, ratio=34.34, chamber=0.45, bell=1.70)               # as in NozzleFlow.mo
def nozzle_r(x):
    """Inner radius `x` metres behind the throat: the wall NozzleFlow.mo has."""
    rt = NOZZLE["throat"]/2
    if x < 0: c = min(1, -x/0.30); return rt*(1 + 0.6*c*c*(3-2*c))
    b = min(1, x/NOZZLE["bell"]); return rt*(1 + (math.sqrt(NOZZLE["ratio"])-1)*(1.75*b - 0.75*b*b)*(1 - math.exp(-x/0.04)))
def nozzle():
    k = Parts(); xs = [-NOZZLE["chamber"] + NOZZLE["chamber"]*i/16 for i in range(16)] + [NOZZLE["bell"]*(i/60)**1.5 for i in range(61)]; wall = lambda x: 0.030 - 0.012*max(0, x)/NOZZLE["bell"]; back = (math.pi, 2*math.pi)
    k("Gas", "HotGas", True).lathe([(nozzle_r(x), -x) for x in xs], 72, *back); k("Shell", "Steel", True).lathe([(nozzle_r(x)+wall(x), -x) for x in reversed(xs)], 72, *back)
    cut = k("Cut", "White")
    for s in (-1, 1):                # the faces of the saw cut
        pts = [(s*(nozzle_r(x) + w), -x, 0.0) for x in xs for w in (0, wall(x))]; n = len(xs); cut.add(pts, [[2*i, 2*i+1, 2*i+3, 2*i+2] for i in range(n-1)])
    top = NOZZLE["chamber"]; r = nozzle_r(-top)
    cut.add([(-r-0.03, top, 0.0), (r+0.03, top, 0.0), (r+0.03, top+0.05, 0.0), (-r-0.03, top+0.05, 0.0)], [[0, 1, 2, 3]])
    head = k("Head", "Steel", True); head.lathe([(r+0.03, top), (r+0.03, top+0.05)], 48, *back); head.lathe([(r+0.03, top+0.05), (E, top+0.05)], 48, *back); k("Injector", "Copper", True).lathe([(E, top), (r, top)], 48, *back)
    hoops = k("Hoops", "Alloy", True)
    for x in (0.25, 0.5, 0.8, 1.15, 1.67): r = nozzle_r(x)+wall(x)-0.004; hoops.lathe([(r, -x-0.02), (r+0.03, -x-0.012), (r+0.03, -x+0.012), (r, -x+0.02)], 72, *back)
    return layer("Nozzle", prim("Xform", "Nozzle", k.model("/Nozzle")), "The engine of NozzleFlow.mo, cut open. Throat at Y = 0, the gas flows down.")

DOCK_AT, DOCK_Z = 270, 0.95          # side of the hull that docks for propellant (deg), half the width between drogues
DOCK_OUT = 0.30                      # how far the docking faces stand off the hull
DROGUES, COUPLINGS = (10.0, 20.0), (5.2, 22.9)       # heights above the base: two pairs of drogues; oxygen below, methane above, each just over the floor of a tanker's tank
def docking(k):
    """The gear that holds another ship and takes its propellant: four drogues, wide cones that catch a probe, and two
    couplings. SpaceX says that V3 ships carry four drogues and propellant connections on their back; places and sizes are assumed."""
    out = pol(1, DOCK_AT); side = pol(1, DOCK_AT+90); face = R + DOCK_OUT
    at = lambda y, x, r: add(add((0, y, 0), side, x), out, r)
    for h in DROGUES:
        for x in (-DOCK_Z, DOCK_Z):
            y = B + h; turned(k("DrogueRims", "Alloy", True), at(y, x, R-0.22), at(y, x, face), corners([(0, 0.62), (DOCK_OUT+0.12, 0.62), (DOCK_OUT+0.22, 0.55), (DOCK_OUT+0.22, 0.47)]), 36)
            turned(k("DrogueCones", "Steel", True), at(y, x, R-0.22), at(y, x, face), [(0.02, 0.10), (DOCK_OUT+0.22, 0.47)], 36)
            turned(k("DrogueSockets", "Black", True), at(y, x, R-0.22), at(y, x, face), [(0.021, E), (0.021, 0.11)], 24)
    for h, mat in zip(COUPLINGS, ("Steel", "Copper")):
        y = B + h; turned(k("CouplingRims" + mat, "White", True), at(y, 0, R-0.1), at(y, 0, face), corners([(0, 0.52), (DOCK_OUT, 0.52), (DOCK_OUT+0.1, 0.44), (DOCK_OUT+0.1, 0.30)]), 36)
        turned(k("Couplings" + mat, mat, True), at(y, 0, R-0.1), at(y, 0, face), corners([(0.2, E), (0.2, 0.30), (DOCK_OUT+0.1, 0.30)]), 36)

LEG_MESHES = ("Legs", "Braces", "LegBands", "Hoses")   # of leg(): what folds
def folded_leg(k, a):
    """A leg on the way to the Moon: piston pushed in, strut in its recess, foot upright against the hull. All of it stays above the
    ship's base, so that the ship stands on a booster."""
    hip, low = pol(R+0.22, a, -10.2), pol(R+0.24, a, B+1.95); dark = k("FoldedLegs", "Strut", True); l = math.dist(hip, low)
    turned(dark, hip, low, corners([(0, E), (0, 0.20), (0.35, 0.27), (l-0.45, 0.27), (l-0.45, 0.33), (l, 0.33), (l, 0.19)]), 28); ball(k("FoldedJoints", "Alloy", True), hip, 0.27, 18)
    for t in (0.22, 0.5, 0.78): turned(k("FoldedBands", "Alloy", True), lerp(hip, low, t), lerp(hip, low, t+0.014), corners([(0, 0.26), (0, 0.285), (0.06, 0.285), (0.06, 0.26)]), 28)
    c = pol(R+0.10, a, B+1.16); turned(k("FoldedFeet", "Strut", True), c, add(c, pol(1, a)), corners([(0, E), (0, 0.80), (0.06, 1.02), (0.14, 1.08), (0.18, 1.05), (0.22, 0.85), (0.34, 0.42), (0.40, 0.34), (0.40, E)]), 40)
    for s in (-15, 15): tube(k("FoldedBraces", "Strut", True), pol(R+0.14, a+s, B+0.75), pol(R+0.14, a+s*0.62, -10.9), 0.10, 14)
def ship_stowed():
    """The ship as it flies until its landing: legs folded, garage shut."""
    P = "/Ship"; k = Parts()
    for a in LEG_AT: folded_leg(k, a)
    # The parts' materials sit beside the ship's own, in a scope of their own.
    body = "".join(prim("", n, 'token visibility = "invisible"\n', over=True) for n in LEG_MESHES)
    body += prim("Xform", "Stowed", k.model(P + "/Stowed")) + "".join(prim("Xform", n, refs=f"@{f}.usda@</{n}>") for n, f in (("DoorSouth", "door_south"), ("DoorNorth", "door_north")))
    return layer("Ship", prim("Xform", "Ship", body, refs="@ship.usda@</Ship>"), "Lunar Starship with its legs folded and the garage shut: it fits on Super Heavy. Shape only; the rest is ship.usda.")

# ---------------------------------------------------------------- solar arrays for the way to the Moon
# Five, as in the pictures of 2023: each rolls out of a compartment under the crew cabin to some 18 m (docs/MODEL.md). The two
# beside the docking gear stay shut, for a ship that is docked stands in their way.
ARRAY_AT, ARRAY_OUT, ARRAY_Y, ARRAY_LONG, ARRAY_WIDE = (90, 162, 234, 306, 18), (90, 162, 18), 20.95, 18.0, 2.9
def arrays(k, out=ARRAY_OUT):
    """Blankets of cells that stand upright off the hull, each on a mast, with a spreader at its end."""
    for a in ARRAY_AT:
        side = pol(1, a+90); r = ogive(ARRAY_Y); at = lambda d, y, w=0.0: add(pol(r+d, a, ARRAY_Y+y), side, w)
        for w0, w1, y0, y1 in ((-1.6, 1.6, 0.30, 0.36), (-1.6, 1.6, -0.36, -0.30), (-1.6, -1.54, -0.36, 0.36), (1.54, 1.6, -0.36, 0.36)):       # frame of the compartment
            line = lambda y: [pol(ogive(ARRAY_Y+y)+0.025, a + math.degrees((w0 + (w1-w0)*i/12)/r), ARRAY_Y+y) for i in range(13)]; k("ArrayFrames", "Alloy").add(line(y0) + line(y1), [[i, i+1, 14+i, 13+i] for i in range(12)])
        if a not in out: continue
        tube(k("ArrayMasts", "Alloy", True), at(-0.25, 0), at(ARRAY_LONG, 0), 0.075, 12); tube(k("ArrayDrums", "White", True), at(0.55, -ARRAY_WIDE/2-0.05), at(0.55, ARRAY_WIDE/2+0.05), 0.17, 20)
        for y in (-ARRAY_WIDE/2, ARRAY_WIDE/2): tube(k("ArrayEdges", "Alloy", True), at(0.6, y), at(ARRAY_LONG, y), 0.016, 8)
        tube(k("ArrayEnds", "Alloy", True), at(ARRAY_LONG, -ARRAY_WIDE/2-0.05), at(ARRAY_LONG, ARRAY_WIDE/2+0.05), 0.06, 12)
        n = 10; step = (ARRAY_LONG-0.9)/n
        for i in range(n):
            x0, x1 = 0.75 + step*i, 0.75 + step*(i+1) - 0.05
            for y0, y1 in ((-ARRAY_WIDE/2+0.04, -0.10), (0.10, ARRAY_WIDE/2-0.04)):
                k("ArrayCells", "Cells").add([at(x0, y0, -0.02), at(x0, y1, -0.02), at(x1, y1, -0.02), at(x1, y0, -0.02)], [[0, 1, 2, 3]])
                k("ArrayBacks", "Warm").add([at(x0, y0), at(x1, y0), at(x1, y1), at(x0, y1)], [[0, 1, 2, 3]])
def ship_cruise():
    k = Parts(); arrays(k)
    return layer("Ship", prim("Xform", "Ship", prim("Xform", "Arrays", k.model("/Ship/Arrays")), refs="@ship_stowed.usda@</Ship>"), "Lunar Starship in space: as ship_stowed.usda, with three of its five solar arrays rolled out. Shape only.")

# ---------------------------------------------------------------- the ship cut open
# Two tanks under the garage's floor, as lowest point and height (m). They hold 1400 t at 3.6 to 1: 1099 t of oxygen, 304 t of methane.
TANK_R, LOX_TANK, CH4_TANK = 4.38, (-13.8, 16.0), (2.3, 11.9)
WHOLE = ("Nozzles", "Lips", "Powerheads")                       # parts that stay whole: the engines
def half(m):
    """What of a mesh has x < 0: the faces that the plane x = 0 crosses end there."""
    out, new = Mesh(), {}
    def point(key, p):
        if key not in new: new[key] = len(out.p); out.p.append(p)
        return new[key]
    for f in m.f:
        face = []
        for i, j in zip(f, f[1:] + f[:1]):
            a, b = m.p[i], m.p[j]
            if a[0] <= 0: face.append(point(i, a))
            if (a[0] <= 0) != (b[0] <= 0): t = a[0]/(a[0]-b[0]); face.append(point((min(i, j), max(i, j)), lerp(a, b, t)))
        if len(face) > 2: out.f.append(face)
    return out
def ship_cut():
    P = "/ShipCut"; k = ship_parts(); k.d = {n: v for n, v in k.d.items() if n not in LEG_MESHES}
    for a in LEG_AT: folded_leg(k, a)
    arrays(k, (162,)); wall = k("TankWalls", "Grey"); rings = k("TankRings", "Alloy"); edge = Mesh()
    wall.lathe([(R-0.09, B+2.0), (R-0.09, DECK-0.1)], 64)
    for y0, h in (LOX_TANK, CH4_TANK):
        for y in (y0-0.05, y0+h+0.05): wall.lathe([(TANK_R, y), (E, y)], 64); edge.add([(0, y-0.05, -TANK_R), (0, y+0.05, -TANK_R), (0, y+0.05, TANK_R), (0, y-0.05, TANK_R)], [[0, 1, 2, 3]])
        for q in range(1, int(h/2.2)+1): ring(rings, y0+2.2*q, TANK_R-0.13, 0.09, 0.15, 64)
    line = [(R, B), (R, SHOULDER)] + run(SHOULDER, TOP-0.1, 40)
    for s in (-1, 1):
        for (r0, y0), (r1, y1) in zip(line, line[1:]): edge.add([(0, y0, s*r0), (0, y1, s*r1), (0, y1, s*max(0, r1-0.10)), (0, y0, s*max(0, r0-0.10))], [[0, 1, 2, 3]])
    k.d = {n: (m if n in WHOLE else half(m), mat, s) for n, (m, mat, s) in k.d.items()}; k.d["CutEdge"] = (edge, "Steel", False); k.d = {n: v for n, v in k.d.items() if v[0].p}
    return layer("ShipCut", prim("Xform", "ShipCut", k.model(P)), "Lunar Starship cut open along its length: the half of ship_stowed.usda with x < 0, and its tanks. Shape only.")

def ship_solids():
    """What the contact solver has of the ship: convex pieces that follow the drawn hull. [(name, points, edges)] and [(name, from, to, radius)].
    The garage is a real room: floor, ceiling and a wall round the back, open at the door."""
    def rings(rows, a0=0.0, a1=360.0, n=24, inner=None):
        """Points of a turned piece, row by row (radius, height), and the edges worth drawing."""
        whole = a1-a0 > 359; m = n if whole else n+1; pts, edges = [], []
        for r, y in rows: pts += [pol(r, a0+(a1-a0)*j/n, y) for j in range(m)]
        for i in range(len(rows)): edges += [(i*m+j, i*m+(j+1) % m) for j in range(n)]
        for i in range(len(rows)-1): edges += [(i*m+j, (i+1)*m+j) for j in range(0, m, max(1, n//8))]
        return pts, edges
    out = [("Tank", *rings([(R, B), (R, DECK)]))]
    heights = [LINTEL, SHOULDER] + [SHOULDER+(TOP-SHOULDER)*q for q in (0.2, 0.4, 0.58, 0.74, 0.87, 0.96)]
    out.append(("Nose", *rings([(ogive(y), y) for y in heights] + [(0.05, TOP)])))
    n = 8; a0, step = DOOR, (360-2*DOOR)/n
    for i in range(n):               # the garage's wall, in eight bent plates
        a, b = a0+step*i, a0+step*(i+1); pts = [pol(r, q, y) for y in (DECK, LINTEL) for r in (4.32, R) for q in (a, (a+b)/2, b)]
        out.append((f"Garage{i}", pts, [(3, 4), (4, 5), (9, 10), (10, 11), (3, 9), (5, 11)]))
    for i in range(3):
        x, _, z = pol(1.05, 90+120*i); u, _, w = pol(2.85, 30+120*i)
        for name, x, z, y, r, l in ((f"Raptor{i}", x, z, B-0.35, 0.65, 0.35), (f"RaptorVac{i}", u, w, B-0.95, 1.18, 0.95)):
            pts, edges = rings([(r, y), (r*0.8, y+l)], n=12); out.append((name, [(q[0]+x, q[1], q[2]+z) for q in pts], edges))
    bars = []
    for i, a in enumerate(LEG_AT):   # the same places as in leg()
        foot, hip = pol(8.4, a, -STAND+0.62), pol(R+0.22, a, -10.2); knee = lerp(hip, foot, 0.60); bars.append((f"Leg{i}", hip, knee, 0.32))
        bars += [(f"Brace{i}{'ab'[k]}", pol(R+0.05, a+q, B+0.75), lerp(hip, foot, BRACE_AT), 0.12) for k, q in enumerate((-15, 15))]
    return out, bars

def ship_parts():
    k = Parts(); lo, hi = rad(DOOR), rad(360 - DOOR)
    hull = k("Hull", "Hull", True)
    hull.lathe([(R, B), (R, BAND)], 96); hull.lathe([(R, BAND_TOP), (R, DECK)], 96); hull.lathe([(R, DECK), (R, LINTEL)], 80, lo, hi); hull.lathe([(R, LINTEL), (R, SHOULDER)], 96)
    k("Nose", "Hull", True).lathe(run(SHOULDER, TOP-0.55, 34), 96)
    # The docking port at the tip, under its cover.
    port = k("Port", "Alloy", True); r = ogive(TOP-0.55); port.lathe([(r, TOP-0.55), (r+0.03, TOP-0.45)], 40); port.lathe([(r+0.03, TOP-0.45), (r*0.8, TOP-0.15), (r*0.4, TOP-0.03), (E, TOP)], 40)
    # A flat raceway down the back, the black skirt, the engine bay.
    race = k("Raceways", "White")
    for i in range(9): y0 = B + 2.4 + (BAND-B-3.0)*i/9; race.beam(pol(R+0.05, 180, y0), pol(R+0.05, 180, y0 + (BAND-B-3.0)/9 - 0.025), 0.75, 0.14)
    base = k("BaseRing", "Coat", True)
    for q in (((R, B), (R+0.06, B)), ((R+0.06, B), (R+0.06, B+0.35)), ((R+0.06, B+0.35), (R, B+0.45))): base.lathe(list(q), 96)
    shield = k("HeatSkirt", "Coat", True); shield.lathe([(R+0.016, B+0.45), (R+0.016, B+1.80)], 96)
    bay = k("Bay", "Dark", True); bay.lathe([(E, B+3.1), (2.2, B+2.95), (3.6, B+2.3), (R-0.10, B+1.1)], 64); bay.lathe([(R-0.10, B+1.1), (R-0.10, B)], 64); bay.lathe([(R-0.10, B), (R, B)], 96)
    for q in range(12): k("BayRibs", "Grey").beam(pol(R-0.13, 15+30*q, B+0.05), pol(3.3, 15+30*q, B+2.4), 0.07, 0.16)
    for i in range(3):
        x, _, z = pol(1.05, 90+120*i); bell(k, (x, z), B-0.35, 0.65, 0.12, 1.55)
        x, _, z = pol(2.85, 30+120*i); bell(k, (x, z), B-0.95, 1.18, 0.14, 2.55)
    # The landing engines: behind each opening of the black band a nozzle, cut off flush with the hull. It blows down and a
    # little outwards, so the cut is a tall oval. White strips part the band into six.
    coat = k("JetBand", "Coat", True); lip = k("JetNozzles", "Strut", True); deep = k("JetBells", "Coat", True); hoops = k("JetHoops", "Alloy", True); dark = k("JetThroats", "Black", True); rims = k("JetRims", "Alloy", True); step = 360/JETS
    oval = lambda i, t, f, out: pol(R+out, step*i + math.degrees(0.29*f*math.cos(t)/R), JET_Y-0.12 + 0.66*f*math.sin(t))
    def between(mesh, a, b): mesh.add(a + b, [[j, (j+1) % 40, 40+(j+1) % 40, 40+j] for j in range(40)])
    for i in range(JETS):
        gap = lambda side: 2.6 if (i + (side > 0)) % 4 == 2 else 0.0       # the last of four and the first of the next: a strip of hull between them
        a0, a1 = step*(i-0.5) + gap(-1), step*(i+0.5) - gap(1); edge = []; ts = [2*math.pi*j/40 for j in range(40)]
        for t in ts:                 # from the middle of the opening straight out to the edge of its panel
            c, q = math.cos(t), math.sin(t); wide = math.radians(a1-step*i if c > 0 else step*i-a0)*R; high = (BAND_TOP-JET_Y+0.12) if q > 0 else (JET_Y-0.12-BAND); f = min(wide/max(abs(c), 1e-6), high/max(abs(q), 1e-6))
            edge.append([f*c, f*q])
        for x in (math.radians(a0-step*i)*R, math.radians(a1-step*i)*R):               # the panel's four corners: the nearest point moves there
            for y in (BAND-JET_Y+0.12, BAND_TOP-JET_Y+0.12): edge[min(range(40), key=lambda j: math.dist(edge[j], (x, y)))] = [x, y]
        edge = [pol(R, step*i + math.degrees(x/R), JET_Y-0.12 + y) for x, y in edge]
        between(coat, edge, [oval(i, t, 1.0, 0.0) for t in ts]); between(rims, [oval(i, t, 1.10, 0.012) for t in ts], [oval(i, t, 1.0, 0.012) for t in ts])
        neck = [add(pol(R-0.50 + 0.10*math.sin(t), step*i, JET_Y+0.52 + 0.04*math.sin(t)), pol(1, step*i+90), 0.10*math.cos(t)) for t in ts]; skin = [oval(i, t, 1.0, 0.0) for t in ts]
        for f in (0.12, 0.26, 0.42, 0.60, 0.80, 1.0):       # a bell: wide at once behind its edge, narrow at the throat
            deeper = [lerp(oval(i, t, 1.0, 0.0), q, f) for t, q in zip(ts, neck)]; deeper = [add(q, pol(1, step*i), -0.16*math.sin(math.pi*f)) for q in deeper]
            between(lip if f < 0.2 else deep if f < 0.7 else dark, skin, deeper); skin = deeper
            if f in (0.12, 0.26, 0.42, 0.60):                          # cooling hoops: they show how deep it goes
                inner = [add(q, pol(1, step*i), 0.012) for q in deeper]; m0 = [sum(q[j] for q in inner)/40 for j in range(3)]; between(hoops, inner, [lerp(q, m0, 0.045) for q in inner])
        dark.add(neck, [list(range(40))])
        for side, a in ((-1, a0), (1, a1)):
            if gap(side): hull.lathe([(R, BAND), (R, BAND_TOP)], 4, *sorted((rad(a), rad(step*(i+0.5*side)))))
    # Attitude thrusters in four pairs of blocks, antennas, cameras and lamps.
    for y, at in RCS:
        for a in at:
            r = ogive(y); block(k("Thrusters", "Alloy"), (0, 0, 0), (0.2, 0.5, 0.62), 0.05, lambda p, r=r, a=a, y=y: add(add(pol(r+0.06+p[0], a), pol(1, a+90), p[2]), (0, y+p[1], 0)))
            for s in (-0.18, 0.18): c = add(pol(r+0.14, a, y), pol(1, a+90), s); tube(dark, c, add(c, pol(0.045, a)), 0.065, 14)
    for a in (60, 120, 195, 285): y = 24.2; r = ogive(y); block(k("Antennas", "Warm"), (0, 0, 0), (0.05, 0.62, 0.42), 0.02, lambda p, a=a, r=r: add(add(pol(r+0.01+p[0]-0.17*p[1], a), pol(1, a+90), p[2]), (0, 24.2+p[1], 0)))
    garage(k)
    # The flight deck's windows: a row of eleven.
    for i in range(11):
        a = (i-5)*6.4; y = 22.75
        for name, mat, w, h, out in (("WindowFrames", "Dark", 0.215, 0.43, 0.010), ("Windows", "Window", 0.17, 0.375, 0.022)):
            oval = [(w*math.copysign(abs(math.cos(t))**0.45, math.cos(t)), h*math.copysign(abs(math.sin(t))**0.45, math.sin(t))) for t in (2*math.pi*j/32 for j in range(32))]
            k(name, mat).add([add(pol(ogive(y+dy)+out, a, y+dy), pol(1, a+90), dw) for dw, dy in oval], [list(range(32))])
    lettering(k("Lettering", "Dark"), "LUNCO", 72, 4.4, 1.95); lettering(k("LetteringBack", "Dark"), "LUNCO", 303, 4.4, 1.95)      # towards the last picture
    for a in LEG_AT: leg(k, a)
    docking(k)
    for a, y, name, mat in ((90, 11.2, "RedLight", "RedLamp"), (270, 11.2, "GreenLight", "GreenLamp")): ball(k(name, mat, True), pol(R+0.10, a, y), 0.09); tube(k("LampBases", "Alloy", True), pol(R-0.02, a, y), pol(R+0.07, a, y), 0.12)
    return k
def ship():
    P = "/Ship"; k = ship_parts(); return layer("Ship", prim("Xform", "Ship", k.model(P)), "Lunar Starship: shape only. Origin at the centre of mass, +Y the nose, garage to +X. After public renderings of the lunar lander; sizes are assumed (docs/MODEL.md).")

def garage(k):
    """Room for the cargo behind the doors: insulated wall with frames, floor with tie-down rails, lamps, stowed crates."""
    lo, hi = rad(DOOR), rad(360 - DOOR); W = 4.32
    k("GarageWall", "Room", True).lathe([(W, DECK), (W, LINTEL)], 64, lo, hi); ribs = k("GarageFrames", "Alloy")
    for a in range(50, 311, 20): ribs.beam(pol(W-0.05, a, DECK), pol(W-0.05, a, LINTEL), 0.09, 0.10)
    for y in (DECK+1.6, DECK+3.4): ring(ribs, y, W-0.09, 0.08, 0.08, 64, lo, hi)
    floor = k("GarageFloor", "Grey"); floor.lathe([(E, DECK-0.02), (R-0.02, DECK-0.02)], 64); k("GarageCeiling", "Dark").lathe([(E, LINTEL), (R-0.02, LINTEL)], 64)
    for z in (-1.35, 1.35): k("TieRails", "Steel").box((-0.2, DECK-0.022, z), (7.0, 0.05, 0.10))      # flush with the floor: the platform hangs 2 cm over it
    # Rails of the gantry hang under the ceiling, lamps between them; none share a face.
    rails = k("GantryRails", "Steel")
    for z in (-2.35, 2.35): rails.box((0.075, LINTEL-0.045, z), (6.85, 0.05, 0.24)); rails.box((0.075, LINTEL-0.145, z), (6.85, 0.15, 0.03)); rails.box((0.075, LINTEL-0.235, z), (6.85, 0.03, 0.20))
    for z in (-1.0, 1.0): block(k("LampBoxes", "White"), (0.2, LINTEL-0.07, z), (4.6, 0.10, 0.34)); k("GarageLamps", "Lamp").box((0.2, LINTEL-0.135, z), (4.4, 0.02, 0.22))
    crates = k("Crates", "White"); straps = k("Straps", "Safety")
    for a, y, s in ((165, 0.55, (0.8, 1.0, 1.2)), (165, 1.62, (0.7, 0.9, 1.1)), (195, 0.55, (0.8, 1.0, 1.2)), (195, 1.52, (0.7, 0.7, 1.1)), (143, 0.45, (0.7, 0.8, 0.9)), (217, 0.45, (0.7, 0.8, 0.9))):
        turn = lambda p, a=a, y=y: add(add(pol(W-0.62+p[0], a), pol(1, a+90), p[2]), (0, DECK+y+p[1], 0)); block(crates, (0, 0, 0), s, 0.05, turn)
        for z in (-0.28, 0.28): block(straps, (0, 0, z*s[2]), (s[0]+0.02, s[1]+0.02, 0.05), 0.005, turn)
    for z in (-1.0, 1.0): tube(k("GasBottles", "Copper", True), (-3.4, DECK+0.15, 2.05*z), (-3.4, DECK+1.6, 2.05*z), 0.2, 20)
    frame = k("DoorFrame", "Safety")
    # The frame stays inside 4.52 m, so that the leaves pass over it on their way round the hull.
    for s in (-1, 1): block(frame, (0, 0, 0), (0.14, LINTEL-DECK+0.2, 0.14), 0.01, lambda p, s=s: add(add(pol(R-0.05+p[0], s*DOOR), pol(1, s*DOOR+90), p[2]), (0, (DECK+LINTEL)/2+p[1], 0)))
    for y in (DECK-0.06, LINTEL+0.06): ring(frame, y, R-0.03, 0.12, 0.05, 40, rad(-DOOR), rad(DOOR))

def door(name, s):
    """One leaf of the garage door, which slides round the hull: the ship's own frame."""
    P = "/" + name; gap = math.degrees(0.006/R); a0, a1 = (gap, DOOR+1) if s > 0 else (-DOOR-1, -gap); k = Parts()       # 12 mm for the seal between the leaves
    leaf = k("Leaf", "Hull", True); q0, q1 = rad(a0), rad(a1)
    leaf.lathe([(R+0.15, DECK-0.02), (R+0.15, LINTEL+0.02)], 24, q0, q1); k("Inside", "Room", True).lathe([(R+0.09, DECK-0.02), (R+0.09, LINTEL+0.02)], 24, q0, q1)
    rim = k("Rim", "Alloy")
    for y in (DECK-0.02, LINTEL+0.02): ring(rim, y, R+0.085, 0.06, 0.075, 24, q0, q1)
    for f in (0.0, 1.0): block(rim, (0, 0, 0), (0.07, LINTEL-DECK, 0.06), 0.008, lambda p, a=a0+(a1-a0)*f+(1-2*f)*math.degrees(0.032/(R+0.122)): add(add(pol(R+0.122+p[0], a), pol(1, a+90), p[2]), (0, (DECK+LINTEL)/2+p[1], 0)))
    grip = k("Handles", "Safety")           # flat on the leaf: the low Sun would draw a ragged shadow of a bow handle
    for y in (DECK+1.55, DECK+3.45): block(grip, (0, 0, 0), (0.016, 0.5, 0.07), 0.004, lambda p, y=y, a=a0+(a1-a0)*(0.10 if s > 0 else 0.90): add(add(pol(R+0.155+p[0], a), pol(1, a+90), p[2]), (0, y+p[1], 0)))
    return layer(name, prim("Xform", name, k.model(P)), "A leaf of the garage door.")

# ---------------------------------------------------------------- cargo gear
PLAT = (4.4, 4.3)                    # platform, along X and Z
HOME = 1.62                          # its middle from the ship's axis when stowed
ROPE = 0.03                          # radius of the hoist ropes
RAMP_X, RAMP_L, RAMP_KG = 2.26, 3.0, 110   # hinge of the ramp from the platform's middle, its length and mass
def ibeam(m, a, b, h, w, t=0.025):
    """A rolled beam along X or Z."""
    x = abs(b[0]-a[0]) > abs(b[2]-a[2]); c = lerp(a, b, 0.5); l = math.dist(a, b); size = lambda q, u: (l, q, u) if x else (u, q, l)
    for y in (-h/2+t/2, h/2-t/2): m.box((c[0], c[1]+y, c[2]), size(t, w))
    m.box(c, size(h-2*t, t))
def gantry():
    k = Parts(); y = LINTEL - 0.5; beams = k("Beams", "Safety"); cross = k("Cross", "Alloy")
    for z in (-2.35, 2.35):
        ibeam(beams, (-5.0, y, z), (2.1, y, z), 0.34, 0.2)      # its tail stays inside the hull when stowed
        for x in (-4.85, -3.95, -1.0):       # trolleys: wheels on the rail's lower flange, cheeks round it down to the beam
            for q in (-1, 1): tube(k("Rollers", "Chrome", True), (x, y+0.327, z+q*0.03), (x, y+0.327, z+q*0.12), 0.045, 16); cross.box((x, y+0.255, z+q*0.125), (0.16, 0.25, 0.012)); cross.box((x, y+0.145, z+q*0.112), (0.16, 0.03, 0.04))
        for x in (-2.0, 2.0): sheave(k, (x, y-0.02, z*0.905)); cross.box((x, y-0.02, z*0.95), (0.10, 0.2, 0.12))
    for x in (2.0, -0.4, -2.8, -4.85): ibeam(cross, (x, y, -2.25), (x, y, 2.25), 0.22, 0.14)
    for a, b in (((2.0, -2.2), (-0.4, 2.2)), ((-0.4, 2.2), (-2.8, -2.2)), ((-2.8, -2.2), (-4.85, 2.2))): cross.beam((a[0], y, a[1]), (b[0], y, b[1]), 0.05)
    for z in (-1, 1):                # the winch: drum wound with rope, motor, gearbox
        tube(k("Drums", "Steel", True), (-1.6, y+0.02, z*1.75), (-1.6, y+0.02, z*0.75), 0.13, 24)
        for q in (0.72, 1.78): tube(k("Flanges", "Dark", True), (-1.6, y+0.02, z*q-0.02), (-1.6, y+0.02, z*q+0.02), 0.2, 28)
        tube(k("Motors", "White", True), (-1.6, y+0.02, z*0.64), (-1.6, y+0.02, z*0.2), 0.12, 20); block(k("Gearboxes", "Dark"), (-1.6, y+0.02, z*0.68), (0.3, 0.3, 0.1))
    for z in (-1.7, 1.7): block(k("FloodBoxes", "Dark"), (1.84, y-0.13, z), (0.30, 0.10, 0.52)); k("Flood", "Lamp").box((1.84, y-0.19, z), (0.24, 0.02, 0.46))
    return layer("Gantry", prim("Xform", "Gantry", k.model("/Gantry")), "The frame that carries the cargo platform out of the garage. Heights are the ship's; X from the platform's middle.")
def sheave(k, c): turned(k("Sheaves", "Chrome", True), add(c, (0, 0, -0.05)), add(c, (0, 0, 0.05)), corners([(0, E), (0, 0.13), (0.05, 0.10), (0.10, 0.13), (0.10, E)]), 24)

def platform():
    k = Parts(); X, Z = PLAT; y = -0.10; deck = k("Deck", "Grey"); deck.box((0, -0.02, 0), (X-0.1, 0.04, Z-0.1)); frame = k("Frame", "Safety"); under = k("Joists", "Alloy")
    for z in (-Z/2+0.05, Z/2-0.05): ibeam(frame, (-X/2, y, z), (X/2, y, z), 0.2, 0.1)
    for x in (-X/2+0.05, X/2-0.05): ibeam(frame, (x, y, -Z/2+0.1), (x, y, Z/2-0.1), 0.2, 0.1)
    for i in range(7): ibeam(under, (-1.8+0.6*i, -0.11, -Z/2+0.1), (-1.8+0.6*i, -0.11, Z/2-0.1), 0.14, 0.07, 0.012)
    for i in range(11):                # black on orange along the edges
        slant = lambda p, x=-2.0+0.4*i: (x + p[0] + 0.5*p[1], y + p[1], p[2])
        for s in (-1, 1): block(k("Stripes", "Black"), (0, 0, s*(Z/2+0.003)), (0.13, 0.196, 0.012), 0.002, slant)
    tread = k("Tread", "Steel")
    for i in range(20): tread.box((-1.96+0.206*i, 0.003, 0), (0.035, 0.006, Z-0.5))
    for z in (-1.45, 1.45): k("Guides", "Safety").box((0, 0.004, z), (X-0.3, 0.007, 0.07))      # the way the wheels must keep to
    posts = k("Posts", "Steel", True)
    for x in (-X/2+0.1, X/2-0.1):
        for z in (-Z/2+0.02, Z/2-0.02): tube(posts, (x, -0.02, z), (x, 1.15, z), 0.045); ball(posts, (x, 1.15, z), 0.07); block(k("Shoes", "Dark"), (x, 0.05, z), (0.18, 0.1, 0.14))
    for z in (-Z/2+0.02, Z/2-0.02):
        for q in (0.55, 1.08): tube(posts, (-X/2+0.1, q, z), (X/2-0.1, q, z), 0.024, 10)
        for x in (-1.05, 0.0, 1.05): tube(posts, (x, 0, z), (x, 1.08, z), 0.024, 10)
    for z in (-1, 1):
        for x in (-1.6, -0.53, 0.53, 1.6): block(k("LightBoxes", "Dark"), (x, -0.1, z*(Z/2+0.015)), (0.40, 0.11, 0.05)); k("EdgeLights", "Blue").box((x, -0.1, z*(Z/2+0.045)), (0.34, 0.05, 0.015))
    return layer("Platform", prim("Xform", "Platform", k.model("/Platform")), "The cargo platform: origin in the middle of its upper face.")

def ramp():
    """Hinge at the origin, upright. The face towards the ship, x = 0, is the one that gets driven on."""
    k = Parts(); L = RAMP_L; k("Plate", "Grey").box((0.012, L/2, 0), (0.02, L-0.02, 2.8)); t = k("Tread", "Steel"); e = k("Edge", "Safety")
    for i in range(14): t.box((-0.002, 0.15+0.2*i, 0), (0.008, 0.035, 2.6))
    for z in (-1.4, 1.4): e.box((0.02, L/2-0.12, z), (0.09, L-0.25, 0.05))
    for z in (-0.9, -0.3, 0.3, 0.9): k("Stringers", "Alloy").box((0.045, L/2-0.2, z), (0.05, L-0.5, 0.05))
    for z in (-1.15, -0.4, 0.4, 1.15): tube(k("Hinge", "Chrome", True), (0.02, 0, z-0.12), (0.02, 0, z+0.12), 0.03, 14)
    return layer("Ramp", prim("Xform", "Ramp", k.model("/Ramp")), "The ramp of the cargo platform: hinge at the origin, upright.")

# ---------------------------------------------------------------- the power station
# Each wing 1.6 m wide: the folded station has to pass between the hoist ropes with a hand's width to spare.
WING, WING_L, GAP, STAGES, STAGE_H, STAGE_UP = 1.6, 9.5, 0.26, 5, 2.2, 2.05
HALF = GAP + WING                    # from the mast to the end of the boom
assert HALF < PLAT[1]/2 - 0.02 - ROPE - 0.2, "the folded station must clear the hoist ropes by 20 cm"
ROLL = math.sqrt(0.06**2 + WING_L*0.006/math.pi)      # a blanket 6 mm thick with its cells and padding, wound on a 12 cm core
FOOT0, SOCKET, HEAD0 = -ROLL-0.06, 0.9, 0.9 + STAGE_H + 0.12     # lower bar below the head; foot and head of the stowed mast
def station_parts(P):
    """Shapes of the power station, each in the frame of the body that carries it: {body: usd}."""
    k = Parts(); block(k("Case", "White"), (0, 0.70, 0), (1.5, 0.56, 0.60), 0.045); block(k("Blanket", "Foil", False), (0, 0.33, 0), (1.44, 0.20, 0.55), 0.03)
    legs = k("Legs", "Alloy", True)
    for x in (-0.62, 0.62):
        for z in (-1, 1): tube(legs, (x, 0.30, 0.2*z), (x, 0.06, 0.46*z), 0.028, 12)
        block(k("Skids", "Pad"), (x, 0.03, 0), (0.18, 0.06, 1.1), 0.02)
    for i in range(16): k("Radiator", "Warm").box((-0.56+0.075*i, 0.70, -0.325), (0.012, 0.44, 0.06))
    for x in (-0.62, 0.62):          # corner guards and lifting eyes
        for z in (-0.25, 0.25): block(k("Guards", "Alloy"), (x*1.17, 0.70, z), (0.07, 0.60, 0.09), 0.02); turned(k("Eyes", "Chrome", True), (x, 0.985, z-0.012), (x, 0.985, z+0.012), corners([(0, 0.022), (0, 0.05), (0.024, 0.05), (0.024, 0.022)]), 16)
    for i in range(9): block(k("StripesA", "Safety") if i % 2 else k("StripesB", "Dark"), (-0.32+0.08*i, 0.45, 0.304), (0.08, 0.05, 0.006), 0.002)
    for x in (-0.45, 0.0, 0.45): k("PanelLines", "Dark").box((x, 0.70, 0.301), (0.008, 0.46, 0.004))
    block(k("Controls", "Dark"), (0.52, 0.76, 0.31), (0.26, 0.30, 0.03), 0.01); k("Lamp", "GreenLamp").box((0.60, 0.86, 0.33), (0.05, 0.03, 0.01)); k("Screen", "Screen").box((0.50, 0.74, 0.33), (0.14, 0.09, 0.01))
    for x in (-0.45, -0.25, -0.05): tube(k("Sockets", "Chrome", True), (x, 0.55, 0.29), (x, 0.55, 0.345), 0.045, 18)
    for x in (-0.68, 0.68): bent(k("Grips", "Safety", True), [(x, 0.97, -0.18), (x, 1.07, -0.18), (x, 1.07, 0.18), (x, 0.97, 0.18)], 0.018)
    tube(k("Socket", "Dark", True), (0, 0.96, 0), (0, 1.10, 0), 0.25, 32)
    # The mast: five tubes one in another, a collar round the top of each.
    stages = []
    for i in range(STAGES):
        r = 0.17 - 0.027*i; m = Mesh(); turned(m, (0, 0.02*i, 0), (0, STAGE_H, 0), corners([(0, r-0.012), (0, r), (STAGE_H-0.02*i, r), (STAGE_H-0.02*i, r-0.012)]), 32)
        c = Mesh(); top = STAGE_H - 0.09; turned(c, (0, top, 0), (0, top+0.09, 0), corners([(0, r), (0, r+0.013), (0.09, r+0.013), (0.09, r-0.012)]), 32)
        stages.append(m.usd("Tube", P + "/Looks/Alloy", True) + c.usd("Collar", P + "/Looks/Dark", True))
    # Wings hang from the boom at the mast's head: modelled at full length below y = 0, and scaled by how far they are out.
    wing = Mesh(); edge = Mesh(); L = WING_L
    for s in (-1, 1):
        c = s*(GAP + WING/2); wing.box((c, -L/2, 0), (WING, L, 0.012))
        for q in (-1, 1): edge.box((c+q*(WING/2+0.012), -L/2, 0), (0.024, L, 0.03))
    boom = Mesh(); caps = Mesh(); hub = Mesh(); foot = Mesh(); fcaps = Mesh()
    for s in (-1, 1):                # the drums the blankets are wound on
        tube(boom, (s*GAP, 0, 0), (s*HALF, 0, 0), ROLL, 32)
        for x in (GAP-0.015, HALF): tube(caps, (s*x, 0, 0), (s*(x+0.02), 0, 0), ROLL+0.02, 32)
        tube(foot, (s*GAP, 0, 0), (s*HALF, 0, 0), 0.032, 16); block(fcaps, (s*(GAP+0.02), 0, 0), (0.06, 0.08, 0.08), 0.01); block(fcaps, (s*(HALF-0.02), 0, 0), (0.06, 0.08, 0.08), 0.01)
    block(hub, (0, 0.0, 0), (0.46, 0.17, 0.22), 0.03); tube(hub, (0, 0.08, 0), (0, 0.24, 0), 0.03, 14); fbar = Mesh(); tube(fbar, (-GAP, 0, 0.22), (GAP, 0, 0.22), 0.022, 12)      # it passes in front of the mast
    for s in (-1, 1): fbar.beam((s*GAP, 0, 0.23), (s*GAP, 0, 0), 0.03)
    tip = Mesh(); ball(tip, (0, 0.27, 0), 0.05)
    out = {"Base": mats(P, "White", "Foil", "Alloy", "Pad", "Warm", "Dark", "GreenLamp", "Screen", "Chrome", "Safety") + k.usd(P + "/Looks") + prim("Xform", "Stage1", xform((0, SOCKET, 0)) + stages[0])}
    for i in range(1, STAGES): out[f"Stage{i+1}"] = stages[i]
    out["Head"] = (boom.usd("Drums", P + "/Looks/White", True) + caps.usd("Caps", P + "/Looks/Dark", True) + hub.usd("Hub", P + "/Looks/Alloy") + tip.usd("Beacon", P + "/Looks/Blue", True)
        + prim("Xform", "Wings", xform((0, 0, 0), None, (1, 0.01, 1)) + wing.usd("Cells", P + "/Looks/Cells") + edge.usd("Edges", P + "/Looks/Alloy")))
    out["Foot"] = foot.usd("Bar", P + "/Looks/White", True) + fcaps.usd("Caps", P + "/Looks/Dark") + fbar.usd("Yoke", P + "/Looks/Alloy", True); return out
STATION_LOOKS = {"Head": ("White", "Dark", "Alloy", "Blue", "Cells"), "Foot": ("White", "Dark", "Alloy")}
STATION_AT = {"Base": 0, **{f"Stage{i}": SOCKET for i in range(2, STAGES+1)}, "Head": HEAD0, "Foot": HEAD0 + FOOT0}
def station():
    """Shapes of the station's seven moving parts, stowed. Their masses, colliders and joints are in station_bodies()."""
    b = ""
    for n, y in STATION_AT.items():
        P = f"/Station/{n}Place/{n}"; shape = station_parts(P)[n]
        b += prim("Xform", f"{n}Place", xform((0, y, 0)) + prim("Xform", n, ("" if n == "Base" else mats(P, *STATION_LOOKS.get(n, ("Alloy", "Dark")))) + shape))
    return layer("Station", prim("Xform", "Station", b), "The power station the rover sets down, after NASA's Vertical Solar Array Technology. Shapes only.")

# ---------------------------------------------------------------- the rover: shapes over the running gear of components/crew_rover.usda
WHEEL = {n: (x, y, z) for n, x, y, z in (("FL", -1.08, 0.40349, -1.0625), ("FR", 1.08, 0.40349, -1.0625), ("RL", -1.08, 0.38059, 1.0825), ("RR", 1.08, 0.38059, 1.0825))}
WHEEL_R, HUB_UP = 0.4455, 0.334      # tyre radius; top of the strut above the hub at rest
ARM_IN, ARM_L = 0.42, 0.40           # inner pivot of the suspension arms from the middle, and their length
def fork():
    """The rover's lowering arm: a carriage on two guides at the nose, and two tines under the station's case."""
    k = Parts(); steel = k("Frame", "Alloy"); gold = k("Tines", "Safety")
    for y in (0.22, 0.62): block(steel, (0, y, 0.55), (0.94, 0.09, 0.06))
    for x in (-0.36, 0.36): block(steel, (x, 0.70, 0.55), (0.09, 1.0, 0.07)); block(gold, (x, 0.2, 0.10), (0.1, 0.045, 1.0), 0.015); gold.beam((x, 0.24, 0.51), (x, 0.42, 0.53), 0.07)
    tube(k("Actuator", "Chrome", True), (0, 0.1, 0.55), (0, 1.15, 0.55), 0.032, 16); tube(k("Motor", "Dark", True), (0, 1.12, 0.55), (0, 1.32, 0.55), 0.07, 20)
    return layer("Fork", prim("Xform", "Fork", k.model("/Fork")), "The fork on the rover's nose that carries the power station and sets it down.")

def rover_wheel():
    """An airless wheel: woven wire tyre with metal treads, spoked rim, motor in the hub. Axle X; made for the right side."""
    k = Parts(); r = WHEEL_R; w = 0.36; x = lambda v: (v, 0, 0)
    # The cross-section of the tyre: sidewalls that bulge into a nearly flat tread.
    side = [(0.150, 0.285), (0.176, 0.330), (0.178, 0.375), (0.160, 0.415), (0.110, 0.434), (0.0, r-0.004)]; section = [(-a, q) for a, q in side] + [(a, q) for a, q in side[-2::-1]]
    turned(k("Tyre", "Weave", True), x(0), x(1), section, 72)
    tread = k("Treads", "Tread")
    for i in range(26):                                     # chevrons of titanium strip riveted to the wire
        for s in (-1, 1):
            pts = []
            for f in range(4):
                a = 2*math.pi*(i + 0.42*f/3)/26; q = 0.005 + 0.135*f/3; rr = r - 0.018*(f/3)**2
                for d in (0.0, 0.055): pts.append((s*q, (rr+0.001)*math.cos(a+d), (rr+0.001)*math.sin(a+d)))
            tread.add(pts, [[2*f, 2*f+1, 2*f+3, 2*f+2] for f in range(3)])
    rim = k("Rim", "Alloy", True); turned(rim, x(-0.155), x(0.155), corners([(0, 0.262), (0, 0.300), (0.03, 0.285), (0.28, 0.285), (0.31, 0.300), (0.31, 0.262)]), 56); turned(rim, x(-0.155), x(0.155), [(0, 0.262), (0.31, 0.262)], 56)
    turned(k("Band", "Copper", True), x(0.150), x(0.162), corners([(0, 0.28), (0, 0.303), (0.012, 0.303), (0.012, 0.28)]), 56)
    spokes = k("Spokes", "Alloy")
    for i in range(6):
        a = 2*math.pi*i/6
        for d in (-0.16, 0.16): spokes.beam((0.07, 0.085*math.cos(a), 0.085*math.sin(a)), (0.11, 0.268*math.cos(a+d), 0.268*math.sin(a+d)), 0.028, 0.05)
    hub = k("Hub", "Dark", True); turned(hub, x(-0.17), x(0.13), corners([(0, E), (0, 0.105), (0.20, 0.105), (0.23, 0.085), (0.30, 0.075), (0.30, E)]), 32); turned(k("Cap", "Chrome", True), x(0.12), x(0.15), corners([(0, 0.045), (0.02, 0.045), (0.025, E)]), 20)
    for i in range(6): a = 2*math.pi*(i+0.5)/6; tube(k("Bolts", "Chrome", True), (0.125, 0.06*math.cos(a), 0.06*math.sin(a)), (0.138, 0.06*math.cos(a), 0.06*math.sin(a)), 0.008, 8)
    return layer("RoverWheel", prim("Xform", "RoverWheel", k.model("/RoverWheel")), "One wheel of the rover. Axle X, outer side to +X.")
def rover_arm():
    """The two arms of one wheel: the inner pivot at the origin, the wheel to +X. They turn about Z as the wheel travels."""
    k = Parts(); steel = k("Links", "Alloy", True)
    for y, dz in ((-0.09, 0.19), (0.09, 0.14)):
        for z in (-dz, dz): tube(steel, (0, y, z), (ARM_L-0.02, y, z*0.22), 0.026 if y < 0 else 0.02, 12); tube(k("Pivots", "Chrome", True), (0, y, z-0.045), (0, y, z+0.045), 0.038, 14)
        ball(steel, (ARM_L, y, 0), 0.045)
    return layer("RoverArm", prim("Xform", "RoverArm", k.model("/RoverArm")), "Suspension arms of one wheel of the rover.")

def rover_body():
    """Two seats, a load deck, batteries, a dish. The running gear below it is that of the rover it is based on."""
    k = Parts(); frame = k("Frame", "Under", True); body = k("Body", "Body"); steel = k("Tubes", "Alloy", True)
    for s in (-1, 1):
        tube(frame, (s*0.50, 0.50, -1.58), (s*0.50, 0.50, 1.60), 0.045)
        for z in (-1.0625, 1.0825):                          # shock towers and the brackets of the arms
            block(k("Towers", "Under"), (s*0.58, 0.76, z), (0.24, 0.10, 0.26), 0.03); block(k("Towers", "Under"), (s*0.42, 0.42, z), (0.07, 0.34, 0.50), 0.02)
    for z in (-1.55, -0.55, 0.45, 1.55): tube(frame, (-0.5, 0.50, z), (0.5, 0.50, z), 0.036)
    block(k("Belly", "Under"), (0, 0.47, 0), (0.86, 0.03, 3.05), 0.01)
    block(body, (0, 0.63, 0.0), (1.24, 0.20, 3.18), 0.05)                         # sill
    slope = lambda p: (p[0], p[1] + (0.0 if p[1] < 0.8 else -0.42*max(0, -1.02-p[2])), p[2]); block(body, (0, 0.88, -1.22), (1.30, 0.34, 0.80), 0.05, slope)      # nose, sloping down to the front
    for x in (-0.55, 0.55):                                  # headlamps in bezels
        tube(k("Bezels", "Dark", True), (x, 0.79, -1.60), (x, 0.79, -1.655), 0.085, 24); tube(k("Lamps", "Lamp", True), (x, 0.79, -1.65), (x, 0.79, -1.662), 0.062, 24)
    k("Tread", "Steel").box((0, 0.735, -0.38), (1.16, 0.012, 0.76))                  # where the feet go
    for i in range(8): k("Ribs", "Dark").box((0, 0.744, -0.68+0.09*i), (1.1, 0.01, 0.02))
    # Seats: slung cloth on a frame, wide enough for a suit with its backpack.
    for x in (-0.40, 0.40):
        lean = lambda p, x=x: (p[0], p[1], p[2] + 0.22*max(0, p[1]-1.10)); block(k("Cushions", "Cloth"), (x, 1.05, -0.05), (0.56, 0.09, 0.48), 0.04)
        block(k("Cushions", "Cloth"), (x, 1.38, 0.17), (0.54, 0.52, 0.07), 0.03, lean); block(k("Cushions", "Cloth"), (x, 1.73, 0.19), (0.30, 0.13, 0.08), 0.035, lean)
        for s in (-0.29, 0.29): bent(steel, [(x+s, 0.74, -0.24), (x+s, 1.00, -0.26), (x+s, 1.00, 0.20), (x+s, 1.70, 0.37)], 0.02); tube(steel, (x+s, 0.74, 0.22), (x+s, 1.00, 0.20), 0.02)
        for s in (-0.13, 0.13): block(k("Belts", "Safety"), (x+s, 1.38, 0.128), (0.045, 0.50, 0.012), 0.003, lean)
    # Between them a stick, before them a screen.
    block(k("Console", "Body"), (0, 0.98, -0.20), (0.15, 0.48, 0.42), 0.03); tube(k("Stick", "Dark", True), (0, 1.22, -0.27), (0, 1.36, -0.29), 0.018); block(k("Grip", "Dark"), (0, 1.38, -0.29), (0.13, 0.05, 0.05), 0.015)
    tube(steel, (0, 1.0, -0.86), (0, 1.27, -0.80), 0.022); tilt = lambda p: (p[0], 1.33 + (p[1]*0.9 + p[2]*0.35), -0.78 + (p[2]*0.9 - p[1]*0.35)); block(k("ScreenBox", "Dark"), (0, 0, 0), (0.52, 0.26, 0.05), 0.02, tilt); block(k("Screen", "Screen"), (0, 0, 0.027), (0.46, 0.20, 0.004), 0.001, tilt)
    for s in (-1, 1): bent(steel, [(s*0.66, 0.74, 0.44), (s*0.66, 1.90, 0.44), (s*0.58, 1.98, 0.44), (0, 1.98, 0.44)], 0.03, 12)       # roll bar
    tube(steel, (-0.66, 1.35, 0.44), (0.66, 1.35, 0.44), 0.024)
    block(k("LightBar", "Dark"), (0, 2.06, 0.42), (0.98, 0.09, 0.09), 0.02)          # a bar of lamps on the roll bar
    for i in range(5): k("BarLamps", "Lamp").box((-0.38+0.19*i, 2.06, 0.373), (0.15, 0.055, 0.006))
    for s in (-1, 1):
        k("Stripe", "Safety").box((s*0.622, 0.655, 0.1), (0.006, 0.055, 2.5)); block(k("SidePanels", "Under"), (s*0.622, 0.60, 0.1), (0.012, 0.035, 2.7), 0.004)
        for z in (-0.42, 0.42): block(k("Steps", "Alloy"), (s*0.72, 0.44, z*0.5), (0.24, 0.03, 0.34), 0.01)
        bent(steel, [(s*0.60, 0.62, -1.45), (s*0.60, 0.56, -1.60), (s*0.49, 0.56, -1.62)], 0.028, 12)                 # corner guards: the fork needs the way between them
        tube(steel, (s*0.60, 1.26, 1.52), (s*0.60, 2.55, 1.60), 0.006, 6); ball(k("Tips", "Safety", True), (s*0.60, 2.55, 1.60), 0.016)      # whip aerials
        bent(k("Cables", "Copper", True), [(s*0.30, 1.20, 0.62), (s*0.34, 1.05, 0.50), (s*0.50, 0.78, 0.46)], 0.012, 8)
    for i in range(3): block(k(f"Case{i}", ("Safety", "Body", "Warm")[i]), (-0.36+0.36*i, 1.40, 1.32), (0.30, 0.17, 0.36), 0.025); block(k("CaseLids", "Dark"), (-0.36+0.36*i, 1.44, 1.32), (0.306, 0.012, 0.366), 0.003)       # sample cases on the deck
    # Batteries under a radiator; insulation all round them.
    block(k("Batteries", "Foil"), (0, 0.98, 1.05), (1.24, 0.46, 1.02), 0.05); block(body, (0, 1.235, 1.05), (1.30, 0.06, 1.08), 0.02)
    for i in range(18): k("Louvres", "Warm").box((-0.51+0.06*i, 1.285, 1.05), (0.012, 0.045, 0.94))
    block(k("Boxes", "Body"), (-0.36, 0.86, 1.66), (0.46, 0.28, 0.16), 0.03); block(k("Boxes", "Body"), (0.36, 0.86, 1.66), (0.46, 0.28, 0.16), 0.03)
    for x in (-0.36, 0.36): k("TailLamps", "RedLamp").box((x, 0.72, 1.745), (0.12, 0.02, 0.01))
    for x, l in ((-0.62, 1.0), (-0.68, 0.85)): tube(steel, (x, 1.33, 1.05-l/2), (x, 1.33, 1.05+l/2), 0.014, 10)       # tools along the side
    # Fenders clear the tyre at full travel; the dust the wheels throw stays under them.
    for n, (x, y, z) in WHEEL.items():
        s = 1 if x > 0 else -1; a0, a1 = 28, 152
        # A shell 2.5 cm thick with a lip down each side; its inner face is a dark lining.
        def shell(m, outline, closed):
            c = len(outline); pts = [(x+q, y + r*math.sin(a), z + r*math.cos(a)*0.92) for a in (rad(a0+(a1-a0)*i/20) for i in range(21)) for q, r in outline]
            m.add(pts, [[c*i+j, c*(i+1)+j, c*(i+1)+(j+1) % c, c*i+(j+1) % c] for i in range(20) for j in range(c if closed else c-1)] + ([list(range(c)), [c*20+j for j in reversed(range(c))]] if closed else []))
        shell(k("Fenders", "Body"), [(0.225, 0.655), (0.225, 0.705), (0.195, 0.730), (-0.195, 0.730), (-0.225, 0.705), (-0.225, 0.655), (-0.205, 0.655), (-0.205, 0.695), (-0.185, 0.708), (0.185, 0.708), (0.205, 0.695), (0.205, 0.655)], True)
        shell(k("FenderLining", "Black"), [(-0.204, 0.657), (-0.204, 0.692), (-0.184, 0.705), (0.184, 0.705), (0.204, 0.692), (0.204, 0.657)], False)
        for dz in (-0.25, 0.25): tube(steel, (s*0.60, 0.74, z+dz), (x-s*0.12, y+0.70*math.sin(math.acos(dz/0.644)), z+dz), 0.016, 10)
    # Solar cells either side of the deck, on struts.
    for s in (-1, 1):
        lift = lambda p, s=s: (p[0], p[1] + 0.30*(abs(p[0])-0.72), p[2]); block(k("Panels", "Cells"), (s*1.14, 1.42, 1.05), (0.80, 0.022, 0.96), 0.004, lift); block(k("PanelBacks", "Alloy"), (s*1.14, 1.402, 1.05), (0.83, 0.014, 0.99), 0.003, lift)
        for z in (0.72, 1.38): tube(steel, (s*0.64, 1.24, z), (s*1.16, 1.52, z), 0.016, 10)
    # Dish and cameras.
    tube(steel, (0.0, 1.95, 0.44), (0.0, 2.32, 0.50), 0.026); dish = k("Dish", "White", True); c = (0.0, 2.36, 0.50); up = unit((0.0, 0.72, -0.70))
    curve = [(0.42*(i/10)**2*0.26, max(E, 0.32*i/10)) for i in range(11)]; turned(dish, c, add(c, up), curve, 40); turned(dish, c, add(c, up), [(t-0.008, r) for t, r in curve], 40)
    v = cross(up, (1, 0, 0))
    for a in (90, 210, 330): rim = add(add(add(c, up, 0.105), (1, 0, 0), 0.30*math.cos(rad(a))), v, 0.30*math.sin(rad(a))); tube(steel, rim, add(c, up, 0.30), 0.007, 8)
    tube(k("Feed", "Copper", True), add(c, up, 0.27), add(c, up, 0.34), 0.03, 14)
    tube(steel, (0.52, 1.02, -1.02), (0.52, 1.55, -1.02), 0.02); block(k("Cameras", "Dark"), (0.52, 1.60, -1.02), (0.30, 0.09, 0.10), 0.02)
    for x in (0.41, 0.63): tube(k("Lenses", "Glass", True), (x, 1.60, -1.06), (x, 1.60, -1.095), 0.032, 18)
    return layer("RoverBody", prim("Xform", "RoverBody", k.model("/RoverBody")), "The crew rover above its running gear: shape only. Axes and origin are the rover's; -Z is ahead.")
def rover_struts():
    """What moves with a wheel's travel without rolling, and the spring over it, from the wheel's centre. Made for the right side."""
    x = -0.27; parts = {}
    k = Parts(); block(k("Upright", "Alloy"), (x+0.02, 0, 0), (0.05, 0.25, 0.12), 0.015); tube(k("Axle", "Chrome", True), (x+0.02, 0, 0), (-0.15, 0, 0), 0.05, 18); tube(k("Rod", "Chrome", True), (x-0.02, 0.04, 0), (x-0.02, 0.22, 0), 0.016, 12); parts["piston"] = k
    k = Parts(); tube(k("Damper", "Dark", True), (0, 0.17, 0), (0, HUB_UP+0.02, 0), 0.028, 16); tube(k("Seat", "Alloy", True), (0, HUB_UP-0.02, 0), (0, HUB_UP, 0), 0.062, 20); parts["casing"] = k
    k = Parts(); coil(k("Coil", "Safety", True), -0.13, 0.145, 0.047, 0.0095, 5.5); parts["spring"] = k
    return parts, x - 0.02

def leg_gap(out, half_width=PLAT[1]/2 + 0.06):
    """Least distance between the cargo platform on its way down, `out` metres outside the garage, and the legs (m)."""
    x0, x1 = HOME + out - PLAT[0]/2 - 0.03, HOME + out + PLAT[0]/2 + 0.1; gap = 9.0
    for a in LEG_AT:
        foot = pol(8.4, a, -STAND+0.62); hip = pol(R+0.22, a, -10.2); on = lambda f: lerp(hip, foot, f)
        bars = [(hip, on(0.6), 0.35), (on(0.6), foot, 0.23), (foot, foot, 1.1)] + [bar for s in (-15, 15) for bar in ((pol(R+0.05, a+s, B+0.75), on(BRACE_AT), 0.2),)]
        for p, q, r in bars:
            for i in range(41):
                c = lerp(p, q, i/40); gap = min(gap, math.hypot(max(x0-c[0], 0, c[0]-x1), max(abs(c[2])-half_width, 0)) - r)
    return gap
