#!/usr/bin/env python3
"""The teaching film, five minutes: how the lunar landing is simulated, with the equations, the data and the assumptions behind it.

    tools/explain_take.sh LANDING.mp4 57                                       the landing from the teaching cameras
    tools/explain_take.sh GROUND.mp4 160 3840x2160 surface                     the work on the ground, from the scene that starts there
    tools/nozzle_take.sh NOZZLE.mp4 24                                         the gas inside the engine
    tools/dust/compare.sh GAS_DIR                                              the gas of both kinds of engine
    tools/explain.py LANDING.mp4 GROUND.mp4 NOZZLE.mp4 GAS_DIR OUT.mp4                      the film
    tools/explain.py LANDING.mp4 GROUND.mp4 NOZZLE.mp4 GAS_DIR OUT_DIR/ braking:12,power:9  stills: scene and second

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
    def __init__(self, landing, ground, nozzle, gas):
        self.a, self.c, self.n, self.gas_dir = Take(landing), Take(ground), Take(nozzle), Path(gas); self.cache = {}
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
@scene("open", 16, ("a", [(0, 32.6), (16, 48.6)]))
def _(p, f, t, i, T):
    a = seen(t, 0.3); p.scrim(0.70*a, 1150); down = T.sim[i] >= T.step["landed"]; v = 0.7 if down else T.get("Ship/Guidance.descent_mps", i); h = 0 if down else max(T.get("Ship/Guidance.height_m", i), 0)
    big(p, LEFT, 800, f"{h:.0f} m", "HEIGHT", a); big(p, LEFT+260, 800, f"{v:.1f} m/s", "TOUCHDOWN SPEED" if down else "DESCENT SPEED", a)
    a = seen(t, 0.9); p.spaced(LEFT, 340, "LUNCOSIM", 17, a, ORANGE, 3); p.text(LEFT, 420, "How we simulated", 66, a); p.text(LEFT, 498, "a Starship landing", 66, a)

# ---------------------------------------------------------------- 1
@scene("braking", 34, ("a", [(0, 0.3), (34, 32.3)]))
def _(p, f, t, i, T):
    p.scrim(); sim = T.sim[i]; G_ = lambda n: T.get(f"Ship/Guidance.{n}", i); h = G_("height_m"); y = p.head(t, "1", "DESCENT", "Braking and guidance")
    a = seen(t, 0.8, 10.4); big(p, LEFT, y+30, f"{T.get('Ship/Engines.mass_kg', i)/1000:.0f} t", "MASS", a); big(p, LEFT+290, y+30, f"{G_('speed_mps'):.0f} m/s", "SPEED", a)
    p.facts(y+120, (("assumed", "Ship 120 t, propellant for landing 30 t, propellant for the flight back 136 t"),), t, 2.5, 1, 23) if t < 10.6 else None
    a = seen(t, 11.0, 20.8); big(p, LEFT, y+30, f"{T.get('Ship/Engines.raptor_level', i)*100:.0f} %", "THRUST OF ONE RAPTOR", a)
    if 11 < t < 21: p.facts(y+120, (("published", "Raptor: 2.3 MN of thrust at sea level"), ("assumed", "One engine. Two would be too strong, even at their minimum of 40 % each")), t, 12.5, 1.5, 23)
    a = seen(t, 21.3); p.formula(LEFT, y+20, "a  =  12 d / T^{2}  −  6 v / T", a, 38); p.para(LEFT, y+66, "a: acceleration that the guidance asks for\nd: distance to the landing point\nv: horizontal speed\nT: time left", 23, COL, a*seen(t, 22.4))
    p.para(LEFT, y+212, "Form of the Apollo descent guidance (Klumpp, 1974), solved 60 times per second. The vertical direction uses a similar equation.", 22, COL, a*seen(t, 26.0))
    a = seen(t, 2.0); k = T.sim <= 47.4; ts = T.sim[k]; marks = ((3.5, "Raptor on"), (32.7, "landing engines")); p.plot(LEFT, 680, COL, 100, ts, T.v["Ship/Guidance.height_m"][k], sim, "HEIGHT", f"{h/1000:.2f} km" if h >= 1000 else f"{h:.0f} m", 2300, a, marks=marks); p.plot(LEFT, 860, COL, 100, ts, T.v["Ship/Guidance.speed_mps"][k], sim, "SPEED", f"{G_('speed_mps'):.0f} m/s", 140, a, marks=marks)

# ---------------------------------------------------------------- 2
NOZZLE_PACE = 0.5                    # milliseconds of the gas for a second of the film
def parcels(T, knots, seconds, count=420):
    """Grains carried by the speeds the simulation has, picture by picture: distance behind the throat (m), speed there (m/s), place across (-1 to 1).
    While the engine starts they follow the steady flow's path, slowed by the flow there is."""
    now = lambda n, i: np.array([T.v[f"/Nozzle/Flow.{n}[{k}]"][i] for k in range(1, 49)]); steady = T.at(12.0); x_at, u1 = now("x_m", steady), now("speed_mps", steady); rng = np.random.default_rng(3); across, phase = rng.uniform(-0.95, 0.95, count), rng.random(count)
    grid = np.linspace(-0.45, 2.3, 900); time = np.concatenate([[0], np.cumsum(np.diff(grid)/np.interp(grid[:-1], x_at, u1))]); gone = 0; out = []; full = T.v["/Nozzle/Flow.flow_kgs"][steady]
    for n in range(round(seconds*FPS)):
        i = T.at(sim_at(knots, n/FPS)); gone += (sim_at(knots, (n+1)/FPS) - sim_at(knots, n/FPS))/1000*min(1, max(0, T.v["/Nozzle/Flow.flow_kgs"][i]/full)); x = np.interp((phase*time[-1] + gone) % time[-1], time, grid); out.append((x, np.interp(x, x_at, now("speed_mps", i))))
    return across, out
NOZZLE_KNOTS = [(0, 0.0), (2.0, 0.0), (45.0, 21.5)]
@scene("nozzle", 45, ("n", NOZZLE_KNOTS))
def _(p, f, t, i, T):
    F = lambda n: T.get(f"/Nozzle/Flow.{n}", i); row = lambda n: np.array([F(f"{n}[{k}]") for k in range(1, 49)]); r = ship_shape.nozzle_r; at = lambda x, y: T.project(i, (x, -y, 0.0)); xs = row("x_m")
    across, drift = f.once("parcels", lambda: parcels(T, NOZZLE_KNOTS, 45)); x, u = drift[min(round(t*FPS), len(drift)-1)]; a = seen(t, 1.5)
    for q, z, v in zip(across, x, u):
        if v < 25: continue
        long = v*2.6e-5; z1 = z - long; w0, w1 = (r(min(k, 1.70)) + max(0, k-1.70)*0.45 for k in (z, z1)); p.line([at(q*w1, z1), at(q*w0, z)], WHITE, a*0.55*(1 if z < 1.7 else max(0, 1-(z-1.7)/0.6)), 1.9)
    s = seen(t, 16.0, 23.8, 0.8)                                                  # the slices the balances are kept for
    for k in range(48):
        z = (xs[k]+xs[k-1])/2 if k else -0.45; p.line([at(-r(z), z), at(r(z), z)], WHITE, 0.5*s*ease((t-16.0)*14-k*0.6), 1.3)
    M = row("mach"); a = seen(t, 24.6)
    if (M > 1).any() and a > 0:
        k = int(np.argmax(M > 1)); z = xs[k-1] + (1-M[k-1])/(M[k]-M[k-1])*(xs[k]-xs[k-1]) if k else xs[0]; p.line([at(-r(z)-0.10, z), at(r(z)+0.16, z)], ORANGE, a, 3); e = at(r(z)+0.19, z); p.text(e[0], e[1]+2, "throat", 24, a, WHITE, "Medium"); p.text(e[0], e[1]+30, "speed of sound", 19, a, SOFT)
    e = at(0.30, -0.36); a = seen(t, 4); p.text(e[0], e[1], f"{F('pressure_bar[1]')/10:.0f} MPa", 27, a, WHITE, "Medium", steady=True); e = at(0.78, 1.56); p.text(e[0], e[1], f"{F('exit_mps')/1000:.1f} km/s" if F("exit_mps") > 50 else "", 27, a, WHITE, "Medium"); p.text(e[0], e[1]+30, f"{F('exit_bar')*100:.0f} kPa" if F("exit_mps") > 50 else "", 20, a, SOFT)
    y = p.head(t, "2", "ENGINE", "Rocket thrust equation"); a = seen(t, 0.8); p.formula(LEFT, y+16, "F  =  ṁ · v  +  p · A", a, 38)
    b = seen(t, 3.0, 11.6); p.para(LEFT, y+62, "F: thrust\nṁ: gas leaving the engine, kg per second\nv: speed of the gas at the exit\np, A: pressure and area at the exit", 23, COL, b); p.facts(y+212, (("published", "Pressure in the chamber 30 MPa, 300 times the air pressure on Earth"), ("assumed", "Throat 23 cm wide, gas at 3300 °C")), t, 5.0, 1.5, 23) if t < 11.8 else None
    b = seen(t, 12.0, 23.8); p.para(LEFT, y+62, "Gas simulation with the Euler equations, the standard equations for gas flow without friction. Momentum in one slice:", 24, COL, b); code(p, LEFT, y+178, ("der(mom[i]) = (f2[i]*A[i]", "  - f2[i+1]*A[i+1]", "  + p[i]*(A[i+1] - A[i]))/V[i]"), b*seen(t, 14.0))
    p.para(LEFT, y+340, "Change = flow in − flow out + push of the wall", 22, COL, b*seen(t, 15.5), WHITE); p.para(LEFT, y+392, f"Shown 2000 times slower. Time since engine start: {F('gas_ms'):.1f} ms", 21, COL, b)
    a = seen(t, 24.4); p.para(LEFT, y+62, "Gas simulation after the flow becomes steady:", 24, COL, a)
    for n, (name, value) in enumerate((("Mass flow", f"{F('flow_kgs'):.0f} kg/s"), ("Exhaust speed", f"{F('exit_mps'):.0f} m/s"), ("Exit pressure", f"{F('exit_bar')*100:.0f} kPa"))): b = a*seen(t, 25.2+0.8*n); p.text(LEFT, y+118+44*n, name, 24, b, SOFT); p.text(LEFT+COL, y+118+44*n, value, 24, b, WHITE, "Medium", "r")
    k = T.sim <= 12; ideal = T.get("/Nozzle/Formula.raptor_full_n", i)/0.97e6
    p.plot(LEFT, 620, COL, 170, T.sim[k], (T.v["/Nozzle/Flow.thrust_wall_n"]/1e6)[k], min(T.sim[i], 11.9), "THRUST, GAS SIMULATION", f"{F('thrust_wall_n')/1e6:.2f} MN", 2.9, a, level=(ideal, f"thrust equation {ideal:.2f} MN") if t > 37 else None)
    p.para(LEFT, 850, "Difference 0.7 %. The landing uses the equation, minus 3 % for losses in a real nozzle.", 24, COL, seen(t, 40), WHITE)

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
@scene("gas", 35)
def _(p, f, t, i, T):
    h = 10 if t < 13.9 else 5; y = p.head(t, "3", "LANDING ENGINES", "Exhaust pressure on the ground"); p.para(LEFT, y, f"Gas simulation, 680 kN of thrust in both cases, feet {h} m above the ground", 24, COL*2+420, seen(t, 0.8)); fade = seen(t, 0.6, 13.7, 0.3) if t < 13.9 else seen(t, 13.9, soft=0.3); peak = {}
    for kind, x, name in (("under", LEFT, "ONE ENGINE UNDER THE SHIP"), ("ring", 984, "24 ENGINES, 33 M ABOVE THE FEET")):
        press = gas_panel(p, f, kind, h, x, 330, 852, 390, fade, t); peak[kind] = float(press.max()); p.spaced(x, 316, name, 15, seen(t, 0.6)); r = (np.arange(200)+0.5)*0.25; k = 8.52; a = fade*seen(t, 3.5); top = 12000.0
        pts = [(x+426+s*q*k, 880 - 130*v/top) for s, sel in ((-1, slice(None, None, -1)), (1, slice(None))) for q, v in zip(r[sel], press[:200][sel])]; p.line([(x, 880), (x+852, 880)], GREY, a*0.7, 1.2); p.line(pts, ORANGE, a, 3); p.spaced(x, 748, "PRESSURE ON THE GROUND", 14, a); j = int(press.argmax()); px = x+426+(j+0.5)*0.25*k; p.text(px+16, max(880-130*press[j]/top+8, 774), f"{press[j]/1000:.1f} kPa", 27, a, WHITE, "Medium", halo=0.5)
    p.text(LEFT, 950, f"{peak['under']/peak['ring']:.0f} times higher maximum pressure with one engine", 34, seen(t, 23.9, 28.2), WHITE)
    p.facts(950, (("assumed", "24 engines, 45 kN each, tilted 13.5° outwards"), ("", "Not included: friction at the ground, the gaps between the 24 jets, the legs")), t, 28.6, 1.6, 24, width=1750, gap=16)

# ---------------------------------------------------------------- 4
@scene("dust", 21, ("a", [(0, 36.0), (11.3, 47.3), (14, 50.0), (21, 50.0)]))
def _(p, f, t, i, T):
    p.scrim(0.86); y = p.head(t, "4", "DUST", "Soil lifted by the exhaust"); D = lambda n: T.get(f"Dust/Soil.{n}", i); a = seen(t, 0.8)
    big(p, LEFT, y+30, f"{D('erosion_kg_s')/1000:.1f} t/s", "RATE", a); big(p, LEFT+290, y+30, f"{D('eroded_kg')/1000:.0f} t", "TOTAL", a)
    p.facts(y+130, (("published", "Soil lifted grows with gas density times speed squared (Metzger, 2024)"), ("assumed", "Soil starts to move at a pressure of 8 Pa. With this value a small lander lifts dust from 13 m. Blue Ghost saw it at 14 to 17 m")), t, 3.0, 3.0, 23)

# ---------------------------------------------------------------- 5
def ship_solids(p, T, i, a, t):
    """The collision shape, piece by piece, from the list the scene is written from."""
    at = lambda q: T.project(i, T.on("Ship", q, i)); hulls, bars = ship_shape.ship_solids(); eye = T.camera(i)[:3]
    for k, (name, pts, edges) in enumerate(hulls):
        b = a*ease((t-1.0-0.22*k)/0.5); col = ORANGE if name.startswith("Garage") else WHITE; mid = np.mean(pts, 0); mid = mid if name.startswith("Raptor") else np.array([0, mid[1], 0])
        if b <= 0: continue
        see = [at(q) for q in pts]; near = [np.dot(rot(T.turn("Ship", i), np.array(q) - mid)*(1, 0, 1), eye - T.place("Ship", i)) > 0 for q in pts]
        for m, n in edges: p.line([see[m], see[n]], col, b*(0.95 if near[m] or near[n] else 0.25), 1.8)
    slid = []
    for n, ang in enumerate(ship_shape.LEG_AT): hip, knee, foot = (np.array(q) for q in ship_shape.strut(ang)); slid.append((foot-hip)/np.linalg.norm(foot-hip)*T.get(f"Leg{n}.displacement", i)); bars.append((f"Piston{n}", knee, foot + slid[n], 0.2))
    for k, (name, u, v, r) in enumerate(bars): p.line([at(u), at(v)], WHITE, 0.9*a*ease((t-4.6-0.1*k)/0.5), 3.4 if r > 0.15 else 2)
    for n, ang in enumerate(ship_shape.LEG_AT):
        x, _, z = ship_shape.pol(8.4, ang, 0)
        for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q = at(np.array((x+0.7*dx, -19.8, z+0.7*dz)) + slid[n]); q and p.dot(q, 3.6, ORANGE, a*ease((t-6.4-0.2*n)/0.4))
@scene("shape", 24, ("c", [(0, LATER+181.4), (24, LATER+189.2)]))
def _(p, f, t, i, T):
    p.dim(0.66*seen(t, 0.5, soft=1.2)); p.scrim(); ship_solids(p, T, i, seen(t, 0.6), t); y = p.head(t, "5", "GROUND CONTACT", "Collision shape and terrain")
    y = p.para(LEFT, y, "48 solid parts. The contact forces are calculated on them.", 25, COL, seen(t, 1.4)) + 26
    p.facts(y, (("published", "Heights every 4 m around the landing point, from the Lunar Reconnaissance Orbiter"), ("assumed", "Smaller craters, added by us. Wheels and feet touch them")), t, 14.8, 3.6, 23)

# ---------------------------------------------------------------- 6
@scene("legs", 27, ("a", [(0, 46.6), (4, 48.0), (16, 56.1), (27, 56.1)]))
def _(p, f, t, i, T):
    p.scrim(); m = T.get("Ship/Engines.mass_kg", i); legs = range(len(ship_shape.LEG_AT)); show = seen(t, 0.6); slide = [-100*T.get(f"Leg{n}.displacement", i) for n in legs]; loads = [sum(max(T.calm(f"Foot{n}/Pad{c}.contact_force", i), 0) for c in "abcd") for n in legs]; total = sum(loads)
    for n in legs:
        x, _, z = ship_shape.pol(8.4, ship_shape.LEG_AT[n], 0); q = loads[n]; p.force(T, i, T.on("Ship", (x, -20, z), i) + np.array((0, slide[n]/100, 0)), (0, q, 0), 4.2e-5, f"{q/1e3:.0f} kN" if t > 15.5 else "", show, big=23)
    y = p.head(t, "6", "TOUCHDOWN", "Landing legs"); a = seen(t, 0.8); big(p, LEFT, y+30, f"{max(slide):.0f} cm", "LARGEST COMPRESSION", a); big(p, LEFT+330, y+30, f"{total/1e3:.0f} kN", "LOAD ON FOUR LEGS", a)
    k = (T.sim >= T.step["landed"]-0.7) & (T.sim <= 56.1); every = f.once("legs", lambda: sum(np.nan_to_num(T.v[f"Foot{n}/Pad{c}.contact_force"]) for n in legs for c in "abcd")); comp = np.max([-100*T.v[f"Leg{n}.displacement"] for n in legs], 0)
    p.plot(LEFT, 420, COL, 120, T.sim[k], comp[k], T.sim[i], "LARGEST COMPRESSION", f"{max(slide):.0f} cm", None, a); p.plot(LEFT, 610, COL, 120, T.sim[k], every[k]/1e3, T.sim[i], "LOAD", f"{total/1e3:.0f} kN", None, a, level=(m*G/1e3, "weight of the ship"))
    p.facts(800, (("assumed", "Per leg: spring 1 MN/m, damper 0.3 MN·s/m, travel 0.8 m"), ("published", "Apollo legs: up to 3 m/s (NASA, 1973)")), t, 16.5, 1.6, 23)

# ---------------------------------------------------------------- 7
@scene("machines", 34, ("c", [(0, 57.6), (13, 63.0), (21, 72.0), (21.05, 74.0), (34, 93.0)]))
def _(p, f, t, i, T):
    sim = T.sim[i]; p.scrim(0.88); y = p.head(t, "7", "OPERATIONS", "Conops as a behavior tree") + 6; a = seen(t, 10.6); x = LEFT + 22
    steps = (("doors", "Open the doors", "ship has landed"), ("gantry", "Move the gantry out", "doors are open"), ("hoist", "Lower the platform", "gantry has stopped"), ("ramp", "Unfold the ramp", "platform is on the ground"), ("released", "Release the rover", "ramp is down"))
    p.round_box(LEFT, y, COL, 58, 5); p.ink((1, 1, 1), 0.12*a); p.c.fill(); p.text(LEFT+20, y+37, "Unload the rover", 27, a, WHITE, "Medium"); p.text(LEFT+COL-20, y+36, "one step after another", 20, a, SOFT, "Regular", "r"); top = y + 58; y += 78; p.line([(x, top), (x, y+4*104+44)], GREY, a, 2)
    for k, (key, name, words) in enumerate(steps):
        on = sim >= T.step[key]; done = k+1 < len(steps) and sim >= T.step[steps[k+1][0]]; now = on and not done; b = a*seen(t, 11.4+0.5*k); p.line([(x, y+44), (x+34, y+44)], GREY, b, 2)
        p.round_box(x+34, y, COL-56, 88, 5); p.ink(ORANGE if now else (1, 1, 1), (0.26 if now else 0.07)*b); p.c.fill(); c = b*(1 if on else 0.6); p.text(x+54, y+35, "wait until", 20, c, SOFT); p.text(x+152, y+35, words, 22, c, WHITE); p.text(x+54, y+69, "then", 20, c, SOFT); p.text(x+152, y+69, name, 24, c, WHITE, "Medium")
        if done: p.line([(LEFT+COL-52, y+44), (LEFT+COL-45, y+51), (LEFT+COL-32, y+35)], ORANGE, b, 3)
        y += 104

# ---------------------------------------------------------------- 8
def wheels(p, T, i, a, scale=1.1e-3, words=True):
    out = {}; cam = T.camera(i)[:3]; hub = lambda n: np.linalg.norm(T.on("Rover", ship_shape.WHEEL[n], i) - cam); near = sorted(ship_shape.WHEEL, key=hub)[:2] if T.wheel(i) else []
    for name, w in T.wheel(i).items():
        n, sag = w[0], w[1]; out[name] = (n, sag); side = ship_shape.WHEEL[name]; at = T.on("Rover", (side[0], side[1]-ship_shape.WHEEL_R, side[2]), i); b = a if name in near else 0.4*a
        if n > 5: p.force(T, i, at, (0, n, 0), scale, f"{n/1e3:.2f} kN" if words and name in near else "", b, big=22, width=6); p.force(T, i, at, w[2:5], scale*2, "", b, WHITE, 4.5)
    return out
@scene("rover", 18, ("c", [(0, LATER+103.4), (5, LATER+108.4), (5.05, LATER+111.0), (18, LATER+124.0)]))
def _(p, f, t, i, T):
    p.scrim(); sim = T.sim[i]; wheels(p, T, i, seen(t, 0.8), words=False); y = p.head(t, "8", "ROVER", "Suspension and wheel loads")
    y = p.facts(y+4, (("assumed", "Rover 950 kg, power station 490 kg"),), t, 1.5, 1, 23)
    k = (T.sim >= LATER+102) & (T.sim <= LATER+133); table = f.once("load", lambda: {n: np.array([T.wheel(j).get(n, (0, 0))[0] for j in np.nonzero(k)[0]])/1e3 for n in ship_shape.WHEEL}); a = seen(t, 3); q = table["RR"]
    p.plot(LEFT, 620, COL, 110, T.sim[k], (table["FL"]+table["FR"])/2, sim, "LOAD ON A FRONT WHEEL", f"{np.interp(sim, T.sim[k], (table['FL']+table['FR'])/2):.2f} kN", 1.8, a); p.plot(LEFT, 810, COL, 110, T.sim[k], q, sim, "LOAD ON THE RIGHT REAR WHEEL", f"{np.interp(sim, T.sim[k], q):.2f} kN", 1.0, a)
    if np.interp(sim, T.sim[k], q) < 0.004: p.text(LEFT+COL, 960, "no contact", 25, a, ORANGE, "Medium", "r")

# ---------------------------------------------------------------- 9
@scene("power", 14, ("c", [(0, LATER+168.0), (11, LATER+180.4), (14, LATER+180.4)]))
def _(p, f, t, i, T):
    p.scrim(); y = p.head(t, "9", "POWER", "Solar array"); p.formula(LEFT, y+14, "P  =  1361 W/m^{2} · A · η · cos θ", seen(t, 0.8), 34)
    p.facts(y+80, (("", "A: area of the solar cells, 26 m^{2}\nη: efficiency, 28 %\nθ: angle between the panel and the Sun"), ("assumed", "Cells 30 % efficient, 7 % lost in wiring and dust")), t, 1.8, 2.4, 23)
    k = (T.sim >= LATER+157) & (T.sim <= LATER+183); p.plot(LEFT, 700, COL, 170, T.sim[k], T.v["Station.power_kw"][k], T.sim[i], "SOLAR POWER", f"{T.get('Station.power_kw', i):.1f} kW", 11.5, seen(t, 1.5))

# ---------------------------------------------------------------- 11
@scene("limits", 9, ("c", [(0, LATER+190.2), (9, LATER+198.0)]))
def _(p, f, t, i, T):
    p.dim(0.42*seen(t, 0)); p.scrim(0.8, 1300); y = p.head(t, "10", "LIMITS", "Not simulated yet") + 16
    for k, (name, words) in enumerate((("Propellant", "movement of the liquid in the tanks"), ("Navigation", "sensor errors, detection of boulders"), ("Structure", "damage in a hard landing"))):
        a = seen(t, 0.8 + k*1.9); p.text(LEFT, y, name, 28, a, WHITE, "Medium"); p.text(LEFT+200, y, words, 24, a, SOFT); y += 60

# ---------------------------------------------------------------- 12
CODE = (("Describe the objects", "OpenUSD  ·  landing.usda", ('def Xform "Ship" (', '    apiSchemas = ["PhysicsRigidBodyAPI", "PhysicsMassAPI"]', ')', '{', '    double inputs:force_y.connect = <Engines.outputs:force_y>', '    double inputs:mass.connect    = <Engines.outputs:body_kg>', '}')),
        ("Write the physics equations", "Modelica  ·  LandingEngines.mo", ('thrust_n  = raptor*raptor_full_n + landing*landing_n;', 'der(used) = (raptor*raptor_full_n/raptor_isp_s', '            + landing*landing_n/ring_isp_s)/g0;', 'mass_kg   = dry_kg + propellant_kg;')),
        ("Define the conops as a behavior tree", "Rhai  ·  mission.rhai", ('#{ name: "gantry", set_ports: hoist + "/GantryMotor",', '   ports: #{ command: 1.0 } },', '#{ wait_ports: [[hoist + "/GantryMotor.reached",', '                 ">", 0.5]], timeout: 40.0 },')))
@scene("build", 18)
def _(p, f, t, i, T):
    y0 = p.head(t, "11", "TOOLS", "How to build a similar simulation"); each = 4.0; k = min(int(max(t-3.0, 0)/each), 2); y = y0 + 20
    for j, (name, *_r) in enumerate(CODE): a = seen(t, 0.4 + 0.15*j)*(1 if j == k else 0.5); p.text(LEFT, y+10, str(j+1), 27, a, ORANGE if j == k else WHITE, "Medium"); p.text(LEFT+42, y+10, name, 27, a, WHITE, "Medium" if j == k else "Regular"); y += 62
    name, file, lines, *_r = CODE[k]; a = seen(t, 3.0 + k*each if k else 0.6, 3.0 + (k+1)*each if k < 2 else 1e9, 0.25); x, top, w = 830, 236, 1006; high = 116 + 44*len(lines); p.round_box(x, top, w, high, 6); p.ink((1, 1, 1), 0.07*a); p.c.fill(); p.spaced(x+34, top+44, file.upper(), 14, a, SOFT, 1.4)
    for j, line in enumerate(lines): p.text(x+34, top+98+44*j, line, 23.5, a, WHITE, "Code")
    p.text(x, top+high+42, "Shortened from the project files", 19, a, GREY)
    a = seen(t, 13.4); p.ink(ORANGE, a); p.c.rectangle(LEFT, 900, 44, 2); p.c.fill(); p.text(LEFT, 948, "Project files:  github.com/LunCoSim/lunar-starship", 27, a, WHITE, "Medium")

# ---------------------------------------------------------------- the end
def logo():
    from PIL import Image
    im = Image.open(LOGO).convert("RGBA"); a = np.array(im).astype(float); q = a[..., 3:]/255; return picture_of(a[..., :3]/255*q)
@scene("end", 5)
def _(p, f, t, i, T):
    a = seen(t, 0.3, 4.7, 0.6); s = f.once("logo", logo); h = 78; w = s.get_width()*h/s.get_height(); p.image(s, (W-w)/2, 390, w, h, a); p.text(W/2, 546, "A virtual universe to design real space missions", 28, a, WHITE, "Regular", "m"); p.ink(ORANGE, a); p.c.rectangle(W/2-28, 589, 56, 2); p.c.fill()
    p.text(W/2, 640, "Free and open source", 19, a, (.75, .75, .75), "Regular", "m"); p.text(W/2, 672, "Terrain  NASA LROC, LOLA    ·    Music  “Inevitable” by vitalezzz, CC0    ·    Voice  synthetic, MiniMax    ·    Not affiliated with SpaceX", 17, a, (.55, .55, .55), "Regular", "m")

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
    takes, out = a[:4], Path(a[4])
    if len(a) > 5:
        out.mkdir(exist_ok=True, parents=True); studio = Studio(takes); names = [s[0] for s in SCENES]; from PIL import Image
        for want in a[5].split(","):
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
        "-metadata", "title=How we simulated a Starship landing on the Moon", "-metadata", "comment=Physics simulation in LunCoSim, not AI-generated video. Music: Inevitable by vitalezzz, CC0" + (". Voice: synthetic, MiniMax" if voice else ""), *([] if os.environ.get("QUICK") else ["-tag:v", "hvc1"]), str(out)], check=True)
    at = 0
    for name, seconds, *_ in SCENES: print(f"{int(at)//60}:{int(at)%60:02d} {name}"); at += seconds
if __name__ == "__main__": main(*sys.argv[1:])
