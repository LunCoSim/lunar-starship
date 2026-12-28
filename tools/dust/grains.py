#!/usr/bin/env python3
"""Fly grains of soil through the gas of gas.c: tools/dust/grains.py HEIGHT GAS.bin OUT.npz

Soil leaves where the gas sweeps along the ground faster than the threshold, in proportion to rho*u^2 (Metzger 2024). Drag of
thin fast gas (coefficient 2), the Moon's gravity, a bounce off hull and ground. The dust slows the gas that carries it, taken
as half the push. The result is the extinction (1/m) of the cloud per kg/s of soil lifted, and when grains pass.
"""
import struct, sys
import numpy as np
h = float(sys.argv[1]); b = open(sys.argv[2], "rb").read(); nr, nz = struct.unpack("<2i", b[:8]); g = np.frombuffer(b[24:], "<f4").reshape(nz, nr, 4).copy(); D = 0.25
g[g[..., 0] < 0] = 0; rng = np.random.default_rng(1); N = 30000; RHO, SLOW, WALL = 3000.0, 0.5, 12.0
q = (g[:3, :, 0]*g[:3, :, 1]**2).mean(0)*SLOW; rm = (np.arange(nr)+0.5)*D; w = np.maximum(q - WALL, 0)*rm; w[rm > 88] = 0; cdf = np.cumsum(w)/w.sum()
r = np.interp(rng.random(N), cdf, rm); a = np.exp(rng.normal(np.log(30e-6), 0.55, N)); a = np.clip(a, 6e-6, 150e-6); mass = a**3/np.mean(a**3)*0 + 1.0/N        # each stands for the same mass
z = 0.02 + 0.10*rng.random(N); u = np.zeros(N); v = 1.0 + 3*rng.random(N); gust = np.abs(rng.normal(0, 0.035, N)); born = np.zeros(N); live = np.ones(N, bool)
R, Z = 100, 60; ext = np.zeros((Z, R)); slow = np.zeros((Z, R)); dr, dz = 1.7, 0.5; dt = 2.5e-4; T = 1.6; base = h + 3.0; flux = np.zeros((2, 100)); speed_at = []
for k in range(int(T/dt)):
    i = np.clip((r/D).astype(int), 0, nr-1); j = np.clip((z/D).astype(int), 0, nz-1); c = g[j, i]; far = r > nr*D-1; dens = np.where(far, c[:, 0]*((nr*D)/np.maximum(r, 1))**2, c[:, 0])*SLOW
    gu, gv = c[:, 1], c[:, 2] + gust*np.abs(c[:, 1])*(z < 3); du, dv = gu-u, gv-v; pull = 0.75*dens*np.hypot(du, dv)/(RHO*a); f = pull/(1+pull*dt); u += f*du*dt*live; v += (f*dv - 1.62)*dt*live
    r += u*dt*live; z += v*dt*live
    m = r < 0; r[m] *= -1; u[m] *= -1
    m = live & (z < 0); z[m] = 0.01; v[m] = 0.35*np.abs(v[m]) + 0.012*np.abs(u[m])*rng.random(m.sum()); u[m] *= 0.75
    m = live & (z > base) & (r < 4.5); v[m] = -0.4*np.abs(v[m]); z[m] = base - 0.01
    live &= (r < 170)
    m = live; I = (r[m]/dr).astype(int); J = (z[m]/dz).astype(int); ok = (I < R) & (J < Z); e = (1.5/(RHO*a[m])*mass[m]*dt)[ok]; np.add.at(ext, (J[ok], I[ok]), e)
    if k == int(0.4/dt): snap = (r.copy(), z.copy(), u.copy(), v.copy(), live.copy())
area = np.pi*((np.arange(R)+1)**2 - np.arange(R)**2)*dr*dr; ext = ext/(area*dz); np.savez(sys.argv[3], ext=ext, dr=dr, dz=dz, h=h, left=live.mean(), rstart=w)
col = ext.sum(0)*dz; mean = (ext*((np.arange(Z)+0.5)*dz)[:, None]).sum(0)*dz/np.maximum(col, 1e-12); inside = (r < 12).mean(); s = np.hypot(snap[2], snap[3])
print(f"h {h:.0f}: ring {rm[:100][np.argmin(np.abs(np.cumsum(w)[:100]/w.sum()-0.5))]:.0f}; share lifted that goes in under the ship and is still there after {T} s {live.mean():.2f}; thickness per kg/s x1e4, mean height at r:", " ".join(f"{int((k+.5)*dr)}:{1e4*col[k]:.2f}/{mean[k]:.1f}" for k in (0, 2, 4, 6, 8, 10, 13, 17, 23, 35, 58, 90)))
