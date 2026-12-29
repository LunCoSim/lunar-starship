// From a ship that stands on the ground to a powered site: rover unloaded, driven, pallet down, array up.
const W = "/Landing";
const END_S = 170.0;

fn simulation_dependencies(me, ctx) {
    let ids = []; for n in ["Hoist/HoistMotor", "Pilot", "Ship/Guidance", "Station"] { ids.push(find_path(W + "/" + n)); }
    #{ modelica_entities: ids, entity_reads: ids + [find_path(W + "/Rover"), find_path(W + "/Hoist/Platform"), find_path(W + "/Mast/Base"), find_path(W + "/StationHead")], entity_writes: [], query_reads: ["ReadPorts", "TerrainHeight", "QueryPhysicsState"], required_inputs: [] }
}
fn read(id, names) {
    let out = #{}; let record = read_ports(id, names);
    if record == () || record.ports == () { return out; }
    for p in record.ports { if !out.contains(p.name) { out[p.name] = p.value; } }
    out
}
fn outputs(path, names) { read(find_path(path), names) }
// Lean of a body, in degrees.
fn leaning(b) { let up = 1.0 - 2.0 * (b.quat_x * b.quat_x + b.quat_z * b.quat_z); 57.29578 * acos(if up > 1.0 { 1.0 } else { up }) }
fn on_start(me, ctx) { this.t = 0.0; this.done = false; this.fast = 0.0; this.lean = 0.0; this.down_at = (); this.up_at = (); this.over = 0.0; this.over_at = ""; this.drop = 0.0; this.sway = 0.0; this.springs = (); this.jump = 0.0; this.jump_at = ""; this.travel = 0.0; this.tied = 1.0; this.held = (); this.held_y = 0.0; this.open_at = 0.0; this.settle = 0.0; }

fn on_tick(me, ctx) {
    if this.done { return; }
    let h = outputs(W + "/Hoist/HoistMotor", ["reached"]); let p = outputs(W + "/Pilot", ["leg_out", "driven_m", "away_m"]);
    let g = outputs(W + "/Ship/Guidance", ["tilt_deg"]);
    let r = outputs(W + "/Rover", ["position_x", "position_y", "position_z", "velocity_y", "quat_x", "quat_z"]); let f = outputs(W + "/Hoist/Platform", ["position_y", "velocity_y"]);
    if h.reached == () || p.leg_out == () || r.position_x == () || f.velocity_y == () || g.tilt_deg == () { return; }
    let root = find_path(W + "/Mast/Base"); let a = #{}; let base = #{}; let head = #{}; let top = #{};
    if root != () && root > 0 {
        let of = |n| find_path(W + "/Station" + n);
        a = read(of.call(""), ["power_kw", "wings", "mast", "miss_deg", "arm_target_m", "set_down"]); base = read(root, ["position_x", "position_y", "position_z", "velocity_y", "quat_x", "quat_z"]);
        head = read(of.call("Head"), ["position_y", "quat_x", "quat_z"]);
    }
    this.t += dt();
    if this.t > 2.0 && f.velocity_y.abs() > this.fast { this.fast = f.velocity_y.abs(); }
    if g.tilt_deg > this.lean { this.lean = g.tilt_deg; }
    let roll = leaning(r); if roll > this.over { this.over = roll; this.over_at = (this.t*10.0).round()/10.0 + " s, point " + p.leg_out + ", " + (p.driven_m*10.0).round()/10.0 + " m driven"; }
    if a.arm_target_m != () && a.arm_target_m < -0.001 && base.velocity_y != () && -base.velocity_y > this.drop { this.drop = -base.velocity_y; }
    if a.set_down != () && a.set_down > 0.5 && head.quat_x != () { let l = leaning(head); if l > this.sway { this.sway = l; } }
    // A wheel's travel has to change smoothly: 1 cm in a step of 1/60 s is 0.6 m/s.
    let springs = []; let state = query("QueryPhysicsState", #{ id: find_path(W + "/Rover") });
    if state.wheel_contacts != () { for w in state.wheel_contacts { springs.push(w.suspension_compression_m); } }
    // The straps open at the end of the hoist. The springs carry the rover before it, and opening them must not be seen.
    let strapped = find_path(W + "/TieDown"); strapped = strapped != () && strapped > 0;
    if strapped && this.t > 2.0 { for q in springs { if q < this.tied { this.tied = q; } } this.held = springs; this.held_y = r.position_y - f.position_y; this.open_at = this.t; }
    if !strapped && this.held != () && this.t < this.open_at + 1.5 && this.held.len() == springs.len() {
        for i in 0..springs.len() { let d = (springs[i] - this.held[i]).abs(); if d > this.settle { this.settle = d; } }
        let d = (r.position_y - f.position_y - this.held_y).abs(); if d > this.settle { this.settle = d; } }
    if this.t > 0.5 && this.springs != () && this.springs.len() == springs.len() { for i in 0..springs.len() { let j = (springs[i] - this.springs[i]).abs(); if j > this.jump { this.jump = j; this.jump_at = (this.t*10.0).round()/10.0 + " s, wheel " + i + ", point " + p.leg_out + ", " + (p.driven_m*10.0).round()/10.0 + " m driven"; } if springs[i] > this.travel { this.travel = springs[i]; } } }
    this.springs = springs;
    if this.down_at == () && h.reached > 0.5 { this.down_at = this.t; }
    if this.up_at == () && a.wings != () && a.wings > 0.99 { this.up_at = this.t; }
    if (this.up_at == () || this.t < this.up_at + 5.0) && this.t < END_S { return; }
    this.done = true;
    if a.set_down == () || a.set_down < 0.5 { report_verdict([t_true(false, "the power station was never set down")], "SURFACE OPERATIONS", "LUNAR_OPERATIONS"); return; }
    let tall = head.position_y - base.position_y; let foot = base.position_y - terrain_height(base.position_x, base.position_z);
    let ground = terrain_height(r.position_x, r.position_z);
    print("[operations] platform down at " + this.down_at + " s, rover drove " + p.driven_m + " m, array up at " + this.up_at + " s with " + a.power_kw + " kW, platform at most "
        + this.fast + " m/s, ship lean " + this.lean + " deg, rover lean " + this.over + " deg (" + this.over_at + "), rover above ground " + (r.position_y - ground) + ", wheels travelled up to " + this.travel + " m and at most " + this.jump + " m in a step (" + this.jump_at + ")");
    print("[operations] strapped springs pressed at least " + this.tied + " m; after the straps opened at " + this.open_at + " s wheels and rover moved at most " + this.settle + " m");
    print("[operations] station came down at " + this.drop + " m/s, stands " + leaning(base) + " deg off level " + foot + " m above ground, head " + tall + " m up, leaned at most " + this.sway + " deg, cells " + a.miss_deg + " deg off the Sun");
    report_verdict([
        t_true(this.down_at != (), "the platform never reached the ground"),
        t_true(this.fast < 2.0, "the platform moved at " + this.fast + " m/s; 2 allowed"),
        t_true(p.leg_out > 4.5, "the rover only got to point " + p.leg_out),
        t_true(p.driven_m > 40.0, "the rover drove " + p.driven_m + " m; 40 wanted"),
        t_true((r.position_y - ground).abs() < 0.5, "the rover is not on the ground"),
        t_true(this.over < 20.0, "the rover leaned " + this.over + " deg; 20 allowed"),
        t_true(this.travel > 0.03, "the wheels only travelled " + this.travel + " m: the springs were not measured"),
        t_true(this.held != () && this.tied > 0.005, "a wheel of the strapped rover carried nothing: pressed " + this.tied + " m"),
        t_true(this.settle < 0.004, "wheels or rover moved " + this.settle + " m when the straps opened; 0.004 allowed"),
        t_true(this.jump < 0.02, "a wheel jumped " + this.jump + " m in one step; 0.02 allowed"),
        t_true(this.lean < 3.0, "the ship leaned " + this.lean + " deg; 3 allowed"),
        t_true(this.drop < 0.6, "the station came down at " + this.drop + " m/s; 0.6 allowed"),
        t_true(foot.abs() < 0.2, "the station stands " + foot + " m above the ground"),
        t_true(tall > 11.0, "the head is only " + tall + " m up; 11 wanted"),
        t_true(this.sway < 8.0, "the mast leaned " + this.sway + " deg; it tips over near 10"),
        t_true(a.miss_deg.abs() < 3.0, "the cells face " + a.miss_deg + " deg off the Sun"),
        t_true(a.power_kw > 10.0, "the array gives " + a.power_kw + " kW; 10 wanted")
    ], "SURFACE OPERATIONS", "LUNAR_OPERATIONS");
}
