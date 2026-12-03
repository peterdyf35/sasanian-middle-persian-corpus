#!/usr/bin/env python3
"""Segment a Madan print page (300 DPI PNG) into lines, then words.

Method: ink projection profiles (the print is clean, lines well separated).
- Lines: rows with ink, merged across small gaps, split at empty rows.
- Words: within a line band, column projection; gaps wider than
  --word-gap px split words. Non-joining letters make small inner gaps,
  real word gaps are wider; the threshold is tuned on page 7.
- Divider marks (three dots) segment as their own tiny "word" (label ':'
  after OCR); they are filtered at alignment time.

Usage:
  python segment_page.py p-007.png --out-dir seg-p007 [--debug]
Writes seg-p007/lines.json (line boxes + word boxes) and, with --debug,
a *_boxes.png visualisation.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageDraw


def binarize(im, thresh=180):
    a = np.array(im.convert("L"))
    return (a < thresh).astype(np.uint8)  # 1 = ink


def find_runs(mask, min_gap=0):
    """Runs of True in a 1-D boolean array -> [(start, end)]."""
    runs = []
    i = 0
    n = len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    if min_gap and runs:
        merged = [runs[0]]
        for s, e in runs[1:]:
            if s - merged[-1][1] - 1 <= min_gap:
                merged[-1] = (merged[-1][0], e)
            else:
                merged.append((s, e))
        runs = merged
    return runs


def segment_page(path, top_crop=0.19, bottom_crop=0.12, side_crop=0.07,
                 line_gap=6, min_line_h=20, word_gap=18, min_word_w=8,
                 tape_frac=0.40):
    im = Image.open(path)
    W, H = im.size
    x0, x1 = int(W * side_crop), int(W * (1 - side_crop))
    y0, y1 = int(H * top_crop), int(H * (1 - bottom_crop))
    crop = im.crop((x0, y0, x1, y1))
    ink = binarize(crop)
    # Mask tape/repair vertical strips: columns whose ink spans a large
    # fraction of all rows (a continuous vertical edge). Without this the
    # row projection never sees an empty row and all lines merge into one.
    col_frac = ink.mean(axis=0)
    tape_cols = col_frac > tape_frac
    ink_clean = ink.copy()
    ink_clean[:, tape_cols] = 0
    # lines from row projection (on the tape-masked ink).
    # The lines are densely packed: descenders bridge the inter-line space,
    # so no row is ever empty. Split at valleys of the smoothed profile
    # between the line-core peaks instead of at zero-ink rows.
    row_sum = ink_clean.sum(axis=1).astype(float)
    k = 15
    smooth = np.convolve(row_sum, np.ones(k) / k, mode="same")
    # peaks: local max over +-40 rows, above 100 ink px
    peaks = []
    for i in range(len(smooth)):
        lo, hi = max(0, i - 40), min(len(smooth), i + 41)
        if smooth[i] >= smooth[lo:hi].max() and smooth[i] > 100:
            if not peaks or i - peaks[-1] > 60:
                peaks.append(i)
            elif smooth[i] > smooth[peaks[-1]]:
                peaks[-1] = i
    if not peaks:
        return im, []
    bounds = []
    prev = 0
    for a, b in zip(peaks, peaks[1:]):
        bounds.append(prev)
        prev = int(np.argmin(smooth[a:b + 1]) + a)
    bounds.append(prev)
    bounds.append(len(smooth))
    line_rows = [(bounds[i], bounds[i + 1] - 1) for i in range(len(peaks))]
    lines = []
    for (r0, r1) in line_rows:
        if r1 - r0 + 1 < min_line_h:
            continue
        band = ink_clean[r0:r1 + 1, :]
        col_ink = band.sum(axis=0) > 0
        word_cols = find_runs(col_ink, min_gap=0)
        # merge col runs separated by <= word_gap into words
        words = []
        cur = None
        for (c0, c1) in word_cols:
            if cur is None:
                cur = [c0, c1]
            elif c0 - cur[1] - 1 <= word_gap:
                cur[1] = c1
            else:
                words.append(tuple(cur))
                cur = [c0, c1]
        if cur is not None:
            words.append(tuple(cur))
        words = [(c0, c1) for (c0, c1) in words if c1 - c0 + 1 >= min_word_w]
        # Tighten each word box to its own ink rows (the line band spans
        # valley-to-valley, ~110px; the word's ink is only ~60px of it).
        # Without this the word is shrunk to half height when resized to
        # the model's 48px input and the OCR under-reads.
        # (r0/r1/c0/c1 are crop-relative; x0/y0 are the crop offsets.)
        words_out = []
        for (c0, c1) in words:
            col_ink = band[:, c0:c1 + 1].sum(axis=1) > 0
            rows = np.nonzero(col_ink)[0]
            if len(rows) == 0:
                continue
            t0, t1 = int(rows[0]), int(rows[-1])
            words_out.append({
                "x0": c0 + x0, "x1": c1 + x0,
                "y0": max(0, y0 + r0 + t0 - 4),
                "y1": min(H - 1, y0 + r0 + t1 + 4),
            })
        lines.append({
            "y0": r0 + y0, "y1": r1 + y0,
            "words": words_out,
        })
    return im, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--word-gap", type=int, default=18)
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    im, lines = segment_page(args.page, word_gap=args.word_gap)
    print(f"page {args.page}: {len(lines)} lines, "
          f"{sum(len(l['words']) for l in lines)} words")
    for i, l in enumerate(lines):
        print(f"  line {i:2d}: y {l['y0']}-{l['y1']}  {len(l['words'])} words")
    with open(os.path.join(args.out_dir, "lines.json"), "w", encoding="utf-8") as f:
        json.dump(lines, f, ensure_ascii=False, indent=1)
    if args.debug:
        dbg = im.convert("RGB")
        d = ImageDraw.Draw(dbg)
        for l in lines:
            for w in l["words"]:
                d.rectangle([w["x0"], w["y0"], w["x1"], w["y1"]],
                            outline=(255, 0, 0), width=2)
        dbg.save(os.path.join(args.out_dir, "boxes.png"))
        print("debug image:", os.path.join(args.out_dir, "boxes.png"))


if __name__ == "__main__":
    main()
