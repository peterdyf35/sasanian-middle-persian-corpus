#!/usr/bin/env python3
"""Module D — P1: source validity vs interpretation confidence.

Tests the two-level trust split in module_d_normalize.py: every
normalized word's ``provenance`` carries ``source_validity``
(attested/inferred/passthrough) and ``interpretation_confidence``
(0.8 for lexicon, null otherwise — never 1.0).

Placement note: the two fields live inside ``provenance``, NOT as new
top-level record keys — test_toolkit.py pins the record's top-level
key set exactly ({"input", "output_spelling", "source", "confidence",
"uncertain", "provenance"}), and the legacy top-level ``confidence``
(1.0 for lexicon, null otherwise) is kept unchanged for backward
compatibility. If Module B lands the same field names at top level,
the coordinator must unify the placement (and update the exact-set
assertion in test_toolkit.py plus the assertions here).

Run: ~/workspace/venvs/v3test/bin/python test_d_confidence.py
(or: python3 -m unittest test_d_confidence -v)
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULE_D = HERE / "module_d_normalize.py"

sys.path.insert(0, str(HERE))
import module_d_normalize as mod_d

DENKARD = ("(pad nām ī yazd) šnāyišn ī dādār ohrmazd, frāz āfrīgānīh "
           "ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād.")
TOP_LEVEL_KEYS = {"input", "output_spelling", "source", "confidence",
                  "uncertain", "provenance"}


def prov_of(rec):
    return rec["provenance"]


class TestConfidenceSplit(unittest.TestCase):
    def test_lexicon_attested_but_not_certain(self):
        """D/P1: lexicon words are attested, yet the reading in context
        is not certain — interpretation_confidence 0.8, never 1.0.
        Legacy confidence stays 1.0 and uncertain stays False."""
        norm = mod_d.Normalizer(allow_model=False)
        for word, spelling in (("ud", "ʾwd"), ("dād", "dʾd"),
                               ("kē", "ky")):
            rec = list(norm.normalize_text(word))[0]
            self.assertEqual(rec["output_spelling"], spelling, word)
            self.assertEqual(rec["source"], "lexicon", word)
            self.assertEqual(prov_of(rec)["source_validity"], "attested",
                             word)
            self.assertEqual(prov_of(rec)["interpretation_confidence"],
                             0.8, word)
            self.assertLess(prov_of(rec)["interpretation_confidence"],
                            1.0, word)
            # Legacy fields untouched.
            self.assertEqual(rec["confidence"], 1.0, word)
            self.assertIs(rec["uncertain"], False, word)

    def test_model_inferred_uncertain(self):
        """D/P1: model output (no logprob from predict_v3.py) is
        inferred with a null interpretation confidence."""
        rec = list(mod_d.Normalizer(allow_model=True)
                   .normalize_text("dādār"))[0]
        self.assertEqual(rec["source"], "model")
        self.assertEqual(rec["output_spelling"], "dʾdʾr")
        self.assertEqual(prov_of(rec)["source_validity"], "inferred")
        self.assertIsNone(prov_of(rec)["interpretation_confidence"])
        self.assertIs(rec["uncertain"], True)
        self.assertIsNone(rec["confidence"])

    def test_heuristic_inferred_uncertain(self):
        """D/P1: heuristic fallback is inferred with a null
        interpretation confidence."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("kār"))[0]
        self.assertEqual(rec["source"], "heuristic")
        self.assertEqual(rec["output_spelling"], "kw")
        self.assertEqual(prov_of(rec)["source_validity"], "inferred")
        self.assertIsNone(prov_of(rec)["interpretation_confidence"])
        self.assertIs(rec["uncertain"], True)
        self.assertIsNone(rec["confidence"])

    def test_aramaeogram_passthrough(self):
        """D/P1: an all-uppercase Aramaeogram is copied unchanged —
        source_validity passthrough, no interpretation performed."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("ZK"))[0]
        self.assertEqual(rec["output_spelling"], "ZK")
        self.assertEqual(prov_of(rec)["source_validity"], "passthrough")
        self.assertIsNone(prov_of(rec)["interpretation_confidence"])
        self.assertIs(rec["uncertain"], False)

    def test_multipart_all_lexicon_stays_attested(self):
        """D/P1: hyphen-joined lexicon+lexicon stays attested at 0.8."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("ud-dād"))[0]
        self.assertEqual(rec["output_spelling"], "ʾwd-dʾd")
        self.assertEqual(prov_of(rec)["source_validity"], "attested")
        self.assertEqual(prov_of(rec)["interpretation_confidence"], 0.8)
        parts = prov_of(rec)["parts"]
        self.assertEqual([p["source_validity"] for p in parts],
                         ["attested", "attested"])

    def test_multipart_mixed_weakest_link(self):
        """D/P1: a lexicon+heuristic join degrades to inferred/null —
        weakest link wins."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("ud-kār"))[0]
        self.assertEqual(rec["output_spelling"], "ʾwd-kw")
        self.assertEqual(prov_of(rec)["source_validity"], "inferred")
        self.assertIsNone(prov_of(rec)["interpretation_confidence"])
        parts = prov_of(rec)["parts"]
        self.assertEqual([p["source_validity"] for p in parts],
                         ["attested", "inferred"])
        self.assertEqual([p["interpretation_confidence"] for p in parts],
                         [0.8, None])

    def test_cli_jsonl_carries_fields(self):
        """D/P1: the CLI JSONL output carries both fields per word."""
        proc = subprocess.run(
            [sys.executable, MODULE_D, "-", "--no-model"],
            input="ud kār".encode("utf-8"), capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        recs = [json.loads(l) for l in
                proc.stdout.decode("utf-8").splitlines() if l.strip()]
        self.assertEqual(len(recs), 2)
        self.assertEqual(prov_of(recs[0])["source_validity"], "attested")
        self.assertEqual(prov_of(recs[0])["interpretation_confidence"],
                         0.8)
        self.assertEqual(prov_of(recs[1])["source_validity"], "inferred")
        self.assertIsNone(prov_of(recs[1])["interpretation_confidence"])

    def test_top_level_shape_unchanged_and_never_one(self):
        """D/P1: the record's top-level key set is unchanged (the
        exact-set assertion in test_toolkit.py still holds), and no
        interpretation_confidence anywhere in a full run is 1.0."""
        norm = mod_d.Normalizer(allow_model=True)
        recs = list(norm.normalize_text(DENKARD))
        self.assertEqual(len(recs), 17)
        for rec in recs:
            self.assertEqual(set(rec), TOP_LEVEL_KEYS)
            conf = prov_of(rec)["interpretation_confidence"]
            self.assertTrue(conf is None or conf < 1.0,
                            f"{rec['input']!r}: {conf}")
            self.assertIn(prov_of(rec)["source_validity"],
                          ("attested", "inferred", "passthrough"))
        by_input = {r["input"]: r for r in recs}
        self.assertEqual(
            prov_of(by_input["ud"])["interpretation_confidence"], 0.8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
