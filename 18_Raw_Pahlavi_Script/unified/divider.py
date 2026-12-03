#!/usr/bin/env python3
"""Post-process converter signs output: map the divider token to its
independent identifier (P0-2).

The converter emits U+003A in Mehraban text for '.' / ',' (sentence end),
but in `--target signs` it emits the token ``DIVIDER`` — verified
empirically 2026-12-03 (do not assume; re-probe with the command below
if the converter changes):

    $ printf 'kart.\\n' | python3 translit_to_book_pahlavi.py - --target signs
    KAPH+WAW-NUN-AYIN-RESH+TAW+DIVIDER
    $ printf '.\\n' | python3 translit_to_book_pahlavi.py - --target signs
    DIVIDER

This stage maps that token — and only that token — to the independent
signs-layer identifier ``DIVIDER-SENTENCE-END``. It never touches the
text layer: Mehraban output keeps U+003A as its fallback, and U+2026
(three horizontal dots) is NOT used as a replacement for the triangular
three-dot mark. ``mapping.json`` is untouched (``divider_marks`` there
stays documentation-only); this file is the only place the mapping
lives.

Usage:
    python3 divider.py signs.txt            # mapped signs on stdout
    converter ... --target signs | python3 divider.py -
    python3 divider.py signs.txt -o mapped.txt
    python3 divider.py --test               # runs test_divider.py

Exit codes: 0 success; 2 the input file is missing.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# What the converter v3 emits for U+003A in --target signs (probed, see above).
DIVIDER_TOKEN = "DIVIDER"

# Independent signs-layer identifier for the sentence-end divider
# (three-dot triangle: two dots above, one below).
DIVIDER_SENTENCE_END = "DIVIDER-SENTENCE-END"

# Token-boundary match: DIVIDER joined by '+' / '~' / space / newline in
# signs output. The lookarounds keep longer tokens (e.g. a hypothetical
# DIVIDER-X) untouched.
_DIVIDER_RE = re.compile(r"(?<![A-Z0-9-])DIVIDER(?![A-Z0-9-])")


def map_signs(signs_text: str) -> tuple[str, int]:
    """Map every DIVIDER token in signs output to DIVIDER-SENTENCE-END.

    Returns (mapped_text, count). Input without a divider is returned
    unchanged with count 0.
    """
    mapped, n = _DIVIDER_RE.subn(DIVIDER_SENTENCE_END, signs_text)
    return mapped, n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Map the converter's DIVIDER token in signs output "
        "to DIVIDER-SENTENCE-END (P0-2)."
    )
    ap.add_argument("input", nargs="?", default="-",
                    help="signs text file ('-' = stdin)")
    ap.add_argument("-o", "--out", default=None,
                    help="output file (default: stdout)")
    ap.add_argument("--test", action="store_true", help="run test_divider.py")
    args = ap.parse_args(argv)

    if args.test:
        import subprocess

        here = Path(__file__).resolve().parent
        proc = subprocess.run(
            [sys.executable, str(here / "test_divider.py")])
        return proc.returncode

    if args.input == "-":
        text = sys.stdin.read()
    else:
        path = Path(args.input)
        if not path.is_file():
            print(f"divider.py: no such file: {args.input}", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8")

    mapped, count = map_signs(text)
    if args.out:
        Path(args.out).write_text(mapped, encoding="utf-8")
    else:
        sys.stdout.write(mapped)
    print(f"dividers={count}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
