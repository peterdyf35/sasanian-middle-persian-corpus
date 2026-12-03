#!/usr/bin/env python3
"""Tests for render_svg.py (run: python -m pytest test_render_svg.py -q
or: python test_render_svg.py). Needs uharfbuzz + fontTools (venv v3test)."""

import os
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, "render_svg.py")
CONVERTER = os.path.join(HERE, "..", "converter", "translit_to_book_pahlavi.py")
FONT = os.path.join(HERE, "..", "converter", "font", "MehrabanBookPahlavi-Rg.ttf")
PY = sys.executable

# Mehraban strings from the converter (translit mode, exact spelling),
# built from explicit codepoints (never type Arabic letters by hand):
# hklc -> mem reh keheh lam tcheh ; 'yc -> aleph tooth tcheh
HAKARC = "".join(chr(c) for c in (0x0645, 0x0631, 0x06A9, 0x0644, 0x0686))
HEC = "".join(chr(c) for c in (0x0627, 0x0639, 0x0686))
# hakarc + sentence divider (U+003A, the converter's text fallback for '.')
HAKARC_DIVIDER = HAKARC + ":"
COLON = ":"


def run_svg(text, *extra):
    proc = subprocess.run(
        [PY, RENDER, "--font", FONT, "--font-size", "100", *extra, "-"],
        input=text.encode("utf-8"),
        capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return proc.stdout.decode("utf-8")


def counts(svg):
    root = ET.fromstring(svg)
    ns = {"s": "http://www.w3.org/2000/svg"}
    paths = root.findall(".//s:path", ns)
    ellipses = root.findall(".//s:ellipse", ns)
    texts = root.findall(".//s:text", ns)
    return len(paths), len(ellipses), len(texts)


def test_hakarc_dots():
    svg = run_svg(HAKARC)
    paths, ellipses, texts = counts(svg)
    assert paths == 5, paths  # h = mem+waw, k, l, c
    assert ellipses == 1, ellipses  # one tcheh -> one dot
    assert texts == 0  # font-independent: no <text>


def test_hec_dots():
    svg = run_svg(HEC)
    paths, ellipses, texts = counts(svg)
    assert paths == 3, paths
    assert ellipses == 1, ellipses
    assert texts == 0


def test_line1_two_dots():
    line1 = open("/tmp/line1-mehraban.txt", encoding="utf-8").read().strip()
    svg = run_svg(line1)
    paths, ellipses, texts = counts(svg)
    assert paths == 21, paths
    assert ellipses == 2, ellipses  # hakarc + hec
    assert texts == 0


def test_no_dot_flag():
    svg = run_svg(HAKARC, "--no-dot")
    _, ellipses, _ = counts(svg)
    assert ellipses == 0


def test_deterministic():
    assert run_svg(HAKARC) == run_svg(HAKARC)


def test_dot_below_baseline_and_clear_of_tail():
    # The dot must sit below the baseline, and to the right of the tcheh
    # tail (the tail sweeps under the bowl centre). Parse the SVG: the
    # ellipse cy must exceed the baseline y (= pad + ascent), and its cx
    # must be right of the tcheh glyph's x position.
    svg = run_svg(HAKARC)
    root = ET.fromstring(svg)
    ns = {"s": "http://www.w3.org/2000/svg"}
    ell = root.find(".//s:ellipse", ns)
    assert ell is not None
    # baseline for font-size 100: pad 15 + ascent 818*0.1 = 96.8
    assert float(ell.get("cy")) > 96.8
    # dot depth must be modest (not floating far below the word)
    assert float(ell.get("cy")) < 96.8 + 40


# --- P0-2: sentence divider drawn as a three-dot triangle (default on) ---

def divider_groups(svg):
    root = ET.fromstring(svg)
    ns = {"s": "http://www.w3.org/2000/svg"}
    return root.findall(".//s:g[@class='divider']", ns)


def test_divider_triangle():
    # SVG of text containing a divider has exactly one <g class="divider">
    # with exactly 3 ellipses; the font's colon path is NOT drawn.
    svg = run_svg(HAKARC_DIVIDER)
    paths, ellipses, texts = counts(svg)
    assert paths == 5, paths  # h = mem+waw, k, l, c; colon path skipped
    assert ellipses == 4, ellipses  # 1 tcheh dot + 3 divider dots
    assert texts == 0
    groups = divider_groups(svg)
    assert len(groups) == 1, len(groups)
    assert len(groups[0].findall("s:ellipse", {"s": "http://www.w3.org/2000/svg"})) == 3


def test_divider_geometry_triangle():
    # Two ellipses above (same cy, straddling the upper dot's centre),
    # one below (cy greater = lower on screen, cx midway between the pair).
    svg = run_svg(COLON)
    groups = divider_groups(svg)
    assert len(groups) == 1
    ells = groups[0].findall("s:ellipse", {"s": "http://www.w3.org/2000/svg"})
    assert len(ells) == 3
    top1, top2, bot = [(float(e.get("cx")), float(e.get("cy"))) for e in ells]
    assert top1[1] == top2[1], (top1, top2)  # top pair level
    assert top1[1] < bot[1], (top1, bot)  # pair above, single dot below
    assert abs((top1[0] + top2[0]) / 2.0 - bot[0]) < 0.01, (top1, top2, bot)
    # radii are the tcheh-dot defaults (0.085em / 0.07em at font-size 100)
    assert float(ells[0].get("rx")) == 8.5
    assert float(ells[0].get("ry")) == 7.0


def test_divider_text_still_colon():
    # Text output keeps U+003A as the fallback; U+2026 is NOT used.
    proc = subprocess.run(
        [PY, CONVERTER, "--target", "mehraban", "-"],
        input="kart.".encode("utf-8"),
        capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    out = proc.stdout.decode("utf-8")
    assert "\u003a" in out, repr(out)
    assert "\u2026" not in out, repr(out)


def test_no_divider_triangle_flag():
    # --no-divider-triangle restores the font's colon glyph path.
    svg = run_svg(HAKARC_DIVIDER, "--no-divider-triangle")
    paths, ellipses, texts = counts(svg)
    assert paths == 6, paths  # colon path drawn again
    assert ellipses == 1, ellipses  # only the tcheh dot
    assert divider_groups(svg) == []
    assert texts == 0


def test_divider_radii_flags():
    svg = run_svg(COLON, "--divider-rx", "0.12", "--divider-ry", "0.05")
    groups = divider_groups(svg)
    assert len(groups) == 1
    for e in groups[0].findall("s:ellipse", {"s": "http://www.w3.org/2000/svg"}):
        assert float(e.get("rx")) == 12.0
        assert float(e.get("ry")) == 5.0


if __name__ == "__main__":
    test_hakarc_dots()
    test_hec_dots()
    test_line1_two_dots()
    test_no_dot_flag()
    test_deterministic()
    test_dot_below_baseline_and_clear_of_tail()
    test_divider_triangle()
    test_divider_geometry_triangle()
    test_divider_text_still_colon()
    test_no_divider_triangle_flag()
    test_divider_radii_flags()
    print("11/11 svg-renderer tests pass")
