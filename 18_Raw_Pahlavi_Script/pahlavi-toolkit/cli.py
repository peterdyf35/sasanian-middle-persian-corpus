#!/usr/bin/env python3
"""pahlavi-toolkit — one central CLI for the Middle Persian Digital
Writing Toolkit (P1).

Coordination only. This file contains NO converter, reverse, OCR or
normalization logic: every subcommand delegates to the existing module
by subprocess, exactly like ``unified/unified_convert.py`` does, and
only passes arguments through, chains stages, and carries provenance.

    convert    Module A — transliteration/transcription -> Book Pahlavi
               (unified/unified_convert.py; converter v3 + SVG renderer)
    reverse    Module B — Book Pahlavi / signs -> transliteration readings
               (toolkit/module_b_reverse.py)
    ocr        Module C — manuscript OCR: CONTRACT + status only, NO-GO
               (toolkit/module_c_ocr/status.py); never pretends OCR works
    normalize  Module D — transcription -> normalized spelling, JSONL
               (toolkit/module_d_normalize.py)
    pipeline   normalize -> [source exceptions] -> convert, with a
               provenance record for every stage

Input is a file or ``-`` for stdin; output is stdout or ``-o FILE``,
like the converter. Exit codes: 0 success; the exit code of the
failing module otherwise (convert/reverse/normalize/pipeline); 3 for
``ocr`` (NO-GO is a property of the OCR route, not a crash).

Run as a directory (``python3 pahlavi-toolkit ...``), as a module file
(``python3 pahlavi-toolkit/cli.py ...``), or via the ``pahlavi-toolkit``
launcher script in this directory. System ``python3`` (stdlib only) is
enough for this CLI; the modules pick their own interpreters
internally (v3test venv for SVG, mp-lm venv for the ML model).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "0.1.0"

HERE = Path(__file__).resolve().parent
BASE = HERE.parent  # 18_Raw_Pahlavi_Script/
UNIFIED_CONVERT = BASE / "unified" / "unified_convert.py"
MODULE_B = BASE / "toolkit" / "module_b_reverse.py"
MODULE_C_STATUS = BASE / "toolkit" / "module_c_ocr" / "status.py"
MODULE_D = BASE / "toolkit" / "module_d_normalize.py"
NORMALIZE_INPUT = BASE / "unified" / "normalize_input.py"
SOURCE_EXCEPTIONS = BASE / "unified" / "source_exceptions.py"

OCR_EXIT = 3  # NO-GO: the OCR route has no working model (see CONTRACT.md).


def _run(argv: list[str], description: str) -> subprocess.CompletedProcess:
    """Run one module by subprocess; stream its stdout/stderr through."""
    return subprocess.run([sys.executable, *[str(a) for a in argv]],
                          check=False)


def _run_to_file(argv: list[str], out_path: Path) -> subprocess.CompletedProcess:
    """Run one module by subprocess with stdout captured into a file
    (for modules with no -o option, e.g. source_exceptions.py)."""
    with open(out_path, "wb") as fh:
        return subprocess.run([sys.executable, *[str(a) for a in argv]],
                              stdout=fh, check=False)


def _missing(path: Path, what: str) -> int:
    print(f"pahlavi-toolkit: {what} not found: {path}", file=sys.stderr)
    print("pahlavi-toolkit: run from a full checkout of "
          "Sasanian_Middle_Persian_Corpus (18_Raw_Pahlavi_Script/).",
          file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------
# convert — Module A (unified_convert.py)
# ---------------------------------------------------------------------------
def cmd_convert(args: argparse.Namespace) -> int:
    if not UNIFIED_CONVERT.is_file():
        return _missing(UNIFIED_CONVERT, "unified converter")
    cmd = [UNIFIED_CONVERT, args.input,
           "--mode", args.mode, "--target", args.target,
           "--format", args.format]
    if args.ml:
        cmd.append("--ml")
    if args.tokenize:
        cmd.append("--tokenize")
    if args.from_signs:
        cmd.append("--from-signs")
    if args.report:
        cmd.append("--report")
    if args.strict:
        cmd.append("--strict")
    if args.no_join:
        cmd.append("--no-join")
    if args.apostrophe_aleph:
        cmd.append("--apostrophe-aleph")
    if args.out:
        cmd += ["-o", args.out]
    return _run(cmd, "convert").returncode


# ---------------------------------------------------------------------------
# reverse — Module B (module_b_reverse.py)
# ---------------------------------------------------------------------------
def cmd_reverse(args: argparse.Namespace) -> int:
    if not MODULE_B.is_file():
        return _missing(MODULE_B, "Module B (reverse)")
    cmd = [MODULE_B, args.input]
    if args.from_signs:
        cmd.append("--from-signs")
    if args.source:
        cmd += ["--source", args.source]
    if args.ranking_strategy != "baseline":
        cmd += ["--ranking-strategy", args.ranking_strategy]
    if args.out:
        cmd += ["-o", args.out]
    return _run(cmd, "reverse").returncode


# ---------------------------------------------------------------------------
# ocr — Module C (status only; NO-GO by contract)
# ---------------------------------------------------------------------------
def cmd_ocr(args: argparse.Namespace) -> int:
    """Report the Module C verdict. There is no OCR to run: the pure-
    Mehraban route is NO-GO (best real-print word accuracy 3.3% vs a
    ~50% gate; CONTRACT.md). This command prints the status and exits
    non-zero so no caller can mistake it for a successful OCR run.
    An optional image path is accepted only to name the input; its
    contents are never processed."""
    if not MODULE_C_STATUS.is_file():
        return _missing(MODULE_C_STATUS, "Module C status")
    if args.input and args.input != "-":
        print(f"pahlavi-toolkit ocr: input '{args.input}' noted — "
              "no OCR is performed on it (Module C is NO-GO).",
              file=sys.stderr)
    proc = _run([MODULE_C_STATUS], "ocr")
    print("pahlavi-toolkit ocr: NO-GO — no manuscript OCR is available.",
          file=sys.stderr)
    print("  Unblockers, in order: (1) labelled real-print words by a "
          "human reader + fine-tune; (2) the Ham-dibrih font if it ever "
          "becomes downloadable; (3) a line-level CRNN + TITUS language "
          "model.", file=sys.stderr)
    print("  See toolkit/module_c_ocr/CONTRACT.md and "
          "ml-spelling/ocr/AUDIT.md §5.", file=sys.stderr)
    return OCR_EXIT if proc.returncode == 0 else proc.returncode


# ---------------------------------------------------------------------------
# normalize — Module D (module_d_normalize.py)
# ---------------------------------------------------------------------------
def cmd_normalize(args: argparse.Namespace) -> int:
    if not MODULE_D.is_file():
        return _missing(MODULE_D, "Module D (normalize)")
    cmd = [MODULE_D, args.input]
    if args.no_model:
        cmd.append("--no-model")
    if args.beam != 5:
        cmd += ["--beam", str(args.beam)]
    if args.ckpt:
        cmd += ["--ckpt", args.ckpt]
    if args.out:
        cmd += ["-o", args.out]
    return _run(cmd, "normalize").returncode


# ---------------------------------------------------------------------------
# pipeline — normalize -> [source exceptions] -> convert
# ---------------------------------------------------------------------------
def _spellings_from_module_d(jsonl_path: Path) -> tuple[str, list[dict]]:
    """Plain spelling text + per-word provenance from Module D JSONL.

    This parses Module D's documented output format only; it does not
    re-implement any normalization. Words keep their input order and
    are joined with single spaces."""
    records: list[dict] = []
    words: list[str] = []
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        records.append(rec)
        words.append(rec["output_spelling"])
    return " ".join(words), records


def cmd_pipeline(args: argparse.Namespace) -> int:
    """normalize -> [normalize č→c first, if --normalize-c] ->
    [source exceptions, if --source] -> convert (mode transcription).

    Every stage runs by subprocess; the provenance record (stage,
    command, exit code, plus Module D's per-word provenance) goes to
    stderr with --report, or to --provenance FILE as JSON."""
    for path, what in ((MODULE_D, "Module D (normalize)"),
                       (UNIFIED_CONVERT, "unified converter")):
        if not path.is_file():
            return _missing(path, what)
    if args.normalize_c and not NORMALIZE_INPUT.is_file():
        return _missing(NORMALIZE_INPUT, "normalize_input (č→c)")
    if args.source and not SOURCE_EXCEPTIONS.is_file():
        return _missing(SOURCE_EXCEPTIONS, "source_exceptions")

    stages: list[dict] = []
    normalize_records: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="pahlavi-toolkit-") as td:
        tmp = Path(td)
        current = tmp / "input.txt"
        if args.input == "-":
            current.write_bytes(sys.stdin.buffer.read())
        else:
            current.write_bytes(Path(args.input).read_bytes())

        # Stage 0 (opt-in, P0-1): č -> c, lossy, reported by the module.
        if args.normalize_c:
            out0 = tmp / "stage0-normalized.txt"
            proc = _run([NORMALIZE_INPUT, str(current), "--report",
                         "-o", str(out0)], "pipeline: normalize-input")
            stages.append({"stage": "normalize-input (č→c, P0-1)",
                           "command": "unified/normalize_input.py --report",
                           "exit_code": proc.returncode})
            if proc.returncode != 0:
                return proc.returncode
            current = out0

        # Stage 1: Module D -> JSONL.
        d_jsonl = tmp / "stage1-normalize.jsonl"
        cmd_d = [MODULE_D, str(current)]
        if args.no_model:
            cmd_d.append("--no-model")
        if args.beam != 5:
            cmd_d += ["--beam", str(args.beam)]
        cmd_d += ["-o", str(d_jsonl)]
        proc = _run(cmd_d, "pipeline: normalize")
        stages.append({"stage": "normalize (Module D)",
                       "command": "toolkit/module_d_normalize.py"
                                  + (" --no-model" if args.no_model else ""),
                       "exit_code": proc.returncode})
        if proc.returncode != 0:
            return proc.returncode
        spelling_text, normalize_records = _spellings_from_module_d(d_jsonl)
        current = tmp / "stage1-spellings.txt"
        current.write_text(spelling_text, encoding="utf-8")

        # Stage 2 (optional): source-specific written spellings (P0-4).
        if args.source:
            out2 = tmp / "stage2-source.txt"
            # source_exceptions.py has no -o: its output is stdout.
            proc = _run_to_file([SOURCE_EXCEPTIONS, str(current),
                                 "--source", args.source], out2)
            stages.append({"stage": f"source-exceptions ({args.source})",
                           "command": "unified/source_exceptions.py "
                                      f"--source {args.source}",
                           "exit_code": proc.returncode})
            if proc.returncode != 0:
                return proc.returncode
            current = out2

        # Stage 3: convert the spellings (mode transcription).
        cmd_c = [UNIFIED_CONVERT, str(current),
                 "--mode", "transcription", "--target", args.target,
                 "--format", args.format]
        if args.ml:
            cmd_c.append("--ml")
        if args.strict:
            cmd_c.append("--strict")
        if args.no_join:
            cmd_c.append("--no-join")
        if args.out:
            cmd_c += ["-o", args.out]
        proc = _run(cmd_c, "pipeline: convert")
        stages.append({"stage": "convert (Module A)",
                       "command": "unified/unified_convert.py "
                                  "--mode transcription "
                                  f"--target {args.target} "
                                  f"--format {args.format}",
                       "exit_code": proc.returncode})
        if proc.returncode != 0:
            return proc.returncode

    provenance = {
        "toolkit": "pahlavi-toolkit",
        "version": VERSION,
        "pipeline": "normalize -> "
                    + ("source-exceptions -> " if args.source else "")
                    + "convert",
        "input": args.input,
        "source": args.source,
        "stages": stages,
        "normalize": normalize_records,
    }
    if args.provenance:
        Path(args.provenance).write_text(
            json.dumps(provenance, ensure_ascii=False, indent=2),
            encoding="utf-8")
    if args.report:
        print(json.dumps(provenance, ensure_ascii=False, indent=2),
              file=sys.stderr)
    return 0


# ---------------------------------------------------------------------------
# argument parsing
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pahlavi-toolkit",
        description="One central CLI for the Middle Persian Digital "
                    "Writing Toolkit: convert / reverse / ocr / normalize "
                    "/ pipeline. Coordination only — every stage runs the "
                    "existing module by subprocess.")
    p.add_argument("--version", action="version",
                   version=f"pahlavi-toolkit {VERSION}")
    sub = p.add_subparsers(dest="command", metavar="COMMAND")

    c = sub.add_parser("convert", help="Module A: text -> Book Pahlavi")
    c.add_argument("input", nargs="?", default="-",
                   help="UTF-8 text file ('-' for stdin)")
    c.add_argument("--mode", choices=["auto", "translit", "transcription"],
                   default="auto")
    c.add_argument("--target", choices=["mehraban", "signs"],
                   default="mehraban")
    c.add_argument("--format", choices=["txt", "jsonl", "html", "svg"],
                   default="txt")
    c.add_argument("--ml", action="store_true",
                   help="ML rewrite of transcription words (seq2seq v3)")
    c.add_argument("--tokenize", action="store_true")
    c.add_argument("--from-signs", action="store_true",
                   help="input is sign names (TOOTH, WAW-NUN-AYIN-RESH, ...)")
    c.add_argument("--report", action="store_true")
    c.add_argument("--strict", action="store_true")
    c.add_argument("--no-join", action="store_true")
    c.add_argument("--apostrophe-aleph", action="store_true")
    c.add_argument("-o", "--out", metavar="OUT",
                   help="output file (default: stdout)")
    c.set_defaults(func=cmd_convert)

    r = sub.add_parser("reverse",
                       help="Module B: Book Pahlavi / signs -> readings")
    r.add_argument("input", nargs="?", default="-",
                   help="UTF-8 text file ('-' for stdin)")
    r.add_argument("--from-signs", action="store_true",
                   help="input is sign names, not Mehraban text")
    r.add_argument("--source", metavar="SOURCE",
                   help="source id in unified/source_exceptions.json "
                        "(e.g. textbook-p35)")
    r.add_argument("--ranking-strategy",
                   choices=["baseline", "experimental-v2"],
                   default="baseline",
                   help="candidate ranking strategy (default baseline; "
                        "experimental-v2 is the ranking experiment, "
                        "see toolkit/module_b_reverse.py)")
    r.add_argument("-o", "--out", metavar="OUT",
                   help="output file (default: stdout)")
    r.set_defaults(func=cmd_reverse)

    o = sub.add_parser("ocr", help="Module C: manuscript OCR (NO-GO)")
    o.add_argument("input", nargs="?", default=None,
                   help="manuscript image path (noted, never processed — "
                        "Module C has no working OCR)")
    o.set_defaults(func=cmd_ocr)

    n = sub.add_parser("normalize",
                       help="Module D: transcription -> spelling (JSONL)")
    n.add_argument("input", nargs="?", default="-",
                   help="UTF-8 text file ('-' for stdin)")
    n.add_argument("--no-model", action="store_true",
                   help="skip the ML step; lexicon -> heuristic only")
    n.add_argument("--beam", type=int, default=5)
    n.add_argument("--ckpt", metavar="CKPT",
                   help="seq2seq checkpoint (default E2 copy)")
    n.add_argument("-o", "--out", metavar="OUT",
                   help="output file (default: stdout)")
    n.set_defaults(func=cmd_normalize)

    pl = sub.add_parser(
        "pipeline",
        help="normalize -> [source exceptions] -> convert, with provenance")
    pl.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    pl.add_argument("--source", metavar="SOURCE",
                    help="apply source-specific spellings "
                         "(e.g. textbook-p35) before converting")
    pl.add_argument("--normalize-c", action="store_true",
                    help="opt-in first stage: č -> c (P0-1, lossy, "
                         "reported by the module)")
    pl.add_argument("--no-model", action="store_true",
                    help="skip the ML step inside normalize")
    pl.add_argument("--beam", type=int, default=5)
    pl.add_argument("--ml", action="store_true",
                    help="ML rewrite inside the convert stage")
    pl.add_argument("--target", choices=["mehraban", "signs"],
                    default="mehraban")
    pl.add_argument("--format", choices=["txt", "jsonl", "html", "svg"],
                    default="txt")
    pl.add_argument("--strict", action="store_true")
    pl.add_argument("--no-join", action="store_true")
    pl.add_argument("--report", action="store_true",
                    help="print the provenance record (JSON) to stderr")
    pl.add_argument("--provenance", metavar="FILE",
                    help="write the provenance record (JSON) to FILE")
    pl.add_argument("-o", "--out", metavar="OUT",
                    help="output file (default: stdout)")
    pl.set_defaults(func=cmd_pipeline)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
