#!/usr/bin/env python3
"""Generate the twin's USD layers and save them through LunCoSim's document API.

    tools/build_scenes.py --api 4100 [--only ship,landing]    write layers with a running LunCoSim
    tools/build_scenes.py --print landing                      show one layer's source

tools/build.sh starts LunCoSim and runs this. Metres, kilograms, seconds; X east, Y up, Z south.
"""
import argparse, json, math, re, struct, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from usd import ROOT, Mesh, Sim, indent, layer, num, prim, vec, xform   # noqa: E402
from models import (ARM_IN, B, DECK, FOOT0, HALF, HEAD0, HOME, JET_R, JET_Y, JETS, LEG_AT, lerp, LINTEL, leg_gap, LEG_STROKE, ogive, PLAT, R, RAMP_KG, RAMP_L, RAMP_X, ROPE, RCS, ship_solids, strut, foot, nozzle, SOCKET, STAGES, STAGE_H, STAGE_UP, STAND,   # noqa: E402
    STATION_AT, TOP, WHEEL, WING, WING_L, door, fork, gantry, mats, platform, pol, rad, ramp, rover_arm, rover_body, rover_struts, rover_wheel, ship, ship_cruise, ship_cut, ship_stowed, station, tube)

# ---------------------------------------------------------------- the site
LAT, LON, HEIGHT = -84.72672255, 29.14428685, 5187.322     # centre and datum of the NOBILE03 map
SPAN, MOON_R = 8192.0, 1737400.0
PAD = (540.0, -490.0)                # flattest sunlit ground of the map: docs/MODEL.md, "The place"
EPOCH = 2462072.500800723            # 28 October 2028 00:00 UTC: Sun 5.9 deg high, azimuth 33 deg (luncosim sun)
SUN_AZ = 33.202
G = 1.623
SEED = 29                             # of the small craters LunCoSim adds: one that leaves the landing point and the rover's way level

class Ground:
    """Heights of the map as LunCoSim draws them: Catmull-Rom between samples, bent onto the Moon."""
    def __init__(self):
        path = ROOT / ".cache/terrain/site/materials/textures/heightmap.tif"
        if not path.exists(): sys.exit("The ground is missing. Fetch it first: luncosim datasets fetch --twin .")
        raw = path.read_bytes()
        at = struct.unpack("<I", raw[4:8])[0]; tags = {}
        for i in range(struct.unpack("<H", raw[at:at+2])[0]):
            tag, kind, count, v = struct.unpack("<HHI4s", raw[at+2+12*i:at+14+12*i])
            if kind not in (3, 4): continue
            size, code = {3: (2, "H"), 4: (4, "I")}[kind]
            data = v[:size*count] if size*count <= 4 else raw[struct.unpack("<I", v)[0]:][:size*count]
            tags[tag] = struct.unpack(f"<{count}{code}", data)
        self.n = tags[256][0]; assert tags[258][0] == 64, "64-bit heights expected"
        self.h = struct.unpack(f"<{self.n*self.n}d", b"".join(raw[a:a+b] for a, b in zip(tags[273], tags[279])))
        n = self.n; ring = sorted(v for i in range(n) for v in (self.h[i], self.h[(n-1)*n+i], self.h[i*n], self.h[i*n+n-1]))
        self.r = MOON_R - HEIGHT*0 + ring[len(ring)//2]
    def __call__(self, x, z):
        s = SPAN/(self.n-1); i, j = (x+SPAN/2)/s, (z+SPAN/2)/s; i0, j0 = int(i), int(j); fx, fz = i-i0, j-j0
        def c(a, b, c, d, f): return 0.5*(2*b + (c-a)*f + (2*a-5*b+4*c-d)*f*f + (3*b-a-3*c+d)*f**3)
        at = lambda a, b: self.h[min(max(b, 0), self.n-1)*self.n + min(max(a, 0), self.n-1)]
        y = c(*(c(*(at(i0+a, j0+b) for a in (-1, 0, 1, 2)), fx) for b in (-1, 0, 1, 2)), fz)
        return y + math.sqrt(self.r**2 - x*x - z*z) - self.r

# ---------------------------------------------------------------- the power station
STAGE_KG, HEAD_KG, FOOT_KG, BASE_KG = [22, 18, 15, 12], 80, 12, 331
STATION_KG = sum(STAGE_KG) + HEAD_KG + FOOT_KG + BASE_KG
def station_bodies(W, spot, r, v, grip, skip):
    """The station: LunCoSim's telescopic mast with the station's case as its base, and on top the head with the wings, on joints of
    their own. `spot` gives a place on the station in the scene."""
    B = W + "/Station"; C = f"{W}/Station.outputs:"; b = mast = ""
    size = {"Base": (BASE_KG, (1.5, 0.75, 0.9), 0.62), "Head": (HEAD_KG, (2*HALF, 0.2, 0.2), 0), "Foot": (FOOT_KG, (2*HALF, 0.1, 0.1), 0)} | {f"Stage{i+2}": (m, (0.35, STAGE_H, 0.35), STAGE_H/2) for i, m in enumerate(STAGE_KG)}
    for n, (m, (x, y, z), com) in size.items():
        feet = "".join(box(f"Skid{i}", (q, 0.03, 0), (0.18, 0.06, 1.1), grip) for i, q in enumerate((-0.62, 0.62))) if n == "Base" else ""
        make = body if n in ("Head", "Foot") else of_part
        made = make(n if make is of_part else f"Station{n}", "station", f"Station/{n}Place/{n}", spot(STATION_AT[n]), r, v, m, (m*(y*y+z*z)/12, m*(x*x+z*z)/12, m*(x*x+y*y)/12), sensed() + skip("Ship", "Hoist/Gantry") if n == "Base" else "", (0, com, 0), ["PhysicsFilteredPairsAPI"] if n == "Base" else (), feet)
        if make is of_part: mast += made
        else: b += made
    def slide(name, a, c, at, low, high, target, k, d, f):
        return prim("PhysicsPrismaticJoint", name, f'rel physics:body0 = <{B}{a}>\nrel physics:body1 = <{B}{c}>\nuniform token physics:axis = "Y"\npoint3f physics:localPos0 = {vec((0, at, 0))}\npoint3f physics:localPos1 = (0, 0, 0)\nfloat physics:lowerLimit = {low}\nfloat physics:upperLimit = {high}\n'
            f"float drive:linear:physics:targetPosition = 0\nfloat drive:linear:physics:stiffness = {num(k)}\nfloat drive:linear:physics:damping = {num(d)}\nfloat drive:linear:physics:maxForce = {num(f)}\ndouble inputs:displacement\ndouble inputs:displacement.connect = <{C}{target}>\ncustom double outputs:displacement = 0\n", ["PhysicsDriveAPI:linear"])
    for i in range(1, STAGES): mast += over(f"Slide{i}", f"point3f physics:localPos0 = {vec((0, SOCKET if i == 1 else 0, 0))}\nfloat physics:upperLimit = {STAGE_UP + 0.05}\n")
    # All stages move at once, the first at the motor's speed, the last at four times that: so much the top counts for.
    top = HEAD_KG + FOOT_KG; moved = sum(m*(i+1) for i, m in enumerate(STAGE_KG)) + 4*top
    b += part("Mast", "telescopic_mast", mast + over("Motor", f"double inputs:command.connect = <{C}raise>\n" + "".join(f"custom double parameters:{k} = {float(v)!r}\n" for k, v in
        dict(travel=STAGE_UP, speed=0.2, accel=0.1, rated=700, weight=(sum(STAGE_KG) + top)*G, friction=30, inertia=moved).items())))
    b += slide("StationUnroll", "Head", "Foot", FOOT0, -WING_L - 0.1, 0.05, "foot_target_m", 2000, 400, 300)
    b += prim("PhysicsRevoluteJoint", "StationTurn", f'rel physics:body0 = <{W}/Mast/Stage{STAGES}>\nrel physics:body1 = <{B}Head>\nuniform token physics:axis = "Y"\npoint3f physics:localPos0 = {vec((0, HEAD0-SOCKET, 0))}\npoint3f physics:localPos1 = (0, 0, 0)\n'
        f"float drive:angular:physics:targetPosition = 0\nfloat drive:angular:physics:stiffness = 400\nfloat drive:angular:physics:damping = 400\nfloat drive:angular:physics:maxForce = 400\ndouble inputs:angle\ndouble inputs:angle.connect = <{C}head_target_rad>\ncustom double outputs:angle = 0\n", ["PhysicsDriveAPI:angular"])
    wires = {n: f"{W}/Mast/Base.outputs:{n}" for n in BODY[6:]} | {f"rise{i}_m": f"{W}/Mast/Slide{i}.outputs:displacement" for i in range(1, 5)} | {"mast_up": f"{W}/Mast/Motor.outputs:reached"} | {"foot_m": f"{B}Unroll.outputs:displacement", "head_rad": f"{B}Turn.outputs:angle", "arm_m": f"{W}/Arm.outputs:displacement"}
    return b + program("Station", "PowerMast", dict(sun_azimuth_deg=SUN_AZ, stage_m=STAGE_UP, length_m=WING_L, area_m2=2*WING*WING_L), {"lower": 0, "withdraw": 0, "deploy": 0}, wires)

# ---------------------------------------------------------------- the scene
def outputs(model): return re.findall(r"^  output Real (\w+)\b(?!\[)", (ROOT/f"sim/models/{model}.mo").read_text(), re.M)
# LunCoSim's guidance from the braking burn to engine cutoff, and what it gives.
ACOUSTICS = "lunco://models/LunCo/Acoustics/"
GUIDANCE = "lunco://models/LunCo/GNC/GatedLandingGuidance.mo"
GUIDANCE_OUT = """phase_out trim_rad thrust_cmd_n torque_x_cmd torque_y_cmd torque_z_cmd height_m
    speed_mps descent_mps miss_m tilt_deg touch_speed_mps touch_time_s""".split()
def program(name, model, parameters=None, inputs=None, wires=None, out=None):
    """A model of this twin by its name, or one of LunCoSim's by its address with the outputs it has."""
    b = f'uniform token info:implementationSource = "sourceAsset"\nuniform asset info:sourceAsset = @{model if out else f"../models/{model}.mo"}@\n'
    for k, v in (parameters or {}).items(): b += f"custom double parameters:{k} = {float(v)!r}\n"
    for k, v in (inputs or {}).items(): b += f"double inputs:{k} = {num(v)}\n"
    for k, v in (wires or {}).items(): b += f"double inputs:{k}.connect = <{v}>\n"
    return prim("Scope", name, b + "".join(f"double outputs:{k}\n" for k in out or outputs(model)), ["LunCoProgramAPI"])
def script(name, file, extra=""):
    return prim("Scope", name, f'uniform token info:implementationSource = "sourceAsset"\nuniform asset info:sourceAsset = @{file}@\nuniform bool lunco:program:realtimeSafe = false\n' + extra, ["LunCoProgramAPI"])
def volume(name, part, radius, low, high, wires, at=None, light="", turn=None, inside="", **inputs):
    """LunCoSim's exhaust or dust for a vacuum, by reference: its size, its shader's numbers and what drives it."""
    values = "".join(f"float inputs:{k} = {num(v)}\n" for k, v in inputs.items()); h = high - low
    wired = "".join(f"double inputs:{k}.connect = <{v}>\n" for k, v in wires.items())
    bound = over("Bounds", f"double radius = {num(radius)}\ndouble height = {num(h)}\nfloat3[] extent = [{vec((-radius, -h/2, -radius))}, {vec((radius, h/2, radius))}]\n" + xform((0, (low+high)/2, 0)) + wired)
    return prim("Xform", name, xform(at or (0, 0, 0), turn) + inside + over("Looks", over("Gas", over("Shader", values))) + bound + light, refs=f"@lunco://components/{part}.usda@")
EXHAUST, DUST = "propulsion/vacuum_exhaust", "environment/vacuum_dust"
LAMP_REACH = 3000
def lamp(name, color, radius, at, wire=None, intensity=0):
    # In a recording LunCoSim loses, for single pictures, every lamp whose reach does not include the camera: the lamp blinks.
    # (Its light grid takes the depth of the farthest lamp from the picture before, and finds 0 there after a frame that drew nothing.)
    # So every lamp reaches farther than any camera stands. Its light still falls off with the square of the distance.
    b = f"color3f inputs:color = {vec(color)}\nfloat inputs:intensity = {num(intensity)}\nfloat inputs:radius = {num(radius)}\nbool inputs:shadow:enable = false\nfloat lunco:light:range = {num(LAMP_REACH)}\n"
    if wire: b += f"double inputs:light_intensity = 0\ndouble inputs:light_intensity.connect = <{wire}>\n"
    return prim("SphereLight", name, b + xform(at), ["ShadowAPI", "LunCoLightAPI"])
def camera(name, focal, at, look, near=0.2):
    return prim("Camera", name, f"float focalLength = {num(focal)}\nfloat2 clippingRange = ({near}, 4000000)\ndouble3 lunco:cameraLookAt = {vec(look)}\n" + xform(at), ["LunCoCameraAPI"])

BODY = ["position_x", "position_y", "position_z", "velocity_x", "velocity_y", "velocity_z", "quat_w", "quat_x", "quat_y", "quat_z"]
RATES = {f"rate_{a}": f"angvel_{a}" for a in "xyz"}
def sensed(rates=False): return "".join(f"custom double outputs:{n} = {'1.0' if n == 'quat_w' else '0.0'}\n" for n in BODY + (list(RATES.values()) if rates else []))
def box(name, at, size, extra="", turn=None):
    return prim("Cube", name, 'double size = 1.0\ntoken visibility = "invisible"\nbool physics:collisionEnabled = true\n' + extra + xform(at, turn, size), ["PhysicsCollisionAPI", "MaterialBindingAPI"])
def body(name, asset, prim_name, t, r, v, mass, inertia, more="", com=(0, 0, 0), api=(), solid=""):
    b = f"float physics:mass = {num(mass)}\nfloat3 physics:diagonalInertia = {vec(inertia)}\nquatf physics:principalAxes = (1, 0, 0, 0)\npoint3f physics:centerOfMass = {vec(com)}\nvector3f physics:velocity = {vec(v)}\n" + xform(t, r)
    return prim("Xform", name, b + more + prim("Xform", "Shape", "", refs=f"@../components/{asset}.usda@</{prim_name}>") + solid, ["PhysicsRigidBodyAPI", "PhysicsMassAPI", *api])

# ---- mechanisms of LunCoSim's library (components/mechanisms): bodies, joints, motors and brakes come from there; the twin sets size, load and speed
over = lambda name, inside, api=(), refs=None: prim("", name, inside, api, refs, over=True)
def part(name, file, inside, **variants):
    choice = "".join(f'    string {k} = "{v}"\n' for k, v in {"shape": "none", **variants}.items())
    return prim("Xform", name, xform((0, 0, 0)) + inside, refs=f"@lunco://components/mechanisms/{file}.usda@", meta=["variants = {\n" + choice + "}"])
def of_part(*a, **k): return re.sub(r'^def Xform "', 'over "', body(*a, **k), count=1)          # a body of the part, with the twin's place, mass and shape
def motor(name, **numbers): return over(name, "".join(f"custom double parameters:{k} = {float(v)!r}\n" for k, v in numbers.items()))
def brake(how, k, c, f): return f"float drive:{how}:physics:stiffness = {num(k)}\nfloat drive:{how}:physics:damping = {num(c)}\nfloat drive:{how}:physics:maxForce = {num(f)}\n"

def hull_contact():
    """The ship's collision shape: LunCoSim makes a convex hull of each piece's points and a capsule of each strut."""
    hulls, bars = ship_solids(); b = ""; hidden = 'token visibility = "invisible"\nbool physics:collisionEnabled = true\n'
    for name, pts, _ in hulls:       # the surface only names the points; the solver takes their convex hull
        n = len(pts); b += prim("Mesh", name, 'uniform token purpose = "proxy"\nuniform token subdivisionScheme = "none"\nuniform token physics:approximation = "convexHull"\n' + hidden
            + "point3f[] points = [" + ", ".join(vec([round(c, 4) for c in q]) for q in pts) + "]\n" + f"int[] faceVertexCounts = [{', '.join(['3']*(n-2))}]\nint[] faceVertexIndices = [{', '.join(f'{k}, {k+1}, {k+2}' for k in range(n-2))}]\n", ["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI"])
    for name, p, q, r in bars:
        d = [q[i]-p[i] for i in range(3)]; long = math.hypot(*d); d = [c/long for c in d]; k = [d[2], 0.0, -d[0]]; w = 1 + d[1]; m = math.sqrt(w*w + k[0]**2 + k[2]**2) or 1      # turns +Y into d
        b += prim("Capsule", name, f'uniform token axis = "Y"\ndouble radius = {num(r)}\ndouble height = {num(round(long, 4))}\n' + hidden + f"double3 xformOp:translate = {vec([round((p[i]+q[i])/2, 4) for i in range(3)])}\nquatd xformOp:orient = ({w/m:.6f}, {k[0]/m:.6f}, 0, {k[2]/m:.6f})\n" + 'uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:orient"]\n', ["PhysicsCollisionAPI"])
    return prim("Scope", "HullContact", b)

TILT, PLAN = 41.3, dict(coast=3.5, burn=30.0, vx=62.0, vy=-104.1, gate=60.0, gate_speed=9.0)
RAPTOR_Y = B - 0.5
# A leg: 1 MN/m over 0.8 m of travel. The four take up a touchdown at 3 m/s, the speed Apollo's legs were made for (docs/MODEL.md, "Legs").
FOOT_LEG_KG, LEG_SPRING, LEG_DAMPER = 1500, 1.0e6, 3.0e5
TRIM = math.atan(1.05/17.2)         # the Raptor stands 1.05 m beside the axis and pushes through the centre of mass
def spin(v, a):      # about Z
    c, s = math.cos(rad(a)), math.sin(rad(a)); return (c*v[0]-s*v[1], s*v[0]+c*v[1], v[2])
def yaw(v, a):
    c, s = math.cos(rad(a)), math.sin(rad(a)); return (c*v[0]+s*v[2], v[1], -s*v[0]+c*v[2])

def nod(v, a):
    c, s = math.cos(rad(a)), math.sin(rad(a)); return (v[0], c*v[1]-s*v[2], s*v[1]+c*v[2])

def rover_looks(V):
    """The rover's own shapes in place of those that came with its running gear, and springs for the load it carries."""
    off = lambda name: prim("", name, "", over=True, meta=["active = false"]); seen = 'uniform token purpose = "render"\nuniform token renderVisibility = "visible"\n'; ref = lambda n: f"@../components/rover_{n}.usda@</Rover{n.capitalize()}>"
    b = off("Geometry") + prim("Xform", "Body", seen, ["VisibilityAPI"], ref("body")); parts, inboard = rover_struts()
    for n, (x, y, z) in WHEEL.items():
        s = 1 if x > 0 else -1; turn = (0, 0 if s > 0 else 180, 0); P = f"{V}/Wheel_{n}"
        b += prim("Xform", f"Arm{n}", seen + xform((s*ARM_IN, y, z), turn), ["VisibilityAPI"], ref("arm"))
        w = SPRING[n[0]] + prim("", "Render", "".join(off(q) for q in ("Copper", "Metal", "TyreRound")) + prim("Xform", "Airless", xform((0, 0, 0), turn), refs=ref("wheel")), over=True)
        for role, k in parts.items():        # the engine moves these with the wheel: the piston up and down, the spring between it and the frame
            name = role.capitalize(); at = (0, 0, 0) if role == "piston" else (s*inboard, 0.17 if role == "spring" else 0, 0)
            w += prim("Xform", name, f'uniform token lunco:suspensionVisual:role = "{role}"\n' + xform(at, turn) + k.model(f"{P}/{name}", shape_only=True), ["LunCoSuspensionVisualAPI"])
        b += prim("", f"Wheel_{n}", w, over=True)
    return b
LASHED, LEAN = 0.027, -1.1          # the tied rover stands as it does on its own springs, height (m) and lean to the nose (deg): let go, it stays put
# The front springs are stiffer: they carry the power station, and the loaded rover stands level.
ROVER_KG, FORK_KG = 950, 30
SPRING = {n: f"float physxVehicleSuspension:springStrength = {k}\nfloat physxVehicleSuspension:springDamperRate = {c}\n" for n, k, c in (("F", 26000, 3600), ("R", 15000, 2400))}

# The rover's way from the ship's axis (east, south): off the platform, and round to the place of the power station; from there it backs away.
CARRY = (0.0, 0.62, -2.25)           # the folded station on the rover's front arm
ROUTE = [(29.0, -1.8), (37.0, -6.6), (46.0, -7.6)]       # between the craterlets of this SEED, to a level place
def landing(start="descent"):
    W = "/Landing"; ground = Ground(); px, pz = PAD; gy = ground(px, pz); down = start == "ground"
    fall = PLAN["coast"]; tilt = 0 if down else TILT
    y0 = gy + STAND + (0.05 if down else PLAN["gate"] + (-PLAN["vy"] + G*fall + PLAN["gate_speed"])/2*PLAN["burn"] - PLAN["vy"]*fall + G*fall*fall/2)
    x0 = px - (0 if down else PLAN["vx"]*PLAN["burn"]/3 + PLAN["vx"]*fall); origin = (x0, y0, pz); vel = (0, 0, 0) if down else (PLAN["vx"], PLAN["vy"], 0)
    place = lambda p: tuple(origin[i] + spin(p, tilt)[i] for i in range(3)); own = spin(vel, -tilt)
    head = (f"int lunco:anchor:body = 301\ndouble lunco:anchor:lat = {LAT!r}\ndouble lunco:anchor:lon = {LON!r}\ndouble lunco:anchor:height = {HEIGHT!r}\ndouble lunco:time:epochJd = {EPOCH!r}\n"
            f"custom double3 starship:pad = {vec((px, gy, pz))}\n")
    b = head + prim("DistantLight", "Sun", "float inputs:shadow:distance = 900\nfloat lunco:shadow:firstCascadeFarBound = 45\n", refs="@lunco://lighting/sun.usda@</Sun>")
    b += prim("", "SolarSystem", "", refs="@lunco://celestial/solar_system.usda@</SolarSystem>")
    b += prim("LunCoEnvironment", "Environment", "float lunco:env:exposureEv100 = 13.9\n" + prim("DomeLight", "ShadowFill", "float inputs:intensity = 900.0\ncolor3f inputs:color = (0.72, 0.82, 1.0)\nbool lunco:dome:skybox = false\n", ["LunCoDomeAPI"]))
    # The ground: LROC heights every 4 m and LROC's own picture of it at 0.9 m, and boulders.
    b += prim("Scope", "GroundLooks", prim("Material", "Regolith", f"token outputs:surface.connect = <{W}/GroundLooks/Regolith/Shader.outputs:surface>\n" + prim("Shader", "Shader",
        'uniform token info:implementationSource = "sourceAsset"\nuniform asset info:wesl:sourceAsset = @lunco://shaders/terrain_layered.wesl@\nasset info:wesl:vertexAsset = @lunco://shaders/terrain_geomorph.wesl@\n'
        "color3f inputs:albedo = (0.13, 0.127, 0.122)\ncustom asset inputs:albedo_map = @terrain/site/materials/textures/albedo.png@\ncustom float inputs:weight_albedo = 1.0\ncustom float inputs:micro_albedo = 0.2\ncustom float inputs:macro_clump_scale = 4.0\ncustom float inputs:macro_bump = 0.015\ncustom float inputs:micro_bump = 0.0015\ncustom float inputs:regolith_detail_strength = 0.3\ntoken outputs:surface\n")))
    b += prim("Xform", "Terrain", f'string lunco:assetMode = "layered"\nint lunco:anchor:body = 301\ndouble lunco:anchor:lat = {LAT!r}\ndouble lunco:anchor:lon = {LON!r}\ndouble lunco:anchor:height = {HEIGHT!r}\nbool lunco:terrain:horizonShadows = true\nrel material:binding = <{W}/GroundLooks/Regolith>\n'
        + prim("Xform", "Ground", 'uniform token lunco:layer = "dem"\nasset lunco:layer:demSource = @terrain/site@\nfloat lunco:layer:windowM = 8192.0\nint lunco:layer:targetRes = 2049\nbool lunco:layer:lodViz = true\nbool lunco:layer:colliderRing = true\nint lunco:layer:colliderDepth = 11\nint lunco:layer:colliderResolution = 65\nasset lunco:layer:regionalDemSource = @terrain/region@\ndouble lunco:layer:regionalBlendM = 500.0\ndouble lunco:layer:regionalHeightOffsetM = 0.25\nuniform token lunco:layer:localFrame = "MOON_ME"\n', ["LunCoTerrainLayerAPI"])
        + prim("Xform", "Craterlets", 'uniform token lunco:layer = "overzoom"\nfloat lunco:layer:amplitude = 0.02\nfloat lunco:layer:reliefScale = 14.0\nfloat lunco:layer:maxFeature = 3.0\nfloat lunco:layer:minFeature = 0.5\nfloat lunco:layer:density = 0\nint lunco:layer:seed = %d\n' % SEED, ["LunCoTerrainLayerAPI"])
        # Small craters and hummocks, for the picture and the wheels alike; none too large where the ship stands and the rover drives.
        + prim("Xform", "FineCraters", f'uniform token lunco:layer = "fine_craters"\nfloat lunco:layer:density = 0.62\nfloat lunco:layer:maxFeature = 14.0\nfloat lunco:layer:minFeature = 0.05\nfloat lunco:layer:outsideMaxFeature = 150.0\nfloat lunco:layer:depthRatio = 0.38\nfloat lunco:layer:depthRatioOld = 0.07\nfloat lunco:layer:amplitude = 0.05\nfloat lunco:layer:reliefScale = 2.0\nint64 lunco:layer:seed = {SEED}\n'
            f'double2 lunco:layer:clearFrom = ({px}, {pz})\ndouble2 lunco:layer:clearTo = ({px}, {pz})\nfloat lunco:layer:clearRadius = 11.0\nfloat lunco:layer:clearMaxFeature = 0.35\n'
            f'double2 lunco:layer:clear2From = ({px+12}, {pz})\ndouble2 lunco:layer:clear2To = ({px+ROUTE[-1][0]}, {pz+ROUTE[-1][1]})\nfloat lunco:layer:clear2Radius = 2.5\nfloat lunco:layer:clear2MaxFeature = 0.45\n', ["LunCoTerrainLayerAPI"])
        + prim("Xform", "Rocks", 'uniform token lunco:layer = "rocks"\nfloat lunco:layer:density = 14.0\nfloat lunco:layer:sizeMode = 0.45\nfloat lunco:layer:regionM = 300.0\nint lunco:layer:seed = 777\n', ["LunCoTerrainLayerAPI"]),
        ["LunCoTerrainAPI", "MaterialBindingAPI", "LunCoSoilAPI"], refs="@lunco://components/terrain/soils/lunar_regolith.usda@")
    b += prim("Scope", "PhysicsMaterials", prim("Material", "Pads", "float physics:dynamicFriction = 0.8\nfloat physics:staticFriction = 0.9\nfloat physics:restitution = 0.0\n", ["PhysicsMaterialAPI"]))
    grip = f"rel material:binding:physics = <{W}/PhysicsMaterials/Pads>\n"
    # ---- the ship
    S = W + "/Ship"; g, e = f"{S}/Guidance.outputs:", f"{S}/Engines.outputs:"
    more = sensed(True) + "".join(f"custom double inputs:{k}_{a}.connect = <{e}{k}_{a}>\n" for k in ("force", "torque") for a in "xyz")
    more += f"custom double inputs:mass.connect = <{e}body_kg>\n" + "".join(f"custom double inputs:inertia_{a}.connect = <{e}inertia_{n}_kgm2>\n" for a, n in (("xx", "long"), ("yy", "roll"), ("zz", "long")))
    solid = hull_contact()
    pose = {n: f"{S}.outputs:{n}" for n in BODY}; quat = {n: pose[n] for n in BODY[6:]}
    solid += program("Guidance", GUIDANCE, dict(aim_x_start=-0.66, pad_x_m=px, pad_y_m=gy, pad_z_m=pz, stand_m=STAND, ignition_s=1e9 if down else fall, burn_s=PLAN["burn"], gate_height_m=PLAN["gate"], gate_speed_mps=PLAN["gate_speed"], gravity=G, trim_full_rad=TRIM), None,
        pose | {k: f"{S}.outputs:{v}" for k, v in RATES.items()} | {k: e+k for k in ("mass_kg", "inertia_long_kgm2", "inertia_roll_kgm2")}, GUIDANCE_OUT)
    solid += program("Engines", "LandingEngines", None, None, quat | {"phase": g+"phase_out", "trim_rad": g+"trim_rad"} | {k: g+k for k in ("thrust_cmd_n", "torque_x_cmd", "torque_y_cmd", "torque_z_cmd")})
    # Attitude thrusters: a puff for each, blowing outwards; two pairs blow along the hull and roll the ship.
    # The torque is the largest that LandingEngines.mo takes; the pairs for roll give 360 kN.m; the rings stand 34.65 m apart.
    solid += program("Thrusters", "lunco://models/LunCo/Actuation/AttitudeThrusters.mo", dict(tilt_nm=1.5e6, roll_nm=3.6e5, arm_m=34.65) | {f"{n}{i+1}": a for n, (_, at) in zip("ul", RCS) for i, a in enumerate(at)}, None, quat | {k: e+k for k in ("torque_x", "torque_y", "torque_z")},
        [f"{n}{i}" for n in ("up", "low") for i in range(1, 5)] + ["roll_plus", "roll_minus", "thruster_n"])
    t = f"{S}/Thrusters.outputs:"; puff = dict(bound_m=5, length_m=16, nozzle_m=0.17, luminance_cd_m2=600000, core_m=1.6, steps=32)
    for n, (y, at) in zip(("up", "low"), RCS):
        for i, a in enumerate(at): solid += volume(f"Puff_{n}{i+1}", EXHAUST, 5, -16, 0, {"level": f"{t}{n}{i+1}"}, pol(ogive(y)+0.18, a, y), turn=(-90, 90-a, 0), spread=3.0, **puff)
    y, at = RCS[0]
    for a in (at[1], at[3]):
        for s, n in ((1, "plus"), (-1, "minus")): solid += volume(f"Puff_{n}{a}", EXHAUST, 5, -16, 0, {"level": f"{t}roll_{n}"}, tuple(p + 0.33*s*q for p, q in zip(pol(ogive(y)+0.12, a, y), pol(1, a+90))), turn=(-90, 90-(a+90*s), 0), spread=3.0, **puff)
    solid += volume("RaptorPlume", EXHAUST, 45, -80, 0, {"level": e+"raptor_level", "spread": e+"raptor_spread"}, (0, RAPTOR_Y, 1.05), lamp("Light", (0.75, 0.82, 1.0), 1.2, (0, -4, 0), e+"raptor_light"), turn=(-math.degrees(TRIM), 0, 0),
        bound_m=45, length_m=80, nozzle_m=0.65, luminance_cd_m2=500000, core_m=6, steps=72)
    solid += volume("LandingPlumes", EXHAUST, 34, -36, 0, {"level": e+"landing_level", "spread": e+"ring_spread", "ground_m": f"{W}/Dust/Soil.outputs:ring_height_m"}, (0, JET_Y-0.55, 0), lamp("Light", (0.8, 0.85, 1.0), 2.0, (0, -12, 0), e+"landing_light"),
        bound_m=34, length_m=36, count=JETS, ring_m=JET_R, cant=0.24, nozzle_m=0.31, luminance_cd_m2=700000, core_m=3.2, steps=72)
    solid += lamp("GarageLight", (1.0, 0.86, 0.68), 0.3, (0.5, LINTEL-0.5, 0), None, 700000)
    m0 = 287000 - 4*FOOT_LEG_KG; b += body("Ship", "ship", "Ship", origin, (0, 0, tilt), own, m0, (m0*196, m0*10.24, m0*196), more, solid=solid)
    drive = lambda k, c, f, how="linear": f"float drive:{how}:physics:targetPosition = 0\nfloat drive:{how}:physics:stiffness = {num(k)}\nfloat drive:{how}:physics:damping = {num(c)}\nfloat drive:{how}:physics:maxForce = {num(f)}\n"
    # ---- the legs: each piston with its foot is a body of its own and slides along the strut on a spring and a damper. A foot stands on four
    # small blocks at its corners: over fine ground a flat plate touches a thousand triangles at once, which slows the simulation six times and
    # holds no better. A bump between the blocks may reach into the foot, as into loose soil.
    for i, a in enumerate(LEG_AT):
        hip, knee, end = strut(a); d = [end[q]-hip[q] for q in range(3)]; long = math.hypot(*d); d = [q/long for q in d]; w = 1 + d[1]; q = (w, d[2], 0.0, -d[0]); n = math.hypot(*q); along = vec([round(c/n, 7) for c in q])       # turns +Y into the strut's way down
        solid = "".join(box(f"Pad{c}", (end[0]+0.7*dx, -STAND+0.2, end[2]+0.7*dz), (0.2, 0.4, 0.2), grip) for c, (dx, dz) in zip("abcd", ((-1, -1), (1, -1), (1, 1), (-1, 1))))
        b += prim("Xform", f"Foot{i}", f"float physics:mass = {num(FOOT_LEG_KG)}\nfloat3 physics:diagonalInertia = (1800, 900, 1800)\nquatf physics:principalAxes = (1, 0, 0, 0)\npoint3f physics:centerOfMass = {vec([round(c, 4) for c in lerp(knee, end, 0.8)])}\nvector3f physics:velocity = {vec(own)}\n" + f"rel physics:filteredPairs = [<{S}>]\n" + xform(origin, (0, 0, tilt))
            + prim("Xform", "Shape", xform((0, 0, 0), (0, -a, 0)), refs="@../components/foot.usda@</Foot>") + solid, ["PhysicsRigidBodyAPI", "PhysicsMassAPI", "PhysicsFilteredPairsAPI"])
        at = vec([round(c, 4) for c in knee])
        b += prim("PhysicsPrismaticJoint", f"Leg{i}", f'rel physics:body0 = <{S}>\nrel physics:body1 = <{W}/Foot{i}>\nuniform token physics:axis = "Y"\npoint3f physics:localPos0 = {at}\npoint3f physics:localPos1 = {at}\nquatf physics:localRot0 = {along}\nquatf physics:localRot1 = {along}\nfloat physics:lowerLimit = {-LEG_STROKE}\nfloat physics:upperLimit = 0\n'
            + 'uniform token drive:linear:physics:type = "force"\n' + drive(LEG_SPRING, LEG_DAMPER, 1.5e6) + "custom double outputs:displacement = 0\n", ["PhysicsDriveAPI:linear"])
    # ---- garage gear: the gantry slides out along the ship's X, the platform hangs from it and slides along Y
    assert leg_gap(5.6) > 0.5, f"the cargo platform passes the legs by only {leg_gap(5.6):.2f} m"
    skip = lambda *who: "rel physics:filteredPairs = [" + ", ".join(f"<{W}/{w}>" for w in who) + "]\n"; H = W + "/Hoist"
    for n, sg in (("South", -1), ("North", 1)):      # door leaves: 250 kg each, turning round the ship's axis on a motor
        b += part(f"Door{n}", "sliding_door", of_part("Leaf", f"door_{n.lower()}", f"Door{n}", origin, (0, 0, tilt), own, 250, (530, 190, 630), com=pol(4.5, -sg*19.5, (DECK+LINTEL)/2))
            + over("Joint", f"rel physics:body0 = <{S}>\npoint3f physics:localPos0 = {vec((0, (DECK+LINTEL)/2, 0))}\npoint3f physics:localPos1 = {vec((0, (DECK+LINTEL)/2, 0))}\n" + brake("angular", 2e6, 4e5, 1e5))
            + motor("Motor", travel=sg*0.7, speed=0.17, accel=0.12, rated=2300, friction=450, inertia=5300), track="curved")
    ropes = ""
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):       # drawn 1 m long; the part's rope length stretches them
        m = Mesh(); tube(m, (0, 0, 0), (0, 1, 0), ROPE, 10)
        ropes += prim("Xform", f"Rope{i}", f"double inputs:scale_y\ndouble inputs:scale_y.connect = <{H}/Ropes.outputs:length>\n" + xform((x*(PLAT[0]/2-0.1), 1.1, z*(PLAT[1]/2-0.02)), None, (1, 3.2, 1)) + m.usd("Line", f"{H}/Platform/Ropes/Looks/Warm", True))
    ropes = prim("Xform", "Ropes", mats(H + "/Platform/Ropes", "Warm") + ropes)
    load = 1400 + RAMP_KG + ROVER_KG + FORK_KG + STATION_KG                 # what hangs on the winch
    b += part("Hoist", "cargo_hoist", of_part("Gantry", "gantry", "Gantry", place((HOME, 0, 0)), (0, 0, tilt), own, 1500, (3000, 9000, 9000), com=(-2, LINTEL-0.5, 0))
        + of_part("Platform", "platform", "Platform", place((HOME, DECK+0.22, 0)), (0, 0, tilt), own, 1400, (2300, 4400, 2300), skip("Ship", "Hoist/Gantry"), solid=box("Deck", ((RAMP_X-PLAT[0]/2)/2, -0.1, 0), (PLAT[0]/2+RAMP_X, 0.2, PLAT[1]), grip) + ropes)
        + over("GantryJoint", f"rel physics:body0 = <{S}>\npoint3f physics:localPos0 = {vec((HOME, LINTEL-0.5, 0))}\npoint3f physics:localPos1 = {vec((0, LINTEL-0.5, 0))}\nfloat physics:upperLimit = 6.2\n" + brake("linear", 4e5, 6e4, 4e5))
        + over("HoistJoint", f"point3f physics:localPos0 = {vec((0, DECK+0.22, 0))}\nfloat physics:lowerLimit = {num(-(DECK + STAND + 1))}\n" + brake("linear", 4e5, 6e4, 4e5))
        + motor("GantryMotor", travel=5.6, speed=0.8, accel=0.4, rated=5000, friction=450, inertia=1500+load)
        # The travel goes 20 cm further than the ground: there the winch goes slack.
        + motor("HoistMotor", travel=-(DECK + STAND - 0.32 + 0.2), speed=1.4, accel=0.5, rated=10500, weight=load*G, friction=300, inertia=load, lands_from=0.97) + motor("Ropes", rest_m=3.2))
    # The ramp stands upright at the platform's front edge until its motor folds it down. The deck reaches to the hinge and
    # the ramp starts there, so the wheels find no gap; its last 40 cm thin out, so they find no step on the ground.
    plate = RAMP_L - 0.4; m = RAMP_KG
    b += part("Ramp", "folding_ramp", of_part("Plate", "ramp", "Ramp", place((HOME+RAMP_X, DECK+0.22, 0)), (0, 0, tilt), own, m, (m*(RAMP_L**2+2.8**2)/12, m*2.8**2/12, m*RAMP_L**2/12), skip("Ship", "Hoist/Gantry", "Hoist/Platform"), com=(0.02, RAMP_L/2, 0), api=["PhysicsFilteredPairsAPI"],
            solid=box("Contact", (0.02, plate/2, 0), (0.04, plate, 2.8), grip) + box("Toe", (0.02, plate+0.2, 0), (0.008, 0.402, 2.8), grip, (0, 0, -math.degrees(math.atan(0.03/0.4)))))
        + over("Hinge", f"rel physics:body1 = <{H}/Platform>\npoint3f physics:localPos1 = {vec((RAMP_X, 0, 0))}\n" + brake("angular", 2e4, 5e3, 700))
        + motor("Motor", travel=1.85, speed=0.5, accel=0.25, rated=600, weight=m*G*RAMP_L/2, friction=10, inertia=m*RAMP_L**2/3, lands_from=0.6))
    # ---- cargo: the crew rover, nose to the door, with the power station folded up in front
    ry = -90.0; rel = (HOME-0.63, DECK+0.22+LASHED, 0); rover_v = yaw(own, -ry); V = W + "/Rover"
    rover_pose = {n: f"{V}.outputs:{n}" for n in ["position_x", "position_z", "velocity_x", "velocity_z"] + BODY[6:]}
    b += prim("Xform", "Rover", f"vector3f physics:velocity = {vec(rover_v)}\nquatf physics:principalAxes = (1, 0, 0, 0)\n" + sensed() + skip("Ship", "Hoist/Gantry") + xform(place(rel), (LEAN, ry, tilt))
        + rover_looks(V)
        + lamp("Head", (1.0, 0.93, 0.8), 0.15, (0, 0.9, -2.3), None, 260000), ["PhysicsFilteredPairsAPI"], refs="@../components/crew_rover.usda@</LtvPegasus>")
    b += program("Pilot", "RoverPilot", {f"{a}{i+1}": p for i, q in enumerate(ROUTE) for a, p in (("x", px+q[0]), ("z", pz+q[1]))}, {"go": 0}, rover_pose)
    h, l = rad(ry/2), rad(LEAN/2); tied = (math.cos(h)*math.cos(l), math.cos(h)*math.sin(l), math.sin(h)*math.cos(l), -math.sin(h)*math.sin(l))
    # The straps fasten two machines together without making them one: excludeFromArticulation says so. So the rover stands on the deck on
    # loaded springs all the way down, and nothing changes at its wheels when mission.rhai opens the straps.
    b += prim("PhysicsFixedJoint", "TieDown", f"uniform bool physics:excludeFromArticulation = true\nrel physics:body0 = <{V}>\nrel physics:body1 = <{H}/Platform>\npoint3f physics:localPos0 = (0, 0, 0)\npoint3f physics:localPos1 = {vec((-0.63, LASHED, 0))}\nquatf physics:localRot0 = (1, 0, 0, 0)\nquatf physics:localRot1 = {vec(tied)}\n")
    # The power station rides folded on the rover's nose, held by the motor of the lowering arm until the rover lets go of it.
    spot = lambda y: place([rel[i] + yaw(nod((CARRY[0], CARRY[1] + y, CARRY[2]), LEAN), ry)[i] for i in range(3)])
    b += station_bodies(W, spot, (LEAN, ry, tilt), rover_v, grip, skip)
    b += prim("Xform", "Fork", f"vector3f physics:velocity = {vec(rover_v)}\nfloat physics:mass = 30\npoint3f physics:centerOfMass = (0, 0.35, 0.3)\nfloat3 physics:diagonalInertia = (4, 5, 4)\nquatf physics:principalAxes = (1, 0, 0, 0)\n" + xform(spot(0), (LEAN, ry, tilt)), ["PhysicsRigidBodyAPI", "PhysicsMassAPI"], refs="@../components/fork.usda@</Fork>")
    b += prim("PhysicsFixedJoint", "Latch", f"rel physics:body0 = <{W}/Fork>\nrel physics:body1 = <{W}/Mast/Base>\npoint3f physics:localPos0 = (0, 0, 0)\npoint3f physics:localPos1 = (0, 0, 0)\nquatf physics:localRot0 = (1, 0, 0, 0)\nquatf physics:localRot1 = (1, 0, 0, 0)\n")
    b += prim("PhysicsPrismaticJoint", "Arm", f'rel physics:body0 = <{V}>\nrel physics:body1 = <{W}/Fork>\nuniform token physics:axis = "Y"\npoint3f physics:localPos0 = {vec(CARRY)}\npoint3f physics:localPos1 = (0, 0, 0)\nfloat physics:lowerLimit = -1.1\nfloat physics:upperLimit = 0.2\n'
        + drive(3e4, 2000, 8000) + f"double inputs:displacement\ndouble inputs:displacement.connect = <{W}/Station.outputs:arm_target_m>\ndouble outputs:displacement\n", ["PhysicsDriveAPI:linear"])
    # ---- exhaust on the ground, dust, cameras, programs
    # The Raptor's exit is 2.5 m above the pads, the ring's 32.85 m; the ring numbers are fits to tools/dust.
    soil = dict(axis_above_m=2.5, ring_above_m=32.85, ring_ground_m=8.5, ring_gain_m=11.5, hull_above_m=3)
    feeds = {"axis_n": e+"raptor_thrust_n", "ring_n": e+"ring_thrust_n", "axis_spread": e+"raptor_spread", "ring_spread": e+"ring_spread", "exit_mps": e+"raptor_exit_mps", "height_m": g+"height_m"}
    b += volume("Dust", DUST, 170, 0, 26, {}, (px, gy, pz), inside=over("Soil", "".join(f"custom double parameters:{k} = {float(v)!r}\n" for k, v in soil.items()) + "".join(f"double inputs:{k}.connect = <{v}>\n" for k, v in feeds.items())), bound_m=170, top_m=26, scale=1)
    # ---- shaking: engines shake the hull, and the ground through the pressure of their gas; no sound travels here.
    # The script says how far the camera stands from the landing point.
    b += program("HullShake", ACOUSTICS+"HullVibration.mo", dict(length_m=TOP-B, camera_m=24-B), {"air_pressure_pa": 0}, {"engines": e+"burning", "thrust_n": e+"thrust_n", "mass_kg": e+"mass_kg"}, ["shake_x_m", "shake_y_m", "shake_z_m", "turn_x_deg", "turn_z_deg", "hull_g"])
    b += program("GroundShake", ACOUSTICS+"GroundShake.mo", dict(jet_m=JET_R), {"distance_m": 100}, {"thrust_n": e+"thrust_n", "height_m": f"{W}/Dust/Soil.outputs:ring_height_m"}, ["ground_pressure_pa", "shake_hz", "travel_s", "ground_m", "ground_mps2", "gas_pa"])
    b += program("CameraLegs", ACOUSTICS+"TripodShake.mo", dict(swing_hz=4), None, {"gas_pa": f"{W}/GroundShake.outputs:gas_pa", "ground_mps2": f"{W}/GroundShake.outputs:ground_mps2"}, ["shake_x_m", "shake_y_m", "turn_x_deg", "turn_y_deg"])
    shots = dict(Main=24, Hull=13)
    b += prim("Xform", "Rig", xform((0, 0, 0)) + "".join(camera(n, f, (px+90, gy+12, pz+80), (px, gy+25, pz)) for n, f in shots.items())
        + script("Show", "../scripts/show.rhai", f"custom double lunco:param:pad_x = {num(px)}\ncustom double lunco:param:pad_y = {num(gy)}\ncustom double lunco:param:pad_z = {num(pz)}\ncustom double lunco:param:explained = 0.0\ncustom double lunco:param:trace = 0.0\n"))
    b += script("Mission", "../scripts/mission.rhai", "")
    b += prim("Camera", "Avatar", f"uniform bool lunco:avatar = true\ndouble3 lunco:cameraLookAt = {vec((px, gy+22, pz))}\nfloat focalLength = 24\nfloat2 clippingRange = (0.2, 4000000)\n" + xform((px+70, gy+10, pz+60)), ["LunCoCameraAPI", "LunCoAvatarAPI"], refs="@lunco://components/cameras/lunar_surface_camera.usda@</LunarSurfaceCamera>")
    doc = "A lunar Starship lands near Nobile crater at the Moon's south pole and does its first work there."
    return layer("Landing", prim("Xform", "Landing", b, ["LunCoAnchorAPI", "LunCoEpochAPI"]), doc)

def engine():
    """The gas inside one Raptor, a thousand times slower: NozzleFlow.mo beside the engine model the lander flies with."""
    W = "/Nozzle"; glow = "".join(f"custom double inputs:glow{k:02d} = 300\ndouble inputs:glow{k:02d}.connect = <{W}/Flow.outputs:glow{k:02d}>\n" for k in range(1, 25))
    b = prim("LunCoEnvironment", "Environment", "float lunco:env:exposureEv100 = 12.2\n" + prim("DomeLight", "Fill", "float inputs:intensity = 2200.0\ncolor3f inputs:color = (0.8, 0.88, 1.0)\nbool lunco:dome:skybox = false\n", ["LunCoDomeAPI"]))
    b += prim("DistantLight", "Key", "float inputs:intensity = 60000\nfloat inputs:angle = 1.0\n" + xform(None, (-35, 28, 0)), ["ShadowAPI"])
    b += prim("Xform", "Engine", over("Gas", glow), refs="@../components/nozzle.usda@</Nozzle>")
    b += program("Flow", "NozzleFlow") + program("Formula", "LandingEngines", None, {"phase": 0})
    b += camera("Main", 24, NOZZLE_EYE, NOZZLE_LOOK)
    return layer("Nozzle", prim("Xform", "Nozzle", b), "The gas starts to flow through a Raptor cut open. One second here is a millisecond of the gas.")
NOZZLE_EYE, NOZZLE_LOOK = (-1.0, -0.62, 4.4), (-1.0, -0.62, 0.0)          # as in explain.py

def test(base, file, doc, changes=None, extra=""):
    """A test scene: `base` with an observer, and other parameters for one program of the ship."""
    over = "".join(prim("", name, "".join(f"custom double parameters:{k} = {float(v)!r}\n" for k, v in new.items()), over=True) for name, new in (changes or {}).items())
    return layer("Landing", prim("Xform", "Landing", prim("Scope", "Verification", script("Observer", f"../../scripts/tests/{file}.rhai", extra)) + (prim("", "Ship", over, over=True) if over else ""), refs=f"@../{base}.usda@"), doc)
def divert():
    x, z = PAD[0], PAD[1] - 40; t = test("landing", "verify_landing", "Test: the landing point moved 40 m north before the braking burn.", {"Guidance": dict(pad_z_m=z, pad_y_m=Ground()(x, z))})
    # The other landing point is even ground too: planners choose both. Among craters the ship rocks on its legs, which cannot level it.
    clear = f"double2 lunco:layer:clearFrom = ({x}, {z})\ndouble2 lunco:layer:clearTo = ({x}, {z})\n"          # the free ground goes with the landing point
    return t.rstrip()[:-1] + indent(over("Terrain", over("FineCraters", clear))) + "\n}\n"

LAYERS = {"sim/components/ship.usda": ship, "sim/components/ship_stowed.usda": ship_stowed, "sim/components/ship_cruise.usda": ship_cruise, "sim/components/ship_cut.usda": ship_cut, "sim/components/foot.usda": foot, "sim/components/gantry.usda": gantry, "sim/components/platform.usda": platform, "sim/components/ramp.usda": ramp, "sim/components/station.usda": station, "sim/components/fork.usda": fork,
    "sim/components/rover_body.usda": rover_body, "sim/components/rover_wheel.usda": rover_wheel, "sim/components/rover_arm.usda": rover_arm,
    "sim/components/door_south.usda": lambda: door("DoorSouth", 1), "sim/components/door_north.usda": lambda: door("DoorNorth", -1),
    "sim/scenes/landing.usda": landing, "sim/scenes/surface.usda": lambda: landing("ground"),
    "sim/components/nozzle.usda": nozzle, "sim/scenes/nozzle.usda": engine}
TESTS = {"sim/scenes/tests/verify_landing.usda": lambda: test("landing", "verify_landing", "Test: the landing as planned."),
    "sim/scenes/tests/verify_divert.usda": divert,
    "sim/scenes/tests/verify_hard_landing.usda": lambda: test("landing", "verify_landing", "Test: landing engines with a quarter of their thrust. The ship must be found to land hard.", {"Engines": dict(ring_pc_pa=0.625e6)}, "custom double lunco:param:expect_hard = 1.0\n"),
    "sim/scenes/tests/verify_operations.usda": lambda: test("surface", "verify_operations", "Test: unloading, driving and power.", None),
    "sim/scenes/tests/verify_nozzle.usda": lambda: layer("Nozzle", prim("Xform", "Nozzle", prim("Scope", "Verification", script("Observer", "../../scripts/tests/verify_nozzle.rhai")), refs="@../nozzle.usda@"), "Test: the gas of the nozzle against the formula the lander flies with.")}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--api", type=int); ap.add_argument("--print", dest="show"); ap.add_argument("--only", default=""); a = ap.parse_args()
    LAYERS |= TESTS
    if a.show: print(LAYERS[next(k for k in LAYERS if a.show in k)]()); sys.exit()
    if not a.api: ap.error("--api PORT or --print NAME")
    sim = Sim(a.api)
    for path, make in LAYERS.items():
        if a.only and not any(k in path for k in a.only.split(",")): continue
        reply, _ = sim.save_layer(path, make()); print(path, json.dumps(reply)[:150])
