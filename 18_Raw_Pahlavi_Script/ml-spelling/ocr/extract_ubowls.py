#!/usr/bin/env python3
"""Extract real print U-bowls (isolated tooth, 'i') and dividers from pages.

U-bowl: tiny box (7-32px wide, 15-50px tall), exactly 1 connected
component -> label 'ع' (tooth). Divider: tiny box, 3-4 components ->
label ':' (kept separately; the OCR charset has no ':', so dividers are
for segmentation/alignment evidence only, not for OCR training).

The extraction page set is given explicitly so the eval page (p-007) can
be excluded from training.

Usage:
  python extract_ubowls.py --pages madan-pages/p-008.png ... \
      --out-dir print-ubowls
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segment_page import segment_page
from find_offset_anchors import count_components


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", nargs="+", required=True)
    ap.add_argument("--out-dir", default="print-ubowls")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    manifest = []
    n_ub, n_div = 0, 0
    for p in args.pages:
        im, lines = segment_page(p)
        pg = os.path.splitext(os.path.basename(p))[0]
        idx = 0
        for li, line in enumerate(lines):
            for w in line["words"]:
                ww, hh = w["x1"] - w["x0"], w["y1"] - w["y0"]
                if 7 <= ww <= 32 and 15 <= hh <= 50:
                    crop = im.crop((w["x0"], w["y0"], w["x1"], w["y1"]))
                    a = np.array(crop.convert("L")) < 180
                    nc = count_components(a)
                    if nc == 1:
                        name = f"{pg}-l{li:02d}-w{idx:03d}-ubowl.png"
                        crop.save(os.path.join(args.out_dir, name))
                        manifest.append({"file": name, "text": "ع",
                                         "page": pg, "line": li,
                                         "word": idx})
                        n_ub += 1
                    elif nc in (3, 4):
                        name = f"{pg}-l{li:02d}-w{idx:03d}-divider.png"
                        crop.save(os.path.join(args.out_dir, name))
                        manifest.append({"file": name, "text": ":",
                                         "page": pg, "line": li,
                                         "word": idx})
                        n_div += 1
                idx += 1
    with open(os.path.join(args.out_dir, "manifest.jsonl"), "w",
              encoding="utf-8") as f:
        for r in manifest:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(args.pages)} pages -> {n_ub} U-bowls, {n_div} dividers "
          f"-> {args.out_dir}")


if __name__ == "__main__":
    main()
