#!/usr/bin/env python3
"""Word spotting: match print word crops against synthetic renders of
candidate TITUS words by image similarity (IoU after ink-normalisation).

Used to find where a print line sits in the TITUS stream when the
positional pairing is in doubt.

Usage:
  python spot_words.py --page madan-pages/p-007.png --line 0 \
      --dk6-start 0 --dk6-n 500 --out spot-line0.json
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segment_page import segment_page
from train_crnn import load_image

FONT = "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/converter/font/MehrabanBookPahlavi-Rg.ttf"
PAPER = (247, 241, 222)
INK = (26, 26, 26)
W = 128  # fixed comparison width


def render_word(text, size=64):
    font = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    tmp = Image.new("RGB", (10, 10))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font, direction="rtl", language="ar")
    w = bbox[2] - bbox[0] + 40
    h = int(size * 1.9)
    img = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(img)
    d.text((20 - bbox[0], int(size * 0.28) - bbox[1]), text, font=font,
           fill=INK, direction="rtl", language="ar")
    return img


def to_vec(tensor):
    """(48, w) ink tensor -> fixed (48, W) binary vector.
    Right-aligned (pad on the left): in RTL the first letter is at the
    right, so the word start aligns across different widths."""
    a = tensor.numpy()
    h, w = a.shape
    if w >= W:
        a = a[:, -W:]
    else:
        pad = np.zeros((h, W - w), dtype=np.float32)
        a = np.concatenate([pad, a], axis=1)
    return (a > 0.35).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", required=True)
    ap.add_argument("--line", type=int, default=0)
    ap.add_argument("--dk6-start", type=int, default=0)
    ap.add_argument("--dk6-n", type=int, default=500)
    ap.add_argument("--out", default="spot-line0.json")
    args = ap.parse_args()

    recs = [json.loads(l) for l in
            open("titus-mehraban.jsonl", encoding="utf-8")]
    dk6 = recs[71371 + args.dk6_start: 71371 + args.dk6_start + args.dk6_n]
    # unique by Mehraban string, keep first index
    seen = {}
    for k, r in enumerate(dk6):
        seen.setdefault(r["mehraban"], (args.dk6_start + k, r["translit"]))
    cands = list(seen.items())  # (mehraban, (idx, trc))
    print(f"{len(cands)} unique candidate words")

    # render candidates
    import io
    cand_vecs = []
    for meh, (idx, trc) in cands:
        img = render_word(meh)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        t = load_image(buf)
        cand_vecs.append(to_vec(t).ravel())
    C = np.stack(cand_vecs)  # (n_cand, 48*W)

    # print words of the requested line
    im, lines = segment_page(args.page)
    line = lines[args.line]
    words = sorted(line["words"], key=lambda w: -w["x0"])
    results = []
    for wi, w in enumerate(words):
        crop = im.crop((w["x0"], w["y0"], w["x1"], w["y1"]))
        buf = io.BytesIO()
        crop.save(buf, format="PNG")
        buf.seek(0)
        t = load_image(buf)
        v = to_vec(t).ravel()
        inter = C @ v
        union = C.sum(axis=1) + v.sum() - inter
        iou = inter / np.maximum(union, 1)
        order = np.argsort(-iou)[:5]
        top = [(cands[j][1][1], cands[j][1][0], round(float(iou[j]), 3))
               for j in order]
        results.append({"word": wi, "x0": w["x0"], "x1": w["x1"],
                        "w": w["x1"] - w["x0"], "top": top})
        print(f"print word {wi} (w={w['x1']-w['x0']}): {top}")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print("->", args.out)


if __name__ == "__main__":
    main()
