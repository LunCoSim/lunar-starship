model PlumeGround
  "What the exhaust does to the ground: pressure, soil blown away, and the sheet of dust it leaves as"
  // Exhaust in vacuum spreads as from a point, its density falling with the square of the distance and as cos^k of
  // the angle (Roberts 1963). Where its momentum flux passes a threshold it lifts soil, in proportion to rho*v^2
  // (the form of Metzger 2024), but never more than the gas has push to carry away. The landing engines sit in a ring round
  // the hull: where their gas meets the ground, how it turns in under the ship and where the grains go was simulated
  // beforehand (tools/dust); ring_m and cloud_kg_s are fits to that. See docs/MODEL.md, "Exhaust and dust".
  constant Real pi = 3.14159265358979;
  parameter Real raptor_above_m = 2.5 "Raptor's exit above the pads (m)";
  parameter Real ring_above_m = 32.85 "Landing engines' exits above the pads (m)";
  parameter Real threshold_pa = 12 "Pressure at which soil starts to move (Pa)";
  parameter Real erosion_kg_s_n = 0.053 "Soil lifted per newton of exhaust above the threshold (kg/(s.N))";
  parameter Real grain_radius_m = 35e-6 "Mean grain (m)";
  parameter Real grain_density = 3000 "(kg/m3)";
  parameter Real carried = 0.35 "Share of the thrust that ends as push of the dust along the ground: half of the gas's own";
  parameter Real slowed = 0.65 "Speed of the grains against that in gas which carries no load";
  parameter Real settle_s = 0.9 "Time in which the cloud under the ship falls or leaves (s)";
  parameter Real grain_drag = 2 "Drag coefficient in thin gas";
  input Real raptor_n = 0;
  input Real ring_n = 0;
  input Real raptor_spread = 3;
  input Real ring_spread = 3;
  input Real exit_mps = 3200;
  input Real height_m = 1000 "Pads above the ground (m)";
  output Real pressure_pa "On the ground under the ship (Pa)";
  output Real source_m "Radius within which soil is lifted (m)";
  output Real erosion_kg_s "Soil leaving (kg/s)";
  output Real eroded_kg "Soil gone so far (kg)";
  output Real grain_mps "Speed at which the grains leave (m/s)";
  output Real sheet_kg_s "Soil flying off in the sheet (kg/s)";
  output Real cloud_kg_s "Soil feeding the cloud under the ship, dying away after the engines (kg/s)";
  output Real ring_m "Radius where the gas comes down and parts: outwards, and in under the ship (m)";
  output Real base_m "Hull's base above the ground (m)";
  output Real front_m "How far the first grains have come (m)";
  output Real tail_m "How far the last ones have (m)";
  output Real ring_height_m "Landing engines above the ground (m)";
  Real gone(start = 0, fixed = true);
  Real front(start = 0, fixed = true);
  Real tail(start = 0, fixed = true);
  Real sheet(start = 0, fixed = true);
  Real speed(start = 200, fixed = true);
  Real cloud(start = 0, fixed = true);
  Real ring(start = 0, fixed = true);
protected
  Real h, hr, hn, pr, pn, share, k, thick, x, push, free, under;
equation
  h = max(0, height_m);
  hr = h + raptor_above_m;
  hn = h + ring_above_m;
  ring_height_m = hn;
  pr = max(0, raptor_n)*(raptor_spread + 2)/(2*pi*hr^2);
  pn = max(0, ring_n)*(ring_spread + 2)/(2*pi*hn^2);
  pressure_pa = pr + pn;
  k = (pr*raptor_spread + pn*ring_spread)/(pressure_pa + 1e-6);
  thick = (pr*hr + pn*hn)/(pressure_pa + 1e-6);
  // cos of the angle at which the flux has fallen to the threshold, and the share of the exhaust inside it.
  share = if pressure_pa > threshold_pa then (threshold_pa/pressure_pa)^(1/(k + 4)) else 1;
  source_m = thick*sqrt(max(0, 1/share^2 - 1));
  push = max(0, raptor_n) + max(0, ring_n);
  free = erosion_kg_s_n*push*(1 - share^(k + 2));
  erosion_kg_s = free/(1 + free*speed/(carried*push + 1));
  der(gone) = erosion_kg_s;
  eroded_kg = gone;
  // Grains are dragged along over a path as long as the engine is high: v^2 = 2 a L, never past the gas.
  x = sqrt(0.75*grain_drag*pressure_pa/exit_mps^2*thick/(grain_density*grain_radius_m) + 1e-9);
  der(speed) = ((if erosion_kg_s > 1 then max(50, slowed*exit_mps*x/(1 + x)) else speed) - speed)/0.1;
  grain_mps = speed;
  // Under the ship gas from all sides meets, turns up and swirls against the hull's base, once that is within 35 m or so.
  base_m = h + 3;
  under = pn/(pressure_pa + 1e-6)*min(1, max(0, (36 - h)/12))*min(1, 0.2 + 0.4*h);
  der(cloud) = if erosion_kg_s*under > cloud then (erosion_kg_s*under - cloud)/0.25 else (erosion_kg_s*under - cloud)/settle_s;
  cloud_kg_s = max(0, cloud);
  der(ring) = (pn/(pressure_pa + 1e-6)*(8.5 + 11.5*(1 - exp(-h/10))) - ring)/0.15;
  ring_m = ring;
  der(sheet) = if erosion_kg_s > 1 then (erosion_kg_s - sheet)/0.1 elseif tail > 940 then -sheet/0.1 else 0;
  der(front) = if erosion_kg_s > 1 and front < 1000 then speed else 0;
  // Nothing holds the dust up or back: once the engines stop, the sheet leaves from the middle outwards.
  der(tail) = if erosion_kg_s < 1 and front > 1 and tail < 1000 then speed else 0;
  sheet_kg_s = max(0, sheet);
  front_m = front;
  tail_m = tail;
end PlumeGround;
