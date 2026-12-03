#!/usr/bin/env python3
"""Find a print page's offset in the TITUS dk6 stream using the 'i' anchors.

The isolated tooth ('i', ezale) is written as a small U-bowl in the Madan
print -- a single connected component, ~21-25px wide at 300 DPI. The
three-dot dividers are also tiny but have THREE components. Counting
components separates them.

' i' is ~17% of dk6 words, so the pattern of 'i' positions on a page is a
strong alignment signal: for a candidate offset o, the print's i-words
should sit exactly where dk6[o+k] is 'i'.

Usage:
  python find_offset_anchors.py --pages madan-pages/p-007.png ... \
      --dk6-max 5000
"""
import argparse
import json
import os
import sys
from collections import defaultdict

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segment_page import segment_page


def count_components(a):
    """a: boolean ink array. Returns number of 8-connected components."""
    h, w = a.shape
    seen = np.zeros_like(a, dtype=bool)
    n = 0
    for y in range(h):
        for x in range(w):
            if a[y, x] and not seen[y, x]:
                n += 1
                stack = [(y, x)]
                seen[y, x] = True
                while stack:
                    cy, cx = stack.pop()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and a[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                stack.append((ny, nx))
    return n


def page_i_positions(page):
    """Return (n_words, [word_idx of i-candidates]) for one page."""
    im, lines = segment_page(page)
    idx = 0
    i_pos = []
    n = 0
    for line in lines:
        for w in line["words"]:
            ww = w["x1"] - w["x0"]
            hh = w["y1"] - w["y0"]
            if 7 <= ww <= 32 and 15 <= hh <= 50:
                crop = np.array(im.crop((w["x0"], w["y0"], w["x1"], w["y1"])).convert("L")) < 180
                if count_components(crop) in (1, 2):
                    i_pos.append(idx)
            idx += 1
            n += 1
    return n, i_pos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", nargs="+", required=True)
    ap.add_argument("--dk6-max", type=int, default=5000)
    args = ap.parse_args()

    recs = [json.loads(l) for l in
            open("titus-mehraban.jsonl", encoding="utf-8")]
    dk6 = recs[71371:71371 + 25446]
    is_i = [len(r["mehraban"]) == 1 for r in dk6]  # any single-sign word

    # Concatenate pages: word offsets accumulate.
    all_i = []  # global word indices of i-candidates
    base = 0
    total = 0
    for p in args.pages:
        n, i_pos = page_i_positions(p)
        print(f"{p}: {n} words, {len(i_pos)} i-candidates at {i_pos[:20]}")
        all_i.extend(base + k for k in i_pos)
        base += n
        total += n
    print(f"total words: {total}, i-candidates: {len(all_i)} "
          f"({len(all_i)/max(total,1):.1%})")

    # Score offsets: for offset o, print word k -> dk6[o+k].
    # Score = matches - mismatches over the i-candidates.
    best = []
    i_set = set(all_i)
    for o in range(0, args.dk6_max):
        if o + total > len(dk6):
            break
        match = sum(1 for k in all_i if is_i[o + k])
        # also penalise: dk6 i-words inside the window that are NOT in all_i
        expected_i = sum(1 for k in range(total) if is_i[o + k])
        score = match - 0.5 * max(0, expected_i - match)
        best.append((score, match, expected_i, o))
    best.sort(reverse=True)
    print("top offsets (score, matched-i, expected-i, offset):")
    for s, m, e, o in best[:8]:
        print(f"  offset {o}: score {s:.1f}, matched {m}, expected {e}")
        ctx = [dk6[o + k]["translit"] for k in range(min(12, total))]
        print(f"    first words at offset: {ctx}")


if __name__ == "__main__":
    main()
