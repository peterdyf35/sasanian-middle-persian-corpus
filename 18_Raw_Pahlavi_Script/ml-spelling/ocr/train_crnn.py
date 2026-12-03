#!/usr/bin/env python3
"""Word-level CRNN (CNN + BiLSTM + CTC) for Book Pahlavi, trained on
synthetic Mehraban renders. CPU-only, no numpy-free tricks needed.

Labels are Mehraban-codepoint strings (one word per image). Charset is
built from the training labels and saved with the checkpoint.

Usage:
  python train_crnn.py --train-dir words-train --val-dir words-val \
      --epochs 25 --batch 32 --out crnn_word_v1.pt
"""
import argparse
import json
import math
import os
import random
import time

import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

IMG_H = 48


def load_manifest(d):
    recs = []
    with open(os.path.join(d, "manifest.jsonl"), encoding="utf-8") as f:
        for ln in f:
            recs.append(json.loads(ln))
    return recs


INK_FRAC = 0.66  # target ink-height fraction after normalisation


def load_image(path, augment=False, rng=None):
    """Load a word image, normalised to a fixed ink-height fraction.

    The raw renders put the ink in only ~43% of the frame height while a
    tight crop of the real print fills ~87% -- the model therefore sees
    print glyphs at ~2x the training scale and over-segments them.
    Normalising both domains to the same ink fraction removes that gap.
    Steps: tight-crop to the ink bbox, pad vertically with paper so the
    ink occupies INK_FRAC of the height, resize to IMG_H.
    """
    import numpy as np
    im = Image.open(path).convert("L")
    a = np.array(im)
    ink = a < 180
    rows = np.nonzero(ink.any(axis=1))[0]
    cols = np.nonzero(ink.any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        arr = np.zeros((IMG_H, 8), dtype="float32")
        return torch.from_numpy(arr)
    r0, r1 = max(0, rows[0] - 2), min(a.shape[0] - 1, rows[-1] + 2)
    c0, c1 = max(0, cols[0] - 2), min(a.shape[1] - 1, cols[-1] + 2)
    crop = Image.fromarray(a[r0:r1 + 1, c0:c1 + 1])
    ink_h = r1 - r0 + 1
    total_h = int(round(ink_h / INK_FRAC))
    pad_top = (total_h - ink_h) // 2
    pad_bot = total_h - ink_h - pad_top
    canvas = Image.new("L", (crop.size[0] + 8, total_h), 255)
    canvas.paste(crop, (4, pad_top))
    w, h = canvas.size
    if augment and rng is not None:
        # horizontal stretch/squeeze: teaches aspect robustness
        # (the print face is wider relative to its height than Mehraban)
        f = rng.uniform(0.7, 1.5)
        w = max(8, int(round(w * f)))
        canvas = canvas.resize((w, h), Image.LANCZOS)
    nw = max(8, int(round(w * IMG_H / h)))
    canvas = canvas.resize((nw, IMG_H), Image.LANCZOS)
    arr = torch.from_numpy(np.array(canvas, dtype="float32") / 255.0)
    return 1.0 - arr  # ink = 1, paper = 0


class WidthBucketSampler(torch.utils.data.Sampler):
    """Batches of similar-width images (less padding waste), batch order shuffled.

    Widths are read once at init from the PNG headers.
    """

    def __init__(self, dataset, batch_size, seed=0):
        self.batch_size = batch_size
        widths = []
        for r in dataset.recs:
            with Image.open(os.path.join(dataset.dir, r["file"])) as im:
                widths.append(im.size[0])
        self.widths = widths
        self.seed = seed
        self.epoch = 0

    def __iter__(self):
        rng = random.Random(self.seed + self.epoch)
        self.epoch += 1
        idx = list(range(len(self.widths)))
        rng.shuffle(idx)
        # sort within windows of 32 batches -> similar widths per batch
        win = self.batch_size * 32
        out = []
        for s in range(0, len(idx), win):
            chunk = sorted(idx[s:s + win], key=lambda i: self.widths[i])
            for b in range(0, len(chunk), self.batch_size):
                out.append(chunk[b:b + self.batch_size])
        rng.shuffle(out)
        return iter(out)

    def __len__(self):
        return (len(self.widths) + self.batch_size - 1) // self.batch_size


class WordData(torch.utils.data.Dataset):
    def __init__(self, d, char2idx, augment=False):
        self.dir = d
        self.recs = load_manifest(d)
        self.char2idx = char2idx
        self.augment = augment
        self.rng = random.Random(1234)

    def __len__(self):
        return len(self.recs)

    def __getitem__(self, i):
        r = self.recs[i]
        img = load_image(os.path.join(self.dir, r["file"]),
                         augment=self.augment, rng=self.rng if self.augment else None)
        tgt = torch.tensor([self.char2idx[c] for c in r["text"]], dtype=torch.long)
        return img, tgt


def collate(batch):
    imgs, tgts = zip(*batch)
    max_w = max(im.shape[1] for im in imgs)
    B = len(imgs)
    x = torch.zeros(B, 1, IMG_H, max_w)
    in_lens = []
    for i, im in enumerate(imgs):
        x[i, 0, :, : im.shape[1]] = im
        in_lens.append((im.shape[1] // 2) // 2)
    y = torch.cat(tgts)
    y_lens = torch.tensor([len(t) for t in tgts], dtype=torch.long)
    return x, y, torch.tensor(in_lens, dtype=torch.long), y_lens


class CRNN(nn.Module):
    def __init__(self, nclass, hidden=128):
        super().__init__()
        self.cnn = nn.Sequential(
            nn.Conv2d(1, 24, 3, padding=1), nn.BatchNorm2d(24), nn.ReLU(True),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(24, 48, 3, padding=1), nn.BatchNorm2d(48), nn.ReLU(True),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(48, 96, 3, padding=1), nn.BatchNorm2d(96), nn.ReLU(True),
            nn.MaxPool2d((2, 1)),
            nn.Conv2d(96, 96, 3, padding=1), nn.BatchNorm2d(96), nn.ReLU(True),
        )
        self.rnn = nn.LSTM(96 * 6, hidden, num_layers=2, bidirectional=True,
                           dropout=0.2, batch_first=False)
        self.fc = nn.Linear(hidden * 2, nclass)

    def forward(self, x):
        z = self.cnn(x)              # (B,128,6,W')
        B, C, H, W = z.shape
        z = z.permute(3, 0, 1, 2).reshape(W, B, C * H)
        z, _ = self.rnn(z)
        return F.log_softmax(self.fc(z), dim=2)  # (W,B,nclass)


def greedy_decode(logp, idx2char):
    # logp: (T,B,nclass)
    pred = logp.argmax(2).permute(1, 0)  # (B,T)
    out = []
    for seq in pred.tolist():
        s, prev = [], -1
        for c in seq:
            if c != prev and c != 0:
                s.append(idx2char[c])
            prev = c
        out.append("".join(s))
    return out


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


@torch.no_grad()
def evaluate(model, loader, idx2char, device):
    model.eval()
    tot_cer_num, tot_cer_den, exact, n = 0, 0, 0, 0
    for x, y, in_lens, y_lens in loader:
        logp = model(x.to(device))
        preds = greedy_decode(logp.cpu(), idx2char)
        # split targets back per sample
        off = 0
        for k, L in enumerate(y_lens.tolist()):
            gold = "".join(idx2char[c] for c in y[off:off + L].tolist())
            off += L
            p = preds[k]
            tot_cer_num += lev(p, gold)
            tot_cer_den += max(1, len(gold))
            exact += int(p == gold)
            n += 1
    return tot_cer_num / max(1, tot_cer_den), exact / max(1, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-dir", required=True)
    ap.add_argument("--val-dir", required=True)
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--hidden", type=int, default=128)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", required=True)
    ap.add_argument("--eval-every", type=int, default=2)
    ap.add_argument("--init", default=None,
                    help="checkpoint to initialise weights from (resume)")
    ap.add_argument("--start-epoch", type=int, default=1)
    ap.add_argument("--sched", choices=["step", "cosine"], default="step")
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    torch.set_num_threads(2)  # measured fastest on this shared-CPU box (1: 0.84s, 2: 0.65s, 4: 1.10s/step)
    device = torch.device("cpu")

    train_recs = load_manifest(args.train_dir)
    chars = sorted({c for r in train_recs for c in r["text"]})
    char2idx = {c: i + 1 for i, c in enumerate(chars)}  # 0 = CTC blank
    idx2char = {i + 1: c for i, c in enumerate(chars)}
    print(f"charset: {len(chars)} chars:", "".join(chars))
    print(f"train: {len(train_recs)}  val: {len(load_manifest(args.val_dir))}")

    train_ds = WordData(args.train_dir, char2idx, augment=True)
    val_ds = WordData(args.val_dir, char2idx)
    # Fail fast if val contains a character absent from the train charset
    # (previously this crashed 25 min in, at the first eval).
    val_chars = {c for r in val_ds.recs for c in r["text"]}
    extra = val_chars - set(char2idx)
    assert not extra, f"val chars not in train charset: {sorted(extra)}"
    train_dl = torch.utils.data.DataLoader(
        train_ds, batch_sampler=WidthBucketSampler(train_ds, args.batch, args.seed),
        collate_fn=collate, num_workers=0)
    val_dl = torch.utils.data.DataLoader(val_ds, batch_size=64, shuffle=False,
                                         collate_fn=collate, num_workers=0)

    model = CRNN(len(chars) + 1, hidden=args.hidden).to(device)
    print("params:", sum(p.numel() for p in model.parameters()))
    opt = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=1e-4)
    if args.sched == "cosine":
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(
            opt, T_max=args.epochs - args.start_epoch + 1)
    else:
        sched = torch.optim.lr_scheduler.StepLR(opt, step_size=10, gamma=0.5)
    loss_fn = nn.CTCLoss(blank=0, zero_infinity=True)
    history = []
    best_cer, best_ep = 1e9, -1
    hist_path = args.out + ".history.json"
    if os.path.exists(hist_path):
        with open(hist_path, encoding="utf-8") as f:
            history = json.load(f)
    if args.init:
        ck = torch.load(args.init, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["state"])
        best_cer, best_ep = ck.get("val_cer", 1e9), ck.get("epoch", 0)
        print(f"resumed from {args.init}: epoch {best_ep}, val CER {best_cer:.4f}")
    t0 = time.time()
    for ep in range(args.start_epoch, args.epochs + 1):
        model.train()
        tot, nb = 0.0, 0
        for x, y, in_lens, y_lens in train_dl:
            logp = model(x.to(device))
            loss = loss_fn(logp, y.to(device), in_lens, y_lens)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            opt.step()
            tot += loss.item()
            nb += 1
        sched.step()
        rec = {"epoch": ep, "train_loss": tot / max(1, nb),
               "minutes": round((time.time() - t0) / 60, 1)}
        if ep % args.eval_every == 0 or ep == args.epochs:
            cer, acc = evaluate(model, val_dl, idx2char, device)
            rec["val_cer"] = round(cer, 4)
            rec["val_word_acc"] = round(acc, 4)
            print(f"ep {ep}: loss {rec['train_loss']:.3f} val CER {cer:.4f} "
                  f"word-acc {acc:.4f} ({rec['minutes']} min)", flush=True)
            if cer < best_cer:
                best_cer, best_ep = cer, ep
                torch.save({"state": model.state_dict(), "charset": chars,
                            "hidden": args.hidden, "epoch": ep, "val_cer": cer},
                           args.out)
        else:
            print(f"ep {ep}: loss {rec['train_loss']:.3f} ({rec['minutes']} min)",
                  flush=True)
        history.append(rec)
        with open(args.out + ".history.json", "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=1)
    print(f"BEST val CER {best_cer:.4f} at epoch {best_ep} -> {args.out}")


if __name__ == "__main__":
    main()
