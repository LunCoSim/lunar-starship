#!/usr/bin/env python3
"""Finish a film of tools/film.sh: tools/finish_film.py RAW.mp4 OUT.mp4 [t1,t2,... stills instead of the film, into OUT.png]

Draws a display in the manner of launch webcasts over the pictures: speed, height, clock, engines, tilt, propellant and
the steps of the mission, all of it measured by the simulation (RAW.csv, RAW.mp4.log), and lays the music under it.
The film is 3840 x 2160; SIZE=1920x1080 makes it smaller. Needs ffmpeg, numpy and Pillow.
"""
import csv, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent; MUSIC = ROOT/"media/music/inevitable_vitalezzz_cc0.mp3"; LOGO = ROOT/"tools/lunco_logo.png"
W, H, TOP, LEFT, RIGHT = 1920, 1080, 890, 64, 1856; Z = int(os.environ.get("SIZE", "3840x2160").split("x")[0])//W       # the display is laid out on 1920 x 1080 and drawn Z times as fine; the strip begins at TOP
HOME_KG = 136000                    # propellant for the flight home, part of LandingEngines.dry_kg; the display shows all that is on board
LABEL = "PHYSICS SIMULATION  ·  NOT AI VIDEO"
# step: its name; those with a mark on the timeline
STEPS = {"fall": "FREE FALL", "burn": "RAPTOR BRAKING BURN", "ring": "LANDING ENGINES", "landed": "TOUCHDOWN", "doors": "GARAGE OPENING", "gantry": "GANTRY OUT", "hoist": "CARGO DESCENT", "ramp": "RAMP OUT", "released": "ROVER RELEASED",
    "drive": "ROVER DRIVING", "arrived": "AT THE POWER SITE", "pallet": "SETTING THE STATION DOWN", "clear": "ROVER BACKING AWAY", "array": "RAISING THE SOLAR ARRAY", "done": "SITE POWERED"}
MARKS = ("burn", "ring", "landed", "doors", "hoist", "drive", "pallet", "array", "done"); CARD = 7.0     # length of the closing card (s)
WHITE, GREY, DIM, ORANGE = (255, 255, 255, 255), (255, 255, 255, 200), (255, 255, 255, 60), (241, 126, 0, 255)
CODER = ("-c:v", "libx265", "-preset", "medium", "-crf", "20", "-x265-params", "log-level=error", "-tag:v", "hvc1")   # looks the same as a file twice its size
faces = {}
class Pen:
    """Pillow's drawing with every measure times Z."""
    def __init__(self, img): self.d = ImageDraw.Draw(img)
    def line(self, xy, fill, width): self.d.line([Z*v for v in xy], fill=fill, width=Z*width)
    def ellipse(self, xy, fill): self.d.ellipse([Z*v for v in xy], fill=fill)
    def text(self, xy, text, **k): self.d.text((Z*xy[0], Z*xy[1]), text, **k)
def sheet(fill=(0, 0, 0, 0)): return Image.new("RGBA", (W*Z, H*Z), fill)
def face(size, weight="Regular"):
    if (size, weight) not in faces: faces[size, weight] = ImageFont.truetype(str(ROOT/f"tools/fonts/Inter-{weight}.ttf"), size*Z)
    return faces[size, weight]
def spaced(d, x, y, text, size, fill=WHITE, gap=0.0, anchor="l", weight="Regular"):
    """Text with letters set apart and digits all as wide as a 0, so that numbers stand still; y is the baseline."""
    f = face(size, weight); wide = [f.getlength("0" if c.isdigit() else c)/Z for c in text]; total = sum(wide) + gap*max(len(text)-1, 0); x -= {"l": 0, "m": total/2, "r": total}[anchor]
    for c, w in zip(text, wide): d.text((x + (w - f.getlength(c)/Z)/2, y), c, font=f, fill=fill, anchor="ls"); x += w + gap
    return x
def reading(d, x, label, number, unit):
    spaced(d, x, 978, label, 14, GREY, 1.6, weight="Medium"); spaced(d, spaced(d, x, 1012, number, 30) + 6, 1012, unit, 14, GREY, 0.6)

class Display:
    def __init__(self, raw):
        self.rows = [{k.rsplit("/", 1)[-1]: float(v) for k, v in r.items() if v} for r in csv.DictReader(open(Path(raw).with_suffix(".csv")))]
        self.start = self.rows[0]["sim_s"]; self.end = self.rows[-1]["sim_s"] - self.start; log = Path(raw + ".log").read_text(errors="replace")
        first = lambda key: next(r["sim_s"] for r in self.rows if r[key] > 0.02) - self.start
        self.steps = [(0.0, "fall"), (first("Engines.raptor_level"), "burn"), (first("Engines.landing_level"), "ring")] + [(float(t) - self.start, n) for t, n in re.findall(r"\[mission\] ([\d.]+) s: (\w+)", log)]
        assert "landed" in [n for _, n in self.steps], "no steps in the log"
        self.down = dict((n, t) for t, n in self.steps)["landed"]
        n = (H-TOP)*Z; dark = np.zeros((H*Z, W*Z, 4), "u1"); dark[TOP*Z:, :, 3] = (185*np.linspace(0, 1, n)[:, None]**0.8*np.clip(np.linspace(0, 2.4, n), 0, 1)[:, None]).astype("u1")
        dark[:90*Z, (W-560)*Z:, 3] = (np.linspace(120, 0, 90*Z)[:, None]*np.clip(np.linspace(0, 2, 560*Z), 0, 1)).astype("u1"); self.back = Image.fromarray(dark)
        d = Pen(self.back); spaced(d, RIGHT, 56, LABEL, 15, (255, 255, 255, 215), 1.6, "r", "Medium"); d.line((LEFT, 1044, RIGHT, 1044), fill=DIM, width=1)
        self.logo = Image.open(LOGO).convert("RGBA"); self.logo = self.logo.resize((round(self.logo.width*72*Z/self.logo.height), 72*Z), Image.LANCZOS)
    def at(self, t): return LEFT + (RIGHT-LEFT)*t/self.end
    def draw(self, i):
        r = self.rows[min(i, len(self.rows)-1)]; t = r["sim_s"] - self.start; g = self.back.copy(); d = Pen(g); now = max(s for s in self.steps if s[0] <= t + 1e-6)[1]; landed = t >= self.down
        # ---- the clock, counted from touchdown, and the step under way
        s = t - self.down; c = int(math.floor(abs(s))) if s >= 0 else int(math.ceil(abs(s))); spaced(d, W/2, 978, STEPS[now], 14, GREY, 2.2, "m", "Medium"); spaced(d, W/2, 1012, f"T{'+' if s >= 0 else '-'}{c//3600:02d}:{c//60 % 60:02d}:{c % 60:02d}", 30, WHITE, 0.5, "m")
        # ---- left: how it moves
        if not landed:
            high = max(r["Guidance.height_m"], 0); reading(d, LEFT, "SPEED", f"{r['Guidance.speed_mps']*3.6:.0f}", "km/h"); reading(d, LEFT+150, "ALTITUDE", *((f"{high/1000:.2f}", "km") if high >= 1000 else (f"{high:.0f}" if high >= 100 else f"{high:.1f}", "m")))
            reading(d, LEFT+300, "TILT", f"{r['Guidance.tilt_deg']:.0f}", "°"); reading(d, LEFT+400, "PROPELLANT", f"{(r['Engines.propellant_kg'] + HOME_KG)/1000:.0f}", "t")
        elif now in ("drive", "arrived", "pallet", "clear", "array", "done"):
            reading(d, LEFT, "ROVER SPEED", f"{abs(r['Pilot.speed_mps'])*3.6:.1f}", "km/h"); reading(d, LEFT+180, "DRIVEN", f"{r['Pilot.driven_m']:.0f}", "m")
        else: reading(d, LEFT, "CARGO LIFT", f"{max(27.0 + r['HoistJoint.displacement'], 0):.1f}", "m up")
        # ---- right: engines, then power
        if t < self.down + 7:
            x, y = RIGHT-30, 992; big, ring = r["Engines.raptor_level"], r["Engines.landing_level"]
            def dot(px, py, q, level): d.ellipse((px-q, py-q, px+q, py+q), fill=(255, 255, 255, int(60 + 195*min(level*1.4, 1))) if level > 0.02 else (255, 255, 255, 34))
            for k in range(24): a = math.tau*k/24; dot(x + 29*math.cos(a), y + 29*math.sin(a), 2.4, ring)
            for k in range(3): a = math.radians(90 + 120*k); dot(x + 6*math.cos(a), y + 6*math.sin(a), 4.2, big if k == 0 else 0); a += math.pi; dot(x + 16.5*math.cos(a), y + 16.5*math.sin(a), 6.2, 0)
            name, level = ("RAPTOR", big) if big > 0.02 else ("LANDING ENGINES", ring) if ring > 0.02 else ("ENGINES", 0); spaced(d, RIGHT-80, 978, name, 14, GREY, 1.6, "r", "Medium"); spaced(d, RIGHT-80, 1012, f"{100*level:.0f} %" if level else "off", 30, WHITE, 0, "r")
        elif now in ("arrived", "pallet", "clear", "array", "done"):
            spaced(d, RIGHT, 978, "SOLAR POWER", 14, GREY, 1.6, "r", "Medium"); spaced(d, RIGHT, 1012, "kW", 14, GREY, 0.6, "r"); spaced(d, RIGHT-28, 1012, f"{r['Station.power_kw']:.1f}", 30, WHITE, 0, "r")
        # ---- the timeline: one thin line, true to time
        go = self.at(t); d.line((LEFT, 1044, go, 1044), fill=WHITE, width=2)
        for a, n in self.steps:
            if n in MARKS: x = self.at(a); d.ellipse((x-3, 1041, x+3, 1047), fill=WHITE if a <= t else (150, 150, 150, 255))
        d.ellipse((go-5, 1039, go+5, 1049), fill=ORANGE)
        # ---- words in the picture
        def words(a, b, lines):
            if not a <= t <= b: return
            show = min(1, (t-a)/0.8, (b-t)/0.8); m = sheet(); e = Pen(m)
            for y, text, size, gap, fill, weight in lines: spaced(e, LEFT, y, text, size, fill, gap, "l", weight)
            soft = m.getchannel("A").filter(ImageFilter.GaussianBlur(16*Z)).point(lambda v: min(255, int(v*1.8*show))); under = sheet((0, 0, 0, 255)); under.putalpha(soft); m.putalpha(m.getchannel("A").point(lambda v: int(v*show))); g.alpha_composite(under); g.alpha_composite(m)
        words(0.6, 5.4, [(118, "LUNCOSIM", 16, 4, WHITE, "Medium"), (180, "Lunar Starship", 58, -0.5, WHITE, "Regular"), (220, "Landing and first operations", 22, 0.2, GREY, "Regular")])
        words(self.down + 3.2, self.down + 8.6, [(118, "From here the steps follow at once.", 22, 0.2, WHITE, "Regular"), (150, "Real crews would take hours or days.", 22, 0.2, GREY, "Regular")])
        # ---- closing card
        show = min(max((t - (self.end - CARD))/1.2, 0), 1); show = show*show*(3 - 2*show)
        if show > 0:
            m = sheet((0, 0, 0, 226)); e = Pen(m); m.alpha_composite(self.logo, ((W*Z - self.logo.width)//2, 400*Z))
            spaced(e, W/2, 546, "A virtual universe to design real space missions", 27, WHITE, 0.2, "m"); e.line((W/2-28, 590, W/2+28, 590), fill=ORANGE, width=2)
            spaced(e, W/2, 640, "Forces, engines, gas and motion are computed, then drawn. No AI-generated pictures.", 17, (190, 190, 190, 255), 0.3, "m")
            spaced(e, W/2, 672, "Terrain  NASA LROC, LOLA    ·    Music  “Inevitable” by vitalezzz, CC0", 17, (130, 130, 130, 255), 0.3, "m")
            g = Image.blend(g, Image.alpha_composite(g, m), show)
        return g

def main(raw, out, at=""):
    show = Display(raw)
    if at:
        for t in at.split(","):
            pic = subprocess.run(["ffmpeg", "-v", "error", "-ss", t, "-i", raw, "-frames:v", "1", "-vf", f"scale={W*Z}:{H*Z}", "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True, check=True).stdout
            img = Image.frombytes("RGBA", (W*Z, H*Z), pic); img.alpha_composite(show.draw(round(float(t)*30))); img.convert("RGB").save(f"{out}_{float(t):05.1f}.png")
        return
    long = show.end + 1/30; count = len(show.rows)
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W*Z}x{H*Z}", "-r", "30", "-i", "-", "-i", str(MUSIC), "-filter_complex",
        f"[0:v]scale={W*Z}:{H*Z}[p];[p][1:v]overlay=format=auto,fade=t=out:st={long-1.2:.2f}:d=1.2[v];[2:a]atrim=0:{long:.3f},asetpts=PTS-STARTPTS,adelay=1200:all=1,volume=-3.2dB,alimiter=limit=0.84:level=disabled,aresample=48000,afade=t=in:d=0.4,afade=t=out:st={long-4:.2f}:d=4[a]",
        "-map", "[v]", "-map", "[a]", *CODER, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-metadata", "title=Lunar Starship", "-metadata", "comment=Physics simulation in LunCoSim, not AI-generated video. Music: Inevitable by vitalezzz, CC0", "-shortest", out], stdin=subprocess.PIPE)
    from collections import deque
    from multiprocessing import Pool
    try:
      with Pool(4, initializer=lambda s: globals().__setitem__("SHOW", s), initargs=(show,)) as pool:
          ahead = deque()                                     # a frame is 33 MB: never hold more than 12
          for i in range(count):
              ahead.append(pool.apply_async(frame_of, (i,)))
              if len(ahead) == 12: p.stdin.write(ahead.popleft().get(60))
          while ahead: p.stdin.write(ahead.popleft().get(60))
    except BaseException: p.kill(); raise
    p.stdin.close(); assert p.wait() == 0, "ffmpeg failed"
    print("steps:", ", ".join(f"{n} {t:.1f}" for t, n in show.steps))
def frame_of(i): return SHOW.draw(i).tobytes()
if __name__ == "__main__": main(*sys.argv[1:4])
