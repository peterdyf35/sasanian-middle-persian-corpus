#!/usr/bin/env python3
"""Build toolkit/b-eval-heldout.jsonl — an INDEPENDENT held-out evaluation
set for Module B (reverse direction), see toolkit/evaluate_b.py.

Independence (condition 6 of the ranking experiment): the set is drawn
from OpenAMPD, a source that was used NOWHERE in building the Module B
ranking. The ranking (toolkit/module_b_reverse.py) is built from:
  * KOSH M spellings (ml-spelling/kosh-pairs-clean.jsonl),
  * TITUS word skeletons (ml-spelling/ocr/titus-words-clean.txt),
  * page-35 print spellings (ml-spelling/page35-pairs.jsonl),
  * the converter lexicon (converter/lexicon.json) and the huzwaresh
    lexicon (ml-spelling/huzwaresh-lexicon.json).
OpenAMPD (03_OpenAMPD/original/*.xml, CC BY-NC-SA 4.0) is none of
those. Note on a possible confusion: ml-spelling/openampd-pretrain.jsonl
exists, but it belongs to the seq2seq SPELLING model (ml-spelling/),
not to the Module B ranking — so OpenAMPD stays independent for THIS
experiment.

Split is SOURCE-based, not a random word split (condition 6): whole
OpenAMPD documents are the split units. Documents are taken in sorted
xml:id order, greedily, until the unique-word target is reached; no
random sampling is involved, so the build is deterministic by
construction (re-running it reproduces the file byte-for-byte — verified
by toolkit/test_b_eval_heldout.py). The 35 documents selected by this
rule for TARGET_N = 200 (202 unique words, measured 2026-12-03) are
recorded in HELDOUT_DOCS below; test_b_eval_heldout.py re-derives the
list from the corpus with select_docs() and asserts it matches.

Words come from the transcription layer (div type="transcription"):
the phonetic transliteration (trc), the same convention as the KOSH
trc words of the main eval set and the converter's --mode auto input.
The transliteration layer (div type="transliteration", sign-level
trl) is NOT used. 23 of the 152 documents have no transcription div
and contribute nothing.

Filters (same policy as the main set, build_b_eval_set.py):
  * NFC-normalise, lowercase. (190 raw tokens in the corpus are NFD;
    without NFC the same word would appear twice and the converter
    would see a different byte string.)
  * Keep only tokens whose every character is a Unicode letter
    (category L). This drops digits ("49", "1"), brackets ("tar-[",
    "[āwišt]"), editorial marks ("…..", "?]", "Huzād(?)") and
    hyphenated compounds ("ī-tang", "Zādān-Farrox", "Māh-vindād").
  * NO pre-filtering on forward convertibility: words with č/ǰ/γ
    (e.g. "čak", "ǰaw", "rōγn") stay in; evaluate_b.py counts them
    as forward-failed, not scored.
  * Words already in the main eval set (toolkit/b-eval-set.jsonl,
    all groups, lowercased input) are EXCLUDED — 167 OpenAMPD words
    fall out this way. This is the word-level non-overlap the test
    file checks, and it also keeps out readings whose M spellings
    feed the ranking's attested-spelling table.
  * Deduplicate globally, first occurrence wins (document order, then
    first-appearance order within a document).

Item schema (same as the main set):
  {id, group, input_transliteration, forward_mode, correct_reading,
   m_spelling, entry_id, overlaps_seq2seq_test, provenance}
group is "openampd", forward_mode is "auto", m_spelling and entry_id
are null (OpenAMPD has neither). correct_reading is the input word.

overlaps_seq2seq_test is flagged at WORD level only: the word (or its
M spelling — here just the word, there is no M) occurs in the trc or m
column of the 90-word seq2seq test split (ml-spelling/kosh-pairs-
clean.jsonl, split == "test"). Lemma-level overlap is meaningless for
OpenAMPD (no entry_id), so it is NOT computed. 6 of the 202 words are
flagged (bay, hamāg, kē, nar, nēm, ādur); evaluate_b.py reports them
separately and excludes them from the headline numbers, exactly as it
does for the main set.

Honesty notes (measured 2026-12-03):
  * No held-out word equals any attested M spelling used by the
    ranking (KOSH M + kosh-m.txt + page-35), so rank 1 can never emit
    the correct reading directly from its table.
  * 384 of the 716 OpenAMPD words outside the main set also occur in
    the TITUS wordlist — expected for two corpora of the same
    language, and NOT item provenance: TITUS feeds the ranking only
    with consonantal skeletons + frequencies, never with these
    readings, and no held-out item comes from TITUS (provenance says
    OpenAMPD for every item).

The main eval set (b-eval-set.jsonl), evaluate_b.py and converter/
are untouched by this builder. Run:
  ~/workspace/venvs/v3test/bin/python toolkit/build_b_eval_heldout.py
"""

from __future__ import annotations

import json
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = BASE.parent
OPENAMPD_DIR = REPO / "03_OpenAMPD" / "original"
MAIN_EVAL_SET = HERE / "b-eval-set.jsonl"
KOSH_PATH = BASE / "ml-spelling" / "kosh-pairs-clean.jsonl"
OUT_PATH = HERE / "b-eval-heldout.jsonl"

TEI_NS = {"tei": "http://www.tei-c.org/ns/1.0"}
TARGET_N = 200  # unique eligible words; greedy stop threshold

# Documents selected by the sorted-order greedy rule for TARGET_N = 200
# (202 unique words). The builder uses this literal; select_docs()
# below is the rule that produced it, and test_b_eval_heldout.py
# asserts the rule reproduces this literal from the corpus.
HELDOUT_DOCS = (
    "MP0003", "MP0004", "MP0005", "MP0008", "MP0009", "MP0013",
    "MP0022", "MP0023", "MP0024", "MP0026", "MP0028", "MP0030",
    "MP0032", "MP0044", "MP0045", "MP0046", "MP0047", "MP0048",
    "MP0067", "MP0068", "MP0069", "MP0070", "MP0071", "MP0072",
    "MP0073", "MP0074", "MP0075", "MP0076", "MP0085", "MP0093",
    "MP0147", "MP0286", "MP0401", "MP0402", "MP0403",
)


def is_alpha_token(token: str) -> bool:
    """True when every character is a Unicode letter (category L)."""
    return bool(token) and all(
        unicodedata.category(ch).startswith("L") for ch in token)


def doc_words(path: Path) -> list[str]:
    """Alphabetic transcription tokens of one OpenAMPD TEI document,
    NFC-normalised and lowercased, deduplicated in first-appearance
    order. Documents without a transcription div yield []."""
    root = ET.parse(path).getroot()
    words: list[str] = []
    seen: set[str] = set()
    for div in root.findall('.//tei:div[@type="transcription"]', TEI_NS):
        for raw in "".join(div.itertext()).split():
            word = unicodedata.normalize("NFC", raw).lower()
            if is_alpha_token(word) and word not in seen:
                seen.add(word)
                words.append(word)
    return words


def load_main_inputs() -> set[str]:
    """Lowercased input_transliteration values of the main eval set."""
    return {
        json.loads(line)["input_transliteration"].lower()
        for line in MAIN_EVAL_SET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def load_seq2seq_test_words() -> tuple[set[str], set[str]]:
    """(test trc, test m) of the 90-word seq2seq test split, lowercased."""
    rows = [json.loads(line) for line in
            KOSH_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    test_trc = {r["trc"].lower() for r in rows if r["split"] == "test"}
    test_m = {r["m"].lower() for r in rows if r["split"] == "test"}
    return test_trc, test_m


def select_docs(per_doc: dict[str, list[str]], main_inputs: set[str],
                target: int = TARGET_N) -> list[str]:
    """Greedy source-based split: documents in sorted xml:id order,
    taking each document that contributes at least one new eligible
    word (alphabetic, not in the main eval set), until `target`
    unique eligible words are reached. Deterministic — no RNG."""
    seen: set[str] = set()
    chosen: list[str] = []
    for doc_id in sorted(per_doc):
        new = [w for w in per_doc[doc_id]
               if w not in main_inputs and w not in seen]
        if not new:
            continue
        chosen.append(doc_id)
        seen.update(new)
        if len(seen) >= target:
            break
    return chosen


def build_items() -> list[dict]:
    main_inputs = load_main_inputs()
    test_trc, test_m = load_seq2seq_test_words()
    items: list[dict] = []
    seen: set[str] = set()
    n = 0
    for doc_id in HELDOUT_DOCS:
        for word in doc_words(OPENAMPD_DIR / f"{doc_id}.xml"):
            if word in main_inputs or word in seen:
                continue
            seen.add(word)
            n += 1
            flagged = word in test_trc or word in test_m
            note = ("Held-out by source: OpenAMPD was not used to build "
                    "the Module B ranking (KOSH M spellings, TITUS "
                    "skeletons, page-35 pairs, converter/huzwaresh "
                    "lexicons); this word does not occur in "
                    "toolkit/b-eval-set.jsonl.")
            if flagged:
                note += (" Overlaps the 90-word seq2seq test set at word "
                         "level (trc/m).")
            items.append({
                "id": f"openampd-{n:04d}",
                "group": "openampd",
                "input_transliteration": word,
                "forward_mode": "auto",
                "correct_reading": word,
                "m_spelling": None,
                "entry_id": None,
                "overlaps_seq2seq_test": flagged,
                "provenance": {
                    "source": "OpenAMPD (CC BY-NC-SA 4.0)",
                    "source_ref": (
                        "OpenAMPD TEI 03_OpenAMPD/original/"
                        f"{doc_id}.xml, div type=\"transcription\""),
                    "note": note,
                },
            })
    return items


def main() -> int:
    items = build_items()
    OUT_PATH.write_text(
        "\n".join(json.dumps(it, ensure_ascii=False) for it in items)
        + "\n", encoding="utf-8")
    print(f"wrote {len(items)} items to {OUT_PATH}")
    print(f"  documents: {len(HELDOUT_DOCS)} "
          f"({HELDOUT_DOCS[0]}..{HELDOUT_DOCS[-1]})")
    print("  overlaps_seq2seq_test: "
          f"{[it['input_transliteration'] for it in items
              if it['overlaps_seq2seq_test']]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
