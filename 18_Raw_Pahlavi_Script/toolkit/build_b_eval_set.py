#!/usr/bin/env python3
"""Build toolkit/b-eval-set.jsonl — the documented evaluation set for
Module B (reverse direction), see toolkit/evaluate_b.py.

Sources (nothing invented):
  * Dēnkard VI opening sentence — the same 17 words as
    toolkit/test_toolkit.py DENKARD (Madan 1911 print; transliteration
    after TITUS/Shaked 1979). Forward mode: auto.
  * Page-35 line 1, exact spelling (layer الف) — the same 7 words as
    toolkit/test_toolkit.py PAGE35_LINE1. Forward mode: translit.
  * KOSH pairs — ml-spelling/kosh-pairs-clean.jsonl, ONLY rows with
    split == "train" (809). The 90-word seq2seq test set
    (split == "test") is NEVER used for this set: using it would mix
    the spelling-model test set into a Module B evaluation. Overlap
    is judged at two levels and flagged overlaps_seq2seq_test=true:
      - word level: the same (trc, m) pair is in the test split
        (none occur — pair overlap is 0 by construction);
      - lemma level: the same dictionary entry_id feeds both a train
        pair and a test pair (12 train pairs: same lemma, different
        word form, e.g. train 'ahrām-' vs test 'ahrāftan'). These are
        flagged and reported separately by evaluate_b.py, excluded
        from the headline numbers.
    Any item whose transliteration (or M spelling) also occurs in the
    test split is flagged the same way (currently only the Dēnkard
    word "dād", denkard-17).

Item schema:
  {id, group, input_transliteration, forward_mode, correct_reading,
   m_spelling (KOSH only), entry_id (KOSH only),
   overlaps_seq2seq_test, in_ranker_tables, provenance}

correct_reading is the transliteration a reader wants back. Note it
is NOT always realisable: the forward heuristic drops vowel matres,
so e.g. kār -> kw signs can never yield "kār" again (see
evaluate_b.py, which also scores the consonantal skeleton).

in_ranker_tables (audit fix, 2026-12-03): True when the item's gold
M spelling — normalised exactly as the ranker table normalises it
(lowercase, parentheses stripped; see module_b_reverse.
load_attested_spellings) — is in that table, OR the reading itself
is a converter/huzwaresh lexicon key (rank 0 of the ranking). The
table is built from the same KOSH M spellings this set draws on, so
nearly every KOSH/page-35 item is flagged by construction (823 of
833 measured 2026-12-03; the 10 unflagged items are all Dēnkard
words with no M spelling and no lexicon key). evaluate_b.py reports
the flagged/unflagged split separately; the headline generalisation
number comes from the held-out set, not from this set. Deleting the
809 KOSH items was considered and rejected: the flag preserves the
data and makes the leak explicit instead.

Run: ~/workspace/venvs/v3test/bin/python toolkit/build_b_eval_set.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
KOSH_PATH = BASE / "ml-spelling" / "kosh-pairs-clean.jsonl"
OUT_PATH = HERE / "b-eval-set.jsonl"

sys.path.insert(0, str(HERE))
import module_b_reverse as mod_b  # noqa: E402


def table_norm(s: str) -> str:
    """The ranker table's own normalisation (module_b_reverse.
    load_attested_spellings): lowercase, parentheses stripped."""
    return s.lower().replace("(", "").replace(")", "")


def load_ranker_tables():
    """(attested M spellings, converter/huzwaresh lexicon keys).

    The attested set is module_b_reverse.load_attested_spellings()
    itself — the same table the ranking reads — so the flag below
    cannot drift from the table it describes."""
    attested = mod_b.load_attested_spellings()
    keys: set[str] = set()
    for path in (mod_b.CONV_LEXICON_PATH, mod_b.HUZ_LEXICON_PATH):
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            keys.update(w.lower() for w in raw.get("entries", {}))
    return attested, keys


def in_ranker_tables(m_spelling, reading, attested, keys) -> bool:
    """True when the item's gold M spelling (table-normalised) is in
    the ranker's attested-spelling table, or the reading itself is a
    converter/huzwaresh lexicon key (rank 0 of the ranking)."""
    if m_spelling is not None and table_norm(m_spelling) in attested:
        return True
    return reading.lower() in keys

DENKARD = ("(pad nām ī yazd) šnāyišn ī dādār ohrmazd, frāz āfrīgānīh "
           "ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād.")
PAGE35_LINE1 = "hklc ʾyc kʾl Y nywk Lʾ klt"  # translit, exact spelling

EDGE_PUNCT = "()[]<>,.;:!?\"'’‘«»“”…"


def main() -> int:
    attested, lex_keys = load_ranker_tables()
    rows = [json.loads(line) for line in
            KOSH_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    test_trc = {r["trc"] for r in rows if r["split"] == "test"}
    test_m = {r["m"] for r in rows if r["split"] == "test"}
    test_entry_ids = {r["entry_id"] for r in rows if r["split"] == "test"}
    items = []

    for i, raw in enumerate(DENKARD.split(), 1):
        word = raw.strip(EDGE_PUNCT)
        if not word:
            continue
        items.append({
            "id": f"denkard-{i:02d}",
            "group": "denkard",
            "input_transliteration": word,
            "forward_mode": "auto",
            "correct_reading": word,
            "m_spelling": None,
            "entry_id": None,
            "overlaps_seq2seq_test": word in test_trc or word in test_m,
            "in_ranker_tables": in_ranker_tables(
                None, word, attested, lex_keys),
            "provenance": {
                "source": "Dēnkard VI opening sentence",
                "source_ref": ("Madan 1911 print; transliteration after "
                               "TITUS/Shaked 1979; same sentence as "
                               "toolkit/test_toolkit.py DENKARD"),
            },
        })

    for i, spelling in enumerate(PAGE35_LINE1.split(), 1):
        items.append({
            "id": f"page35-{i:02d}",
            "group": "page35",
            "input_transliteration": spelling,
            "forward_mode": "translit",
            "correct_reading": spelling,
            "m_spelling": spelling,
            "entry_id": None,
            "overlaps_seq2seq_test": spelling in test_trc
            or spelling in test_m,
            "in_ranker_tables": in_ranker_tables(
                spelling, spelling, attested, lex_keys),
            "provenance": {
                "source": "Teaching-book print, p. 35, layer الف",
                "source_ref": ("Exact print spelling, same line as "
                               "toolkit/test_toolkit.py PAGE35_LINE1"),
            },
        })

    n = 0
    for r in rows:
        if r["split"] != "train":
            continue
        n += 1
        trc = r["trc"]
        note = None
        # Two KOSH entries carry a homograph number in front of the word
        # ("1 wāy-", "2 xwāh-"): the number is dictionary metadata, not
        # part of the word, and forward would split it into two tokens.
        # The word part is evaluated; the original trc is kept in the
        # provenance note.
        m = re.match(r"^\d+ (.+)$", trc)
        if m:
            note = f"homograph number stripped from trc {trc!r}"
            trc = m.group(1)
        prov = {
            "source": "KOSH/MPCD dictionary",
            "source_ref": f"entry {r['entry_id']}, split train",
            "m_spelling": r["m"],
        }
        if note:
            prov["note"] = note
        # Lemma-level overlap with the seq2seq test set: the same
        # dictionary entry feeds a test-split pair (different form).
        # Flagged and excluded from the headline numbers.
        lemma_overlap = r["entry_id"] in test_entry_ids
        if lemma_overlap:
            prov["note"] = ((prov.get("note", "") + "; ") if note else "") \
                + ("same dictionary entry as a seq2seq-test word "
                   "(different form)")
        items.append({
            "id": f"kosh-train-{n:04d}",
            "group": "kosh-train",
            "input_transliteration": trc,
            "forward_mode": "auto",
            "correct_reading": trc,
            "m_spelling": r["m"],
            "entry_id": r["entry_id"],
            "overlaps_seq2seq_test": lemma_overlap,
            "in_ranker_tables": in_ranker_tables(
                r["m"], trc, attested, lex_keys),
            "provenance": prov,
        })

    OUT_PATH.write_text(
        "\n".join(json.dumps(it, ensure_ascii=False) for it in items)
        + "\n", encoding="utf-8")
    print(f"wrote {len(items)} items to {OUT_PATH}")
    print("  denkard: "
          f"{sum(1 for it in items if it['group'] == 'denkard')}, "
          "page35: "
          f"{sum(1 for it in items if it['group'] == 'page35')}, "
          "kosh-train: "
          f"{sum(1 for it in items if it['group'] == 'kosh-train')}")
    print("  overlaps_seq2seq_test: "
          f"{[it['id'] for it in items if it['overlaps_seq2seq_test']]}")
    print("  in_ranker_tables: "
          f"{sum(1 for it in items if it['in_ranker_tables'])} flagged, "
          f"{sum(1 for it in items if not it['in_ranker_tables'])} "
          "unflagged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
