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
by toolkit/test_b_eval_heldout.py). The 36 documents selected by this
rule for TARGET_N = 200 (202 unique words) are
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
  * NO pre-filtering on forward convertibility: words with č/ǰ/õ
    (e.g. "čak", "ǰaw", "rõz") stay in; evaluate_b.py counts them
    as forward-failed, not scored. (γ has a codepoint in the
    converter — old kaph, U+0643 — and does not occur in the
    held-out words; earlier text said č/ǰ/γ, which was wrong on
    both counts for this set.)
  * Words already in the main eval set (toolkit/b-eval-set.jsonl,
    all groups, lowercased input) are EXCLUDED — 174 unique OpenAMPD
    words fall out this way (hyphen-normalised comparison, audit
    fix 2026-12-03: the main set's hyphenated inputs "zan-", "b-"
    and "kār-framān" match the hyphenless OpenAMPD words "zan",
    "b", "kārframān" once trailing/internal hyphens are stripped —
    the raw comparison let those three slip into the held-out set).
    This is the word-level non-overlap the test file checks, and it
    also keeps out readings whose M spellings feed the ranking's
    attested-spelling table.
  * Deduplicate globally, first occurrence wins (document order, then
    first-appearance order within a document).

Item schema (same as the main set):
  {id, group, input_transliteration, forward_mode, correct_reading,
   m_spelling, entry_id, overlaps_seq2seq_test, in_ranker_tables,
   provenance}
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

in_ranker_tables is flagged the same way as on the main set (audit
fix, 2026-12-03; see build_b_eval_set.py): the word (table-
normalised) is in module_b_reverse.load_attested_spellings(), or the
word is a converter/huzwaresh lexicon key (rank 0 of the ranking).
4 of the 202 words are flagged, all four as lexicon keys (any, kē,
māh, mard); no held-out word equals an attested M spelling, so the
table half of the flag never fires here. The flag marks the items
whose rank-1 answer the ranking could already know, as opposed to
the seq2seq-test overlap above.

Honesty notes (measured 2026-12-03, re-measured after the
2026-12-03 hyphen-normalisation rebuild — same 202 items, 3 words
replaced: out go "zan", "kārframān", "b" (hyphen-slipped overlaps
with the main set); in come "aškānīzag", "dēnabzūd", "hammōzag"
from MP0404, the next document in sorted order; the flagged six
and the forward-failed ten are unchanged):
  * No held-out word equals any attested M spelling used by the
    ranking (KOSH M + kosh-m.txt + page-35), so rank 1 can never emit
    the correct reading directly from its table.
  * 380 of the 709 OpenAMPD words outside the main set also occur in
    the TITUS wordlist (case-insensitive match) — expected for two
    corpora of the same language, and NOT item provenance: TITUS
    feeds the ranking only with consonantal skeletons + frequencies,
    never with these readings, and no held-out item comes from
    TITUS (provenance says OpenAMPD for every item).

The main eval set (b-eval-set.jsonl), evaluate_b.py and converter/
are untouched by this builder. Run:
  ~/workspace/venvs/v3test/bin/python toolkit/build_b_eval_heldout.py
"""

from __future__ import annotations

import json
import sys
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

sys.path.insert(0, str(HERE))
import module_b_reverse as mod_b  # noqa: E402

TEI_NS = {"tei": "http://www.tei-c.org/ns/1.0"}
TARGET_N = 200  # unique eligible words; greedy stop threshold

# Documents selected by the sorted-order greedy rule for TARGET_N = 200
# (202 unique words). The builder uses this literal; select_docs()
# below is the rule that produced it, and test_b_eval_heldout.py
# asserts the rule reproduces this literal from the corpus.
# Rebuilt 2026-12-03 (audit fix: hyphen-normalised overlap): the
# three hyphen-slipped words dropped out, so the greedy rule took
# one more document (MP0404) to reach 200 again — 36 documents.
HELDOUT_DOCS = (
    "MP0003", "MP0004", "MP0005", "MP0008", "MP0009", "MP0013",
    "MP0022", "MP0023", "MP0024", "MP0026", "MP0028", "MP0030",
    "MP0032", "MP0044", "MP0045", "MP0046", "MP0047", "MP0048",
    "MP0067", "MP0068", "MP0069", "MP0070", "MP0071", "MP0072",
    "MP0073", "MP0074", "MP0075", "MP0076", "MP0085", "MP0093",
    "MP0147", "MP0286", "MP0401", "MP0402", "MP0403", "MP0404",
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


def norm_key(word: str) -> str:
    """Overlap-comparison key: lowercase with trailing/internal
    hyphens stripped (audit fix, 2026-12-03). The main set's
    hyphenated inputs ("zan-", "b-", "kār-framān") must match the
    hyphenless OpenAMPD words ("zan", "b", "kārframān"); a raw
    string comparison let those three slip into the held-out set.
    OpenAMPD words themselves never contain a hyphen (the
    is_alpha_token filter), so this is the identity on them."""
    return word.lower().replace("-", "").replace("\u2011", "")


def load_main_inputs() -> set[str]:
    """Hyphen-normalised lowercased input_transliteration values of
    the main eval set (see norm_key)."""
    return {
        norm_key(json.loads(line)["input_transliteration"])
        for line in MAIN_EVAL_SET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def load_ranker_tables():
    """Same tables as build_b_eval_set.load_ranker_tables: the
    attested M spellings (module_b_reverse.load_attested_spellings)
    and the converter/huzwaresh lexicon keys."""
    attested = mod_b.load_attested_spellings()
    keys: set[str] = set()
    for path in (mod_b.CONV_LEXICON_PATH, mod_b.HUZ_LEXICON_PATH):
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            keys.update(w.lower() for w in raw.get("entries", {}))
    return attested, keys


def in_ranker_tables(word: str, attested, keys) -> bool:
    """The main set's flag, applied to a held-out word: the word
    (table-normalised: lowercase, parentheses stripped) is in the
    ranker's attested-spelling table, or the word is a
    converter/huzwaresh lexicon key. No held-out word is in the
    table, so in practice this fires only for lexicon keys
    (any, kē, māh, mard)."""
    if word.lower().replace("(", "").replace(")", "") in attested:
        return True
    return word.lower() in keys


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
    unique eligible words are reached. Deterministic — no RNG.
    `main_inputs` is the hyphen-normalised main-set key set
    (load_main_inputs / norm_key); doc words never contain a
    hyphen, so norm_key(word) == word for them."""
    seen: set[str] = set()
    chosen: list[str] = []
    for doc_id in sorted(per_doc):
        new = [w for w in per_doc[doc_id]
               if norm_key(w) not in main_inputs and w not in seen]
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
    attested, lex_keys = load_ranker_tables()
    items: list[dict] = []
    seen: set[str] = set()
    n = 0
    for doc_id in HELDOUT_DOCS:
        for word in doc_words(OPENAMPD_DIR / f"{doc_id}.xml"):
            if norm_key(word) in main_inputs or word in seen:
                continue
            seen.add(word)
            n += 1
            flagged = word in test_trc or word in test_m
            in_tables = in_ranker_tables(word, attested, lex_keys)
            note = ("Held-out by source: OpenAMPD was not used to build "
                    "the Module B ranking (KOSH M spellings, TITUS "
                    "skeletons, page-35 pairs, converter/huzwaresh "
                    "lexicons); this word does not occur in "
                    "toolkit/b-eval-set.jsonl.")
            if flagged:
                note += (" Overlaps the 90-word seq2seq test set at word "
                         "level (trc/m).")
            if in_tables:
                note += (" In the ranker's tables: a converter/huzwaresh "
                         "lexicon key (rank 0).")
            items.append({
                "id": f"openampd-{n:04d}",
                "group": "openampd",
                "input_transliteration": word,
                "forward_mode": "auto",
                "correct_reading": word,
                "m_spelling": None,
                "entry_id": None,
                "overlaps_seq2seq_test": flagged,
                "in_ranker_tables": in_tables,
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
    print("  in_ranker_tables: "
          f"{[it['input_transliteration'] for it in items
              if it['in_ranker_tables']]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
