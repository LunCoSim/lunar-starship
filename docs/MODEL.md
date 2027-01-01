# Model, assumptions and limits

What moves is moved by forces: every body named below hangs on, stands on or is driven through the physics engine.
SpaceX has published few numbers for the lander, so much is assumed. Each assumption is listed with its reason.

## The ship

| | Value | Why |
|---|---|---|
| Size on its legs | 52 m high, 9 m wide | Published size of the [lunar Starship](https://en.wikipedia.org/wiki/Starship_HLS) |
| Mass at touchdown | about 275 t | 120 t of ship (assumed), 136 t of propellant to fly home, 1 t of supplies, 5 t of hoist, rover and power station, 13 t of landing propellant left |
| Propellant on board | 166 t before the braking burn, 149 t after landing | 30 t to land with, 17 t of it burnt, and the 136 t to fly home |
| Propellant to fly home | 136 t | A crew lander has to leave again: 2.7 km/s back to the high lunar orbit at 370 s |
| Attitude | 1.5 MN·m from thrusters, gimbal and uneven throttle together. Sixteen puffs show the thrusters, in pulses with the direction of that torque (`AttitudeThrusters` of LunCoSim's `LunCo.Actuation`); 43 kN each is assumed | Assumed |

The rover rides on a crew-class lander and drives itself; no crew is shown.

## How it lands

| Known | Source |
|---|---|
| Six Raptors, three of them for vacuum, do launch and most of the descent and the ascent | [Wikipedia](https://en.wikipedia.org/wiki/Starship_HLS), after a NASA paper |
| For the end the ship changes to other engines high on the hull: "for the terminal descent of Starship, a few tens of meters before we touch down on the lunar surface, we actually use a high-thrust RCS system, so that we don't impinge on the surface of the Moon with the high-thrust Raptor engines" | Nick Cummings, SpaceX, [June 2020](https://www.youtube.com/watch?v=KEnz8V97Qck&t=2100) |
| They burn methane and oxygen as gases | Same talk, by way of Wikipedia |
| A vacuum Raptor has been started from the cold it meets in space, in 2023 | [NASA paper, 2025](https://ntrs.nasa.gov/api/citations/20250008727/downloads/IAC%2025%20B3%201%20v3.pdf) |

| Not published | Here | Why |
|---|---|---|
| Whether the final design keeps the high engines. Elon Musk [hoped in 2022](https://everydayastronaut.com/starbase-tour-and-interview-with-elon-musk/) to land on Raptors alone, if they do not dig too deep a hole | It does | It is the design NASA chose, and no change has been announced |
| How many Raptors brake, and which | One of the three middle ones | Only those swivel. The last 2 km need 1.4 MN: 60 % of one. Two could not throttle low enough for this gentle a burn. A real ship might light two or three first, in case one fails, and shut them down in turn |
| Where the engines change | 60 m above the ground | "A few tens of meters" |
| Number, thrust and tilt of the high engines | 24, 45 kN, 13.5° | See below |

The descent starts 2 km up. The long braking burn from orbit before it, on all engines, is not simulated.

## Engines

Thrust is worked out from the gas: chamber pressure, throat, nozzle and temperature, by isentropic flow
(`LandingEngines.mo`).

**The formula is checked against simulated gas.** `NozzleFlow.mo`, in the scene `sim/scenes/nozzle.usda`, splits the Raptor's chamber and bell into
48 slices and balances mass, momentum and energy in each, a thousand times slower than life. It has no formula for thrust and is not told where the
gas reaches the speed of sound. Once the flow is steady (after 5 ms of the gas's own time):

| | Simulated gas | Formula |
|---|---|---|
| Thrust, before the 3 % the real nozzle loses | 2.47 MN | 2.455 MN |
| Speed at the exit | 3,318 m/s | 3,315 m/s |
| Speed of sound reached | at the throat, within 1 cm | at the throat |

The pressure on injector and walls adds up to the same thrust as the momentum that leaves; 0.84 MN of it, a third, comes from the bell. What it leaves out: the gas
is the same across each slice, it does not burn or change its make-up on the way, and there is no friction or heat lost at the wall. The chamber length, the bell's length (1.7 m)
and its curve are assumed; they hardly change the thrust. The start in 3 ms is for show: a real engine takes much longer. The test `NozzleMatchesFormula` keeps the two within 1.5 %.
The colours show the temperature on a scale chosen for the eye.

| | Raptor | Landing engines |
|---|---|---|
| Number, place | 1 lit, at the base, 1.05 m beside the axis | 24, behind openings in a black band round the hull, 32.9 m above the ground |
| Chamber | 300 bar, 3600 K | 25 bar, 3300 K |
| Nozzle | throat 0.234 m, area ratio 34.3 | throat 0.113 m, area ratio 30, turned out 13.5° |
| Thrust in vacuum | 2.38 MN | 45 kN each, 1.05 MN together along the hull |
| Specific impulse | 346 s | 329 s, less 3 % for the turn |
| Throttle | 40 to 100 % | 10 to 100 % |

- **Raptor:** pressure and area ratio are [published](https://en.wikipedia.org/wiki/SpaceX_Raptor); the throat is
  chosen so that thrust at sea level comes to the published 230 t. One engine is enough and is the gentlest.
- **Landing engines:** SpaceX shows openings in a band high on the hull and says no more. Their thrust follows from the need: 1 MN is 2.4 times
  the ship's weight on the Moon. A pressure of 25 bar suits engines fed with gas from tanks.
- The Raptor swivels to push through the centre of mass, so the ship leans 3.5° while it burns. Its small sideways force is left out.

## Shapes

The ship follows the pictures SpaceX published in October 2025
([some of them](https://interestingengineering.com/photo-story/spacex-unveils-simpler-starship-lander)); no drawings are published.
From them come the plain white hull, the row of windows, the cargo door above the band of the landing engines, the band itself
with its openings, and four slim legs in black recesses. Earlier versions of this twin followed the picture of 2021, with a ring
of solar cells, six legs and the door below the engines. The band sits 60 % of the way up the hull, as in the pictures.

Assumed: the number and size of the openings, the size of the door, and the leg's reach of 8.4 m from the axis. In space the ship has five solar
arrays that roll out of compartments under the cabin to some 18 m (`ship_cruise.usda`), as in the
[pictures of 2023](https://www.americaspace.com/2023/12/01/spacexs-new-design-for-lunar-starship-unveiled/); newer pictures do not show them,
and no official drawing was found. The landing scenes leave them out. `ship_cut.usda` is the same ship cut open, with tanks for 1400 t under the garage; where they stand is assumed. The legs stand 90° apart: the cargo platform passes
between two of them with 0.78 m to spare, and `build_scenes.py` stops when it is less than half a metre.

**Docking gear and the ship in flight.** Opposite the garage the hull has four funnels and two couplings for propellant, made to fit the depot
of LunCo's twin `starship-refueling`. `sim/components/ship_stowed.usda` is the ship until its landing: legs folded, garage shut. Its base fits
on the Super Heavy of the twin `starship`. Places and sizes of the gear are assumptions; no drawing is published.

**What the ship is to the contact solver** is written by `ship_solids()` in `tools/models.py`: 48 solid pieces that follow the drawn hull; pistons and feet move with the legs. Tank and nose are turned hulls, the garage
is eight wall plates round a real room that is open at the door, and there are six engine bells, 16 struts and the 16 small feet. Until December 2026 it was one capsule, which
closed the garage and left out engines and legs. The landings come out the same, because only the feet touch the ground. The ship and the cargo gear that runs
on it still do not collide with each other: joints and motors hold the gear, and the test's overlap check watches that nothing passes through anything.

Hull seams are 1.83 m apart, as on Starships built so far.
Everything else you see on the ship, the garage, the rover and the station is a plausible design of our own. Patterns
such as seams, solar cells and the wire of the tyres are drawn by shaders (all but the hull's are LunCoSim's `worn_finish`, `solar_cells` and `woven_tire`) that average them over each pixel, so they do
not flicker from afar. The wheels are of woven metal, after those of Apollo's rover.

## Legs

Each leg is a cylinder on the hull and a piston with the foot, a body of its own of 1.5 t (assumed). The piston slides along the strut, 22° from
vertical, on a spring and a damper. A foot touches the ground with four small blocks; ground between them may reach a little into it, as it would into loose soil.

| Per leg | Value | Why |
|---|---|---|
| Travel | 0.8 m | Assumed |
| Spring | 1 MN/m | Over the full travel the four springs take up 1.28 MJ: this ship coming down at 3 m/s. Apollo's lander was specified for touchdowns at up to 3.05 m/s ([Rogers, NASA](https://www.nasa.gov/wp-content/uploads/static/history/alsj/LM_Landing%20Gear1973010151.pdf), figure 6) |
| Damper | 0.3 MN·s/m | Assumed: the ship comes to rest in about half a second without bouncing |

Apollo's struts took up the landing by crushing aluminium honeycomb, in two stages of 20 and 42 kN, once. A ship that is to fly again is given springs here. SpaceX has
published no figures for its legs; it lists a drop test of a landing leg on simulated lunar soil among its
[finished milestones](https://www.theregister.com/2025/10/31/spacex_shows_off_lunar_starship/).

In the planned landing the legs compress by 5 to 15 cm and all four carry load, 445 kN together, for a ship of 439 kN and 9 kN of cargo gear.
Not modelled: braces that give way too, bending, soil that sinks in, and friction in the strut.

## Exhaust and dust

The exhaust is computed, not animated (LunCoSim's `VacuumDust` and `VacuumExhaust` parts). In vacuum a jet spreads as from a point, thinning with the
square of the distance and with the angle from its axis (Roberts, 1963). The same formula gives

- the pressure on the ground,
- the push on the legs, which takes some lift from the ship,
- the soil lifted, the speed of its grains and how far the sheet has come,
- the shape of what you see: the plume and dust shaders draw the computed density.

**The landing engines do not blow like an engine under the ship.** They blow from a ring at the hull's skin, 33 m above the pads and
tilted outwards, and the hull stands between them and the ground below. Their gas was simulated for this shape with the ship
35, 20, 10, 5, 2 and 0 m up (`tools/dust/gas.c`: compressible flow, the same all round the axis, cells of 25 cm), and grains of
6 to 150 µm radius were flown through it (`tools/dust/grains.py`: drag, gravity, a bounce off hull and ground). Result:

- The gas comes down in a ring round the ship, about 19 m in radius with the pads 20 m up, 16 m at 10 m, 12 m at 5 m, 8 m on the ground.
- Outside the ring it leaves at 2 to 3 km/s and carries a flat sheet of dust. The dust's mean height is 0.3 m near the ring and
  5.8 m at 150 m: a rise of 2.2°, close to the 2° of Apollo's films.
- Inside, gas runs in along the ground at 1 to 1.7 km/s, meets under the ship, turns up and swirls against the hull's base. It
  holds a second, separate cloud there. At the ring itself there is little dust.
- When the engines stop, nothing holds the dust: the sheet is gone in a second or two and the cloud falls.

For comparison the same gas was sent, at the same 680 kN, out of one engine under the ship (`gas ... raptor`). Highest pressure on the ground:

| Pads above the ground | Ring on the hull | One engine at the base |
|---|---|---|
| 20 m | 0.5 kPa | 1.1 kPa |
| 10 m | 1.0 kPa | 3.7 kPa |
| 5 m | 1.1 kPa | 11 kPa |

Roberts' formula gives 10 kPa for the last one.

In this gas run the ring starts 0.47 m outside the hull, not at its skin: with cells of 25 cm a ring any closer loses a sixth of its
thrust into the wall. The gas meets the ground 12 to 19 m out, so the difference matters little there.

The model and the shader use fits to these results. `tools/dust/run.sh` repeats them. The simulation leaves out friction at
the ground, the gaps between the 24 jets, the legs, and the unevenness of the ground.

By eye are the rays and billows, a thickness of about twice what mean grains would give, and the flame inside the exhaust. The rays follow NASA's film of Blue Ghost's landing. A
real methane flame in vacuum is steadier and fainter; this one flickers so that it reads as fire.

| Assumption | Value | Why |
|---|---|---|
| Soil starts to move at | 8 Pa | Set so that dust starts 13 m under a small lander like Blue Ghost, whose cameras [saw it at 14 to 17 m](https://ntrs.nasa.gov/citations/20250007176) |
| Soil lifted | 0.053 kg/s per newton above that, but no more than 35 % of the thrust can push along at the speed of the grains | The first figure alone would need more push than the engines have; the limit now decides. About 1 t/s |
| Grains | 35 µm radius, 3000 kg/m³ | Mean of lunar soil |
| Speed of the grains | about 200 m/s | Drag over the way to the engines' height, times 0.65 for gas that the dust slows |

**The amount of soil is the weakest number here** and may be wrong by several times either way. Not modelled: a crater, gas
soaking into the ground, and soil hitting the ship or anything near it. Brightness and colour are by eye.

That soil is lifted in proportion to the gas's density times speed squared follows Metzger's 2024 work, as given in
[Dotson, Metzger and others, 2025](https://arxiv.org/abs/2504.06944).

## Shaking

Three models of LunCoSim's `LunCo.Acoustics` follow the thrust, mass and height of the ship. Nothing in the flight reads them
back. There is no air, so there is no sound to hear or to shake a camera on the ground.

- **On the hull** (`HullShake`): the engines bend and stretch the ship, a steel tube 49 m long, and the camera's bracket with it:
  a few hundredths of a degree while the Raptor burns.
- **On the ground** (`GroundShake`, `CameraLegs`): the gas presses on the soil and then blows outwards past the camera. Lower
  means more pressure on a smaller place: 9 Pa from 475 m, 230 Pa from 24 m. A camera 57 m away then turns by about 0.06°,
  nearly all of it from the gas; one 330 m away by some thousandths. The ground's own waves move it far less.

Only the shots `Hull`, `Ground` and `Near` shake; the others are cameras that fly. Assumed: 5 % of the push is unsteady at the
ground and 15 % in the gas, a camera of 12 kg on legs that swing at 4 Hz, soil that carries waves at 60 m/s.

## Doors, hoist and ramp

The order of the work, the concept of operations, is a behavior tree in `sim/scripts/mission.rhai`: a sequence of steps, each of which waits until a measured value says that
the step before it is done. A step that takes too long ends the mission as failed. LunCoSim runs the tree.

| Body | Mass | Moved by |
|---|---|---|
| Two door leaves | 250 kg each | A motor turning each round the ship's axis, 100 kN·m at most |
| Gantry | 1500 kg | A motor along the rail, 0.8 m/s |
| Platform | 1400 kg | A winch, 1.4 m/s, slowing over the last 1.6 m |
| Ramp | 110 kg | A hinge motor of 700 N·m; the ground stops it |

These are LunCoSim's hoist, sliding door and folding ramp, used by reference: the twin sets size, load and speed. Each motor follows a
speed profile, stops when it is overloaded, and is held by its brake. Doors, gantry and hoist each start when the motor of the last step
reports that the joint *measures* its end. The masses are assumed: light alloy frames for a load of 1.5 t. The winch line is a stiff rail, so the platform
cannot swing; the ropes are drawn between gantry and platform.

The ramp is 3 m long. The loaded rover leans 8.4° on it; on one of 2 m it leaned 15.6°, and it would tip at about 20°. The
deck reaches to the hinge and the ramp's end is thin, because LunCoSim feels the ground under a wheel along one line only: a
gap or an edge that a real wheel rolls over makes such a wheel drop or jump.

## Rover and power station

The rover is LunCo's model of a crewed lunar vehicle: 950 kg with wheels, driven through motors, tyres and suspension.
Its springs are stiffer than in that model, to carry the station: 26 kN/m and 3.6 kN·s/m at each front wheel, 15 kN/m and
2.4 kN·s/m at each rear one. The station sits ahead of the front wheels, so these sink 4 cm and the rear ones 2 cm. Straps hold
the rover until the platform is down. They fasten it to the deck without making the two one machine
(`physics:excludeFromArticulation`), so it stands on loaded springs all the way down and nothing moves when they open. The hoist,
doors, ramp, mast, small craters, exhaust and dust are LunCoSim library parts. They and the wheels that stand on a deck they are strapped to
came to LunCoSim on 29 December 2026, and the step that merges the maps on 30 December, so a nightly build of 31 December 2026 or later is needed. On the way
off the ramp the front travels up to 10 cm, and the rear wheels hang free for a second. The arms you see follow the measured travel.
`RoverPilot.mo` steers it.

The station takes its size from NASA's
[Vertical Solar Array Technology](https://ntrs.nasa.gov/api/citations/20240004914/downloads/VSAT%20Mechanisms%20Abstract%2020240418.pdf):
at least 10 kW from cells on a mast. Here they cover 30 m²: wider wings would hit the ropes of the hoist, which the folded station passes by 24 cm. It is simpler than NASA's in two ways. NASA wants the *lower* edge of the array 10 m up, clear of
the shadows of rocks and hills; here the *top* is 11 m up and the lower edge 2 m. And NASA's levels itself on slopes to
15°; this one has no levelling and needs flat ground, where it stands 3.0° off. Its mass, 490 kg in seven bodies, is assumed:

| Part | Moved by |
|---|---|
| Base, 331 kg with a 12 kWh battery | The rover's lowering arm, at 0.2 m/s |
| Four sliding mast stages, 67 kg | One motor of 700 N; the stages rise together, as in LunCoSim's telescopic mast |
| Head, 80 kg | A motor that turns the cells to the Sun |
| Lower bar of the wings, 12 kg | A 300 N drive that pulls the blankets out |

- It rides on a fork on the rover's nose. The arm lowers it until the ground carries it and a latch opens. The tines then
  drop 8 cm more, because the rover rises on its springs without the load, and the rover backs off.
- **Power comes from where the parts really are:** measured wing length and measured angle to the Sun, times 1361 W/m²,
  30 % cells, 88 % of the area filled, 93 % left after wiring and dust. That is 10.1 kW.
- The rolls are as thick as the blankets need: 9.5 m of cells and padding, 6 mm thick (assumed), on a 12 cm core make 29 cm.
- The blankets are drawn between head and bar; they have no stiffness or flutter. The model does not shade the array.

## Guidance

LunCoSim's `GatedLandingGuidance` flies the ship; the numbers are in `tools/build_scenes.py`. The braking burn follows Apollo's law: arrive over the point, at rest, with no sideways push left, so the ship comes
upright by itself. At 60 m the ring takes over and follows a speed profile down to 0.6 m/s. The engines stop at 12 cm, or
when the ship stops sinking within a metre of the ground. Position, speed and attitude are known exactly: no
sensors, no errors, no hazard avoidance.

After touchdown the thrusters calm the ship for 3 s while the legs settle, then shut down.
A puff swells and thins out over a few tenths of a second, so no thruster shows in one picture only.

**Lamps.** Each lamp reaches 3 km, though its light is long gone by then. In a recording LunCoSim loses single pictures of any lamp whose reach does
not include the camera, and it blinks. The renderer sorts lamps by depth and takes the depth of the farthest one from the frame before. A recording has
frames that draw nothing; after one of those it finds 0 there. Measured with the garage lamp 41 m from the camera: a reach of 39 m blinks, 44 m does not.

## The place

84.727° S, 29.144° E is the centre of the map; the ship lands 540 m east and 490 m north of it, where the ground under
the legs slopes 0.7°. The time is 28 October 2028, 00:00 UTC, chosen for light: the Sun stands 5.9° high. NASA plans its first
crewed landing, Artemis IV, for [early 2028](https://en.wikipedia.org/wiki/Artemis_IV) and has not said which lander flies it, so the date is ours.

| Ground | Source |
|---|---|
| A strip through the landing point: 22 % of the 8 km map, and 99 % of the 2 km in its middle | LROC NAC DTM NOBILE03, a height every 4 m |
| The rest of the 8 km map, and out to 33 km | NASA LOLA, a height every 80 m (LDEM_80S_80M) |
| Beyond | LunCoSim's smooth globe |
| Brightness | LROC NAC orthophoto M1101097181 on the strip, with its light and shade evened out; one even tone elsewhere |

`Assets.toml` names the maps; LunCoSim downloads them, checks them and prepares two in `.cache`: `terrain/site`, 8 km with a height every 4 m,
and `terrain/region`, 65 km with a height every 32 m. In the first the strip lies on LOLA and fades into it over 100 m. Where they overlap, LOLA lies
0.25 m lower (median; standard deviation 0.8 m), so it is raised by that much. The scene blends the site into the region over 500 m.

**The maps miss small craters, so craters are made up** in the sizes each map cannot show. Without them the ground looks
like dough. Their number follows old lunar ground, which carries about 0.08/D² craters wider than D per square metre; the factor
is approximate, and real ground often has fewer
([Xiao and Werner, 2015](https://zendy.io/title/10.1002/2015je004860)). Most are old and shallow. With a fifth
of that number the typical relief of the made-up ground, 24 to 100 m wide, comes within half of the relief measured on the strip.

| Radius | Where | Made by |
|---|---|---|
| 14 to 120 m | on the 8 km map off the strip, at a fifth of that number | `Assets.toml`, step `rough` |
| 5 cm to 14 m | all of the 8 km map | LunCoSim, while the scene runs |
| up to 150 m | beyond the 8 km map, for the eye only | LunCoSim, while the scene runs |

The craters LunCoSim makes, and the hummocks between them, come from its `fine_craters` layer. The shader draws each one for every pixel, and wheels and legs feel the
same shapes: the physics ground has a point every 6 cm. What the picture shows as a dip is a dip. Craters under 38 cm in radius are felt
a little shallower than drawn. The landing point is kept free of craters over 35 cm in radius and the rover's way of those over 45 cm, as
planners would choose it. The look follows
[NASA's film of Blue Ghost's landing](https://www.nasa.gov/general/nasa-cameras-on-blue-ghost-capture-first-of-its-kind-moon-landing-footage/).

So the hills are real, and so are the craters over about 30 m wide on the strip; a single smaller crater, or one off the strip, need not be. The landing point is kept
even, and the rover's way was laid between the craters, as planners would do with a real map.

## Time

Steps follow each other at once. Real crews would check, wait and rest: hours or days instead of two minutes. Doors, hoist
and mast move at speeds a real machine could reach, but on the quick side.
