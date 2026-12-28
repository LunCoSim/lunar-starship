// Exhaust of the landing engines round the hull and on the ground: compressible gas (Euler's equations), the same all round the ship's axis.
// Second-order finite volumes (MUSCL, HLL, Heun). Lengths in m, SI units. Hull and ground are smooth walls.
// gas HEIGHT_OF_PADS THRUST_N MASS_FLOW CANT SPREAD OUT.bin [raptor]
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define G 1.17
#define D 0.25
#define NR 360
typedef struct { double q[4]; } S;
static int NZ; static char *solid, *held; static S *U, *U0, *K, *W;
#define I(i, j) ((j)*NR + (i))
static S prim(S u) { S w; double r = fmax(u.q[0], 1e-12); w.q[0] = r; w.q[1] = u.q[1]/r; w.q[2] = u.q[2]/r; w.q[3] = fmax((G-1)*(u.q[3] - 0.5*r*(w.q[1]*w.q[1] + w.q[2]*w.q[2])), 1e-9); return w; }
static S cons(S w) { S u; u.q[0] = w.q[0]; u.q[1] = w.q[0]*w.q[1]; u.q[2] = w.q[0]*w.q[2]; u.q[3] = w.q[3]/(G-1) + 0.5*w.q[0]*(w.q[1]*w.q[1] + w.q[2]*w.q[2]); return u; }
static double lim(double a, double b) { return a*b <= 0 ? 0 : (fabs(a) < fabs(b) ? a : b); }
static S at(int i, int j, S here, int dir) { // a neighbour, or the mirror image at a wall
  if (i < 0) { S w = W[I(0, j)]; w.q[1] = -w.q[1]; return w; }
  if (j < 0) { S w = here; w.q[2] = -w.q[2]; return w; }
  if (i >= NR || j >= NZ) return here;
  if (solid[I(i, j)]) { S w = here; w.q[1+dir] = -w.q[1+dir]; return w; }
  return W[I(i, j)]; }
static S hll(S l, S r, int d) {
  double al = sqrt(G*l.q[3]/l.q[0]), ar = sqrt(G*r.q[3]/r.q[0]), vl = l.q[1+d], vr = r.q[1+d], sl = fmin(vl-al, vr-ar), sr = fmax(vl+ar, vr+ar); sr = fmax(sr, vl+al);
  S ul = cons(l), ur = cons(r), fl, fr, f; for (int k = 0; k < 4; k++) { fl.q[k] = ul.q[k]*vl; fr.q[k] = ur.q[k]*vr; }
  fl.q[1+d] += l.q[3]; fl.q[3] += l.q[3]*vl; fr.q[1+d] += r.q[3]; fr.q[3] += r.q[3]*vr;
  if (sl >= 0) return fl; if (sr <= 0) return fr;
  for (int k = 0; k < 4; k++) f.q[k] = (sr*fl.q[k] - sl*fr.q[k] + sl*sr*(ur.q[k]-ul.q[k]))/(sr-sl); return f; }
static S face(int i, int j, int d) { // flux through the face between (i-1,j) and (i,j), or (i,j-1) and (i,j)
  int a = d ? i : i-1, b = d ? j-1 : j; S L, R; int inL = a >= 0 && b >= 0 && !solid[I(a, b)], inR = i < NR && j < NZ && !solid[I(i, j)]; S z = {{0}}; if (!inL && !inR) return z;
  if (inL) L = W[I(a, b)]; if (inR) R = W[I(i, j)];
  if (!inL) L = at(a, b, R, d); if (!inR) R = at(i, j, L, d);
  S LL = inL ? at(d ? a : a-1, d ? b-1 : b, L, d) : L, RR = inR ? at(d ? i : i+1, d ? j+1 : j, R, d) : R, l = L, r = R;
  for (int k = 0; k < 4; k++) { if (inL) l.q[k] += 0.5*lim(L.q[k]-LL.q[k], R.q[k]-L.q[k]); if (inR) r.q[k] -= 0.5*lim(R.q[k]-L.q[k], RR.q[k]-R.q[k]); }
  return hll(l, r, d); }
static void rate(void) {
  #pragma omp parallel for schedule(static)
  for (int c = 0; c < NR*NZ; c++) W[c] = prim(U[c]);
  #pragma omp parallel for schedule(static)
  for (int j = 0; j < NZ; j++) for (int i = 0; i < NR; i++) { int c = I(i, j); memset(&K[c], 0, sizeof(S)); if (solid[c] || held[c]) continue;
    S a = face(i, j, 0), b = face(i+1, j, 0), e = face(i, j, 1), f = face(i, j+1, 1); double r0 = i*D, r1 = r0+D, m = 0.5*(r0+r1);
    for (int k = 0; k < 4; k++) K[c].q[k] = (r0*a.q[k] - r1*b.q[k])/(m*D) + (e.q[k] - f.q[k])/D; K[c].q[1] += W[c].q[3]/m; } }
int main(int n, char **v) {
  double h = atof(v[1]), F = atof(v[2]), M = atof(v[3]), cant = atof(v[4]), k = atof(v[5]); int raptor = n > 7; double rc = raptor ? 0 : 4.97, zc = h + (raptor ? 2.5 : 32.85), base = h + 3.0;
  NZ = (int)((zc + 5)/D); size_t N = NR*NZ; solid = calloc(N, 1); held = calloc(N, 1); U = calloc(N, sizeof(S)); U0 = calloc(N, sizeof(S)); K = calloc(N, sizeof(S)); W = calloc(N, sizeof(S)); S *A = calloc(N, sizeof(S));
  double sum = 0, mom = 0; for (int q = -900; q < 900; q++) { double t = (q+0.5)*M_PI/1800, f = raptor ? pow(cos(t), k)*fabs(sin(t))*M_PI : pow(cos(t), k+1); sum += f*M_PI/1800; mom += f*cos(t)*M_PI/1800; }
  double V = F/cos(cant)/(M*mom/sum); fprintf(stderr, "h %.1f: gas leaves at %.0f m/s\n", h, V);
  for (int j = 0; j < NZ; j++) for (int i = 0; i < NR; i++) { int c = I(i, j); double r = (i+0.5)*D, z = (j+0.5)*D, x = r-rc, y = zc-z, d = sqrt(x*x+y*y); solid[c] = r < 4.5 && z > base; S w = {{1e-9, 0, 0, 1e-5}};
    if (!solid[c] && d < (raptor ? 1.6 : 1.1)) { double t = atan2(x, y) - cant; held[c] = 1; double p = cos(t) > 0 ? cos(t) : 0;
      double flux = raptor ? M*(k+1)*pow(p, k)/(2*M_PI*fmax(d, 0.5)*fmax(d, 0.5)) : M*pow(p, k+1)/sum/(2*M_PI*r*fmax(d, 0.4)); w.q[0] = fmax(flux/V, 1e-9); w.q[1] = V*x/fmax(d, 1e-6); w.q[2] = -V*y/fmax(d, 1e-6); w.q[3] = fmax(w.q[0]*V*V/(G*36), 1e-5); if (p <= 0) w.q[1] = w.q[2] = 0; }
    U[c] = cons(w); }
  double t = 0, end = (zc + 90)/V*4.0, from = 0.6*end, tot = 0; long steps = 0;
  while (t < end) { rate(); double s = 1; 
    #pragma omp parallel for reduction(max:s)
    for (int c = 0; c < (int)N; c++) if (!solid[c]) { double a = sqrt(G*W[c].q[3]/W[c].q[0]); if (W[c].q[0] > 1e-8) s = fmax(s, fmax(fabs(W[c].q[1]), fabs(W[c].q[2])) + a); }
    double dt = 0.35*D/fmin(s, 9000);
    for (int half = 0; half < 2; half++) { if (half) rate();
      #pragma omp parallel for
      for (int c = 0; c < (int)N; c++) { if (solid[c] || held[c]) continue; if (!half) U0[c] = U[c]; for (int q = 0; q < 4; q++) U[c].q[q] = half ? 0.5*(U0[c].q[q] + U[c].q[q] + dt*K[c].q[q]) : U[c].q[q] + dt*K[c].q[q];
        if (!(U[c].q[0] > 1e-9)) { S w = {{1e-9, 0, 0, 1e-5}}; U[c] = cons(w); } S w = prim(U[c]); double sp = sqrt(w.q[1]*w.q[1]+w.q[2]*w.q[2]); if (sp > 6000) { w.q[1] *= 6000/sp; w.q[2] *= 6000/sp; } w.q[3] = fmin(w.q[3], w.q[0]*4e6); U[c] = cons(w); } }
    t += dt; steps++; if (t > from) { tot += dt; for (size_t c = 0; c < N; c++) { S w = prim(U[c]); A[c].q[0] += dt*w.q[0]; A[c].q[1] += dt*w.q[0]*w.q[1]; A[c].q[2] += dt*w.q[0]*w.q[2]; A[c].q[3] += dt*w.q[3]; } } }
  FILE *f = fopen(v[6], "wb"); int hd[2] = {NR, NZ}; fwrite(hd, 4, 2, f); double hh[2] = {D, h}; fwrite(hh, 8, 2, f);
  for (size_t c = 0; c < N; c++) { float o[4]; double r = A[c].q[0]/tot; o[0] = solid[c] ? -1 : r; o[1] = A[c].q[1]/tot/fmax(r, 1e-12); o[2] = A[c].q[2]/tot/fmax(r, 1e-12); o[3] = A[c].q[3]/tot; fwrite(o, 4, 4, f); }
  fclose(f); fprintf(stderr, "h %.1f: %ld steps\n", h, steps); return 0; }
