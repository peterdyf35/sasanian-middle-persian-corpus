#!/usr/bin/env python3
"""Tests for the Module B ranking A/B harness (toolkit/evaluate_b_ab.py).

The harness itself is a report: it runs both ranking strategies on
both eval sets with the existing evaluate_b.evaluate (unchanged) and
writes toolkit/b-eval-ab-results.json. These tests run the harness
functions on a SMALL subset (12 items) so they stay fast, and check:

  * determinism — the same (strategy, subset) run twice gives the
    same summary numbers;
  * coverage — both strategies produce all seven condition-4 metrics
    (+ skeleton MRR, mean candidates, counts) on the subset;
  * ceiling — the reported ceiling is exactly the exact in-list rate,
    and the max rank-1 gain is in_list - rank1;
  * verdict arithmetic — deltas() is experimental minus baseline.

The full A/B numbers live in toolkit/b-eval-ab-results.json (written
by the harness, not by these tests) and are documented in
toolkit/ARCHITECTURE.md (Module B).

Run: ~/workspace/venvs/v3test/bin/python toolkit/test_evaluate_b_ab.py
(or: python3 -m unittest test_evaluate_b_ab -v)
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

sys.path.insert(0, str(HERE))
import evaluate_b
import evaluate_b_ab as ab
import module_b_reverse as mod_b

SUBSET_N = 12  # first items of the main set; fast, forward-ok


def run_subset(strategy: str) -> dict:
    items = ab.load_items(ab.MAIN_SET)[:SUBSET_N]
    result = evaluate_b.evaluate(
        items, reverser=mod_b.Reverser(strategy=strategy))
    summary = ab.summarize(result)
    summary["ceiling"] = {
        "exact_in_list": summary["exact_in_list"],
        "max_exact_rank1_gain": round(
            summary["exact_in_list"] - summary["exact_rank1"], 4),
    }
    return summary


class TestABHarness(unittest.TestCase):
    def test_deterministic_rerun(self):
        """Same strategy + same subset, run twice: identical summary."""
        first = run_subset("baseline")
        second = run_subset("baseline")
        self.assertEqual(first, second)

    def test_both_strategies_produce_all_seven_metrics(self):
        """Every condition-4 metric (+ skeleton MRR, mean candidates,
        counts) is present for both strategies, as floats in [0, 1]
        (mean candidates is a non-negative float)."""
        for strategy in ab.STRATEGIES:
            with self.subTest(strategy=strategy):
                s = run_subset(strategy)
                for key in ab.SEVEN:
                    self.assertIn(key, s, key)
                    self.assertIsInstance(s[key], float, key)
                    self.assertGreaterEqual(s[key], 0.0, key)
                    self.assertLessEqual(s[key], 1.0, key)
                self.assertIn("skeleton_mrr", s)
                self.assertGreaterEqual(s["skeleton_mrr"], 0.0)
                self.assertLessEqual(s["skeleton_mrr"], 1.0)
                self.assertGreaterEqual(s["mean_candidates"], 0.0)
                self.assertEqual(
                    s["n_scored"] + s["n_forward_failed"],
                    s["n_items"])
                self.assertEqual(s["n_items"], SUBSET_N)

    def test_ceiling_is_exact_in_list(self):
        """The in-list ceiling is the exact in-list rate itself, and
        the max rank-1 gain is in_list - rank1 (ranking alone can
        never push rank-1 above in-list with the current candidate
        generation)."""
        for strategy in ab.STRATEGIES:
            with self.subTest(strategy=strategy):
                s = run_subset(strategy)
                self.assertEqual(s["ceiling"]["exact_in_list"],
                                 s["exact_in_list"])
                self.assertAlmostEqual(
                    s["ceiling"]["max_exact_rank1_gain"],
                    round(s["exact_in_list"] - s["exact_rank1"], 4))
                self.assertGreaterEqual(
                    s["ceiling"]["max_exact_rank1_gain"], 0.0)

    def test_deltas_are_experimental_minus_baseline(self):
        """deltas() subtracts baseline from experimental per metric."""
        base = {k: 0.10 for k in ab.SEVEN}
        exp = {k: 0.15 for k in ab.SEVEN}
        exp["exact_rank1"] = 0.08  # one negative delta on purpose
        d = ab.deltas(base, exp)
        self.assertEqual(set(d), set(ab.SEVEN))
        self.assertAlmostEqual(d["exact_top3"], 0.05)
        self.assertAlmostEqual(d["exact_rank1"], -0.02)

    def test_stored_results_have_four_conditions(self):
        """The committed harness output covers 2 strategies x 2 sets,
        each with the seven metrics and a ceiling, and the deltas
        match the stored condition numbers."""
        results = json.loads(ab.RESULTS.read_text(encoding="utf-8"))
        for set_name in ("main", "held-out"):
            for strategy in ab.STRATEGIES:
                cond = results["conditions"][f"{set_name}/{strategy}"]
                for key in ab.SEVEN:
                    self.assertIn(key, cond, f"{set_name}/{strategy}")
                self.assertEqual(cond["ceiling"]["exact_in_list"],
                                 cond["exact_in_list"])
            d = results["deltas"][set_name]
            b = results["conditions"][f"{set_name}/baseline"]
            e = results["conditions"][f"{set_name}/experimental-v2"]
            for key in ab.SEVEN:
                self.assertAlmostEqual(d[key], round(e[key] - b[key], 4),
                                       msg=f"{set_name} {key}")
            kc = results["kind_changes"][set_name]
            self.assertEqual(kc["attested_spelling_to_inferred_at_rank1"],
                             0, f"{set_name}: no rank-1 downgrade")
            self.assertGreaterEqual(
                kc["inferred_to_attested_spelling_any_position"],
                kc["inferred_to_attested_spelling_at_rank1"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
