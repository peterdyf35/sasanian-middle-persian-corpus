#!/usr/bin/env python3
"""Unified Pahlavi converter — orchestrator (wrapper only, no converter code).

Pipelines the existing, user-owned components by subprocess; it never
re-implements the mapping and never modifies the converter, the SVG
renderer, the ML code or the tokenizer:

  input (transliteration / transcription / sign names)
    -> normalise (NFC; unknown characters reported, never silently dropped)
    -> [--ml] seq2seq v3 (E2 checkpoint) rewrites transcription words that
       are not in the lexicon, as transliteration spellings
    -> converter v3 (../converter/translit_to_book_pahlavi.py, subprocess)
    -> [--format svg] render_svg.py (subprocess, v3test venv: uharfbuzz)
    -> output: Mehraban text | signs | SVG | HTML | JSONL | token IDs

Python runtimes (see README for why three exist):
  * system ``python3`` — this script and the v3 converter (stdlib only).
  * ``<venv-home>/v3test`` — SVG rendering (uharfbuzz).
  * ``<venv-home>/mp-lm`` — ML prediction (torch) and
    SentencePiece tokenisation (sentencepiece lives only in that venv).
    (``<venv-home>`` defaults to ``~/workspace/venvs``; inside a venv the
    interpreter is ``bin/python`` on POSIX, ``Scripts/python.exe`` on
    Windows — resolved by toolkit/_paths.py, the single source of truth
    shared with toolkit/module_d_normalize.py.)

Exit codes: 0 success; 1 ``--strict`` with an unknown letter / gap;
2 a required component (converter, renderer, checkpoint, model) is missing.

Usage:
    python3 unified_convert.py in.txt
    python3 unified_convert.py in.txt --mode translit --target signs
    python3 unified_convert.py in.txt --format svg -o out.svg
    python3 unified_convert.py in.txt --ml --report
    python3 unified_convert.py in.txt --tokenize
    python3 unified_convert.py --from-signs signs.txt
    echo "TOOTH WAW-NUN-AYIN-RESH" | python3 unified_convert.py --from-signs -
    python3 unified_convert.py --test     # runs test_unified.py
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
REPO = BASE.parent  # Sasanian_Middle_Persian_Corpus/

CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
MAPPING_PATH = BASE / "converter" / "mapping.json"
LEXICON_PATH = BASE / "converter" / "lexicon.json"
SVG_RENDERER = BASE / "svg-renderer" / "render_svg.py"
ML_PREDICT = BASE / "ml-spelling" / "predict_v3.py"
ML_CHECKPOINT = BASE / "ml-spelling" / "seq2seq_v3_e2_copy_checkpoint.pt"
TOKENIZER_MODEL = REPO / "19_Tokenizer_Prototype" / "mp-bpe-4000.model"

# Interpreter paths are overridable via environment variables so the project
# runs outside ~/workspace (another checkout, Windows, CI). Defaults keep the
# current behaviour on this machine. (Review of commit 0245261, 2026-12-03:
# hardcoded venv paths blocked running anywhere else.) Absolute overrides
# always win over UNIFIED_VENV_HOME. The resolver lives in
# toolkit/_paths.py — the single source of truth, shared with
# toolkit/module_d_normalize.py. unified imports it (toolkit never imports
# unified, so there is no cycle); `_python_in_venv` is kept as an alias so
# existing importers (test_unified.py) keep working.
sys.path.insert(0, str(BASE / "toolkit"))
from _paths import (  # noqa: E402  (needs the sys.path insert above)
    default_venv_home,
    python_in_venv as _python_in_venv,
    venv_python,
)


VENV_HOME = default_venv_home()
V3TEST_PY = venv_python("v3test", VENV_HOME)
MP_LM_PY = venv_python("mp-lm", VENV_HOME)

GAP = "?"  # ASCII U+003F — what the v3 converter actually emits for gaps.
VOWELS = set("aāeēiīoōuū")
# Punctuation stripped from a token's edges before ML lookup, then re-attached.
EDGE_PUNCT = "()[]<>,.;:!?\"'’‘«»“”…"


# ---------------------------------------------------------------------------
# mapping.json, inverted at runtime (the file itself is never touched)
# ---------------------------------------------------------------------------
def _sign_id(label: str) -> str:
    """'tooth (daleth-gimel-yodh)' -> 'TOOTH'; 'he = <...>' -> 'HE'."""
    head = re.split(r"\s*[(=]", label, maxsplit=1)[0].strip()
    return re.sub(r"\s+", "-", head).upper()


def load_mapping():
    """Return (sign_id -> Mehraban text, known_chars set)."""
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    sign_to_text: dict[str, str] = {}
    for _ch, info in mapping.get("consonants", {}).items():
        sid = _sign_id(info["sign"])
        text = "".join(chr(int(h, 16)) for h in info["out"])
        sign_to_text.setdefault(sid, text)
    # The sentence divider has no consonant entry; '.' renders as U+003A.
    sign_to_text.setdefault("DIVIDER", "\u003a")
    known: set[str] = set()
    known.update(mapping.get("consonants", {}).keys())
    known.update(mapping.get("aliases", {}).keys())
    known.update(mapping.get("vowels", {}).get("initial", {}).keys())
    known.update(VOWELS)
    known.update("ʼʾʻʿ")
    known.update(mapping.get("dropped", []))
    return sign_to_text, known


def signs_to_mehraban(text: str, unknown: list | None = None) -> str:
    """Convert sign names to Mehraban codepoints.

    Input words are separated by whitespace; signs inside a word are
    separated by ``+`` (``TOOTH+WAW-NUN-AYIN-RESH``). A whole token that
    is itself one sign name (``WAW-NUN-AYIN-RESH``) is matched as a unit —
    splitting on ``-`` would break such names. Unknown sign names become
    ``?`` and, when ``unknown`` is given, are appended to it.
    """
    sign_to_text, _known = load_mapping()
    out_words = []
    for token in text.split():
        token = token.strip().upper()
        if not token:
            continue
        if token in sign_to_text:
            out_words.append(sign_to_text[token])
            continue
        parts = token.split("+")
        rendered = []
        ok = True
        for part in parts:
            part = part.strip()
            if part in sign_to_text:
                rendered.append(sign_to_text[part])
            else:
                ok = False
                if unknown is not None:
                    unknown.append(part)
                rendered.append(GAP)
        out_words.append("".join(rendered) if ok else "".join(rendered))
    return " ".join(out_words)


def known_characters() -> set[str]:
    """Characters the v3 converter knows (for unknown-character reports)."""
    _signs, known = load_mapping()
    return known


def find_unknown_chars(text: str) -> dict[str, int]:
    """Alphabetic input characters outside the converter's known set."""
    known = known_characters()
    counts: dict[str, int] = {}
    for ch in text:
        # An uppercase ASCII letter is the same known letter in the
        # converter's Aramaeogram path (V/S/M convert fine); only a
        # character whose lowercase form is also unknown counts.
        if ch.isalpha() and ch not in known and ch.lower() not in known:
            counts[ch] = counts.get(ch, 0) + 1
    return counts


# ---------------------------------------------------------------------------
# subprocess helpers
# ---------------------------------------------------------------------------
def _run(cmd, input_text=None, err_note=""):
    try:
        proc = subprocess.run(
            [str(c) for c in cmd],
            input=input_text.encode("utf-8") if input_text is not None else None,
            capture_output=True,
        )
    except FileNotFoundError as exc:
        print(f"unified: missing component: {exc.filename} {err_note}",
              file=sys.stderr)
        return None
    return proc


def run_converter(text: str, args) -> tuple[str, str, int]:
    """Run the v3 converter on `text` (stdin); return (stdout, stderr, rc)."""
    if not CONVERTER.is_file():
        print(f"unified: converter not found: {CONVERTER}", file=sys.stderr)
        return "", "", 2
    cmd = [sys.executable, CONVERTER, "-",
           "--mode", args.mode, "--target", args.target,
           "--format", args.format]
    if args.strict:
        cmd.append("--strict")
    if args.report:
        cmd.append("--report")
    if args.no_join:
        cmd.append("--no-join")
    if args.apostrophe_aleph:
        cmd.append("--apostrophe-aleph")
    proc = _run(cmd, input_text=text)
    if proc is None:
        return "", "", 2
    return (proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"), proc.returncode)


def load_lexicon_words() -> set[str]:
    if not LEXICON_PATH.is_file():
        return set()
    raw = json.loads(LEXICON_PATH.read_text(encoding="utf-8"))
    return set(raw.get("entries", {}).keys())


# ---------------------------------------------------------------------------
# --ml: seq2seq v3 (E2 checkpoint) for transcription words outside the lexicon
# ---------------------------------------------------------------------------
def ml_rewrite(text: str, mode: str) -> tuple[str, int, str]:
    """Replace transcription words (not in lexicon) by ML-predicted spellings.

    Returns (rewritten_text, n_replaced, warning). On any ML failure the
    original text is returned with a warning — the pipeline falls back to
    the converter's heuristic, never fails silently and never crashes.
    The predicted spellings are transliteration strings (no vowel letters),
    so the converter's auto mode treats them as translit (letter-for-letter)
    while lexicon words keep going through the converter's lexicon path.
    """
    if mode == "translit":
        return text, 0, "--ml ignored in --mode translit (nothing to predict)"
    if not ML_PREDICT.is_file() or not ML_CHECKPOINT.is_file():
        return text, 0, "--ml unavailable: predict script or E2 checkpoint missing"
    ml_py = MP_LM_PY if MP_LM_PY.is_file() else Path(sys.executable)
    lexicon = load_lexicon_words()

    # Split into whitespace tokens; strip edge punctuation for lookup.
    tokens = text.split(" ")
    candidates: list[str] = []
    positions: list[tuple[int, str, str, str]] = []  # idx, core, pre, post
    for i, tok in enumerate(tokens):
        pre, core, post = "", tok, ""
        while core and core[0] in EDGE_PUNCT:
            pre += core[0]
            core = core[1:]
        while core and core[-1] in EDGE_PUNCT:
            post = core[-1] + post
            core = core[:-1]
        if not core or "-" in core or core.isupper():
            continue
        if core in lexicon:
            continue
        if not any(c in VOWELS for c in core):
            continue  # already translit-shaped; nothing to predict
        candidates.append(core)
        positions.append((i, core, pre, post))
    if not candidates:
        return text, 0, ""
    uniq = sorted(set(candidates))
    proc = _run([ml_py, ML_PREDICT, "--ckpt", ML_CHECKPOINT, *uniq],
                err_note="(ML predictor)")
    if proc is None or proc.returncode != 0:
        err = (proc.stderr.decode("utf-8", "replace") if proc else "")
        return text, 0, f"--ml failed ({err.strip()[:200]}); using heuristic"
    # Parse predict_v3.py output: blocks "word:" then "  beam: <spelling>".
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
    if not beam:
        return text, 0, "--ml produced no parsable predictions; using heuristic"
    new_tokens = list(tokens)
    replaced = 0
    for idx, core, pre, post in positions:
        if core in beam and beam[core] and beam[core] != core:
            new_tokens[idx] = pre + beam[core] + post
            replaced += 1
    return " ".join(new_tokens), replaced, ""


# ---------------------------------------------------------------------------
# --tokenize: SentencePiece BPE (model in 19_Tokenizer_Prototype/)
# ---------------------------------------------------------------------------
TOKENIZE_HELPER = (
    "import sys, sentencepiece as spm\n"
    "sp = spm.SentencePieceProcessor(model_file=sys.argv[1])\n"
    "for line in sys.stdin:\n"
    "    line = line.rstrip('\\n')\n"
    "    print(' '.join(map(str, sp.encode(line, out_type=int))))\n"
)


def run_tokenize(text: str) -> int:
    """Print one line of token IDs per input line. Returns exit code."""
    if not TOKENIZER_MODEL.is_file():
        print(f"unified: tokenizer model not found: {TOKENIZER_MODEL}",
              file=sys.stderr)
        return 2
    ml_py = MP_LM_PY if MP_LM_PY.is_file() else Path(sys.executable)
    proc = _run([ml_py, "-c", TOKENIZE_HELPER, str(TOKENIZER_MODEL)],
                input_text=text, err_note="(sentencepiece)")
    if proc is None:
        return 2
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace").strip()
        if "sentencepiece" in err or "ModuleNotFoundError" in err:
            print("unified: sentencepiece is not installed for this Python; "
                  f"it lives in {MP_LM_PY}",
                  file=sys.stderr)
        else:
            print(f"unified: tokenisation failed: {err[:500]}", file=sys.stderr)
        return 2
    sys.stdout.write(proc.stdout.decode("utf-8", "replace"))
    return 0


# ---------------------------------------------------------------------------
# --format svg: converter text -> render_svg.py (v3test venv, uharfbuzz)
# ---------------------------------------------------------------------------
def run_svg(mehraban_text: str) -> tuple[str, int]:
    if not V3TEST_PY.is_file():
        print(f"unified: v3test python not found: {V3TEST_PY}", file=sys.stderr)
        return "", 2
    if not SVG_RENDERER.is_file():
        print(f"unified: SVG renderer not found: {SVG_RENDERER}", file=sys.stderr)
        return "", 2
    proc = _run([V3TEST_PY, SVG_RENDERER, "-"], input_text=mehraban_text,
                err_note="(SVG renderer)")
    if proc is None:
        return "", 2
    if proc.returncode != 0:
        print("unified: SVG rendering failed: "
              + proc.stderr.decode("utf-8", "replace")[:500], file=sys.stderr)
        return "", 2
    return proc.stdout.decode("utf-8", "replace"), 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser():
    ap = argparse.ArgumentParser(
        description="Unified Pahlavi converter — orchestrator over the v3 "
                    "converter, SVG renderer, seq2seq v3 ML model and "
                    "SentencePiece tokenizer.")
    ap.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--mode", choices=["auto", "translit", "transcription"],
                    default="auto")
    ap.add_argument("--target", choices=["mehraban", "signs"], default="mehraban")
    ap.add_argument("--format", choices=["txt", "jsonl", "html", "svg"],
                    default="txt", help="svg is a unified-only format")
    ap.add_argument("--ml", action="store_true",
                    help="rewrite transcription words outside the lexicon "
                         "with the seq2seq v3 E2 model (fallback: heuristic)")
    ap.add_argument("--tokenize", action="store_true",
                    help="print SentencePiece token IDs instead of converting")
    ap.add_argument("--from-signs", action="store_true",
                    help="input is sign names (TOOTH, WAW-NUN-AYIN-RESH, ...)")
    ap.add_argument("--report", action="store_true",
                    help="print a conversion report to stderr")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 on unknown letters / gaps")
    ap.add_argument("--no-join", action="store_true",
                    help="do not treat a hyphen between letters as a join mark")
    ap.add_argument("--apostrophe-aleph", action="store_true",
                    help="treat ASCII ' and ’ as aleph")
    ap.add_argument("-o", "--out", default=None, help="output file (default: stdout)")
    ap.add_argument("--test", action="store_true", help="run test_unified.py")
    return ap


def read_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.test:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "test_unified", "-v"],
            cwd=str(HERE))
        return proc.returncode

    try:
        raw = read_input(args.input)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"unified: cannot read input: {exc}", file=sys.stderr)
        return 2
    text = unicodedata.normalize("NFC", raw)
    unknown_chars = find_unknown_chars(text)

    if args.tokenize:
        return run_tokenize(text)

    if args.from_signs:
        unknown_signs: list[str] = []
        out = signs_to_mehraban(text, unknown=unknown_signs)
        if unknown_signs:
            print(f"unified: unknown signs: {sorted(set(unknown_signs))}",
                  file=sys.stderr)
            if args.strict:
                return 1
        if args.out:
            Path(args.out).write_text(out, encoding="utf-8")
        else:
            sys.stdout.write(out)
        return 0

    ml_replaced = 0
    if args.ml:
        text, ml_replaced, warn = ml_rewrite(text, args.mode)
        if warn:
            print(f"unified: {warn}", file=sys.stderr)

    fmt = args.format
    svg_mode = fmt == "svg"
    conv_format = "txt" if svg_mode else fmt
    # Build a shallow copy of args with the converter-side format.
    conv_args = argparse.Namespace(**vars(args))
    conv_args.format = conv_format
    out, err, rc = run_converter(text, conv_args)
    if rc == 2:
        return 2
    if err:
        sys.stderr.write(err)
    if svg_mode:
        if args.target != "mehraban":
            print("unified: --format svg needs --target mehraban",
                  file=sys.stderr)
            return 2
        out, rc = run_svg(out)
        if rc != 0:
            return rc

    gaps = out.count(GAP)
    if args.strict and (gaps or unknown_chars):
        print(f"unified: strict mode: {gaps} gap(s), unknown chars: "
              f"{sorted(unknown_chars)}", file=sys.stderr)
        return 1
    if args.report:
        words = len(text.split())
        lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        print(f"unified report: {lines} line(s), {words} word(s), "
              f"{gaps} gap(s) {GAP!r}, unknown chars: "
              f"{sorted(unknown_chars) or 'none'}, "
              f"ML-replaced words: {ml_replaced}", file=sys.stderr)
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    return rc


if __name__ == "__main__":
    sys.exit(main())
