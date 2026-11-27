"""shared bits for the ascii-cell svgs: palette, glyph ramp, frame rendering.

every piece is a grid of CELL px cells; each cell can have a tile (coloured
square) and a glyph. brightness 0..1 picks both, like the reference video.
"""
import math

CELL = 20
GAP = 2                       # gap between tiles, the grid shows through
BG = "#041011"
GRIDLINE = "#0c1a1c"
BORDER = "#11262a"
RAMP = " .'`:;!toS%X8#@"      # dim -> dense
MONO = "ui-monospace, 'SF Mono', SFMono-Regular, 'JetBrains Mono', Menlo, Consolas, 'Liberation Mono', monospace"
TAU = math.tau

# tile colour stops (brightness -> rgb), sampled from the reference
STOPS = [
    (0.00, (4, 16, 17)),
    (0.22, (2, 29, 37)),
    (0.38, (8, 47, 56)),
    (0.52, (11, 67, 73)),
    (0.64, (45, 92, 98)),
    (0.76, (96, 146, 151)),
    (0.88, (150, 196, 199)),
    (1.00, (206, 236, 238)),
]
GLYPH_ON_BRIGHT = "#082a30"
GLYPH_ON_MID = "#d6f3f5"
GLYPH_ON_DARK = "#7fc4cc"
GLYPH_LOOSE = "#2c7f8a"
GLYPH_FAINT = "#1b4f59"


def hx(rgb):
    return "#%02x%02x%02x" % rgb


def tile_colour(b):
    for (b0, c0), (b1, c1) in zip(STOPS, STOPS[1:]):
        if b <= b1:
            k = (b - b0) / (b1 - b0)
            return tuple(round(a + (z - a) * k) for a, z in zip(c0, c1))
    return STOPS[-1][1]


def h01(*k):
    """deterministic hash -> [0, 1)"""
    n = 0x9E3779B1
    for v in k:
        n = (n ^ (v + 0x7F4A7C15 + (n << 6) + (n >> 2))) & 0xFFFFFFFF
        n = (n * 0x85EBCA6B) & 0xFFFFFFFF
        n ^= n >> 13
    return (n & 0xFFFFFF) / 0x1000000


def smooth(e0, e1, v):
    k = max(0.0, min(1.0, (v - e0) / (e1 - e0)))
    return k * k * (3 - 2 * k)


def fmt(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return s or "0"


def glyph_for(b, c, r, f):
    idx = min(len(RAMP) - 1, 1 + int(b * (len(RAMP) - 1)))
    # neighbouring densities, re-rolled every few frames, so glyphs shimmer
    if idx >= 7 and h01(c, r, f // 3, 7) < 0.45:
        idx = max(7, min(len(RAMP) - 1, idx + (1 if h01(c, r, f // 3, 8) < 0.5 else -1)))
    return RAMP[idx]


def styled(b):
    """brightness -> (tile colour or None, glyph colour)"""
    if b >= 0.3:
        q = round(b * 12) / 12            # quantise tiles so they share paths
        g = GLYPH_ON_BRIGHT if q >= 0.66 else (GLYPH_ON_MID if q >= 0.5 else GLYPH_ON_DARK)
        return hx(tile_colour(q)), g
    return None, (GLYPH_LOOSE if b >= 0.18 else GLYPH_FAINT)


def _tiles_path(cells):
    """row-major cells -> one path with relative moves (much shorter)"""
    cells = sorted(cells, key=lambda p: (p[1], p[0]))
    s = CELL - GAP
    out, px, py = [], None, None
    for c, r in cells:
        x, y = c * CELL + GAP // 2, r * CELL + GAP // 2
        out.append(f"M{x} {y}" if px is None else f"m{x - px} {y - py}")
        out.append(f"h{s}v{s}h-{s}z")
        px, py = x, y
    return "".join(out)


def esc(ch):
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;"}.get(ch, ch)


def cells_svg(items):
    """items: iterable of (col, row, glyph, tile colour or None, glyph colour)"""
    tiles, glyphs = {}, {}
    for c, r, ch, tile, gcol in items:
        if tile:
            tiles.setdefault(tile, []).append((c, r))
        if ch != " ":
            glyphs.setdefault(gcol, {}).setdefault(r, []).append((c * CELL + CELL // 2, ch))
    out = [f'<path fill="{col}" d="{_tiles_path(cells)}"/>' for col, cells in sorted(tiles.items())]
    for col, rows in glyphs.items():
        out.append(f'<g fill="{col}">')
        for r, row in sorted(rows.items()):
            xs = " ".join(str(x) for x, _ in row)
            txt = "".join(esc(ch) for _, ch in row)
            out.append(f'<text x="{xs}" y="{r * CELL + 14.6}">{txt}</text>')
        out.append("</g>")
    return "".join(out)


def field_frame(field, cols, rows, f, threshold=0.07):
    """render one frame of a brightness field(c, r, f) -> 0..1"""
    items = []
    for r in range(rows):
        for c in range(cols):
            b = field(c, r, f)
            if b < threshold:
                continue
            tile, gcol = styled(b)
            items.append((c, r, glyph_for(b, c, r, f), tile, gcol))
    return cells_svg(items)


def document(w, h, frames, fps, label, extra_css="", overlay="", rx=14):
    """wrap frames (list of svg fragments) into a looping svg; one frame -> static"""
    css = extra_css
    if len(frames) > 1:
        loop = len(frames) / fps
        css += f"""
  .f {{ visibility: hidden; animation: show {fmt(loop)}s step-end infinite; }}
  @keyframes show {{ 0% {{ visibility: visible }} {100 / len(frames):.4f}% {{ visibility: hidden }} }}
  @media (prefers-reduced-motion: reduce) {{ .f {{ animation: none; }} .f0 {{ visibility: visible; }} }}
"""
        body = "".join(
            f'<g class="f f{i}" style="animation-delay:{i / fps - loop:.3f}s">{fr}</g>'
            for i, fr in enumerate(frames))
    else:
        body = f"<g>{frames[0]}</g>"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">
<style>{css}</style>
<defs>
  <clipPath id="frame"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
  <pattern id="grid" width="{CELL}" height="{CELL}" patternUnits="userSpaceOnUse">
    <path d="M{CELL} 0V{CELL}H0" fill="none" stroke="{GRIDLINE}" stroke-width="1"/>
  </pattern>
</defs>
<g clip-path="url(#frame)">
  <rect width="{w}" height="{h}" fill="{BG}"/>
  <rect width="{w}" height="{h}" fill="url(#grid)"/>
  <g font-family="{MONO}" font-size="13" font-weight="600" text-anchor="middle">{body}{overlay}</g>
  <rect width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{BORDER}" stroke-width="2"/>
</g>
</svg>
"""
