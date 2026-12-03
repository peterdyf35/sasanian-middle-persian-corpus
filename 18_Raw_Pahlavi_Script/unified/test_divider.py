#!/usr/bin/env python3
"""Tests for divider.py (P0-2) — run: python3 test_divider.py
(or: python3 divider.py --test). Stdlib only; no venv needed."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIVIDER = os.path.join(HERE, "divider.py")
CONVERTER = os.path.join(HERE, "..", "converter", "translit_to_book_pahlavi.py")
PY = sys.executable

sys.path.insert(0, HERE)
from divider import map_signs  # noqa: E402


def test_single_divider():
    mapped, n = map_signs("DIVIDER")
    assert mapped == "DIVIDER-SENTENCE-END", mapped
    assert n == 1


def test_kart_sentence():
    # Empirical converter output for 'kart.' in --target signs:
    # KAPH+WAW-NUN-AYIN-RESH+TAW+DIVIDER
    mapped, n = map_signs("KAPH+WAW-NUN-AYIN-RESH+TAW+DIVIDER")
    assert mapped == "KAPH+WAW-NUN-AYIN-RESH+TAW+DIVIDER-SENTENCE-END", mapped
    assert n == 1


def test_no_divider_unchanged():
    text = "KAPH+WAW-NUN-AYIN-RESH+TAW HE+KAPH+LAMEDH+SADHE"
    mapped, n = map_signs(text)
    assert mapped == text
    assert n == 0


def test_multiple_dividers():
    text = "KAPH+TAW+DIVIDER\nHE+DIVIDER"
    mapped, n = map_signs(text)
    assert mapped == "KAPH+TAW+DIVIDER-SENTENCE-END\nHE+DIVIDER-SENTENCE-END", mapped
    assert n == 2


def test_no_partial_match():
    # A longer token merely containing DIVIDER must not be rewritten.
    text = "DIVIDERX XDIVIDER DIVIDER-2"
    mapped, n = map_signs(text)
    assert mapped == text, mapped
    assert n == 0


def test_end_to_end_via_converter():
    # Live probe: the converter's real signs token for '.' is DIVIDER,
    # and this stage maps it to DIVIDER-SENTENCE-END. (Default auto mode:
    # 'kart.' is read as transcription, so the medial vowel is dropped
    # by the heuristic rather than becoming '?', as in translit mode.)
    proc = subprocess.run(
        [PY, CONVERTER, "--target", "signs", "-"],
        input="kart.".encode("utf-8"),
        capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    signs = proc.stdout.decode("utf-8").strip()
    assert signs == "KAPH+WAW-NUN-AYIN-RESH+TAW+DIVIDER", signs
    mapped, n = map_signs(signs)
    assert mapped == "KAPH+WAW-NUN-AYIN-RESH+TAW+DIVIDER-SENTENCE-END", mapped
    assert n == 1


def test_cli_stdin_stdout():
    proc = subprocess.run(
        [PY, DIVIDER, "-"],
        input="KAPH+TAW+DIVIDER".encode("utf-8"),
        capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert proc.stdout.decode("utf-8") == "KAPH+TAW+DIVIDER-SENTENCE-END"
    assert "dividers=1" in proc.stderr.decode("utf-8")


def test_cli_missing_file():
    proc = subprocess.run([PY, DIVIDER, "no-such-signs.txt"],
                          capture_output=True)
    assert proc.returncode == 2


if __name__ == "__main__":
    test_single_divider()
    test_kart_sentence()
    test_no_divider_unchanged()
    test_multiple_dividers()
    test_no_partial_match()
    test_end_to_end_via_converter()
    test_cli_stdin_stdout()
    test_cli_missing_file()
    print("8/8 divider tests pass")
