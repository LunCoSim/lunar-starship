#!/usr/bin/env python3
"""The teaching film, five minutes: a landing that crashes, the one number that did it, and how the simulation gets from one to the other.

    tools/explain_take.sh LANDING.mp4 57                                       the landing from the teaching cameras
    tools/explain_take.sh GROUND.mp4 160 3840x2160 surface                     the work on the ground, from the scene that starts there
    tools/explain_take.sh HARD.mp4 42 3840x2160 tests/verify_hard_landing      the landing that must fail
    tools/nozzle_take.sh NOZZLE.mp4 24                                         the gas inside the engine
    tools/dust/compare.sh GAS_DIR                                              the gas of both kinds of engine
    tools/explain.py LANDING.mp4 GROUND.mp4 HARD.mp4 NOZZLE.mp4 GAS_DIR OUT.mp4                      the film
    tools/explain.py LANDING.mp4 GROUND.mp4 HARD.mp4 NOZZLE.mp4 GAS_DIR OUT_DIR/ braking:12,power:9  stills: scene and second

Every mark, plot and live number comes from the takes' CSV and log. What is said in words stands in docs/MODEL.md.
VOICE=DIR adds the narrator (tools/voiceover.py DIR) and writes subtitles beside the film. SIZE=1280x720 makes a quick one. JOBS sets how many scenes are made at once (3).
"""
import math, os, struct, subprocess, sys
from pathlib import Path
import numpy as np
from explain_kit import (COL, FPS, Footage, GREY, H, LEFT, ORANGE, OPEN, Pen, ROOT, SOFT, Take, W, WHITE, cairo, ease, heights, picture_of, rot, seen, shaded)
import models as ship_shape

G = 1.623; MUSIC = ROOT/"media/music/inevitable_vitalezzz_cc0.mp3"; LOGO = ROOT/"tools/lunco_logo.png"
NOZZLE_CAMERA = (-1.0, -0.62, 4.4, -1.0, -0.62, 0.0)                            # as in build_scenes.py: eye, look
LABEL = "PHYSICS SIMULATION  ·  NOT AI VIDEO"
kN = lambda n: f"{n/1e3:.0f} kN" if n < 0.9995e6 else f"{n/1e6:.2f} MN"

class Film:
    def __init__(self, landing, ground, hard, nozzle, gas):
        self.a, self.c, self.b, self.n, self.gas_dir = Take(landing), Take(ground), Take(hard), Take(nozzle), Path(gas); self.cache = {}
        self.late = 56.3 - self.c.step["doors"]                                  # the ground's clock against the whole mission's, which the scenes are written in
        self.c.sim = self.c.sim + self.late; self.c.step = {k: v + self.late for k, v in self.c.step.items()}
        self.n.camera = lambda i: np.array(NOZZLE_CAMERA, float)                  # it stands still
    def once(self, key, make):
        if key not in self.cache: self.cache[key] = make()
        return self.cache[key]
SCENES = []
def scene(name, seconds, footage=None):
    """footage: (take, [(until second of the scene, simulation time then), ...]) — straight lines between; equal times hold the picture."""
    return lambda f: SCENES.append((name, seconds, footage, f)) or f
LATER = 5.4                          # s: everything after the hoist, against the times below, which were chosen when the door sat 8.2 m lower
def sim_at(knots, t):
    x, y = zip(*knots); return float(np.interp(t, x, y))

def big(p, x, y, value, name, a, size=44):
    """A live number with its name under it."""
    p.text(x, y, value, size, a, steady=True); p.spaced(x, y+32, name, 14, a)
def code(p, x, y, lines, a, size=21, w=COL):
    """Lines of the twin's own files."""
    h = 26 + 32*len(lines); p.round_box(x, y, w, h, 5); p.ink((1, 1, 1), 0.08*a); p.c.fill()
    for k, line in enumerate(lines): p.text(x+20, y+36+32*k, line, size, a, WHITE, "Code")
    return y+h

# ---------------------------------------------------------------- 0
@scene("open", 17, ("b", [(0, 30.5), (8.4, 38.9), (11.3, 41.8), (17, 41.8)]))
def _(p, f, t, i, T):
    a = seen(t, 0.3); p.scrim(0.70*a, 1150); v = T.get("Ship/Guidance.descent_mps", i) if t < 8.4 else 14.2; h = max(T.get("Ship/Guidance.height_m", i), 0) if t < 8.4 else 0
    big(p, LEFT, 800, f"{h:.0f} m", "ABOVE THE GROUND", a); big(p, LEFT+260, 800, f"{v:.1f} m/s", "AT THE GROUND" if t >= 8.4 else "COMING DOWN", a)
    a = seen(t, 9.2); p.spaced(LEFT, 340, "LUNCOSIM  ·  HOW IT IS BUILT", 17, a, ORANGE, 3); p.text(LEFT, 424, "One number", 78, a); p.text(LEFT, 510, "from a crash", 78, a)
    a = seen(t, 11.6); p.text(LEFT, 590, "Pressure in the landing engines", 25, a, SOFT); p.text(LEFT, 640, "25 bar", 40, a); p.text(LEFT+140, 640, "lands", 25, a, SOFT); p.text(LEFT+270, 640, "6.25 bar", 40, a, ORANGE); p.text(LEFT+446, 640, "does this", 25, a, SOFT)

# ---------------------------------------------------------------- 1
NOZZLE_PACE = 0.5                    # milliseconds of the gas for a second of the film
def parcels(T, knots, seconds, count=420):
    """Grains carried by the speeds the simulation has, picture by picture: distance behind the throat (m), speed there (m/s), place across (-1 to 1).
    While the engine starts they follow the steady flow's path, slowed by the flow there is."""
    now = lambda n, i: np.array([T.v[f"/Nozzle/Flow.{n}[{k}]"][i] for k in range(1, 49)]); steady = T.at(12.0); x_at, u1 = now("x_m", steady), now("speed_mps", steady); rng = np.random.default_rng(3); across, phase = rng.uniform(-0.95, 0.95, count), rng.random(count)
    grid = np.linspace(-0.45, 2.3, 900); time = np.concatenate([[0], np.cumsum(np.diff(grid)/np.interp(grid[:-1], x_at, u1))]); gone = 0; out = []; full = T.v["/Nozzle/Flow.flow_kgs"][steady]
    for n in range(round(seconds*FPS)):
        i = T.at(sim_at(knots, n/FPS)); gone += (sim_at(knots, (n+1)/FPS) - sim_at(knots, n/FPS))/1000*min(1, max(0, T.v["/Nozzle/Flow.flow_kgs"][i]/full)); x = np.interp((phase*time[-1] + gone) % time[-1], time, grid); out.append((x, np.interp(x, x_at, now("speed_mps", i))))
    return across, out
NOZZLE_KNOTS = [(0, 0.0), (2.0, 0.0), (42.0, 20.0)]
@scene("nozzle", 42, ("n", NOZZLE_KNOTS))
def _(p, f, t, i, T):
    F = lambda n: T.get(f"/Nozzle/Flow.{n}", i); row = lambda n: np.array([F(f"{n}[{k}]") for k in range(1, 49)]); r = ship_shape.nozzle_r; at = lambda x, y: T.project(i, (x, -y, 0.0)); xs = row("x_m")
    across, drift = f.once("parcels", lambda: parcels(T, NOZZLE_KNOTS, 42)); x, u = drift[min(round(t*FPS), len(drift)-1)]; a = seen(t, 1.5)
    for q, z, v in zip(across, x, u):
        if v < 25: continue
        long = v*2.6e-5; z1 = z - long; w0, w1 = (r(min(k, 1.70)) + max(0, k-1.70)*0.45 for k in (z, z1)); p.line([at(q*w1, z1), at(q*w0, z)], WHITE, a*0.55*(1 if z < 1.7 else max(0, 1-(z-1.7)/0.6)), 1.9)
    s = seen(t, 9.6, 19.5, 0.8)                                                  # the slices the balances are kept for
    for k in range(48):
        z = (xs[k]+xs[k-1])/2 if k else -0.45; p.line([at(-r(z), z), at(r(z), z)], WHITE, 0.5*s*ease((t-9.6)*14-k*0.6), 1.3)
    M = row("mach"); a = seen(t, 21.0)
    if (M > 1).any() and a > 0:
        k = int(np.argmax(M > 1)); z = xs[k-1] + (1-M[k-1])/(M[k]-M[k-1])*(xs[k]-xs[k-1]) if k else xs[0]; p.line([at(-r(z)-0.10, z), at(r(z)+0.16, z)], ORANGE, a, 3); e = at(r(z)+0.19, z); p.text(e[0], e[1]+2, "speed of sound", 24, a, WHITE, "Medium"); p.text(e[0], e[1]+30, "found, not set", 19, a, SOFT)
    e = at(0.30, -0.36); a = seen(t, 4); p.text(e[0], e[1], f"{F('pressure_bar[1]'):.0f} bar", 27, a, WHITE, "Medium", steady=True); e = at(0.78, 1.56); p.text(e[0], e[1], f"{F('exit_mps')/1000:.1f} km/s" if F("exit_mps") > 50 else "", 27, a, WHITE, "Medium"); p.text(e[0], e[1]+30, f"{F('exit_bar'):.2f} bar left" if F("exit_mps") > 50 else "", 20, a, SOFT)
    y = p.head(t, "1", "THE ENGINE", "Thrust, from 48 slices of gas"); a = seen(t, 3, 19.6); p.para(LEFT, y, f"One Raptor, cut open and solved in LunCoSim, 2000 times slower than life. {F('gas_ms'):.1f} ms since the start.", 25, COL, a)
    a = seen(t, 10.5, 19.6); p.para(LEFT, y+100, "Each slice keeps three accounts: mass, momentum, energy. The one for momentum:", 25, COL, a)
    code(p, LEFT, y+186, ("der(mom[i]) = (f2[i]*A[i]", "  - f2[i+1]*A[i+1]", "  + p[i]*(A[i+1] - A[i]))/V[i]"), a); p.para(LEFT, y+350, "in, minus out, plus the push of the wall", 21, COL, a)
    a = seen(t, 20.4); yy = p.facts(y+4, (("published", "300 bar in the chamber, an exit of 34 times the throat's area"), ("assumed", "Throat of 23 cm, chosen to give the published 230 t at sea level")), t, 20.4, 2.4, 23)
    k = T.sim <= 12; wall, out = T.v["/Nozzle/Flow.thrust_wall_n"]/1e6, T.v["/Nozzle/Flow.thrust_exit_n"]/1e6; ideal = T.get("/Nozzle/Formula.raptor_full_n", i)/0.97e6; px, py, w, h, top = LEFT, 560, COL, 170, 2.9; a = seen(t, 20.4)
    p.plot(px, py, w, h, T.sim[k], wall[k], min(T.sim[i], 11.9), "PRESSURE ON ALL WALLS, ADDED UP", f"{F('thrust_wall_n')/1e6:.2f} MN", top, a, level=(ideal, f"textbook formula {ideal:.2f} MN") if t > 33.5 else None)
    a = seen(t, 28.5); share = 0.84/2.47; yy = 830; p.ink(WHITE, 0.85*a); p.c.rectangle(LEFT, yy, COL*(1-share)*ease((t-28.5)/0.8), 26); p.c.fill(); p.ink(ORANGE, a); p.c.rectangle(LEFT+COL*(1-share)+3, yy, (COL*share-3)*ease((t-29.4)/0.8), 26); p.c.fill()
    p.text(LEFT, yy+56, "chamber, down to the throat", 21, a, SOFT); p.text(LEFT+COL, yy+56, "bell 0.84 MN", 21, a, WHITE, "Medium", "r")

# ---------------------------------------------------------------- 2
@scene("braking", 34, ("a", [(0, 1.8), (34, 32.3)]))
def _(p, f, t, i, T):
    p.scrim(); sim = T.sim[i]; G_ = lambda n: T.get(f"Ship/Guidance.{n}", i); h = G_("height_m"); y = p.head(t, "2", "BRAKING", "One engine, a metre off centre")
    a = seen(t, 0.8, 9.2); big(p, LEFT, y+26, f"{T.get('Ship/Engines.raptor_level', i)*100:.0f} %", "OF ONE RAPTOR", a); p.para(LEFT, y+100, "A Raptor cannot go below about 40 %. Two of them would push harder than this burn ever needs.", 25, COL, a*seen(t, 3.5))
    a = seen(t, 9.6, 19.0); p.formula(LEFT, y+20, "a  =  −12 d / T^{2}  −  6 v / T", a, 38); p.para(LEFT+20, y+66, "d: how far off the target.  v: speed across the ground.  T: time left. Solved again 60 times a second.", 22, COL-20, a*seen(t, 10.6))
    a = seen(t, 19.4)
    if a > 0:                                                                    # the crookedness is towards the camera: a side view, true to scale
        b = seen(t, 19.6, 28.2); k, cx, cy = 10.0, LEFT+COL-60, 400; X = lambda x, yy: (cx + x*k, cy - yy*k); w = p.para(LEFT, y, "Lower half of the ship, seen from the side. The engine stands 1.05 m off the axis, 17 m below the centre of mass.", 25, 420, b); p.para(LEFT, w+16, "So the push is 3.5° crooked, and so is the flight.", 25, 420, b*seen(t, 22.0), WHITE)
        p.line([X(-4.5, 14), X(-4.5, -17), X(4.5, -17), X(4.5, 14)], WHITE, b, 2.4); p.line([X(0, 14), X(0, -20)], WHITE, 0.7*b, 1.6, [8, 7]); p.line([X(1.05-0.45, -16.5), X(1.05-0.65*1.6, -19), X(1.05+0.65*1.6, -19), X(1.05+0.45, -16.5)], WHITE, b, 2.4, None, True)
        c = seen(t, 21.4)*b; s_ = 1.05/17.2; p.arrow(X(1.05+s_*2.0, -19.2), X(-s_*13, 13), ORANGE, c, 5); p.centre(X(0, 0), 12, b)
        p.para(LEFT, y, "Nothing in the code says “stand up”. The last sideways speed is gone, and with it the reason to lean.", 25, COL, seen(t, 28.6))
    a = seen(t, 2.0); k = T.sim <= 47.4; ts = T.sim[k]; marks = ((3.5, "Raptor"), (32.7, "ring")); p.plot(LEFT, 660, COL, 110, ts, T.v["Ship/Guidance.height_m"][k], sim, "HEIGHT", f"{h/1000:.2f} km" if h >= 1000 else f"{h:.0f} m", 2200, a, marks=marks); p.plot(LEFT, 850, COL, 110, ts, T.v["Ship/Guidance.tilt_deg"][k], sim, "LEAN", f"{G_('tilt_deg'):.0f}°", 45, a, marks=marks)

# ---------------------------------------------------------------- 3
def gas_fields(where):
    out = {}
    for kind in ("ring", "under"):
        for h in (20, 10, 5):
            b = (where/f"{kind}{h}.bin").read_bytes(); nr, nz = struct.unpack("<2i", b[:8]); g = np.frombuffer(b[24:], "<f4").reshape(nz, nr, 4)[:, :200].copy(); solid = g[..., 0] < 0; rho = np.where(solid, 0, g[..., 0]); q = np.clip((np.log10(np.maximum(rho, 1e-9)) + 5.6)/3.6, 0, 1)
            heat = np.stack([np.clip(q*1.55, 0, 1), np.clip(q*1.5-0.42, 0, 1)*0.86, np.clip(q*2.2-1.35, 0, 1)*0.75], 2)*0.95; full = np.concatenate([heat[:, ::-1], heat], 1)[::-1]; out[kind, h] = (picture_of(full), g, g[0, :, 3])
    return out
def gas_panel(p, f, kind, h, x, y, w, high, a, t, trail=True):
    pic, g, press = f.once("gas", lambda: gas_fields(f.gas_dir))[kind, h]; k = w/100.0; tall = g.shape[0]*0.25; show = min(tall, high/k); ground = y+high; p.ink((0.02, 0.02, 0.02), a); p.c.rectangle(x, y, w, high); p.c.fill()
    p.image(pic, x, ground-show*k, w, show*k, a, (0, (tall-show)*4, pic.get_width(), show*4))
    if trail:                                                                    # parcels carried by the computed velocity
        for path in f.once(("trail", kind, h), lambda: trails(g, kind, h)):
            s = (t*0.35 + path[0]) % 1.0; q = path[1]; j = s*(len(q)-1); j0 = int(j); tail = q[max(0, j0-7):j0+1]
            if len(tail) > 1:
                for side in (1, -1):
                    pts = [(x+w/2+side*r*k, ground-z*k) for r, z in tail if z < show and r < 49.5]; p.line(pts, WHITE, 0.6*a, 1.7)
    c = p.c; hull = [(-4.5, h+3), (4.5, h+3), (4.5, high/k), (-4.5, high/k)]; c.move_to(x+w/2+hull[0][0]*k, ground-hull[0][1]*k); [c.line_to(x+w/2+q*k, ground-z*k) for q, z in hull[1:]]; c.close_path(); p.ink((0.86, 0.86, 0.86), a); c.fill()
    for s in (1, -1): p.line([(x+w/2+s*4.5*k, ground-(h+4)*k), (x+w/2+s*8.4*k, ground-h*k)], (0.86,)*3, a, 4)
    p.line([(x, ground), (x+w, ground)], WHITE, a, 3); return press
def trails(g, kind, h):
    rng = np.random.default_rng(4); out = []; rc, zc = (4.97, h+32.85) if kind == "ring" else (0.0, h+2.5); cant = 0.2355 if kind == "ring" else 0
    for _ in range(70):
        a = cant + rng.normal(0, 0.33 if kind == "ring" else 0.42); r, z = rc + 1.5*math.sin(a), zc - 1.5*math.cos(a); path = []
        if kind == "ring" and r < 4.7: continue
        r = abs(r)
        for _ in range(420):
            i, j = min(int(r*4), g.shape[1]-1), min(max(int(z*4), 0), g.shape[0]-1); u, v = g[j, i, 1], g[j, i, 2]; path.append((r, z)); r = abs(r + u*1.1e-4); z = max(z + v*1.1e-4, 0.12)
            if r > 49.6 or g[j, i, 0] < 0: break
        if len(path) > 30: out.append((rng.random(), path))
    return out
@scene("gas", 28)
def _(p, f, t, i, T):
    h = 10 if t < 10.5 else 5; y = p.head(t, "3", "THE LAST 60 METRES", "Why the last engines sit 33 m up"); p.para(LEFT, y, "Same thrust, 680 kN. Gas solved around the ship's axis, legs " + f"{h} m above the ground.", 24, COL*2+420, seen(t, 0.8)); fade = seen(t, 0.6, 10.3, 0.3) if t < 10.5 else seen(t, 10.5, soft=0.3); peak = {}
    for kind, x, name in (("under", LEFT, "ONE ENGINE UNDER THE SHIP"), ("ring", 984, "24 ENGINES ON A RING")):
        press = gas_panel(p, f, kind, h, x, 330, 852, 390, fade, t); peak[kind] = float(press.max()); p.spaced(x, 316, name, 15, seen(t, 0.6)); r = (np.arange(200)+0.5)*0.25; k = 8.52; a = fade*seen(t, 3.5); top = 12000.0
        pts = [(x+426+s*q*k, 880 - 130*v/top) for s, sel in ((-1, slice(None, None, -1)), (1, slice(None))) for q, v in zip(r[sel], press[:200][sel])]; p.line([(x, 880), (x+852, 880)], GREY, a*0.7, 1.2); p.line(pts, ORANGE, a, 3); p.spaced(x, 748, "PRESSURE ON THE GROUND", 14, a); j = int(press.argmax()); px = x+426+(j+0.5)*0.25*k; p.text(px+16, max(880-130*press[j]/top+8, 774), f"{press[j]/1000:.1f} kPa", 27, a, WHITE, "Medium", halo=0.5)
    p.text(LEFT, 950, f"{peak['under']/peak['ring']:.0f} times the pressure, on one spot", 34, seen(t, 12.5, 19.5), WHITE)
    p.facts(950, (("assumed", "24 engines of 45 kN each, tilted 13.5° outwards. SpaceX has shown where they sit, not what they do."), ("", "Left out: friction at the ground, the gaps between the jets, the legs.")), t, 20.0, 2.6, 24, width=1750, gap=16)

# ---------------------------------------------------------------- 4
@scene("dust", 19, ("a", [(0, 36.0), (11.3, 47.3), (14, 50.0), (19, 50.0)]))
def _(p, f, t, i, T):
    p.scrim(0.86); y = p.head(t, "4", "DUST", "42 tonnes of soil, very roughly"); D = lambda n: T.get(f"Dust/Soil.{n}", i); a = seen(t, 0.8)
    big(p, LEFT, y+30, f"{D('erosion_kg_s')/1000:.1f} t/s", "LIFTED NOW", a); big(p, LEFT+290, y+30, f"{D('eroded_kg')/1000:.0f} t", "SO FAR", a)
    p.facts(y+130, (("published", "Lift grows with the gas's density times its speed squared (Metzger, 2024)"), ("assumed", "It starts at 8 Pa: that makes a small lander stir dust from 13 m up. Blue Ghost filmed it at 14 to 17 m")), t, 3.0, 3.0, 23)

# ---------------------------------------------------------------- 5
def ship_solids(p, T, i, a, t):
    """The collision shape, piece by piece, from the list the scene is written from."""
    at = lambda q: T.project(i, T.on("Ship", q, i)); hulls, bars = ship_shape.ship_solids(); eye = T.camera(i)[:3]
    for k, (name, pts, edges) in enumerate(hulls):
        b = a*ease((t-1.0-0.22*k)/0.5); col = ORANGE if name.startswith("Garage") else WHITE; mid = np.mean(pts, 0); mid = mid if name.startswith("Raptor") else np.array([0, mid[1], 0])
        if b <= 0: continue
        see = [at(q) for q in pts]; near = [np.dot(rot(T.turn("Ship", i), np.array(q) - mid)*(1, 0, 1), eye - T.place("Ship", i)) > 0 for q in pts]
        for m, n in edges: p.line([see[m], see[n]], col, b*(0.95 if near[m] or near[n] else 0.25), 1.8)
    for k, (name, u, v, r) in enumerate(bars): p.line([at(u), at(v)], WHITE, 0.9*a*ease((t-4.6-0.1*k)/0.5), 3.4 if r > 0.15 else 2)
    for n, ang in enumerate(ship_shape.LEG_AT):
        x, _, z = ship_shape.pol(8.4, ang, 0)
        for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q = at((x+0.7*dx, -19.8, z+0.7*dz)); q and p.dot(q, 3.6, ORANGE, a*ease((t-6.4-0.2*n)/0.4))
@scene("shape", 19, ("c", [(0, LATER+181.4), (19, LATER+189.2)]))
def _(p, f, t, i, T):
    p.dim(0.66*seen(t, 0.5, soft=1.2)); p.scrim(); ship_solids(p, T, i, seen(t, 0.6), t); y = p.head(t, "5", "CONTACT", "What the ship is to the physics: 48 solids")
    y = p.para(LEFT, y, "Tank, nose, six engine bells, 16 struts, 16 feet. The garage is eight wall plates round a real room, open at the door.", 25, COL, seen(t, 1.4)) + 26
    p.facts(y, (("published", "Ground heights every 4 m, from pictures taken in orbit"), ("assumed", "Craters smaller than that, in the numbers found on old lunar ground: wheels and feet touch the ones you see")), t, 9.0, 3.2, 23)

# ---------------------------------------------------------------- 6
@scene("legs", 20, ("a", [(0, 46.6), (9.4, 56.0), (20, 56.0)]))
def _(p, f, t, i, T):
    p.scrim(); m = T.get("Ship/Engines.mass_kg", i); show = seen(t, 0.6); legs = range(len(ship_shape.LEG_AT)); loads = [sum(max(T.calm(f"Ship/Pad{n}{c}.contact_force", i), 0) for c in "abcd") for n in legs]; total = sum(loads)
    for n in legs:
        q = loads[n]; x, _, z = ship_shape.pol(8.4, ship_shape.LEG_AT[n], 0); p.force(T, i, T.on("Ship", (x, -20, z), i), (0, q, 0), 4.2e-5, f"{q/1e3:.0f} kN" if t > 9.4 else "", show, big=23)
    y = p.head(t, "6", "TOUCHDOWN", "The sum is right, the split is not"); a = seen(t, 1.5); big(p, LEFT, y+30, f"{total/1e3:.0f} kN", "THE GROUND PUSHES BACK", a); big(p, LEFT+330, y+30, f"{m*G/1e3:.0f} kN", "THE SHIP WEIGHS", a)
    k = (T.sim >= T.step["landed"]-0.5) & (T.sim <= 56.0); every = f.once("legs", lambda: sum(np.nan_to_num(T.v[f"Ship/Pad{n}{c}.contact_force"]) for n in legs for c in "abcd")); p.plot(LEFT, 500, COL, 170, T.sim[k], every[k]/1e3, T.sim[i], "ALL FOUR LEGS", f"{total/1e3:.0f} kN", None, a, level=(m*G/1e3, "weight"))
    p.para(LEFT, 740, "Two opposite legs carry almost everything. Rigid legs stand like a stiff table on a rough floor. Do not size a leg from this model.", 25, COL, seen(t, 10.4), WHITE)

# ---------------------------------------------------------------- 7
@scene("machines", 23, ("c", [(0, 57.6), (5.2, 62.8), (7.4, 66.0), (8.4, 70.0), (8.45, 74.0), (23, 92.0)]))
def _(p, f, t, i, T):
    sim = T.sim[i]; p.scrim(); y = p.head(t, "7", "MACHINES", "No timeline, only sensors"); y = p.para(LEFT, y, "What the mission script waits for:", 25, COL, seen(t, 0.8)) + 22
    steps = (("doors", "Doors", "Motor.reached > 0.5"), ("gantry", "Gantry", "GantryMotor.reached > 0.5"), ("hoist", "Hoist", "HoistJoint.velocity < 0.03"), ("ramp", "Ramp", "Motor.reached > 0.5"), ("released", "Straps open", "release: TieDown")); a = seen(t, 1.6); p.line([(LEFT+9, y+4), (LEFT+9, y+4+4*72)], GREY, a*0.7, 2)
    for k, (key, name, words) in enumerate(steps):
        on = sim >= T.step[key]; done = k+1 < len(steps) and sim >= T.step[steps[k+1][0]]; b = a*(1 if on and not done else 0.62); p.dot((LEFT+9, y+4), 9, (0, 0, 0), a); p.dot((LEFT+9, y+4), 7 if on else 5, ORANGE if on and not done else WHITE if on else GREY, a); p.text(LEFT+38, y+10, name, 26, b, WHITE, "Medium"); p.text(LEFT+38, y+38, words, 19, b, SOFT, "Code"); y += 72
    if sim >= T.step["hoist"]:
        a = seen(t, 9.0); down = -T.get("Hoist/HoistJoint.displacement", i); big(p, LEFT, y+50, f"{max(35.1-down, 0):.0f} m", "STILL TO GO", a); big(p, LEFT+260, y+50, f"{abs(T.calm('Hoist/HoistMotor.effort', i))/1e3:.1f} kN", "PULL OF THE WINCH", a)

# ---------------------------------------------------------------- 8
def wheels(p, T, i, a, scale=1.1e-3, words=True):
    out = {}; cam = T.camera(i)[:3]; hub = lambda n: np.linalg.norm(T.on("Rover", ship_shape.WHEEL[n], i) - cam); near = sorted(ship_shape.WHEEL, key=hub)[:2] if T.wheel(i) else []
    for name, w in T.wheel(i).items():
        n, sag = w[0], w[1]; out[name] = (n, sag); side = ship_shape.WHEEL[name]; at = T.on("Rover", (side[0], side[1]-ship_shape.WHEEL_R, side[2]), i); b = a if name in near else 0.4*a
        if n > 5: p.force(T, i, at, (0, n, 0), scale, f"{n/1e3:.2f} kN" if words and name in near else "", b, big=22, width=6); p.force(T, i, at, w[2:5], scale*2, "", b, WHITE, 4.5)
    return out
@scene("rover", 26, ("c", [(0, LATER+103.4), (5, LATER+108.4), (5.05, LATER+111.0), (26, LATER+132.0)]))
def _(p, f, t, i, T):
    p.scrim(); sim = T.sim[i]; wheels(p, T, i, seen(t, 0.8), words=False); y = p.head(t, "8", "THE ROVER", "A wheel in the air for 7 seconds")
    y = p.facts(y+4, (("assumed", "950 kg, with a 490 kg power station on its nose. So the front springs are nearly twice as stiff"), ("computed", "On the ramp it leans 8.4°. It would tip at about 20°")), t, 1.5, 3.6, 23)
    k = (T.sim >= LATER+102) & (T.sim <= LATER+133); table = f.once("load", lambda: {n: np.array([T.wheel(j).get(n, (0, 0))[0] for j in np.nonzero(k)[0]])/1e3 for n in ship_shape.WHEEL}); a = seen(t, 3); q = table["RR"]
    p.plot(LEFT, 620, COL, 110, T.sim[k], (table["FL"]+table["FR"])/2, sim, "LOAD ON A FRONT WHEEL", f"{np.interp(sim, T.sim[k], (table['FL']+table['FR'])/2):.2f} kN", 1.8, a); p.plot(LEFT, 810, COL, 110, T.sim[k], q, sim, "LOAD ON THE RIGHT REAR WHEEL", f"{np.interp(sim, T.sim[k], q):.2f} kN", 1.0, a)
    if np.interp(sim, T.sim[k], q) < 0.004: p.text(LEFT+COL, 960, "in the air", 25, a, ORANGE, "Medium", "r")

# ---------------------------------------------------------------- 9
@scene("power", 13, ("c", [(0, LATER+168.0), (11, LATER+180.4), (13, LATER+180.4)]))
def _(p, f, t, i, T):
    p.scrim(); y = p.head(t, "9", "POWER", "10 kW from a Sun 6° high"); p.formula(LEFT, y+14, "P  =  1361 W/m^{2} · A · η · cos θ", seen(t, 0.8), 34)
    p.facts(y+80, (("", "A: cells pulled out so far. θ: angle the motors really reached. Both measured, not scripted."), ("assumed", "30 m^{2} of cells at 30 %, 7 % lost to wiring and dust")), t, 1.8, 2.4, 23)
    k = (T.sim >= LATER+157) & (T.sim <= LATER+183); p.plot(LEFT, 700, COL, 170, T.sim[k], T.v["Station.power_kw"][k], T.sim[i], "SOLAR POWER", f"{T.get('Station.power_kw', i):.1f} kW", 11.5, seen(t, 1.5))

# ---------------------------------------------------------------- 10
@scene("test", 21, ("b", [(0, 33.4), (5.5, 38.9), (8.4, 41.8), (21, 41.8)]))
def _(p, f, t, i, T):
    p.scrim(0.88); y = p.head(t, "10", "BACK TO THE CRASH", "A test that has to crash") + 10
    for k, (name, words) in enumerate((("Soft landing", "0.68 m/s at the ground, 0.4 m from the point"), ("Target moved 40 m", "0.66 m/s, 0.4 m from the point"), ("Quarter of the pressure", "14.2 m/s: must be reported as a crash"), ("Work on the ground", "17 checks, and no two parts inside each other"), ("Gas in the nozzle", "0.7 % from the formula, 1.5 allowed"))):
        a = seen(t, 5.8 + k*1.1); hot = k == 2; p.line([(LEFT+3, y+3), (LEFT+9, y+9), (LEFT+20, y-4)], ORANGE, a, 3.2); p.text(LEFT+40, y+12, name, 26, a, WHITE, "Medium"); p.text(LEFT+40, y+43, words, 21, a, WHITE if hot else SOFT); y += 84
    code(p, LEFT, y+20, ("$ tools/test.sh",), seen(t, 4.6))

# ---------------------------------------------------------------- 11
@scene("limits", 11, ("c", [(0, LATER+190.2), (11, LATER+200.0)]))
def _(p, f, t, i, T):
    p.dim(0.42*seen(t, 0)); p.scrim(0.8, 1300); y = p.head(t, "11", "LIMITS", "What it does not know yet") + 16
    for k, (name, words) in enumerate((("Boulders", "the ship cannot see them, so it cannot dodge"), ("Fuel", "never sloshes, never boils"), ("Legs", "never bend"), ("Dust", "may be several times wrong"), ("Crews", "check and wait: these two minutes would take hours"))):
        a = seen(t, 0.8 + k*1.3); p.text(LEFT, y, name, 28, a, WHITE, "Medium"); p.text(LEFT+180, y, words, 24, a, SOFT); y += 60

# ---------------------------------------------------------------- 12
CODE = (("Describe the bodies", "OpenUSD  ·  landing.usda", ('def Xform "Ship" (', '    apiSchemas = ["PhysicsRigidBodyAPI", "PhysicsMassAPI"]', ')', '{', '    double inputs:force_y.connect = <Engines.outputs:force_y>', '    double inputs:mass.connect    = <Engines.outputs:mass_kg>', '}')),
        ("Write the physics as equations", "Modelica  ·  LandingEngines.mo", ('thrust_n  = raptor*raptor_full_n + landing*landing_n;', 'der(used) = (raptor*raptor_full_n/raptor_isp_s', '            + landing*landing_n/ring_isp_s)/g0;', 'mass_kg   = dry_kg + propellant_kg;')),
        ("Say what waits for what", "Rhai  ·  mission.rhai", ('#{ name: "gantry", set_ports: hoist + "/GantryMotor",', '   ports: #{ command: 1.0 } },', '#{ wait_ports: [[hoist + "/GantryMotor.reached",', '                 ">", 0.5]], timeout: 40.0 },')),
        ("Add a test that can fail", "Shell  ·  tools/test.sh", ('PASS SoftLanding', 'PASS DivertedLanding', 'PASS HardLandingIsFound', 'PASS SurfaceOperations', 'PASS NozzleMatchesFormula')))
@scene("build", 20)
def _(p, f, t, i, T):
    y0 = p.head(t, "12", "YOUR TURN", "Build your own"); each = 3.2; k = min(int(max(t-0.6, 0)/each), 3); y = y0 + 20
    for j, (name, *_r) in enumerate(CODE): a = seen(t, 0.4 + 0.15*j)*(1 if j == k else 0.5); p.text(LEFT, y+10, str(j+1), 27, a, ORANGE if j == k else WHITE, "Medium"); p.text(LEFT+42, y+10, name, 27, a, WHITE, "Medium" if j == k else "Regular"); y += 62
    name, file, lines, *_r = CODE[k]; a = seen(t, 0.6 + k*each, 0.6 + (k+1)*each if k < 3 else 1e9, 0.25); x, top, w = 830, 236, 1006; high = 116 + 44*len(lines); p.round_box(x, top, w, high, 6); p.ink((1, 1, 1), 0.07*a); p.c.fill(); p.spaced(x+34, top+44, file.upper(), 14, a, SOFT, 1.4)
    for j, line in enumerate(lines): p.text(x+34, top+98+44*j, line, 23.5, a, WHITE, "Code")
    p.text(x, top+high+42, "Shortened from the files of this mission.", 19, a, GREY)
    a = seen(t, 13.4); p.para(LEFT, 760, "First a box, a force and gravity. Check that by hand.", 30, 900, a, WHITE); p.ink(ORANGE, a); p.c.rectangle(LEFT, 900, 44, 2); p.c.fill(); p.text(LEFT, 948, "All files, assumptions and sources:  github.com/LunCoSim/lunar-starship", 27, a, WHITE, "Medium")

# ---------------------------------------------------------------- the end
def logo():
    from PIL import Image
    im = Image.open(LOGO).convert("RGBA"); a = np.array(im).astype(float); q = a[..., 3:]/255; return picture_of(a[..., :3]/255*q)
@scene("end", 7)
def _(p, f, t, i, T):
    a = seen(t, 0.3, 6.7, 0.8); s = f.once("logo", logo); h = 78; w = s.get_width()*h/s.get_height(); p.image(s, (W-w)/2, 390, w, h, a); p.text(W/2, 546, "A virtual universe to design real space missions", 28, a, WHITE, "Regular", "m"); p.ink(ORANGE, a); p.c.rectangle(W/2-28, 589, 56, 2); p.c.fill()
    p.text(W/2, 640, "Free and open source. Forces, engines, gas and motion are computed, then drawn.", 19, a, (.75, .75, .75), "Regular", "m"); p.text(W/2, 672, "Terrain  NASA LROC, LOLA    ·    Music  “Inevitable” by vitalezzz, CC0    ·    Voice  synthetic, MiniMax    ·    Not affiliated with SpaceX", 17, a, (.55, .55, .55), "Regular", "m")

# ---------------------------------------------------------------- putting it together
LONG = sum(s[1] for s in SCENES)
def size(): w, h = os.environ.get("SIZE", "3840x2160").split("x"); return int(w), int(h)
class Studio:
    def __init__(self, takes): self.film = Film(*takes); self.shots = {}; self.size = size()
    def frame(self, k, n):
        name, seconds, footage, draw = SCENES[k]; w, h = self.size; t = n/FPS; T, i = self.film.a, 0
        if footage: T = getattr(self.film, footage[0]); i = T.at(sim_at(footage[1], t)); raw = bytearray(self.shots.setdefault(footage[0], Footage(T, self.size)).picture(i))
        else: raw = bytearray(w*h*4)
        s = cairo.ImageSurface.create_for_data(raw, cairo.FORMAT_RGB24, w, h); p = Pen(s, w/W); draw(p, self.film, t, i, T)
        if name != "end":
            p.plate(W-LEFT-334, 32, 346, 30, 0.38); p.spaced(W-LEFT, 52, LABEL, 14, 0.85, WHITE, 1.6, "r"); start = sum(x[1] for x in SCENES[:k]); x = 0
            for j, sc in enumerate(SCENES[:-1]):                                 # the chapters along the lower edge
                q = (W)*sc[1]/(LONG-SCENES[-1][1]); go = 1 if j < k else 0 if j > k else t/seconds; p.ink(WHITE, 0.16); p.c.rectangle(x, H-5, q-3, 5); p.c.fill(); p.ink(ORANGE if j == k else WHITE, 0.95 if j == k else 0.55); p.c.rectangle(x, H-5, (q-3)*go, 5); p.c.fill(); x += q
        cut = min(ease(t/0.35), ease((seconds-t)/0.35)); p.dim(1-cut) if cut < 1 else None; s.finish(); return raw
def make(job):
    takes, k, out = job; part = out.with_suffix(".part.mp4"); studio = Studio(takes); w, h = studio.size; name, seconds, *_ = SCENES[k]; quick = os.environ.get("QUICK")
    coder = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"] if quick else ["-c:v", "libx265", "-preset", "medium", "-crf", "20", "-x265-params", "log-level=error:pools=10:frame-threads=2", "-tag:v", "hvc1"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", *coder, str(part)], stdin=subprocess.PIPE)
    for n in range(round(seconds*FPS)): p.stdin.write(studio.frame(k, n))
    p.stdin.close(); assert p.wait() == 0, name; part.rename(out); print("made", name, flush=True); return out
def main(*a):
    takes, out = a[:5], Path(a[5])
    if len(a) > 6:
        out.mkdir(exist_ok=True, parents=True); studio = Studio(takes); names = [s[0] for s in SCENES]; from PIL import Image
        for want in a[6].split(","):
            name, t = want.split(":"); raw = studio.frame(names.index(name), round(float(t)*FPS)); Image.frombytes("RGB", studio.size, bytes(raw), "raw", "BGRX").save(out/f"{names.index(name):02d}_{name}_{float(t):04.1f}.png")
        return
    from concurrent.futures import ProcessPoolExecutor
    parts = out.parent/(out.stem + "-parts"); parts.mkdir(exist_ok=True); only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    jobs = [(takes, k, parts/f"{k:02d}.mp4") for k in sorted(range(len(SCENES)), key=lambda k: -SCENES[k][1]) if not only or SCENES[k][0] in only]
    if os.environ.get("RESUME"): jobs = [j for j in jobs if not j[2].exists()]            # go on where an earlier run was stopped
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as pool: list(pool.map(make, jobs))
    listing = parts/"list.txt"; listing.write_text("".join(f"file '{(parts/f'{k:02d}.mp4').resolve()}'\n" for k in range(len(SCENES))))
    # The track is shorter than the film: it goes round, one end laid over the next beginning.
    song = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(MUSIC)], capture_output=True, text=True).stdout); turns = math.ceil(LONG/(song-6)) + 0; chain = "[1:a]" if turns == 1 else ""
    mix = "".join(f"[{k+1}:a]aresample=48000[m{k}];" for k in range(turns)); last = "m0"
    for k in range(1, turns): mix += f"[{last}][m{k}]acrossfade=d=6[x{k}];"; last = f"x{k}"
    voice = Path(os.environ["VOICE"]) if os.environ.get("VOICE") else None; spoken = __import__("voiceover").plan(voice) if voice else []; first = turns+1
    mix += f"[{last}]atrim=0:{LONG:.3f},volume={-11 if voice else -9}dB,afade=t=in:d=0.8,afade=t=out:st={LONG-5:.2f}:d=5[song];"
    if spoken:                       # one track of all lines; the music goes down while somebody speaks
        for k, (_, start, *_r) in enumerate(spoken): mix += f"[{first+k}:a]aresample=48000,aformat=channel_layouts=mono,adelay={round(start*1000)}:all=1[v{k}];"
        mix += "".join(f"[v{k}]" for k in range(len(spoken))) + f"amix=inputs={len(spoken)}:normalize=0:dropout_transition=0,highpass=f=70,loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={LONG:.3f},asplit=2[say][key];"
        mix += "[song][key]sidechaincompress=threshold=0.02:ratio=6:attack=120:release=900:makeup=1[low];[low][say]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=disabled[a]"
        stamp = lambda q: f"{int(q)//3600:02d}:{int(q)//60%60:02d}:{int(q)%60:02d},{round(q%1*1000)%1000:03d}"
        out.with_suffix(".srt").write_text("\n".join(f"{k+1}\n{stamp(b)} --> {stamp(b+d)}\n{words}\n" for k, (_, b, d, words) in enumerate(spoken)))
    else: mix += "[song]alimiter=limit=0.84:level=disabled[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), *sum((["-i", str(MUSIC)] for _ in range(turns)), []), *sum((["-i", str(q[0])] for q in spoken), []), "-filter_complex", mix, "-map", "0:v", "-map", "[a]", "-t", f"{LONG:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        "-metadata", "title=One number from a crash: how a Moon landing is simulated", "-metadata", "comment=Physics simulation in LunCoSim, not AI-generated video. Music: Inevitable by vitalezzz, CC0" + (". Voice: synthetic, MiniMax" if voice else ""), *([] if os.environ.get("QUICK") else ["-tag:v", "hvc1"]), str(out)], check=True)
    at = 0
    for name, seconds, *_ in SCENES: print(f"{int(at)//60}:{int(at)%60:02d} {name}"); at += seconds
if __name__ == "__main__": main(*sys.argv[1:])
