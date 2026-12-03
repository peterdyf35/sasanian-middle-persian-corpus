#!/usr/bin/env python3
"""Tests for the Phase-4 A/B harness (toolkit/evaluate_b_phase4.py).

Run: ~/workspace/venvs/v3test/bin/python toolkit/test_evaluate_b_phase4.py
(or: python3 -m unittest test_evaluate_b_phase4 -v)

  * The seven metrics are unit-tested on hand-made candidate lists
    (recall / in-list@8 / rank-1 / top-3 / skeleton recall /
    skeleton MRR / exact MRR / false-candidate rate), including the
    in-list <= recall property and the FCR validity rule (gold,
    attested table, documented lexicon, converter/huzwaresh
    spellings all count as valid).
  * Both comparison methods: letter-compare is strict (d != y),
    sign-exact collapses letters sharing a sign (d == y on TOOTH,
    w == r on WAW-NUN-AYIN-RESH) and never matches an unmappable
    spelling ('?').
  * Leak flags: lexicon keys (ud, dād, kē) and the 17 documented-
    lexicon test-split words (abrēšom, -bed, ...) are flagged;
    ordinary words (kār, nām) are not. The documented lexicon is
    NOT wired into the generator: a doc-17 word's candidates are
    all inferred, never attested.
  * Headline pin: the full KOSH v3 run reproduces the Phase-3
    numbers exactly (baseline 25/944 letter-exact; default top-1
    519, recall 538; +short-maters recall 625) — so the harness
    cannot silently redefine the comparison.
  * Held-out: skeleton helper (kār -> kr, čahār -> chr), the
    diagnostic exact subset is exactly the 12 KOSH-overlap words,
    and the generator's skeleton recall beats the baseline there.
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent

sys.path.insert(0, str(HERE))
import evaluate_b_phase4 as p4
import module_b_candidates_exp as cand


class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.comp = p4.Comparer()
        self.valid = {"kʾr", "dʾdn"}  # small stand-in validity set

    def test_all_seven_on_handmade_lists(self):
        # golds: kʾr at rank 2, dʾdn at rank 1, ʾby absent.
        golds = ["kʾr", "dʾdn", "ʾby"]
        lists = [["kwr", "kʾr", "kr"], ["dʾdn"], ["ʾb", "by"]]
        m = p4.score_lists(golds, lists, self.valid, self.comp, "letter")
        self.assertEqual(m["n"], 3)
        self.assertEqual(m["exact_candidate_recall_n"], 2)
        self.assertAlmostEqual(m["exact_candidate_recall"], 2 / 3, 4)
        self.assertEqual(m["exact_rank1_n"], 1)
        self.assertEqual(m["exact_top3_n"], 2)
        self.assertEqual(m["exact_in_list_top8_n"], 2)
        # MRR: 1/2 + 1 + 0, over 3.
        self.assertAlmostEqual(m["mrr_exact"], (0.5 + 1) / 3, 4)
        # Skeletons: kʾr->kr (candidate 1 "kwr" strips to "kr"),
        # dʾdn->ddn (rank 1), ʾby->b (candidate 1 "ʾb" -> "b").
        # All three hit at rank 1.
        self.assertEqual(m["skeleton_recall_n"], 3)
        self.assertAlmostEqual(m["mrr_skeleton"], 1.0, 4)
        # False candidates: "kwr" (not gold, not valid), "kr"
        # (not gold, not valid), "ʾb", "by" — 4 of 6.
        self.assertEqual(m["false_candidates_n"], 4)
        self.assertEqual(m["total_candidates_n"], 6)
        self.assertAlmostEqual(m["false_candidate_rate"], 4 / 6, 4)
        self.assertAlmostEqual(m["mean_candidates"], 2.0)

    def test_in_list_le_recall_and_top8_cutoff(self):
        # Gold at position 9: recall counts it, in-list@8 does not.
        golds = ["kʾr"]
        lists = [[f"x{i}" for i in range(8)] + ["kʾr"]]
        m = p4.score_lists(golds, lists, set(), self.comp, "letter")
        self.assertEqual(m["exact_candidate_recall_n"], 1)
        self.assertEqual(m["exact_in_list_top8_n"], 0)
        self.assertEqual(m["exact_top3_n"], 0)
        self.assertAlmostEqual(m["mrr_exact"], 1 / 9, 4)

    def test_fcr_validity_rule(self):
        # A candidate equal to a documented form is valid even when
        # it is not this item's gold.
        golds = ["kʾr"]
        lists = [["dʾdn", "zz"]]
        m = p4.score_lists(golds, lists, {"dʾdn"}, self.comp, "letter")
        self.assertEqual(m["false_candidates_n"], 1)  # only "zz"
        self.assertAlmostEqual(m["false_candidate_rate"], 0.5, 4)

    def test_gold_none_means_skeleton_only(self):
        # Held-out shape: no exact gold, skeletons given.
        m = p4.score_lists(
            [None, None], [["kwr", "kr"], ["ddn"]], set(),
            self.comp, "letter", gold_skeletons=["kr", "dn"])
        self.assertIsNone(m["exact_candidate_recall"])
        self.assertIsNone(m["mrr_exact"])
        self.assertEqual(m["skeleton_recall_n"], 1)  # only "kr"
        # "kwr" strips to "kr": skeleton hit at rank 1.
        self.assertAlmostEqual(m["mrr_skeleton"], 0.5, 4)


class TestComparisonMethods(unittest.TestCase):
    def setUp(self):
        self.comp = p4.Comparer()

    def test_letter_compare_is_strict(self):
        self.assertTrue(self.comp.letter_equal("kʾr", "kʾr"))
        self.assertFalse(self.comp.letter_equal("kʾr", "kwr"))
        self.assertFalse(self.comp.letter_equal("ʾb", "ʾd"))
        # Hyphens/spaces are ignored (Phase-3 norm).
        self.assertTrue(self.comp.letter_equal("xwʾr w bʾr", "xwʾrwbʾr"))
        self.assertTrue(self.comp.letter_equal("zn-", "zn"))

    def test_sign_exact_collapses_shared_signs(self):
        # TOOTH: d, g, y are one sign; WAW-NUN-AYIN-RESH: w, r, n, ʿ.
        self.assertTrue(self.comp.sign_equal("ʾb", "ʾd") is False)  # b != d
        self.assertTrue(self.comp.sign_equal("d", "y"))
        self.assertTrue(self.comp.sign_equal("w", "r"))
        self.assertTrue(self.comp.sign_equal("kʾr", "kʾw"))
        self.assertFalse(self.comp.sign_equal("kʾr", "kʾl"))
        # Unmappable spellings never match.
        self.assertFalse(self.comp.sign_equal("?", "kʾr"))
        self.assertFalse(self.comp.sign_equal("k?r", "kʾr"))

    def test_sign_exact_needs_same_length(self):
        self.assertFalse(self.comp.sign_equal("kʾr", "kʾ"))
        self.assertTrue(self.comp.sign_equal("ʾgʾh", "ʾgʾh"))


class TestFlagsAndLexicon(unittest.TestCase):
    def test_lexicon_leak_flags(self):
        keys = p4.load_lexicon_keys()
        self.assertIn("ud", keys)
        self.assertIn("kē", keys)
        self.assertTrue(p4.lexicon_leak("ud", keys))
        self.assertTrue(p4.lexicon_leak("dād", keys))
        self.assertTrue(p4.lexicon_leak("kē", keys))
        self.assertTrue(p4.lexicon_leak("abrēšom", keys))  # doc-17
        self.assertTrue(p4.lexicon_leak("wisāy-", keys))  # doc-17
        self.assertTrue(p4.lexicon_leak("-bed", keys))  # doc-17
        self.assertFalse(p4.lexicon_leak("kār", keys))
        self.assertFalse(p4.lexicon_leak("nām", keys))
        self.assertFalse(p4.lexicon_leak("dādēn", keys))

    def test_documented_lexicon_not_wired_into_generator(self):
        """The 17 test-split words get NO attested candidate from
        the generator (it reads converter + huzwaresh lexicons
        only); a converter-lexicon word does."""
        recs = cand.generate_many(["abrēšom", "ud", "kār"])
        kinds = [[c["evidence_type"] for c in r["candidates"]]
                 for r in recs]
        self.assertNotIn("attested", kinds[0])  # abrēšom: doc-17 only
        self.assertIn("attested", kinds[1])  # ud: converter lexicon
        self.assertNotIn("attested", kinds[2])  # kār: rules only

    def test_skeleton_of_trc(self):
        self.assertEqual(p4.skeleton_of_trc("kār"), "kr")
        self.assertEqual(p4.skeleton_of_trc("čahār"), "chr")
        self.assertEqual(p4.skeleton_of_trc("nām"), "nm")
        self.assertEqual(p4.skeleton_of_trc("ōy"), "y")


class TestHeadlinePin(unittest.TestCase):
    def test_full_kosh_run_reproduces_phase3(self):
        """The harness, run end to end on KOSH v3, reproduces the
        Phase-3 numbers exactly — no silent redefinition."""
        rows = [json.loads(l) for l in
                p4.KOSH_V3.read_text(encoding="utf-8").splitlines()
                if l.strip()]
        report = p4.evaluate_main(
            rows, p4.Comparer(), p4.load_valid_forms(),
            p4.load_lexicon_keys())
        self.assertEqual(report["n_rows"], 944)
        self.assertEqual(report["n_lexicon_leak"], 37)
        self.assertEqual(report["n_doc17_in_v3"], 17)
        self.assertEqual(report["n_in_ranker_tables"], 944)
        letter = report["letter"]["all-944"]
        self.assertEqual(
            letter["baseline"]["exact_candidate_recall_n"], 25)
        self.assertEqual(
            letter["default (R1-R7 + lexicon)"]["exact_rank1_n"], 519)
        self.assertEqual(
            letter["default (R1-R7 + lexicon)"]
            ["exact_candidate_recall_n"], 538)
        self.assertEqual(
            letter["+short-maters (R8-R10)"]
            ["exact_candidate_recall_n"], 625)
        sign = report["sign"]["all-944"]
        self.assertEqual(
            sign["baseline"]["exact_candidate_recall_n"], 112)
        # In-list@8 == recall everywhere: no gold sits past position 5.
        for method in ("letter", "sign"):
            for subset in report[method]:
                for name, m in report[method][subset].items():
                    self.assertEqual(m["exact_in_list_top8_n"],
                                     m["exact_candidate_recall_n"],
                                     (method, subset, name))

    def test_heldout_diagnostic_subset(self):
        items = [json.loads(l) for l in
                 p4.HELDOUT_SET.read_text(encoding="utf-8").splitlines()
                 if l.strip()]
        rows = [json.loads(l) for l in
                p4.KOSH_V3.read_text(encoding="utf-8").splitlines()
                if l.strip()]
        v3_gold = {}
        for r in rows:
            v3_gold.setdefault(p4.norm_key(r["trc"]), r["m"])
        report = p4.evaluate_heldout(
            items, p4.Comparer(), p4.load_valid_forms(),
            p4.load_lexicon_keys(), v3_gold)
        self.assertEqual(report["n_items"], 202)
        self.assertEqual(report["n_diagnostic_exact_subset"], 12)
        self.assertEqual(
            sorted(report["diagnostic_words"]),
            sorted(["hamāg", "any", "kē", "band", "ādur", "dādan",
                    "dāšn", "bay", "srāy", "nēm", "mard", "nar"]))
        skel = report["letter"]["all-202-skeleton"]
        self.assertGreater(
            skel["default (R1-R7 + lexicon)"]["skeleton_recall"],
            skel["baseline"]["skeleton_recall"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
