#!/usr/bin/env python3
"""Extract OCR words from a Madan page and align them with the TITUS
dk6 word stream (heuristic Mehraban spellings) to measure real-print
word accuracy.

Steps:
  1. segment_page -> lines + word boxes (reading order: lines top-down,
     words right-to-left within a line)
  2. crop each word box (with a small pad), filter tape-edge artifacts
     (very tall/narrow boxes, or boxes at the far right edge)
  3. predict_crnn on the crops
  4. align OCR Mehraban sequence vs expected dk6 Mehraban sequence with
     difflib; report exact-match rate, CER, and the first mismatches.

Usage:
  python extract_page.py madan-pages/p-007.png --ckpt crnn_word_v1.pt \
      --out extract-p007.json [--start-word 0]
--start-word: index into the dk6 stream where this page's text begins
  (page 7 starts at 0; later pages continue from the previous page's end).
"""
import argparse
import json
import os
import sys
import tempfile

import difflib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segment_page import segment_page
from PIL import Image

ROOT = "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus"
OCR = os.path.join(ROOT, "18_Raw_Pahlavi_Script/ml-spelling/ocr")


def expected_mehraban():
    titus = {}
    for ln in open(os.path.join(OCR, "titus-mehraban.jsonl"), encoding="utf-8"):
        r = json.loads(ln)
        titus[r["translit"]] = r["mehraban"]
    dk6 = []
    for w in open(os.path.join(OCR, "dk6-words.txt"), encoding="utf-8").read().splitlines():
        w = w.replace("č", "c").replace("ǰ", "j").strip("()")
        if w and w in titus:
            dk6.append((w, titus[w].replace(":", "")))
    return dk6


def lev(a, b):
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * lb
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[lb]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start-word", type=int, default=0)
    ap.add_argument("--word-gap", type=int, default=18)
    args = ap.parse_args()

    im, lines = segment_page(args.page, word_gap=args.word_gap)
    W, H = im.size
    # reading order: words right-to-left within each line
    crops, meta = [], []
    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        for li, line in enumerate(lines):
            words = sorted(line["words"], key=lambda w: -w["x0"])
            for wi, w in enumerate(words):
                bw, bh = w["x1"] - w["x0"], w["y1"] - w["y0"]
                # filter tape-edge / margin artifacts
                if bh / max(1, bw) > 3.0 or w["x0"] > 0.88 * W:
                    continue
                pad = 6
                box = (max(0, w["x0"] - pad), max(0, w["y0"] - pad),
                       min(W, w["x1"] + pad), min(H, w["y1"] + pad))
                crop = im.crop(box).convert("RGB")
                # paper background: paste on aged-paper colour (matches training)
                bg = Image.new("RGB", crop.size, (247, 241, 222))
                bg.paste(crop, (0, 0))
                fn = f"p{li:02d}w{wi:02d}.png"
                bg.save(os.path.join(td, fn))
                crops.append(fn)
                meta.append({"line": li, "word": wi, "box": [w["x0"], w["y0"], w["x1"], w["y1"]]})
        # run OCR via predict script (subprocess, keeps this script light)
        import subprocess
        pred_path = os.path.join(td, "pred.jsonl")
        subprocess.run([sys.executable, os.path.join(OCR, "predict_crnn.py"),
                        "--ckpt", args.ckpt, "--images", td,
                        "--out", pred_path], check=True,
                       stdout=subprocess.DEVNULL)
        preds = {}
        for ln in open(pred_path, encoding="utf-8"):
            r = json.loads(ln)
            preds[r["file"]] = r["text"].replace(":", "")
    ocr_seq = [preds.get(c, "") for c in crops]

    dk6 = expected_mehraban()
    exp = dk6[args.start_word:args.start_word + len(ocr_seq) + 40]
    exp_meh = [m for _, m in exp]
    exp_trc = [t for t, _ in exp]

    sm = difflib.SequenceMatcher(a=ocr_seq, b=exp_meh, autojunk=False)
    exact = sum(1 for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag == "equal"
                for _ in range(i2 - i1))
    cer_num = sum(lev(ocr_seq[i], exp_meh[j])
                  for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag == "equal"
                  for i, j in zip(range(i1, i2), range(j1, j2)))
    cer_den = sum(max(1, len(exp_meh[j]))
                  for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag == "equal"
                  for j in range(j1, j2))
    result = {
        "page": args.page,
        "lines": len(lines),
        "ocr_words": len(ocr_seq),
        "expected_window": len(exp_meh),
        "aligned_exact": exact,
        "word_acc": round(exact / max(1, len(ocr_seq)), 4),
        "aligned_cer": round(cer_num / max(1, cer_den), 4) if cer_den else None,
        "opcodes": [(t, i1, i2, j1, j2) for t, i1, i2, j1, j2 in sm.get_opcodes()],
        "ocr": ocr_seq,
        "expected_trc": exp_trc,
        "expected_meh": exp_meh,
        "meta": meta,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"page {args.page}: {len(lines)} lines, {len(ocr_seq)} OCR words, "
          f"aligned exact {exact}/{len(ocr_seq)} = {result['word_acc']:.1%}, "
          f"aligned CER {result['aligned_cer']}")
    # show first mismatches
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            print(f"  {tag}: ocr[{i1}:{i2}]={ocr_seq[i1:i2]} "
                  f"exp[{j1}:{j2}]={list(zip(exp_trc[j1:j2], exp_meh[j1:j2]))}")


if __name__ == "__main__":
    main()
