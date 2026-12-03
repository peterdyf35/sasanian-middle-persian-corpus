#!/usr/bin/env python3
"""Render word images with augmentation variants (v2).

Each word is rendered K times with randomized:
  - font size in {56, 64, 72}   (scale robustness vs the print)
  - dilation via MinFilter(3) with p=0.4  (bolder strokes, like the print)
  - Gaussian blur radius 0.3-0.9, rotation +-0.5 deg, vertical jitter
Background: aged paper; ink near-black. RTL via libraqm.

Usage:
  python render_words_v2.py --words words-train.jsonl --out-dir words-train-v2 \
      --variants 4 [--seed 7]
"""
import argparse
import json
import os
import random

from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/converter/font/MehrabanBookPahlavi-Rg.ttf"
PAPER = (247, 241, 222)
INK = (26, 26, 26)
SIZES = (56, 64, 72)


def render_one(text, size, rng):
    font = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    tmp = Image.new("RGB", (10, 10))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font, direction="rtl", language="ar")
    w = bbox[2] - bbox[0] + 40
    h = int(size * 1.9)
    img = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(img)
    y = int(size * 0.28) + rng.randint(-3, 3)
    d.text((20 - bbox[0], y - bbox[1]), text, font=font, fill=INK,
           direction="rtl", language="ar")
    if rng.random() < 0.4:
        img = img.filter(ImageFilter.MinFilter(3))  # thicker strokes
    if rng.random() < 0.7:
        img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.3, 0.9)))
    ang = rng.uniform(-0.5, 0.5)
    if abs(ang) > 0.05:
        img = img.rotate(ang, resample=Image.BICUBIC, fillcolor=PAPER)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--variants", type=int, default=4)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    rng = random.Random(args.seed)
    recs = [json.loads(l) for l in open(args.words, encoding="utf-8")]
    manifest = []
    for r in recs:
        for v in range(args.variants):
            size = rng.choice(SIZES)
            img = render_one(r["text"], size, rng)
            name = f"{r['id']}v{v}.png"
            img.save(os.path.join(args.out_dir, name))
            manifest.append({"id": f"{r['id']}v{v}", "file": name,
                             "text": r["label"]})
    with open(os.path.join(args.out_dir, "manifest.jsonl"), "w", encoding="utf-8") as f:
        for m in manifest:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    print(f"rendered {len(manifest)} word images ({len(recs)} words x "
          f"{args.variants}) -> {args.out_dir}")


if __name__ == "__main__":
    main()
