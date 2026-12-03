#!/usr/bin/env python3
"""Validate the v3 converter against the PahGen sample (read-only).

Reads ``pahgen-sample.jsonl`` (50 transliteration/English pairs, sampled
from the 317-row PahGen train parquet) from OUTSIDE the public repo —
default ``~/workspace/unified-sources-work/pahgen-sample.jsonl`` — because
PahGen has **no declared licence**: no PahGen data file is committed to
the repo. Only aggregate statistics are printed (and optionally written
to a markdown report); no sample sentence is reproduced in the repo.

Each transliteration is run through the v3 converter (subprocess, auto
mode) and scored by whether the output contains the gap character ``?``
(ASCII U+003F). Input is NFC-normalised and stripped of surrounding
whitespace only; editorial brackets ``[ ]`` pass through unchanged, as
the converter does.

Usage:
    python3 validate_pahgen.py [--sample PATH] [--out REPORT.md] [--limit N]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONVERTER = HERE.parent / "converter" / "translit_to_book_pahlavi.py"
DEFAULT_SAMPLE = (Path(os.environ.get(
    "UNIFIED_WORK_DIR", Path.home() / "workspace" / "unified-sources-work"))
    / "pahgen-sample.jsonl")

sys.path.insert(0, str(HERE))
from unified_convert import find_unknown_chars  # noqa: E402  (reuse, no copy)

GAP = "?"


def convert_one(text: str) -> str:
    proc = subprocess.run(
        [sys.executable, str(CONVERTER), "-", "--mode", "auto"],
        input=text.encode("utf-8"), capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace")[:300])
    return proc.stdout.decode("utf-8", "replace")


def validate(sample_path: Path, limit: int | None = None):
    records = []
    with sample_path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    if limit:
        records = records[:limit]
    results = []
    unknown_total: Counter = Counter()
    for rec in records:
        text = rec["transliteration"].strip()
        out = convert_one(text)
        # A '?' in the INPUT (e.g. a transliteration question mark) passes
        # through into the output; only gaps beyond those count as gaps.
        gaps = out.count(GAP) - text.count(GAP)
        unknown = find_unknown_chars(text)
        unknown_total.update(unknown)
        results.append({"id": rec.get("id"), "source_row": rec.get("source_row"),
                        "gaps": gaps, "unknown": unknown,
                        "n_chars": len(text)})
    n = len(results)
    n_clean = sum(1 for r in results if r["gaps"] == 0)
    total_gaps = sum(r["gaps"] for r in results)
    worst = sorted(results, key=lambda r: -r["gaps"])[:5]
    return {"n": n, "n_clean": n_clean,
            "pct_clean": (100.0 * n_clean / n) if n else 0.0,
            "total_gaps": total_gaps,
            "unknown_total": dict(unknown_total),
            "worst": worst}


def render(stats: dict, sample_path: Path) -> str:
    lines = []
    lines.append("# PahGen validation (aggregate statistics only)")
    lines.append("")
    lines.append(f"Sample: `{sample_path}` — 50 pairs sampled systematically "
                 "from the 317-row PahGen train parquet "
                 "(parquet itself is NOT in the repo: no declared licence).")
    lines.append("Converter: v3, auto mode, one subprocess call per sentence. "
                 "A sentence counts as clean when its output contains no gap "
                 "character `?` (ASCII U+003F) beyond any `?` already present "
                 "in the input (a transliteration question mark passes through).")
    lines.append("")
    lines.append(f"- Sentences validated: **{stats['n']}**")
    lines.append(f"- Clean (no `?`): **{stats['n_clean']} "
                 f"({stats['pct_clean']:.1f}%)**")
    lines.append(f"- Total gap characters: **{stats['total_gaps']}**")
    lines.append(f"- Unknown input characters (distinct, with counts): "
                 f"**{stats['unknown_total'] or 'none'}**")
    lines.append("- Worst sentences (by gap count; ids only, text not "
                 "reproduced — PahGen is unlicensed):")
    for w in stats["worst"]:
        if w["gaps"]:
            lines.append(f"  - id {w['id']} (source row {w['source_row']}): "
                         f"{w['gaps']} gap(s), unknown chars "
                         f"{sorted(w['unknown']) or 'none'}")
    if not any(w["gaps"] for w in stats["worst"]):
        lines.append("  - (none: every sentence was clean)")
    lines.append("")
    lines.append("Note: PahGen's 'Parsig' column is Latin transliteration, "
                 "not Book Pahlavi script, so this validates the converter's "
                 "input handling (unknown letters, transcription heuristics), "
                 "not a rendering against a printed original.")
    lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sample", type=Path, default=DEFAULT_SAMPLE)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    if not args.sample.is_file():
        print(f"validate_pahgen: sample not found: {args.sample}", file=sys.stderr)
        return 2
    if not CONVERTER.is_file():
        print(f"validate_pahgen: converter not found: {CONVERTER}", file=sys.stderr)
        return 2
    stats = validate(args.sample, args.limit)
    print(f"pahgen: {stats['n_clean']}/{stats['n']} clean "
          f"({stats['pct_clean']:.1f}%), {stats['total_gaps']} gap(s) total, "
          f"unknown chars: {stats['unknown_total'] or 'none'}")
    if args.out:
        args.out.write_text(render(stats, args.sample), encoding="utf-8")
        print(f"pahgen: report -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
