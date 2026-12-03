#!/usr/bin/env python3
"""Module B — Book Pahlavi -> Transliteration (reverse direction).

Reads Mehraban Book Pahlavi text (file/stdin) or sign names (--from-signs)
and offers ranked transliteration readings for each word, as JSONL:

    {"input": ..., "candidates": [...], "certain": false,
     "truncated": bool, "provenance": [...]}

`certain` is ALWAYS false: the reverse direction can never claim a single
certain recovery (several letters share one sign, and vowel matres dropped
by the forward heuristic cannot be recovered).

Confidence split (2026-12-03): every candidate in `provenance` carries
TWO separate levels — `source_validity` ("attested" when the reading is
documented: converter/huzwaresh lexicon, source exception, attested
historical spelling; else "inferred") and `interpretation_confidence`
(a number in (0, 1), NEVER 1.0: base by provenance kind — 0.8 lexicon /
source-exception, 0.7 attested spelling, 0.5 corpus skeleton, 0.3 bare
inverted mapping — minus 0.02 per rank position, floored at 0.10).
A lexicon entry's high validity is about the source being documented,
never a claim that this reading is certainly right in this context.
The values are an ordinal heuristic, not a calibrated probability.
`certain: false` is kept for backward compatibility.

Ambiguity table: derived at runtime by INVERTING converter/mapping.json
(never a second hardcoded table — the mapping stays the single source of
truth). Huzwaresh readings come from ml-spelling/huzwaresh-lexicon.json.
With --source <id>, source-specific readings come from
unified/source_exceptions.json (optional file: if it is missing, source
readings are skipped gracefully; an unknown --source id in an existing
file exits 2).

Ranking (ARCHITECTURE.md Module B):
  (1) attested in the converter lexicon / huzwaresh lexicon / source
      exceptions (whole-word sign-sequence match);
  (2) attested historical spelling (KOSH M spellings, kosh-m.txt, the
      page-35 print spellings) or a TITUS corpus skeleton, ordered by
      TITUS frequency;
  (3) mapping order (the primary letter first: d > g > y > delta for
      TOOTH, w > r > n > ayn > v for WAW-NUN-AYIN-RESH, ...).
  No frequency table exists in the repo, so rank (2) is corpus
  membership + TITUS frequency, not a measured per-letter frequency.

Construction (not blind enumeration): the candidate space of a long
word is huge (e.g. āfrīgānīh: 23,520 combinations) and its true reading
can sit beyond any enumeration cap, so ranks (1)-(2) are CONSTRUCTED
by walking the data against the sign sequence — attested spellings
checked letter by letter, TITUS skeletons found by walking a skeleton
trie — instead of enumerating combinations and filtering. Within rank
(2), skeletons needing fewer mater vowels come first, then higher
TITUS frequency: a mater stripped for the skeleton check can collide
with a shorter word's skeleton (e.g. 'edn' -> 'dn' = dēn) and crowd
out the true reading ('ddr' = dādār).

Ordering rule (documented deviation): when the full candidate list
fits in the cap of 8, it is emitted in mapping order with attested
readings appended (nothing is hidden, so ranking adds nothing).
Otherwise the phased construction above applies.

Ranking strategies (2026-12-03, experimental-v2):
  Reverser(strategy="baseline") is the default and reproduces the
  ranking above byte-for-byte. Reverser(strategy="experimental-v2")
  changes ONLY the ranking, in two ways: (a) the staged construction
  (rank 0 -> 1 -> 2 -> 3) also applies to small words whose whole
  candidate space fits the cap, instead of the mapping-order
  enumeration; (b) rank-1 attested spellings are ordered by TITUS
  frequency of their skeleton (descending), then fewest maters,
  then alphabetically, instead of pure alphabetical order; rank 2
  keeps fewest maters, then TITUS frequency. Tier order is
  preserved in both strategies: documented kinds (rank 0/1) always
  precede inferred kinds (rank 2/3); frequency only orders WITHIN
  a tier. A rank-1/rank-2 merge (ordering attested spellings and
  TITUS skeletons together by frequency) was considered and
  REJECTED: it would let an inferred skeleton outrank a documented
  spelling on frequency alone, violating condition 8 of the
  ranking-improvement experiment.

Usage:
    python3 module_b_reverse.py in.txt
    echo "..." | python3 module_b_reverse.py -
    python3 module_b_reverse.py --from-signs signs.txt
    python3 module_b_reverse.py in.txt --source textbook-p35
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent  # 18_Raw_Pahlavi_Script/
MAPPING_PATH = BASE / "converter" / "mapping.json"
CONV_LEXICON_PATH = BASE / "converter" / "lexicon.json"
HUZ_LEXICON_PATH = BASE / "ml-spelling" / "huzwaresh-lexicon.json"
KOSH_PAIRS_PATH = BASE / "ml-spelling" / "kosh-pairs-clean.jsonl"
KOSH_M_PATH = BASE / "ml-spelling" / "ocr" / "kosh-m.txt"
PAGE35_PAIRS_PATH = BASE / "ml-spelling" / "page35-pairs.jsonl"
TITUS_WORDS_PATH = BASE / "ml-spelling" / "ocr" / "titus-words-clean.txt"
EXCEPTIONS_PATH = BASE / "unified" / "source_exceptions.json"

CAP = 8            # max candidates per word (ARCHITECTURE.md)
ENUM_CAP = 4096    # raw candidates enumerated before ranking
SEG_CAP = 64       # segmentations explored per word
VOWELS = set("aāeēiīoōuū")
# Mater readings per sign (mapping.json vowels.initial). They may realise
# on ANY sign: an attached part restarts the word, so a medial sign can
# carry a part-initial mater (see sign_letters).
MATER = {
    "ALEPH-HETH": ["a", "ā", "o", "ō"],
    "TOOTH": ["e", "ē", "i", "ī"],
    "WAW-NUN-AYIN-RESH": ["u", "ū"],
}
NOTE = ("Reverse readings are ambiguous by construction: several letters "
        "share one sign (converter/mapping.json), and vowel matres dropped "
        "by the forward heuristic cannot be recovered.")

# Confidence split (ARCHITECTURE.md Module B, 2026-12-03): source
# validity and interpretation confidence are SEPARATE levels on every
# candidate. A lexicon entry's high validity is about the SOURCE being
# documented (attested), never a claim that this reading is certainly
# right in this context — interpretation_confidence is NEVER 1.0 for a
# reverse reading. Values are an ordinal heuristic, not a calibrated
# probability: base by provenance kind, -0.02 per rank position
# (0-based), floored at 0.10.
ATTESTED_KINDS = {"converter-lexicon", "huzwaresh-lexicon",
                  "attested-spelling"}
CONFIDENCE_BASE = {
    "converter-lexicon": 0.8,
    "huzwaresh-lexicon": 0.8,
    "attested-spelling": 0.7,
    "corpus-skeleton": 0.5,
    "inverted-mapping": 0.3,
}
CONFIDENCE_RANK_DISCOUNT = 0.02
CONFIDENCE_FLOOR = 0.10


def confidence_for(kind: str, rank_index: int):
    """(source_validity, interpretation_confidence) for a candidate of
    this provenance kind at this rank (0-based).

    source_validity: "attested" when the reading is documented
    (converter/huzwaresh lexicon, source exception, attested historical
    spelling), else "inferred" (TITUS skeleton or bare inverted
    mapping). interpretation_confidence: base by kind, discounted by
    rank position, never 1.0."""
    if kind in ATTESTED_KINDS or kind.startswith("source-exception"):
        validity = "attested"
    else:
        validity = "inferred"
    base = CONFIDENCE_BASE.get(kind, 0.3)
    if kind.startswith("source-exception"):
        base = 0.8
    conf = max(CONFIDENCE_FLOOR,
               round(base - CONFIDENCE_RANK_DISCOUNT * rank_index, 2))
    return validity, conf


def _sign_id(label: str) -> str:
    """Same rule as the converter: 'tooth (daleth-gimel-yodh)' -> 'TOOTH'."""
    head = re.split(r"\s*[(=]", label, maxsplit=1)[0].strip()
    return re.sub(r"\s+", "-", head).upper()


def _cps(hexes):
    return "".join(chr(int(h, 16)) for h in hexes)


class ReverseTables:
    """All tables inverted at runtime from converter/mapping.json."""

    def __init__(self):
        mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
        self.letter_to_sign: dict[str, str] = {}
        self.sign_to_letters: dict[str, list[str]] = {}
        self.seq_to_sign: dict[tuple[str, ...], str] = {}
        for ch, info in mapping.get("consonants", {}).items():
            sid = _sign_id(info["sign"])
            self.letter_to_sign[ch] = sid
            self.sign_to_letters.setdefault(sid, []).append(ch)
            self.seq_to_sign.setdefault(tuple(_cps(info["out"])), sid)
        # Word-initial vowel matres: o/ō is a TWO-codepoint unit.
        for ch, cps in mapping.get("vowels", {}).get("initial", {}).items():
            seq = tuple(_cps(cps))
            if len(seq) == 2:
                self.seq_to_sign.setdefault(seq, "MATER-O")
        # Sentence divider (punctuation '.' / ',') -> U+003A.
        for ch, info in mapping.get("punctuation", {}).items():
            self.seq_to_sign.setdefault(tuple(_cps(info["out"])), "DIVIDER")
        # Manual additions for signs with no consonant entry of their own.
        self.sign_to_letters.setdefault("MATER-O", ["o", "ō"])
        self.sign_to_letters.setdefault("DIVIDER", [".", ","])
        self.sign_to_letters.setdefault("LIGATURE-X2", ["χ"])
        self.sign_to_letters.setdefault("UNKNOWN", ["?"])

    def sign_letters(self, sign: str) -> list[str]:
        """Candidate letters for one sign, mapping order; matres last.

        Mater readings apply to ANY sign, not only the word-initial one:
        an attached part (converter join hyphen, invisible in Mehraban
        text) restarts the word, so its initial vowel is written with a
        mater on a medial sign (e.g. the 'iz' of mazdēsnān-iz). Medial
        maters are legitimate readings; the ranking demotes mater-bearing
        candidates below pure-consonantal ones within a rank."""
        letters = list(self.sign_to_letters.get(sign, ["?"]))
        if sign in MATER:
            letters += [m for m in MATER[sign] if m not in letters]
        return letters

    def spelling_to_signs(self, spelling: str):
        """Forward letter -> sign sequence for a spelling string, or None
        if any letter is unmappable (parentheses and hyphens ignored)."""
        out = []
        for ch in spelling.replace("(", "").replace(")", "").lower():
            if ch == "-":
                continue
            sid = self.letter_to_sign.get(ch)
            if sid is None:
                return None
            out.append(sid)
        return tuple(out) if out else None


def skeleton(word: str) -> str:
    """Consonantal skeleton: the word with vowel letters and the join
    hyphen stripped (the hyphen marks attachment, it is not a letter)."""
    return "".join(c for c in word if c not in VOWELS and c not in "-\u2011")


class Attested:
    """Whole-word attested readings, keyed by sign sequence."""

    def __init__(self, tables: ReverseTables):
        # sign tuple -> {reading: [(kind, source_ref), ...]}
        self.by_signs: dict[tuple, dict[str, list]] = {}

        def add(signs, reading, kind, ref):
            if signs is None:
                return
            self.by_signs.setdefault(signs, {}).setdefault(reading, [])
            if (kind, ref) not in self.by_signs[signs][reading]:
                self.by_signs[signs][reading].append((kind, ref))

        if CONV_LEXICON_PATH.is_file():
            raw = json.loads(CONV_LEXICON_PATH.read_text(encoding="utf-8"))
            for word, info in raw.get("entries", {}).items():
                add(tables.spelling_to_signs(info["spelling"]), word,
                    "converter-lexicon", info.get("source", ""))
        if HUZ_LEXICON_PATH.is_file():
            raw = json.loads(HUZ_LEXICON_PATH.read_text(encoding="utf-8"))
            for word, info in raw.get("entries", {}).items():
                ref = info.get("source", "")
                add(tables.spelling_to_signs(info["spelling"]), word,
                    "huzwaresh-lexicon", ref)
                if info.get("heterogram"):
                    add(tables.spelling_to_signs(info["heterogram"]), word,
                        "huzwaresh-lexicon",
                        ref + " (heterogram " + info["heterogram"] + ")")

    def add_source(self, tables: ReverseTables, source_id: str,
                   registry: dict) -> None:
        """Add readings from one source_exceptions registry entry."""
        for e in registry.get("entries", []):
            signs = tables.spelling_to_signs(e.get("written", ""))
            if signs is None:
                continue
            ref = registry.get("source_ref", "") or registry.get("source_id", "")
            self.by_signs.setdefault(signs, {}).setdefault(e["reading"], [])
            self.by_signs[signs][e["reading"]].append(
                (f"source-exception {source_id}", ref))

    def readings_for(self, signs):
        return self.by_signs.get(signs, {})


def load_attested_spellings() -> set[str]:
    """Exact historical spellings (lowercased): KOSH M, kosh-m.txt,
    page-35 print spellings. Rank (2), first half."""
    out: set[str] = set()
    if KOSH_PAIRS_PATH.is_file():
        for line in KOSH_PAIRS_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                m = json.loads(line)["m"].lower()
            except (KeyError, ValueError):
                continue
            out.add(m.replace("(", "").replace(")", ""))
    for path in (KOSH_M_PATH, PAGE35_PAIRS_PATH):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            if path.suffix == ".jsonl":
                try:
                    m = json.loads(line)["m"].lower()
                except (KeyError, ValueError):
                    continue
                out.add(m.replace("(", "").replace(")", ""))
            else:
                out.add(line.lower())
    return out


def load_titus_skeletons() -> Counter:
    """TITUS word skeletons -> frequency (rank (2), second half)."""
    counter: Counter = Counter()
    if not TITUS_WORDS_PATH.is_file():
        print("module_b: TITUS wordlist missing; corpus ranking off",
              file=sys.stderr)
        return counter
    with TITUS_WORDS_PATH.open(encoding="utf-8") as fh:
        for line in fh:
            w = line.strip()
            if w:
                counter[skeleton(w)] += 1
    return counter


def build_skeleton_trie(counter: Counter):
    """TITUS skeletons as a trie: {'next': {char: node}, 'freq': int}
    (freq > 0 means a skeleton ends here). Used to walk only
    realisable skeletons instead of enumerating the candidate space."""
    root = {"next": {}, "freq": 0}
    for skel, freq in counter.items():
        node = root
        for ch in skel:
            node = node["next"].setdefault(ch, {"next": {}, "freq": 0})
        node["freq"] = freq
    return root


def load_exceptions(source_id: str, override: str | None):
    """Return (registry dict for source_id, error-or-None).

    The exceptions file is optional (built in parallel): missing file
    -> (None, None) = skip source readings gracefully. File present but
    id unknown -> (None, 'unknown source id')."""
    path = Path(override) if override else EXCEPTIONS_PATH
    if not path.is_file():
        return None, None
    raw = json.loads(path.read_text(encoding="utf-8"))
    registries = raw if isinstance(raw, list) else [raw]
    for reg in registries:
        if reg.get("source_id") == source_id:
            return reg, None
    return None, f"unknown source id {source_id!r} in {path}"


class Reverser:
    def __init__(self, source_id: str | None = None,
                 exceptions_file: str | None = None,
                 strategy: str = "baseline"):
        if strategy not in ("baseline", "experimental-v2"):
            raise ValueError(
                f"unknown ranking strategy {strategy!r}: expected "
                f"'baseline' or 'experimental-v2'")
        self.strategy = strategy
        self.tables = ReverseTables()
        self.attested = Attested(self.tables)
        self.spellings = load_attested_spellings()
        self.titus = load_titus_skeletons()
        self.trie = build_skeleton_trie(self.titus)
        self.source_id = source_id
        if source_id:
            reg, err = load_exceptions(source_id, exceptions_file)
            if err:
                raise ValueError(err)
            if reg is not None:
                self.attested.add_source(self.tables, source_id, reg)
            else:
                print(f"module_b: {EXCEPTIONS_PATH.name} not built yet; "
                      f"source readings for {source_id!r} skipped",
                      file=sys.stderr)

    # -- segmentation ----------------------------------------------------
    def segmentations(self, text: str):
        """All sign sequences for a Mehraban string, longest match first."""
        cps = list(text)
        seq_map = self.tables.seq_to_sign
        results: list[tuple] = []

        def rec(i, acc):
            if len(results) >= SEG_CAP:
                return
            if i == len(cps):
                results.append(tuple(acc))
                return
            matched = False
            for length in (3, 2, 1):
                if i + length <= len(cps):
                    key = tuple(cps[i:i + length])
                    if key in seq_map:
                        matched = True
                        acc.append(seq_map[key])
                        rec(i + length, acc)
                        acc.pop()
            if not matched:
                acc.append("UNKNOWN")
                rec(i + 1, acc)
                acc.pop()

        rec(0, [])
        return results

    def parse_signs_token(self, token: str):
        """One --from-signs token -> a single sign sequence (or None)."""
        parts = [p for p in re.split(r"[+~]", token.strip().upper()) if p]
        known = set(self.tables.sign_to_letters)
        seq = tuple(p if p in known else "UNKNOWN" for p in parts)
        return seq if seq else None

    # -- candidates ------------------------------------------------------
    def _cons_letters(self, sign: str) -> list[str]:
        """Consonantal readings of a sign (maters excluded)."""
        if sign == "MATER-O":
            return []
        return list(self.tables.sign_to_letters.get(sign, ["?"]))

    def _mater_letters(self, sign: str) -> list[str]:
        """Mater readings of a sign (empty when the sign has none)."""
        if sign == "MATER-O":
            return ["o", "ō"]
        return list(MATER.get(sign, []))

    def _realizable_spellings(self, seqs, experimental: bool = False):
        """Attested spellings (rank 1) whose letters match a sign
        sequence exactly, one sign per letter. Spellings are few (~1k),
        so a direct check is cheap. Order is alphabetical (sorted
        self.spellings): two within-rank-1 orderings were tried on
        2026-12-03 (TITUS skeleton frequency; fewest maters then
        frequency) and both measured neutral on toolkit/evaluate_b.py
        (skeleton rank-1 47.8% -> 47.9%), so neither was kept — the
        binding weakness is structural (rank 1 outranks rank 2
        unconditionally, and the small-word path uses mapping order),
        see ARCHITECTURE.md Module B. With experimental=True
        (strategy experimental-v2, change (b)), rank 1 is instead
        ordered by TITUS frequency of the spelling's skeleton
        (descending), then fewest mater vowels, then alphabetically —
        still strictly within rank 1, so no inferred reading can
        outrank a documented one (condition 8)."""
        out = []
        for seq in seqs:
            n = len(seq)
            per_sign = [self.tables.sign_letters(s) for s in seq]
            for sp in sorted(self.spellings):
                if len(sp) != n:
                    continue
                if all(sp[i] in per_sign[i] for i in range(n)):
                    if sp not in out:
                        out.append(sp)
        if experimental:
            out.sort(key=lambda sp: (-self.titus.get(skeleton(sp), 0),
                                     sum(1 for ch in sp if ch in VOWELS),
                                     sp))
        return out

    def _realizable_skeletons(self, seqs):
        """TITUS skeletons (rank 2) realisable by a sign sequence: each
        sign either consumes the next skeleton consonant or emits a
        mater vowel. Found by walking the skeleton trie, so no blind
        enumeration of the (often huge) candidate space. One canonical
        candidate per skeleton (first mater option); sorted by fewest
        maters first, then TITUS frequency. Returns a list of
        (candidate, skeleton, freq, n_maters)."""
        out: dict[str, tuple] = {}
        for seq in seqs:
            # Stack: (sign_idx, trie node, candidate chars, n_maters).
            # A node is {'next': {char: node}, 'freq': int} (freq > 0
            # means a skeleton ends here).
            stack = [(0, self.trie, [], 0)]
            while stack:
                i, node, chars, n_mat = stack.pop()
                if i == len(seq):
                    if node["freq"] > 0:
                        skel = "".join(c for c in chars if c not in VOWELS)
                        cand = "".join(chars)
                        prev = out.get(skel)
                        if prev is None or n_mat < prev[3]:
                            out[skel] = (cand, skel, node["freq"], n_mat)
                    continue
                sign = seq[i]
                # Mater branch (emits the canonical first mater vowel).
                maters = self._mater_letters(sign)
                if maters:
                    stack.append((i + 1, node, chars + [maters[0]],
                                  n_mat + 1))
                # Consonant branches, mapping order.
                for c in self._cons_letters(sign):
                    nxt = node["next"].get(c)
                    if nxt is not None:
                        stack.append((i + 1, nxt, chars + [c], n_mat))
        res = sorted(out.values(), key=lambda r: (r[3], -r[2], r[1]))
        return res

    def reverse_signs(self, seqs):
        """Return (candidates, truncated, provenance-entries).

        Small words (whole candidate space fits the cap): the full
        mapping-order enumeration, attested readings appended.
        Under strategy="experimental-v2" the staged construction
        below applies to small words too (change (a)).
        Larger words: candidates are CONSTRUCTED by rank, because blind
        enumeration in mapping order can stop (ENUM_CAP) before the true
        reading is ever generated (e.g. 'ofrgnh' for āfrīgānīh sits at
        enumeration index ~16k of 23k):
          rank 0 attested readings (lexicon / huzwaresh / source);
          rank 1 attested spellings realisable by the signs;
          rank 2 TITUS skeletons realisable by the signs (fewest
                 maters first, then TITUS frequency);
          rank 3 mapping-order enumeration as filler.
        Under strategy="experimental-v2" rank 1 is ordered by TITUS
        skeleton frequency (descending), then fewest maters, then
        alphabetically (change (b)); rank 2 keeps its order. The
        rank-1/rank-2 merge is NOT applied: tiers stay strictly
        ordered rank 0 > rank 1 > rank 2 > rank 3 (condition 8).
        """
        tables = self.tables
        # Mapping-order enumeration (capped) + exact combo count.
        seen: list[str] = []
        seen_set: set[str] = set()
        combos = 0
        complete = True
        for seq in seqs:
            per_sign = [tables.sign_letters(s) for s in seq]
            n = 1
            for opts in per_sign:
                n *= len(opts)
                if n > ENUM_CAP:
                    break
            combos += min(n, ENUM_CAP + 1)
            if combos > ENUM_CAP:
                complete = False
            for combo in itertools.product(*per_sign):
                cand = "".join(combo)
                if cand not in seen_set:
                    seen_set.add(cand)
                    seen.append(cand)
                    if len(seen) >= ENUM_CAP:
                        break
            if len(seen) >= ENUM_CAP:
                break
        # Attested whole-word readings for any segmentation.
        attested: dict[str, list] = {}
        for seq in seqs:
            for reading, kinds in self.attested.readings_for(seq).items():
                attested.setdefault(reading, [])
                for k in kinds:
                    if k not in attested[reading]:
                        attested[reading].append(k)

        total_small = len(seen_set | set(attested))
        rank2_list: list = []
        experimental = (self.strategy == "experimental-v2")
        if complete and total_small <= CAP and not experimental:
            ordered = seen + [r for r in attested if r not in seen_set]
            truncated = False
            rank_of = {c: 3 for c in ordered}
            for r in attested:
                rank_of[r] = 0
        else:
            # Large words (both strategies), and small words under
            # experimental-v2 (change (a)): staged construction
            # rank 0 -> rank 1 -> rank 2 -> rank 3 filler. Change (b)
            # is the rank-1 ordering inside _realizable_spellings.
            # The rank-1/rank-2 merge is NOT applied here: it would
            # let an inferred corpus skeleton outrank a documented
            # spelling on frequency alone (condition 8), so the tiers
            # stay strictly ordered rank 0 > rank 1 > rank 2 > rank 3.
            rank1 = self._realizable_spellings(
                seqs, experimental=experimental)
            rank2_list = self._realizable_skeletons(seqs)
            ordered_all: list[str] = []
            rank_of: dict[str, int] = {}
            for r in attested:
                if r not in rank_of:
                    rank_of[r] = 0
                    ordered_all.append(r)
            for sp in rank1:
                if sp not in rank_of:
                    rank_of[sp] = 1
                    ordered_all.append(sp)
            for cand, _skel, _freq, _nm in rank2_list:
                if cand not in rank_of:
                    rank_of[cand] = 2
                    ordered_all.append(cand)
            for c in seen:
                if c not in rank_of:
                    rank_of[c] = 3
                    ordered_all.append(c)
            ordered = ordered_all[:CAP]
            truncated = len(ordered_all) > CAP or not complete

        rank2_info = {c: (s, f) for c, s, f, _n in rank2_list}
        provenance = []
        for rank_index, c in enumerate(ordered):
            kinds = attested.get(c, [])
            if not kinds and rank_of.get(c) == 1:
                kinds = [("attested-spelling",
                          "KOSH M spelling / page-35 print spelling")]
            elif not kinds and c in rank2_info:
                skel, freq = rank2_info[c]
                kinds = [("corpus-skeleton",
                          f"TITUS skeleton {skel!r}, freq {freq}")]
            elif not kinds and skeleton(c) in self.titus:
                kinds = [("corpus-skeleton",
                          f"TITUS skeleton, freq "
                          f"{self.titus[skeleton(c)]}")]
            if not kinds:
                kinds = [("inverted-mapping",
                          "converter/mapping.json (inverted at runtime)")]
            validity, conf = confidence_for(kinds[0][0], rank_index)
            provenance.append({
                "candidate": c,
                "kind": kinds[0][0],
                "sources": [ref for _k, ref in kinds if ref],
                "mater": any(ch in VOWELS for ch in c),
                "source_validity": validity,
                "interpretation_confidence": conf,
            })
        provenance.append({"kind": "note", "text": NOTE})
        return ordered, truncated, provenance

    def reverse_mehraban(self, token: str):
        seqs = self.segmentations(token)
        return self.reverse_signs(seqs)

    def reverse_word(self, token: str, from_signs: bool = False):
        if from_signs:
            seq = self.parse_signs_token(token)
            if seq is None:
                return [], False, [{"kind": "note", "text": NOTE}]
            return self.reverse_signs([seq])
        return self.reverse_mehraban(token)


EDGE_PUNCT = set("()[]<>,.;:!?\"'’‘«»“”…:\u003a")


def strip_edges(token: str) -> str:
    return token.strip("".join(EDGE_PUNCT))


def reverse_text(text: str, reverser: Reverser,
                 from_signs: bool = False):
    """Yield one JSONL record (dict) per word token."""
    for token in unicodedata.normalize("NFC", text).split():
        core = token if from_signs else strip_edges(token)
        if not core:
            continue  # pure punctuation/divider, not a word
        cands, truncated, prov = reverser.reverse_word(core, from_signs)
        yield {"input": token, "candidates": cands, "certain": False,
               "truncated": truncated, "provenance": prov}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Module B: Book Pahlavi -> transliteration readings "
                    "(JSONL per word; certain is always false).")
    ap.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--from-signs", action="store_true",
                    help="input is sign names (TOOTH, WAW-NUN-AYIN-RESH, ...)")
    ap.add_argument("--source", default=None,
                    help="include readings from unified/source_exceptions.json "
                         "for this source id (e.g. textbook-p35)")
    ap.add_argument("--exceptions-file", default=None,
                    help="override path for the source-exceptions registry "
                         "(tests); default unified/source_exceptions.json")
    ap.add_argument("--ranking-strategy", default="baseline",
                    choices=["baseline", "experimental-v2"],
                    help="candidate ranking strategy (default baseline; "
                         "experimental-v2 is the ranking experiment, "
                         "see the module docstring)")
    ap.add_argument("-o", "--out", default=None, help="output file")
    a = ap.parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    try:
        raw = sys.stdin.read() if a.input == "-" else \
            Path(a.input).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"module_b: cannot read input: {exc}", file=sys.stderr)
        return 2
    try:
        reverser = Reverser(a.source, a.exceptions_file,
                            strategy=a.ranking_strategy)
    except ValueError as exc:
        print(f"module_b: {exc}", file=sys.stderr)
        return 2
    out_lines = [json.dumps(rec, ensure_ascii=False)
                 for rec in reverse_text(raw, reverser, a.from_signs)]
    text = "\n".join(out_lines) + ("\n" if out_lines else "")
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
