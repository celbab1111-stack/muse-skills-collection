#!/usr/bin/env python3
"""Gabungkan foto-foto jadi satu frame grid 3x3 (9 foto) / 2 kolom bila lain.
Foto utuh selalu terlihat: rasio beda diisi latar blur dari foto itu sendiri,
jadi timestamp/lokasi tidak terpotong."""
import sys, os, math
from PIL import Image, ImageOps, ImageFilter

out = sys.argv[1]
paths = sys.argv[2:]
n = len(paths)
cols = 3 if n == 9 else 2
rows = math.ceil(n / cols)
cell_w, cell_h = 1600, 1200
gap = 16
W = cols * cell_w + (cols + 1) * gap
H = rows * cell_h + (rows + 1) * gap
canvas = Image.new("RGB", (W, H), (255, 255, 255))
for i, p in enumerate(paths):
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    print(os.path.basename(p), im.size)
    if abs(im.width / im.height - cell_w / cell_h) < 0.01:
        tile = ImageOps.fit(im, (cell_w, cell_h), method=Image.LANCZOS)
    else:
        tile = ImageOps.fit(im, (cell_w, cell_h), method=Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
        fitted = ImageOps.contain(im, (cell_w, cell_h), method=Image.LANCZOS)
        tile.paste(fitted, ((cell_w - fitted.width) // 2, (cell_h - fitted.height) // 2))
    canvas.paste(tile, (gap + (i % cols) * (cell_w + gap), gap + (i // cols) * (cell_h + gap)))
canvas.save(out, quality=92, subsampling=1, optimize=True)
print(out, canvas.size)
