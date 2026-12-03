#!/usr/bin/env python3
"""Source-dependent spelling exceptions (P0-4) — preprocessing stage.

The general rule is UNCHANGED: ``r`` -> waw (reh U+0631), per
MacKenzie/Pandey. This stage applies NO general rule. It only rewrites a
reading to its attested written spelling when the reading is registered
under the source the caller explicitly selects with ``--source``.

Registry: ``source_exceptions.json`` next to this script. Format::

    {source_id, source_ref (full citation),
     entries: [{reading, written, attestation: {page, sentence, layer}}]}

First registered source: ``textbook-p35`` — Middle Persian teaching book,
p. 35, header «جمله» (pre-MacKenzie transliteration system; title/author
unknown — do not attribute). Attested in the original print
(``~/workspace/telegram-bot/media/287167861.jpg``) and the user's
three-layer report (``~/workspace/telegram-bot/media/287167862.md``):

  * reading ``kār``  -> written ``kʾl`` (sentence 1, layer الف)
  * reading ``kart`` -> written ``klt`` (sentences 1-5, layer الف;
    the verb is written ``klt`` in all five narrative sentences;
    huzwāresh OBYDWN is not used)

Precision note: these spellings are attested in the page-35 textbook
print, NOT in Madan 1911. The registry records the actual source; a
``madan-1911`` source may be added later only with its own page/line
evidence. Do not relabel the source.

Behaviour: the written spelling is substituted into the text, so the
downstream converter (translit mode, letter-for-letter) renders exactly
what the print shows. Reading and written form stay separate: the
rendered output shows the written form; the mapping report (``--report``,
JSON to stderr) carries both forms plus the source ref::

    {"word": "kār", "reading": "kār", "written": "kʾl",
     "source": "textbook-p35", "source_ref": "<full citation>"}

Default (no ``--source``) behaviour is unchanged: the input passes
through untouched. An unknown ``--source`` id is an error (exit code 2).

Usage:
    echo "kār kart" | python3 source_exceptions.py --source textbook-p35
    python3 source_exceptions.py --source textbook-p35 in.txt --report
    python3 source_exceptions.py in.txt            # no --source: unchanged
    python3 source_exceptions.py --test            # runs test_source_exceptions.py

Importable:
    from source_exceptions import apply_source_exceptions
    text, report = apply_source_exceptions("kār kart", "textbook-p35")
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY_PATH = HERE / "source_exceptions.json"

# Punctuation stripped from a token's edges before registry lookup, then
# re-attached (same set as unified_convert.EDGE_PUNCT).
EDGE_PUNCT = "()[]<>,.;:!?\"'’‘«»“”…"


class UnknownSourceError(ValueError):
    """Raised when the requested --source id is not in the registry."""


def load_registry(registry_path=None) -> dict:
    """Load the exceptions registry (default: source_exceptions.json)."""
    path = Path(registry_path) if registry_path else REGISTRY_PATH
    if not path.is_file():
        raise FileNotFoundError(f"source exceptions registry not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def apply_source_exceptions(text: str, source_id: str,
                            registry: dict | None = None,
                            registry_path=None) -> tuple[str, list[dict]]:
    """Rewrite readings registered under `source_id` to written spellings.

    Returns (rewritten_text, report). `report` is a list of
    {word, reading, written, source, source_ref} — one entry per replaced
    token. `word` is the input token as it appeared (edge punctuation
    included); `reading` is the registry reading it matched; `written`
    is the attested spelling. Whitespace and unregistered words pass
    through unchanged. Raises UnknownSourceError for an unknown source id.
    """
    if registry is None:
        registry = load_registry(registry_path)
    if registry.get("source_id") != source_id:
        raise UnknownSourceError(
            f"unknown source: {source_id!r} "
            f"(registry holds {registry.get('source_id')!r})")
    entries = {e["reading"]: e["written"]
               for e in registry.get("entries", [])}
    source_ref = registry.get("source_ref", "")

    report: list[dict] = []

    def replace_token(tok: str) -> str:
        pre, core, post = "", tok, ""
        while core and core[0] in EDGE_PUNCT:
            pre += core[0]
            core = core[1:]
        while core and core[-1] in EDGE_PUNCT:
            post = core[-1] + post
            core = core[:-1]
        if core in entries:
            written = entries[core]
            report.append({"word": tok, "reading": core, "written": written,
                           "source": source_id, "source_ref": source_ref})
            return pre + written + post
        return tok

    # Split keeping separators so whitespace is preserved exactly.
    parts = re.split(r"(\s+)", text)
    out = "".join(p if p == "" or p[0].isspace() else replace_token(p)
                  for p in parts)
    return out, report


def build_parser():
    ap = argparse.ArgumentParser(
        description="Source-dependent spelling exceptions (P0-4): rewrite "
                    "readings registered under --source to their attested "
                    "written spellings. No --source: input passes through "
                    "unchanged.")
    ap.add_argument("input", nargs="?", default="-",
                    help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--source", default=None,
                    help="registry source id, e.g. textbook-p35")
    ap.add_argument("--report", action="store_true",
                    help="print the mapping report (JSON) to stderr")
    ap.add_argument("--registry", default=None,
                    help="registry JSON path (default: source_exceptions.json)")
    ap.add_argument("--test", action="store_true",
                    help="run test_source_exceptions.py")
    return ap


def read_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.test:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "test_source_exceptions", "-v"],
            cwd=str(HERE))
        return proc.returncode

    try:
        raw = read_input(args.input)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"source_exceptions: cannot read input: {exc}", file=sys.stderr)
        return 2

    if args.source is None:
        # Default behaviour: input passes through untouched.
        sys.stdout.write(raw)
        if args.report:
            sys.stderr.write("[]\n")
        return 0

    try:
        registry = load_registry(args.registry)
        text, report = apply_source_exceptions(
            raw, args.source, registry=registry)
    except FileNotFoundError as exc:
        print(f"source_exceptions: {exc}", file=sys.stderr)
        return 2
    except UnknownSourceError as exc:
        print(f"source_exceptions: {exc}", file=sys.stderr)
        return 2

    if args.report:
        sys.stderr.write(json.dumps(report, ensure_ascii=False, indent=2)
                         + "\n")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
