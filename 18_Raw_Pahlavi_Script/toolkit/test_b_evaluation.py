#!/usr/bin/env python3
"""Tests for the Module B quantitative evaluation + confidence split
(ARCHITECTURE.md Module B, 2026-12-03).

Run: ~/workspace/venvs/v3test/bin/python toolkit/test_b_evaluation.py
(or: python3 -m unittest test_b_evaluation -v)

  Eval metrics: rank_of / skeleton_rank_of / group_metrics are pure
  functions — unit-tested with hand-made candidate lists.
  Eval set: toolkit/b-eval-set.jsonl integrity — 833 items, group
  counts, no 90-word seq2seq-test item (only denkard-17 "dād" is
  flagged, and it is excluded from the headline numbers).
  Live eval (small subset): the real converter (subprocess) + the real
  Reverser on the Dēnkard sentence, page-35 line 1 and the first 30
  KOSH-train items. Asserts the measured shape, including the honest
  weakness: exact-reading recovery on KOSH-train is low (in-list
  < 10%) because the forward heuristic drops the vowel matres.
  Confidence split: every candidate carries source_validity
  ("attested" | "inferred") and interpretation_confidence (never 1.0);
  a lexicon reading is attested-validity with confidence < 1.0; the
  CLI record shape is unchanged (the two levels live on the
  per-candidate provenance entries, not as new top-level keys).

The 90-word seq2seq test set is never used here (only its ids are
read to verify the eval set does not contain it).
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
MODULE_B = HERE / "module_b_reverse.py"
EVAL_SET = HERE / "b-eval-set.jsonl"
KOSH_PATH = BASE / "ml-spelling" / "kosh-pairs-clean.jsonl"

sys.path.insert(0, str(HERE))
import evaluate_b
import module_b_reverse as mod_b


def run(cmd, input_text=None):
    return subprocess.run([str(c) for c in cmd],
                          input=(input_text.encode("utf-8")
                                 if input_text is not None else None),
                          capture_output=True)


def forward(text: str, mode: str) -> str:
    proc = run([sys.executable, CONVERTER, "-", "--mode", mode],
               input_text=text)
    assert proc.returncode == 0, proc.stderr.decode()
    return proc.stdout.decode("utf-8")


class TestEvalMetrics(unittest.TestCase):
    def test_rank_of(self):
        cands = ["kw", "kr", "kn", "kʿ"]
        self.assertEqual(evaluate_b.rank_of("kr", cands), 2)
        self.assertEqual(evaluate_b.rank_of("KR", cands), 2)  # case-insens
        self.assertIsNone(evaluate_b.rank_of("kār", cands))

    def test_rank_of_hyphen_stripped(self):
        # B's candidate space has no join hyphen: "abē-gumān" can only
        # match "abēgumān".
        self.assertEqual(evaluate_b.rank_of("abē-gumān", ["abēgumān"]), 1)

    def test_skeleton_rank_of(self):
        # skeleton "kr" of kār: first candidate containing k..r.
        cands = ["kw", "kr", "kn"]
        self.assertEqual(evaluate_b.skeleton_rank_of("kār", cands), 2)
        # "šuyšn" does NOT contain the skeleton "šnyšn": its n comes
        # after the y, so the subsequence fails at the second letter.
        self.assertEqual(
            evaluate_b.skeleton_rank_of("šnāyišn", ["šuyšn", "šnyšn"]), 2)
        # A mater vowel inside a candidate does not break the
        # subsequence when the consonant order matches.
        self.assertEqual(
            evaluate_b.skeleton_rank_of("šnāyišn", ["šanyšn"]), 1)
        self.assertIsNone(evaluate_b.skeleton_rank_of("kār", ["ab", "xy"]))

    def test_group_metrics(self):
        rows = [
            {"exact_rank": 1, "skeleton_rank": 1, "n_candidates": 8,
             "truncated": True},
            {"exact_rank": 3, "skeleton_rank": 2, "n_candidates": 8,
             "truncated": True},
            {"exact_rank": None, "skeleton_rank": None, "n_candidates": 4,
             "truncated": False},
        ]
        m = evaluate_b.group_metrics(rows)
        self.assertEqual(m["n"], 3)
        # group_metrics rounds to 4 decimals.
        self.assertAlmostEqual(m["exact_rank1"], 1 / 3, places=3)
        self.assertAlmostEqual(m["exact_top3"], 2 / 3, places=3)
        self.assertAlmostEqual(m["exact_mrr"], (1 + 1 / 3) / 3, places=3)
        self.assertAlmostEqual(m["exact_in_list"], 2 / 3, places=3)
        self.assertAlmostEqual(m["skeleton_mrr"], (1 + 1 / 2) / 3, places=3)
        self.assertAlmostEqual(m["mean_candidates"], 20 / 3, places=2)
        self.assertAlmostEqual(m["truncated_rate"], 2 / 3, places=3)

    def test_group_metrics_empty(self):
        self.assertEqual(evaluate_b.group_metrics([]), {"n": 0})


class TestEvalSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = [json.loads(line) for line in
                     EVAL_SET.read_text(encoding="utf-8").splitlines()
                     if line.strip()]
        cls.kosh = [json.loads(line) for line in
                    KOSH_PATH.read_text(encoding="utf-8").splitlines()
                    if line.strip()]

    def test_counts(self):
        groups = {}
        for it in self.items:
            groups[it["group"]] = groups.get(it["group"], 0) + 1
        self.assertEqual(len(self.items), 833)
        self.assertEqual(groups, {"denkard": 17, "page35": 7,
                                  "kosh-train": 809})

    def test_no_seq2seq_test_item(self):
        """No eval item IS a test-set word: no (trc, m) pair and no
        trc of the eval set occurs in the test split. 12 KOSH-train
        pairs share only a dictionary entry (lemma) with a test word —
        same lemma, different form — and those are the flagged ones,
        together with denkard-17 ('dād')."""
        test_pairs = {(r["trc"], r["m"]) for r in self.kosh
                      if r["split"] == "test"}
        test_trc = {r["trc"] for r in self.kosh if r["split"] == "test"}
        self.assertEqual(len(test_pairs), 90)
        for it in self.items:
            if it["group"] == "kosh-train":
                self.assertNotIn((it["input_transliteration"],
                                  it["m_spelling"]), test_pairs)
                self.assertNotIn(it["input_transliteration"], test_trc)
        flagged = sorted(it["id"] for it in self.items
                         if it["overlaps_seq2seq_test"])
        self.assertEqual(len(flagged), 13)
        self.assertIn("denkard-17", flagged)
        self.assertEqual(
            len([f for f in flagged if f.startswith("kosh-train-")]), 12)

    def test_in_ranker_tables_flag(self):
        """Audit fix (2026-12-03): the leak flag is present on every
        item and recomputes from the ranker's tables. 823 of 833 are
        flagged (all 809 kosh-train + all 7 page35 + 7 denkard); the
        10 unflagged items are all Dēnkard words with no M spelling
        and no lexicon key. The flag is about the ranker's tables,
        not about the seq2seq test split: the two flags differ in
        size (823 vs 13), and all 13 seq2seq-overlap items are
        flagged for both (their M spellings are in the table by
        construction)."""
        sys.path.insert(0, str(HERE))
        import build_b_eval_set as builder
        attested, lex_keys = builder.load_ranker_tables()
        flagged = [it for it in self.items if it["in_ranker_tables"]]
        unflagged = [it for it in self.items
                     if not it["in_ranker_tables"]]
        self.assertEqual(len(flagged), 823)
        self.assertEqual(len(unflagged), 10)
        self.assertEqual(
            {it["group"] for it in unflagged}, {"denkard"})
        for it in self.items:
            self.assertEqual(
                it["in_ranker_tables"],
                builder.in_ranker_tables(
                    it.get("m_spelling"),
                    it["input_transliteration"], attested, lex_keys),
                it["id"])
        both = [it["id"] for it in self.items
                if it["in_ranker_tables"]
                and it["overlaps_seq2seq_test"]]
        # The 13 seq2seq-overlap items are all in the ranker tables
        # too (their M spellings are in the table by construction);
        # the flags still differ: 823 vs 13.
        self.assertEqual(
            both,
            [it["id"] for it in self.items
             if it["overlaps_seq2seq_test"]])

    def test_provenance_present(self):
        for it in self.items:
            self.assertTrue(it["provenance"]["source"])
            self.assertTrue(it["provenance"]["source_ref"])
            self.assertIn(it["forward_mode"], ("auto", "translit"))
            self.assertTrue(it["correct_reading"])

    def test_homograph_numbers_documented(self):
        """The two 'N word' KOSH entries are evaluated on the word part
        and say so in their provenance note."""
        noted = [it for it in self.items
                 if "homograph number stripped" in
                 it["provenance"].get("note", "")]
        self.assertEqual(len(noted), 2)
        self.assertEqual({it["input_transliteration"] for it in noted},
                         {"wāy-", "xwāh-"})


class TestLiveEvalSubset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        items = [json.loads(line) for line in
                 EVAL_SET.read_text(encoding="utf-8").splitlines()
                 if line.strip()]
        kosh = [it for it in items if it["group"] == "kosh-train"][:30]
        rest = [it for it in items if it["group"] != "kosh-train"]
        cls.result = evaluate_b.evaluate(rest + kosh)

    def test_structure(self):
        r = self.result
        self.assertEqual(r["n_items"], 54)
        # scored + forward-failed + flagged == all items.
        self.assertEqual(r["n_scored"] + r["n_forward_failed"]
                         + r["overlaps_seq2seq_test"]["n"], r["n_items"])
        self.assertEqual(set(r["groups"]), {"denkard", "page35",
                                            "kosh-train"})
        for m in [r["overall"], *r["groups"].values()]:
            for key in ("exact_rank1", "exact_top3", "exact_mrr",
                        "exact_in_list", "skeleton_rank1", "skeleton_top3",
                        "skeleton_mrr", "skeleton_in_list"):
                self.assertGreaterEqual(m[key], 0.0)
                self.assertLessEqual(m[key], 1.0)

    def test_page35_exact_readings_recovered(self):
        """Translit mode preserves the exact spelling: 6/7 rank 1,
        all 7 in the top 3 (measured 2026-12-03)."""
        m = self.result["groups"]["page35"]
        self.assertEqual(m["n"], 7)
        self.assertGreaterEqual(m["exact_rank1"], 0.8)
        self.assertEqual(m["exact_top3"], 1.0)

    def test_denkard_skeletons_all_in_list(self):
        """Every Dēnkard word's skeleton is among the candidates."""
        m = self.result["groups"]["denkard"]
        self.assertEqual(m["n"], 16)  # dād excluded (test-set overlap)
        self.assertEqual(m["skeleton_in_list"], 1.0)

    def test_kosh_exact_reading_weakness_is_real(self):
        """Honest weakness, guarded as a regression bound: the exact
        transliteration is almost never in the emitted list, because
        the forward heuristic dropped its vowel matres."""
        m = self.result["groups"]["kosh-train"]
        self.assertLess(m["exact_in_list"], 0.1)
        self.assertLess(m["exact_mrr"], 0.1)

    def test_flagged_item_excluded(self):
        ov = self.result["overlaps_seq2seq_test"]
        ids = [i["id"] for i in ov["items"]]
        self.assertIn("denkard-17", ids)
        # Every flagged item in this subset is excluded from the
        # headline groups (denkard n is 16, not 17).
        self.assertEqual(self.result["groups"]["denkard"]["n"], 16)


class TestConfidenceSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rev = mod_b.Reverser()

    def test_confidence_for_table(self):
        att, conf = mod_b.confidence_for("converter-lexicon", 0)
        self.assertEqual(att, "attested")
        self.assertEqual(conf, 0.8)
        att, conf = mod_b.confidence_for("source-exception textbook-p35", 0)
        self.assertEqual(att, "attested")
        self.assertEqual(conf, 0.8)
        att, conf = mod_b.confidence_for("attested-spelling", 2)
        self.assertEqual(att, "attested")
        self.assertEqual(conf, 0.66)
        att, conf = mod_b.confidence_for("corpus-skeleton", 0)
        self.assertEqual(att, "inferred")
        self.assertEqual(conf, 0.5)
        att, conf = mod_b.confidence_for("inverted-mapping", 0)
        self.assertEqual(att, "inferred")
        self.assertEqual(conf, 0.3)
        # Rank discount, floored at 0.10, never 1.0.
        _att, conf = mod_b.confidence_for("inverted-mapping", 100)
        self.assertEqual(conf, 0.10)

    def test_lexicon_reading_attested_but_not_certain(self):
        """ud -> ʾwd signs: the reading 'ud' is lexicon-attested, yet
        its interpretation confidence is 0.78 (< 1.0) — validity is
        about the source, not certainty in context."""
        mehraban = forward("ud", "auto")
        cands, _trunc, prov = self.rev.reverse_word(
            mod_b.strip_edges(mehraban))
        entry = next(p for p in prov if p.get("candidate") == "ud")
        self.assertEqual(entry["kind"], "converter-lexicon")
        self.assertEqual(entry["source_validity"], "attested")
        self.assertEqual(entry["interpretation_confidence"], 0.78)
        self.assertLess(entry["interpretation_confidence"], 1.0)

    def test_tooth_alone_never_certain(self):
        """TOOTH alone: every candidate (mapping, mater, huzwaresh)
        has interpretation_confidence < 1.0; the bare-mapping ones
        are 'inferred'."""
        cands, _trunc, prov = self.rev.reverse_word("TOOTH",
                                                    from_signs=True)
        entries = [p for p in prov if "candidate" in p]
        self.assertEqual(len(entries), len(cands))
        for p in entries:
            self.assertIn(p["source_validity"], ("attested", "inferred"))
            self.assertGreater(p["interpretation_confidence"], 0.0)
            self.assertLess(p["interpretation_confidence"], 1.0)
        by_cand = {p["candidate"]: p for p in entries}
        # "d" is a TITUS skeleton word, so it is corpus-skeleton
        # (inferred, 0.5 at rank 0); "δ" is bare inverted mapping.
        self.assertEqual(by_cand["d"]["kind"], "corpus-skeleton")
        self.assertEqual(by_cand["d"]["source_validity"], "inferred")
        self.assertEqual(by_cand["d"]["interpretation_confidence"], 0.5)
        self.assertEqual(by_cand["δ"]["kind"], "inverted-mapping")
        self.assertEqual(by_cand["δ"]["source_validity"], "inferred")
        self.assertEqual(by_cand["δ"]["interpretation_confidence"], 0.24)
        self.assertEqual(by_cand["ī"]["source_validity"], "attested")

    def test_skeleton_candidate_is_inferred(self):
        """kār -> kw signs: 'kr' is a TITUS skeleton reading, so its
        validity is 'inferred', not 'attested'."""
        mehraban = forward("kār", "auto")
        cands, _trunc, prov = self.rev.reverse_word(
            mod_b.strip_edges(mehraban))
        entry = next(p for p in prov if p.get("candidate") == "kr")
        self.assertEqual(entry["kind"], "corpus-skeleton")
        self.assertEqual(entry["source_validity"], "inferred")
        self.assertLess(entry["interpretation_confidence"], 1.0)

    def test_source_exception_attested(self):
        """kart via a source-exception registry: attested validity,
        confidence 0.8 at rank 0 — still never 1.0."""
        registry = {"source_id": "textbook-p35",
                    "source_ref": "Middle Persian teaching book, p. 35",
                    "entries": [
                        {"reading": "kart", "written": "klt",
                         "attestation": {"page": 35, "sentence": 1,
                                         "layer": "الف"}}]}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "source_exceptions.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            rev = mod_b.Reverser("textbook-p35", str(path))
            cands, _trunc, prov = rev.reverse_word(
                "KAPH+LAMEDH+TAW", from_signs=True)
        entry = next(p for p in prov if p.get("candidate") == "kart")
        self.assertEqual(entry["kind"], "source-exception textbook-p35")
        self.assertEqual(entry["source_validity"], "attested")
        # 0.76, not 0.8: the small-word path emits the mapping-order
        # enumeration first and appends attested readings, so "kart"
        # sits at rank index 2 (0.8 - 2 * 0.02) — see the documented
        # deviation in module_b_reverse.reverse_signs.
        self.assertEqual(entry["interpretation_confidence"], 0.76)

    def test_cli_record_shape_unchanged(self):
        """The two levels live on the per-candidate provenance entries;
        the top-level record keeps exactly its five fields."""
        mehraban = forward("hklc ʾyc kʾl Y nywk Lʾ klt", "translit")
        proc = run([sys.executable, MODULE_B, "-"], input_text=mehraban)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        recs = [json.loads(line) for line in
                proc.stdout.decode("utf-8").splitlines() if line.strip()]
        self.assertEqual(len(recs), 7)
        for rec in recs:
            self.assertEqual(set(rec), {"input", "candidates", "certain",
                                        "truncated", "provenance"})
            self.assertIs(rec["certain"], False)
            for p in rec["provenance"]:
                if "candidate" not in p:
                    continue  # the trailing note entry
                self.assertIn(p["source_validity"],
                              ("attested", "inferred"))
                self.assertGreater(p["interpretation_confidence"], 0.0)
                self.assertLess(p["interpretation_confidence"], 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
