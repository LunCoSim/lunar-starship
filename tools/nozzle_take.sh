#!/bin/sh
# The gas inside the engine for the teaching film, with every slice's speed, pressure and Mach number: LUNCOSIM=... tools/nozzle_take.sh OUT.mp4 [seconds] [WxH]
set -e
cd "$(dirname "$0")/.."; out=$1 long=${2:-50} size=${3:-3840x2160}; F=/Nozzle/Flow; all="$F.gas_ms,$F.thrust_exit_n,$F.thrust_wall_n,$F.flow_kgs,$F.chamber_bar,$F.exit_mps,$F.exit_bar,/Nozzle/Formula.raptor_full_n"
for k in $(seq 48); do for p in x_m speed_mps pressure_bar mach; do all="$all,$F.$p[$k]"; done; done
LUNCOSIM_EPHEMERAL_SETTINGS=1 "${LUNCOSIM:-luncosim}" --scene sim/scenes/nozzle.usda --offscreen --camera Main --record-offline "$out" --record-preset veryfast --record-fps 30 --record-size "$size" --record-frames $((long*30)) --record-signals "$all" > "$out.log" 2>&1
