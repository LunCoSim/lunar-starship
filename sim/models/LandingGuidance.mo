model LandingGuidance
  "Guidance and autopilot from the start of the braking burn to engine cutoff on the ground"
  // Scene axes: X east, Y up, Z south. Body +Y is the nose. Heights are of the pads above the landing point.
  parameter Real pad_x_m = 0 "Landing point, east (m)";
  parameter Real pad_y_m = 0 "Landing point, height of the ground (m)";
  parameter Real pad_z_m = 0 "Landing point, south (m)";
  parameter Real stand_m = 20 "Centre of mass above the pads (m)";
  parameter Real ignition_s = 3.5 "Free fall before the braking burn (s)";
  parameter Real burn_s = 30 "Planned length of the braking burn (s)";
  parameter Real gate_height_m = 60 "Pad height where the landing engines take over (m)";
  parameter Real gate_speed_mps = 9 "Descent speed there (m/s)";
  parameter Real final_decel = 0.75 "Planned deceleration under the landing engines (m/s2)";
  parameter Real touch_speed = 0.6 "Descent speed over the last metres (m/s)";
  parameter Real settling_s = 3 "Time the thrusters go on after touchdown (s)";
  parameter Real cutoff_height_m = 0.12 "Pad height at which the engines stop (m)";
  parameter Real settle_s = 10 "Before the end of the braking burn, when position hold takes over (s)";
  parameter Real hold_position = 0.03 "Position hold: slower than the ship can tilt (1/s2)";
  parameter Real hold_velocity = 0.28 "(1/s)";
  parameter Real attitude_frequency = 1.0 "Bandwidth of the attitude loop (rad/s)";
  parameter Real attitude_damping = 0.85 "Damping ratio of the attitude loop";
  parameter Real trim_full_rad = 0.06097 "Angle of the braking thrust to the nose: the Raptor stands 1.05 m beside the axis (rad)";
  parameter Real gravity = 1.623 "Gravity at the site (m/s2)";
  input Real position_x = 0;
  input Real position_y = 1800;
  input Real position_z = 0;
  input Real velocity_x = 0;
  input Real velocity_y = 0;
  input Real velocity_z = 0;
  input Real quat_w = 1;
  input Real quat_x = 0;
  input Real quat_y = 0;
  input Real quat_z = 0;
  input Real rate_x = 0;
  input Real rate_y = 0;
  input Real rate_z = 0;
  input Real mass_kg = 220000;
  input Real inertia_long_kgm2 = 5e7;
  input Real inertia_roll_kgm2 = 2.2e6;
  Real settling "1 while the thrusters calm the standing ship, then 0";
  output Real phase_out "0 free fall, 1 braking on the Raptor, 2 landing engines, 3 on the ground";
  output Real trim_rad "Angle between the nose and the thrust now (rad)";
  output Real thrust_cmd_n "Thrust asked for (N)";
  output Real torque_x_cmd "Torque asked for, scene axes (N.m)";
  output Real torque_y_cmd;
  output Real torque_z_cmd;
  output Real height_m "Pads above the landing point (m)";
  output Real speed_mps;
  output Real descent_mps;
  output Real miss_m "Distance from the landing point, along the ground (m)";
  output Real tilt_deg "Nose from vertical (deg)";
  output Real touch_speed_mps "Descent speed at engine cutoff (m/s)";
  output Real touch_time_s "Time of engine cutoff (s)";
  discrete Real phase(start = 0, fixed = true);
  discrete Real start_time(start = 0, fixed = true);
  discrete Real touch_v(start = 0, fixed = true);
  discrete Real touch_t(start = 0, fixed = true);
  Real trim(start = 0, fixed = true);
  Real aim_x(start = -0.66, fixed = true) "Wanted nose direction, smoothed";
  Real aim_z(start = 0, fixed = true);
protected
  Real h, dx, dz, tgo;
  Real ax, ay, az "Wanted acceleration without gravity (m/s2)";
  Real v_ref;
  Real f "Size of the wanted thrust acceleration (m/s2)";
  Real lx, lz, lat;
  Real nx, ny, nz "Direction of the thrust in the scene";
  Real yx, yy, yz "Nose in the scene";
  Real ux, uy, uz "Wanted nose, unit length";
  Real ex, ey, ez, wn, side_x, heading;
algorithm
  // Engines stop at the ground, or when the ship stops coming down close to it: on uneven ground a pad stands first.
  when sample(0, 1/60) then
    phase := if pre(phase) < 0.5 and h < cutoff_height_m then 3
      elseif pre(phase) < 0.5 and time >= ignition_s then 1
      elseif pre(phase) > 0.5 and pre(phase) < 1.5 and (start_time + burn_s - time < 1.0 or h < gate_height_m) then 2
      elseif pre(phase) > 1.5 and pre(phase) < 2.5 and (h < cutoff_height_m or h < 1.0 and velocity_y > -0.2) then 3
      else pre(phase);
    start_time := if pre(phase) < 0.5 and phase > 0.5 then time else pre(start_time);
    touch_v := if pre(phase) < 2.5 and phase > 2.5 then -velocity_y else pre(touch_v);
    touch_t := if pre(phase) < 2.5 and phase > 2.5 then time else pre(touch_t);
  end when;
equation
  h = position_y - pad_y_m - stand_m;
  dx = position_x - pad_x_m;
  dz = position_z - pad_z_m;
  tgo = max(1.0, (if phase < 0.5 then burn_s else start_time + burn_s - time));
  v_ref = sqrt(touch_speed^2 + 2*final_decel*max(0, h - 1.5));
  lx = -hold_position*dx - hold_velocity*velocity_x;
  lz = -hold_position*dz - hold_velocity*velocity_z;
  lat = min(1, (0.12 + 0.014*max(0, h))/sqrt(lx^2 + lz^2 + 1e-9));
  // Braking: along the ground, Apollo's law: over the landing point, at rest, and with no sideways acceleration
  // left at the end, so that the ship comes upright by itself. Its last seconds would chase small errors faster
  // than the ship can tilt, so position hold, which asks for nearly the same there, takes over. In height, the acceleration, linear in time, that
  // ends at the gate with the wanted descent speed.
  // Then a speed profile for the height, and a pull to the landing point: firm while high, gentle near the ground.
  ax = if phase < 1.5 and tgo > settle_s then -12*dx/tgo^2 - 6*velocity_x/tgo
    elseif h > 4 then lx*lat else -0.15*velocity_x;
  az = if phase < 1.5 and tgo > settle_s then -12*dz/tgo^2 - 6*velocity_z/tgo
    elseif h > 4 then lz*lat else -0.15*velocity_z;
  ay = if phase < 1.5 then 6*(gate_height_m - h - velocity_y*tgo)/tgo^2 - 2*(-gate_speed_mps - velocity_y)/tgo
    else (if h > 1.5 then final_decel*min(1.3, (velocity_y/v_ref)^2) else 0) + 1.1*(-v_ref - velocity_y);
  f = sqrt(ax^2 + max(0.3, ay + gravity)^2 + az^2);
  der(aim_x) = (ax/f - aim_x)/0.3;
  der(aim_z) = (az/f - aim_z)/0.3;
  ux = if phase > 2.5 then 0 else aim_x;
  uz = if phase > 2.5 then 0 else aim_z;
  uy = sqrt(max(0.05, 1 - ux^2 - uz^2));
  yx = 2*(quat_x*quat_y - quat_w*quat_z);
  yy = 1 - 2*(quat_x^2 + quat_z^2);
  yz = 2*(quat_y*quat_z + quat_w*quat_x);
  // The thrust is what has to point the right way, so the ship leans a little while the Raptor, off its axis, burns.
  der(trim) = ((if phase < 1.5 then trim_full_rad else 0) - trim)/0.5;
  trim_rad = trim;
  nx = cos(trim)*yx - sin(trim)*2*(quat_x*quat_z + quat_w*quat_y);
  ny = cos(trim)*yy - sin(trim)*2*(quat_y*quat_z - quat_w*quat_x);
  nz = cos(trim)*yz - sin(trim)*(1 - 2*(quat_x^2 + quat_y^2));
  // Ask for the part of the demand that points there.
  thrust_cmd_n = if phase < 0.5 or phase > 2.5 then 0 else mass_kg*max(0, ax*nx + (ay + gravity)*ny + az*nz);
  ex = ny*uz - nz*uy;
  ey = nz*ux - nx*uz;
  ez = nx*uy - ny*ux;
  wn = rate_x*nx + rate_y*ny + rate_z*nz;
  // Roll: keep the garage, body +X, to the east.
  side_x = 1 - 2*(quat_y^2 + quat_z^2);
  heading = atan2(-2*(quat_x*quat_z - quat_w*quat_y), max(0.05, side_x));
  // On the ground the attitude thrusters only damp the rocking from leg to leg.
  // The thrusters calm the ship while its legs settle, then shut down for good.
  settling = max(0, min(1, touch_t + settling_s + 1 - time));
  torque_x_cmd = if phase > 2.5 then -0.9*settling*inertia_long_kgm2*rate_x else inertia_long_kgm2*attitude_frequency*(attitude_frequency*ex - 2*attitude_damping*(rate_x - wn*nx));
  torque_z_cmd = if phase > 2.5 then -0.9*settling*inertia_long_kgm2*rate_z else inertia_long_kgm2*attitude_frequency*(attitude_frequency*ez - 2*attitude_damping*(rate_z - wn*nz));
  torque_y_cmd = if phase > 2.5 then 0 else inertia_long_kgm2*attitude_frequency*attitude_frequency*ey + inertia_roll_kgm2*(-0.25*heading - 1.0*wn);
  phase_out = phase;
  height_m = h;
  speed_mps = sqrt(velocity_x^2 + velocity_y^2 + velocity_z^2 + 1e-9);
  descent_mps = -velocity_y;
  miss_m = sqrt(dx^2 + dz^2 + 1e-9);
  tilt_deg = 57.29578*acos(max(-1, min(1, yy)));
  touch_speed_mps = touch_v;
  touch_time_s = touch_t;
end LandingGuidance;
