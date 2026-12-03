#!/usr/bin/env python3
"""Find where an OCR word sequence sits in the TITUS dk6 stream.

The print's first line does not match the TITUS opening (see AUDIT.md
section 4.3), so the offset is unknown. This slides the OCR sequence
(Mehranban strings, in reading order) against the dk6 stream and scores
each offset by the number of exact word matches in a window, using
difflib's matching blocks. A clear peak = the true offset.

Usage:
  python find_offset.py --ocr extract-p007.json extract-p008.json ... \
      --dk6-start 0 --dk6-n 5000
"""
import argparse
import difflib
import json


def load_dk6():
    recs = [json.loads(l) for l in
            open("titus-mehraban.jsonl", encoding="utf-8")]
    return [r["mehraban"] for r in recs[71371:71371 + 25446]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ocr", nargs="+", required=True)
    ap.add_argument("--dk6-start", type=int, default=0)
    ap.add_argument("--dk6-n", type=int, default=5000)
    args = ap.parse_args()

    ocr = []
    for path in args.ocr:
        data = json.load(open(path, encoding="utf-8"))
        ocr.extend(data["ocr"])
    dk6 = load_dk6()[args.dk6_start:args.dk6_start + args.dk6_n]
    print(f"OCR words: {len(ocr)}, dk6 window: {len(dk6)}")

    # Score offsets by exact-match count in a sliding window.
    # Build an index: Mehraban string -> positions in dk6.
    from collections import defaultdict
    pos = defaultdict(list)
    for i, w in enumerate(dk6):
        pos[w].append(i)
    # For each OCR word, vote for (dk6_pos - ocr_pos) offsets.
    votes = defaultdict(int)
    for j, w in enumerate(ocr):
        for i in pos.get(w, []):
            votes[i - j] += 1
    ranked = sorted(votes.items(), key=lambda kv: -kv[1])[:10]
    print("top offsets (dk6_idx - ocr_idx -> matching words):")
    for off, n in ranked:
        print(f"  offset {off}: {n}/{len(ocr)} exact matches")
    if ranked:
        off = ranked[0][0]
        # show the aligned context at the best offset
        sm = difflib.SequenceMatcher(a=ocr, b=dk6[max(0, off):max(0, off) + len(ocr) + 20],
                                     autojunk=False)
        blocks = [b for b in sm.get_matching_blocks() if b.size >= 2]
        print(f"best offset {off}: {len(blocks)} matching blocks of size>=2, "
              f"largest {max([b.size for b in blocks], default=0)}")


if __name__ == "__main__":
    main()
