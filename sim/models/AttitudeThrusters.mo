model AttitudeThrusters
  "Which attitude thrusters give the torque that LandingEngines applies: eight blow outwards to tilt the ship, four sideways to roll it"
  // The torque itself acts in LandingEngines. Real thrusters fire in pulses; the pulses here have the same average, for the eye.
  parameter Real rcs_nm = 1.5e6 "Largest tilting torque, as in LandingEngines (N.m)";
  parameter Real roll_nm = 3.6e5 "Rolling torque of one pair (N.m)";
  parameter Real arm_m = 34.65 "Between the upper and the lower thrusters (m)";
  parameter Real pulse_hz = 3 "Pulses a second";
  parameter Real u1 = 52 "Angles of the upper blocks from the garage (deg)";
  parameter Real u2 = 142;
  parameter Real u3 = 218;
  parameter Real u4 = 308;
  parameter Real l1 = 66 "Angles of the lower blocks (deg)";
  parameter Real l2 = 160;
  parameter Real l3 = 200;
  parameter Real l4 = 294;
  constant Real deg = 0.0174532925;
  input Real torque_x = 0 "Torque on the ship, scene axes (N.m)";
  input Real torque_y = 0;
  input Real torque_z = 0;
  input Real quat_w = 1;
  input Real quat_x = 0;
  input Real quat_y = 0;
  input Real quat_z = 0;
  output Real up1(start = 0, fixed = true) "Upper thrusters, share of full thrust";
  output Real up2(start = 0, fixed = true);
  output Real up3(start = 0, fixed = true);
  output Real up4(start = 0, fixed = true);
  output Real low1(start = 0, fixed = true) "Lower thrusters";
  output Real low2(start = 0, fixed = true);
  output Real low3(start = 0, fixed = true);
  output Real low4(start = 0, fixed = true);
  output Real roll_plus(start = 0, fixed = true) "Pair that rolls the ship one way";
  output Real roll_minus(start = 0, fixed = true) "and back";
  output Real thruster_n "Full thrust of one tilting thruster (N)";
protected
  Real bx, by, bz, share, fx, fz, gate;
  Real c_up1, c_up2, c_up3, c_up4, c_low1, c_low2, c_low3, c_low4, c_roll_plus, c_roll_minus "What each valve is told; the gas follows, and thins out over a few tenths of a second";
equation
  // The torque in the ship's own axes; beyond the thrusters' limit the gimbal and the throttles do the rest.
  share = min(1, rcs_nm/sqrt(torque_x^2 + torque_y^2 + torque_z^2 + 1))/rcs_nm;
  bx = share*(torque_x*(1 - 2*(quat_y^2 + quat_z^2)) + torque_y*2*(quat_x*quat_y + quat_w*quat_z) + torque_z*2*(quat_x*quat_z - quat_w*quat_y));
  by = share*(torque_x*2*(quat_x*quat_y - quat_w*quat_z) + torque_y*(1 - 2*(quat_x^2 + quat_z^2)) + torque_z*2*(quat_y*quat_z + quat_w*quat_x));
  bz = share*(torque_x*2*(quat_x*quat_z + quat_w*quat_y) + torque_y*2*(quat_y*quat_z - quat_w*quat_x) + torque_z*(1 - 2*(quat_x^2 + quat_y^2)));
  thruster_n = rcs_nm/arm_m;
  // Push wanted at the top, as a share of one thruster; the bottom pushes the other way. Gas leaves against the push.
  fx = -bz;
  fz = bx;
  gate = 0.05 + 0.45*(0.5 + 0.5*sin(2*3.14159265*pulse_hz*time));
  der(up1) = 25*max(0, c_up1 - up1) - 10*max(0, up1 - c_up1);
  c_up1 = max(0, min(1, 8*(-(fx*cos(u1*deg) + fz*sin(u1*deg)) - gate)));
  der(up2) = 25*max(0, c_up2 - up2) - 10*max(0, up2 - c_up2);
  c_up2 = max(0, min(1, 8*(-(fx*cos(u2*deg) + fz*sin(u2*deg)) - gate)));
  der(up3) = 25*max(0, c_up3 - up3) - 10*max(0, up3 - c_up3);
  c_up3 = max(0, min(1, 8*(-(fx*cos(u3*deg) + fz*sin(u3*deg)) - gate)));
  der(up4) = 25*max(0, c_up4 - up4) - 10*max(0, up4 - c_up4);
  c_up4 = max(0, min(1, 8*(-(fx*cos(u4*deg) + fz*sin(u4*deg)) - gate)));
  der(low1) = 25*max(0, c_low1 - low1) - 10*max(0, low1 - c_low1);
  c_low1 = max(0, min(1, 8*((fx*cos(l1*deg) + fz*sin(l1*deg)) - gate)));
  der(low2) = 25*max(0, c_low2 - low2) - 10*max(0, low2 - c_low2);
  c_low2 = max(0, min(1, 8*((fx*cos(l2*deg) + fz*sin(l2*deg)) - gate)));
  der(low3) = 25*max(0, c_low3 - low3) - 10*max(0, low3 - c_low3);
  c_low3 = max(0, min(1, 8*((fx*cos(l3*deg) + fz*sin(l3*deg)) - gate)));
  der(low4) = 25*max(0, c_low4 - low4) - 10*max(0, low4 - c_low4);
  c_low4 = max(0, min(1, 8*((fx*cos(l4*deg) + fz*sin(l4*deg)) - gate)));
  der(roll_plus) = 25*max(0, c_roll_plus - roll_plus) - 10*max(0, roll_plus - c_roll_plus);
  c_roll_plus = max(0, min(1, 8*(by*rcs_nm/roll_nm - gate)));
  der(roll_minus) = 25*max(0, c_roll_minus - roll_minus) - 10*max(0, roll_minus - c_roll_minus);
  c_roll_minus = max(0, min(1, 8*(-by*rcs_nm/roll_nm - gate)));
end AttitudeThrusters;
