#!/usr/bin/env python3
"""Module D — Transcription -> Normalization -> Book Pahlavi (spelling).

Normalizes each transcription word to its Book Pahlavi spelling, with
provenance, as JSONL:

    {"input": ..., "output_spelling": ..., "source": "lexicon|model|heuristic",
     "confidence": ..., "uncertain": bool,
     "provenance": {"rule_or_entry": ..., "source_ref": ...}}

Pipeline per word, in order (ARCHITECTURE.md Module D):
  (1) lexicon — converter/lexicon.json + ml-spelling/huzwaresh-lexicon.json
      (attested spellings; confidence 1.0, uncertain false);
  (2) ML model v3 — ml-spelling/predict_v3.py via subprocess (E2 copy
      checkpoint, beam search). predict_v3.py emits NO logprob, so the
      dev-tuned threshold (REPORT.md:383, -0.5 avg logprob/token for the
      E2 ensemble hybrid) cannot be applied through this interface:
      model outputs are therefore conservatively marked uncertain: true
      and confidence is null, with the reason in provenance;
  (3) heuristic — converter v3 auto mode via subprocess
      (--target signs); the spelling is the primary-letter reconstruction
      of the sign sequence (TOOTH -> d, WAW-NUN-AYIN-RESH -> w, ...),
      i.e. the transliteration string that, converted letter-for-letter,
      reproduces the heuristic signs. Always uncertain: true.

Words already in spelling shape (no vowel letters) go to (3) directly;
all-uppercase words (Aramaeograms) pass through unchanged. The model is
only asked for vowel-bearing words, mirroring unified_convert.py's
ml_rewrite. A failed model call (missing checkpoint/venv) warns on
stderr and falls back to (3) for every word. --no-model skips (2).

The converter and the model are only ever called by subprocess; nothing
is re-implemented here.

Usage:
    python3 module_d_normalize.py in.txt
    echo "ud dād kār" | python3 module_d_normalize.py -
    python3 module_d_normalize.py in.txt --no-model
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent  # 18_Raw_Pahlavi_Script/
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
MAPPING_PATH = BASE / "converter" / "mapping.json"
CONV_LEXICON_PATH = BASE / "converter" / "lexicon.json"
HUZ_LEXICON_PATH = BASE / "ml-spelling" / "huzwaresh-lexicon.json"
ML_PREDICT = BASE / "ml-spelling" / "predict_v3.py"
ML_CHECKPOINT = BASE / "ml-spelling" / "seq2seq_v3_e2_copy_checkpoint.pt"

VENV_HOME = Path(os.environ.get("UNIFIED_VENV_HOME",
                                 Path.home() / "workspace" / "venvs"))
MP_LM_PY = Path(os.environ.get("UNIFIED_MP_LM_PY",
                               VENV_HOME / "mp-lm" / "bin" / "python"))

VOWELS = set("aāeēiīoōuū")
EDGE_PUNCT = "()[]<>,.;:!?\"'’‘«»“”…"
JOIN_RE = re.compile(r"(?<=[^\W\d_])[-\u2011](?=[^\W\d_])")
# Characters a valid model spelling may contain (mapping letters + vowels).
KNOWN_SPELLING_CHARS: set[str] = set()


def _sign_id(label: str) -> str:
    head = re.split(r"\s*[(=]", label, maxsplit=1)[0].strip()
    return re.sub(r"\s+", "-", head).upper()


class Lexicons:
    """Attested spellings: converter lexicon + huzwaresh lexicon."""

    def __init__(self):
        # word -> (spelling, source_ref, kinds)
        self.entries: dict[str, tuple[str, str, list[str]]] = {}
        if CONV_LEXICON_PATH.is_file():
            raw = json.loads(CONV_LEXICON_PATH.read_text(encoding="utf-8"))
            for word, info in raw.get("entries", {}).items():
                self.entries[word] = (info["spelling"], info.get("source", ""),
                                      ["converter-lexicon"])
        if HUZ_LEXICON_PATH.is_file():
            raw = json.loads(HUZ_LEXICON_PATH.read_text(encoding="utf-8"))
            for word, info in raw.get("entries", {}).items():
                ref = info.get("source", "")
                if info.get("heterogram"):
                    ref += f" (heterogram {info['heterogram']})"
                if word in self.entries:
                    old_sp, old_ref, kinds = self.entries[word]
                    if old_sp == info["spelling"]:
                        self.entries[word] = (
                            old_sp, old_ref + " ; also huzwaresh-lexicon: "
                            + ref,
                            kinds + ["huzwaresh-lexicon"])
                    # A spelling conflict would be recorded, never silently
                    # resolved; none exists today (ud/dād agree).
                else:
                    self.entries[word] = (info["spelling"],
                                          "huzwaresh-lexicon: " + ref,
                                          ["huzwaresh-lexicon"])

    def get(self, word: str):
        return self.entries.get(word)


def load_primary_letters() -> dict[str, str]:
    """Sign id -> first (primary) letter in mapping.json order, for the
    heuristic spelling reconstruction. Built at runtime from the mapping."""
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for ch, info in mapping.get("consonants", {}).items():
        out.setdefault(_sign_id(info["sign"]), ch)
    out.setdefault("DIVIDER", ".")
    out.setdefault("LIGATURE-X2", "?")
    return out


def _run(cmd, input_text=None):
    try:
        return subprocess.run([str(c) for c in cmd],
                              input=(input_text.encode("utf-8")
                                     if input_text is not None else None),
                              capture_output=True, timeout=300)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        print(f"module_d: subprocess failed: {exc}", file=sys.stderr)
        return None


class Normalizer:
    def __init__(self, allow_model: bool = True, beam: int = 5,
                 checkpoint: Path = ML_CHECKPOINT):
        self.lexicons = Lexicons()
        self.primary = load_primary_letters()
        self.allow_model = allow_model
        self.beam = beam
        self.checkpoint = checkpoint
        self._model_cache: dict[str, str | None] = {}
        self._model_failed = False

    # -- step (2): model -------------------------------------------------
    def model_predict(self, words: list[str]) -> dict[str, str | None]:
        """Batch predict_v3.py (E2 checkpoint); word -> beam spelling or
        None when the model gives nothing usable. One subprocess call."""
        todo = [w for w in sorted(set(words)) if w not in self._model_cache]
        if todo and self.allow_model and not self._model_failed:
            if not ML_PREDICT.is_file() or not self.checkpoint.is_file():
                print("module_d: --model unavailable: predict script or "
                      "E2 checkpoint missing; using heuristic",
                      file=sys.stderr)
                self._model_failed = True
            else:
                ml_py = MP_LM_PY if MP_LM_PY.is_file() else Path(sys.executable)
                proc = _run([ml_py, ML_PREDICT, "--ckpt", self.checkpoint,
                             "--beam", self.beam, *todo])
                if proc is None or proc.returncode != 0:
                    err = (proc.stderr.decode("utf-8", "replace")
                           if proc else "")
                    print(f"module_d: model call failed "
                          f"({err.strip()[:200]}); using heuristic",
                          file=sys.stderr)
                    self._model_failed = True
                else:
                    beam: dict[str, str] = {}
                    current = None
                    for line in proc.stdout.decode("utf-8", "replace").splitlines():
                        m = re.match(r"^(\S+):\s*$", line)
                        if m:
                            current = m.group(1)
                            continue
                        m = re.match(r"^\s+beam:\s+(\S+)\s+signs=", line)
                        if m and current:
                            beam[current] = m.group(1)
                    for w in todo:
                        self._model_cache[w] = beam.get(w)
        return {w: self._model_cache.get(w) for w in words}

    @staticmethod
    def valid_model_spelling(word: str, spelling: str | None) -> bool:
        """A model spelling is usable only if it is a clean transliteration
        string: non-empty, no join hyphen (the model sometimes emits a
        trailing '-', e.g. beam 'šnʾy-'), no whitespace, not the input
        itself, and only known spelling characters."""
        if not spelling or spelling == word:
            return False
        if "-" in spelling or any(c.isspace() for c in spelling):
            return False
        if any(c not in KNOWN_SPELLING_CHARS for c in spelling):
            return False
        return True

    # -- step (3): heuristic ---------------------------------------------
    def heuristic_spellings(self, words: list[str]) -> dict[str, str]:
        """Converter auto mode (--target signs) via subprocess, one call
        for the whole batch; signs -> primary-letter spelling."""
        out: dict[str, str] = {}
        if not words:
            return out
        if not CONVERTER.is_file():
            print("module_d: converter not found; heuristic unavailable",
                  file=sys.stderr)
            return {w: "?" for w in words}
        proc = _run([sys.executable, CONVERTER, "-", "--mode", "auto",
                     "--target", "signs"], input_text="\n".join(words))
        if proc is None or proc.returncode != 0:
            print("module_d: converter call failed; heuristic unavailable",
                  file=sys.stderr)
            return {w: "?" for w in words}
        lines = proc.stdout.decode("utf-8", "replace").splitlines()
        for word, signs_line in zip(words, lines):
            letters = []
            for tok in re.split(r"[+~]", signs_line.strip()):
                tok = tok.strip()
                if not tok:
                    continue
                letters.append(self.primary.get(tok, "?"))
            out[word] = "".join(letters) if letters else "?"
        for w in words:
            out.setdefault(w, "?")
        return out

    # -- per-part pipeline ------------------------------------------------
    def normalize_part(self, part: str, model: dict, heuristic: dict):
        """Return (spelling, source, confidence, uncertain, provenance)."""
        lex = self.lexicons.get(part)
        if lex is not None:
            spelling, ref, _kinds = lex
            return (spelling, "lexicon", 1.0, False,
                    {"rule_or_entry": f"lexicon:{part}",
                     "source_ref": ref})
        if part.isupper():
            # Aramaeogram: already in spelling form; nothing to normalize.
            return (part, "heuristic", None, False,
                    {"rule_or_entry": "identity-passthrough (Aramaeogram)",
                     "source_ref": "input already in Book Pahlavi spelling "
                                   "form; no normalization applied"})
        if self.allow_model and any(c in VOWELS for c in part):
            pred = model.get(part)
            if self.valid_model_spelling(part, pred):
                return (pred, "model", None, True,
                        {"rule_or_entry": "seq2seq v3 E2 copy checkpoint, "
                                          "beam search (width "
                                          f"{self.beam})",
                         "source_ref": "ml-spelling/predict_v3.py "
                                       "(E2 checkpoint); no logprob emitted, "
                                       "so the dev threshold (-0.5) cannot be "
                                       "applied — marked uncertain"})
        h = heuristic.get(part, "?")
        return (h, "heuristic", None, True,
                {"rule_or_entry": "converter auto-mode heuristic "
                                  f"(signs -> primary letters: {h})",
                 "source_ref": "converter/mapping.json + "
                               "translit_to_book_pahlavi.py (auto mode)"})

    def normalize_text(self, text: str):
        """Yield one JSONL record (dict) per whitespace token."""
        tokens = unicodedata.normalize("NFC", text).split()
        # Split tokens into parts; collect model/heuristic work first so
        # each subprocess runs once for the whole text.
        jobs = []  # (token, core, parts)
        model_words: set[str] = set()
        heuristic_words: set[str] = set()
        for tok in tokens:
            core = tok.strip(EDGE_PUNCT)
            if not core:
                continue
            parts = JOIN_RE.split(core)
            jobs.append((tok, core, parts))
            for p in parts:
                if self.lexicons.get(p) is None and not p.isupper():
                    if any(c in VOWELS for c in p):
                        model_words.add(p)
                    heuristic_words.add(p)
        model = self.model_predict(sorted(model_words)) \
            if model_words else {}
        heuristic = self.heuristic_spellings(sorted(heuristic_words)) \
            if heuristic_words else {}
        for tok, core, parts in jobs:
            results = [self.normalize_part(p, model, heuristic)
                       for p in parts]
            if len(results) == 1:
                spelling, source, conf, unc, prov = results[0]
            else:
                spelling = "-".join(r[0] for r in results)
                source = ("heuristic" if any(r[1] == "heuristic" for r in results)
                          else "model" if any(r[1] == "model" for r in results)
                          else "lexicon")
                conf = None  # multi-part: no single confidence applies
                unc = any(r[3] for r in results)
                prov = {"rule_or_entry": " + ".join(r[4]["rule_or_entry"]
                                                    for r in results),
                        "source_ref": " + ".join(r[4]["source_ref"]
                                                for r in results),
                        "parts": [r[4] for r in results]}
            yield {"input": tok, "output_spelling": spelling,
                   "source": source, "confidence": conf, "uncertain": unc,
                   "provenance": prov}


def _init_known_chars():
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    KNOWN_SPELLING_CHARS.update(mapping.get("consonants", {}).keys())
    KNOWN_SPELLING_CHARS.update(VOWELS)
    KNOWN_SPELLING_CHARS.update("ʼʾʻʿ")


_init_known_chars()  # at import time: valid_model_spelling needs it


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Module D: transcription -> normalized Book Pahlavi "
                    "spelling (JSONL per word, with provenance).")
    ap.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--no-model", action="store_true",
                    help="skip the ML step; lexicon -> heuristic only")
    ap.add_argument("--beam", type=int, default=5,
                    help="beam width for predict_v3.py (default 5)")
    ap.add_argument("--ckpt", default=str(ML_CHECKPOINT),
                    help="seq2seq checkpoint (default E2 copy)")
    ap.add_argument("-o", "--out", default=None, help="output file")
    a = ap.parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    try:
        raw = sys.stdin.read() if a.input == "-" else \
            Path(a.input).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"module_d: cannot read input: {exc}", file=sys.stderr)
        return 2
    norm = Normalizer(allow_model=not a.no_model, beam=a.beam,
                      checkpoint=Path(a.ckpt))
    out_lines = [json.dumps(rec, ensure_ascii=False)
                 for rec in norm.normalize_text(raw)]
    text = "\n".join(out_lines) + ("\n" if out_lines else "")
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
