#!/usr/bin/env python3
"""Usage: python3 make_stats.py stats.json value_font.json label_font.json output.svg (STATIC=1 renders a still)"""
import json
import math
import os
import sys

from asciicells import CELL, GLYPH_FAINT, cells_svg, document, glyph_for, hx, styled, tile_colour

stats_file, value_font_file, label_font_file, output_file = sys.argv[1:5]
render_still = os.environ.get("STATIC") == "1"
stats = json.load(open(stats_file))
value_font = json.load(open(value_font_file))
label_font = json.load(open(label_font_file))

CARD_WIDTH, CARD_HEIGHT = 600, 340
LABEL_COLOR = "#4f9aa3"
DIM_COLOR = "#2c6a73"
VALUE_COLOR = "#cfeff2"
HERO_TILE_COLOR, HERO_GLYPH_COLOR = hx(tile_colour(0.9)), hx(tile_colour(0.72))
MONTH_NAMES = "jan feb mar apr may jun jul aug sep oct nov dec".split()
HEADING_CAP_HEIGHT, VALUE_CAP_HEIGHT, LABEL_CAP_HEIGHT, FOOTER_CAP_HEIGHT = 11, 30, 9, 8
HERO_TOP_ROW, HERO_LEFT_COLUMN = 3, 1
CHART_TOP_ROW, CHART_HEIGHT_ROWS, CHART_LEFT_COLUMN = 10, 4, 1

HERO_DIGITS = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "001", "001", "001"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    ",": ["0", "0", "0", "0", "1"],
}


def short_date(iso_timestamp):
    _, month, day = iso_timestamp[:10].split("-")
    return f"{int(day)} {MONTH_NAMES[int(month) - 1]}"


def pixel_text(font, text, left, baseline, cap_height, color, anchor="start"):
    glyphs = font["glyphs"]
    pixel_size = cap_height / font["capHeight"]
    lit_columns_by_row = {}
    cursor = 0
    for character in text:
        glyph = glyphs.get(character) or glyphs.get(character.lower()) or glyphs[" "]
        for column, row in glyph["pixels"]:
            lit_columns_by_row.setdefault(row, []).append(cursor + column)
        cursor += glyph["advance"]
    if anchor == "end":
        left -= cursor * pixel_size
    commands = []
    for row, columns in sorted(lit_columns_by_row.items()):
        top = baseline + row * pixel_size
        columns = sorted(set(columns))
        run_start = previous = columns[0]
        for column in columns[1:] + [None]:
            if column is not None and column == previous + 1:
                previous = column
                continue
            run_left, run_width = left + run_start * pixel_size, (previous - run_start + 1) * pixel_size
            commands.append(f"M{run_left:.2f} {top:.2f}h{run_width:.2f}v{pixel_size:.2f}h{-run_width:.2f}z")
            if column is not None:
                run_start = previous = column
    return f'<path fill="{color}" d="{"".join(commands)}"/>'


def label_text(text, left, baseline, cap_height, color, anchor="start"):
    return pixel_text(label_font, text, left, baseline, cap_height, color, anchor)


def hero_cells(number_text):
    cells = []
    column_cursor = HERO_LEFT_COLUMN
    for character in number_text:
        digit_rows = HERO_DIGITS.get(character)
        if not digit_rows:
            continue
        for row_offset, row_bits in enumerate(digit_rows):
            for column_offset, bit in enumerate(row_bits):
                if bit == "1":
                    cells.append((column_cursor + column_offset, HERO_TOP_ROW + row_offset))
        column_cursor += len(digit_rows[0]) + 1
    return cells, column_cursor - 1


def tide_cells(fortnights):
    busiest_fortnight = max(fortnights) or 1
    cells = []
    for index, contributions in enumerate(fortnights):
        column = CHART_LEFT_COLUMN + index
        level = math.sqrt(contributions / busiest_fortnight)
        height = math.ceil(level * CHART_HEIGHT_ROWS) if contributions else 0
        if not height:
            cells.append((column, CHART_TOP_ROW + CHART_HEIGHT_ROWS - 1, ".", None, GLYPH_FAINT))
            continue
        for step in range(height):
            row = CHART_TOP_ROW + CHART_HEIGHT_ROWS - 1 - step
            brightness = 0.3 + (0.6 * level) * ((step + 1) / height) ** 1.4
            tile, glyph_color = styled(brightness)
            cells.append((column, row, glyph_for(brightness, column, row, 0), tile, glyph_color))
    return cells


hero, hero_right_column = hero_cells(f"{stats['contributions']:,}")
recent_weeks = stats["weeks"][-52:]
fortnights = [recent_weeks[index] + recent_weeks[index + 1] for index in range(0, len(recent_weeks) - 1, 2)]
grid_layer = cells_svg(
    [(column, row, glyph_for(0.9, column, row, 0), HERO_TILE_COLOR, HERO_GLYPH_COLOR) for column, row in hero]
    + tide_cells(fortnights)
)

content_left = HERO_LEFT_COLUMN * CELL
side_column_left = (hero_right_column + 3) * CELL
chart_right = (CHART_LEFT_COLUMN + len(fortnights)) * CELL
footer_baseline = (CHART_TOP_ROW + CHART_HEIGHT_ROWS) * CELL + 24
type_layer = "".join([
    label_text("contributions in the last year", content_left, 38, HEADING_CAP_HEIGHT, LABEL_COLOR),
    pixel_text(value_font, f"{stats['weeks'][-1]:,}", side_column_left, 92, VALUE_CAP_HEIGHT, VALUE_COLOR),
    label_text("this week", side_column_left, 112, LABEL_CAP_HEIGHT, LABEL_COLOR),
    pixel_text(value_font, f"{stats['stars']:,}", side_column_left, 152, VALUE_CAP_HEIGHT, VALUE_COLOR),
    label_text("stars", side_column_left, 172, LABEL_CAP_HEIGHT, LABEL_COLOR),
    label_text("12 months ago", content_left, footer_baseline, FOOTER_CAP_HEIGHT, DIM_COLOR),
    label_text(f"updated {short_date(stats['synced'])}", chart_right, footer_baseline, FOOTER_CAP_HEIGHT, DIM_COLOR, "end"),
])

sweep_width = len(fortnights) * CELL
sweep = (f'<rect class="scan" x="{CHART_LEFT_COLUMN * CELL}" y="{CHART_TOP_ROW * CELL}" width="{CELL}" '
         f'height="{CHART_HEIGHT_ROWS * CELL}" fill="#bff4f7" opacity="0"/>')
sweep_css = f"""
  .scan {{ animation: sweep 6s steps({len(fortnights)}) infinite; }}
  @keyframes sweep {{ 0% {{ transform: translateX(0); opacity: .1 }} 100% {{ transform: translateX({sweep_width}px); opacity: .1 }} }}
  @media (prefers-reduced-motion: reduce) {{ .scan {{ animation: none; }} }}
"""

if render_still:
    svg = document(CARD_WIDTH, CARD_HEIGHT, [grid_layer], 1, "live github stats", overlay=type_layer)
else:
    svg = document(CARD_WIDTH, CARD_HEIGHT, [grid_layer], 1, "live github stats", extra_css=sweep_css,
                   overlay=type_layer + sweep)

with open(output_file, "w", encoding="utf-8") as handle:
    handle.write(svg)
print(f"wrote {output_file}: {len(svg.encode()) / 1024:.0f} KB")
