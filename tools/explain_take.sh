#!/bin/sh
# One take for the teaching film, with every force the arrows need: LUNCOSIM=... tools/explain_take.sh OUT.mp4 [seconds] [WxH] [scene] [more luncosim options]
# OUT.csv holds the measured ports, OUT.mp4.log where the camera stood and what each wheel carried. Then tools/explain.py.
set -e
cd "$(dirname "$0")/.."; out=$1 long=${2:-211} size=${3:-3840x2160} scene=${4:-landing}; shift; for _ in 1 2 3; do [ $# -gt 0 ] && shift; done
L=/Landing; all=""; add() { prim=$1; shift; for p in "$@"; do all="$all,$L/$prim.$p"; done; }
pose="position_x position_y position_z quat_w quat_x quat_y quat_z"
add Ship $pose velocity_x velocity_y velocity_z; add Rover $pose; add Hoist/Platform position_x position_y position_z; add Hoist/Gantry position_x position_y position_z
add Mast/Base $pose; add StationHead $pose
add Ship/Guidance height_m descent_mps phase_out tilt_deg speed_mps miss_m trim_rad thrust_cmd_n
add Ship/Engines propellant_kg raptor_level landing_level mass_kg raptor_thrust_n ring_thrust_n legs_n force_x force_y force_z torque_x torque_y torque_z raptor_isp_s ring_isp_s raptor_full_n landing_n raptor_exit_mps
add Ship/Thrusters up1 up2 up3 up4 low1 low2 low3 low4 roll_plus roll_minus thruster_n
add Dust/Soil pressure_pa erosion_kg_s eroded_kg grain_mps ring_m
for n in 0 1 2 3; do for c in a b c d; do add Foot$n/Pad$c contact_force; done; add Leg$n displacement; done
add Hoist/HoistJoint displacement velocity; add Hoist/HoistMotor effort reached; add Hoist/GantryMotor effort reached; add Hoist/GantryJoint displacement
add DoorSouth/Motor effort reached; add DoorNorth/Motor effort reached; add Ramp/Motor effort reached
add Pilot speed_mps driven_m leg_out throttle steer brake; add Station power_kw miss_deg mast wings battery set_down
LUNCOSIM_EPHEMERAL_SETTINGS=1 "${LUNCOSIM:-luncosim}" --scene "sim/scenes/$scene.usda" --offscreen --render-quality "${QUALITY:-high}" --record-offline "$out" --record-preset veryfast --record-fps 30 --record-size "$size" \
  --record-frames $((long*30)) --set $L/Rig/Show.lunco:param:trace=1 --set $L/Rig/Show.lunco:param:explained="${SHOTS:-1}" --record-signals "${all#,}" "$@" > "$out.log" 2>&1
if grep -aq "could not allocate the .* shadow map" "$out.log"; then echo "The graphics card was full and shadows became coarse: record again ($out.log)" >&2; exit 3; fi
