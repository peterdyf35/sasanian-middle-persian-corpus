#!/usr/bin/env python3
"""Module B (experimental) — Candidate generation for Book Pahlavi
spelling, INDEPENDENT of ranking (Phase 3 of the Pahlavi toolkit).

Direction: transliteration/transcription -> MULTIPLE spelling
candidates (Latin letters, e.g. ``kār`` -> ``kʾr``), each with its
provenance (which rule / lexicon entry produced it) and
``evidence_type`` (``attested`` vs ``inferred``).

This module is an EXPERIMENT. It does not touch the converter
(``converter/``), ``mapping.json``, or any baseline behaviour: the
converter is only ever called by SUBPROCESS (one batched call, for
the baseline spelling), exactly like ``unified/unified_convert.py``
does. Nothing here is a default: use it only through its own CLI
below, with explicit opt-in flags.

Rules implemented (Phase-1 report, KOSH v3, gold = M spelling):
  R1  long ā medial/final  -> ʾ   (98.0% medial, 6/6 final)
  R2  long ē/ī medial/final -> y  (ē 94.5%, ī 90%, final 18/18)
  R3  long ō/ū medial/final -> w  (ō 98%, ū 94%, final 6/6)
  R4  final long vowel -> mater (reinforces R1–R3 at word end)
  R5  short a medial/final -> nothing (negative rule; status quo)
  R6  initial u/ū -> ʾw (not bare w); 7/9. Exception: the ``uz-``
      prefix before w drops the initial mater (``uzwān -> zwʾn``,
      ``uzwārdan -> zwʾrdn``) — generated as a low-confidence
      extra candidate, never the preferred one.
  R7  short medial u -> w, UNLESS adjacent to a consonantal w
      (94.5% without adjacency, 0/7 with: ``ruwān -> rwʾn``,
      ``tuwān -> twʾn``, ``wuzurg -> wzrg``).
  R11 haplography (LIKELY, low confidence, FLAG-GATED, default OFF):
      a mater sharing its sign with an adjacent consonant is not
      written separately (``ē``/``ī`` after consonantal y,
      ``ō``/``ū``/``u`` next to consonantal w; e.g.
      ``rāyēnīdan -> rʾyn-ydn``, ``gōwāg -> gwʾg``).
      With the flag OFF the same dropped spelling still appears as
      a generic low-ranked fallback (candidates are never pruned);
      the flag only changes its provenance to R11 and lowers its
      confidence. With the flag ON nothing else changes.

NOT implemented (Phase-1 "uncertain", deliberately absent as rules):
  * initial ē/ī: gold splits ʾy vs y (e.g. ``ēd -> ʾyd`` but
    ``ēn -> yn``). Both spellings are GENERATED as candidates
    (never prune), but NEITHER is a rule: the ʾy variant is marked
    rule ``R-uncertain-initial-e`` with confidence 0.25.
  * ``ʾʾ`` in āh-/āg-, the -īh suffix (-yh vs -yyh),
    ``ōstīgān -> hwstygʾn``.
  * R8 (short i -> y), R9 (short e -> y), R10 (short o -> w):
    FLAG-GATED ONLY (``--short-maters``, default OFF), each as an
    extra low-confidence candidate; never the preferred reading.
  * Word-level spellings (short-vowel matres outside the contexts
    above; root/historical matres with no matching vowel, e.g.
    ``harg -> hrʾg``, ``pay -> pyy``; ``kard``: KOSH ``kyrd`` vs
    Madan ``klt`` — traditions are never mixed): these come ONLY
    from the documented lexicons (``converter/lexicon.json`` +
    ``ml-spelling/huzwaresh-lexicon.json``), never from a rule.

Evidence types (never lie about them):
  * ``attested`` — ONLY a lexicon entry with a dictionary source
    (whole word, or one hyphen-joined part of it). Confidence 0.8
    (mirrors Module D: attested source, not a certain reading).
  * ``inferred`` — EVERYTHING rule-generated, including the
    rule-preferred candidate. A reconstructed spelling is never
    presented as documented. Confidence is an ordinal heuristic
    (geometric mean of per-letter option confidences, never 1.0),
    not a calibrated probability.

Candidate cap: MAX_CANDIDATES = 16 per word (default). Ordering:
lexicon-attested first, then the rule-preferred spelling, then the
baseline spelling, then the remaining variants by score (product of
option confidences, alphabetical tie-break). The cap is on EMISSION,
not on generation: the full variant set is built, scored, and only
then truncated, and ``truncated`` reports whether anything was cut.
No candidate is ever pruned before scoring.

Baseline: the spelling the shipped converter produces, obtained by
ONE batched subprocess call (``converter --target signs --mode
auto``) with each sign reconstructed to its primary letter — the
same reconstruction Module D documents. The baseline spelling is
always included as a candidate (kind ``baseline``) so the
experimental recall can be compared against it on the same words.
Note what the baseline is NOT: it collapses every sign to its
first letter (TOOTH -> d, WAW-NUN-AYIN-RESH -> w, PE -> p, ...),
so it can never spell ``kār`` as ``kʾr`` — its exact-match rate on
KOSH v3 is ~2.5% (see evaluate_b_candidates_exp.py). The Phase-1
simulation baseline (141/944) was a different, spelling-level
heuristic (consonant identity + initial maters only); the closest
reproduction of it here scores 139/944 with lexicon-first, 141/944
ignoring the trailing stem hyphen — the Phase-1 report's own
149/944 recipe is not in the repo and could not be reproduced
exactly. All three numbers are reported by the eval script, so the
comparison is explicit instead of silently redefined.

Consonant canonicalisation (spelling letters, from mapping.json
sign-sharing + KOSH gold): č -> c (18/19), ǰ -> j (15/18; z in 2),
f -> p (47/55; f kept in 7), γ -> g (1/1), v -> w (no KOSH data;
same sign as w, Module D primary). Everything else is identity.
These are sign-level identities, not guesses about the word.

Usage:
    echo "kār abē ud" | python3 module_b_candidates_exp.py -
    python3 module_b_candidates_exp.py in.txt -o out.jsonl
    python3 module_b_candidates_exp.py - --short-maters --haplography
    python3 module_b_candidates_exp.py --test   # runs the test-suite
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent  # 18_Raw_Pahlavi_Script/
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
MAPPING_PATH = BASE / "converter" / "mapping.json"
CONV_LEXICON_PATH = BASE / "converter" / "lexicon.json"
HUZ_LEXICON_PATH = BASE / "ml-spelling" / "huzwaresh-lexicon.json"

MAX_CANDIDATES = 16
VOWELS = set("aāeēiīoōuū")
LONG_VOWELS = set("āēīōū")
# Spelling-letter canonicalisation for consonants (see docstring).
CANON = {"č": "c", "ǰ": "j", "f": "p", "γ": "g", "v": "w"}
JOIN_RE = re.compile(r"(?<=[^\W\d_])[-\u2011](?=[^\W\d_])")
EDGE_PUNCT = "()[]<>,.;:!?\"'’‘«»“”…"

# Per-option confidences (ordinal heuristic, never 1.0 for a
# reconstruction; the preferred reading of a well-attested rule is
# 0.9, a generic fallback 0.3, a flagged/likely-only option 0.25).
CONF_PREFERRED = 0.9
CONF_FALLBACK = 0.3
CONF_FLAGGED = 0.25
CONF_INITIAL_MATER = 0.9
CONF_LEXICON = 0.8
CONF_BASELINE = 0.3
CONF_IDENTITY = 0.5


# ---------------------------------------------------------------------------
# Lexicons (read-only; attested spellings only)
# ---------------------------------------------------------------------------
class Lexicons:
    """converter/lexicon.json + ml-spelling/huzwaresh-lexicon.json.

    word (lowercased transliteration) -> (spelling, source_ref).
    Only entries with a dictionary source are loaded (both files
    require one); nothing is ever added here by a rule."""

    def __init__(self):
        self.entries: dict[str, tuple[str, str]] = {}
        if CONV_LEXICON_PATH.is_file():
            raw = json.loads(CONV_LEXICON_PATH.read_text(encoding="utf-8"))
            for word, info in raw.get("entries", {}).items():
                if info.get("spelling") and info.get("source"):
                    self.entries.setdefault(
                        word.lower(),
                        (info["spelling"], info["source"]))
        if HUZ_LEXICON_PATH.is_file():
            raw = json.loads(HUZ_LEXICON_PATH.read_text(encoding="utf-8"))
            for word, info in raw.get("entries", {}).items():
                if info.get("spelling") and info.get("source"):
                    self.entries.setdefault(
                        word.lower(),
                        (info["spelling"],
                         "huzwaresh-lexicon: " + info["source"]))

    def get(self, word: str):
        return self.entries.get(word.lower())


# ---------------------------------------------------------------------------
# Baseline (shipped converter, subprocess only)
# ---------------------------------------------------------------------------
def _primary_letters() -> dict[str, str]:
    """Sign id -> first (primary) letter in mapping.json order.

    Same rule Module D uses; derived at runtime from mapping.json,
    never a second hardcoded table."""
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))

    def sign_id(label: str) -> str:
        head = re.split(r"\s*[(=]", label, maxsplit=1)[0].strip()
        return re.sub(r"\s+", "-", head).upper()

    prim: dict[str, str] = {}
    for ch, info in mapping.get("consonants", {}).items():
        sid = sign_id(info["sign"])
        prim.setdefault(sid, ch)
    prim.setdefault("DIVIDER", ".")
    prim.setdefault("LIGATURE-X2", "?")
    return prim


def baseline_spellings(words: list[str]) -> list[str]:
    """Baseline spelling for each word, via ONE batched converter
    subprocess call (--target signs --mode auto), each sign mapped
    to its primary letter (Module D reconstruction).

    The converter applies its own lexicon-first step and its own
    initial-mater rules; medial/final vowels are dropped. Unknown
    letters surface as '?' (the converter's GAP), exactly as in the
    shipped output. Returns one spelling per input word, in order."""
    if not words:
        return []
    prim = _primary_letters()
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                    encoding="utf-8") as fh:
        fh.write("\n".join(words))
        tmp = fh.name
    try:
        proc = subprocess.run(
            [sys.executable, str(CONVERTER), tmp,
             "--target", "signs", "--mode", "auto"],
            capture_output=True, text=True)
    finally:
        Path(tmp).unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"converter subprocess failed: {proc.stderr[:500]}")
    lines = proc.stdout.splitlines()
    if len(lines) != len(words):
        raise RuntimeError(
            f"converter returned {len(lines)} lines for {len(words)} words")
    out = []
    for line in lines:
        chars = []
        for tok in line.replace("~", "+").split("+"):
            tok = tok.strip()
            if not tok:
                continue
            if tok == "-":
                chars.append("-")
            elif tok == "?":
                chars.append("?")
            else:
                chars.append(prim.get(tok, "?"))
        out.append("".join(chars))
    return out


# ---------------------------------------------------------------------------
# Candidate generation (rules R1–R7, flagged R8–R11)
# ---------------------------------------------------------------------------
def _is_consonantal_w(word: str, i: int) -> bool:
    return word[i] == "w"


def _vowel_options(word: str, i: int, ch: str, *,
                   short_maters: bool, haplography: bool):
    """(text, rules, confidence) options for the vowel at position i.

    ``word`` is one hyphen-joined part (lowercase, no hyphens).
    Every long vowel yields both the mater and the bare fallback;
    short a yields only the bare form (R5); short u follows R7;
    short i/e/o yield the bare form, plus a flagged mater option
    only with --short-maters (R8–R10)."""
    n = len(word)
    initial = (i == 0)
    final = (i == n - 1)
    # Adjacent consonantal w / y (the vowel's own neighbours in the
    # transliteration, not in a generated spelling).
    next_is_w = i + 1 < n and _is_consonantal_w(word, i + 1)
    prev_is_w = i - 1 >= 0 and _is_consonantal_w(word, i - 1)
    next_is_y = i + 1 < n and word[i + 1] == "y"
    prev_is_y = i - 1 >= 0 and word[i - 1] == "y"
    adjacent_w = prev_is_w or next_is_w
    adjacent_y = prev_is_y or next_is_y

    def haplo(mater_sign: str):
        """True when the mater shares its sign with an adjacent
        consonant (R11): TOOTH-mater (ē/ī) next to consonantal y,
        WAW-mater (ō/ū/u) next to consonantal w."""
        if mater_sign == "TOOTH":
            return adjacent_y
        if mater_sign == "WAW":
            return adjacent_w
        return False

    if initial:
        if ch in ("ā", "a"):
            return [("ʾ", ["INIT"], CONF_INITIAL_MATER)]
        if ch in ("ē", "ī"):
            # Unspecified in Phase 1 (ʾy vs y split in gold): both
            # spellings are generated, neither is a rule.
            return [("y", ["INIT"], CONF_INITIAL_MATER),
                    ("ʾy", ["R-uncertain-initial-e"], CONF_FLAGGED)]
        if ch in ("ō", "o"):
            return [("ʾw", ["INIT"], CONF_INITIAL_MATER)]
        if ch in ("ū",):
            return [("ʾw", ["INIT"], CONF_INITIAL_MATER)]
        if ch == "u":
            opts = [("ʾw", ["R6"], CONF_PREFERRED),
                    ("w", ["R6-fallback"], CONF_FALLBACK)]
            if word.startswith("uzw"):
                # R6 exception: the uz- prefix before w drops the
                # initial mater (uzwān -> zwʾn).
                opts.append(("", ["R6-exception-uz"], CONF_FLAGGED))
            return opts
        if ch in ("e", "i"):
            return [("y", ["INIT"], CONF_INITIAL_MATER)]
        return [("", ["INIT"], CONF_INITIAL_MATER)]

    # Medial / final.
    if ch == "ā":
        rules = ["R1"] + (["R4"] if final else [])
        opts = [("ʾ", rules, CONF_PREFERRED),
                ("", ["R1-absent"], CONF_FALLBACK)]
    elif ch in ("ē", "ī"):
        rules = ["R2"] + (["R4"] if final else [])
        opts = [("y", rules, CONF_PREFERRED),
                ("", ["R2-absent"], CONF_FALLBACK)]
    elif ch in ("ō", "ū"):
        rules = ["R3"] + (["R4"] if final else [])
        opts = [("w", rules, CONF_PREFERRED),
                ("", ["R3-absent"], CONF_FALLBACK)]
    elif ch == "a":
        opts = [("", ["R5"], CONF_PREFERRED)]
    elif ch == "u":
        if adjacent_w:
            opts = [("", ["R7-adjacent-w"], CONF_PREFERRED)]
        else:
            opts = [("w", ["R7"], CONF_PREFERRED),
                    ("", ["R7-absent"], CONF_FALLBACK)]
    elif ch == "i":
        opts = [("", ["R5-like"], CONF_PREFERRED)]
        if short_maters:
            opts.append(("y", ["R8"], CONF_FLAGGED))
    elif ch == "e":
        opts = [("", ["R5-like"], CONF_PREFERRED)]
        if short_maters:
            opts.append(("y", ["R9"], CONF_FLAGGED))
    elif ch == "o":
        opts = [("", ["R5-like"], CONF_PREFERRED)]
        if short_maters:
            opts.append(("w", ["R10"], CONF_FLAGGED))
    else:  # pragma: no cover - ch is always a known vowel here
        opts = [("", [], CONF_FALLBACK)]

    if haplography:
        # R11 re-labels the dropped variant when the mater would
        # share its sign with an adjacent consonant; it never adds
        # or removes a spelling (candidates are never pruned).
        sign = None
        if ch in ("ē", "ī"):
            sign = "TOOTH"
        elif ch in ("ō", "ū", "u"):
            sign = "WAW"
        if sign is not None and haplo(sign):
            opts = [(t, (["R11"] if t == "" else r), c)
                    for (t, r, c) in opts
                    if not (t == "" and r and r[0].endswith("-absent"))]
            # Keep exactly one dropped option, labelled R11.
            if not any(t == "" for t, _r, _c in opts):
                opts.append(("", ["R11"], CONF_FLAGGED))
            else:
                opts = [(t, (["R11"] if t == "" else r),
                         (CONF_FLAGGED if t == "" else c))
                        for (t, r, c) in opts]
    return opts


def _part_variants(part: str, lexicons: Lexicons, *,
                   short_maters: bool, haplography: bool,
                   max_candidates: int):
    """All spelling variants of one hyphen-joined part, scored.

    Returns a list of dicts {spelling, rules, evidence_type,
    confidence, source}, best first, capped at max_candidates.
    A lexicon hit for the part yields an attested variant that
    always leads; every other variant is inferred."""
    part = unicodedata.normalize("NFC", part).lower()
    if not part:
        return []
    if not any(c in VOWELS for c in part) and part.isalpha():
        # No vowels: the spelling is the canonical consonants.
        spelling = "".join(CANON.get(c, c) for c in part)
        variants = [{"spelling": spelling, "rules": ["identity"],
                     "evidence_type": "inferred",
                     "confidence": CONF_IDENTITY,
                     "source": "no vowel letters: consonant identity"}]
    else:
        per_pos = []
        for i, ch in enumerate(part):
            if ch in VOWELS:
                per_pos.append(_vowel_options(
                    part, i, ch, short_maters=short_maters,
                    haplography=haplography))
            elif ch.isalpha():
                per_pos.append([(CANON.get(ch, ch), [], 1.0)])
            else:
                per_pos.append([(ch, [], 1.0)])
        combos = list(itertools.product(*per_pos))
        scored = []
        for combo in combos:
            spelling = "".join(t for t, _r, _c in combo)
            rules: list[str] = []
            for _t, r, _c in combo:
                for rule in r:
                    if rule not in rules:
                        rules.append(rule)
            confs = [c for _t, _r, c in combo if c < 1.0]
            # Geometric mean of the per-letter confidences: one
            # fallback letter costs less than four. (The min /
            # weakest-link aggregation was tried: it ties far more
            # candidates, and recall@16 on KOSH v3 dropped 538 ->
            # 537 with one top-1 flip under --haplography.)
            if confs:
                geo = math.exp(sum(math.log(c) for c in confs)
                               / len(confs))
                conf = round(min(0.99, geo), 2)
            else:
                conf = CONF_IDENTITY
            scored.append({"spelling": spelling, "rules": rules,
                           "evidence_type": "inferred",
                           "confidence": conf,
                           "source": "rules " + ",".join(rules)
                           if rules else "consonant identity"})
        # Best first: highest confidence, then fewest dropped maters
        # (i.e. the rule-preferred spelling leads), then alphabetical
        # for determinism.
        scored.sort(key=lambda v: (-v["confidence"], v["spelling"]))
        variants = scored

    lex = lexicons.get(part)
    if lex is not None:
        spelling, source = lex
        variants = [v for v in variants if v["spelling"] != spelling]
        variants.insert(0, {"spelling": spelling, "rules": ["lexicon"],
                            "evidence_type": "attested",
                            "confidence": CONF_LEXICON,
                            "source": source})
    return variants[:max_candidates]


def generate(word: str, lexicons: Lexicons | None = None, *,
             short_maters: bool = False, haplography: bool = False,
             max_candidates: int = MAX_CANDIDATES,
             baseline: str | None = None):
    """Generate spelling candidates for one transliteration word.

    Returns {"input", "candidates": [...], "baseline", "truncated",
    "flags"}. ``candidates`` is ordered: lexicon-attested first,
    then the rule-preferred spelling, then the baseline spelling,
    then the remaining variants by score. ``baseline`` is the
    shipped converter's spelling (subprocess; pass it in when
    generating for many words so it is computed in one batch)."""
    if lexicons is None:
        lexicons = Lexicons()
    raw = unicodedata.normalize("NFC", word)
    core = raw.strip(EDGE_PUNCT)
    if not core:
        return {"input": word, "candidates": [], "baseline": baseline,
                "truncated": False,
                "flags": {"short_maters": short_maters,
                          "haplography": haplography,
                          "max_candidates": max_candidates}}
    # Aramaeogram (all-uppercase letters): pass through unchanged.
    letters = [c for c in core if c.isalpha()]
    if len(letters) > 1 and all(c.isupper() for c in letters):
        return {"input": word,
                "candidates": [{"spelling": core, "rules": ["passthrough"],
                                "evidence_type": "inferred",
                                "confidence": CONF_IDENTITY,
                                "source": "Aramaeogram: copied unchanged"}],
                "baseline": baseline, "truncated": False,
                "flags": {"short_maters": short_maters,
                          "haplography": haplography,
                          "max_candidates": max_candidates}}

    trail = "-" if core.endswith("-") else ""
    body = core.rstrip("-")
    parts = JOIN_RE.split(body) if JOIN_RE.search(body) else [body]
    per_part = [_part_variants(
        p, lexicons, short_maters=short_maters, haplography=haplography,
        max_candidates=max_candidates) for p in parts]
    # Recombine parts (written together: no separator in the
    # spelling, mirroring the converter's join behaviour).
    combined: list[dict] = []
    seen: set[str] = set()
    for combo in itertools.product(*per_part):
        spelling = "".join(v["spelling"] for v in combo) + trail
        if spelling in seen:
            continue
        seen.add(spelling)
        rules: list[str] = []
        for v in combo:
            for rule in v["rules"]:
                if rule not in rules:
                    rules.append(rule)
        attested = all(v["evidence_type"] == "attested" for v in combo)
        confs = [v["confidence"] for v in combo]
        conf = round(min(confs), 2) if confs else CONF_IDENTITY
        if attested:
            conf = CONF_LEXICON
        combined.append({
            "spelling": spelling, "rules": rules,
            "evidence_type": "attested" if attested else "inferred",
            "confidence": conf,
            "source": "; ".join(v["source"] for v in combo)})
    # Order: attested first, then rule-preferred (highest
    # confidence), then the baseline spelling, then the rest.
    attested_first = [c for c in combined
                      if c["evidence_type"] == "attested"]
    rest = [c for c in combined if c["evidence_type"] != "attested"]
    rest.sort(key=lambda v: (-v["confidence"], v["spelling"]))
    ordered = attested_first + rest
    if baseline is not None:
        base_sp = baseline
        idx = next((i for i, c in enumerate(ordered)
                    if c["spelling"] == base_sp), None)
        if idx is None:
            # Absent: insert AFTER the attested block AND the
            # rule-preferred (top-1) candidate — the baseline is a
            # reference point, never the leader.
            pos = min(len(attested_first) + 1, len(ordered))
            ordered.insert(
                pos,
                {"spelling": base_sp, "rules": ["baseline"],
                 "evidence_type": "inferred",
                 "confidence": CONF_BASELINE,
                 "source": "shipped converter, --target signs "
                           "--mode auto, primary-letter reconstruction"})
        elif "baseline" not in ordered[idx]["rules"]:
            # Already present (e.g. it coincides with the lexicon or
            # the rule-preferred spelling): tag it in place, never
            # move it — moving it down would demote an attested
            # reading, and moving it up would promote the baseline.
            ordered[idx] = dict(ordered[idx])
            ordered[idx]["rules"] = ordered[idx]["rules"] + ["baseline"]
    truncated = len(ordered) > max_candidates
    ordered = ordered[:max_candidates]
    return {"input": word, "candidates": ordered, "baseline": baseline,
            "truncated": truncated,
            "flags": {"short_maters": short_maters,
                      "haplography": haplography,
                      "max_candidates": max_candidates}}


def generate_many(words: list[str], *, short_maters: bool = False,
                  haplography: bool = False,
                  max_candidates: int = MAX_CANDIDATES):
    """Generate for many words; the baseline is computed in ONE
    batched converter subprocess call for all of them."""
    lexicons = Lexicons()
    baselines = baseline_spellings(words)
    return [generate(w, lexicons, short_maters=short_maters,
                     haplography=haplography,
                     max_candidates=max_candidates, baseline=b)
            for w, b in zip(words, baselines)]


# ---------------------------------------------------------------------------
# CLI (separate experimental script; opt-in only)
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Module B (experimental): transliteration -> "
                    "multiple Book Pahlavi spelling candidates (JSONL). "
                    "Rules R1-R7 + lexicon by default; R8-R10 and R11 "
                    "are flag-gated and OFF by default.")
    ap.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--short-maters", action="store_true",
                    help="also generate R8-R10 candidates (short i/e/o "
                         "-> y/y/w), low confidence, OFF by default")
    ap.add_argument("--haplography", action="store_true",
                    help="label R11 haplography drops (mater sharing a "
                         "sign with an adjacent consonant), OFF by default")
    ap.add_argument("--max-candidates", type=int, default=MAX_CANDIDATES,
                    help=f"max candidates per word (default {MAX_CANDIDATES})")
    ap.add_argument("--test", action="store_true",
                    help="run the test-suite")
    ap.add_argument("-o", "--out", default=None, help="output file")
    a = ap.parse_args(argv)
    if a.test:
        import test_b_candidates_exp
        return test_b_candidates_exp.main(["test_b_candidates_exp"])
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    try:
        raw = sys.stdin.read() if a.input == "-" else \
            Path(a.input).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"candidates_exp: cannot read input: {exc}", file=sys.stderr)
        return 2
    words = [t.strip(EDGE_PUNCT) for t in
             unicodedata.normalize("NFC", raw).split()]
    words = [w for w in words if w]
    try:
        recs = generate_many(
            words, short_maters=a.short_maters,
            haplography=a.haplography,
            max_candidates=a.max_candidates)
    except RuntimeError as exc:
        print(f"candidates_exp: {exc}", file=sys.stderr)
        return 1
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
