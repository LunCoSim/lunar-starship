#!/usr/bin/env python3
"""The narrator of the teaching film: tools/voiceover.py OUT_DIR. Reads tools/voiceover.json.

The voice is synthetic (MiniMax), made by LunCo's own Hyperdrive workflow through pipeline/story.py of the lunco-marketing
repository, which must lie in $LUNCO_MARKETING. Lines already spoken with the same words are kept and not billed again.
Without that access, put recordings of your own into OUT_DIR as 01.mp3, 02.mp3 ... and run it to check that they fit.
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
def lines(): return json.loads((HERE/"voiceover.json").read_text())["lines"]
def spoken(words):
    """What the voice is sent: "say" in voiceover.json spells words so that it pronounces them right. Subtitles keep the real spelling."""
    for written, say in json.loads((HERE/"voiceover.json").read_text()).get("say", {}).items(): words = words.replace(written, say)
    return words
def plan(folder):
    """(file, start in the film, length, words) of every line; stops when one runs into the next or over its chapter."""
    from explain import SCENES
    import subprocess
    begin, at = {}, 0
    for name, seconds, *_ in SCENES: begin[name] = (at, at+seconds); at += seconds
    out = []; bad = []; free = 0
    for k, (scene, second, words) in enumerate(lines()):
        file = Path(folder)/f"{k+1:02d}.mp3"; long = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(file)], capture_output=True, text=True, check=True).stdout)
        start = begin[scene][0] + second; end = start + long
        if start < free - 0.05: bad.append(f"{file.name} starts {free-start:.1f} s before the line ahead of it ends")
        if end > begin[scene][1] + 0.1: bad.append(f"{file.name} ends {end-begin[scene][1]:.1f} s after its chapter “{scene}”")
        free = end; out.append((file, start, long, words))
    if bad: raise SystemExit("The narration does not fit:\n  " + "\n  ".join(bad))
    return out
def patient(fetch):
    """Downloads are tried again on a weak line; asking for speech is not, because it is paid for each time."""
    import io, time
    def get(what, *a, **k):
        if not isinstance(what, str): return fetch(what, *a, **k)
        for n in range(8):
            try:
                with fetch(what, timeout=40) as r: return io.BytesIO(r.read())
            except OSError:
                if n == 7: raise
                time.sleep(3 + 3*n)
    return get
def main(folder):
    out = Path(folder); out.mkdir(parents=True, exist_ok=True); tool = Path(os.environ.get("LUNCO_MARKETING", ""))/"pipeline"
    if os.environ.get("LUNCO_MARKETING"):
        sys.path.insert(0, str(tool)); import story; story.urllib.request.urlopen = patient(story.urllib.request.urlopen)
        story.hd_voice({"beats": [{"id": f"{k+1:02d}", "line": spoken(words)} for k, (_, _, words) in enumerate(lines())]}, None, out)
    got = plan(out); print(f"{len(got)} lines, {sum(g[2] for g in got):.0f} s of speech")
if __name__ == "__main__": main(sys.argv[1])
