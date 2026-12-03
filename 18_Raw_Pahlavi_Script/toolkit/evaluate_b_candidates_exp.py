#!/usr/bin/env python3
"""Evaluate the experimental candidate generator (Phase 3) on KOSH v3.

Metrics, per configuration (default / +haplography / +short-maters /
both flags):
  * baseline exact: the shipped converter's spelling (subprocess,
    signs -> primary letters) equals gold, letter for letter.
  * top-1 exact: the first generated candidate equals gold.
  * recall@k: gold among the first k candidates (k = 1, 5, 16).
  * mean candidates per word, % truncated (cap hit).

Gold normalisation (documented, applied to BOTH sides equally):
trailing stem hyphen '-' and spaces are stripped — KOSH writes
some hyphen-joined words with a space in gold (``xwār-bār`` ->
``xwʾr w bʾr``) and some stems carry a '-' gold lacks in trc
(``abē`` -> ``ʾby-``). The comparison is about LETTERS, so the
join/stem marks are ignored. Nothing else is normalised.

Cause breakdown for top-1 misses (default config, full 944):
  1. gold-generated-not-top1: gold is among the candidates but
     another spelling leads (a RANKING problem, not generation).
  2. short-vowel-mater: gold appears only with --short-maters
     (R8–R10).
  3. haplography: gold appears only with --haplography (R11).
  4. truncated-gold: gold is shorter than the transliteration's
     consonant count (KOSH M itself is cut, e.g. ``āznāwar`` ->
     ``ʾzn``; no generator can reach it by adding matres).
  5. consonant-difference: gold and the best candidate agree after
     stripping all mater letters (ʾ/y/w) from both — i.e. only the
     consonants differ (f->p is canonicalised; the rest, e.g.
     final -z -> c, k -> q, are real consonant variation).
  6. mater-placement: anything left (a long-vowel mater the rules
     put in the wrong place, or an unattested root mater).

Usage:
    python3 evaluate_b_candidates_exp.py [--out FILE.json]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DATA = BASE / "ml-spelling" / "kosh-pairs-v3.jsonl"

sys.path.insert(0, str(HERE))
import module_b_candidates_exp as cand

VOWELS = set("aāeēiīoōuū")
MATER_LETTERS = set("ʾyw")


def norm(s: str) -> str:
    return s.replace(" ", "").replace("-", "").strip()


def trc_consonants(trc: str) -> str:
    out = []
    for ch in trc.lower():
        if ch in VOWELS or ch in "-() ":
            continue
        out.append(cand.CANON.get(ch, ch))
    return "".join(out)


def strip_maters(s: str) -> str:
    return "".join(c for c in s if c not in MATER_LETTERS)


def evaluate(rows, configs):
    """rows: [{trc, m, split}]. Returns {config_name: metrics}."""
    words = [r["trc"] for r in rows]
    baselines = cand.baseline_spellings(words)
    results = {}
    all_recs = {}
    for name, kwargs in configs.items():
        recs = cand.generate_many(words, **kwargs)
        all_recs[name] = recs
        n = len(rows)
        base_exact = sum(1 for r, b in zip(rows, baselines)
                         if norm(b) == norm(r["m"]))
        top1 = sum(1 for r, rec in zip(rows, recs)
                   if rec["candidates"]
                   and norm(rec["candidates"][0]["spelling"])
                   == norm(r["m"]))
        r5 = sum(1 for r, rec in zip(rows, recs)
                 if norm(r["m"]) in [norm(c["spelling"])
                                     for c in rec["candidates"][:5]])
        rall = sum(1 for r, rec in zip(rows, recs)
                   if norm(r["m"]) in [norm(c["spelling"])
                                       for c in rec["candidates"]])
        ncand = sum(len(rec["candidates"]) for rec in recs) / n
        trunc = sum(1 for rec in recs if rec["truncated"])
        results[name] = {
            "n": n, "baseline_exact": base_exact,
            "baseline_exact_pct": round(100 * base_exact / n, 1),
            "top1_exact": top1,
            "top1_exact_pct": round(100 * top1 / n, 1),
            "recall_at_5": r5,
            "recall_at_5_pct": round(100 * r5 / n, 1),
            "recall_all": rall,
            "recall_all_pct": round(100 * rall / n, 1),
            "mean_candidates": round(ncand, 2),
            "truncated_words": trunc,
        }
    return results, all_recs, baselines


def breakdown(rows, recs_default, recs_short, recs_haplo, baselines):
    """Classify every default-config top-1 miss on the full set."""
    counts: Counter = Counter()
    examples: dict[str, list] = {}
    for r, rec_d, rec_s, rec_h in zip(rows, recs_default, recs_short,
                                      recs_haplo):
        gold = norm(r["m"])
        top1 = norm(rec_d["candidates"][0]["spelling"]) \
            if rec_d["candidates"] else ""
        if top1 == gold:
            continue
        cands_d = [norm(c["spelling"]) for c in rec_d["candidates"]]
        cands_s = [norm(c["spelling"]) for c in rec_s["candidates"]]
        cands_h = [norm(c["spelling"]) for c in rec_h["candidates"]]
        if gold in cands_d:
            cause = "gold-generated-not-top1 (ranking)"
        elif gold in cands_s:
            cause = "short-vowel-mater (R8-R10 only)"
        elif gold in cands_h:
            cause = "haplography (R11 only)"
        elif len(strip_maters(gold)) < len(strip_maters(top1)) \
                and len(gold) <= len(top1):
            # Gold is consonantally shorter than the best candidate:
            # KOSH M itself drops letters — final -n of -tan
            # infinitives (44/67 -tan words), geminate simplification
            # (appar -> ʾpr), whole-tail cuts (āznāwar -> ʾzn).
            # The comparison is on mater-stripped skeletons: raw
            # length is misleading because a mater (ʾ/y/w) in gold
            # can mask a dropped consonant.
            cause = "truncated-gold (gold consonantally shorter)"
        elif strip_maters(gold) == strip_maters(top1):
            # Same consonants, different maters: an extra or doubled
            # mater (initial ʾʾ, doubled w, -īh -yh vs -yyh, ...).
            # The label says what it is — a mater-count difference,
            # NOT a consonant difference (the stripped skeletons
            # agree by construction of this check).
            cause = "mater-count difference (same consonants)"
        else:
            # Skeletons differ: a consonant substitution (z -> c,
            # k -> q, ǰ -> z, ...), an extra letter in gold with no
            # trc counterpart (abāy- -> ʾbʾyd), or a mix.
            cause = "consonant / extra-letter difference"
        counts[cause] += 1
        examples.setdefault(cause, []).append(
            (r["trc"], r["m"], top1))
    return counts, examples


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None, help="JSON report file")
    a = ap.parse_args(argv)
    rows = [json.loads(l) for l in DATA.read_text(encoding="utf-8")
            .splitlines() if l.strip()]
    test = [r for r in rows if r["split"] == "test"]
    configs = {
        "default (R1-R7 + lexicon)": {},
        "+haplography (R11)": {"haplography": True},
        "+short-maters (R8-R10)": {"short_maters": True},
        "both flags": {"haplography": True, "short_maters": True},
    }
    report: dict = {}
    for label, subset in (("all-944", rows), ("test-90", test)):
        metrics, recs, baselines = evaluate(subset, configs)
        report[label] = metrics
        print(f"== {label} (n={len(subset)}) ==")
        for name, m in metrics.items():
            print(f"  {name}: baseline {m['baseline_exact']} "
                  f"({m['baseline_exact_pct']}%) | top-1 "
                  f"{m['top1_exact']} ({m['top1_exact_pct']}%) | "
                  f"recall@5 {m['recall_at_5']} "
                  f"({m['recall_at_5_pct']}%) | recall@16 "
                  f"{m['recall_all']} ({m['recall_all_pct']}%) | "
                  f"mean-cand {m['mean_candidates']} | "
                  f"truncated {m['truncated_words']}")
    # Cause breakdown on the full set, default config.
    metrics, recs, baselines = evaluate(rows, configs)
    counts, examples = breakdown(
        rows, recs["default (R1-R7 + lexicon)"],
        recs["+short-maters (R8-R10)"],
        recs["+haplography (R11)"], baselines)
    n_miss = sum(counts.values())
    print(f"== top-1 misses, default config (n={n_miss}) ==")
    for cause, n in counts.most_common():
        print(f"  {n:4d}  {cause}")
        for trc, gold, top1 in examples[cause][:5]:
            print(f"        e.g. {trc} -> gold {gold}, top-1 {top1}")
    report["miss_breakdown_default"] = {
        "n_misses": n_miss,
        "counts": dict(counts),
        "examples": {k: v[:8] for k, v in examples.items()},
    }
    if a.out:
        Path(a.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(f"report written: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
