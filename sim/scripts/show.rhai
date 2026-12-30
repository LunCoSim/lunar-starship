// @timing presentation
// What a viewer sees of the mission: the shots, the panel, and the ropes and blankets drawn between the bodies they join.
// The mission itself is in mission.rhai; changing a shot here cannot change what happens.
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
fn clamp01(x) { if x < 0.0 { 0.0 } else if x > 1.0 { 1.0 } else { x } }
fn fixed(v, digits) {
    if v == () { return "-"; }
    let k = if digits == 0 { 1.0 } else if digits == 1 { 10.0 } else { 100.0 };
    let r = (v * k).round() / k;
    if digits == 0 { "" + r.to_int() } else { "" + r }
}

fn clock_of(s) { let c = s.to_int(); let two = |x| if x < 10 { "0" + x } else { "" + x }; two.call(c / 3600) + ":" + two.call(c / 60 % 60) + ":" + two.call(c % 60) }
fn on_start(me, ctx) {
    import "lunco://scripting/lib/shot_list.rhai" as shots;
    this.panel = true; this.pad = [param(me, "pad_x", 0.0), param(me, "pad_y", 0.0), param(me, "pad_z", 0.0)];
    this.step = "descent"; this.since = 0.0; this.landed_at = -1.0; this.lowered = false;
    this.shot = ""; this.shot_at = 0.0; this.user = ""; this.shown_at = -1.0; this.drawn_at = -1.0;
    // The teaching film (tools/explain.py) has shots of its own, from the sunlit side with room for words, and needs to know where the camera is.
    this.trace = param(me, "trace", 0.0) > 0.5;
    this.views = views(); this.cuts = cuts();
    if param(me, "explained", 0.0) > 0.5 { this.views = explained_views(); this.cuts = explained_cuts(); }
    for p in shots::problems(this.views, this.cuts) { print("[show] " + p); }
    subscribe("TIMELINE_STEP"); subscribe("runtime.ui.action");
}

fn task_text() {
    switch this.step {
        "landed" => "On the Moon: checking the ship", "doors" => "Opening the garage", "gantry" => "Running the gantry out",
        "hoist" => "Lowering the crew rover", "ramp" => "Folding the ramp down", "released" => "Tie-downs released", "drive" => "Rover drives to the power site",
        "arrived" | "pallet" | "clear" => "Setting down the power station", "array" => "Raising the solar array", "done" => "Site powered, ready for crew", _ => ""
    }
}

// ---- shots: how each is framed, and when it is on (fields: LunCoSim's scripting/lib/shot_list.rhai)
// Every camera keeps picture buffers and shadow maps of its own on the graphics card, a gigabyte at 3840 x 2160: so all shots but
// the one on the hull share a camera with a 24 mm lens. A shot laid out for another lens moves nearer or farther instead.
fn views() {
    let W = "/Landing"; let main = W + "/Rig/Main"; let ship = W + "/Ship"; let rover = W + "/Rover"; let base = W + "/Mast/Base";
    #{
        Chase: #{ camera: main, lens: 18.0, eye_on: ship, orbit: #{ radius: 104.0, angle: 1.25, turn: -0.035, height: 44.0, rise: -0.8 }, look_on: ship, look: [4.0, -6.0, 0.0] },
        // Bolted to the hull, it shakes with the engine.
        Hull: #{ camera: W + "/Rig/Hull", eye_on: ship, eye: [2.2, 24.0, 6.4], look_on: ship, look: [1.2, -40.0, 3.0], on_body: true, shake: #{ port: ship + "/Engines.raptor_level", size: 0.2 } },
        Ground: #{ camera: main, lens: 28.0, eye: [190.0, 4.0, 270.0], look_on: ship, look_share: 0.90 },
        Approach: #{ camera: main, lens: 20.0, eye: [92.0, 40.0, 128.0], look_on: ship, look: [0.0, 2.0, 0.0], look_share: 0.72 },
        Touchdown: #{ camera: main, lens: 27.0, eye: [86.0, 46.0, 118.0], eye_rate: [-0.5, -1.7, 0.0], look_on: ship, look: [0.0, 20.0, 0.0], look_share: [1.0, 0.5, 1.0], look_add: [3.0, 0.0, 0.0] },
        Hero: #{ camera: main, lens: 26.0, orbit: #{ radius: 74.0, angle: 0.95, turn: -0.045, height: 3.0, rise: 0.9 }, look: [0.0, 23.0, 0.0] },
        Garage: #{ camera: main, lens: 30.0, eye: [21.0, 41.2, 13.0], eye_rate: [-0.12, -0.1, -0.25], look: [3.6, 36.8, 0.0], look_rate: [0.12, 0.0, 0.0] },
        Hoist: #{ camera: main, eye: [30.0, 22.2, 20.0], eye_rate: [0.0, -0.75, 0.0], look: [5.5, 32.2, 0.0], look_rate: [0.0, -0.75, 0.0] },
        Unload: #{ camera: main, lens: 22.0, eye: [27.0, 1.7, 13.0], eye_rate: [0.15, 0.0, 0.0], look_on: rover, look: [0.0, 1.4, 0.0] },
        Drive: #{ camera: main, lens: 22.0, eye_on: rover, orbit: #{ radius: 12.5, angle: 2.0708, turn: 0.013, height: 2.2 }, look_on: rover, look: [0.4, 1.9, 0.0] },
        Setdown: #{ camera: main, lens: 22.0, eye_on: base, orbit: #{ radius: 8.5, angle: 2.7208, turn: -0.012, height: 1.3 }, look_on: base, look: [-0.9, 1.4, 0.3] },
        Array: #{ camera: main, lens: 26.0, eye_on: base, orbit: #{ radius: 27.0, angle: 2.5708, turn: -0.008, height: 1.8, rise: 0.05 }, look_on: base, look: [-4.5, 3.5, 1.0], look_to: [-4.5, 6.5, 1.0], look_in: 18.0 },
        Finale: #{ camera: main, lens: 20.0, orbit: #{ center: [46.0, 0.0, -8.0], radius: 50.0, out: 1.0, angle: 2.0708, turn: 0.004, height: 4.0, rise: 0.6 }, look: [20.0, 17.0, -4.0] },
    }
}
fn cuts() {
    let guidance = "/Landing/Ship/Guidance"; let burn = [guidance + ".phase_out", "<", 1.5];
    let above = |h| [guidance + ".height_m", ">", h];
    [
        #{ view: "Chase", steps: ["descent"], when: [burn, above.call(950.0)] },
        #{ view: "Hull", steps: ["descent"], when: [burn, above.call(420.0)] },
        #{ view: "Chase", steps: ["descent"], when: [burn, above.call(190.0)] },
        #{ view: "Ground", steps: ["descent"], when: [burn] },
        #{ view: "Approach", steps: ["descent"], when: [above.call(30.0)] },
        #{ view: "Touchdown", steps: ["descent"] },
        #{ view: "Touchdown", steps: ["landed"], to: 3.0 },
        #{ view: "Hero", steps: ["landed"] },
        #{ view: "Garage", steps: ["doors", "gantry"] },
        #{ view: "Hoist", steps: ["hoist"], to: 19.0 },
        #{ view: "Unload", steps: ["hoist", "ramp", "released"] },
        #{ view: "Drive", steps: ["drive"] },
        #{ view: "Setdown", steps: ["arrived", "pallet"] },
        #{ view: "Array", steps: ["clear", "array"] },
        #{ view: "Finale" },
    ]
}

// ---- the teaching film: square to the motion, so that arrows of force lie in the picture
fn explained_views() {
    let W = "/Landing"; let main = W + "/Rig/Main"; let ship = W + "/Ship"; let rover = W + "/Rover"; let base = W + "/Mast/Base";
    #{
        Side: #{ camera: main, eye_on: ship, orbit: #{ radius: 128.0, angle: 2.85, turn: 0.006, height: 9.0 }, look_on: ship, look: [33.0, 0.0, 0.0] },
        Descend: #{ camera: main, eye: [36.0, 13.0, -142.0], look_on: ship, look: [36.0, 18.0, 0.0], look_share: [0.0, 0.8, 0.0] },
        Legs: #{ camera: main, eye: [17.0, 3.6, -38.0], eye_rate: [-0.25, 0.0, 0.0], look: [6.0, 6.5, 0.0] },
        GarageSide: #{ camera: main, eye: [25.0, 41.7, -15.0], eye_rate: [0.05, 0.0, -0.12], look: [6.4, 36.4, 3.2] },
        HoistSide: #{ camera: main, eye: [30.0, 21.0, -60.0], eye_rate: [0.0, -0.2, 0.0], look: [21.0, 20.5, 0.0] },
        RampSide: #{ camera: main, eye: [17.0, 1.7, -13.0], look_on: rover, look: [3.4, 1.3, 0.0] },
        DriveSide: #{ camera: main, eye_on: rover, orbit: #{ radius: 10.0, angle: 2.75, turn: 0.012, height: 1.4 }, look_on: rover, look: [2.6, 0.9, 0.0] },
        SetdownSide: #{ camera: main, eye_on: base, orbit: #{ radius: 9.5, angle: 2.75, turn: -0.01, height: 1.2 }, look_on: base, look: [1.6, 1.2, 0.0] },
        ArraySide: #{ camera: main, eye_on: base, orbit: #{ radius: 27.0, angle: 3.40, turn: -0.004, height: 1.8 }, look_on: base, look: [6.8, 4.9, -1.8] },
        // Into the open garage, for the collision shape that is laid over the ship.
        ShipSide: #{ camera: main, orbit: #{ center: [10.9, 0.0, 13.0], radius: 92.0, angle: 2.27, turn: -0.006, height: 8.0 }, look: [10.9, 25.0, 13.0] },
        Site: #{ camera: main, orbit: #{ center: [36.0, 0.0, -4.0], radius: 106.0, angle: 2.75, turn: 0.004, height: 7.0, rise: 0.2 }, look: [38.0, 24.0, -4.0] },
    }
}
fn explained_cuts() {
    let phase = "/Landing/Ship/Guidance.phase_out";
    [
        #{ view: "Side", steps: ["descent"], when: [[phase, "<", 1.5]] }, #{ view: "Descend", steps: ["descent"] }, #{ view: "Legs", steps: ["landed"] },
        #{ view: "GarageSide", steps: ["doors", "gantry"] }, #{ view: "HoistSide", steps: ["hoist"] }, #{ view: "RampSide", steps: ["ramp", "released"] },
        #{ view: "RampSide", steps: ["drive"], to: 7.0 }, #{ view: "DriveSide", steps: ["drive"] }, #{ view: "SetdownSide", steps: ["arrived", "pallet"] },
        #{ view: "ArraySide", steps: ["clear", "array"] }, #{ view: "ShipSide", steps: ["done"], to: 8.5 }, #{ view: "Site" },
    ]
}
fn traced(v) { let out = ""; for x in v { out += " " + x; } out }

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
    let h = #{};
    h.down = ports(W + "/Hoist/HoistJoint", ["displacement"]).displacement;      // where the platform really is, from its joint
    let d = ports(W + "/Dust/Soil", ["pressure_pa", "eroded_kg", "erosion_kg_s"]);
    let r = ports(W + "/Pilot", ["speed_mps", "driven_m"]);
    let a = read(part(""), ["mast", "wings", "power_kw", "battery", "set_down"]);
    let c = ports(W + "/Rover", pose);
    if v.quat_w == () || g.phase_out == () || e.propellant_kg == () || h.down == () || d.eroded_kg == () || r.driven_m == () || c.quat_w == () { return; }

    let rover = find_path(W + "/Rover");
    // While time stands still, as when a recording waits for its terrain, nothing has moved and nothing is written.
    let moved = now != this.drawn_at; this.drawn_at = now;
    // The suspension arms point at their wheels.
    let state = if moved { query("QueryPhysicsState", #{ id: rover }) } else { #{} };
    if state.wheel_contacts != () { for w in state.wheel_contacts {
        let path = w.wheel_usd_prim_path; let n = path.sub_string(path.len() - 2); let left = n[1] == 'L';
        if this.trace { print("[wheel] " + now + " " + n + traced([w.normal_force_n, w.suspension_compression_m]) + traced(w.tire_force_n) + traced(w.ray_origin)); }
        let a = asin(w.suspension_compression_m / 0.4);
        let arm = find_path(W + "/Rover/Arm" + n); if !known(arm) { continue; }
        check("Suspension", cmd("TransformEntity", #{ entity_id: arm, translation: [if left { -0.42 } else { 0.42 }, if n[0] == 'F' { 0.40349 } else { 0.38059 }, if n[0] == 'F' { -1.0625 } else { 1.0825 }], rotation: quat_mul(about_y(if left { PI() } else { 0.0 }), [0.0, 0.0, sin(a / 2.0), cos(a / 2.0)]) }));
    } }
    // The blankets are drawn between the bodies, wherever physics has put them.
    if moved && a.wings != () { let w = part("Head/Shape/Wings"); if known(w) { check("Wings", write_ports(w, [["scale_y", 0.01 + 0.99 * a.wings]])); } }

    import "lunco://scripting/lib/shot_list.rhai" as shots;
    let name = if this.user != "" { this.user } else { shots::choose(this.cuts, this.step, now - this.since) };
    if name in this.views {
        let view = this.views[name];
        if name != this.shot { this.shot = name; this.shot_at = now; check("Camera", cmd(if is_unattended() { "SetActiveCamera" } else { "SetUserCamera" }, #{ name: if name == "Hull" { "Hull" } else { "Main" } })); }
        let f = shots::place(view, now - this.shot_at, now, this.pad, 24.0);
        if f != () {
            check("Camera", shots::aim(view.camera, f.eye, f.look, 1.3));          // lifts f.eye off the ground where it must
            if this.trace { let floor = terrain_height(f.eye[0], f.eye[2]); if floor != () && f.eye[1] < floor + 1.3 { f.eye[1] = floor + 1.3; } print("[camera] " + now + " " + name + traced(f.eye) + traced(f.look)); }
        }
    } else { this.shot = name; }
    if now < this.shown_at + 0.1 && now >= this.shown_at { return; }
    this.shown_at = now; this.show(now, g, e, h, r, a, d);
}
fn on_event(me, evt, ctx) {
    if evt.name == "TIMELINE_STEP" {
        this.step = evt.value; this.since = clock_snapshot().world_sim_s;
        if evt.value == "landed" { this.landed_at = this.since; } if evt.value == "pallet" { this.lowered = true; }
    }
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
