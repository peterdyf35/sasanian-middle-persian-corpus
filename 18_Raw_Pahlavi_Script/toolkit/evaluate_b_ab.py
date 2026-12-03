#!/usr/bin/env python3
"""A/B evaluation of the Module B ranking strategies (phase 2 of the
ranking-improvement experiment).

Runs BOTH strategies — ``baseline`` (the default, byte-for-byte the
v0.2 ranking) and ``experimental-v2`` (staged construction for small
words + TITUS-frequency order inside rank 1; see
module_b_reverse.py) — on BOTH evaluation sets:

  * the main set   toolkit/b-eval-set.jsonl      (833 items)
  * the held-out set toolkit/b-eval-heldout.jsonl (202 OpenAMPD items,
    zero word overlap with the main set)

using the EXISTING evaluator (toolkit/evaluate_b.evaluate) with its
behaviour untouched: same forward converter, same scoring, same
exclusions (forward-failed items unscored; overlaps_seq2seq_test
items excluded from the headline numbers).

For every combination (2 strategies x 2 sets) the seven metrics of
condition 4 are reported, plus the skeleton MRR as an extra column
(the table's MRR is the exact MRR):

  Exact Rank-1 · Exact Top-3 · Exact In-list · Skeleton Rank-1 ·
  Skeleton Top-3 · MRR (exact) · Candidate Truncation Rate
  (+ Skeleton MRR, mean candidates, n_scored / n_forward_failed /
  n_flagged-excluded)

In-list ceiling (condition: ranking only, candidate generation
untouched): the exact in-list rate of a set is the highest exact
rank-1 ANY ranking of the current candidate lists can reach, so the
maximum possible rank-1 gain from ranking alone is
in_list - rank1. It is reported explicitly per set and per strategy
(the emitted top-8 set can differ between strategies when the list
is truncated, so the ceiling is strategy-specific too).

Verdict: per metric, per set, the delta (experimental-v2 minus
baseline). A negative result is a valid result: the default ranking
is NOT changed by this script under any outcome (conditions 1 and 9)
— this is a report and comparison only.

Also reported: the rank-1 provenance-kind change between strategies
(how many words move from an inferred kind to attested-spelling at
rank 1, and whether any move the other way — the staged small-word
path now computes rank 1 where the baseline small-word path never
did, so an upgrade is expected for some words; the kind-derivation
rule itself is unchanged).

Run: ~/workspace/venvs/v3test/bin/python toolkit/evaluate_b_ab.py
Writes: toolkit/b-eval-ab-results.json (summaries + compact per-item
ranks; no candidate lists — re-run evaluate_b.py for those).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
MAIN_SET = HERE / "b-eval-set.jsonl"
HELDOUT_SET = HERE / "b-eval-heldout.jsonl"
RESULTS = HERE / "b-eval-ab-results.json"

sys.path.insert(0, str(HERE))
import evaluate_b
import module_b_reverse as mod_b

STRATEGIES = ("baseline", "experimental-v2")
SETS = (("main", MAIN_SET), ("held-out", HELDOUT_SET))

# The seven metrics of condition 4, in table order. "mrr" is the exact
# MRR; skeleton MRR is reported as an extra column.
SEVEN = ("exact_rank1", "exact_top3", "exact_in_list",
         "skeleton_rank1", "skeleton_top3", "exact_mrr",
         "truncated_rate")


def load_items(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def summarize(result: dict) -> dict:
    """The seven metrics + extras for one (strategy, set) run, from
    evaluate_b.evaluate's return value (headline = overall)."""
    overall = result["overall"]
    flagged = result["overlaps_seq2seq_test"]["n"]
    return {
        "n_items": result["n_items"],
        "n_scored": result["n_scored"],
        "n_forward_failed": result["n_forward_failed"],
        "n_flagged_excluded": flagged,
        "exact_rank1": overall["exact_rank1"],
        "exact_top3": overall["exact_top3"],
        "exact_in_list": overall["exact_in_list"],
        "skeleton_rank1": overall["skeleton_rank1"],
        "skeleton_top3": overall["skeleton_top3"],
        "exact_mrr": overall["exact_mrr"],
        "skeleton_mrr": overall["skeleton_mrr"],
        "truncated_rate": overall["truncated_rate"],
        "mean_candidates": overall["mean_candidates"],
        "groups": result["groups"],
    }


def compact_rows(result: dict) -> list[dict]:
    """Per-item ranks only (no candidate lists): enough to re-derive
    every metric and to audit the deltas without re-running."""
    return [{
        "id": r["id"],
        "group": r["group"],
        "exact_rank": r["exact_rank"],
        "skeleton_rank": r["skeleton_rank"],
        "n_candidates": r["n_candidates"],
        "truncated": r["truncated"],
        "overlaps_seq2seq_test": r["overlaps_seq2seq_test"],
    } for r in result["rows"]]


def rank1_kind_changes(result: dict) -> dict:
    """Compare the rank-1 candidate's provenance kind between the two
    strategies, on every item whose forward step succeeded (rows).
    Returns counts of inferred -> attested-spelling upgrades, the
    reverse direction, and any other kind change at rank 1.

    This re-runs the reverser in-process on the already-computed
    Mehraban tokens (no converter call): the forward step is the
    expensive part and evaluate_b already did it."""
    base_rev = mod_b.Reverser(strategy="baseline")
    exp_rev = mod_b.Reverser(strategy="experimental-v2")
    up = down = other = 0
    up_ids: list[str] = []
    down_ids: list[str] = []
    any_up = 0
    for row in result["rows"]:
        token = mod_b.strip_edges(row["mehraban"])
        cands_b, _t, prov_b = base_rev.reverse_word(token)
        cands_e, _t2, prov_e = exp_rev.reverse_word(token)
        if not cands_b or not cands_e:
            continue
        kind_b = prov_b[0]["kind"]
        kind_e = prov_e[0]["kind"]
        if kind_b == kind_e:
            pass
        elif kind_b != "attested-spelling" and kind_e == "attested-spelling":
            up += 1
            up_ids.append(row["id"])
        elif kind_b == "attested-spelling" and kind_e != "attested-spelling":
            down += 1
            down_ids.append(row["id"])
        else:
            other += 1
        # Any-position definition (the "34 words" figure from the
        # ranking executor's report): at least one candidate string
        # present in both lists whose kind went inferred ->
        # attested-spelling. A candidate's kind is derived from its
        # provenance kind, which the staged path now computes for
        # small words where the baseline path never did.
        kb = {p["candidate"]: p["kind"] for p in prov_b
              if "candidate" in p}
        ke = {p["candidate"]: p["kind"] for p in prov_e
              if "candidate" in p}
        if any(kb.get(c) not in (None, "attested-spelling")
               and ke.get(c) == "attested-spelling" for c in ke):
            any_up += 1
    return {
        "n_rows_compared": len(result["rows"]),
        "inferred_to_attested_spelling_at_rank1": up,
        "attested_spelling_to_inferred_at_rank1": down,
        "other_kind_change_at_rank1": other,
        "inferred_to_attested_spelling_any_position": any_up,
        "upgraded_ids": up_ids,
        "downgraded_ids": down_ids,
    }


def deltas(base: dict, exp: dict) -> dict:
    """experimental-v2 minus baseline, per metric (percentage points
    as fractions, same scale as the metrics)."""
    return {k: round(exp[k] - base[k], 4) for k in SEVEN}


def print_table(out: dict) -> None:
    def pct(v):
        return f"{v:.1%}" if isinstance(v, float) else str(v)

    print("\nModule B ranking A/B — baseline vs experimental-v2")
    print("MRR in the table is the EXACT MRR; skeleton MRR is the "
          "extra column.")
    for set_name, _ in SETS:
        b = out["conditions"][f"{set_name}/baseline"]
        e = out["conditions"][f"{set_name}/experimental-v2"]
        d = out["deltas"][set_name]
        print(f"\n  {set_name} (n_scored baseline {b['n_scored']} / "
              f"experimental {e['n_scored']}, forward-failed "
              f"{b['n_forward_failed']}/{e['n_forward_failed']}, "
              f"flagged-excluded {b['n_flagged_excluded']}/"
              f"{e['n_flagged_excluded']}):")
        print("    metric              baseline   experimental   delta")
        for k in SEVEN:
            label = k.replace("_", " ")
            print(f"    {label:<20}{pct(b[k]):>9}  {pct(e[k]):>11}  "
                  f"{d[k]:>+7.1%}" if k != "exact_mrr" else
                  f"    {label:<20}{b[k]:>9.3f}  {e[k]:>11.3f}  "
                  f"{d[k]:>+7.3f}")
        print(f"    skeleton MRR        {b['skeleton_mrr']:>9.3f}  "
              f"{e['skeleton_mrr']:>11.3f}  "
              f"{e['skeleton_mrr'] - b['skeleton_mrr']:>+7.3f}")
        print(f"    mean candidates     {b['mean_candidates']:>9.2f}  "
              f"{e['mean_candidates']:>11.2f}  "
              f"{e['mean_candidates'] - b['mean_candidates']:>+7.2f}")
        print(f"    ceiling: exact in-list baseline "
              f"{pct(b['exact_in_list'])} / experimental "
              f"{pct(e['exact_in_list'])}; max rank-1 gain still "
              f"available from ranking alone: baseline "
              f"{pct(b['ceiling']['max_exact_rank1_gain'])} / "
              f"experimental {pct(e['ceiling']['max_exact_rank1_gain'])}")
        kc = out["kind_changes"][set_name]
        if kc:
            print(f"    rank-1 kind: inferred -> attested-spelling "
                  f"{kc['inferred_to_attested_spelling_at_rank1']} words "
                  f"(of {kc['n_rows_compared']} reversed), "
                  f"attested-spelling -> inferred "
                  f"{kc['attested_spelling_to_inferred_at_rank1']}, other "
                  f"{kc['other_kind_change_at_rank1']}; any position "
                  f"inferred -> attested-spelling: "
                  f"{kc['inferred_to_attested_spelling_any_position']} "
                  f"words")


def main() -> int:
    print("Module B ranking A/B — 2 strategies x 2 sets, "
          "evaluate_b.evaluate (unchanged)")
    out: dict = {"conditions": {}, "deltas": {}, "kind_changes": {}}
    for set_name, path in SETS:
        items = load_items(path)
        results = {}
        for strategy in STRATEGIES:
            print(f"  {set_name} / {strategy} ...", flush=True)
            result = evaluate_b.evaluate(
                items, reverser=mod_b.Reverser(strategy=strategy))
            results[strategy] = result
            summary = summarize(result)
            summary["ceiling"] = {
                "exact_in_list": summary["exact_in_list"],
                "max_exact_rank1_gain": round(
                    summary["exact_in_list"] - summary["exact_rank1"], 4),
            }
            summary["rows"] = compact_rows(result)
            out["conditions"][f"{set_name}/{strategy}"] = summary
        out["deltas"][set_name] = deltas(
            out["conditions"][f"{set_name}/baseline"],
            out["conditions"][f"{set_name}/experimental-v2"])
        print(f"  {set_name} / rank-1 kind changes ...", flush=True)
        out["kind_changes"][set_name] = rank1_kind_changes(
            results["baseline"])
    RESULTS.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    print(f"  results: {RESULTS}")
    print_table(out)
    print("\n  No default changed by this run (conditions 1 and 9): "
          "baseline remains the default ranking strategy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
