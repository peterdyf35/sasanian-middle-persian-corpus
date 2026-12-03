#!/usr/bin/env python3
"""Tests for the independent held-out Module B evaluation set
(toolkit/b-eval-heldout.jsonl, built by build_b_eval_heldout.py).

Run: ~/workspace/venvs/v3test/bin/python toolkit/test_b_eval_heldout.py
(or: python3 -m unittest test_b_eval_heldout -v)

  Held-out set: 202 items, all group "openampd", same schema as the
  main eval set (toolkit/b-eval-set.jsonl); forward_mode "auto";
  m_spelling / entry_id null; provenance source OpenAMPD for every
  item; no input word occurs in the main eval set (checked at word
  level, not just by id — ids alone cannot prove it, since the two
  sets use different id prefixes). The overlap comparison is
  hyphen-normalised (audit fix, 2026-12-03): the main set's
  hyphenated inputs "zan-", "b-", "kār-framān" match the
  hyphenless OpenAMPD words "zan", "b", "kārframān", which the raw
  comparison let slip in; the rebuild (36 documents, MP0404 added)
  replaced them with "aškānīzag", "dēnabzūd", "hammōzag".
  Whole documents: every eligible word of the held-out documents
  appears exactly once — no within-document sampling (a word shared
  by several documents is attributed to the first one containing
  it).
  Selection: the sorted-order greedy rule (build_b_eval_heldout.
  select_docs) reproduces the recorded HELDOUT_DOCS list.
  Flags: overlaps_seq2seq_test is recomputed from the 90-word seq2seq
  test split and spot-checked by hand (positive: "hamāg" is test-split
  trc "hamāg", m "hʾmʾg"; negative: "dādēn" is in neither test column);
  in_ranker_tables is recomputed from the ranker's tables (lexicon
  keys any/kē/māh/mard; no held-out word is an attested M spelling).
  Determinism: re-running the builder reproduces the file
  byte-for-byte.

Note on TITUS: 380 of the 709 OpenAMPD words outside the main set
also occur in the TITUS wordlist (case-insensitive match; same
language, expected). That is NOT tested as an exclusion — TITUS
feeds the ranking only with consonantal skeletons + frequencies,
never with these readings, and no held-out item comes from TITUS:
provenance says OpenAMPD for every item, which is what this file
asserts. (Before the hyphen-normalisation rebuild: 384 of 716.)
"""

import json
import subprocess
import sys
import unicodedata
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
HELDOUT = HERE / "b-eval-heldout.jsonl"
MAIN_EVAL_SET = HERE / "b-eval-set.jsonl"
BUILDER = HERE / "build_b_eval_heldout.py"

sys.path.insert(0, str(HERE))
import build_b_eval_heldout as builder


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def doc_of(item: dict) -> str:
    """Document id from the item's provenance source_ref."""
    ref = item["provenance"]["source_ref"]
    return ref.split("/")[-1].split(".")[0]


class TestHeldoutSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = load_jsonl(HELDOUT)
        cls.main = load_jsonl(MAIN_EVAL_SET)
        # Hyphen-normalised main-set keys (builder.load_main_inputs):
        # held-out words never contain a hyphen, so the normalised
        # set is the right comparison for every check below.
        cls.main_inputs = builder.load_main_inputs()
        cls.main_ids = {it["id"] for it in cls.main}
        cls.test_trc, cls.test_m = builder.load_seq2seq_test_words()

    def test_count_and_ids(self):
        # 150–300 unique words (task target); 202 measured 2026-12-03
        # and unchanged by the hyphen-normalisation rebuild (3 words
        # out, 3 words in).
        self.assertEqual(len(self.items), 202)
        inputs = [it["input_transliteration"] for it in self.items]
        self.assertEqual(len(set(inputs)), len(inputs))  # unique words
        self.assertEqual(
            [it["id"] for it in self.items],
            [f"openampd-{i:04d}" for i in range(1, len(self.items) + 1)])
        # Audit fix: the three hyphen-slipped words are gone, the
        # three MP0404 replacements are in.
        self.assertNotIn("zan", inputs)
        self.assertNotIn("kārframān", inputs)
        self.assertNotIn("b", inputs)
        for w in ("aškānīzag", "dēnabzūd", "hammōzag"):
            self.assertIn(w, inputs)

    def test_schema_matches_main_set(self):
        """Same fields as the main eval set; held-out values fixed."""
        main_keys = set(self.main[0])
        for it in self.items:
            self.assertEqual(set(it), main_keys)
            self.assertEqual(it["group"], "openampd")
            self.assertEqual(it["forward_mode"], "auto")
            self.assertEqual(it["correct_reading"],
                             it["input_transliteration"])
            self.assertIsNone(it["m_spelling"])
            self.assertIsNone(it["entry_id"])
            self.assertIsInstance(it["overlaps_seq2seq_test"], bool)
            self.assertIsInstance(it["in_ranker_tables"], bool)
            word = it["input_transliteration"]
            # NFC, lowercase, alphabetic only (builder filter).
            self.assertEqual(unicodedata.normalize("NFC", word), word)
            self.assertEqual(word.lower(), word)
            self.assertTrue(builder.is_alpha_token(word))
            self.assertEqual(it["provenance"]["source"],
                             "OpenAMPD (CC BY-NC-SA 4.0)")
            self.assertTrue(it["provenance"]["source_ref"].startswith(
                "OpenAMPD TEI 03_OpenAMPD/original/"))
            self.assertIn(doc_of(it), builder.HELDOUT_DOCS)

    def test_no_item_from_main_set_sources(self):
        """No item came from KOSH / TITUS / page35: provenance says
        OpenAMPD for every item, and no input word (not just id)
        occurs anywhere in the main eval set — compared
        hyphen-normalised, so "zan" cannot hide behind main-set
        "zan-" (audit fix, 2026-12-03)."""
        for it in self.items:
            self.assertNotIn(it["id"], self.main_ids)
            self.assertNotIn(builder.norm_key(it["input_transliteration"]),
                             self.main_inputs)
            self.assertNotIn("KOSH", it["provenance"]["source"])
            self.assertNotIn("TITUS", it["provenance"]["source"])
            self.assertNotIn("page35", it["provenance"]["source_ref"])

    def test_whole_documents(self):
        """Every eligible word of the held-out documents appears
        exactly once — no sampling inside a document. A word shared
        by several documents is attributed to the FIRST document
        (in HELDOUT_DOCS order) containing it (global dedupe, first
        occurrence wins); every listed document contributes at least
        one word."""
        by_doc: dict[str, set[str]] = {}
        for it in self.items:
            by_doc.setdefault(doc_of(it), set()).add(
                it["input_transliteration"])
        self.assertEqual(set(by_doc), set(builder.HELDOUT_DOCS))
        seen: set[str] = set()
        for doc_id in builder.HELDOUT_DOCS:
            eligible = {w for w in builder.doc_words(
                builder.OPENAMPD_DIR / f"{doc_id}.xml")
                if w not in self.main_inputs}
            first_here = eligible - seen
            self.assertGreater(len(first_here), 0, doc_id)
            self.assertEqual(by_doc[doc_id], first_here, doc_id)
            seen |= eligible

    def test_selection_rule_reproduces_docs(self):
        """The documented greedy rule (sorted xml:id order, stop at
        TARGET_N unique eligible words) yields exactly HELDOUT_DOCS."""
        per_doc = {p.stem: builder.doc_words(p) for p in
                   sorted(builder.OPENAMPD_DIR.glob("*.xml"))}
        self.assertEqual(
            builder.select_docs(per_doc, self.main_inputs),
            list(builder.HELDOUT_DOCS))
        self.assertEqual(len(builder.HELDOUT_DOCS), 36)

    def test_flag_correct(self):
        """overlaps_seq2seq_test recomputed from the test split; the
        flagged words are exactly the six word-level overlaps."""
        flagged = sorted(it["input_transliteration"] for it in self.items
                         if it["overlaps_seq2seq_test"])
        self.assertEqual(flagged,
                         ["bay", "hamāg", "kē", "nar", "nēm", "ādur"])
        for it in self.items:
            word = it["input_transliteration"]
            self.assertEqual(
                it["overlaps_seq2seq_test"],
                word in self.test_trc or word in self.test_m, word)
        # Hand-checked: "hamāg" IS test-split trc "hamāg" (m "hʾmʾg",
        # entry bac5631b...); "dādēn" is in neither test column.
        by_word = {it["input_transliteration"]: it for it in self.items}
        self.assertTrue(by_word["hamāg"]["overlaps_seq2seq_test"])
        self.assertIn("hamāg", self.test_trc)
        self.assertFalse(by_word["dādēn"]["overlaps_seq2seq_test"])
        self.assertNotIn("dādēn", self.test_trc)
        self.assertNotIn("dādēn", self.test_m)
        self.assertFalse(by_word["bun"]["overlaps_seq2seq_test"])

    def test_in_ranker_tables_flag(self):
        """in_ranker_tables recomputed from the ranker's tables: the
        flagged words are exactly the four converter/huzwaresh
        lexicon keys (any, kē, māh, mard); no held-out word is an
        attested M spelling, so the table half of the flag never
        fires here. The three hyphen-slipped words are absent, so
        they cannot be flagged or unflagged either way."""
        attested, lex_keys = builder.load_ranker_tables()
        flagged = sorted(it["input_transliteration"] for it in self.items
                         if it["in_ranker_tables"])
        self.assertEqual(flagged, ["any", "kē", "mard", "māh"])
        for it in self.items:
            word = it["input_transliteration"]
            self.assertEqual(
                it["in_ranker_tables"],
                builder.in_ranker_tables(word, attested, lex_keys), word)
            self.assertNotIn(
                word.lower().replace("(", "").replace(")", ""),
                attested, word)
        by_word = {it["input_transliteration"]: it for it in self.items}
        # Hand-checked: "māh" IS a huzwaresh-lexicon key; "dādēn"
        # is neither a lexicon key nor an attested spelling.
        self.assertTrue(by_word["māh"]["in_ranker_tables"])
        self.assertIn("māh", lex_keys)
        self.assertFalse(by_word["dādēn"]["in_ranker_tables"])
        self.assertNotIn("dādēn", lex_keys)
        self.assertFalse(by_word["bun"]["in_ranker_tables"])

    def test_deterministic_rebuild(self):
        """Re-running the builder reproduces the file byte-for-byte."""
        before = HELDOUT.read_bytes()
        proc = subprocess.run([sys.executable, str(BUILDER)],
                              capture_output=True)
        self.assertEqual(proc.returncode, 0,
                         proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(HELDOUT.read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
