#!/usr/bin/env python3
"""ASCII ocean seen from above: the whole banner is sea, wave fronts rolling
to the right. animated frame by frame in pure SVG.

usage: python3 make_ocean.py out.svg
env:   FRAME=k -> render only frame k, without animation (for previews)
"""
import math
import os
import sys

from asciicells import CELL, TAU, document, field_frame, h01, smooth

OUT = sys.argv[1]
ONLY = os.environ.get("FRAME")

W, H = 1200, 400
COLS, ROWS = W // CELL, H // CELL
FRAMES, FPS = 40, 8

# (amplitude, wavelength px, direction of travel in degrees, cycles per loop, phase)
# integer cycles per loop -> the animation loops without a seam
WAVES = [
    (1.00, 330, 0, 1, 0.0),       # main fronts: crest lines top to bottom, rolling right
    (0.60, 230, -18, 2, 1.3),     # angled sets, so the lines bend and merge
    (0.38, 170, 16, 2, 2.1),
    (0.24, 520, -72, 1, 0.7),     # long cross swell, breaks the lines up along y
    (0.14, 85, 6, 5, 2.9),        # chop
]
AMP = sum(w[0] for w in WAVES)
_W = []
for a, lam, ang, n, ph in WAVES:
    k = TAU / lam
    _W.append((a, k * math.cos(math.radians(ang)), k * math.sin(math.radians(ang)), n, ph))
LIGHT = (-0.55, -0.83)          # light comes from the top left


def sea(X, Y, t):
    """height in [-1, 1] and its gradient"""
    h = gx = gy = 0.0
    for a, kx, ky, n, ph in _W:
        th = kx * X + ky * Y - TAU * n * t + ph
        h += a * math.sin(th)
        c = a * math.cos(th)
        gx += c * kx
        gy += c * ky
    return h / AMP, gx / AMP, gy / AMP


def brightness(c, r, f):
    t = f / FRAMES
    h, gx, gy = sea((c + 0.5) * CELL, (r + 0.5) * CELL, t)
    up = (h + 1) / 2                                    # 0 trough .. 1 crest
    shade = -(gx * LIGHT[0] + gy * LIGHT[1]) * 95       # slopes facing the light
    jitter = h01(c, r, f // 2) - 0.5
    # foam sits on the crests and breaks up into loose bright cells
    foam = smooth(0.62, 0.88, up) * (0.45 + 0.55 * h01(c, r, f // 3, 5))
    b = 0.17 + 0.40 * up ** 1.3 + 0.16 * shade + 0.5 * foam + 0.12 * jitter
    return max(0.0, min(1.0, b))


frames = [int(ONLY)] if ONLY is not None else range(FRAMES)
svg = document(W, H, [field_frame(brightness, COLS, ROWS, f) for f in frames], FPS,
               "the ocean seen from above, rendered in ASCII characters")
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(svg)
print(f"wrote {OUT}: {len(svg.encode()) / 1024:.0f} KB, {len(frames)} frame(s)")
