#!/usr/bin/env python3
"""Tests for the experimental-v2 ranking strategy (Module B).

Run: ~/workspace/venvs/v3test/bin/python toolkit/test_ranking_experimental.py
(or: python3 -m unittest test_ranking_experimental -v)

Scope (ranking-improvement experiment, conditions 1-3, 7-9):
  * strategy="baseline" (the default) reproduces the pre-change
    behaviour byte-for-byte: Dēnkard + page-35 snapshot hashes recorded
    BEFORE the change, and TOOTH-alone still [d, g, y, δ].
  * strategy="experimental-v2" applies exactly two ranking changes:
    (a) staged construction (rank 0 -> 1 -> 2 -> 3) also for small
        words whose whole candidate space fits the cap;
    (b) rank-1 attested spellings ordered by TITUS frequency of their
        skeleton (descending), then fewest maters, then alphabetically.
  * Condition 8: no inferred-validity candidate ever precedes an
    attested-validity one in experimental-v2 output (property test on
    the Dēnkard + page-35 + first-30-KOSH-train subset). The
    rank-1/rank-2 merge is NOT implemented: merging the two tiers by
    frequency would let an inferred skeleton outrank a documented
    spelling, so it is recorded here as rejected, not built.
  * Condition 5 interaction, stated plainly instead of hidden: change
    (a) runs the large path's rank-derived kind assignment for small
    words too, so on 10 candidates in the 54-word subset the kind is
    re-derived from its rank (inferred -> attested-spelling, never the
    reverse). The derivation RULES are unchanged — every kind comes
    from the same attested/rank-1/rank-2/fallback rules the large path
    already uses, and every interpretation_confidence equals
    confidence_for(kind, rank_index) — but the kind STRING is not
    byte-identical to baseline for those 10 small-word candidates,
    because baseline's small-word path never computed rank 1 at all.
    The exact list is asserted below so any drift is visible.

The 90-word seq2seq test set is never used here.
"""

import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
MODULE_B = HERE / "module_b_reverse.py"
EVAL_SET = HERE / "b-eval-set.jsonl"

sys.path.insert(0, str(HERE))
import evaluate_b
import module_b_reverse as mod_b

DENKARD = ("(pad nām ī yazd) šnāyišn ī dādār ohrmazd, frāz āfrīgānīh "
           "ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād.")
PAGE35_LINE1 = "hklc ʾyc kʾl Y nywk Lʾ klt"  # translit, exact spelling

# Baseline snapshots recorded BEFORE the experimental-v2 change
# (candidates + truncated + full per-candidate provenance, hashed):
#   sha256(json.dumps(snap, ensure_ascii=False, sort_keys=True))
DENKARD_BASELINE_HASH = (
    "fb831087c03417d8b3da21e3b9411be4fdbc2702ead43291cbe9e7d35ae25f57")
PAGE35_BASELINE_HASH = (
    "d3f4c11bcc7df717f27eff350839f7020c437059e45be62c64d9ed909c9ed8d7")

ATTESTED_KINDS = {"converter-lexicon", "huzwaresh-lexicon",
                  "attested-spelling"}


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


def snapshot(rev, mehraban_text: str):
    """Full per-word output (candidates + truncated + provenance) in
    the exact shape the pre-change hashes were recorded with."""
    out = []
    for tok in mehraban_text.split():
        cands, trunc, prov = rev.reverse_word(mod_b.strip_edges(tok))
        out.append({
            "input": tok, "candidates": cands, "truncated": trunc,
            "prov": [(p.get("candidate"), p.get("kind"),
                      p.get("source_validity"),
                      p.get("interpretation_confidence"))
                     for p in prov if "candidate" in p]})
    return out


def snap_hash(rev, mehraban_text: str) -> str:
    blob = json.dumps(snapshot(rev, mehraban_text),
                      ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def kindmap(prov):
    return {p["candidate"]: (p["kind"], p["source_validity"],
                             p["interpretation_confidence"])
            for p in prov if "candidate" in p}


def is_attested_kind(kind: str) -> bool:
    return kind in ATTESTED_KINDS or kind.startswith("source-exception")


def eval_subset():
    """Dēnkard (17) + page-35 (7) + first 30 KOSH-train items, with
    their forward Mehraban tokens (same subset as
    test_b_evaluation.TestLiveEvalSubset)."""
    items = [json.loads(line) for line in
             EVAL_SET.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    kosh = [it for it in items if it["group"] == "kosh-train"][:30]
    rest = [it for it in items if it["group"] != "kosh-train"]
    sub = rest + kosh
    return sub, evaluate_b.forward_all(sub)


class TestStrategyValidation(unittest.TestCase):
    def test_invalid_strategy_raises(self):
        for bad in ("bogus", "experimental-v1", "", "BASELINE"):
            with self.assertRaises(ValueError, msg=bad):
                mod_b.Reverser(strategy=bad)

    def test_default_is_baseline(self):
        self.assertEqual(mod_b.Reverser().strategy, "baseline")
        self.assertEqual(mod_b.Reverser(strategy="baseline").strategy,
                         "baseline")
        self.assertEqual(
            mod_b.Reverser(strategy="experimental-v2").strategy,
            "experimental-v2")


class TestBaselineUnchanged(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = mod_b.Reverser()
        cls.explicit = mod_b.Reverser(strategy="baseline")
        cls.denkard = forward(DENKARD, "auto")
        cls.page35 = forward(PAGE35_LINE1, "translit")

    def test_default_matches_explicit_baseline(self):
        """Reverser() with no argument == Reverser(strategy="baseline")
        on both sentences, candidates + truncated + provenance."""
        for text in (self.denkard, self.page35):
            self.assertEqual(snapshot(self.base, text),
                             snapshot(self.explicit, text))

    def test_denkard_snapshot_hash(self):
        """Byte-for-byte baseline output on the Dēnkard sentence,
        compared against the hash recorded before the change."""
        self.assertEqual(snap_hash(self.base, self.denkard),
                         DENKARD_BASELINE_HASH)

    def test_page35_snapshot_hash(self):
        """Byte-for-byte baseline output on page-35 line 1, compared
        against the hash recorded before the change."""
        self.assertEqual(snap_hash(self.base, self.page35),
                         PAGE35_BASELINE_HASH)

    def test_tooth_alone_baseline(self):
        """B (condition 3): TOOTH alone in baseline is still the
        mapping order [d, g, y, δ], attested 'ī' last."""
        cands, trunc, prov = self.base.reverse_word(
            "TOOTH", from_signs=True)
        self.assertEqual(cands, ["d", "g", "y", "δ", "e", "ē", "i", "ī"])
        self.assertIs(trunc, False)
        entry = next(p for p in prov if p.get("candidate") == "ī")
        self.assertEqual(entry["kind"], "huzwaresh-lexicon")
        self.assertEqual(entry["source_validity"], "attested")
        self.assertEqual(entry["interpretation_confidence"], 0.66)

    def test_small_word_klt_baseline(self):
        cands, _trunc, _prov = self.base.reverse_word(
            "KAPH+LAMEDH+TAW", from_signs=True)
        self.assertEqual(cands, ["klt", "klṭ"])


class TestExperimentalV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = mod_b.Reverser()
        cls.exp = mod_b.Reverser(strategy="experimental-v2")

    def test_tooth_alone_small_word_staging(self):
        """Change (a): the small word TOOTH is staged, so the
        attested readings lead instead of the mapping-order list:
        huzwaresh 'ī' first (rank 0), attested spelling 'y' second
        (rank 1), then the TITUS skeletons and the mapping filler."""
        cands, trunc, prov = self.exp.reverse_word(
            "TOOTH", from_signs=True)
        self.assertEqual(cands, ["ī", "y", "d", "g", "e", "δ", "ē", "i"])
        self.assertIs(trunc, False)
        by_cand = {p["candidate"]: p for p in prov if "candidate" in p}
        self.assertEqual(by_cand["ī"]["kind"], "huzwaresh-lexicon")
        self.assertEqual(by_cand["ī"]["interpretation_confidence"], 0.8)
        self.assertEqual(by_cand["y"]["kind"], "attested-spelling")
        self.assertEqual(by_cand["y"]["interpretation_confidence"], 0.68)

    def test_page35_la_small_word_staging(self):
        """Change (a) on the page-35 word Lʾ: baseline buries the
        attested 'nē' last; experimental-v2 puts it first."""
        token = forward("Lʾ", "translit").strip()
        cb, _tb, _pb = self.base.reverse_word(mod_b.strip_edges(token))
        ce, _te, pe = self.exp.reverse_word(mod_b.strip_edges(token))
        self.assertEqual(cb, ["lʾ", "lḥ", "la", "lā", "lo", "lō", "nē"])
        self.assertEqual(ce, ["nē", "lʾ", "la", "lḥ", "lā", "lo", "lō"])
        entry = next(p for p in pe if p.get("candidate") == "nē")
        self.assertEqual(entry["kind"], "huzwaresh-lexicon")
        self.assertEqual(entry["interpretation_confidence"], 0.8)

    def test_rank1_reorder_nay(self):
        """Change (b): 'nāy' rank-1 spellings go from alphabetical
        [ny, rg, wd] to TITUS-skeleton-frequency order [wd, ny, rg]
        (skeleton freqs wd 211, ny 188, rg 21)."""
        token = forward("nāy", "auto").strip()
        cb, _tb, pb = self.base.reverse_word(mod_b.strip_edges(token))
        ce, _te, pe = self.exp.reverse_word(mod_b.strip_edges(token))
        kb, ke = kindmap(pb), kindmap(pe)
        r1b = [c for c in cb if kb[c][0] == "attested-spelling"]
        r1e = [c for c in ce if ke[c][0] == "attested-spelling"]
        self.assertEqual(r1b, ["ny", "rg", "wd"])
        self.assertEqual(r1e, ["wd", "ny", "rg"])

    def test_rank1_ordering_rule(self):
        """Change (b), stated as the rule: within experimental-v2 the
        attested-spelling candidates of a word are sorted by
        (-TITUS freq of skeleton, fewest maters, alphabetical).
        Checked on 'nērōg' (6 rank-1 spellings)."""
        token = forward("nērōg", "auto").strip()
        ce, _te, pe = self.exp.reverse_word(mod_b.strip_edges(token))
        ke = kindmap(pe)
        r1e = [c for c in ce if ke[c][0] == "attested-spelling"]
        self.assertEqual(len(r1e), 6)
        self.assertEqual(
            r1e, ["rwd", "rng", "nwg", "wrg", "wny", "rwy"])
        keys = [(-self.exp.titus.get(mod_b.skeleton(c), 0),
                 sum(1 for ch in c if ch in mod_b.VOWELS), c)
                for c in r1e]
        self.assertEqual(keys, sorted(keys))

    def test_condition8_property_eval_subset(self):
        """Condition 8 (property test): in experimental-v2 output, no
        inferred-validity candidate ever precedes an attested-validity
        one — on the Dēnkard + page-35 + first-30-KOSH-train subset."""
        sub, mehraban = eval_subset()
        for it in sub:
            tok = mehraban[it["id"]]
            if "?" in tok:
                continue
            _c, _t, prov = self.exp.reverse_word(
                mod_b.strip_edges(tok))
            seen_inferred = False
            for p in prov:
                if "candidate" not in p:
                    continue
                if is_attested_kind(p["kind"]):
                    self.assertFalse(
                        seen_inferred,
                        f"{it['id']}: attested {p['candidate']!r} "
                        f"({p['kind']}) after an inferred candidate")
                else:
                    self.assertEqual(p["source_validity"], "inferred")
                    seen_inferred = True

    def test_difference_is_order_only_eval_subset(self):
        """The experiment only reorders: on the 54-word subset the
        candidate SET is identical for every word, and 10 words
        change order (4 Dēnkard ī-words, 3 page-35 words, 3 KOSH)."""
        sub, mehraban = eval_subset()
        ndiff = 0
        for it in sub:
            tok = mehraban[it["id"]]
            if "?" in tok:
                continue
            cb, _tb, _pb = self.base.reverse_word(
                mod_b.strip_edges(tok))
            ce, _te, _pe = self.exp.reverse_word(
                mod_b.strip_edges(tok))
            self.assertEqual(set(cb), set(ce), it["id"])
            if cb != ce:
                ndiff += 1
        self.assertEqual(ndiff, 10)

    def test_provenance_rules_unchanged(self):
        """Condition 5, as derivation rules: every experimental-v2
        candidate's (source_validity, interpretation_confidence)
        equals confidence_for(kind, rank_index) — the same formula,
        with the new rank index. And kind changes vs baseline go
        only one way (inferred -> attested-spelling, the rank-1 kind
        baseline's small-word path never assigned); no documented
        reading is ever demoted. The exact list is asserted so the
        interaction stays visible (see the module docstring)."""
        sub, mehraban = eval_subset()
        changes = []
        for it in sub:
            tok = mehraban[it["id"]]
            if "?" in tok:
                continue
            cb, _tb, pb = self.base.reverse_word(
                mod_b.strip_edges(tok))
            ce, _te, pe = self.exp.reverse_word(
                mod_b.strip_edges(tok))
            kb, ke = kindmap(pb), kindmap(pe)
            for rank_index, c in enumerate(ce):
                validity, conf = mod_b.confidence_for(ke[c][0],
                                                      rank_index)
                self.assertEqual(ke[c][1], validity, (it["id"], c))
                self.assertEqual(ke[c][2], conf, (it["id"], c))
            for c in set(cb) & set(ce):
                if kb[c][0] != ke[c][0]:
                    self.assertFalse(is_attested_kind(kb[c][0]),
                                     (it["id"], c, kb[c][0], ke[c][0]))
                    self.assertEqual(ke[c][0], "attested-spelling",
                                     (it["id"], c, kb[c][0], ke[c][0]))
                    changes.append((it["id"], c, kb[c][0], ke[c][0]))
        self.assertEqual(changes, [
            ("denkard-03", "y", "corpus-skeleton", "attested-spelling"),
            ("denkard-06", "y", "corpus-skeleton", "attested-spelling"),
            ("denkard-11", "y", "corpus-skeleton", "attested-spelling"),
            ("denkard-13", "y", "corpus-skeleton", "attested-spelling"),
            ("page35-03", "kʾl", "inverted-mapping", "attested-spelling"),
            ("page35-04", "y", "corpus-skeleton", "attested-spelling"),
            ("page35-06", "lʾ", "inverted-mapping", "attested-spelling"),
            ("page35-07", "klt", "inverted-mapping", "attested-spelling"),
            ("kosh-train-0002", "ʾb", "inverted-mapping",
             "attested-spelling"),
            ("kosh-train-0015", "ʾb", "inverted-mapping",
             "attested-spelling"),
        ])


class TestExperimentalCLI(unittest.TestCase):
    def test_cli_flag_baseline_matches_default(self):
        """--ranking-strategy baseline == no flag, record for record."""
        mehraban = forward(PAGE35_LINE1, "translit")
        default = run([sys.executable, MODULE_B, "-"],
                      input_text=mehraban)
        flagged = run([sys.executable, MODULE_B, "-",
                       "--ranking-strategy", "baseline"],
                      input_text=mehraban)
        self.assertEqual(default.returncode, 0)
        self.assertEqual(flagged.returncode, 0)
        self.assertEqual(default.stdout, flagged.stdout)

    def test_cli_flag_experimental_differs(self):
        """--ranking-strategy experimental-v2 changes the order (and
        only the order) on page-35 line 1: 2 of 7 records differ."""
        mehraban = forward(PAGE35_LINE1, "translit")
        base = run([sys.executable, MODULE_B, "-"], input_text=mehraban)
        exp = run([sys.executable, MODULE_B, "-",
                   "--ranking-strategy", "experimental-v2"],
                  input_text=mehraban)
        self.assertEqual(exp.returncode, 0, exp.stderr.decode())
        recs_b = [json.loads(l) for l in
                  base.stdout.decode("utf-8").splitlines() if l.strip()]
        recs_e = [json.loads(l) for l in
                  exp.stdout.decode("utf-8").splitlines() if l.strip()]
        self.assertEqual(len(recs_b), 7)
        self.assertEqual(len(recs_e), 7)
        ndiff = sum(1 for rb, re_ in zip(recs_b, recs_e)
                    if rb["candidates"] != re_["candidates"])
        self.assertEqual(ndiff, 2)
        for rb, re_ in zip(recs_b, recs_e):
            self.assertEqual(set(rb["candidates"]),
                             set(re_["candidates"]))
            self.assertEqual(set(rb), {"input", "candidates", "certain",
                                       "truncated", "provenance"})
            self.assertIs(re_["certain"], False)

    def test_cli_flag_invalid_choice_exits_2(self):
        proc = run([sys.executable, MODULE_B, "-",
                    "--ranking-strategy", "bogus"], input_text="klt")
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
