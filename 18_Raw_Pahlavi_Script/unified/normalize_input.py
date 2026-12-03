#!/usr/bin/env python3
"""P0-1 — optional, lossy normalisation of č -> c for PahGen input.

Standalone stage (see toolkit/ARCHITECTURE.md, P0-1). The v3 converter
does NOT know č: without this stage č reaches the converter as '?'
(ASCII U+003F, a recorded gap). This stage is opt-in only — default
behaviour of the converter is unchanged — and every replacement is
logged in the report, so the lossy step is never silent.

Only č (U+010D) -> c (U+0063) for now. ǰ -> j has NO decision behind it
and is NOT normalised here.

  normalize_pahgen(text) -> (normalized_text, replacements)
  replacement: {"char": "č", "position": int, "replacement": "c",
                "lossy": True}
  position = 0-based index in the NFC-normalised input text (the input
  is NFC-normalised first, as in the unified pipeline, so a decomposed
  c + U+030C counts as one č at one position).

CLI:
    python3 normalize_input.py in.txt [--report] [--report-file report.json]
    echo "hakarč" | python3 normalize_input.py -
    python3 normalize_input.py --test   # runs test_normalize_input.py

The normalised text goes to stdout (or -o FILE); the JSON report goes
to stderr with --report, or to a file with --report-file.

Exit codes: 0 success; 2 unreadable input / unwritable report file.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent

SOURCE_CHAR = "č"       # U+010D
REPLACEMENT = "c"       # U+0063 — lossy: č and c are distinct letters


def normalize_pahgen(text: str) -> tuple[str, list[dict]]:
    """Replace every č with c; return (normalized_text, replacements).

    Each replacement records the original character, its 0-based
    position in the NFC-normalised input, the replacement and the fact
    that the conversion is lossy. Text without č is returned unchanged
    with an empty replacement list.
    """
    text = unicodedata.normalize("NFC", text)
    replacements: list[dict] = []
    out: list[str] = []
    for i, ch in enumerate(text):
        if ch == SOURCE_CHAR:
            replacements.append({"char": SOURCE_CHAR, "position": i,
                                 "replacement": REPLACEMENT, "lossy": True})
            out.append(REPLACEMENT)
        else:
            out.append(ch)
    return "".join(out), replacements


def build_report(replacements: list[dict]) -> dict:
    """JSON report for a list of replacements from normalize_pahgen."""
    return {"replacements": replacements, "count": len(replacements)}


def build_parser():
    ap = argparse.ArgumentParser(
        description="P0-1: optionally normalise č -> c (lossy, reported) "
                    "before the v3 converter. Without this stage č "
                    "becomes '?' in the converter; this stage changes "
                    "nothing by default — it must be called explicitly.")
    ap.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--report", action="store_true",
                    help="print the JSON replacement report to stderr")
    ap.add_argument("--report-file", default=None, metavar="FILE",
                    help="write the JSON replacement report to FILE")
    ap.add_argument("-o", "--out", default=None,
                    help="output file for the normalised text "
                         "(default: stdout)")
    ap.add_argument("--test", action="store_true",
                    help="run test_normalize_input.py")
    return ap


def read_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.test:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "test_normalize_input", "-v"],
            cwd=str(HERE))
        return proc.returncode

    try:
        raw = read_input(args.input)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"normalize_input: cannot read input: {exc}", file=sys.stderr)
        return 2
    normalized, replacements = normalize_pahgen(raw)
    report = build_report(replacements)
    if args.report_file:
        try:
            Path(args.report_file).write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
        except OSError as exc:
            print(f"normalize_input: cannot write report: {exc}",
                  file=sys.stderr)
            return 2
    if args.report:
        sys.stderr.write(json.dumps(report, ensure_ascii=False) + "\n")
    if args.out:
        try:
            Path(args.out).write_text(normalized, encoding="utf-8")
        except OSError as exc:
            print(f"normalize_input: cannot write output: {exc}",
                  file=sys.stderr)
            return 2
    else:
        sys.stdout.write(normalized)
    return 0


if __name__ == "__main__":
    sys.exit(main())
