model RoverPilot
  "Drives the rover along three points, slowing for turns and for the last, and then backs away from its load"
  parameter Real x1 = 0;
  parameter Real z1 = 0;
  parameter Real x2 = 0;
  parameter Real z2 = 0;
  parameter Real x3 = 0;
  parameter Real z3 = 0;
  parameter Real back_m = 6.5 "How far it backs away (m)";
  parameter Real cruise_mps = 1.8 "(m/s)";
  parameter Real reach_m = 2.5 "Distance at which a point counts as passed (m)";
  input Real go = 0 "Number of the last point to drive to; 0 stands still";
  input Real position_x = 0;
  input Real position_z = 0;
  input Real velocity_x = 0;
  input Real velocity_z = 0;
  input Real quat_w = 1;
  input Real quat_x = 0;
  input Real quat_y = 0;
  input Real quat_z = 0;
  output Real throttle;
  output Real steer;
  output Real brake;
  output Real leg_out "Point being driven to, 1 to 3; 4 backing away, 5 when done";
  output Real speed_mps;
  output Real away_m "Distance to that point (m)";
  output Real driven_m;
  discrete Real leg(start = 1, fixed = true);
  Real way(start = 0, fixed = true);
  Real pace(start = 0, fixed = true) "Speed asked for now (m/s)";
  Real back(start = 0, fixed = true) "Distance backed (m)";
  Real push(start = 0, fixed = true) "Throttle added while it stays slower than asked, as on a slope";
protected
  Real tx, tz, fx, fz, dx, dz, forward, side, bearing, want, moving, reverse, r1, r2, r3;
algorithm
  when sample(0, 1/30) then
    leg := if pre(leg) < 4.5 and pre(leg) <= go + 0.1 and (if pre(leg) < 1.5 then r1 elseif pre(leg) < 2.5 then r2 elseif pre(leg) < 3.5 then r3 else reach_m*(1 + back_m - back)) < reach_m then pre(leg) + 1 else pre(leg);
  end when;
equation
  r1 = sqrt((x1 - position_x)^2 + (z1 - position_z)^2 + 1e-9);
  r2 = sqrt((x2 - position_x)^2 + (z2 - position_z)^2 + 1e-9);
  r3 = sqrt((x3 - position_x)^2 + (z3 - position_z)^2 + 1e-9);
  reverse = if leg > 3.5 then 1 else 0;
  tx = if leg < 1.5 then x1 elseif leg < 2.5 then x2 else x3;
  tz = if leg < 1.5 then z1 elseif leg < 2.5 then z2 else z3;
  dx = tx - position_x;
  dz = tz - position_z;
  away_m = sqrt(dx^2 + dz^2 + 1e-9);
  // The rover's nose is its -Z axis.
  fx = -2*(quat_x*quat_z + quat_w*quat_y);
  fz = -(1 - 2*(quat_x^2 + quat_y^2));
  forward = fx*dx + fz*dz;
  side = fx*dz - fz*dx;
  bearing = atan2(side, forward);
  moving = if go > 0.5 and leg <= go + 0.1 and leg < 4.5 then 1 else 0;
  speed_mps = velocity_x*fx + velocity_z*fz;
  want = moving*(if reverse > 0.5 then -min(1.0, 0.3 + 0.5*(back_m - back)) else min(if way < 7 then 0.7 else cruise_mps, 0.4 + 0.3*away_m)*max(0.35, 1 - 0.8*abs(bearing)));
  // The load ahead of the front wheels tips the rover at about 0.5 m/s2 of braking: change speed at half that.
  der(pace) = max(-0.25, min(0.4, (want - pace)/0.3));
  // Without `push` it nearly stops on a small rise: the soil and the slope ask for more than the pace does.
  der(push) = if moving < 0.5 then -2*push elseif (push > 0.5 and pace > speed_mps) or (push < -0.5 and pace < speed_mps) then 0 else 0.5*(pace - speed_mps);
  throttle = max(-0.7, min(0.9, 0.4*pace + 0.5*(pace - speed_mps) + push));
  steer = moving*(1 - reverse)*max(-0.6, min(0.6, 0.9*bearing));
  brake = if moving < 0.5 and abs(pace) < 0.05 and abs(speed_mps) < 0.12 then 1 else 0;
  leg_out = leg;
  der(way) = abs(speed_mps)*moving;
  der(back) = abs(speed_mps)*moving*reverse;
  driven_m = way;
end RoverPilot;
