#!/usr/bin/env python3
"""Run a trained word CRNN on image files; greedy CTC decode.

Usage:
  python predict_crnn.py --ckpt crnn_word_v1.pt --images <dir|list.txt> \
      [--out predictions.jsonl]
Images: PNG word crops. Output: {"file": ..., "text": "<mehraban>"} per line.
"""
import argparse
import json
import os

import torch
from PIL import Image

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_crnn import CRNN, IMG_H, greedy_decode, load_image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()
    torch.set_num_threads(2)
    ck = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    chars = ck["charset"]
    idx2char = {i + 1: c for i, c in enumerate(chars)}
    model = CRNN(len(chars) + 1, hidden=ck.get("hidden", 128))
    model.load_state_dict(ck["state"])
    model.eval()
    if os.path.isdir(args.images):
        files = sorted(f for f in os.listdir(args.images) if f.endswith(".png"))
        paths = [os.path.join(args.images, f) for f in files]
    else:
        paths = [l.strip() for l in open(args.images, encoding="utf-8") if l.strip()]
        files = [os.path.basename(p) for p in paths]
    out = []
    with torch.no_grad():
        for s in range(0, len(paths), args.batch):
            batch = paths[s:s + args.batch]
            imgs = [load_image(p) for p in batch]
            max_w = max(im.shape[1] for im in imgs)
            x = torch.zeros(len(imgs), 1, IMG_H, max_w)
            for i, im in enumerate(imgs):
                x[i, 0, :, : im.shape[1]] = im
            logp = model(x)
            preds = greedy_decode(logp, idx2char)
            for f, p in zip(files[s:s + len(batch)], preds):
                out.append({"file": f, "text": p})
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    else:
        for r in out:
            print(json.dumps(r, ensure_ascii=False))
    print(f"predicted {len(out)} images (ckpt epoch {ck.get('epoch')}, "
          f"val CER {ck.get('val_cer')})", file=sys.stderr)


if __name__ == "__main__":
    main()
