#!/usr/bin/env python3
"""Usage: python3 build_pixel_font.py font_file output.json"""
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFont

RENDER_SIZE = 1000
CHARACTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ,.:;-_/'+%#@!?()*·"


def ink_runs(image):
    pixels = image.load()
    width, height = image.size
    runs = []
    for row in range(0, height, 3):
        column = 0
        while column < width:
            inked = pixels[column, row] > 127
            start = column
            while column < width and (pixels[column, row] > 127) == inked:
                column += 1
            if start > 0 and column < width:
                runs.append(column - start)
    for column in range(0, width, 3):
        row = 0
        while row < height:
            inked = pixels[column, row] > 127
            start = row
            while row < height and (pixels[column, row] > 127) == inked:
                row += 1
            if start > 0 and row < height:
                runs.append(row - start)
    return runs


def detect_pixel_unit(font):
    sample = Image.new("L", (9000, 1800), 0)
    ImageDraw.Draw(sample).text((200, 1200), "Hamburgefonstiv 0123456789 xkcd", fill=255, font=font, anchor="ls")
    runs = [run for run in ink_runs(sample) if run >= 6]
    candidate = min(runs) + 3.0
    while candidate >= 6:
        misfits = sum(1 for run in runs if round(run / candidate) == 0 or abs(run / candidate - round(run / candidate)) > 0.15)
        if misfits <= 0.03 * len(runs):
            fitted = [run / round(run / candidate) for run in runs if round(run / candidate) > 0]
            return sum(fitted) / len(fitted)
        candidate -= 0.25
    raise SystemExit("no pixel grid found: this does not look like a pixel font")


def glyph_pixels(font, character, unit):
    canvas = Image.new("L", (3000, 3000), 0)
    origin_x, baseline = 600, 2000
    ImageDraw.Draw(canvas).text((origin_x, baseline), character, fill=255, font=font, anchor="ls")
    advance = round(font.getlength(character) / unit)
    bounding_box = canvas.getbbox()
    if not bounding_box:
        return {"advance": advance, "pixels": []}
    first_column = math.floor((bounding_box[0] - origin_x) / unit)
    last_column = math.ceil((bounding_box[2] - origin_x) / unit)
    top_row = math.floor((bounding_box[1] - baseline) / unit)
    bottom_row = math.ceil((bounding_box[3] - baseline) / unit)
    pixels = []
    for row in range(top_row, bottom_row):
        for column in range(first_column, last_column):
            sample_x = int(origin_x + (column + 0.5) * unit)
            sample_y = int(baseline + (row + 0.5) * unit)
            if canvas.getpixel((sample_x, sample_y)) > 127:
                pixels.append([column, row])
    return {"advance": advance, "pixels": pixels}


def main():
    font_file, output_file = sys.argv[1], sys.argv[2]
    font = ImageFont.truetype(font_file, RENDER_SIZE)
    unit = detect_pixel_unit(font)
    glyphs = {character: glyph_pixels(font, character, unit) for character in CHARACTERS}
    cap_height = -min(row for _, row in glyphs["H"]["pixels"])
    x_height = -min(row for _, row in glyphs["x"]["pixels"])
    with open(output_file, "w") as handle:
        json.dump({"capHeight": cap_height, "xHeight": x_height, "glyphs": glyphs}, handle, separators=(",", ":"))
    print(f"{font_file}: unit {unit:.2f}px at {RENDER_SIZE}, cap height {cap_height}, x height {x_height}, "
          f"advance of 'm' {glyphs['m']['advance']}")


main()
