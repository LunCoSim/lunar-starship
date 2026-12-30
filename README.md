# Lunar Starship

A [LunCoSim](https://github.com/LunCoSim/lunco-sim) twin: a lunar Starship lands near Nobile crater at the Moon's
south pole, unloads a crew rover and sets up power.

![The ship just above the ground on its landing engines, set in a band high on the hull](media/landing.jpg)

**This is not a program of its own. To run it you need [LunCoSim](https://github.com/LunCoSim/lunco-sim)**, the free,
open-source space mission simulator. This repository holds only the mission: models, scenes, terrain and scripts, which
LunCoSim opens and simulates.

## Run it

1. Install the newest nightly build of LunCoSim from the [downloads page](https://github.com/LunCoSim/lunco-sim-updates#readme).
2. Get this repository: **Code > Download ZIP** and unpack it, or
   `git clone https://github.com/LunCoSim/lunar-starship.git` (about 130 MB; the terrain is included).
3. In LunCoSim choose **File > Open Folder/Twin...** and pick the folder with `twin.toml` in it. The descent starts 2 km
   above the ground.

From a command line, in this folder:

```sh
luncosim --twin .                                       # the whole mission, from the descent
luncosim --scene sim/scenes/surface.usda                # starts on the ground, before the garage opens
luncosim --scene sim/scenes/nozzle.usda                 # the gas starting inside an engine cut open
```

The panel shows the flight and the work on the ground, and switches cameras: *Film* cuts by itself, *Free* lets you
fly around, *On the ground* skips the descent.

| | |
|---|---|
| ![Braking over the craters](media/braking.jpg) | ![The rover leaves the garage 35 m up](media/garage.jpg) |
| ![The rover on its way](media/rover.jpg) | ![The solar array is up](media/site.jpg) |

## What happens

| Time (s) | |
|---|---|
| 0 | Free fall, 2 km up, 62 m/s forward and 104 m/s down |
| 3.5 | One Raptor brakes the ship, which comes upright as it slows |
| 33 | 24 small engines high on the hull start 69 m above the ground; the Raptor stops a second later |
| 47 | Touchdown at 0.7 m/s, 0.4 m from the aim point |
| 56 | The garage opens, 35 m up |
| 63 | A gantry carries the cargo platform out |
| 73 | The platform goes down with the rover tied to it, and folds out a ramp |
| 110 | The rover drives 45 m with the power station on its nose |
| 145 | It sets the station down, lets go and backs away |
| 162 | The station raises an 11 m mast, unrolls its solar array and turns it to the Sun: 10 kW |
| 187 | The site has power |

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
tools/test.sh                                           # moving parts run clear, and five cases: about five minutes
tools/build.sh                                          # write the USD layers again after a change to tools/models.py or tools/build_scenes.py
tools/shoot.sh landing out 9,33,41                      # stills at these seconds
tools/film.sh raw.mp4 && tools/finish_film.py raw.mp4 film.mp4   # the whole film, 211 s, then the display, label and music
tools/make_ground.py                                    # make the terrain again from NASA's maps (fetches 160 MB)
```

There is a second film, five minutes long: a landing that crashes, the one number that did it, and how the simulation gets from one to the other.
A narrator can be added. It also needs pycairo and a C compiler:

```sh
tools/explain_take.sh land.mp4 57                                          # the landing from the side
tools/explain_take.sh ground.mp4 160 3840x2160 surface                     # the work on the ground
tools/explain_take.sh hard.mp4 42 3840x2160 tests/verify_hard_landing      # the landing that must fail
tools/nozzle_take.sh nozzle.mp4 24                                         # the gas inside the engine
tools/dust/compare.sh gas                                                  # gas of one engine under the ship against the ring
tools/explain.py land.mp4 ground.mp4 hard.mp4 nozzle.mp4 gas explained.mp4                       # the film; SIZE=1280x720 QUICK=1 for a quick one
tools/voiceover.py voice                                                   # the narrator; the words are in tools/voiceover.json
VOICE=voice tools/explain.py land.mp4 ground.mp4 hard.mp4 nozzle.mp4 gas explained.mp4           # the film with the narrator, and subtitles beside it
```

The voice is synthetic (MiniMax) and made through a LunCo service, for which `tools/voiceover.py` needs access. Without it, read the lines yourself and
put them into the folder as `01.mp3`, `02.mp3` and so on; the script checks that they fit.

Films, takes, measurements, voice and subtitles are not kept in this repository: the tools make them.

The film is recorded at 3840 x 2160 and needs about 6 GB on the graphics card; for less, give the recording tools `1920x1080` and set `SIZE=1920x1080` for
`tools/explain.py` and `tools/finish_film.py`. For the smoothest edges, set `camera_msaa` of the `high`
profile to `"x4"` in LunCoSim's `assets/scripting/policy/render_quality_profiles.rhai`; it ships with `"x2"`.

| Case | What it shows |
|---|---|
| SoftLanding | under 1 m/s, within 2 m, upright, at rest, propellant left |
| DivertedLanding | the same with the aim point moved 40 m before the braking burn |
| HardLandingIsFound | with a quarter of the landing thrust the ship hits at 14 m/s, and the check says so |
| NozzleMatchesFormula | gas solved slice by slice through the engine gives the thrust of the formula the ship flies with, within 1.5 % |
| SurfaceOperations | hoist and drive without tipping, wheels that travel without a jump, a gentle set-down, a mast that stands straight, cells on the Sun and at least 10 kW |

`.usda` files are generated: change `tools/models.py` (shapes) and `tools/build_scenes.py` (bodies, motors, scenes), not the files.

Apache-2.0; credits in [NOTICE](NOTICE).
