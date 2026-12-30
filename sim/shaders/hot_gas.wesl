//!@capability lunco.shadow-receiver.surface.v1
//!@capability lunco.surface.v1
import bevy_pbr::render::forward_io::VertexOutput;
import lunco::shaders::pbr_lit::{lit_surface, surface_point};
import lunco::shaders::surface::{SurfacePoint, SurfaceSample};

//! The inside of an engine cut open: each place glows with the temperature NozzleFlow.mo has for the gas there.
//! Colour and brightness follow the temperature between `cold_k` and `hot_k` on a scale chosen for the eye, not a camera's.
//! Geometry: the throat at Y = 0, the exit at Y = -`bell_m`, the injector at `chamber_m`. glow01 is at the injector, glow24 at the exit.
//!@default chamber_m 0.45
//!@default bell_m    1.70
//!@default cold_k    1300.0
//!@default hot_k     3600.0
//!@default luminance 9000.0
//!@default glow01 300.0
//!@default glow02 300.0
//!@default glow03 300.0
//!@default glow04 300.0
//!@default glow05 300.0
//!@default glow06 300.0
//!@default glow07 300.0
//!@default glow08 300.0
//!@default glow09 300.0
//!@default glow10 300.0
//!@default glow11 300.0
//!@default glow12 300.0
//!@default glow13 300.0
//!@default glow14 300.0
//!@default glow15 300.0
//!@default glow16 300.0
//!@default glow17 300.0
//!@default glow18 300.0
//!@default glow19 300.0
//!@default glow20 300.0
//!@default glow21 300.0
//!@default glow22 300.0
//!@default glow23 300.0
//!@default glow24 300.0
struct Material {
    chamber_m: f32,
    bell_m: f32,
    cold_k: f32,
    hot_k: f32,
    luminance: f32,
    glow01: f32,
    glow02: f32,
    glow03: f32,
    glow04: f32,
    glow05: f32,
    glow06: f32,
    glow07: f32,
    glow08: f32,
    glow09: f32,
    glow10: f32,
    glow11: f32,
    glow12: f32,
    glow13: f32,
    glow14: f32,
    glow15: f32,
    glow16: f32,
    glow17: f32,
    glow18: f32,
    glow19: f32,
    glow20: f32,
    glow21: f32,
    glow22: f32,
    glow23: f32,
    glow24: f32,
}
@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> mat: Material;

fn station(m: Material, k: i32) -> f32 {
    switch clamp(k, 1, 24) {
        case 1: { return m.glow01; }
        case 2: { return m.glow02; }
        case 3: { return m.glow03; }
        case 4: { return m.glow04; }
        case 5: { return m.glow05; }
        case 6: { return m.glow06; }
        case 7: { return m.glow07; }
        case 8: { return m.glow08; }
        case 9: { return m.glow09; }
        case 10: { return m.glow10; }
        case 11: { return m.glow11; }
        case 12: { return m.glow12; }
        case 13: { return m.glow13; }
        case 14: { return m.glow14; }
        case 15: { return m.glow15; }
        case 16: { return m.glow16; }
        case 17: { return m.glow17; }
        case 18: { return m.glow18; }
        case 19: { return m.glow19; }
        case 20: { return m.glow20; }
        case 21: { return m.glow21; }
        case 22: { return m.glow22; }
        case 23: { return m.glow23; }
        case 24: { return m.glow24; }
        default: { return 300.0; }
    }
}
/// Temperature at `x` metres behind the throat, between the two nearest stations.
fn temperature(m: Material, x: f32) -> f32 {
    var s = 0.3*(1.0 + x/m.chamber_m);
    if x > 0.0 { s = 0.3 + 0.7*(sqrt(0.2025 + 2.2*x/m.bell_m) - 0.45)/1.1; }
    let at = s*24.0 + 0.5; let k = i32(floor(at));
    return mix(station(m, k), station(m, k + 1), fract(at));
}
fn surface_at(at: SurfacePoint, m: Material) -> SurfaceSample {
    let t = temperature(m, -at.position.y*at.scale.y);
    let q = clamp((t - m.cold_k)/(m.hot_k - m.cold_k), 0.0, 1.0);
    let color = vec3<f32>(smoothstep(0.0, 0.40, q), 0.62*smoothstep(0.10, 1.0, q), 0.36*smoothstep(0.50, 1.05, q));
    return SurfaceSample(false, vec3<f32>(0.012, 0.011, 0.010), 0.8, 0.0, 0.2, at.normal, color*m.luminance*(0.10 + 0.90*q));
}
@fragment
fn fragment(input: VertexOutput, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    return lit_surface(input, is_front, surface_at(surface_point(input), mat));
}
