// The gas in the nozzle, once it flows steadily, against two things it was not told: the closed formula for the thrust,
// and that the push on the walls is the momentum that leaves at the exit.
const FLOW = "/Nozzle/Flow";
const FORMULA = "/Nozzle/Formula";

fn simulation_dependencies(me, ctx) {
    let ids = [find_path(FLOW), find_path(FORMULA)];
    #{ modelica_entities: ids, entity_reads: ids, entity_writes: [], query_reads: ["ReadPorts"], required_inputs: [] }
}
fn outputs(path, names) {
    let out = #{}; let record = read_ports(find_path(path), names);
    if record == () || record.ports == () { return out; }
    for p in record.ports { if !out.contains(p.name) { out[p.name] = p.value; } }
    out
}
fn off(a, b) { let d = (a - b)/b; if d < 0.0 { -d } else { d } }
fn on_start(me, ctx) { this.done = false; }
fn on_tick(me, ctx) {
    if this.done { return; }
    let f = outputs(FLOW, ["gas_ms", "thrust_exit_n", "thrust_wall_n", "flow_kgs", "exit_mps"]); let e = outputs(FORMULA, ["raptor_full_n", "raptor_exit_mps"]);
    if f.gas_ms == () || e.raptor_full_n == () || f.gas_ms < 9.0 { return; }
    this.done = true; let ideal = e.raptor_full_n/0.97;          // LandingEngines takes 3 % off the ideal nozzle
    print("[nozzle] thrust at the exit " + f.thrust_exit_n + " N, on the walls " + f.thrust_wall_n + " N, formula " + ideal + " N; exit " + f.exit_mps + " m/s, formula " + e.raptor_exit_mps + " m/s");
    report_verdict([
        t_true(off(f.thrust_exit_n, ideal) < 0.015, "thrust is " + 100.0*off(f.thrust_exit_n, ideal) + " % off the formula; 1.5 allowed"),
        t_true(off(f.thrust_wall_n, f.thrust_exit_n) < 0.005, "walls and exit differ by " + 100.0*off(f.thrust_wall_n, f.thrust_exit_n) + " %; 0.5 allowed"),
        t_true(off(f.exit_mps, e.raptor_exit_mps) < 0.01, "exit speed is " + 100.0*off(f.exit_mps, e.raptor_exit_mps) + " % off; 1 allowed")
    ], "NOZZLE", "NOZZLE_FLOW");
}
