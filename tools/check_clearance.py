#!/usr/bin/env python3
"""Do the garage doors, the gantry and its load run clear of the ship? tools/check_clearance.py
Every surface near the garage is covered with points 2.5 cm apart; moving parts go through their travel in steps and must not
come into the same 3 cm cell as anything that stands still. Needs numpy.
"""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import models as M
CELL, STEP = 0.03, 0.025
def parts(make):
    """The meshes of a component by name, from its own builder."""
    got = {}; keep = M.Parts.model
    def grab(self, *a, **k): got.update({n: m for n, (m, _, _) in self.d.items()}); return ""
    M.Parts.model = grab
    try: make()
    finally: M.Parts.model = keep
    return got
def cover(meshes, move=(0, 0, 0), near=lambda p: np.ones(len(p), bool)):
    out = {}
    for n, m in meshes.items():
        p = np.array(m.p, float); tri = np.array([(f[0], f[i], f[i+1]) for f in m.f for i in range(1, len(f)-1)]); a, b, c = (p[tri[:, i]] + move for i in range(3)); pts = []
        lo, hi = np.minimum(np.minimum(a, b), c)[:, 1], np.maximum(np.maximum(a, b), c)[:, 1]; k = (hi > 6.7) & (lo < 12.4); a, b, c = a[k], b[k], c[k]
        size = np.maximum(np.linalg.norm(b-a, axis=1), np.maximum(np.linalg.norm(c-a, axis=1), np.linalg.norm(c-b, axis=1))); cuts = np.clip(np.ceil(size/STEP), 1, 700).astype(int)
        for q in np.unique(cuts):
            s = cuts == q; i, j = np.meshgrid(np.arange(q+1), np.arange(q+1)); g = i+j <= q; u, v = (i[g]/q)[:, None], (j[g]/q)[:, None]
            for at in range(0, s.sum(), max(1, 400000//g.sum())):          # many triangles at once
                w = slice(at, at + max(1, 400000//g.sum())); x, y, z = a[s][w][:, None], b[s][w][:, None], c[s][w][:, None]; w = (x + u*(y-x) + v*(z-x)).reshape(-1, 3); pts.append(w[near(w)])
        w = np.concatenate(pts) if pts else np.zeros((0, 3))
        if len(w): out[n] = w[np.unique(np.floor(w/STEP).astype(np.int64)@np.array([1, 4096, 4096**2]), return_index=True)[1]]
    return out
def cells(p): return np.unique(np.floor(p/CELL).astype(np.int64)@np.array([1, 8192, 8192**2]))
def main():
    zone = lambda p: (p[:, 1] > 6.7) & (p[:, 1] < 12.4) & (np.hypot(p[:, 0], p[:, 2]) > 0.5)
    ship = cover(parts(M.ship), near=zone); still = {n: cells(p) for n, p in ship.items()}; home = (M.HOME, 0, 0); deck = (M.HOME, M.DECK+0.22, 0)
    load = {"gantry " + n: p for n, p in cover(parts(M.gantry), home).items()} | {"platform " + n: p for n, p in cover(parts(M.platform), deck).items()} | {"ramp " + n: p for n, p in cover(parts(M.ramp), (M.HOME+M.RAMP_X, M.DECK+0.22, 0)).items()}
    rope = {}
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): m = M.Mesh(); M.tube(m, (x*(M.PLAT[0]/2-0.1), 1.1, z*(M.PLAT[1]/2-0.02)), (x*(M.PLAT[0]/2-0.1), 4.3, z*(M.PLAT[1]/2-0.02)), M.ROPE, 10); rope[f"rope {i}"] = m
    load |= cover(rope, deck); doors = {f"door {n} {k}": (p, s) for n, s in (("south", 1), ("north", -1)) for k, p in cover(parts(lambda: M.door("D", s))).items()}
    def turned(p, a): c, s = math.cos(a), math.sin(a); return np.stack([c*p[:, 0] - s*p[:, 2], p[:, 1], s*p[:, 0] + c*p[:, 2]], 1)
    hits = {}; stowed = {n: cells(p) for n, p in load.items()}
    def merged(d): names = list(d); c = np.concatenate([d[n] for n in names]); w = np.concatenate([np.full(len(d[n]), i) for i, n in enumerate(names)]); o = np.argsort(c, kind="stable"); return names, c[o], w[o]
    def meet(who, a, others, at):
        names, c, w = others; i, j = np.searchsorted(c, a), np.searchsorted(c, a, "right"); most = (j-i).max(initial=0)
        for n in {names[w[p]] for q in range(most) for p in (i+q)[i+q < j]}: hits.setdefault((who, n), []).append(at)
    closed = merged(still | stowed)
    for a in np.linspace(0, 0.7, 50):
        for n, (p, s) in doors.items(): meet(n, cells(turned(p, s*a)), closed, f"{math.degrees(a):.0f} deg")
    opened = {n: cells(turned(p, s*0.68)) for n, (p, s) in doors.items()}
    way = merged(still | opened)
    for x in np.linspace(0, 5.6, 151):
        for n, p in load.items(): meet(n, cells(p + (x, 0, 0)), way, f"{x:.2f} m")
    # The trolleys run on their rails.
    bad = {k: v for k, v in hits.items() if not (k[0] in ("gantry Rollers", "gantry Cross") and k[1] == "GantryRails")}
    for (a, b), at in bad.items(): print(f"{a} touches {b}: {at[0]} to {at[-1]}")
    print("FAIL" if bad else "PASS", "doors, gantry, platform, ramp and ropes against the ship"); return bool(bad)
if __name__ == "__main__": sys.exit(main())
