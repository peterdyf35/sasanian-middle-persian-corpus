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
                  [-o OUT.svg] [INPUT_FILE | -]
    INPUT_FILE: UTF-8 file with Mehraban text ('-' = stdin).
    Typical pipe: converter ... --target mehraban | render_svg.py -o out.svg -

Glyphs that cannot be drawn (.notdef) are skipped with a warning on stderr.
"""

import argparse
import sys

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# Glyph names of the tcheh ('c'/sadhe) sign in all its forms.
TCHEH_GLYPHS = {"u0686", "uFB7A", "uFB7B", "uFB7C", "uFB7D"}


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


def render(font_path, text, font_size=100.0, dot=True, dot_dy=0.25, dot_rx=0.085, dot_ry=0.07, dot_dx=0.15):
    """Render Mehraban text to an SVG string. Sizes are in em fractions."""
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
        f"dot below tcheh: {'on' if dot else 'off'}</desc>",
    ]
    dots = []
    drawn = 0
    for g in glyphs:
        if g["gid"] == 0:
            print(f"warning: .notdef for cluster {g['cluster']}, skipped", file=sys.stderr)
            continue
        if g["name"] == "u0020":
            continue  # space: advance only, no outline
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
    parts.append("</svg>")
    return "\n".join(parts) + "\n", {"glyphs": drawn, "dots": len(dots)}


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
    )
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(svg)
    else:
        sys.stdout.write(svg)
    print(f"glyphs={stats['glyphs']} dots={stats['dots']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
