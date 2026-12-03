#!/usr/bin/env python3
"""Tests for the documented lexicon (lexicon-documented/).

Run: python3 test_lexicon.py  (or: python3 -m unittest test_lexicon -v)

What is pinned here:
  * schema: exactly the 10 fields, in order, on every entry;
  * separation: attested vs inferred is never mixed; exactly one
    inferred entry (the converter input alias "u" for "ud");
  * confidence is never 1.0; inferred is <= 0.7;
  * kard is recorded with BOTH spellings (KOSH kyrd, Madan klt);
  * r-with-lamed is a Madan variant only, never a general rule;
  * counts (251 total: 196 KOSH + 21 huzwaresh + 33 Madan + 1 alias)
    and the 17 test-split lemmas, matching SCHEMA.md;
  * the build is reproducible: re-running build_lexicon.py leaves
    lexicon.jsonl and rejected.jsonl byte-identical.
"""

import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_lexicon as B  # noqa: E402

LEXICON = HERE / "lexicon.jsonl"
REJECTED = HERE / "rejected.jsonl"

EXPECTED_TOTAL = 251
EXPECTED_ATTESTED = 250
EXPECTED_INFERRED = 1
EXPECTED_MADAN = 33
EXPECTED_HUZWARESH = 21
EXPECTED_KOSH = 196
EXPECTED_TEST_LEMMAS = {
    "-bed", "abr\u0113\u0161om", "hi\u0161tan", "hunar\u0101wand", "im",
    "ki\u0161war", "meh", "pahikar", "piring", "uzd\u0113s",
    "win\u0101rdan", "wisbed", "wis\u0101y-", "z\u012bstan",
    "\u0113r-ka\u0161", "\u014dy", "\u014dzan-",
}
KNOWN_REJECT_REASONS = {
    "dropped-transliteration-char", "dropped-m-sign",
    "consonant-outside-correspondence-table",
}


def load_entries():
    return [json.loads(l) for l in
            LEXICON.read_text("utf-8").splitlines() if l.strip()]


def load_rejected():
    return [json.loads(l) for l in
            REJECTED.read_text("utf-8").splitlines() if l.strip()]


class TestSchema(unittest.TestCase):
    def test_exactly_ten_fields(self):
        for e in load_entries():
            self.assertEqual(list(e.keys()), B.FIELDS, e)

    def test_no_empty_core_fields(self):
        for e in load_entries():
            for f in ("written_form", "transliteration", "transcription",
                      "lemma", "source", "license"):
                self.assertIsInstance(e[f], str, (f, e))
                self.assertTrue(e[f].strip(), (f, e))

    def test_variants_shape(self):
        for e in load_entries():
            self.assertIsInstance(e["attested_variants"], list, e)
            for v in e["attested_variants"]:
                self.assertIsInstance(v["form"], str)
                self.assertTrue(v["form"].strip())
                self.assertIsInstance(v["source"], str)
                self.assertTrue(v["source"].strip())
                self.assertIsInstance(v["note"], str)

    def test_no_duplicate_keys(self):
        keys = [(e["transliteration"], e["source"]) for e in load_entries()]
        self.assertEqual(len(keys), len(set(keys)))


class TestSeparation(unittest.TestCase):
    def test_evidence_types_valid(self):
        for e in load_entries():
            self.assertIn(e["evidence_type"], ("attested", "inferred"), e)

    def test_confidence_bounds(self):
        for e in load_entries():
            c = e["confidence"]
            self.assertIsInstance(c, float)
            self.assertGreater(c, 0.0)
            self.assertLess(c, 1.0, e)  # never 1.0, for anyone
            if e["evidence_type"] == "inferred":
                self.assertLessEqual(c, 0.7, e)
            else:
                self.assertGreaterEqual(c, 0.6, e)

    def test_exactly_one_inferred_entry(self):
        inf = [e for e in load_entries()
               if e["evidence_type"] == "inferred"]
        self.assertEqual(len(inf), EXPECTED_INFERRED)
        self.assertEqual(inf[0]["transliteration"], "u")
        self.assertEqual(inf[0]["lemma"], "ud")
        self.assertIn("alias", inf[0]["source"])
        self.assertIsNone(inf[0]["page_line"])
        self.assertEqual(inf[0]["attested_variants"], [])

    def test_attested_sources_name_a_source(self):
        for e in load_entries():
            if e["evidence_type"] != "attested":
                continue
            self.assertTrue(
                ("KOSH/MPCD" in e["source"]) or
                ("OpenAMPD" in e["source"]) or
                ("Madan 1911" in e["source"]), e)

    def test_kosh_entries_carry_entry_id(self):
        for e in load_entries():
            if e["license"] == B.LIC_KOSH and \
                    e["evidence_type"] == "attested":
                self.assertRegex(e["source"], r"\(id [0-9a-f]{40}\)", e)

    def test_licenses(self):
        for e in load_entries():
            lic = e["license"]
            if e["page_line"] is not None:
                self.assertIn("public domain", lic, e)
            elif e["lemma"] == "m\u0101h":
                self.assertEqual(lic, B.LIC_OA, e)
            elif "OpenAMPD" in e["source"] and "KOSH" in e["source"]:
                self.assertIn("CC BY-NC-SA 4.0", lic, e)
                self.assertIn("unspecified", lic, e)
            else:
                self.assertIn("unspecified", lic, e)

    def test_page_line_only_for_madan(self):
        for e in load_entries():
            if e["page_line"] is None:
                continue
            self.assertRegex(e["page_line"],
                             r"^p\. 35, sentences? [1-6](, [1-6])*$", e)
            self.assertIn("Madan 1911", e["source"], e)


class TestContent(unittest.TestCase):
    def test_counts(self):
        es = load_entries()
        self.assertEqual(len(es), EXPECTED_TOTAL)
        self.assertEqual(sum(1 for e in es
                             if e["evidence_type"] == "attested"),
                         EXPECTED_ATTESTED)
        self.assertEqual(sum(1 for e in es if e["page_line"] is not None),
                         EXPECTED_MADAN)
        huz = [e for e in es if e["page_line"] is None
               and e["evidence_type"] == "attested"
               and "OpenAMPD" in e["source"]]
        self.assertEqual(len(huz), EXPECTED_HUZWARESH)
        kosh = [e for e in es if e["page_line"] is None
                and e["evidence_type"] == "attested"
                and "OpenAMPD" not in e["source"]]
        self.assertEqual(len(kosh), EXPECTED_KOSH)

    def test_kard_both_spellings(self):
        es = load_entries()
        kosh_kard = [e for e in es if e["lemma"] == "kard"
                     and e["page_line"] is None]
        self.assertEqual(len(kosh_kard), 1)
        self.assertEqual(kosh_kard[0]["written_form"], "kyrd")
        self.assertIn("klt", [v["form"] for v in
                              kosh_kard[0]["attested_variants"]])
        madan_kard = [e for e in es if e["lemma"] == "kard"
                      and e["page_line"] is not None]
        self.assertEqual(len(madan_kard), 1)
        self.assertEqual(madan_kard[0]["written_form"], "klt")
        self.assertIn("kyrd", [v["form"] for v in
                               madan_kard[0]["attested_variants"]])

    def test_r_with_lamed_is_variant_not_rule(self):
        es = load_entries()
        madan_kar = [e for e in es if e["lemma"] == "k\u0101r"
                     and e["page_line"] is not None]
        self.assertEqual(len(madan_kar), 1)
        self.assertEqual(madan_kar[0]["written_form"], "k\u02bel")
        self.assertIn("k\u02ber", [v["form"] for v in
                                   madan_kar[0]["attested_variants"]])
        # no KOSH-sourced entry claims the lamed spelling for kar
        kosh_kar = [e for e in es if e["lemma"] == "k\u0101r"
                    and e["page_line"] is None]
        self.assertEqual(kosh_kar, [])

    def test_test_split_lemmas_pinned(self):
        _, _, test_lemmas = B.build()
        self.assertEqual(set(test_lemmas), EXPECTED_TEST_LEMMAS)

    def test_huzwaresh_all_present(self):
        es = load_entries()
        lemmas = {e["lemma"] for e in es if e["page_line"] is None
                  and "OpenAMPD" in e["source"]}
        for t in ("ud", "pad", "az", "\u0101n", "k\u0113", "n\u0113",
                  "\u012b", "\u014d", "\u0113n", "\u010d\u0113", "k\u016b",
                  "andar", "ka", "m\u0101h", "mard", "pus", "kas",
                  "any", "man", "may", "d\u0101d"):
            self.assertIn(t, lemmas, t)


class TestRejected(unittest.TestCase):
    def test_rejected_shape(self):
        for r in load_rejected():
            self.assertTrue(r["trc"])
            self.assertTrue(r["m"])
            self.assertRegex(r["entry_id"], r"^[0-9a-f]{40}$")
            self.assertTrue(r["reasons"])
            for reason in r["reasons"]:
                base = re.sub(r"-\d+\.\d+$", "", reason)
                self.assertIn(base, KNOWN_REJECT_REASONS |
                              {"alignment-cost"}, reason)

    def test_rejected_count(self):
        self.assertEqual(len(load_rejected()), 49)

    def test_truncated_infinitives_are_rejected_not_included(self):
        es = load_entries()
        lemmas = {e["lemma"] for e in es}
        for t in ("bi\u0161tan", "nih\u0101dan", "\u0101wurdan",
                  "griftan", "ki\u0161tan"):
            self.assertNotIn(t, lemmas, t)


class TestReproducible(unittest.TestCase):
    def test_rebuild_is_byte_identical(self):
        def digest(p):
            return hashlib.sha256(p.read_bytes()).hexdigest()
        before = (digest(LEXICON), digest(REJECTED))
        proc = subprocess.run([sys.executable, str(HERE / "build_lexicon.py")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        after = (digest(LEXICON), digest(REJECTED))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
