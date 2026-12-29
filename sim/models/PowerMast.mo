model PowerMast
  "Controller of the power station: arm, mast and array motors, cells and battery"
  // The motors of the joints move the bodies; this program says where to, and works out the power from where the
  // array really is.
  parameter Real area_m2 = 30.4 "Cells on both wings (m2)";
  parameter Real efficiency = 0.2455 "Cells 30 %, 88 % of the area, 93 % after wiring and dust";
  parameter Real sunlight_w_m2 = 1361 "Sunlight at the Moon (W/m2)";
  parameter Real sun_elevation_deg = 5.9 "Height of the Sun: the array stands upright (deg)";
  parameter Real sun_azimuth_deg = 33.202 "Clockwise from north (deg)";
  parameter Real load_w = 900 "What the site draws (W)";
  parameter Real battery_wh = 12000 "Battery (Wh)";
  parameter Real lower_mps = 0.2 "Speed at which the rover's arm lowers it (m/s)";
  parameter Real arm_max_m = 1.0 "Travel of the arm (m)";
  parameter Real touch_m = 0.012 "The arm runs ahead of the station by this much once the ground holds it (m)";
  parameter Real clear_m = 0.08 "The tines drop by this much before the rover backs out (m): it rises on its springs without the load";
  parameter Real stage_m = 2.05 "Travel of each stage (m)";
  parameter Real length_m = 9.5 "Length of the wings (m)";
  parameter Real unroll_s = 9 "Time to unroll the wings (s)";
  input Real lower = 0 "1 lowers the arm to the ground";
  input Real withdraw = 0 "1 drops the tines clear of the station once the rover has let go of it";
  input Real arm_m = 0 "Measured travel of the arm, down negative (m)";
  input Real deploy = 0 "1 raises the array";
  input Real quat_w = 1;
  input Real quat_x = 0;
  input Real quat_y = 0;
  input Real quat_z = 0;
  input Real rise1_m = 0 "Measured travel of the stages (m)";
  input Real rise2_m = 0;
  input Real rise3_m = 0;
  input Real rise4_m = 0;
  input Real mast_up = 0 "1 when the motor of the mast has reached its end";
  input Real foot_m = 0 "Measured travel of the wings' lower bar, down negative (m)";
  input Real head_rad = 0 "Measured turn of the head (rad)";
  output Real arm_target_m;
  output Real set_down "1 when the ground carries the station";
  output Real tines_clear "1 when the tines have dropped";
  output Real raise "Command to the motor of the mast (LunCoSim: Mechanisms.MotorTravel), 0 or 1";
  output Real foot_target_m;
  output Real head_target_rad;
  output Real mast "0 stowed, 1 up";
  output Real wings "0 rolled up, 1 out";
  output Real power_kw "From the cells";
  output Real battery "Charge, 0 to 1";
  output Real miss_deg "Angle between the cells and the Sun, seen from above (deg)";
  Real reach(start = 0, fixed = true);
  Real felt(start = 0, fixed = true);
  Real drop(start = 0, fixed = true) "Further travel of the arm under the station (m)";
  Real w(start = 0, fixed = true);
  Real a(start = 0, fixed = true);
  Real b(start = 0.35, fixed = true);
protected
  Real yaw, off, want;
equation
  // Hanging on the arm, the station's weight pulls the joint below its target; when the target runs ahead of the
  // station instead, the ground is holding it: the arm stops there.
  der(reach) = if lower > 0.5 and felt < 0.1 and reach < arm_max_m then lower_mps else 0;
  der(felt) = if lower > 0.5 and felt < 1 and (felt > 0.1 or arm_m + reach > touch_m) then 2 else 0;
  der(drop) = if withdraw > 0.5 and drop < clear_m then lower_mps else 0;
  tines_clear = if withdraw > 0.5 and arm_m + reach < 0.02 - clear_m then 1 else 0;
  arm_target_m = -(reach + drop);
  set_down = if felt > 0.9 then 1 else 0;
  raise = if deploy > 0.5 then 1 else 0;
  mast = (rise1_m + rise2_m + rise3_m + rise4_m)/4/stage_m;
  der(w) = if deploy > 0.5 and mast_up > 0.5 and w < 1 then 1/unroll_s else 0;
  foot_target_m = -length_m*min(1, w)^2*(3 - 2*min(1, w));
  // Cells look along the base's Z and work on both faces: the nearest way to face the Sun is under a quarter turn.
  yaw = atan2(2*(quat_x*quat_z + quat_w*quat_y), 1 - 2*(quat_x^2 + quat_y^2));
  off = atan2(sin(sun_azimuth_deg/57.29578), -cos(sun_azimuth_deg/57.29578)) - yaw;
  want = 0.5*atan2(sin(2*off), cos(2*off));
  der(a) = if w > 0.02 then max(-0.15, min(0.15, 1.2*(want - a))) else 0;
  head_target_rad = a;
  wings = max(0, min(1, -foot_m/length_m));
  miss_deg = 57.29578*(want - head_rad);
  power_kw = area_m2*wings*efficiency*sunlight_w_m2*max(0, cos(want - head_rad))*cos(sun_elevation_deg/57.29578)/1000;
  der(b) = if b < 1 or power_kw*1000 < load_w then (power_kw*1000 - (if deploy > 0.5 then load_w else 0))/3600/battery_wh else 0;
  battery = min(1, b);
end PowerMast;
