#!/usr/bin/env python3
"""ASCII jellyfish card: a pulsing bell with oral arms and trailing tentacles,
in the same cell style as the ocean banner.

usage: python3 make_jelly.py out.svg
env:   FRAME=k -> render only frame k, without animation (for previews)
"""
import math
import os
import sys

from asciicells import CELL, TAU, cells_svg, document, glyph_for, h01, smooth, styled

OUT = sys.argv[1]
ONLY = os.environ.get("FRAME")

W, H = 600, 340
COLS, ROWS = W // CELL, H // CELL
FRAMES, FPS = 40, 8
PULSES = 2                       # bell contractions per loop

CENTER = (178, 112)              # bell centre (px)
HEADING = math.radians(-146)     # the dome points up-left, tentacles trail down-right
A = (math.cos(HEADING), math.sin(HEADING))
P = (-A[1], A[0])
RX, RY = 124, 94                 # bell half-width / height (px)

ARMS = [(-0.55, 0.0), (0.0, 1.9), (0.5, 3.6)]                 # (offset, phase)
TENTACLES = [(-0.98, 0.4), (-0.62, 2.2), (-0.2, 5.1), (0.28, 1.1), (0.7, 3.7), (1.0, 2.6)]
WARM_TILE, WARM_GLYPH = "#b27a6c", "#2a100c"
SNOW = [(h01(i, 1) * W, h01(i, 2) * H) for i in range(22)]


def falloff(d, w):
    return max(0.0, 1 - (d / w) ** 2)


def cell(c, r, f):
    """-> (brightness, warm)"""
    t = f / FRAMES
    k = (0.5 - 0.5 * math.cos(TAU * PULSES * t)) ** 1.5       # 0 relaxed .. 1 contracted
    rx, ry = RX * (1 - 0.12 * k), RY * (1 + 0.08 * k)
    cx, cy = CENTER[0] + A[0] * 10 * k, CENTER[1] + A[1] * 10 * k
    X, Y = (c + 0.5) * CELL - cx, (r + 0.5) * CELL - cy
    u, v = X * A[0] + Y * A[1], X * P[0] + Y * P[1]
    jitter = h01(c, r, f // 2) - 0.5

    best, warm = 0.0, False
    # bell
    if u >= 0:
        e = math.hypot(v / rx, u / ry)
        if e <= 1:
            b = 0.62 + 0.26 * (u / ry) + 0.2 * smooth(0.7, 0.98, e)
            gu, gv = (u - 0.32 * ry) / (0.6 * ry), v / (0.6 * rx)
            rg, ang = math.hypot(gu, gv), math.atan2(gv, gu)
            hole = math.exp(-((rg - 0.55) / 0.18) ** 2) * (0.5 + 0.5 * math.cos(4 * ang + 0.4 + 0.6 * k))
            b -= 0.36 * hole
            warm = hole > 0.55 and h01(c, r, f // 4, 3) < 0.55
            best = b + 0.14 * jitter
    elif u >= -0.3 * ry:
        half = rx * (1 + 0.12 * (-u) / (0.3 * ry) * (1 - k))
        if abs(v) <= half:
            best = 0.38 + 0.25 * smooth(0.6, 1.0, abs(v) / half) + 0.15 * jitter

    # oral arms and tentacles hang from the margin and ripple downstream
    s = -(u + 0.22 * ry)
    if s >= 0:
        for off, ph in ARMS:
            L = 320
            if s <= L:
                vc = off * rx * (1 - 0.25 * k) * (1 + 0.55 * s / L) + (3 + 0.09 * s) * math.sin(TAU * (s / 130 - PULSES * t) + ph)
                b = 0.78 * (1 - s / L) ** 0.6 * falloff(abs(v - vc), 32 * (1 - 0.45 * s / L))
                best = max(best, b + 0.12 * jitter * (b > 0))
        for off, ph in TENTACLES:
            L = 440
            if s <= L:
                vc = off * rx * (1 + 0.7 * s / L) + (6 + 0.14 * s) * math.sin(TAU * (s / 160 - PULSES * t) + ph)
                b = 0.42 * (1 - s / L) ** 0.7 * falloff(abs(v - vc), 21)
                best = max(best, b + 0.1 * jitter * (b > 0))

    # marine snow, twinkling
    if best < 0.07:
        for i, (sx, sy) in enumerate(SNOW):
            if int(sx // CELL) == c and int(sy // CELL) == r and h01(i, f // 4, 5) > 0.45:
                best = 0.09 + 0.06 * h01(i, f // 4, 6)
    return max(0.0, min(1.0, best)), warm


def frame(f):
    items = []
    for r in range(ROWS):
        for c in range(COLS):
            b, warm = cell(c, r, f)
            if b < 0.07:
                continue
            tile, gcol = styled(b)
            if warm and tile:
                tile, gcol = WARM_TILE, WARM_GLYPH
            items.append((c, r, glyph_for(b, c, r, f), tile, gcol))
    return cells_svg(items)


frames = [int(ONLY)] if ONLY is not None else range(FRAMES)
svg = document(W, H, [frame(f) for f in frames], FPS, "a jellyfish drifting, rendered in ASCII characters")
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(svg)
print(f"wrote {OUT}: {len(svg.encode()) / 1024:.0f} KB, {len(frames)} frame(s)")
