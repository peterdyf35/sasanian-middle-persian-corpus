#!/usr/bin/env python3
"""Module C — OCR status.

Prints the verdict and the numbers only. Contains NO OCR code and must
never grow any: until the acceptance gate in CONTRACT.md is met there is
nothing to run. Figures are quoted from ml-spelling/ocr/AUDIT.md §5
(final verdict, 2026-12-03).

Usage: python3 status.py
Exit code is 0: this script reports the verdict; the verdict itself is
NO-GO, which is a property of the OCR route, not a failure of this script.
"""

from __future__ import annotations

VERDICT = "NO-GO"
BEST_PRINT_ACC = "3.3% (CRNN v1, epoch 8: 5/151 words, Madan p. 7)"
CHECKPOINTS = [
    ("CRNN v1, epoch 8", "3.3%", "5/151"),
    ("CRNN v1, epoch 16 (best synthetic)", "1.7%", "3/173"),
    ("CRNN v2, epoch 2", "2.3%", "4/173"),
    ("CRNN v2, epoch 4", "0.0%", "0/173"),
    ("CRNN v2, epoch 6", "1.2%", "2/173"),
]
SYNTHETIC = "v1 79.6% (epoch 16), v2 51.2% (epoch 6) — synthetic only"
GATE = "~50% word accuracy on a held-out real-print page"
ROOT_CAUSE = ("typeface shape, not scale: the print's isolated tooth is a "
              "U-bowl, Mehraban's is a hook; the model splits each print "
              "glyph into 2-3 characters; page-7 <-> TITUS alignment "
              "unresolved")
SOURCE = "ml-spelling/ocr/AUDIT.md §5 (final verdict, 2026-12-03)"


def main() -> int:
    print("Module C — Manuscript OCR: " + VERDICT)
    print(f"  best real-print word accuracy: {BEST_PRINT_ACC}")
    for name, acc, frac in CHECKPOINTS:
        print(f"    {name}: {acc} ({frac})")
    print(f"  synthetic (NOT the gate): {SYNTHETIC}")
    print(f"  acceptance gate: {GATE}")
    print(f"  root cause: {ROOT_CAUSE}")
    print(f"  consequence: no pairs extracted, no v4 model; spelling-model "
          f"score stays at v3 hybrid 52/90 = 57.8%")
    print(f"  source: {SOURCE}")
    print("  unblockers, in order: (1) labelled real-print words by a "
          "human reader + fine-tune; (2) Ham-dibrih font if downloadable; "
          "(3) line-level CRNN + TITUS language model")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
