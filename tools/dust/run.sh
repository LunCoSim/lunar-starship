#!/bin/sh
# Simulate the landing engines' gas and the grains it carries at six heights: tools/dust/run.sh (a few minutes; needs gcc, numpy).
# Results in .cache/dust: gas gN.bin, dust dN.npz. The fits to them stand in LunCoSim's VacuumDust.mo and vacuum_dust.wesl, with this ship's numbers in tools/build_scenes.py.
set -e
cd "$(dirname "$0")/../.."; mkdir -p .cache/dust; gcc -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp tools/dust/gas.c -o .cache/dust/gas -lm
for h in 35 20 10 5 2 0; do .cache/dust/gas $h 680000 216 0.2355 3 .cache/dust/g$h.bin; python3 tools/dust/grains.py $h .cache/dust/g$h.bin .cache/dust/d$h.npz; done
