#!/usr/bin/env python3
"""Build the v4 seq2seq dataset: v3 KOSH pairs + OCR-extracted pairs.

OCR pairs come from extract_align.py (ocr-pairs.jsonl): transliteration ->
Mehraban-codepoint spelling read from the Madan print. They are converted
to a canonical Latin spelling by INVERTING the user's converter mapping
(canonical choice per sign: tooth -> 'd', waw -> 'w', aleph -> 'ʾ', ...).
The evaluation is sign-exact, so any Latin string that converts to the
same signs is equivalent; the canonical choice is safe for that metric.

Guards:
  - never train on the 90-word test set or the 75-word dev set (drop any
    OCR pair whose trc is in either);
  - drop exact duplicates of v3 train pairs;
  - drop CONFLICTS: trc already in v3 train with a different spelling
    (same input, two golds hurt training -- v2 lesson). Counted, not added.
  - round-trip validation: the canonical Latin, run through the user's
    converter (translit mode, subprocess only, never modified), must
    reproduce the OCR Mehraban string exactly; otherwise drop.

Usage:
  python build_dataset_v4.py --ocr-pairs ocr/ocr-pairs.jsonl \
      --v3 kosh-pairs-v3.jsonl --out kosh-pairs-v4.jsonl
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CONVERTER = os.path.join(HERE, "..", "converter")
MAPPING = os.path.join(CONVERTER, "mapping.json")
CONV_PY = os.path.join(CONVERTER, "translit_to_book_pahlavi.py")
VENV_PY = "/home/hatch/workspace/venvs/v3test/bin/python"


def load_inverse():
    """Return (seq_map, single_map): multi-codepoint sequences and
    single-codepoint -> canonical Latin char."""
    m = json.load(open(MAPPING, encoding="utf-8"))
    seq_map = {}
    single = {}
    for lat, spec in m["consonants"].items():
        out = spec["out"]
        if len(out) == 1:
            cp = int(out[0], 16)
            single.setdefault(chr(cp), lat)
        else:
            key = "".join(chr(int(c, 16)) for c in out)
            seq_map[key] = lat
    # vowels / matres (translit mode): initial maters
    single["\u0627"] = "ʾ"   # aleph
    single["\u0631"] = "w"   # reh = waw
    single["\u0639"] = "d"   # ain = tooth (canonical 'd')
    # F0000 (x1) is already in consonants as 'x' (single PUA codepoint)
    # '-' is the attached-word marker (TITUS convention): pass through.
    single["-"] = "-"
    # ':' divider and '-' hyphen are not letters; handled by the caller.
    return seq_map, single


def mehraban_to_latin(s, seq_map, single):
    """Greedy longest-match inverse. Returns None if any char is unknown."""
    out = []
    i = 0
    # longest multi-codepoint sequence first
    seqs = sorted(seq_map, key=len, reverse=True)
    while i < len(s):
        matched = False
        for seq in seqs:
            if s.startswith(seq, i):
                out.append(seq_map[seq])
                i += len(seq)
                matched = True
                break
        if matched:
            continue
        ch = s[i]
        if ch in single:
            out.append(single[ch])
            i += 1
        else:
            return None
    return "".join(out)


def round_trip_check(latins, expected_mehraban):
    """Run the user's converter (translit mode) on the Latin words and
    return a boolean mask: converter output == expected Mehraban string."""
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "in.txt")
        with open(inp, "w", encoding="utf-8") as f:
            f.write("\n".join(latins) + "\n")
        r = subprocess.run(
            [VENV_PY, CONV_PY, "--mode", "translit", "--format", "txt", inp],
            capture_output=True, text=True)
        if r.returncode != 0:
            print("converter failed:", r.stderr[-500:], file=sys.stderr)
            return [False] * len(latins)
        got = r.stdout.splitlines()
        return [g == e for g, e in zip(got, expected_mehraban)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ocr-pairs", required=True)
    ap.add_argument("--v3", default="kosh-pairs-v3.jsonl")
    ap.add_argument("--out", default="kosh-pairs-v4.jsonl")
    ap.add_argument("--report", default="report_v4.json")
    args = ap.parse_args()

    v3 = [json.loads(l) for l in open(args.v3, encoding="utf-8")]
    test_trc = {r["trc"] for r in v3 if r["split"] == "test"}
    dev_trc = {r["trc"] for r in v3 if r["split"] == "dev"}
    train_map = {r["trc"]: r["m"] for r in v3 if r["split"] == "train"}

    seq_map, single = load_inverse()
    ocr = [json.loads(l) for l in open(args.ocr_pairs, encoding="utf-8")]

    stats = {"ocr_total": len(ocr), "dropped_test_dev": 0, "dropped_dup": 0,
             "dropped_conflict": 0, "dropped_unconvertible": 0,
             "dropped_roundtrip": 0, "dropped_divider": 0, "added": 0}
    cands = []  # (trc, latin, mehraban, n, share)
    for o in ocr:
        trc, sp = o["trc"], o["spelling"]
        if trc in test_trc or trc in dev_trc:
            stats["dropped_test_dev"] += 1
            continue
        if ":" in sp:
            stats["dropped_divider"] += 1
            continue
        lat = mehraban_to_latin(sp, seq_map, single)
        if lat is None:
            stats["dropped_unconvertible"] += 1
            continue
        if trc in train_map:
            if train_map[trc] == lat:
                stats["dropped_dup"] += 1
            else:
                stats["dropped_conflict"] += 1
            continue
        cands.append((trc, lat, sp, o.get("n", 0), o.get("share", 0.0)))

    if cands:
        ok = round_trip_check([c[1] for c in cands], [c[2] for c in cands])
        kept = [c for c, k in zip(cands, ok) if k]
        stats["dropped_roundtrip"] = len(cands) - len(kept)
    else:
        kept = []

    new_recs = [{"trc": trc, "m": lat,
                 "entry_id": f"ocr-madan:{trc}",
                 "source": "ocr-madan",
                 "split": "train",
                 "ocr_n": n, "ocr_share": share}
                for (trc, lat, sp, n, share) in kept]
    stats["added"] = len(new_recs)

    with open(args.out, "w", encoding="utf-8") as f:
        for r in v3:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        for r in new_recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    n_train = sum(1 for r in v3 if r["split"] == "train") + len(new_recs)
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    print(f"v4: train {n_train} / dev 75 / test 90 -> {args.out}")


if __name__ == "__main__":
    main()
