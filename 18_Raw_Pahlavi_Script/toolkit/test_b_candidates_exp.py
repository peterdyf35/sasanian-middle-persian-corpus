#!/usr/bin/env python3
"""Tests for the experimental candidate generator (Phase 3).

Run: python3 toolkit/test_b_candidates_exp.py
(or: python3 -m unittest test_b_candidates_exp -v)

Scope:
  * Every Phase-1 rule R1–R7 on the report's own examples (the
    25-case table + Dēnkard examples named in the task): the gold
    spelling is the top-1 candidate, EXCEPT the documented
    exceptions (wuzurg, uzwān/uzwārdan: gold is generated but not
    top-1 — asserted explicitly so the gap stays visible).
  * R11 is flag-gated: the haplography spelling exists in the
    default run only as a generic fallback (never labelled R11);
    with --haplography it is labelled R11 with low confidence.
  * R8–R10 are flag-gated and OFF by default: their gold spellings
    are absent by default and present with the flag.
  * Baseline unchanged: the shipped converter's spelling (via the
    batched subprocess call) equals a recorded literal list — any
    drift in converter behaviour fails here. No test here changes
    the converter, mapping.json, or any default.
  * Evidence honesty (property test on all 944 KOSH v3 pairs):
    every ``attested`` candidate is a lexicon entry (rules ==
    ["lexicon"], spelling == the entry's spelling); no inferred
    candidate is ever labelled attested; every confidence is in
    (0, 1).
  * Cap: at most MAX_CANDIDATES per word; the one word that hits
    the cap (rāyēnīdārīh) reports truncated=True.
  * Unspecified items are NOT implemented: ōstīgān's gold
    (hwstygʾn) is generated in neither configuration; the
    initial-ē ʾy variant is generated but never as a rule
    (rule id R-uncertain-initial-e, confidence 0.25).
  * CLI: JSONL shape, --short-maters/--haplography change only
    the flagged candidates, --max-candidates is honoured.

The 90-word seq2seq test set is never used here (the eval script
reports on it separately).
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DATA = BASE / "ml-spelling" / "kosh-pairs-v3.jsonl"

sys.path.insert(0, str(HERE))
import module_b_candidates_exp as cand

MODULE = HERE / "module_b_candidates_exp.py"


def norm(s: str) -> str:
    return s.replace(" ", "").replace("-", "").strip()


def top1(word, **kw):
    rec = cand.generate(word, **kw)
    return rec["candidates"][0]["spelling"] if rec["candidates"] else None


def spellings(word, **kw):
    rec = cand.generate(word, **kw)
    return [c["spelling"] for c in rec["candidates"]]


def by_spelling(word, **kw):
    rec = cand.generate(word, **kw)
    return {c["spelling"]: c for c in rec["candidates"]}


# (transliteration, gold spelling, rule) — Phase-1 report examples.
RULE_CASES_TOP1 = [
    ("kār", "kʾr", "R1"), ("ābād", "ʾbʾd", "R1"),
    ("adēn", "ʾdyn", "R2"), ("abē", "ʾby-", "R2+R4"),
    ("čē", "cy", "R2+R4"), ("anōdag", "ʾnwdg", "R3"),
    ("būdan", "bwdn", "R3"), ("dō", "dw", "R3+R4"),
    ("ul", "ʾwl", "R6"), ("burd", "bwrd", "R7"),
    ("ruwān", "rwʾn", "R7"), ("tuwān", "twʾn", "R7"),
]
# Gold generated but NOT top-1 (documented exceptions, pinned).
GENERATED_NOT_TOP1 = [
    ("wuzurg", "wzrg"), ("uzwān", "zwʾn"), ("uzwārdan", "zwʾrdn"),
]


class TestRules(unittest.TestCase):
    def test_r1_r7_top1(self):
        for trc, gold, _rule in RULE_CASES_TOP1:
            with self.subTest(word=trc):
                self.assertEqual(norm(top1(trc)), norm(gold))

    def test_lexicon_attested_first(self):
        """ud/dād/mard: the attested lexicon spelling leads, and the
        rule-generated ʾwd is not duplicated as a second entry."""
        rec = cand.generate("ud")
        first = rec["candidates"][0]
        self.assertEqual(first["spelling"], "ʾwd")
        self.assertEqual(first["evidence_type"], "attested")
        self.assertEqual(first["rules"], ["lexicon"])
        self.assertEqual(
            [c["spelling"] for c in rec["candidates"]].count("ʾwd"), 1)
        rec = cand.generate("mard")
        self.assertEqual(rec["candidates"][0]["spelling"], "myrd")
        self.assertEqual(rec["candidates"][0]["evidence_type"],
                         "attested")

    def test_generated_not_top1(self):
        for trc, gold in GENERATED_NOT_TOP1:
            with self.subTest(word=trc):
                self.assertIn(norm(gold),
                              [norm(s) for s in spellings(trc)])
                self.assertNotEqual(norm(top1(trc)), norm(gold))

    def test_baseline_candidate_present_but_not_leading(self):
        rec = cand.generate_many(["kār"])[0]
        by = {c["spelling"]: c for c in rec["candidates"]}
        self.assertIn("kw", by)  # shipped converter's spelling
        self.assertIn("baseline", by["kw"]["rules"])
        self.assertEqual(rec["candidates"][0]["spelling"], "kʾr")

    def test_initial_e_uncertain_variant(self):
        """Initial ē: both y and ʾy are generated, but ʾy is never
        a rule — it carries R-uncertain-initial-e at 0.25."""
        by = by_spelling("ēd")
        self.assertIn("yd", by)
        self.assertIn("ʾyd", by)
        self.assertEqual(by["ʾyd"]["rules"],
                         ["R-uncertain-initial-e"])
        self.assertEqual(by["ʾyd"]["confidence"], 0.25)
        self.assertEqual(by["ʾyd"]["evidence_type"], "inferred")
        self.assertEqual(by["yd"]["spelling"], "yd")

    def test_unspecified_not_implemented(self):
        """ōstīgān's gold starts with h (unspecified in Phase 1):
        it is generated in neither configuration."""
        gold = norm("hwstygʾn")
        for kw in ({}, {"haplography": True, "short_maters": True}):
            self.assertNotIn(
                gold, [norm(s) for s in spellings("ōstīgān", **kw)])
        # ēstadan's gold has a root mater (ʾ) with no matching
        # vowel: a documented gap, not a rule.
        self.assertNotIn(norm("ystʾdn"),
                         [norm(s) for s in spellings("ēstadan")])


class TestFlagGating(unittest.TestCase):
    def test_r11_flagged(self):
        # Default: gwʾg exists only as the generic R3-absent
        # fallback, never labelled R11.
        by = by_spelling("gōwāg")
        self.assertIn("gwʾg", by)
        self.assertNotIn("R11", by["gwʾg"]["rules"])
        # Flagged: the same spelling is labelled R11, with a
        # confidence well below the preferred reading's 0.9.
        by = by_spelling("gōwāg", haplography=True)
        self.assertIn("gwʾg", by)
        self.assertIn("R11", by["gwʾg"]["rules"])
        self.assertLess(by["gwʾg"]["confidence"], 0.5)
        by = by_spelling("rāyēnīdan", haplography=True)
        self.assertIn("rʾynydn", by)
        self.assertIn("R11", by["rʾynydn"]["rules"])

    def test_r8_r9_r10_flagged(self):
        cases = [("bizešk", "bzyšk"),  # R8: short i -> y
                 ("abesar", "ʾbysr"),  # R9: short e -> y
                 ("barsom", "brswm")]  # R10: short o -> w
        for trc, gold in cases:
            with self.subTest(word=trc):
                self.assertNotIn(
                    norm(gold), [norm(s) for s in spellings(trc)])
                flagged = [norm(s) for s in spellings(
                    trc, short_maters=True)]
                self.assertIn(norm(gold), flagged)

    def test_default_equals_flags_off(self):
        for word in ("kār", "gōwāg", "bizešk", "ud", "ruwān"):
            default = cand.generate(word)
            explicit = cand.generate(word, short_maters=False,
                                     haplography=False)
            self.assertEqual(default, explicit)


class TestBaselineUnchanged(unittest.TestCase):
    # Recorded from the shipped converter (subprocess, --target
    # signs --mode auto, primary-letter reconstruction). If the
    # converter changes, this fails on purpose.
    WORDS = ["kār", "ābād", "adēn", "abē", "anōdag", "būdan", "dō",
             "ud", "burd", "ruwān", "mard", "čē", "abzār", "āz", "az"]
    EXPECTED = ["kw", "ʾbd", "ʾdw", "ʾb", "ʾwdd", "bdw", "d", "ʾwd",
                "bwd", "www", "mwd", "?", "ʾbzw", "ʾz", "ʾz"]

    def test_baseline_spellings_recorded(self):
        self.assertEqual(cand.baseline_spellings(self.WORDS),
                         self.EXPECTED)

    def test_baseline_independent_of_flags(self):
        """Flags change rule candidates only; the baseline spelling
        attached to a record never changes."""
        for word in ("gōwāg", "bizešk", "kār"):
            base = cand.generate_many([word])[0]["baseline"]
            flagged = cand.generate_many(
                [word], short_maters=True, haplography=True)[0]["baseline"]
            self.assertEqual(base, flagged)


class TestEvidenceHonesty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = [json.loads(l) for l in DATA.read_text(encoding="utf-8")
                .splitlines() if l.strip()]
        cls.rows = rows
        cls.lex = cand.Lexicons()
        cls.recs = cand.generate_many([r["trc"] for r in rows])

    def test_attested_means_lexicon(self):
        for r, rec in zip(self.rows, self.recs):
            for c in rec["candidates"]:
                if c["evidence_type"] == "attested":
                    # 'lexicon' is in the rules (the 'baseline' tag
                    # may additionally be present when the baseline
                    # spelling coincides with the lexicon spelling).
                    self.assertIn("lexicon", c["rules"], (r["trc"], c))
                    # The spelling is exactly a lexicon entry's
                    # (modulo the re-appended stem hyphen '-').
                    self.assertTrue(
                        any(sp == norm(c["spelling"])
                            for sp, _src in self.lex.entries.values()),
                        (r["trc"], c))

    def test_no_inferred_labelled_attested(self):
        for r, rec in zip(self.rows, self.recs):
            for c in rec["candidates"]:
                if "lexicon" not in c["rules"]:
                    self.assertEqual(c["evidence_type"], "inferred",
                                     (r["trc"], c))

    def test_confidence_never_one(self):
        for rec in self.recs:
            for c in rec["candidates"]:
                self.assertGreater(c["confidence"], 0)
                self.assertLess(c["confidence"], 1.0)

    def test_cap_and_truncation(self):
        for rec in self.recs:
            self.assertLessEqual(len(rec["candidates"]),
                                 cand.MAX_CANDIDATES)
        trunc = [rec for rec in self.recs if rec["truncated"]]
        self.assertEqual(len(trunc), 1)
        self.assertEqual(trunc[0]["input"], "rāyēnīdārīh")
        self.assertEqual(len(trunc[0]["candidates"]),
                         cand.MAX_CANDIDATES)


class TestCLI(unittest.TestCase):
    def run_cli(self, args, input_text):
        return subprocess.run(
            [sys.executable, str(MODULE), *args],
            input=input_text.encode("utf-8"), capture_output=True)

    def test_jsonl_shape(self):
        proc = self.run_cli(["-"], "kār ud\n")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        recs = [json.loads(l) for l in
                proc.stdout.decode("utf-8").splitlines() if l.strip()]
        self.assertEqual(len(recs), 2)
        for rec in recs:
            self.assertEqual(set(rec), {"input", "candidates",
                                        "baseline", "truncated",
                                        "flags"})
            for c in rec["candidates"]:
                self.assertEqual(set(c), {"spelling", "rules",
                                          "evidence_type", "confidence",
                                          "source"})

    def test_flags_change_only_flagged_candidates(self):
        base = self.run_cli(["-"], "bizešk gōwāg\n")
        flagged = self.run_cli(
            ["-", "--short-maters", "--haplography"], "bizešk gōwāg\n")
        self.assertEqual(base.returncode, 0)
        self.assertEqual(flagged.returncode, 0)
        rb = [json.loads(l) for l in
              base.stdout.decode("utf-8").splitlines()]
        rf = [json.loads(l) for l in
              flagged.stdout.decode("utf-8").splitlines()]
        # Baseline spellings identical; top-1 unchanged.
        for b, f in zip(rb, rf):
            self.assertEqual(b["baseline"], f["baseline"])
            self.assertEqual(b["candidates"][0]["spelling"],
                             f["candidates"][0]["spelling"])
        # Flagged run contains the R8/R11 spellings.
        self.assertIn("bzyšk", [c["spelling"] for c in rf[0]["candidates"]])
        self.assertIn("R11", [r for c in rf[1]["candidates"]
                              for r in c["rules"]
                              if c["spelling"] == "gwʾg"])

    def test_max_candidates_flag(self):
        proc = self.run_cli(["-", "--max-candidates", "3"],
                            "rāyēnīdārīh\n")
        rec = json.loads(proc.stdout.decode("utf-8").splitlines()[0])
        self.assertEqual(len(rec["candidates"]), 3)
        self.assertIs(rec["truncated"], True)


def main(argv=None):
    # Run THIS module's tests even when imported by
    # module_b_candidates_exp --test (unittest.main defaults to
    # __main__, which would then be the wrong module).
    unittest.main(module=sys.modules[__name__],
                  argv=(argv if argv is not None
                        else ["test_b_candidates_exp"]),
                  verbosity=2)


if __name__ == "__main__":
    main()
