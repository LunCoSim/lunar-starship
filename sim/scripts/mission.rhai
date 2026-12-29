// The first hours of the ship on the Moon, compressed, as a list of steps: what each one waits for, what it tells the
// machines, and how long it may take. Flight, hoist motion, steering and power are in sim/models; cameras and the panel in
// show.rhai. How steps are written: LunCoSim's scripting/prelude/mission.rhai, "Timeline".
const W = "/Landing";

fn steps() {
    let W = "/Landing"; let guidance = W + "/Ship/Guidance"; let hoist = W + "/Hoist"; let ramp = W + "/Ramp/Motor"; let pilot = W + "/Pilot"; let station = W + "/Station";
    [
        // On the ground with the engines off, or standing there from the start, as in the surface scene.
        #{ name: "descent", timeout: 600.0, wait_ports: [[guidance + ".phase_out", ">", 2.5]],
           or_ports: [[guidance + ".phase_out", "<", 0.5], [guidance + ".height_m", "<", 1.0], [guidance + ".speed_mps", "<", 0.1]] },
        #{ name: "landed", wait: 9.0 },
        #{ name: "doors", set_ports: W + "/DoorSouth/Motor", ports: #{ command: 1.0 } },
        #{ set_ports: W + "/DoorNorth/Motor", ports: #{ command: 1.0 } },
        #{ wait_ports: [[W + "/DoorSouth/Motor.reached", ">", 0.5], [W + "/DoorNorth/Motor.reached", ">", 0.5]], timeout: 30.0 },
        #{ name: "gantry", set_ports: hoist + "/GantryMotor", ports: #{ command: 1.0 } },
        #{ wait_ports: [[hoist + "/GantryMotor.reached", ">", 0.5]], timeout: 40.0 },
        #{ name: "hoist", set_ports: hoist + "/HoistMotor", ports: #{ command: 1.0 } },
        #{ wait: 4.0 },
        #{ wait_ports: [[hoist + "/HoistMotor.reached", ">", 0.5], [hoist + "/HoistJoint.velocity", ">", -0.03], [hoist + "/HoistJoint.velocity", "<", 0.03]], timeout: 60.0 },
        #{ name: "ramp", set_ports: ramp, ports: #{ command: 1.0 } },
        #{ wait: 1.0 },
        #{ wait_ports: [[ramp + ".reached", ">", 0.5]], timeout: 20.0 },
        #{ name: "released", release: W + "/TieDown" },
        #{ wait: 2.0 },
        #{ name: "drive", set_ports: pilot, ports: #{ "go": 3.0 } },
        #{ wait_ports: [[pilot + ".leg_out", ">", 3.5]], timeout: 180.0 },
        #{ name: "arrived", wait: 1.5 },
        #{ wait_ports: [[pilot + ".brake", ">", 0.5]], timeout: 20.0 },
        #{ name: "pallet", set_ports: station, ports: #{ lower: 1.0 } },
        #{ wait: 2.0 },
        #{ wait_ports: [[station + ".set_down", ">", 0.5]], timeout: 40.0 },
        #{ name: "clear", release: W + "/Latch" },
        #{ set_ports: station, ports: #{ withdraw: 1.0 } },
        #{ wait_ports: [[station + ".tines_clear", ">", 0.5]], timeout: 10.0 },
        #{ set_ports: pilot, ports: #{ "go": 4.0 } },
        #{ wait_ports: [[pilot + ".leg_out", ">", 4.5]], timeout: 60.0 },
        #{ name: "array", set_ports: station, ports: #{ deploy: 1.0 } },
        #{ wait: 24.0 },
        #{ wait_ports: [[station + ".wings", ">", 0.99]], timeout: 60.0 },
        #{ name: "done", emit: "LUNAR_SITE_READY", value: true },
    ]
}
fn task(me, ctx) { seq(compile_timeline(steps())) }

fn simulation_dependencies(me, ctx) {
    let pilot = find_path(global::W + "/Pilot");
    #{ modelica_entities: [pilot], entity_reads: [pilot], entity_writes: [find_path(global::W + "/Rover")], query_reads: ["ReadPorts"], required_inputs: [] }
}
fn on_start(me, ctx) { this.driving = false; subscribe("TIMELINE_STEP"); subscribe("TIMELINE_TIMEOUT"); subscribe("TIMELINE_REJECTED"); }
fn on_event(me, evt, ctx) {
    let now = (clock_snapshot().world_sim_s * 10.0).round() / 10.0;
    switch evt.name {
        "TIMELINE_STEP" => { print("[mission] " + now + " s: " + evt.value); if evt.value == "drive" { this.driving = true; } },
        "TIMELINE_TIMEOUT" | "TIMELINE_REJECTED" => print("[mission] " + now + " s: stopped, " + evt.name + " " + evt.value),
        _ => {}
    }
}
// From the first metre on the rover follows its pilot.
fn on_tick(me, ctx) {
    if !this.driving { return; }
    let r = #{}; let record = read_ports(find_path(W + "/Pilot"), ["throttle", "steer", "brake"]); if record.ports == () { return; }
    for p in record.ports { if !(p.name in r) { r[p.name] = p.value; } }
    let reply = write_ports(find_path(W + "/Rover"), [["program_active", 1.0], ["autopilot_enable", 0.0], ["throttle", r.throttle], ["steer", r.steer], ["brake", r.brake]]);
    if reply.ok != true { print("[mission] rover rejected: " + reply); }
}
