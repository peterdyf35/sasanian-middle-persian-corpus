#!/usr/bin/env python3
"""Render synthetic Book Pahlavi line images from Mehraban-codepoint text.

Uses PIL + libraqm (system python3) with the Mehraban font, so shaping
(positional forms, ligatures, RTL) matches what the converter produces.
Output: PNG line images + a Kraken-friendly transcription list.

Usage:
  python3 render_lines.py --lines lines.jsonl --out-dir out/ [--font-size 64]
lines.jsonl: one JSON per line: {"id": ..., "text": "<mehraban string>", "label": "<mehraban string>"}
"""
import argparse
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/converter/font/MehrabanBookPahlavi-Rg.ttf"
PAPER = (247, 241, 222)   # aged paper
INK = (26, 26, 26)


def render_line(text, font, size, seed=None):
    rng = random.Random(seed)
    # measure
    tmp = Image.new("RGB", (10, 10))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font, direction="rtl", language="ar")
    w = bbox[2] - bbox[0] + 40
    h = int(size * 1.9)
    img = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(img)
    # slight vertical jitter so the baseline is not pixel-identical every line
    y = int(size * 0.28) + rng.randint(-2, 2)
    d.text((20 - bbox[0], y - bbox[1]), text, font=font, fill=INK,
           direction="rtl", language="ar")
    # light degradation: blur + rotation
    if rng.random() < 0.7:
        img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.3, 0.8)))
    ang = rng.uniform(-0.4, 0.4)
    if abs(ang) > 0.05:
        img = img.rotate(ang, resample=Image.BICUBIC, fillcolor=PAPER)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--font-size", type=int, default=64)
    ap.add_argument("--seed", type=int, default=1234)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    font = ImageFont.truetype(FONT, args.font_size, layout_engine=ImageFont.Layout.RAQM)
    rng = random.Random(args.seed)
    manifest = []
    with open(args.lines, encoding="utf-8") as f:
        for i, ln in enumerate(f):
            rec = json.loads(ln)
            img = render_line(rec["text"], font, args.font_size, seed=rng.randint(0, 10**9))
            name = f"{rec['id']}.png"
            img.save(os.path.join(args.out_dir, name))
            manifest.append({"id": rec["id"], "file": name, "text": rec["label"]})
    with open(os.path.join(args.out_dir, "manifest.jsonl"), "w", encoding="utf-8") as f:
        for m in manifest:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    print(f"rendered {len(manifest)} lines -> {args.out_dir}")


if __name__ == "__main__":
    main()
