#!/usr/bin/env python3
"""The teaching film: how the lunar landing is simulated, with the forces drawn where the simulation measured them.

    tools/explain_take.sh LANDING.mp4 57                                       the landing from the teaching cameras
    tools/explain_take.sh GROUND.mp4 160 3840x2160 surface                     the work on the ground, from the scene that starts there
    tools/explain_take.sh HARD.mp4 42 3840x2160 tests/verify_hard_landing      the landing that must fail
    tools/dust/compare.sh GAS_DIR                                              the gas of both kinds of engine
    tools/explain.py LANDING.mp4 GROUND.mp4 HARD.mp4 GAS_DIR OUT.mp4                      the film
    tools/explain.py LANDING.mp4 GROUND.mp4 HARD.mp4 GAS_DIR OUT_DIR/ braking:12,power:9  stills: scene and second

Every arrow, plot and live number comes from the takes' CSV and log. What is said in words stands in docs/MODEL.md.
VOICE=DIR adds the narrator (tools/voiceover.py DIR) and writes subtitles beside the film. SIZE=1280x720 makes a quick one. JOBS sets how many scenes are made at once (3).
"""
import math, os, struct, subprocess, sys
from pathlib import Path
import numpy as np
from explain_kit import (COL, FPS, Footage, GREY, H, LEFT, ORANGE, OPEN, Pen, ROOT, SOFT, Take, W, WHITE, cairo, ease, heights, picture_of, rot, seen, shaded)
import models as ship_shape

G = 1.623; MUSIC = ROOT/"media/music/inevitable_vitalezzz_cc0.mp3"; LOGO = ROOT/"tools/lunco_logo.png"
LABEL = "PHYSICS SIMULATION  ·  NOT AI VIDEO"
kN = lambda n: f"{n/1e3:.0f} kN" if n < 0.9995e6 else f"{n/1e6:.2f} MN"

class Film:
    def __init__(self, landing, ground, hard, gas):
        self.a, self.c, self.b, self.gas_dir = Take(landing), Take(ground), Take(hard), Path(gas); self.cache = {}
        self.late = 56.3 - self.c.step["doors"]                                  # the ground's clock against the whole mission's, which the scenes are written in
        self.c.sim = self.c.sim + self.late; self.c.step = {k: v + self.late for k, v in self.c.step.items()}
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

# ---------------------------------------------------------------- arrows used again and again
def flight(p, T, i, a=1.0, thrust=True, weight=True, speed=True, words=True, scale=14e-6, v_scale=0.22):
    """Thrust, weight and velocity of the ship, from its centre of mass."""
    com = T.place("Ship", i); m = T.get("Ship/Engines.mass_kg", i); F = np.array([T.get(f"Ship/Engines.force_{k}", i) for k in "xyz"]); n = float(np.linalg.norm(F)); v = np.array([T.get(f"Ship.velocity_{k}", i) for k in "xyz"]); s = float(np.linalg.norm(v))
    if speed and s > 1.5: p.force(T, i, com, v, v_scale, f"{s:.0f} m/s" if words else "", a*min(1, (s-1.5)/2), WHITE, 5, [11, 7], -1 if v[0] > 0 else 1, 24, "velocity")
    if weight: p.force(T, i, com, (0, -m*G, 0), scale, kN(m*G) if words else "", a, big=24, small="weight on the Moon")
    if thrust and n > 2e4: p.force(T, i, com, F, scale, kN(n) if words else "", a, small="thrust")
    p.centre(T.project(i, com), 12, a)
def attitude(p, T, i, a=1.0):
    """The thrusters that fire: each pushes the hull away from its jet."""
    full = T.get("Ship/Thrusters.thruster_n", i)
    for name, (y, at) in zip(("up", "low"), ship_shape.RCS):
        for k, ang in enumerate(at):
            q = T.get(f"Ship/Thrusters.{name}{k+1}", i)
            if q < 0.08: continue
            x, yy, z = ship_shape.pol(ship_shape.ogive(y)+0.2, ang, y); out = np.array([x, 0, z])/math.hypot(x, z); tip = T.on("Ship", (x, yy, z), i); p.force(T, i, tip + rot(T.turn("Ship", i), out)*9*q, rot(T.turn("Ship", i), -out), 9*q, "", a, ORANGE, 5)

# ---------------------------------------------------------------- 0
@scene("open", 13.5, ("a", [(0, 35.0), (12.2, 47.2), (13.5, 47.2)]))
def _(p, f, t, i, T):
    a = seen(t, 0.4, 12.8, 0.8); p.scrim(0.70*a, 1150); flight(p, T, i, seen(t, 1.6), speed=False, scale=24e-6)
    p.spaced(LEFT, 380, "LUNCOSIM  ·  HOW IT IS BUILT", 17, a, ORANGE, 3); p.text(LEFT, 462, "How to simulate", 76, a); p.text(LEFT, 546, "a Moon landing", 76, a)
    p.para(LEFT, 612, "The physics, the assumptions and the models behind our lunar Starship. The arrows are the forces the simulation worked with, frame by frame.", 25, 600, seen(t, 2.2, 12.8))
    h = max(T.get("Ship/Guidance.height_m", i), 0); p.text(LEFT, 800, f"{h:.0f} m" if h >= 10 else f"{h:.1f} m", 40, a, steady=True); p.spaced(LEFT, 832, "ABOVE THE GROUND", 14, a); p.text(LEFT+230, 800, f"{max(T.get('Ship/Guidance.descent_mps', i), 0):.1f} m/s", 40, a, steady=True); p.spaced(LEFT+230, 832, "COMING DOWN", 14, a)

# ---------------------------------------------------------------- 1
def ship_solids(p, T, i, a):
    """What the contact solver sees of the ship: a capsule and 16 small feet."""
    at = lambda q: T.project(i, T.on("Ship", q, i)); r, lo, hi, mid = 4.4, 7.5-20.1, 7.5+20.1, 7.5
    for turn in (0, math.pi/2):
        side = [(r*math.cos(turn)*s, y, r*math.sin(turn)*s) for s, ys in ((1, (lo, hi)), (-1, (hi, lo))) for y in ys]; ring = []
        ring += [(r*math.cos(turn), y, r*math.sin(turn)) for y in np.linspace(lo, hi, 9)] + [(r*math.cos(u)*math.cos(turn), hi + r*math.sin(u), r*math.cos(u)*math.sin(turn)) for u in np.linspace(0, math.pi, 17)]
        ring += [(-r*math.cos(turn), y, -r*math.sin(turn)) for y in np.linspace(hi, lo, 9)] + [(r*math.cos(u)*math.cos(turn), lo + r*math.sin(u), r*math.cos(u)*math.sin(turn)) for u in np.linspace(math.pi, 2*math.pi, 17)]
        p.line([at(q) for q in ring], ORANGE, 0.95*a, 2.2, close=True)
    for y in (lo, mid, hi): p.line([at((r*math.cos(u), y, r*math.sin(u))) for u in np.linspace(0, math.tau, 41)], ORANGE, 0.8*a, 1.6)
    for ang in ship_shape.LEG_AT:
        x, _, z = ship_shape.pol(8.4, ang, 0)
        for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            c = [at((x + 0.7*dx + 0.1*u, -20.0 + v, z + 0.7*dz + 0.1*w)) for u, v, w in ((-1, 0, 0), (1, 0, 0), (1, .4, 0), (-1, .4, 0))]; p.line(c, ORANGE, a, 2.0, close=True)
@scene("kinds", 25, ("c", [(0, LATER+184.0), (25, LATER+194.0)]))
def _(p, f, t, i, T):
    p.scrim(); y = p.head(t, "1", "WHAT IS SIMULATED", "Decide first what must be true")
    y = p.para(LEFT, y, "A film may cheat. A simulation used for engineering has to say what it solves, what it derives and what it only draws.", 25, COL, seen(t, 0.8)) + 26
    items = ((4.5, "Solved as bodies and forces", "Ship, doors, gantry, platform, ramp, rover, wheels, mast. Mass, joints, motors and contacts go to the physics engine, 60 steps a second."),
             (10.5, "Computed from the gas", "Engine thrust, exhaust, pressure on the ground and the dust it lifts. The picture is drawn from these numbers."),
             (16, "Only drawn", "Ropes and solar blankets, stretched between the bodies they join. Colours and brightness."))
    for at, name, words in items:
        a = seen(t, at); now = 1 if any(at <= t < b for b in ([items[1][0]] if at == 4.5 else [items[2][0]] if at == 10.5 else [99])) else 0.6; p.ink(ORANGE, a*now); p.c.rectangle(LEFT, y-20, 3, 104); p.c.fill(); p.text(LEFT+20, y, name, 28, a*(0.55 + 0.45*now), WHITE, "Medium"); y = p.para(LEFT+20, y+36, words, 22, COL-20, a*(0.5+0.5*now)) + 30
    s = seen(t, 5.0, 16.2); ship_solids(p, T, i, s); top = T.project(i, T.on("Ship", (0, 31, 0), i))
    if top: p.text(top[0]-90, top[1]+12, "what the contact solver sees: one capsule, 16 small feet", 20, s, SOFT, "Regular", "r", halo=0.6)

# ---------------------------------------------------------------- 2
@scene("known", 30, ("c", [(0, LATER+194.0), (30, LATER+203.0)]))
def _(p, f, t, i, T):
    p.scrim(0.88, 1150); y = p.head(t, "2", "SOURCES", "Start from what is published, mark what is not")
    rows = (("published", "52 m high, 9 m wide. Six Raptors for launch, most of the descent and the ascent"), ("published", "The last tens of metres on other engines, high on the hull, so that Raptors do not dig into the ground"),
            ("assumed", "24 such engines of 45 kN, tilted out 13.5°. No numbers are public: this is what the landing needs"), ("assumed", "120 t of ship and 136 t of propellant kept to fly home: 2.7 km/s at 370 s"), ("computed", "About 275 t at touchdown, and 446 kN of weight on the Moon"))
    y = p.facts(y+4, rows, t, 1.2, 3.4, 23)
    # dimensions on the ship itself
    at = lambda q: T.project(i, T.on("Ship", q, i)); a = seen(t, 1.6); x = 8.5
    def measure(y0, y1, off, label, a):
        u, v = at((-off, y0, 0)), at((-off, y1, 0)); p.arrow(((u[0]+v[0])/2, (u[1]+v[1])/2), u, WHITE, a, 2.5); p.arrow(((u[0]+v[0])/2, (u[1]+v[1])/2), v, WHITE, a, 2.5); p.text((u[0]+v[0])/2+18, (u[1]+v[1])/2+8, label, 25, a, WHITE, "Medium", halo=0.6)
    measure(-20, 32, 11.5, "52 m", a); ring = seen(t, 4.8); y0 = ship_shape.JET_Y-0.4
    p.line([at((4.62*math.cos(u), y0, 4.62*math.sin(u))) for u in np.linspace(0, math.tau, 49)], ORANGE, ring, 3); q = at((4.62, y0, 0)); p.line([q, (q[0]-60, q[1])], ORANGE, ring, 2); p.text(q[0]-72, q[1]-2, "landing engines", 22, ring, WHITE, "Medium", "r", halo=0.6); p.text(q[0]-72, q[1]+24, "33 m above the ground", 18, ring, SOFT, "Regular", "r", halo=0.6)
    # the mass, as one bar
    a = seen(t, 13); bx, by, bw = LEFT, 940, 900; parts = ((120, "ship 120 t"), (136, "propellant to fly home 136 t"), (6, ""), (13, "")); total = 275.0; x = bx
    for k, (m, name) in enumerate(parts):
        w = bw*m/total*ease((t-13-k*0.4)/0.8); p.ink((ORANGE if k == 1 else WHITE), a*(0.95, 0.9, 0.6, 0.35)[k]); p.c.rectangle(x, by, max(w-3, 0), 26); p.c.fill()
        if name: p.text(x, by+52, name, 20, a, SOFT)
        x += w
    p.text(bx+bw, by+80, "supplies, hoist, rover and station 6 t, last landing propellant 13 t", 20, seen(t, 14.6), SOFT, "Regular", "r", halo=0.4)

# ---------------------------------------------------------------- 3
def maps():
    region, site, wide = heights("region"), heights("site"), heights("nobile_regional"); n = region.shape[0]; step = 65536/(n-1) if abs(32*(n-1)-65536) < 40 else 32.0
    big = picture_of(shaded(region, 32.0, up=24)*0.95); near = picture_of(shaded(site, 4.0, up=24)*0.95)
    k = 512; m = site.shape[0]; r0, c0 = 1160, 260                               # 2 km off the strip: once from the 16 m map alone, once as simulated
    r = np.linspace(0, k-1, 1024); jj, ii = np.meshgrid(r, r); E = (c0 + jj - (m-1)/2)*4; S = (r0 + ii - (m-1)/2)*4
    def sample(h, col, row):                                                    # Catmull-Rom, as LunCoSim reads the map
        a, b = np.floor(col).astype(int), np.floor(row).astype(int); u, v = col-a, row-b; cut = lambda f: (0.5*(-f+2*f*f-f**3), 0.5*(2-5*f*f+3*f**3), 0.5*(f+4*f*f-3*f**3), 0.5*(-f*f+f**3)); wu, wv = cut(u), cut(v)
        return sum(wv[j]*wu[q]*h[b+j-1, a+q-1] for j in range(4) for q in range(4))
    w = (wide.shape[0]-1)/2; bare = sample(wide, E/16 + w, S/16 + w); full = sample(site, c0+jj, r0+ii); st = 4*(k-1)/1023
    return big, near, picture_of(shaded(bare, st, up=20)*0.95), picture_of(shaded(full, st, up=20)*0.95), region.shape[0]*32.0, m*4.0
@scene("ground", 30)
def _(p, f, t, i, T):
    big, near, bare, full, big_m, near_m = f.once("maps", maps); x, y, s = 900, 80, 920; pad = ship_pad()
    # one long zoom from 66 km to 1 km, always towards the landing point
    side = math.exp(np.interp(ease(t/13), (0, 1), (math.log(64000), math.log(1500)))); mix = ease((8200*1.0 - side)/2600 + 0.35); cx, cz = (pad[0]*ease(1 - (side-6500)/50000), pad[1]*ease(1 - (side-6500)/50000))
    a = seen(t, 0, 16.4, 0.8)
    for pic, m, q in ((big, big_m, 1.0), (near, near_m, mix)):
        k = pic.get_width()/m; half = min(side, m)/2; ex, ez = [min(max(v, -m/2+half), m/2-half) for v in (cx, cz)]; p.image(pic, x, y, s, s, a*q, ((m/2 + ex - half)*k, (m/2 + ez - half)*k, 2*half*k, 2*half*k))
    if a > 0.01:
        px = x + s/2 + (pad[0]-cx)*s/side; py = y + s/2 + (pad[1]-cz)*s/side; p.c.arc(px, py, 13, 0, math.tau); p.ink(ORANGE, a); p.c.set_line_width(3); p.c.stroke(); p.text(px+22, py+8, "landing point", 21, a, WHITE, "Medium", halo=0.6)
        nice = min((10000, 5000, 2000, 1000, 500, 200), key=lambda v: abs(v*s/side - 180)); p.line([(x+30, y+s-34), (x+30+nice*s/side, y+s-34)], WHITE, a, 3); p.text(x+30, y+s-46, f"{nice/1000:g} km" if nice >= 1000 else f"{nice} m", 20, a, halo=0.6)
    b = seen(t, 16.4, soft=0.8)
    if b > 0:
        p.image(bare, x, y, s, s, b); go = ease((t-18.5)/3.5)
        if go > 0: p.image(full, x, y, s*go, s, b, (0, 0, full.get_width()*go, full.get_height())); p.line([(x+s*go, y), (x+s*go, y+s)], ORANGE, b*(1 if go < 1 else 0), 3)
        p.text(x+24, y+42, "with craters added" if go > 0.5 else "the map alone, 16 m between heights", 22, b, WHITE, "Medium", halo=0.6); p.text(x+s-24, y+s-26, "2 km across", 20, b, WHITE, "Regular", "r", halo=0.6)
    y = p.head(t, "3", "THE GROUND", "Real hills, made-up small craters")
    y = p.facts(y+4, (("published", "NASA LOLA laser heights every 80 m, out to 33 km"), ("published", "LROC stereo heights every 4 m at the landing point, 84.7° south near Nobile crater")), t, 1.5, 4.5, 23)
    y = p.facts(y+6, (("assumed", "Maps blur away small craters, so they are added in the numbers old lunar ground carries: about 0.08/D^{2} per m^{2} wider than D"),), t, 17.0, 1, 23)
    y = p.facts(y+6, (("computed", "Down to 5 cm, wheels and legs feel the same shapes you see: one height function for picture and physics"),), t, 22.5, 1, 23)
    p.para(LEFT, y+16, "So the hills are real. A single small crater need not be.", 25, COL, seen(t, 26), WHITE)
def ship_pad(): return 540.0, -490.0

# ---------------------------------------------------------------- 4
def raptor(level=1.0):
    pc, d, M, g, Tc, mol, q = 30e6, 0.234, 3.9767, 1.17, 3600, 21.5, 0.97; R = 8314.46; k = 1 + (g-1)/2*M*M; pe = pc*k**(-g/(g-1)); v = M*math.sqrt(g*R/mol*Tc/k); e = 1/M*(2/(g+1)*k)**((g+1)/(2*(g-1))); A = math.pi/4*d*d
    flow = pc*A*math.sqrt(g*mol/R/Tc)*(2/(g+1))**((g+1)/(2*(g-1))); return dict(flow=flow*level, v=v, pe=pe*level, Ae=e*A, F=q*(flow*v + pe*e*A)*level, sea=q*(flow*v + pe*e*A) - 101325*e*A, throat=d, exit=2*math.sqrt(e*A/math.pi))
@scene("engine", 29)
def _(p, f, t, i, T):
    n = raptor(); y = p.head(t, "4", "THE ENGINE", "Thrust comes out of the gas, not out of a setting")
    y = p.para(LEFT, y, "Gas leaves the chamber through a throat where it reaches the speed of sound, then expands and speeds up in the bell.", 25, COL, seen(t, 0.8)) + 12
    p.formula(LEFT, y+30, "F  =  ṁ v_{e}  +  p_{e} A_{e}", seen(t, 3.5), 40); y = p.para(LEFT+20, y+76, "mass flow times exit speed, plus the pressure left at the exit times its area. In vacuum nothing pushes back.", 21, COL-20, seen(t, 4.2)) + 16
    y = p.facts(y+4, (("published", "300 bar in the chamber, exit 34 times the throat's area"), ("assumed", "Gas at 3600 K, and a throat of 23 cm"), ("computed", f"{n['F']/1e6:.2f} MN in vacuum, 346 s of specific impulse")), t, 7.5, 2.6, 23)
    a = seen(t, 17.5); p.text(LEFT, y+18, "Set the unknown with a published number", 25, a, WHITE, "Medium"); p.para(LEFT, y+54, f"At sea level air pushes back on the exit. The throat is chosen so that the formula comes near the published 230 t there: {n['sea']/9806.65:.0f} t.", 23, COL, a)
    a = seen(t, 23); p.para(LEFT, y+136, "The descent needs 1.4 MN, so one Raptor at about 60 % is enough. Two could not throttle low enough.", 23, COL, a)
    # the nozzle, true to its area ratio
    cx, top, k = 1370, 170, 350.0; rt, re = n["throat"]/2*k, n["exit"]/2*k; L = 1.35*k
    def radius(u):                                                               # u: 0 at the throat, 1 at the exit, below 0 the chamber
        if u < 0: return rt + (rt*1.55-rt)*ease(-u/0.16) if u > -0.16 else rt*1.55
        return rt + (re-rt)*(1 - (1-u)**2.1)*0.98 + (re-rt)*0.02*u
    us = np.linspace(-0.52, 1, 120); y0 = top + 0.52*L; wall = [(radius(u), y0 + u*L) for u in us]; a = seen(t, 0.5); c = p.c; g = cairo.LinearGradient(0, y0-0.5*L, 0, y0+L)
    for s, col in ((0, (1, .97, .9, .95)), (0.33, (1, .88, .66, .9)), (0.5, (.95, .55, .2, .62)), (1, (.55, .24, .06, .30))): g.add_color_stop_rgba(s, *col[:3], col[3]*a)
    c.move_to(cx-wall[0][0], wall[0][1]); [c.line_to(cx-r, z) for r, z in wall]; [c.line_to(cx+r, z) for r, z in reversed(wall)]; c.close_path(); c.set_source(g); c.fill()
    # gas parcels at the speed the flow has there
    M_at = lambda u: 0.25 + 0.75*ease((u+0.5)/0.5) if u < 0 else 1 + 2.98*u**0.6
    def speed(M): return M/math.sqrt(1 + 0.085*M*M)
    grid = np.linspace(-0.5, 1.45, 400); time = np.concatenate([[0], np.cumsum(np.diff(grid)/np.array([speed(M_at(min(u, 1))) for u in grid[:-1]]))]); rng = np.random.default_rng(3)
    for s0, w in zip(rng.random(230), rng.uniform(-0.93, 0.93, 230)):
        u = float(np.interp((s0*time[-1] + t*0.34) % time[-1], time, grid)); r = radius(min(u, 1)) + max(0, u-1)*L*0.5; z = y0+u*L; l = 5 + 9*speed(M_at(min(u, 1))); lean = w*(radius(min(u+0.02, 1)) - radius(min(u, 1)))/(0.02*L) if u < 1 else w*0.5
        p.line([(cx+w*r, z), (cx+w*r+lean*l, z+l)], WHITE, a*0.75*(1 if u < 1 else max(0, 1-(u-1)/0.45)), 2.2)
    for s in (1, -1): p.line([(cx+s*r, z) for r, z in wall], WHITE, a, 5)
    p.line([(cx-wall[0][0], wall[0][1]), (cx+wall[0][0], wall[0][1])], WHITE, a, 5)
    def note(q, x, yy, head, sub, a): p.line([q, (x-14, yy-8)], SOFT, a*0.8, 1.4); p.text(x, yy, head, 24, a, WHITE, "Medium"); p.text(x, yy+27, sub, 19, a, SOFT)
    note((cx+rt*1.55, y0-0.36*L), cx+190, y0-0.36*L, "chamber", "300 bar, 3600 K", seen(t, 1.5)); note((cx+rt, y0), cx+190, y0+8, "throat", f"23 cm, {n['flow']:.0f} kg/s", seen(t, 2.3)); note((cx+radius(0.9), y0+0.9*L), cx+275, y0+0.86*L, "exit", f"{n['v']/1000:.1f} km/s, {n['pe']/1e5:.2f} bar left", seen(t, 3.1))
    a = seen(t, 5.0); p.arrow((cx-330, y0+0.75*L), (cx-330, y0-0.35*L), ORANGE, a, 11); p.text(cx-352, y0+0.18*L, f"{n['F']/1e6:.2f} MN", 34, a, WHITE, "Medium", "r"); p.text(cx-352, y0+0.18*L+30, "thrust", 20, a, SOFT, "Regular", "r")

# ---------------------------------------------------------------- 5
@scene("braking", 48, ("a", [(0, 1.6), (3.4, 5.0), (18, 5.0), (32, 19.0), (48, 32.2)]))
def _(p, f, t, i, T):
    p.scrim(); sim = T.sim[i]; h = T.get("Ship/Guidance.height_m", i); attitude(p, T, i, seen(t, 1.0)); flight(p, T, i, seen(t, 0.8))
    y = p.head(t, "5", "BRAKING", "Two forces decide everything"); a = seen(t, 1.0, 18.3)
    if a > 0:
        yy = p.para(LEFT, y, "Freeze the picture and draw a free-body diagram. Thrust acts along the engine, weight straight down. Their sum divided by the mass is the acceleration.", 25, COL, a*seen(t, 3.6)) + 22
        m = T.get("Ship/Engines.mass_kg", i); F = math.hypot(T.get("Ship/Engines.force_x", i), T.get("Ship/Engines.force_y", i)); ax, ay = T.get("Ship/Engines.force_x", i)/m, T.get("Ship/Engines.force_y", i)/m - G
        p.formula(LEFT, yy+20, "a  =  F / m  +  g", a*seen(t, 6.5), 38); yy += 74
        p.text(LEFT+20, yy, "slows the fall by", 23, a*seen(t, 8.0), SOFT); p.text(LEFT+320, yy, f"{ay:.1f} m/s^{{2}}", 25, a*seen(t, 8.0)); p.text(LEFT+20, yy+36, "slows the drift by", 23, a*seen(t, 8.6), SOFT); p.text(LEFT+320, yy+36, f"{abs(ax):.1f} m/s^{{2}}", 25, a*seen(t, 8.6)); yy += 92
        yy = p.para(LEFT, yy, "The mass is not constant. The engine burns half a tonne a second, and mass and inertia go down with it.", 23, COL, a*seen(t, 10.5)) + 18
        p.para(LEFT, yy, "One Raptor stands 1 m beside the axis. It swivels to push through the centre of mass, so the ship flies 3.5° askew. The small arrows are the attitude thrusters.", 23, COL, a*seen(t, 14))
    a = seen(t, 18.8, 33.6)
    if a > 0:
        yy = p.para(LEFT, y, "How does it know what to ask for? Guidance solves for the push that ends over the landing point, at rest, with nothing left to correct. It is the idea Apollo flew with.", 25, COL, a) + 22
        p.formula(LEFT, yy+20, "a  =  −12 d / T^{2}  −  6 v / T", a*seen(t, 20.5), 38); p.para(LEFT+20, yy+64, "d distance to the target, v speed across the ground, T time left. Worked out again 60 times a second.", 21, COL-20, a*seen(t, 21.5))
    a2 = seen(t, 34.0); yy = p.para(LEFT, y, "The ship leans into its braking and comes upright by itself, because at the end no sideways push is wanted.", 25, COL, a2)
    a = seen(t, 24.0); k = T.sim <= 47.4; xs = T.sim[k]; marks = ((3.5, "Raptor"), (32.7, "ring"))
    p.plot(LEFT, 640, COL, 120, xs, T.v["Ship/Guidance.height_m"][k], sim, "HEIGHT", f"{h/1000:.2f} km" if h >= 1000 else f"{h:.0f} m", 2200, a, marks=marks); p.plot(LEFT, 840, COL, 120, xs, T.v["Ship/Guidance.speed_mps"][k], sim, "SPEED", f"{T.get('Ship/Guidance.speed_mps', i):.0f} m/s", 140, a, marks=marks)

# ---------------------------------------------------------------- 6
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
@scene("gas", 33)
def _(p, f, t, i, T):
    h = 10 if t < 20 else 5; y = p.head(t, "6", "THE LANDING ENGINES", "Why the last engines sit 33 m up")
    y = p.para(LEFT, y, "Both pictures use the same thrust, 680 kN. On the left it comes from one engine under the ship, on the right from the ring high on the hull. The gas is computed: compressible flow, the same all round the axis.", 24, COL*2+420, seen(t, 0.8)); fade = seen(t, 0.6, 19.7, 0.3) if t < 20 else seen(t, 20.0, soft=0.3); peak = {}
    for kind, x, name in (("under", LEFT, "ONE ENGINE UNDER THE SHIP"), ("ring", 984, "24 ENGINES ON A RING")):
        press = gas_panel(p, f, kind, h, x, 330, 852, 390, fade, t); peak[kind] = float(press.max()); p.spaced(x, 316, name, 15, seen(t, 0.6)); r = (np.arange(200)+0.5)*0.25; k = 8.52; a = fade*seen(t, 5.5); top = 4000.0 if h == 10 else 12000.0
        pts = [(x+426+s*q*k, 880 - 130*v/top) for s, sel in ((-1, slice(None, None, -1)), (1, slice(None))) for q, v in zip(r[sel], press[:200][sel])]; p.line([(x, 880), (x+852, 880)], GREY, a*0.7, 1.2); p.line(pts, ORANGE, a, 3); p.spaced(x, 748, "PRESSURE ON THE GROUND", 14, a); j = int(press.argmax()); px = x+426+(j+0.5)*0.25*k; p.text(px+16, max(880-130*press[j]/top+8, 774), f"{press[j]/1000:.1f} kPa", 27, a, WHITE, "Medium", halo=0.5)
    p.text(W-LEFT, 316, f"legs {h} m above the ground", 21, fade, WHITE, "Medium", "r"); a = seen(t, 9, 19.7); p.para(LEFT, 938, f"With the legs 10 m up the single engine presses {peak['under']/peak['ring']:.0f} times as hard, on one spot. The ring's gas lands in a circle 16 m out.", 24, 1750, a, WHITE)
    a = seen(t, 21.5); p.para(LEFT, 938, f"At 5 m it is {peak['under']/peak['ring']:.0f} times. The distance to the ground does the work: pressure falls with its square. Left out: friction at the ground, the gaps between the 24 jets, the legs.", 24, 1750, a, WHITE)

# ---------------------------------------------------------------- 7
@scene("dust", 27, ("a", [(0, 39.5), (16, 46.9), (19.5, 48.6), (27, 48.6)]))
def _(p, f, t, i, T):
    landed = T.sim[i] >= T.step["landed"]; p.scrim(0.86); y = p.head(t, "7", "DUST", "What the gas does to the soil"); p.formula(LEFT, y+14, "soil lifted  ~  ρ u^{2}  −  8 Pa", seen(t, 1.2), 34)
    y = p.facts(y+80, (("published", "Lift grows with the gas's density times speed squared (Metzger, 2024)"), ("assumed", "It starts at 8 Pa, set so that a small lander stirs dust from 13 m up. Blue Ghost's cameras saw it at 14 to 17 m"), ("computed", "Grains of 35 µm leave at about 200 m/s in a flat sheet, 2° above the ground")), t, 3.0, 3.6, 23)
    a = seen(t, 1.5); p.text(LEFT, 800, f"{T.get('Dust/Soil.pressure_pa', i):.0f} Pa", 38, a, steady=True); p.spaced(LEFT, 832, "PRESSURE ON THE GROUND", 14, a); p.text(LEFT+330, 800, f"{T.get('Dust/Soil.erosion_kg_s', i)/1000:.2f} t/s", 38, a, steady=True); p.spaced(LEFT+330, 832, "SOIL LIFTED", 14, a)
    p.para(LEFT, 910, "This is the weakest number in the model. It may be wrong several times over either way, and we say so.", 24, COL, seen(t, 18), WHITE); p.para(LEFT, 990, "Engines off: nothing holds the dust, and it is gone in two seconds. There is no air.", 23, COL, seen(t, 21.5)) if landed else None

# ---------------------------------------------------------------- 8
@scene("legs", 23, ("a", [(0, 47.6), (8.4, 56.0), (23, 56.0)]))
def _(p, f, t, i, T):
    p.scrim(); total = 0; m = T.get("Ship/Engines.mass_kg", i); show = seen(t, 0.6); loads = [sum(max(T.calm(f"Ship/Pad{n}{c}.contact_force", i), 0) for c in "abcd") for n in range(len(ship_shape.LEG_AT))]
    for n, ang in enumerate(ship_shape.LEG_AT):
        q = loads[n]; total += q; x, _, z = ship_shape.pol(8.4, ang, 0); at = T.on("Ship", (x, -20, z), i); p.force(T, i, at, (0, q, 0), 4.2e-5, f"{q/1e3:.0f} kN" if q > 500 else "", show, big=23)
    y = p.head(t, "8", "TOUCHDOWN", "Does the ground carry exactly the weight?"); y = p.para(LEFT, y, "Four legs, each on four small feet. The contact solver works out every push. Nobody tells it the answer, so it can be used to check it.", 25, COL, seen(t, 1.0)) + 20
    a = seen(t, 4); p.text(LEFT, y+20, f"{total/1e3:.0f} kN", 40, a, steady=True); p.spaced(LEFT, y+52, "SUM OF ALL LEGS", 14, a); p.text(LEFT+300, y+20, f"{m*G/1e3:.0f} kN", 40, a, steady=True); p.spaced(LEFT+300, y+52, "SHIP'S WEIGHT", 14, a)
    k = (T.sim >= T.step["landed"]-0.5) & (T.sim <= 56.0); every = f.once("legs", lambda: sum(np.nan_to_num(T.v[f"Ship/Pad{n}{c}.contact_force"]) for n in range(len(ship_shape.LEG_AT)) for c in "abcd")); p.plot(LEFT, 650, COL, 170, T.sim[k], every[k]/1e3, T.sim[i], "PUSH OF THE GROUND", f"{total/1e3:.0f} kN", None, a, level=(m*G/1e3, "weight"))
    p.para(LEFT, 874, "The sum is right. The split is not: two opposite legs carry nearly all of it. Our legs are rigid, and a stiff table on rough ground stands like that. Real legs give way and share. That is the next thing to improve.", 23, COL, seen(t, 9.5), WHITE)

# ---------------------------------------------------------------- 9
@scene("break", 31, ("b", [(0, 30.5), (8.4, 38.9), (31, 38.9)]))
def _(p, f, t, i, T):
    p.scrim(0.88); flight(p, T, i, seen(t, 0.6), scale=28e-6, speed=False); y = p.head(t, "9", "TESTING", "Break it on purpose"); y = p.para(LEFT, y, "The same landing with a quarter of the pressure in the landing engines. They run at 100 % and still push less than the ship weighs.", 25, COL, seen(t, 0.8)) + 24
    v = T.get("Ship/Guidance.descent_mps", i); p.text(LEFT, y+24, f"{v:.1f} m/s" + (" at the ground" if t > 8.4 else " and speeding up" if T.sim[i] > 34 else ""), 40, seen(t, 1.6), steady=True); p.para(LEFT, y+66, "A test that cannot fail proves nothing. This one must report a crash, and it does.", 24, COL, seen(t, 10)); y += 160; a = seen(t, 13.5)
    p.spaced(LEFT, y, "FOUR CASES, RUN WITHOUT PICTURES", 14, a); y += 44
    for k, (name, words) in enumerate((("Soft landing", "under 1 m/s, within 2 m, upright, propellant left"), ("Moved target", "the same with the aim point 40 m away"), ("Hard landing", "is found and reported"), ("Work on the ground", "17 checks, from the hoist to 10 kW"))):
        a = seen(t, 14.5 + k*2.2); p.line([(LEFT+3, y-9), (LEFT+9, y-3), (LEFT+20, y-16)], ORANGE, a, 3.2); p.text(LEFT+40, y, name, 25, a, WHITE, "Medium"); p.text(LEFT+40, y+30, words, 21, a, SOFT); y += 76

# ---------------------------------------------------------------- 10
@scene("machines", 33, ("c", [(0, 56.6), (6.4, 63.0), (12.4, 73.0), (12.45, 74.0), (25, 89.0), (33, 96.0)]))
def _(p, f, t, i, T):
    sim = T.sim[i]; p.scrim(); y = p.head(t, "10", "MACHINES", "Nothing is animated, everything is driven"); y = p.para(LEFT, y, "A motor pushes a joint. The next step begins when the joint is measured at its end, not when a clock says so.", 25, COL, seen(t, 0.8)) + 26
    steps = (("doors", "Doors", "2 leaves of 250 kg, motors of 100 kN·m"), ("gantry", "Gantry", "1.5 t on a rail, 0.8 m/s"), ("hoist", "Hoist", "winch, 1.4 m/s, slowing before the ground"), ("ramp", "Ramp", "hinge motor, stopped by the ground"), ("released", "Straps open", "only once the platform stands still"))
    a = seen(t, 2.2); p.line([(LEFT+9, y+4), (LEFT+9, y+4+4*72)], GREY, a*0.7, 2)
    for k, (key, name, words) in enumerate(steps):
        on = sim >= T.step[key]; done = k+1 < len(steps) and sim >= T.step[steps[k+1][0]]; b = a*(1 if on and not done else 0.62); p.dot((LEFT+9, y+4), 9, (0, 0, 0), a); p.dot((LEFT+9, y+4), 7 if on else 5, ORANGE if on and not done else WHITE if on else GREY, a); p.text(LEFT+38, y+10, name, 26, b, WHITE, "Medium"); p.text(LEFT+38, y+38, words, 20, b, SOFT); y += 72
    if sim >= T.step["hoist"]:
        q = T.place("Hoist/Platform", i); gq = T.place("Hoist/Gantry", i); load = 1400 + 110 + 1440; pull = abs(T.calm("Hoist/HoistMotor.effort", i)); a = seen(t, 13.2); low = q + np.array([0, 0.4, 0])
        p.force(T, i, low, (0, -load*G, 0), 1.5e-3, f"{load*G/1e3:.1f} kN", a, side=-1, big=24, small="platform, ramp, rover"); p.force(T, i, low + np.array([0, 2.6, 0]), (0, pull, 0), 1.5e-3, f"{pull/1e3:.1f} kN", a, side=-1, big=24, small="pull of the winch")
        p.para(LEFT, y+26, "Lowering at a steady speed, the winch pulls as hard as gravity. While it starts it pulls less, and more while it brakes.", 23, COL, seen(t, 15.5), WHITE)

# ---------------------------------------------------------------- 11
def wheels(p, T, i, a, scale=1.1e-3, words=True):
    out = {}; cam = T.camera(i)[:3]; hub = lambda n: np.linalg.norm(T.on("Rover", ship_shape.WHEEL[n], i) - cam); near = sorted(ship_shape.WHEEL, key=hub)[:2] if T.wheel(i) else []
    for name, w in T.wheel(i).items():
        n, sag = w[0], w[1]; out[name] = (n, sag); side = ship_shape.WHEEL[name]; at = T.on("Rover", (side[0], side[1]-ship_shape.WHEEL_R, side[2]), i); b = a if name in near else 0.4*a
        if n > 5: p.force(T, i, at, (0, n, 0), scale, f"{n/1e3:.2f} kN" if words and name in near else "", b, big=22, width=6); p.force(T, i, at, w[2:5], scale*2, "", b, WHITE, 4.5)
    return out
@scene("rover", 35, ("c", [(0, LATER+100.6), (5, LATER+105.6), (12, LATER+112.6), (12.05, LATER+113.4), (35, LATER+136.0)]))
def _(p, f, t, i, T):
    p.scrim(); sim = T.sim[i]; got = wheels(p, T, i, seen(t, 0.8)); y = p.head(t, "11", "THE ROVER", "Four springs, four contacts"); p.formula(LEFT, y+14, "N  =  k x  +  c dx/dt", seen(t, 1.0), 36)
    y = p.para(LEFT+20, y+60, "k the spring, x how far it is pressed in, c the damper. Orange is the push of the ground, white the grip of the tyre.", 21, COL-20, seen(t, 1.6)) + 18
    y = p.facts(y+6, (("assumed", "950 kg rover, 490 kg power station on its nose"), ("assumed", "Front springs 26 kN/m, rear 15 kN/m, to carry that load level"), ("computed", "On the ramp it leans 8.4°. It would tip at about 20°")), t, 3.5, 2.8, 23)
    k = (T.sim >= LATER+99) & (T.sim <= LATER+136); table = f.once("sag", lambda: {n: np.array([(T.wheel(j).get(n, (0, 0))[1])*100 for j in np.nonzero(k)[0]]) for n in ship_shape.WHEEL}); a = seen(t, 5)
    if got:
        front = (table["FL"]+table["FR"])/2; rear = (table["RL"]+table["RR"])/2; p.plot(LEFT, 740, COL, 105, T.sim[k], front, sim, "FRONT SPRINGS PRESSED IN", f"{np.interp(sim, T.sim[k], front):.1f} cm", None, a, marks=((T.step["drive"], "drives off"),)); p.plot(LEFT, 910, COL, 105, T.sim[k], rear, sim, "REAR SPRINGS.  AT ZERO THE WHEELS HANG FREE", f"{np.interp(sim, T.sim[k], rear):.1f} cm", None, a)

# ---------------------------------------------------------------- 12
@scene("power", 27, ("c", [(0, LATER+158.0), (20, LATER+180.4), (27, LATER+180.4)]))
def _(p, f, t, i, T):
    p.scrim(); y = p.head(t, "12", "POWER", "From sunlight to kilowatts"); p.formula(LEFT, y+14, "P  =  1361 W/m^{2} · A · η · cos θ", seen(t, 1.0), 34); y = p.para(LEFT+20, y+60, "A is the cells the motors have really pulled out, θ the angle the head has really turned to. Both are measured in the simulation.", 21, COL-20, seen(t, 1.8)) + 18
    y = p.facts(y+6, (("published", "Sunlight at the Moon 1361 W/m^{2}. The Sun stands 5.9° high here"), ("assumed", "30 m^{2} of cells at 30 %, 88 % of the area filled, 7 % lost to wiring and dust"), ("computed", "10.1 kW with the wings out and facing the Sun")), t, 4.5, 3.4, 23)
    k = (T.sim >= LATER+157) & (T.sim <= LATER+183); pw = T.v["Station.power_kw"]; p.plot(LEFT, 790, COL, 170, T.sim[k], pw[k], T.sim[i], "SOLAR POWER", f"{T.get('Station.power_kw', i):.1f} kW", 11.5, seen(t, 3))
    # the Sun's direction and the way the cells face
    q = T.place("StationHead", i); az, el = math.radians(33.202), math.radians(5.9); sun = np.array([math.sin(az)*math.cos(el), math.sin(el), -math.cos(az)*math.cos(el)]); n = rot(T.turn("StationHead", i), (0, 0, 1)); n = n if n @ sun > 0 else -n; at = q - np.array([0, 2.8, 0]); a = seen(t, 3.4)
    if T.get("Station.wings", i) > 0.03: p.force(T, i, at + sun*9.5, -sun, 4.2, "", a, ORANGE); s = T.project(i, at + sun*9.5); s and p.text(s[0], s[1]-20, "sunlight", 22, a, WHITE, "Medium", "m", halo=0.6); p.force(T, i, at, n, 3.6, "", a, WHITE, 5, [11, 7]); s = T.project(i, at + n*3.6); s and p.text(s[0]-22, s[1]+8, f"the cells face this way, {abs(T.get('Station.miss_deg', i)):.0f}° off", 20, a, WHITE, "Medium", "r", halo=0.6)

# ---------------------------------------------------------------- 13
@scene("limits", 21, ("c", [(0, LATER+186.0), (21, LATER+200.0)]))
def _(p, f, t, i, T):
    p.dim(0.42*seen(t, 0)); p.scrim(0.8, 1300); y = p.head(t, "13", "LIMITS", "What this simulation does not know"); y = p.para(LEFT, y, "A model is useful when you know where it stops.", 25, COL, seen(t, 0.8)) + 24
    for k, (name, words) in enumerate((("The soil", "how much is blown away, whether a crater forms, what the grains hit"), ("The sensors", "position and speed are known exactly, and nothing looks for boulders"), ("The tanks", "no sloshing and no boiling propellant"), ("The structure", "bodies are rigid, blankets have no flutter"), ("The hours", "real crews check and wait. Two minutes here would be hours or days"))):
        a = seen(t, 2.2 + k*2.7); p.text(LEFT, y, name, 27, a, WHITE, "Medium"); p.text(LEFT+200, y, words, 23, a, SOFT); y += 58
    p.para(LEFT, y+26, "Each of these is a next step somebody can build.", 25, 900, seen(t, 16.2), WHITE)

# ---------------------------------------------------------------- 14
CODE = (("Describe the bodies", "OpenUSD  ·  landing.usda", ('def Xform "Ship" (', '    apiSchemas = ["PhysicsRigidBodyAPI", "PhysicsMassAPI"]', ')', '{', '    float physics:mass = 287000', '    double inputs:force_y.connect = <Engines.outputs:force_y>', '    double inputs:mass.connect    = <Engines.outputs:mass_kg>', '}'), "What exists, how heavy it is, and which model pushes it."),
        ("Write the physics as equations", "Modelica  ·  LandingEngines.mo", ('thrust_n = raptor*raptor_full_n + landing*landing_n;', 'der(used) = (raptor*raptor_full_n/raptor_isp_s', '           + landing*landing_n/ring_isp_s)/g0;', 'mass_kg  = dry_kg + propellant_start_kg - used;'), "You state what holds. The solver finds the order and integrates."),
        ("Say what follows what", "Rhai  ·  mission.rhai", ('#{ name: "doors", set_ports: "DoorSouth/Motor",', '   ports: #{ command: 1.0 } },', '#{ wait_ports: [["DoorSouth/Motor.reached", ">", 0.5]],', '   timeout: 30.0 },', '#{ name: "gantry", ...'), "Each step waits for a measurement, with a time limit."),
        ("Let it judge itself", "Shell  ·  tools/test.sh", ('$ tools/test.sh', 'PASS SoftLanding', 'PASS DivertedLanding', 'PASS HardLandingIsFound', 'PASS SurfaceOperations'), "Run the cases after every change, without pictures."))
@scene("build", 41)
def _(p, f, t, i, T):
    y0 = p.head(t, "14", "YOUR TURN", "Build your own in four steps"); each = 8.6; k = min(int(max(t-1.4, 0)/each), 3); y = y0 + 20
    for j, (name, *_r) in enumerate(CODE):
        a = seen(t, 0.9 + 0.25*j)*(1 if j == k else 0.5); p.text(LEFT, y+10, str(j+1), 27, a, ORANGE if j == k else WHITE, "Medium"); p.text(LEFT+42, y+10, name, 27, a, WHITE, "Medium" if j == k else "Regular"); y += 62
    name, file, code, why = CODE[k]; a = seen(t, 1.4 + k*each, 1.4 + (k+1)*each if k < 3 else 1e9, 0.35); x, top, w = 830, 236, 1006; high = 116 + 44*len(code); p.round_box(x, top, w, high, 6); p.ink((1, 1, 1), 0.07*a); p.c.fill(); p.spaced(x+34, top+44, file.upper(), 14, a, SOFT, 1.4)
    for j, line in enumerate(code): p.text(x+34, top+98+44*j, line, 23.5, a*seen(t, 1.7 + k*each + 0.22*j, soft=0.3), WHITE, "Code")
    p.para(x, top+high+52, why, 26, w, a*seen(t, 3.6 + k*each), WHITE); p.text(x, top+high+94, "Shortened from the files of this mission.", 19, a*seen(t, 3.6 + k*each), GREY)
    p.para(LEFT, 780, "Start small: a box, a force, gravity. Check it by hand. Then add one thing at a time.", 25, COL-20, seen(t, 9.5), WHITE)
    a = seen(t, 34.6); p.ink(ORANGE, a); p.c.rectangle(LEFT, 948, 44, 2); p.c.fill(); p.text(LEFT, 992, "All files, assumptions and sources:  github.com/LunCoSim/lunar-starship", 27, a, WHITE, "Medium")

# ---------------------------------------------------------------- the end
def logo():
    from PIL import Image
    im = Image.open(LOGO).convert("RGBA"); a = np.array(im).astype(float); q = a[..., 3:]/255; return picture_of(a[..., :3]/255*q)
@scene("end", 8)
def _(p, f, t, i, T):
    a = seen(t, 0.3, 7.6, 0.9); s = f.once("logo", logo); h = 78; w = s.get_width()*h/s.get_height(); p.image(s, (W-w)/2, 390, w, h, a); p.text(W/2, 546, "A virtual universe to design real space missions", 28, a, WHITE, "Regular", "m"); p.ink(ORANGE, a); p.c.rectangle(W/2-28, 589, 56, 2); p.c.fill()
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
        "-metadata", "title=How to simulate a Moon landing", "-metadata", "comment=Physics simulation in LunCoSim, not AI-generated video. Music: Inevitable by vitalezzz, CC0" + (". Voice: synthetic, MiniMax" if voice else ""), *([] if os.environ.get("QUICK") else ["-tag:v", "hvc1"]), str(out)], check=True)
    at = 0
    for name, seconds, *_ in SCENES: print(f"{int(at)//60}:{int(at)%60:02d} {name}"); at += seconds
if __name__ == "__main__": main(*sys.argv[1:])
