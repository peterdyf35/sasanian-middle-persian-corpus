#!/usr/bin/env python3
"""Render Mehraban-codepoint text to standalone SVG (font-independent output).

Takes the converter's Mehraban output (a Unicode string of Arabic codepoints,
e.g. from translit_to_book_pahlavi.py --target mehraban) and renders it as
SVG <path> elements taken from the Mehraban font's own glyph outlines
(fontTools), shaped with HarfBuzz (uharfbuzz). The output contains no <text>
and needs no font to view.

Why this exists (2026-12-03): the Mehraban font's tcheh glyph (U+0686,
the 'c'/sadhe sign) has NO dot, while the printed textbook writes 'c' with
a dot below the bowl. No glyph in the font is a bowl with a dot below
(checked: full cmap, all four tcheh positional forms, ss02/ss03, PUA).
So the renderer draws the missing dot itself: a filled ellipse under every
tcheh glyph (--dot, on by default). Joining/form selection still comes from
the font's own shaping data via HarfBuzz in v1; the shaping step is isolated
in shape() so it can later be replaced by explicit Pahlavi joining rules.

Usage:
    render_svg.py [--font FONT.ttf] [--font-size N] [--no-dot]
                  [--dot-dy F] [--dot-rx F] [--dot-ry F]
                  [--no-divider-triangle] [--divider-rx F] [--divider-ry F]
                  [-o OUT.svg] [INPUT_FILE | -]
    INPUT_FILE: UTF-8 file with Mehraban text ('-' = stdin).
    Typical pipe: converter ... --target mehraban | render_svg.py -o out.svg -

Glyphs that cannot be drawn (.notdef) are skipped with a warning on stderr.

Divider (P0-2): a U+003A in the input is drawn by default as three filled
ellipses in a triangle (two above, one below) at the colon glyph's advance
position -- the real printed sentence-end mark, which the Mehraban font
lacks. --no-divider-triangle restores the font's two-dot colon glyph.
Ellipse radii default to the tcheh-dot values (--divider-rx/--divider-ry).
U+2026 is NOT used as a replacement (three horizontal dots != triangle).
"""

import argparse
import sys

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# Glyph names of the tcheh ('c'/sadhe) sign in all its forms.
TCHEH_GLYPHS = {"u0686", "uFB7A", "uFB7B", "uFB7C", "uFB7D"}

# Glyph name of U+003A (colon) in the Mehraban font. The converter emits
# U+003A for '.' / ',' (sentence divider), but the real printed mark is a
# THREE-DOT TRIANGLE (two dots above, one below), verified by 6x zoom of
# the Madan 1911 print (grading/dividers-madan-zoom.png). Mehraban has no
# three-dot glyph, so the renderer draws the triangle itself (P0-2).
COLON_GLYPH = "u003A"


def shape(font_path, text):
    """Shape text with HarfBuzz; return (font, upem, glyphs).

    glyphs: list of dicts in visual order with glyph id, name, x/y offset
    and advance, all in font units.
    """
    font = TTFont(font_path)
    upem = font["head"].unitsPerEm
    glyph_order = font.getGlyphOrder()

    blob = hb.Blob.from_file_path(font_path)
    face = hb.Face(blob)
    hb_font = hb.Font(face)
    hb_font.scale = (upem, upem)

    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.direction = "rtl"
    buf.script = "arab"
    hb.shape(hb_font, buf)

    glyphs = []
    x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gid = info.codepoint
        glyphs.append(
            {
                "gid": gid,
                "name": glyph_order[gid] if gid < len(glyph_order) else ".notdef",
                "x": x + pos.x_offset,
                "y": pos.y_offset,
                "advance": pos.x_advance,
                "cluster": info.cluster,
            }
        )
        x += pos.x_advance
    return font, upem, glyphs, x


def glyph_path_and_bounds(font, name):
    """Return (svg_path_d, (xMin, yMin, xMax, yMax)) for a glyph, or (None, None)."""
    glyph_set = font.getGlyphSet()
    if name not in glyph_set:
        return None, None
    pen = SVGPathPen(glyph_set)
    glyph_set[name].draw(pen)
    d = pen.getCommands()
    bounds_pen = BoundsPen(glyph_set)
    glyph_set[name].draw(bounds_pen)
    return d, bounds_pen.bounds


def glyph_bowl_center_x(font, name):
    """Horizontal centre of the glyph's above-baseline part (the bowl).

    The tcheh glyph's tail descends below the baseline on one side; the
    bounding-box centre sits over the tail, so a dot placed there merges
    with the tail tip. The bowl (the part above the baseline) is where the
    printed dot sits, so the dot goes under its centre. Falls back to the
    bounding-box centre for composite glyphs.
    """
    try:
        glyph = font["glyf"][name]
    except KeyError:
        return None
    if glyph.isComposite():
        return None
    above = [pt[0] for pt in glyph.coordinates if pt[1] >= 0]
    if not above:
        return None
    return sum(above) / len(above)


def colon_dot_centers(font, name):
    """Centres of the two dots of the font's colon glyph, in font units.

    Returns (upper_cx, upper_cy, lower_cx, lower_cy) — the centre of each
    dot's own contour bounding box — or None if the glyph has no usable
    contours (caller falls back to a bounds split). For Mehraban u003A
    the contours give (140.5, 365.0) upper and (140.5, 51.0) lower.
    """
    try:
        glyph = font["glyf"][name]
    except KeyError:
        return None
    if glyph.isComposite():
        return None
    coords = list(glyph.coordinates)
    ends = list(glyph.endPtsOfContours)
    if len(ends) < 2 or not coords:
        return None
    centres = []
    start = 0
    for end in ends:
        pts = coords[start:end + 1]
        start = end + 1
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        centres.append(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0))
    if len(centres) < 2:
        return None
    centres.sort(key=lambda c: c[1], reverse=True)  # highest first
    (ux, uy), (lx, ly) = centres[0], centres[-1]
    return ux, uy, lx, ly


def render(font_path, text, font_size=100.0, dot=True, dot_dy=0.25, dot_rx=0.085, dot_ry=0.07, dot_dx=0.15,
           divider=True, divider_rx=0.085, divider_ry=0.07):
    """Render Mehraban text to an SVG string. Sizes are in em fractions.

    divider: when True (default), a U+003A in the input is NOT drawn with
    the font's two-dot colon glyph; instead three filled ellipses in a
    triangle (two above, one below) are drawn at the glyph's advance
    position, the top pair centred on the upper colon dot's centre and
    the bottom dot on the lower colon dot's centre (P0-2). Ellipse radii
    default to the tcheh-dot values (divider_rx/divider_ry).
    """
    font, upem, glyphs, total_advance = shape(font_path, text)
    k = font_size / upem  # font units -> px

    # Baseline placement: ascender above, descender + dot room below.
    asc = font["hhea"].ascent * k
    desc = font["hhea"].descent * k  # negative
    pad = 0.15 * font_size
    baseline_y = pad + asc
    width = total_advance * k + 2 * pad
    height = pad + asc - desc + dot_dy * font_size + dot_ry * font_size + pad

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width:.2f} {height:.2f}" '
        f'width="{width:.2f}" height="{height:.2f}">',
        f'<desc>Mehraban render (fontTools outlines + HarfBuzz shaping); '
        f"dot below tcheh: {'on' if dot else 'off'}; "
        f"divider triangle: {'on' if divider else 'off'}</desc>",
    ]
    dots = []
    dividers = []
    drawn = 0
    for g in glyphs:
        if g["gid"] == 0:
            print(f"warning: .notdef for cluster {g['cluster']}, skipped", file=sys.stderr)
            continue
        if g["name"] == "u0020":
            continue  # space: advance only, no outline
        ch = text[g["cluster"]] if 0 <= g["cluster"] < len(text) else ""
        if divider and (ch == ":" or g["name"] == COLON_GLYPH):
            # Sentence divider (P0-2): draw the three-dot triangle instead
            # of the font's two-dot colon glyph. Same loop pattern as the
            # tcheh dot: measure the glyph, place ellipses from its geometry.
            d, bounds = glyph_path_and_bounds(font, g["name"])
            centres = colon_dot_centers(font, g["name"])
            if centres is None and bounds is not None:
                # Fallback: split the glyph bounds into upper/lower dots.
                cxb = (bounds[0] + bounds[2]) / 2.0
                span = bounds[3] - bounds[1]
                centres = (cxb, bounds[1] + 0.75 * span, cxb, bounds[1] + 0.25 * span)
            if centres is None:
                print(f"warning: no geometry for divider {g['name']}, skipped", file=sys.stderr)
                continue
            ux, uy, lx, ly = centres
            rx = divider_rx * font_size
            ry = divider_ry * font_size
            cy_top = baseline_y - (g["y"] + uy) * k
            cy_bot = baseline_y - (g["y"] + ly) * k
            cx_mid = pad + (g["x"] + ux) * k
            cx_bot = pad + (g["x"] + lx) * k
            dx = divider_rx * upem * k
            dividers.append(
                f'<g class="divider">'
                f'<ellipse cx="{cx_mid - dx:.2f}" cy="{cy_top:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="#1a1a1a"/>'
                f'<ellipse cx="{cx_mid + dx:.2f}" cy="{cy_top:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="#1a1a1a"/>'
                f'<ellipse cx="{cx_bot:.2f}" cy="{cy_bot:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="#1a1a1a"/>'
                f"</g>"
            )
            continue
        d, bounds = glyph_path_and_bounds(font, g["name"])
        if not d:
            print(f"warning: no outline for {g['name']}, skipped", file=sys.stderr)
            continue
        gx = pad + g["x"] * k
        gy = baseline_y - g["y"] * k
        parts.append(
            f'<path transform="translate({gx:.2f},{gy:.2f}) scale({k:.6f},{-k:.6f})" d="{d}" fill="#1a1a1a"/>'
        )
        drawn += 1
        if dot and g["name"] in TCHEH_GLYPHS and bounds is not None:
            bowl_cx = glyph_bowl_center_x(font, g["name"])
            if bowl_cx is None:
                bowl_cx = (bounds[0] + bounds[2]) / 2.0
            cx = pad + (g["x"] + bowl_cx) * k + dot_dx * font_size
            cy = baseline_y + dot_dy * font_size
            dots.append(
                f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" '
                f'rx="{dot_rx * font_size:.2f}" ry="{dot_ry * font_size:.2f}" fill="#1a1a1a"/>'
            )
    parts.extend(dots)
    parts.extend(dividers)
    parts.append("</svg>")
    return "\n".join(parts) + "\n", {"glyphs": drawn, "dots": len(dots), "dividers": len(dividers)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render Mehraban text to standalone SVG.")
    ap.add_argument("input", nargs="?", default="-", help="UTF-8 file with Mehraban text ('-' = stdin)")
    ap.add_argument("--font", default=None, help="Mehraban TTF (default: converter's bundled font)")
    ap.add_argument("--font-size", type=float, default=100.0)
    ap.add_argument("--no-dot", action="store_true", help="do not draw the dot below tcheh")
    ap.add_argument("--dot-dx", type=float, default=0.15, help="dot horizontal shift from bowl centre, in em")
    ap.add_argument("--dot-dy", type=float, default=0.25, help="dot depth below baseline, in em")
    ap.add_argument("--dot-rx", type=float, default=0.085, help="dot horizontal radius, in em")
    ap.add_argument("--dot-ry", type=float, default=0.07, help="dot vertical radius, in em")
    ap.add_argument("--no-divider-triangle", action="store_true",
                    help="draw U+003A with the font's colon glyph instead of the three-dot triangle")
    ap.add_argument("--divider-rx", type=float, default=0.085,
                    help="divider triangle ellipse horizontal radius, in em (default: tcheh-dot value)")
    ap.add_argument("--divider-ry", type=float, default=0.07,
                    help="divider triangle ellipse vertical radius, in em (default: tcheh-dot value)")
    ap.add_argument("-o", "--out", default=None, help="output SVG file (default: stdout)")
    args = ap.parse_args(argv)

    font_path = args.font
    if font_path is None:
        import os

        here = os.path.dirname(os.path.abspath(__file__))
        font_path = os.path.join(here, "..", "converter", "font", "MehrabanBookPahlavi-Rg.ttf")
        if not os.path.exists(font_path):
            font_path = os.path.join(here, "..", "mehraban-sample", "MehrabanBookPahlavi-Rg.ttf")

    if args.input == "-":
        text = sys.stdin.read()
    else:
        with open(args.input, encoding="utf-8") as fh:
            text = fh.read()
    text = text.strip("\n")

    svg, stats = render(
        font_path,
        text,
        font_size=args.font_size,
        dot=not args.no_dot,
        dot_dy=args.dot_dy,
        dot_rx=args.dot_rx,
        dot_ry=args.dot_ry,
        dot_dx=args.dot_dx,
        divider=not args.no_divider_triangle,
        divider_rx=args.divider_rx,
        divider_ry=args.divider_ry,
    )
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(svg)
    else:
        sys.stdout.write(svg)
    print(f"glyphs={stats['glyphs']} dots={stats['dots']} dividers={stats['dividers']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
