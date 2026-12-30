model NozzleFlow
  "Gas starting to flow through the Raptor's chamber and bell: mass, momentum and energy balanced in 48 slices"
  // Nothing here knows a formula for thrust or where the gas reaches the speed of sound: both come out of the balances.
  // LandingEngines uses the closed formula of the same nozzle; the two agree within 1 %.
  constant Real pi = 3.14159265358979;
  parameter Integer n = 48 "Slices, a third of them ahead of the throat, finest just behind it";
  parameter Real slower = 1000 "Seconds of the simulation for one second of the gas";
  parameter Real chamber_pa = 30.0e6 "Pressure the chamber rises to (Pa)";
  parameter Real rise_s = 0.003 "How fast it does, in the gas's own time (s)";
  parameter Real chamber_k = 3600 "Temperature in the chamber (K)";
  parameter Real gamma = 1.17 "Ratio of specific heats";
  parameter Real molar = 21.5 "Molar mass (kg/kmol)";
  parameter Real throat_m = 0.234 "Throat diameter (m)";
  parameter Real area_ratio = 34.34 "Exit area over throat area";
  parameter Real chamber_long_m = 0.45 "From the injector to the throat (m)";
  parameter Real bell_long_m = 1.70 "From the throat to the exit (m)";
  parameter Real quiet_pa = 1000 "Thin gas in the bell before the start: the balances need some (Pa)";
  output Real thrust_exit_n "Momentum and pressure that leave at the exit (N)";
  output Real thrust_wall_n "Pressure on the injector and on every ring of wall, added up (N)";
  output Real flow_kgs "Mass flow at the exit (kg/s)";
  output Real chamber_bar "Pressure behind the injector (bar)";
  output Real exit_mps "Speed at the exit (m/s)";
  output Real exit_bar "Pressure left at the exit (bar)";
  output Real gas_ms "Time of the gas since the start (ms)";
  output Real x_m[n] "Middle of each slice, from the throat (m)";
  output Real speed_mps[n];
  output Real pressure_bar[n];
  output Real temperature_k[n];
  output Real mach[n];
  // The same temperatures at every second slice, one by one: a shader takes no lists (K).
  output Real glow01;
  output Real glow02;
  output Real glow03;
  output Real glow04;
  output Real glow05;
  output Real glow06;
  output Real glow07;
  output Real glow08;
  output Real glow09;
  output Real glow10;
  output Real glow11;
  output Real glow12;
  output Real glow13;
  output Real glow14;
  output Real glow15;
  output Real glow16;
  output Real glow17;
  output Real glow18;
  output Real glow19;
  output Real glow20;
  output Real glow21;
  output Real glow22;
  output Real glow23;
  output Real glow24;
protected
  parameter Real R = 8314.46/molar;
  parameter Real rt = throat_m/2;
  parameter Real s[n + 1] = {(i - 1)/n for i in 1:n + 1};
  parameter Real xf[n + 1] = {if s[i] < 0.3 then chamber_long_m*(s[i]/0.3 - 1) else bell_long_m*(0.45*(s[i] - 0.3)/0.7 + 0.55*((s[i] - 0.3)/0.7)^2) for i in 1:n + 1};
  parameter Real c[n + 1] = {min(1, max(0, -xf[i]/0.30)) for i in 1:n + 1};
  parameter Real b[n + 1] = {min(1, max(0, xf[i]/bell_long_m)) for i in 1:n + 1};
  parameter Real rf[n + 1] = {if xf[i] < 0 then rt*(1 + 0.6*c[i]^2*(3 - 2*c[i])) else rt*(1 + (sqrt(area_ratio) - 1)*(1.75*b[i] - 0.75*b[i]^2)*(1 - exp(-xf[i]/0.04))) for i in 1:n + 1};
  parameter Real A[n + 1] = {pi*rf[i]^2 for i in 1:n + 1};
  parameter Real V[n] = {(A[i] + A[i + 1])/2*(xf[i + 1] - xf[i]) for i in 1:n};
  Real rho[n](each start = quiet_pa/(R*300), each fixed = true) "Mass in a cubic metre (kg/m3)";
  Real mom[n](each start = 0, each fixed = true) "Momentum in a cubic metre (kg/m2/s)";
  Real en[n](each start = quiet_pa/(gamma - 1), each fixed = true) "Energy in a cubic metre (J/m3)";
  Real u[n], p[n];
  Real dr[n], du[n], dp[n] "Half the slope across a slice";
  Real rl[n + 1], ul[n + 1], pl[n + 1], rr[n + 1], ur[n + 1], pr[n + 1], cl[n + 1], cr[n + 1], lo[n + 1], hi[n + 1];
  Real f1[n + 1], f2[n + 1], f3[n + 1] "What crosses each cut, for each square metre";
  Real q, p0, ui, ti;
  function slope "Half the slope between neighbours; none at a peak (van Albada)"
    input Real a;
    input Real b;
    output Real y;
  algorithm
    y := max(0, a*b)*(a + b)/(a*a + b*b + 1e-30)/2;
  end slope;
equation
  gas_ms = 1000*time/slower;
  q = min(1, time/slower/rise_s);
  p0 = quiet_pa + (chamber_pa - quiet_pa)*q^2*(3 - 2*q);
  for i in 1:n loop
    x_m[i] = (xf[i] + xf[i + 1])/2;
    u[i] = mom[i]/rho[i];
    p[i] = max(1, (gamma - 1)*(en[i] - 0.5*rho[i]*u[i]^2));
    speed_mps[i] = u[i];
    pressure_bar[i] = p[i]/1e5;
    temperature_k[i] = p[i]/(rho[i]*R);
    mach[i] = u[i]/sqrt(gamma*p[i]/rho[i]);
  end for;
  dr[1] = 0; du[1] = 0; dp[1] = 0; dr[n] = 0; du[n] = 0; dp[n] = 0;
  for i in 2:n - 1 loop
    dr[i] = slope(rho[i] - rho[i - 1], rho[i + 1] - rho[i]);
    du[i] = slope(u[i] - u[i - 1], u[i + 1] - u[i]);
    dp[i] = slope(p[i] - p[i - 1], p[i + 1] - p[i]);
  end for;
  // The chamber: gas at rest at p0 speeds up without loss to the speed the first slice has.
  ui = min(max(u[1], 0), 1500);
  ti = chamber_k - (gamma - 1)/(2*gamma*R)*ui^2;
  pl[1] = p0*(ti/chamber_k)^(gamma/(gamma - 1));
  rl[1] = pl[1]/(R*ti);
  ul[1] = ui;
  rr[n + 1] = rho[n]; ur[n + 1] = u[n]; pr[n + 1] = p[n];
  for i in 1:n loop
    rl[i + 1] = rho[i] + dr[i]; ul[i + 1] = u[i] + du[i]; pl[i + 1] = p[i] + dp[i];
    rr[i] = rho[i] - dr[i]; ur[i] = u[i] - du[i]; pr[i] = p[i] - dp[i];
  end for;
  // What crosses a cut lies between the two sides, weighed by the fastest waves (Harten, Lax, van Leer 1983).
  for i in 1:n + 1 loop
    cl[i] = sqrt(gamma*pl[i]/rl[i]);
    cr[i] = sqrt(gamma*pr[i]/rr[i]);
    lo[i] = min(0, min(ul[i] - cl[i], ur[i] - cr[i]));
    hi[i] = max(0, max(ul[i] + cl[i], ur[i] + cr[i]));
    f1[i] = (hi[i]*rl[i]*ul[i] - lo[i]*rr[i]*ur[i] + lo[i]*hi[i]*(rr[i] - rl[i]))/(hi[i] - lo[i]);
    f2[i] = (hi[i]*(rl[i]*ul[i]^2 + pl[i]) - lo[i]*(rr[i]*ur[i]^2 + pr[i]) + lo[i]*hi[i]*(rr[i]*ur[i] - rl[i]*ul[i]))/(hi[i] - lo[i]);
    f3[i] = (hi[i]*ul[i]*(gamma/(gamma - 1)*pl[i] + 0.5*rl[i]*ul[i]^2) - lo[i]*ur[i]*(gamma/(gamma - 1)*pr[i] + 0.5*rr[i]*ur[i]^2)
      + lo[i]*hi[i]*(pr[i]/(gamma - 1) + 0.5*rr[i]*ur[i]^2 - pl[i]/(gamma - 1) - 0.5*rl[i]*ul[i]^2))/(hi[i] - lo[i]);
  end for;
  for i in 1:n loop
    der(rho[i]) = (f1[i]*A[i] - f1[i + 1]*A[i + 1])/V[i]/slower;
    der(mom[i]) = (f2[i]*A[i] - f2[i + 1]*A[i + 1] + p[i]*(A[i + 1] - A[i]))/V[i]/slower;
    der(en[i]) = (f3[i]*A[i] - f3[i + 1]*A[i + 1])/V[i]/slower;
  end for;
  glow01 = (temperature_k[1] + temperature_k[2])/2; glow02 = (temperature_k[3] + temperature_k[4])/2; glow03 = (temperature_k[5] + temperature_k[6])/2; glow04 = (temperature_k[7] + temperature_k[8])/2;
  glow05 = (temperature_k[9] + temperature_k[10])/2; glow06 = (temperature_k[11] + temperature_k[12])/2; glow07 = (temperature_k[13] + temperature_k[14])/2; glow08 = (temperature_k[15] + temperature_k[16])/2;
  glow09 = (temperature_k[17] + temperature_k[18])/2; glow10 = (temperature_k[19] + temperature_k[20])/2; glow11 = (temperature_k[21] + temperature_k[22])/2; glow12 = (temperature_k[23] + temperature_k[24])/2;
  glow13 = (temperature_k[25] + temperature_k[26])/2; glow14 = (temperature_k[27] + temperature_k[28])/2; glow15 = (temperature_k[29] + temperature_k[30])/2; glow16 = (temperature_k[31] + temperature_k[32])/2;
  glow17 = (temperature_k[33] + temperature_k[34])/2; glow18 = (temperature_k[35] + temperature_k[36])/2; glow19 = (temperature_k[37] + temperature_k[38])/2; glow20 = (temperature_k[39] + temperature_k[40])/2;
  glow21 = (temperature_k[41] + temperature_k[42])/2; glow22 = (temperature_k[43] + temperature_k[44])/2; glow23 = (temperature_k[45] + temperature_k[46])/2; glow24 = (temperature_k[47] + temperature_k[48])/2;
  thrust_exit_n = f2[n + 1]*A[n + 1];
  thrust_wall_n = f2[1]*A[1] + sum(p[i]*(A[i + 1] - A[i]) for i in 1:n);
  flow_kgs = f1[n + 1]*A[n + 1];
  chamber_bar = p0/1e5;
  exit_mps = u[n];
  exit_bar = p[n]/1e5;
end NozzleFlow;
