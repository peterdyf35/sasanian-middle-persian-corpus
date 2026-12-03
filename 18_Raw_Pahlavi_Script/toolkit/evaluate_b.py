#!/usr/bin/env python3
"""Quantitative evaluation of Module B (toolkit/module_b_reverse.py).

For every item in toolkit/b-eval-set.jsonl:
  1. forward the transliteration with converter v3 (subprocess, the
     item's forward_mode) to get Mehraban text;
  2. reverse it with the real module_b_reverse.Reverser (in-process —
     833 CLI spawns would take minutes and test nothing extra);
  3. score the CORRECT reading (the transliteration) by its rank in
     the emitted candidate list (cap 8).

Metrics per group (and overall), each on the items whose forward step
did not fail (a "?" in the Mehraban output means the forward converter
could not write a letter — č/ǰ/γ have no codepoint — and the reverse
cannot recover it; those items are counted separately, not scored):
  * exact rank-1 rate, exact top-3 rate, exact MRR, exact in-list rate
  * skeleton rank-1 / top-3 / MRR / in-list: the rank of the first
    candidate whose consonantal skeleton contains the correct
    reading's skeleton as a subsequence (the same criterion as the
    round-trip tests in test_toolkit.py). The skeleton score is the
    honest measure of what B can recover when the forward heuristic
    dropped the vowel matres; the exact score measures what a reader
    actually wants back.
  * mean candidates emitted, truncated rate.

MRR: 1/rank when the reading is in the emitted list, else 0.
Ranks are 1-based positions in the emitted (capped) list.

Items flagged overlaps_seq2seq_test are reported in a separate line
and EXCLUDED from the headline numbers (denkard-17 "dād", plus 12
KOSH-train pairs sharing a dictionary entry — same lemma, different
form — with a test-set word; see build_b_eval_set.py).

Caveat, stated in the output: B's rank-1 "attested spelling" list is
built from the same KOSH M spellings this set draws on, so the
KOSH-train skeleton scores partly measure that construction working,
not generalisation. The exact-reading scores are the informative
ones: the correct transliteration is (except for the 2 lexicon
entries) nowhere in B's tables.

Run: ~/workspace/venvs/v3test/bin/python toolkit/evaluate_b.py
Writes: toolkit/b-eval-results.json (per-item ranks + group metrics).
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
EVAL_SET = HERE / "b-eval-set.jsonl"
RESULTS = HERE / "b-eval-results.json"

sys.path.insert(0, str(HERE))
import module_b_reverse as mod_b

VOWELS = set("aāeēiīoōuū")
JOIN = "-\u2011"


def norm(word: str) -> str:
    """Lowercase, join hyphens stripped: B's candidate space has no
    hyphen (the join is invisible in Mehraban text), so a hyphenated
    reading can never match exactly."""
    return word.lower().replace("-", "").replace("\u2011", "")


def skeleton(word: str) -> str:
    return "".join(c for c in norm(word) if c not in VOWELS)


def is_subseq(needle: str, haystack: str) -> bool:
    it = iter(haystack)
    return all(ch in it for ch in needle)


def rank_of(target: str, candidates: list[str]) -> int | None:
    """1-based rank of target in candidates, or None if absent."""
    for i, cand in enumerate(candidates, 1):
        if norm(cand) == norm(target):
            return i
    return None


def skeleton_rank_of(target: str, candidates: list[str]) -> int | None:
    """1-based rank of the first candidate whose text contains the
    target's consonantal skeleton as a subsequence, or None."""
    skel = skeleton(target)
    if not skel:
        return rank_of(target, candidates)
    for i, cand in enumerate(candidates, 1):
        if is_subseq(skel, norm(cand)):
            return i
    return None


def forward_all(items: list[dict]) -> dict[str, str]:
    """One converter subprocess per forward mode; returns id -> Mehraban
    token. Raises if the token count does not match the input count."""
    out: dict[str, str] = {}
    by_mode: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        by_mode[it["forward_mode"]].append(it)
    for mode, group in by_mode.items():
        text = " ".join(it["input_transliteration"] for it in group)
        proc = subprocess.run(
            [sys.executable, str(CONVERTER), "-", "--mode", mode],
            input=text.encode("utf-8"), capture_output=True)
        if proc.returncode != 0:
            raise RuntimeError(
                f"converter --mode {mode} failed: "
                f"{proc.stderr.decode('utf-8', 'replace')}")
        tokens = proc.stdout.decode("utf-8").split()
        if len(tokens) != len(group):
            raise RuntimeError(
                f"converter --mode {mode}: {len(group)} inputs but "
                f"{len(tokens)} output tokens")
        for it, tok in zip(group, tokens):
            out[it["id"]] = tok
    return out


def group_metrics(rows: list[dict]) -> dict:
    """rows: per-item dicts with exact_rank / skeleton_rank (or None)
    and n_candidates / truncated. Ranks are 1-based or None."""
    n = len(rows)
    if n == 0:
        return {"n": 0}

    def rate(key, k):
        return sum(1 for r in rows
                   if r[key] is not None and r[key] <= k) / n

    def mrr(key):
        return sum(1 / r[key] for r in rows if r[key] is not None) / n

    def in_list(key):
        return sum(1 for r in rows if r[key] is not None) / n

    return {
        "n": n,
        "exact_rank1": round(rate("exact_rank", 1), 4),
        "exact_top3": round(rate("exact_rank", 3), 4),
        "exact_mrr": round(mrr("exact_rank"), 4),
        "exact_in_list": round(in_list("exact_rank"), 4),
        "skeleton_rank1": round(rate("skeleton_rank", 1), 4),
        "skeleton_top3": round(rate("skeleton_rank", 3), 4),
        "skeleton_mrr": round(mrr("skeleton_rank"), 4),
        "skeleton_in_list": round(in_list("skeleton_rank"), 4),
        "mean_candidates": round(
            sum(r["n_candidates"] for r in rows) / n, 2),
        "truncated_rate": round(
            sum(1 for r in rows if r["truncated"]) / n, 4),
    }


def evaluate(items: list[dict], reverser=None) -> dict:
    mehraban = forward_all(items)
    rev = reverser or mod_b.Reverser()
    rows: list[dict] = []
    forward_failed: list[dict] = []
    for it in items:
        token = mehraban[it["id"]]
        if "?" in token:
            forward_failed.append({"id": it["id"], "group": it["group"],
                                   "input": it["input_transliteration"],
                                   "mehraban": token,
                                   "reason": "forward converter emitted "
                                   "'?' (letter has no codepoint)"})
            continue
        cands, truncated, _prov = rev.reverse_word(mod_b.strip_edges(token))
        rows.append({
            "id": it["id"],
            "group": it["group"],
            "input": it["input_transliteration"],
            "correct": it["correct_reading"],
            "mehraban": token,
            "candidates": cands,
            "exact_rank": rank_of(it["correct_reading"], cands),
            "skeleton_rank": skeleton_rank_of(it["correct_reading"], cands),
            "n_candidates": len(cands),
            "truncated": truncated,
            "overlaps_seq2seq_test": it["overlaps_seq2seq_test"],
        })
    scored = [r for r in rows if not r["overlaps_seq2seq_test"]]
    flagged = [r for r in rows if r["overlaps_seq2seq_test"]]
    groups: dict[str, dict] = {}
    for g in sorted({r["group"] for r in scored}):
        groups[g] = group_metrics([r for r in scored if r["group"] == g])
    return {
        "n_items": len(items),
        "n_scored": len(scored),
        "n_forward_failed": len(forward_failed),
        "forward_failed": forward_failed,
        "groups": groups,
        "overall": group_metrics(scored),
        "overlaps_seq2seq_test": {
            "n": len(flagged),
            "metrics": group_metrics(flagged),
            "items": [{k: r[k] for k in
                       ("id", "input", "correct", "exact_rank",
                        "skeleton_rank")} for r in flagged],
        },
        "rows": rows,
    }


def main() -> int:
    items = [json.loads(line) for line in
             EVAL_SET.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    result = evaluate(items)
    RESULTS.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    print(f"Module B evaluation — {result['n_scored']} scored items "
          f"({result['n_forward_failed']} forward-failed, excluded)")
    print(f"  results: {RESULTS}")
    for name, m in [("OVERALL", result["overall"]),
                    *sorted(result["groups"].items())]:
        print(f"  {name}: n={m['n']}  "
              f"exact rank1={m['exact_rank1']:.1%} "
              f"top3={m['exact_top3']:.1%} MRR={m['exact_mrr']:.3f} "
              f"in-list={m['exact_in_list']:.1%} | "
              f"skeleton rank1={m['skeleton_rank1']:.1%} "
              f"top3={m['skeleton_top3']:.1%} MRR={m['skeleton_mrr']:.3f} "
              f"in-list={m['skeleton_in_list']:.1%} | "
              f"mean_cands={m['mean_candidates']} "
              f"trunc={m['truncated_rate']:.1%}")
    ov = result["overlaps_seq2seq_test"]
    print(f"  overlaps_seq2seq_test (excluded from headline): n={ov['n']}, "
          f"exact_rank={[i['exact_rank'] for i in ov['items']]}, "
          f"skeleton_rank={[i['skeleton_rank'] for i in ov['items']]}")
    if result["forward_failed"]:
        by_group: dict[str, int] = defaultdict(int)
        for f in result["forward_failed"]:
            by_group[f["group"]] += 1
        print(f"  forward-failed by group: {dict(by_group)} "
              f"(letters with no codepoint: č/ǰ/γ in the input)")
    print("  Caveat: B's rank-1 attested-spelling list is built from the "
          "same KOSH M spellings, so KOSH skeleton scores partly measure "
          "that construction, not generalisation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
