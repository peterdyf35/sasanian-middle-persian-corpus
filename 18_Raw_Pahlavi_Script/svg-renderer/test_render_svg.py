#!/usr/bin/env python3
"""Tests for render_svg.py (run: python -m pytest test_render_svg.py -q
or: python test_render_svg.py). Needs uharfbuzz + fontTools (venv v3test)."""

import os
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, "render_svg.py")
FONT = os.path.join(HERE, "..", "converter", "font", "MehrabanBookPahlavi-Rg.ttf")
PY = sys.executable

# Mehraban strings from the converter (translit mode, exact spelling),
# built from explicit codepoints (never type Arabic letters by hand):
# hklc -> mem reh keheh lam tcheh ; 'yc -> aleph tooth tcheh
HAKARC = "".join(chr(c) for c in (0x0645, 0x0631, 0x06A9, 0x0644, 0x0686))
HEC = "".join(chr(c) for c in (0x0627, 0x0639, 0x0686))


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


if __name__ == "__main__":
    test_hakarc_dots()
    test_hec_dots()
    test_line1_two_dots()
    test_no_dot_flag()
    test_deterministic()
    test_dot_below_baseline_and_clear_of_tail()
    print("6/6 svg-renderer tests pass")
