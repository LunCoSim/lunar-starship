// The descent, from free fall to standing on the ground for 14 s. One script serves the landing as planned, the one
// that has to move 40 m sideways, and the one with weak landing engines, which must be found to land hard.
const SHIP = "/Landing/Ship";
const END_S = 90.0;

fn simulation_dependencies(me, ctx) {
    let ids = [find_path(SHIP + "/Guidance"), find_path(SHIP + "/Engines")];
    #{ modelica_entities: ids, entity_reads: ids + [find_path(SHIP)], entity_writes: [], query_reads: ["ReadPorts"], required_inputs: [] }
}
fn outputs(path, names) {
    let out = #{}; let record = read_ports(find_path(path), names);
    if record == () || record.ports == () { return out; }
    for p in record.ports { if !out.contains(p.name) { out[p.name] = p.value; } }
    out
}
fn on_start(me, ctx) { this.t = 0.0; this.down = (); this.done = false; this.load = 0.0; this.miss = (); this.lean = 0.0; this.speed = 0.0; this.drift = 0.0; }

fn on_tick(me, ctx) {
    if this.done { return; }
    let g = outputs(SHIP + "/Guidance", ["phase_out", "height_m", "miss_m", "tilt_deg", "touch_speed_mps", "descent_mps"]);
    let e = outputs(SHIP + "/Engines", ["propellant_kg", "gravity_free_g", "landing_level"]);
    let v = outputs(SHIP, ["velocity_x", "velocity_y", "velocity_z"]);
    if g.phase_out == () || e.propellant_kg == () || v.velocity_x == () { return; }
    this.t += dt();
    if e.gravity_free_g > this.load { this.load = e.gravity_free_g; }
    if g.height_m < 1.0 && g.descent_mps > this.speed { this.speed = g.descent_mps; }
    if g.phase_out > 2.5 && this.down == () { this.down = this.t; this.miss = g.miss_m; this.drift = sqrt(v.velocity_x * v.velocity_x + v.velocity_z * v.velocity_z); }
    if this.down != () && this.t > this.down + 1.0 && g.tilt_deg > this.lean { this.lean = g.tilt_deg; }
    if (this.down == () || this.t < this.down + 14.0) && this.t < END_S { return; }
    this.done = true;
    let still = sqrt(v.velocity_x * v.velocity_x + v.velocity_y * v.velocity_y + v.velocity_z * v.velocity_z);
    print("[landing] engines off at " + this.down + " s, " + this.miss + " m from the point, down " + this.speed + " m/s, across " + this.drift + " m/s, lean " + this.lean
        + " deg, moved to " + g.miss_m + " m, " + e.propellant_kg + " kg left, now moving at " + still + " m/s, peak " + this.load + " g");
    // The scene says when a hard landing is what must be found.
    if param(me, "expect_hard", 0.0) > 0.5 {
        report_verdict([t_true(this.speed > 2.0, "weak engines landed at " + this.speed + " m/s: a hard landing was expected")], "HARD LANDING", "LUNAR_LANDING");
        return;
    }
    report_verdict([
        t_true(this.down != (), "the engines never stopped on the ground"),
        t_true(this.speed < 1.0, "came down at " + this.speed + " m/s; 1 allowed"),
        t_true(this.drift < 0.3, "moved sideways at " + this.drift + " m/s; 0.3 allowed"),
        t_true(this.miss != () && this.miss < 2.0, "landed " + this.miss + " m from the point; 2 allowed"),
        t_true(this.lean < 3.0, "leaned " + this.lean + " deg; 3 allowed"),
        t_true(still < 0.05, "still moving at " + still + " m/s"),
        t_true(e.propellant_kg > 5000.0, "only " + e.propellant_kg + " kg of landing propellant left; 5000 wanted"),
        t_true(this.load < 1.0, "peak load " + this.load + " g; 1 allowed")
    ], "LUNAR LANDING", "LUNAR_LANDING");
}
