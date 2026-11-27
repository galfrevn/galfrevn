#!/usr/bin/env python3
"""data card: one hero number drawn with tiles (an LED board on the cell grid),
two secondary numbers in plain type, and the year as a tide of bars.

usage: python3 make_stats.py stats.json out.svg
env:   STATIC=1 -> final frame only, without animation (for previews)
"""
import json
import math
import os
import sys

from asciicells import (CELL, GLYPH_FAINT, RAMP, cells_svg, document,
                        glyph_for, h01, hx, styled, tile_colour)

SRC, OUT = sys.argv[1], sys.argv[2]
STATIC = os.environ.get("STATIC") == "1"
data = json.load(open(SRC))

W, H = 600, 340
COLS, ROWS = W // CELL, H // CELL          # 30 x 17
INTRO, FPS = 14, 16                        # one-shot intro frames
LABEL = "#4f9aa3"
DIM = "#2c6a73"
VALUE = "#cfeff2"
HERO_TILE, HERO_GLYPH = hx(tile_colour(0.9)), hx(tile_colour(0.72))
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()

# 3x5 digits for the led number
FONT = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "001", "001", "001"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    ",": ["0", "0", "0", "0", "1"],
}


def short_date(iso):
    _, m, d = iso[:10].split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]}"


def text(x, y, s, size=12, fill=LABEL, weight=500, anchor="start"):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{s}</text>')


# ---------------------------------------------------------------- hero number as tiles
hero = f"{data['contributions']:,}"
HERO_TOP, HERO_LEFT = 3, 1
hero_cells = []                     # (c, r)
col = HERO_LEFT
for ch in hero:
    glyph = FONT.get(ch)
    if not glyph:
        continue
    for r, row in enumerate(glyph):
        for i, bit in enumerate(row):
            if bit == "1":
                hero_cells.append((col + i, HERO_TOP + r))
    col += len(glyph[0]) + 1
hero_right = col - 1


def hero_items(progress, f):
    items = []
    for c, r in hero_cells:
        # tiles flicker on in a random order, then settle with a little foam-like texture
        if h01(c, r, 21) > progress * 1.2:
            if h01(c, r, f, 22) < 0.35:
                items.append((c, r, RAMP[7 + int(h01(c, r, f, 23) * 8)], None, GLYPH_FAINT))
            continue
        # uniform tiles keep the digits legible; the glyph is a quiet texture on top
        items.append((c, r, glyph_for(0.9, c, r, 0), HERO_TILE, HERO_GLYPH))
    return items


# ---------------------------------------------------------------- the tide: the year in bars
weeks = data["weeks"][-52:]
pairs = [weeks[i] + weeks[i + 1] for i in range(0, len(weeks) - 1, 2)]      # 26 columns
CH_TOP, CH_H = 10, 4
CH_LEFT = HERO_LEFT
peak = max(pairs) or 1


def tide(progress, f):
    items = []
    for i, v in enumerate(pairs):
        c = CH_LEFT + i
        level = math.sqrt(v / peak)
        p = max(0.0, min(1.0, progress * 1.6 - i * 0.025))          # columns rise left to right
        p = 1 - (1 - p) ** 3
        h = math.ceil(level * CH_H * p) if v else 0
        if not h:
            items.append((c, CH_TOP + CH_H - 1, ".", None, GLYPH_FAINT))
            continue
        for j in range(h):
            r = CH_TOP + CH_H - 1 - j
            b = 0.3 + (0.6 * level) * ((j + 1) / h) ** 1.4             # brighter towards the crest
            tile, gcol = styled(b)
            items.append((c, r, glyph_for(b, c, r, f), tile, gcol))
    return items


def frame(i, n):
    prog = i / (n - 1) if n > 1 else 1.0
    return cells_svg(hero_items(prog, i) + tide(prog, i))


# ---------------------------------------------------------------- plain type
x0 = HERO_LEFT * CELL
sx = (hero_right + 3) * CELL
week, stars = data["weeks"][-1], data["stars"]
chart_right = (CH_LEFT + len(pairs)) * CELL
type_layer = "".join([
    text(x0, 38, "contributions in the last year", 13, LABEL),
    text(sx, 90, f"{week:,}", 28, VALUE, 600),
    text(sx, 110, "this week", 12, LABEL),
    text(sx, 148, f"{stars:,}", 28, VALUE, 600),
    text(sx, 168, "stars", 12, LABEL),
    text(x0, (CH_TOP + CH_H) * CELL + 22, "12 months ago", 11, DIM),
    text(chart_right, (CH_TOP + CH_H) * CELL + 22, f"updated {short_date(data['synced'])}", 11, DIM, anchor="end"),
])

scan_w = len(pairs) * CELL
scan = (f'<rect class="scan" x="{CH_LEFT * CELL}" y="{CH_TOP * CELL}" width="{CELL}" height="{CH_H * CELL}" '
        f'fill="#bff4f7" opacity="0"/>')

# the numbers are always drawn (no one-shot intro that could leave them hidden);
# the only motion is a slow sonar sweep over the tide
final = frame(INTRO - 1, INTRO)
if STATIC:
    svg = document(W, H, [final], FPS, "live github stats", overlay=type_layer)
else:
    css = f"""
  .scan {{ animation: sweep 6s steps({len(pairs)}) infinite; }}
  @keyframes sweep {{ 0% {{ transform: translateX(0); opacity: .1 }} 100% {{ transform: translateX({scan_w}px); opacity: .1 }} }}
  @media (prefers-reduced-motion: reduce) {{ .scan {{ animation: none; }} }}
"""
    svg = document(W, H, [final], FPS, "live github stats", extra_css=css, overlay=type_layer + scan)

with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(svg)
print(f"wrote {OUT}: {len(svg.encode()) / 1024:.0f} KB")
