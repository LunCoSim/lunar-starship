#!/usr/bin/env python3
"""Contact sheet of stills: tools/sheet.py OUT.jpg COLUMNS WIDTH image..."""
import sys
from PIL import Image
out, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = [Image.open(p).convert("RGB") for p in sys.argv[4:]]
h = w*ims[0].height//ims[0].width; s = Image.new("RGB", (n*w, h*((len(ims)+n-1)//n)))
for i, m in enumerate(ims): s.paste(m.resize((w, h), Image.LANCZOS), (i % n*w, i//n*h))
s.save(out, quality=88)
