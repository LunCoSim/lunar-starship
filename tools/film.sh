#!/bin/sh
# The whole mission as a film: LUNCOSIM=... tools/film.sh OUT.mp4 [seconds] [WxH] [more luncosim options]
# Then tools/finish_film.py adds the display, the label and the music.
set -e
cd "$(dirname "$0")/.."; out=$1 long=${2:-211} size=${3:-3840x2160}; shift; [ $# -gt 0 ] && shift; [ $# -gt 0 ] && shift
L=/Landing; ports=$L/Ship/Guidance.height_m,$L/Ship/Guidance.descent_mps,$L/Ship/Guidance.phase_out,$L/Ship/Guidance.tilt_deg,$L/Ship/Guidance.speed_mps,$L/Ship/Engines.propellant_kg,$L/Ship/Engines.raptor_level,$L/Ship/Engines.landing_level,$L/Hoist/HoistJoint.displacement,$L/Pilot.speed_mps,$L/Pilot.driven_m,$L/Station.power_kw
LUNCOSIM_EPHEMERAL_SETTINGS=1 "${LUNCOSIM:-luncosim}" --scene sim/scenes/landing.usda --offscreen --render-quality high --record-offline "$out" --record-preset veryfast --record-fps 30 --record-size "$size" --record-frames $((long*30)) --record-signals "$ports" "$@" > "$out.log" 2>&1
# When another program fills the graphics card, LunCoSim goes on with coarser shadows: such a film is not good enough.
if grep -aq "could not allocate the .* shadow map" "$out.log"; then echo "The graphics card was full and shadows became coarse: record again ($out.log)" >&2; exit 3; fi
