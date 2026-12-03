#!/usr/bin/env python3
"""Align OCR word readings with the TITUS transliteration stream and
extract spelling pairs by majority vote.

Pipeline per page:
  1. OCR words (in reading order) + expected TITUS words (same order)
     come from extract_page.py output.
  2. Needleman-Wunsch alignment between the two sequences, cost =
     normalised edit distance between the OCR string and the expected
     Mehraban string (0 if equal), gap cost 0.8.
  3. Across pages, group OCR readings by expected transliteration and
     take the majority reading (min occurrences / majority share
     thresholds) as the extracted spelling for that word.
  4. Dedup vs KOSH and leakage guard vs the 90-word seq2seq test set
     (handled by the caller / build_dataset_v4.py).

Usage:
  python extract_align.py --extracts extract-p*.json --out ocr-pairs.jsonl
  python extract_align.py --self-test
"""
import argparse
import json
import os
import random
import sys
from collections import Counter, defaultdict


def edit_dist(a, b):
    """Levenshtein distance on strings (chars are Mehraban codepoints)."""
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
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1,
                         prev[j - 1] + (ca != cb))
        prev = cur
    return prev[lb]


def norm_cost(ocr, exp):
    """Alignment cost in [0, 1]: 0 = identical, 1 = totally different."""
    if not ocr and not exp:
        return 0.0
    d = edit_dist(ocr, exp)
    return d / max(len(ocr), len(exp), 1)


GAP = 0.8


def align(ocr_words, exp_words):
    """Needleman-Wunsch. Returns list of (ocr_idx or None, exp_idx or None)."""
    n, m = len(ocr_words), len(exp_words)
    INF = float("inf")
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(1, n + 1):
        dp[i][0] = i * GAP
        bt[i][0] = "up"
    for j in range(1, m + 1):
        dp[0][j] = j * GAP
        bt[0][j] = "left"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            c = norm_cost(ocr_words[i - 1], exp_words[j - 1])
            opts = [(dp[i - 1][j - 1] + c, "diag"),
                    (dp[i - 1][j] + GAP, "up"),
                    (dp[i][j - 1] + GAP, "left")]
            best = min(opts, key=lambda t: t[0])
            dp[i][j] = best[0]
            bt[i][j] = best[1]
    pairs = []
    i, j = n, m
    while i > 0 or j > 0:
        d = bt[i][j]
        if d == "diag":
            pairs.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif d == "up":
            pairs.append((i - 1, None))
            i -= 1
        else:
            pairs.append((None, j - 1))
            j -= 1
    pairs.reverse()
    return pairs


def majority_vote(groups, min_occ=3, min_share=0.6):
    """groups: {trc: Counter({ocr_spelling: count})}.
    Returns {trc: (spelling, n, share)} for words passing the thresholds."""
    out = {}
    for trc, cnt in groups.items():
        total = sum(cnt.values())
        spelling, n = cnt.most_common(1)[0]
        if total >= min_occ and n / total >= min_share and n >= 2:
            out[trc] = (spelling, n, n / total)
    return out


def self_test():
    rng = random.Random(7)
    # Realistic stream: small vocabulary with heavy repetition (like real
    # text: ud / i / ast / dared recur constantly and act as anchors).
    vocab = ["ارع", "ع", "اثت", "عرع", "رمر", "عضع", "پع", "رم",
             "سععرعسععر", "ارمررمضع", "ععر", "کرع", "مرعمر", "ابر"]
    weights = [30, 20, 8, 8, 6, 4, 4, 4, 2, 2, 2, 2, 2, 2]
    exp = [rng.choices(vocab, weights=weights)[0] for _ in range(120)]
    # corrupt ~20% of words with 1 char edit, drop 2, insert 2 junk words
    alphabet = list("پعرضسکمرلثب")
    ocr = []
    truth = {}  # ocr idx -> exp idx
    for j, w in enumerate(exp):
        if rng.random() < 0.02:
            continue  # dropped
        if rng.random() < 0.02:
            ocr.append("".join(rng.choice(alphabet) for _ in range(3)))
        w2 = list(w)
        if rng.random() < 0.2 and w2:
            pos = rng.randrange(len(w2))
            w2[pos] = rng.choice(alphabet)
        ocr.append("".join(w2))
        truth[len(ocr) - 1] = j
    pairs = align(ocr, exp)
    matched = sum(1 for (oi, ei) in pairs
                  if oi is not None and ei is not None and truth.get(oi) == ei)
    total = len(truth)
    print(f"self-test: {matched}/{total} correct alignments "
          f"({matched / total:.1%})")
    return matched / total >= 0.9


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extracts", nargs="+", default=[])
    ap.add_argument("--out", default="ocr-pairs.jsonl")
    ap.add_argument("--min-occ", type=int, default=3)
    ap.add_argument("--min-share", type=float, default=0.6)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        ok = self_test()
        sys.exit(0 if ok else 1)
    groups = defaultdict(Counter)
    n_pages = 0
    for path in args.extracts:
        data = json.load(open(path, encoding="utf-8"))
        ocr = data["ocr"]
        exp = data["expected_meh"]
        trc = data["expected_trc"]
        pairs = align(ocr, exp)
        for oi, ei in pairs:
            if oi is not None and ei is not None:
                groups[trc[ei]][ocr[oi]] += 1
        n_pages += 1
    voted = majority_vote(groups, args.min_occ, args.min_share)
    with open(args.out, "w", encoding="utf-8") as f:
        for trc in sorted(voted):
            spelling, n, share = voted[trc]
            f.write(json.dumps({"trc": trc, "spelling": spelling,
                                "n": n, "share": round(share, 3)},
                               ensure_ascii=False) + "\n")
    print(f"{n_pages} pages, {len(groups)} distinct words aligned, "
          f"{len(voted)} pass majority vote -> {args.out}")


if __name__ == "__main__":
    main()
