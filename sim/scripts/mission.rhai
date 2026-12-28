// @timing presentation
// Runs the first hours of the ship on the Moon, compressed: tells the garage, the rover and the solar array when to
// start, stretches ropes and solar blankets between the bodies they join, points the cameras and fills the panel. Flight, hoist motion,
// steering and power are in sim/models.
const W = "/Landing";

fn known(id) { id != () && id > 0 }
fn check(what, reply) { if reply.ok != true { print("[mission] " + what + " rejected: " + reply.to_string()); } }
fn ports(path, names) {
    let out = #{}; let id = find_path(path);
    if !known(id) { return out; }
    let record = read_ports(id, names);
    if record == () || record.ports == () { return out; }
    // A body lists the solver's value first and the attribute authored in the scene after it.
    for p in record.ports { if !out.contains(p.name) { out[p.name] = p.value; } }
    out
}
fn part(name) { find_path(W + "/Station" + name) }
fn read(id, names) {
    let out = #{}; if !known(id) { return out; } let record = read_ports(id, names); if record == () || record.ports == () { return out; }
    for p in record.ports { if !out.contains(p.name) { out[p.name] = p.value; } } out
}
fn set_ports(path, writes) { let id = find_path(path); if known(id) { check(path, write_ports(id, writes)); } }

fn about_x(a) { [sin(a / 2.0), 0.0, 0.0, cos(a / 2.0)] }
fn about_y(a) { [0.0, sin(a / 2.0), 0.0, cos(a / 2.0)] }
fn quat_mul(a, b) {
    [a[3]*b[0] + a[0]*b[3] + a[1]*b[2] - a[2]*b[1], a[3]*b[1] - a[0]*b[2] + a[1]*b[3] + a[2]*b[0],
     a[3]*b[2] + a[0]*b[1] - a[1]*b[0] + a[2]*b[3], a[3]*b[3] - a[0]*b[0] - a[1]*b[1] - a[2]*b[2]]
}
// `v` turned by the quaternion `q`.
fn turned(q, v) {
    let tx = 2.0 * (q[1]*v[2] - q[2]*v[1]); let ty = 2.0 * (q[2]*v[0] - q[0]*v[2]); let tz = 2.0 * (q[0]*v[1] - q[1]*v[0]);
    [v[0] + q[3]*tx + q[1]*tz - q[2]*ty, v[1] + q[3]*ty + q[2]*tx - q[0]*tz, v[2] + q[3]*tz + q[0]*ty - q[1]*tx]
}
fn q_of(c) { [c.quat_x, c.quat_y, c.quat_z, c.quat_w] }
fn plus(a, b) { [a[0] + b[0], a[1] + b[1], a[2] + b[2]] }
fn mix(a, b, f) { [a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f, a[2] + (b[2]-a[2])*f] }
fn clamp01(x) { if x < 0.0 { 0.0 } else if x > 1.0 { 1.0 } else { x } }
fn ease(x) { let c = clamp01(x); c * c * (3.0 - 2.0 * c) }
fn fixed(v, digits) {
    if v == () { return "-"; }
    let k = if digits == 0 { 1.0 } else if digits == 1 { 10.0 } else { 100.0 };
    let r = (v * k).round() / k;
    if digits == 0 { "" + r.to_int() } else { "" + r }
}

fn clock_of(s) { let c = s.to_int(); let two = |x| if x < 10 { "0" + x } else { "" + x }; two.call(c / 3600) + ":" + two.call(c / 60 % 60) + ":" + two.call(c % 60) }
fn on_start(me, ctx) {
    this.lowered = false; this.panel = true; this.power_at = [0.0, 0.0, 0.0];
    this.pad = [param(me, "pad_x", 0.0), param(me, "pad_y", 0.0), param(me, "pad_z", 0.0)];
    this.step = "descent"; this.since = 0.0; this.landed_at = -1.0;
    this.shot = ""; this.shot_at = 0.0; this.user = ""; this.shown_at = -1.0; this.drawn_at = -1.0;
    subscribe("runtime.ui.action");
}

fn next(name, now) { this.step = name; this.since = now; print("[mission] " + fixed(now, 1) + " s: " + name); emit("mission_step", name); }

// ---- what happens on the ground, one step after the other
fn work(now, g, h, r, a, c) {
    let waited = now - this.since;
    switch this.step {
        "descent" => if g.phase_out > 2.5 || (now > 1.0 && g.height_m < 1.0 && g.speed_mps < 0.1 && g.phase_out < 0.5) { this.landed_at = now; this.next("landed", now); },
        "landed" => if waited > 9.0 { set_ports(W + "/Hoist", [["doors_cmd", 1.0]]); this.next("doors", now); },
        "doors" => if h.south < -0.68 && h.north > 0.68 { set_ports(W + "/Hoist", [["gantry_cmd", 1.0]]); this.next("gantry", now); },
        "gantry" => if h.out > 5.5 { set_ports(W + "/Hoist", [["lower_cmd", 1.0]]); this.next("hoist", now); },
        "hoist" => if h.lowered > 0.5 && h.moving < 0.03 && waited > 4.0 { set_ports(W + "/Hoist", [["ramp_cmd", 1.0]]); this.next("ramp", now); },
        "ramp" => if waited > 5.0 {
            check("Tie-down", cmd("DetachJoint", #{ target: find_path(W + "/TieDown"), intent: "Interactive" })); this.next("released", now); },
        "released" => if waited > 2.0 { set_ports(W + "/Pilot", [["go", 3.0]]); this.next("drive", now); },
        "drive" => if r.leg_out > 3.5 { this.next("arrived", now); },
        "arrived" => if waited > 1.5 && r.brake > 0.5 {
            this.lowered = true; set_ports(W + "/Station", [["lower", 1.0]]); this.next("pallet", now); },
        "pallet" => if a.set_down != () && a.set_down > 0.5 && waited > 2.0 {
            check("Latch", cmd("DetachJoint", #{ target: find_path(W + "/Latch"), intent: "Interactive" })); set_ports(W + "/Pilot", [["go", 4.0]]); this.next("clear", now); },
        "clear" => if r.leg_out > 4.5 { check("Station", write_ports(part(""), [["deploy", 1.0]])); this.next("array", now); },
        "array" => if a.wings != () && a.wings > 0.99 && waited > 24.0 { this.next("done", now); },
        _ => {}
    }
}

fn task_text() {
    switch this.step {
        "landed" => "On the Moon: checking the ship", "doors" => "Opening the garage", "gantry" => "Running the gantry out",
        "hoist" => "Lowering the crew rover", "ramp" => "Folding the ramp down", "released" => "Tie-downs released", "drive" => "Rover drives to the power site",
        "arrived" | "pallet" | "clear" => "Setting down the power station", "array" => "Raising the solar array", "done" => "Site powered, ready for crew", _ => ""
    }
}

// ---- cameras: which one, where it stands and what it looks at
fn pick(now, g) {
    if this.user != "" { return this.user; }
    let waited = now - this.since;
    switch this.step {
        "descent" => if g.phase_out < 1.5 { if g.height_m > 950.0 { "Chase" } else if g.height_m > 420.0 { "Hull" } else if g.height_m > 190.0 { "Chase" } else { "Ground" } }
            else if g.height_m > 30.0 { "Approach" } else { "Touchdown" },
        "landed" => if waited < 3.0 { "Touchdown" } else { "Hero" },
        "doors" | "gantry" => "Garage",
        "hoist" | "ramp" | "released" => if waited < 13.0 && this.step == "hoist" { "Hoist" } else { "Unload" },
        "drive" => "Drive", "arrived" | "pallet" => "Setdown",
        "clear" | "array" => "Array",
        _ => "Finale"
    }
}
fn frame(name, t, s, q, rover, power) {
    let p = this.pad; let at = |x, y, z| [p[0] + x, p[1] + y, p[2] + z];
    switch name {
        "Chase" => { let a = 1.25 - 0.035 * t; [plus(s, [104.0 * sin(a), 44.0 - 0.8 * t, 104.0 * cos(a)]), plus(s, [4.0, -6.0, 0.0])] },
        "Hull" => [plus(s, turned(q, [2.2, 24.0, 6.4])), plus(s, turned(q, [1.2, -40.0, 3.0]))],
        "Ground" => [at.call(190.0, 4.0, 270.0), mix(at.call(0.0, 0.0, 0.0), s, 0.90)],
        "Approach" => [at.call(92.0, 40.0, 128.0), mix(at.call(0.0, 2.0, 0.0), s, 0.72)],
        "Touchdown" => [at.call(86.0 - 0.5 * t, 46.0 - 1.7 * t, 118.0), [s[0] + 3.0, p[1] + 20.0 + 0.5 * (s[1] - p[1] - 20.0), s[2]]],
        "Hero" => { let a = 0.95 - 0.045 * t; [at.call(74.0 * sin(a), 3.0 + 0.9 * t, 74.0 * cos(a)), at.call(0.0, 23.0, 0.0)] },
        "Garage" => [at.call(21.0 - 0.12 * t, 33.0 - 0.1 * t, 13.0 - 0.25 * t), at.call(3.6 + 0.12 * t, 28.6, 0.0)],
        "Hoist" => [at.call(30.0, 14.0 - 0.6 * t, 20.0), at.call(5.5, 24.0 - 0.75 * t, 0.0)],
        "Unload" => [at.call(27.0 + 0.15 * t, 1.7, 13.0), plus(rover, [0.0, 1.4, 0.0])],
        "Drive" => { let a = -0.5 - 0.013 * t; [plus(rover, [12.5 * cos(a), 2.2, 12.5 * sin(a)]), plus(rover, [0.4, 1.9, 0.0])] },
        "Setdown" => { let a = -1.15 + 0.012 * t; [plus(power, [8.5 * cos(a), 1.3, 8.5 * sin(a)]), plus(power, [-0.9, 1.4, 0.3])] },
        "Array" => { let a = -1.0 + 0.008 * t; [plus(power, [27.0 * cos(a), 1.8 + 0.05 * t, 27.0 * sin(a)]), plus(power, [-4.5, 3.5 + 3.0 * ease(t / 18.0), 1.0])] },
        _ => { let a = -0.50 - 0.004 * t; let far = 50.0 + 1.0 * t; [at.call(46.0 + far * cos(a), 4.0 + 0.6 * t, far * sin(a) - 8.0), at.call(20.0, 17.0, -4.0)] }
    }
}
fn aim(name, eye, look) {
    let id = find_path(W + "/Rig/" + name); if !known(id) { return; }
    // Keep the camera out of the ground.
    let floor = terrain_height(eye[0], eye[2]); if floor != () && eye[1] < floor + 1.3 { eye[1] = floor + 1.3; }
    let dx = look[0] - eye[0]; let dy = look[1] - eye[1]; let dz = look[2] - eye[2];
    check("Camera", cmd("TransformEntity", #{ entity_id: id, translation: eye, rotation: quat_mul(about_y(atan(-dx, -dz)), about_x(atan(dy, sqrt(dx*dx + dz*dz)))) }));
}

fn show(now, g, e, h, r, a, d) {
    let ground = this.landed_at >= 0.0;
    let phase = if ground { this.task_text() } else if g.phase_out < 0.5 { "Falling towards the pole" } else if g.phase_out < 1.5 { "Braking burn" } else { "Landing engines" };
    let clock = if ground { "T+" + clock_of(now - this.landed_at) } else { clock_of(now) };
    let engines = if e.raptor_level > 0.02 { "Raptor " + fixed(e.raptor_level * 100.0, 0) + " %" } else if e.landing_level > 0.02 { "Ring " + fixed(e.landing_level * 100.0, 0) + " %" } else { "off" };
    if !this.panel { return; }                       // a run without a window has no panel
    let put = cmd("SetRuntimeUiValues", #{ namespace: "lunar", values: #{
        phase: #{ Text: phase }, clock: #{ Text: clock },
        height: #{ Text: if g.height_m >= 1000.0 { fixed(g.height_m / 1000.0, 2) + " KM" } else { fixed(if g.height_m < 0.0 { 0.0 } else { g.height_m }, if g.height_m > 100.0 { 0 } else { 1 }) + " M" } }, speed: #{ Text: fixed(if ground { 0.0 } else { g.speed_mps * 3.6 }, 0) + " KM/H" }, descent: #{ Text: fixed(if ground { 0.0 } else { g.descent_mps }, 1) + " m/s" },
        across: #{ Text: fixed(g.miss_m, if g.miss_m > 100.0 { 0 } else { 1 }) + " m" }, tilt: #{ Text: fixed(g.tilt_deg, 1) + " deg" },
        engines: #{ Text: engines }, propellant: #{ Text: fixed(e.propellant_kg / 1000.0, 1) + " t" },
        platform: #{ Text: fixed(27.0 + h.down, 1) + " m" }, rover: #{ Text: if r.driven_m < 0.01 { "aboard" } else { fixed(r.speed_mps.abs() * 3.6, 1) + " km/h, " + fixed(r.driven_m, 0) + " m" } },
        pressure: #{ Text: fixed(d.pressure_pa, 0) + " Pa" }, soil: #{ Text: fixed(d.eroded_kg / 1000.0, 0) + " t" },
        power: #{ Text: if !this.lowered { "stowed" } else { fixed(a.power_kw, 1) + " kW" } }, battery: #{ Text: if !this.lowered { "stowed" } else { fixed(a.battery * 100.0, 1) + " %" } } } });
    if put.ok != true { check("Panel", put); if put.error.contains("not found") { this.panel = false; } }
}

fn on_tick(me, ctx) {
    let now = clock_snapshot().world_sim_s;
    let pose = ["position_x", "position_y", "position_z", "quat_x", "quat_y", "quat_z", "quat_w"];
    let v = ports(W + "/Ship", pose);
    let g = ports(W + "/Ship/Guidance", ["phase_out", "height_m", "speed_mps", "descent_mps", "miss_m", "tilt_deg"]);
    let e = ports(W + "/Ship/Engines", ["raptor_level", "landing_level", "propellant_kg"]);
    let h = ports(W + "/Hoist", ["lowered"]);
    // Where doors, gantry and platform really are, from their joints.
    h.south = ports(W + "/DoorSouthJoint", ["angle"]).angle; h.north = ports(W + "/DoorNorthJoint", ["angle"]).angle;
    h.out = ports(W + "/GantryJoint", ["displacement"]).displacement; let hang = ports(W + "/HoistJoint", ["displacement", "velocity"]); h.down = hang.displacement; h.moving = if hang.velocity == () { 0.0 } else { hang.velocity.abs() };
    let d = ports(W + "/Ground", ["pressure_pa", "eroded_kg", "erosion_kg_s"]);
    let r = ports(W + "/Pilot", ["throttle", "steer", "brake", "leg_out", "speed_mps", "driven_m"]);
    let a = read(part(""), ["mast", "wings", "power_kw", "battery", "set_down"]);
    let c = ports(W + "/Rover", pose);
    if v.quat_w == () || g.phase_out == () || e.propellant_kg == () || h.lowered == () || h.south == () || h.north == () || h.out == () || h.down == () || d.eroded_kg == () || r.leg_out == () || c.quat_w == () { return; }
    let s = [v.position_x, v.position_y, v.position_z]; let q = [v.quat_x, v.quat_y, v.quat_z, v.quat_w];
    this.work(now, g, h, r, a, c);

    // The rover follows its pilot.
    let rover = find_path(W + "/Rover");
    if this.step == "drive" || this.step == "clear" || this.step == "array" || this.step == "done" || this.step == "arrived" || this.step == "pallet" {
        check("Rover", cmd("SetPorts", #{ target: rover, writes: [["program_active", 1.0], ["autopilot_enable", 0.0], ["throttle", r.throttle], ["steer", r.steer], ["brake", r.brake]] }));
    }
    // While time stands still, as when a recording waits for its terrain, nothing has moved and nothing is written.
    let moved = now != this.drawn_at; this.drawn_at = now;
    // The suspension arms point at their wheels.
    let state = if moved { query("QueryPhysicsState", #{ id: rover }) } else { #{} };
    if state.wheel_contacts != () { for w in state.wheel_contacts {
        let path = w.wheel_usd_prim_path; let n = path.sub_string(path.len() - 2); let left = n[1] == 'L';
        let a = asin(w.suspension_compression_m / 0.4);
        let arm = find_path(W + "/Rover/Arm" + n); if !known(arm) { continue; }
        check("Suspension", cmd("TransformEntity", #{ entity_id: arm, translation: [if left { -0.42 } else { 0.42 }, if n[0] == 'F' { 0.40349 } else { 0.38059 }, if n[0] == 'F' { -1.0625 } else { 1.0825 }], rotation: quat_mul(about_y(if left { PI() } else { 0.0 }), [0.0, 0.0, sin(a / 2.0), cos(a / 2.0)]) }));
    } }
    // Ropes and blankets are drawn between the bodies, wherever physics has put them.
    if moved { for i in 0..4 { set_ports(W + "/Platform/Ropes/Rope" + i, [["scale_y", 3.2 - h.down]]); } }
    let b = read(part("Base"), ["position_x", "position_y", "position_z"]); if b.position_z != () { this.power_at = [b.position_x, b.position_y, b.position_z]; }
    if moved && a.wings != () { let w = part("Head/Shape/Wings"); if known(w) { check("Wings", write_ports(w, [["scale_y", 0.01 + 0.99 * a.wings]])); } }

    let name = this.pick(now, g);
    if name != this.shot { this.shot = name; this.shot_at = now; if name != "Free" { check("Camera", cmd(if is_unattended() { "SetActiveCamera" } else { "SetUserCamera" }, #{ name: camera_of(name) })); } }
    if name != "Free" { let f = this.frame(name, now - this.shot_at, s, q, [c.position_x, c.position_y, c.position_z], this.power_at);
        if name in LENS { let k = 24.0 / LENS[name]; f[0] = [f[1][0] + k * (f[0][0] - f[1][0]), f[0][1], f[1][2] + k * (f[0][2] - f[1][2])]; }
        if name == "Hull" {                      // bolted to the hull, it shakes with the engine
            let push = 0.2 * e.raptor_level; let j = |a, b| push * (0.45 * sin(71.0 * now + a) + 0.35 * sin(47.3 * now + b) + 0.3 * sin(29.1 * now + a + b));
            f[1] = plus(f[1], [j.call(0.0, 1.3), 0.0, j.call(2.1, 4.4)]); f[0] = plus(f[0], [0.03 * j.call(1.0, 0.2), 0.03 * j.call(3.0, 2.0), 0.0]);
        } aim(camera_of(name), f[0], f[1]); }
    if now < this.shown_at + 0.1 && now >= this.shown_at { return; }
    this.shown_at = now; this.show(now, g, e, h, r, a, d);
}
// Every camera keeps picture buffers and shadow maps of its own on the graphics card, a gigabyte at 3840 x 2160: so all shots but
// the one on the hull share a camera with a 24 mm lens. A shot laid out for another lens moves nearer or farther instead.
const LENS = #{ Chase: 18.0, Ground: 28.0, Approach: 20.0, Touchdown: 27.0, Hero: 26.0, Garage: 30.0, Hoist: 24.0, Unload: 22.0, Drive: 22.0, Setdown: 22.0, Array: 26.0, Finale: 20.0 };
fn camera_of(name) { if name == "Hull" { "Hull" } else { "Main" } }

fn on_event(me, evt, ctx) {
    if evt.name != "runtime.ui.action" { return; }
    switch evt.value.action {
        "lunar.restart" => check("Restart", cmd("RestartScene", #{ reset_document: false })),
        "lunar.film" => this.user = "", "lunar.hull" => this.user = "Hull", "lunar.ground" => this.user = "Ground", "lunar.hero" => this.user = "Hero", "lunar.rover" => this.user = "Drive",
        "lunar.free" => { this.user = "Free"; this.shot = "Free"; check("Camera", cmd("ObserveAvatar", #{})); check("Camera", cmd("FollowTarget", #{ target: find_path(if this.landed_at >= 0.0 { W + "/Rover" } else { W + "/Ship" }) })); },
        "lunar.descent" => this.open("sim/scenes/landing.usda"), "lunar.surface" => this.open("sim/scenes/surface.usda"),
        _ => {}
    }
}
fn open(path) { check("Scene", cmd("OpenTwinScene", #{ twin_id: query("ReadActiveTwinContract", #{}).twin_id, relative_path: path })); }
