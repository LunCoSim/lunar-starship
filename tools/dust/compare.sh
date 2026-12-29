#!/bin/sh
# The same thrust from the ring on the hull and from one engine under the ship, for the teaching film: tools/dust/compare.sh OUT_DIR (some minutes)
set -e
out=$(mkdir -p "$1" && cd "$1" && pwd); cd "$(dirname "$0")"; gcc -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp gas.c -o "$out/gas" -lm
export OMP_NUM_THREADS=$(( ($(nproc) + 1) / 2 ))
for h in 20 10 5; do "$out/gas" $h 680000 216 0.2355 3 "$out/ring$h.bin" & a=$!; "$out/gas" $h 680000 200 0 3.15 "$out/under$h.bin" raptor & b=$!; wait $a; wait $b; done
