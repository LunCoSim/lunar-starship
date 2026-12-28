model CargoHoist
  "Doors, gantry and hoist of the garage: where the motors of the joints are told to go"
  parameter Real reach_m = 5.6 "Travel of the gantry out of the garage (m)";
  parameter Real drop_m = 26.6 "Travel of the platform to the ground (m)";
  parameter Real gantry_speed = 0.8 "(m/s)";
  parameter Real hoist_speed = 1.4 "(m/s)";
  parameter Real slow_m = 1.6 "Last part of a travel, over which the speed falls off (m)";
  parameter Real door_turn_rad = 0.7 "Travel of a leaf (rad)";
  parameter Real ramp_turn_rad = 1.85 "Further than the ground lets it go: the motor then only presses lightly (rad)";
  input Real doors_cmd = 0 "1 opens the doors";
  input Real gantry_cmd = 0 "1 runs the gantry out";
  input Real lower_cmd = 0 "1 lowers the platform";
  input Real ramp_cmd = 0 "1 folds the ramp down";
  output Real ramp_rad "Turn of the ramp from upright (rad)";
  output Real doors "0 shut, 1 open";
  output Real door_south_rad "Turn of the door leaves round the hull (rad)";
  output Real door_north_rad;
  output Real gantry_m "Gantry out of the garage (m)";
  output Real platform_m "Platform against its place in the garage, down negative (m)";
  output Real lowered "1 when the platform has reached the ground";
  Real r(start = 0, fixed = true);
  Real d(start = 0, fixed = true);
  Real g(start = 0, fixed = true);
  Real gv(start = 0, fixed = true);
  Real p(start = 0, fixed = true);
  Real pv(start = 0, fixed = true);
protected
  Real gt, pt;
equation
  der(r) = if ramp_cmd > 0.5 and r < ramp_turn_rad then 0.5 else 0;
  ramp_rad = r;
  der(d) = max(-0.25, min(0.25, 3*((if doors_cmd > 0.5 then 1 else 0) - d)));
  gt = (if gantry_cmd > 0.5 then reach_m else 0) - g;
  der(g) = gv;
  der(gv) = (gantry_speed*max(-1, min(1, gt/slow_m)) - gv)/0.5;
  pt = (if lower_cmd > 0.5 then drop_m else 0) - p;
  der(p) = pv;
  der(pv) = (hoist_speed*max(-1, min(1, pt/slow_m)) - pv)/0.6;
  doors = d;
  door_south_rad = -door_turn_rad*d^2*(3 - 2*d);
  door_north_rad = door_turn_rad*d^2*(3 - 2*d);
  gantry_m = g;
  platform_m = -p;
  lowered = if p > drop_m - 0.05 then 1 else 0;
end CargoHoist;
