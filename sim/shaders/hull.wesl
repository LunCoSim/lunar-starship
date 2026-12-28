//!@capability lunco.shadow-receiver.surface.v1
//!@capability lunco.surface.v1
import bevy_pbr::render::forward_io::VertexOutput;
import lunco::shaders::lunco_noise::{hash12, vnoise2d, vnoise_gradient};
import lunco::shaders::pbr_lit::{lit_surface, surface_point};
import lunco::shaders::surface::{SurfacePoint, SurfaceSample};

//! White painted hull of steel rings, welded one on another. Geometry in metres, +Y to the nose, the axis at 0.
//! Thin steel buckles a little between its welds and over the stringers behind it: that shows in the light on it, not
//! in its outline. Below the landing engines and round the base the paint is stained. How much is chosen by eye.
//! Every line is averaged over the pixel, so that none flickers when it gets thinner than one.
//!@default base_color 0.66,0.66,0.645
//!@default ring_m     1.83
//!@default radius_m   4.5
//!@default roughness  0.42
//!@default buckle     0.032
//!@default jets       24.0
//!@default jet_y      13.4
//!@default base_y     -17.0
//!@default stain      1.0
struct Material {
    base_color: vec3<f32>,
    ring_m: f32,
    radius_m: f32,
    roughness: f32,
    buckle: f32,
    jets: f32,
    jet_y: f32,
    base_y: f32,
    stain: f32,
}
@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> mat: Material;

const TAU = 6.28318530718;

/// Share of a pixel `px` wide that a line of half width `w` covers, `off` from its middle.
fn line(off: f32, w: f32, px: f32) -> f32 {
    let s = max(px, 0.002);
    return clamp((min(off + 0.5*s, w) - max(off - 0.5*s, -w))/s, 0.0, 1.0);
}
fn surface_at(at: SurfacePoint, m: Material) -> SurfaceSample {
    let p = at.position; let px = at.footprint_m;
    let angle = atan2(p.z, p.x); let around = angle*m.radius_m;
    let up = p.y/m.ring_m; let ring = floor(up);
    let off = abs(fract(up + 0.5) - 0.5)*m.ring_m;
    // Each ring is four sheets; the upright welds of one stand off from those of the next.
    let turn = (angle/TAU + hash12(vec2<f32>(ring, 3.0)))*4.0; let sheet = floor(turn);
    let side = abs(fract(turn + 0.5) - 0.5)*TAU*m.radius_m/4.0;
    let weld = max(line(off, 0.016, px), line(side, 0.012, px));
    let tone = hash12(vec2<f32>(ring + 17.0, sheet - 4.0*floor(sheet/4.0)));
    let dirt = vnoise2d(vec2<f32>(around*1.7, p.y*0.16));
    let streak = vnoise2d(vec2<f32>(around*6.0, p.y*0.05));
    // Stains: a fan under each landing engine, and the base, which stands in the Raptors' heat.
    let fan = abs(fract(angle*m.jets/TAU + 0.5) - 0.5)*TAU*m.radius_m/m.jets; let below = m.jet_y - 0.4 - p.y;
    let scorch = exp(-pow(fan/(0.16 + 0.05*max(below, 0.0)), 2.0))*smoothstep(0.0, 0.5, below)*exp(-max(below, 0.0)/2.6)*(0.45 + 0.7*streak);
    let base = exp(-max(p.y - m.base_y - 0.3, 0.0)/1.5)*(0.5 + 0.8*streak);
    let stain = clamp(m.stain*(0.55*scorch + 0.75*base), 0.0, 0.85);
    var color = m.base_color*(0.90 + 0.13*tone)*(1.0 - 0.10*smoothstep(0.45, 0.95, dirt))*(1.0 - 0.42*weld);
    color = mix(color, vec3<f32>(0.10, 0.092, 0.085), stain);
    // Buckling: fades out where a pixel is as wide as a dent.
    let seen = 1.0 - smoothstep(0.15, 0.6, px);
    let dent = vnoise_gradient(vec3<f32>(p.x*0.9, p.y*0.75 + ring*5.0, p.z*0.9)).yzw;
    let across = vec3<f32>(-sin(angle), 0.0, cos(angle));
    let rib = sin(around*TAU/0.62)*0.35*(1.0 - smoothstep(0.04, 0.2, px));
    let bent = m.buckle*seen*(1.0 - weld)*(dent + vec3<f32>(0.0, 0.7*sin(up*TAU), 0.0) + across*rib);
    let normal = normalize(at.normal + at.rotation*bent);
    return SurfaceSample(false, color, clamp(m.roughness + 0.12*(dirt - 0.5) + 0.2*weld + 0.3*stain, 0.05, 1.0), 0.0, 0.5, normal, vec3<f32>(0.0));
}
@fragment
fn fragment(input: VertexOutput, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    return lit_surface(input, is_front, surface_at(surface_point(input), mat));
}
