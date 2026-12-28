# Lunar Starship

A [LunCoSim](https://github.com/LunCoSim/lunco-sim) twin: a lunar Starship lands near Nobile crater at the Moon's
south pole, unloads a crew rover and sets up power.

![The ship just above the ground on its ring of landing engines](media/landing.jpg)

**This is not a program of its own. To run it you need [LunCoSim](https://github.com/LunCoSim/lunco-sim)**, the free,
open-source space mission simulator. This repository holds only the mission: models, scenes, terrain and scripts, which
LunCoSim opens and simulates.

## Run it

1. Install LunCoSim: a nightly build of **29 December 2026 or later** for Windows, macOS or Linux from the
   [downloads page](https://github.com/LunCoSim/lunco-sim-updates#readme), or your own build of its `main` branch.
   Older builds pull the ship and its cargo apart during the descent, where they pass from one 2 km cell of space into
   the next.
2. Get this repository: **Code > Download ZIP** and unpack it, or
   `git clone https://github.com/LunCoSim/lunar-starship.git` (about 130 MB; the terrain is included).
3. In LunCoSim choose **File > Open Folder/Twin...** and pick the folder with `twin.toml` in it. The descent starts 2 km
   above the ground.

From a command line, in this folder:

```sh
luncosim --twin .                                       # the whole mission, from the descent
luncosim --scene sim/scenes/surface.usda                # starts on the ground, before the garage opens
```

> **Known issue.** The rover's straps rely on a change to LunCoSim's wheels that is not in its `main` branch yet. Without it
> the wheels of the strapped rover hang through the platform, the rover jumps when the straps open, and the test
> SurfaceOperations fails.

The panel shows the flight and the work on the ground, and switches cameras: *Film* cuts by itself, *Free* lets you
fly around, *On the ground* skips the descent.

| | |
|---|---|
| ![Braking over the craters](media/braking.jpg) | ![The rover leaves the garage 27 m up](media/garage.jpg) |
| ![The rover on its way](media/rover.jpg) | ![The solar array is up](media/array.jpg) |

## What happens

| Time (s) | |
|---|---|
| 0 | Free fall, 2 km up, 62 m/s forward and 104 m/s down |
| 3.5 | One Raptor brakes the ship, which comes upright as it slows |
| 33 | 24 small engines high on the hull start 69 m above the ground; the Raptor stops a second later |
| 47 | Touchdown at 0.7 m/s, 0.4 m from the aim point |
| 56 | The garage opens, 27 m up; a gantry carries the cargo platform out |
| 70 | The platform goes down with the rover tied to it, and folds out a ramp |
| 98 | The rover drives 45 m with the power station on its nose |
| 137 | It sets the station down, lets go and backs away |
| 150 | The station raises an 11 m mast, unrolls its solar array and turns it to the Sun: 10 kW |
| 174 | The site has power |

Real operations take hours or days. Here nothing waits.

## What is simulated and what is drawn

- **Simulated as bodies and forces:** the ship, its doors, gantry, platform and ramp; the rover with wheels and
  suspension; the arm that lowers the power station; the mast's stages, its turning head and the wings' lower bar. Motors
  on the joints move them, and the main steps wait for what the joints measure.
- **Computed from the gas:** engine thrust, the exhaust's spread, its pressure on ground and legs, and the soil it
  lifts. What you see is drawn from those numbers.
- **Drawn only:** the ropes and solar blankets, stretched between the bodies they join; colours and brightness.

[docs/MODEL.md](docs/MODEL.md) lists every assumption with its reason, and what is left out. The weakest number is the
amount of soil blown away.

## Check and change it

These tools need LunCoSim too, and Python 3 with NumPy and Pillow; the film also needs FFmpeg.

```sh
export LUNCOSIM=/path/to/luncosim
tools/test.sh                                           # moving parts run clear, and four cases: two to four minutes
tools/build.sh                                          # write the USD layers again after a change to tools/models.py or tools/build_scenes.py
tools/shoot.sh landing out 9,33,41                      # stills at these seconds
tools/film.sh raw.mp4 && tools/finish_film.py raw.mp4 film.mp4   # the whole film, 190 s, then the display, label and music
tools/make_ground.py                                    # make the terrain again from NASA's maps (fetches 160 MB)
```

The film is recorded at 3840 x 2160 and needs about 6 GB on the graphics card. For the smoothest edges, set `camera_msaa` of the `high`
profile to `"x4"` in LunCoSim's `assets/scripting/policy/render_quality_profiles.rhai`; it ships with `"x2"`.

| Case | What it shows |
|---|---|
| SoftLanding | under 1 m/s, within 2 m, upright, at rest, propellant left |
| DivertedLanding | the same with the aim point moved 40 m before the braking burn |
| HardLandingIsFound | with a quarter of the landing thrust the ship hits at 14 m/s, and the check says so |
| SurfaceOperations | hoist and drive without tipping, wheels that travel without a jump, a gentle set-down, a mast that stands straight, cells on the Sun and at least 10 kW |

`.usda` files are generated: change `tools/models.py` (shapes) and `tools/build_scenes.py` (bodies, motors, scenes), not the files.

Apache-2.0; credits in [NOTICE](NOTICE).
