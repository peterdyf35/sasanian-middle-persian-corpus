#!/usr/bin/env python3
"""Tests for normalize_input.py (P0-1) — run: python3 -m unittest test_normalize_input -v.

  (a) normalize_pahgen("hakarč") -> ("hakarc", one replacement, č at
      position 5); multiple č keep their own positions; ǰ is NOT
      normalised (no decision exists for it).
  (b) Text without č is unchanged with an empty replacement list.
  (c) Default behaviour is unchanged: the v3 converter turns č into '?'
      (shown by running the real converter, no flag involved).
  (d) With normalisation, "hakarč" converts with no '?'.
  (e) CLI: stdin/file input, --report JSON preserves the original char
      and its position, --report-file writes the same JSON.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
NORMALIZE = HERE / "normalize_input.py"

sys.path.insert(0, str(HERE))
from normalize_input import build_report, normalize_pahgen  # noqa: E402


def run(cmd, input_text=None, cwd=None):
    return subprocess.run([str(c) for c in cmd],
                          input=(input_text.encode("utf-8")
                                 if input_text is not None else None),
                          capture_output=True, cwd=cwd)


def convert(text, mode="auto"):
    proc = run([sys.executable, CONVERTER, "-", "--mode", mode],
               input_text=text)
    assert proc.returncode == 0, proc.stderr.decode()
    return proc.stdout.decode("utf-8")


class TestNormalizePahgen(unittest.TestCase):
    def test_hakarc_single_replacement(self):
        """(a) hakarč -> hakarc; č recorded with char and position."""
        out, reps = normalize_pahgen("hakarč")
        self.assertEqual(out, "hakarc")
        self.assertEqual(reps, [{"char": "č", "position": 5,
                                 "replacement": "c", "lossy": True}])

    def test_multiple_positions(self):
        """(a) Every č is replaced and keeps its own position."""
        out, reps = normalize_pahgen("čč ač")
        self.assertEqual(out, "cc ac")
        self.assertEqual([r["position"] for r in reps], [0, 1, 4])
        self.assertTrue(all(r["char"] == "č" and r["lossy"] is True
                            for r in reps))

    def test_j_not_normalised(self):
        """(a) ǰ -> j has no decision behind it and is NOT touched."""
        out, reps = normalize_pahgen("ǰač")
        self.assertEqual(out, "ǰac")
        self.assertEqual(len(reps), 1)
        self.assertEqual(reps[0]["position"], 2)

    def test_no_c_unchanged(self):
        """(b) Text without č passes through untouched."""
        out, reps = normalize_pahgen("drwd ud dād\n")
        self.assertEqual(out, "drwd ud dād\n")
        self.assertEqual(reps, [])
        self.assertEqual(build_report(reps), {"replacements": [],
                                              "count": 0})

    def test_nfd_input_counts_as_one_c(self):
        """(a) Decomposed c + U+030C is NFC-normalised to one č first."""
        out, reps = normalize_pahgen("hakar" + "c\u030c")
        self.assertEqual(out, "hakarc")
        self.assertEqual(reps, [{"char": "č", "position": 5,
                                 "replacement": "c", "lossy": True}])


class TestNormalizeWithConverter(unittest.TestCase):
    def test_default_c_is_a_gap(self):
        """(c) No flag: the real converter turns č into '?' (U+003F)."""
        out = convert("hakarč")
        self.assertIn("?", out)
        self.assertEqual([hex(ord(c)) for c in out if c == "?"], ["0x3f"])
        self.assertEqual(convert("č"), "?")

    def test_normalized_hakarc_converts_clean(self):
        """(d) After normalisation hakarč converts with no '?'."""
        normalized, _reps = normalize_pahgen("hakarč")
        out = convert(normalized)
        self.assertNotIn("?", out)
        self.assertNotRegex(out, r"[A-Za-z]")  # no Latin survives


class TestNormalizeCLI(unittest.TestCase):
    def test_stdin_and_report(self):
        """(e) Stdin in, normalised text out, JSON report on stderr."""
        proc = run([sys.executable, NORMALIZE, "-", "--report"],
                   input_text="hakarč\n")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8"), "hakarc\n")
        report = json.loads(proc.stderr.decode("utf-8"))
        self.assertEqual(report["count"], 1)
        self.assertEqual(report["replacements"],
                         [{"char": "č", "position": 5,
                           "replacement": "c", "lossy": True}])

    def test_file_input_and_report_file(self):
        """(e) File in, --report-file writes the same JSON."""
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.txt"
            rep = Path(td) / "report.json"
            src.write_text("č ud č", encoding="utf-8")
            proc = run([sys.executable, NORMALIZE, str(src),
                        "--report-file", str(rep)])
            self.assertEqual(proc.returncode, 0, proc.stderr.decode())
            self.assertEqual(proc.stdout.decode("utf-8"), "c ud c")
            report = json.loads(rep.read_text(encoding="utf-8"))
            self.assertEqual(report["count"], 2)
            self.assertEqual([r["position"] for r in report["replacements"]],
                             [0, 5])
            self.assertTrue(all(r["char"] == "č" for r in
                                report["replacements"]))

    def test_missing_input_exits_2(self):
        """(e) Unreadable input exits 2, like the unified CLI."""
        proc = run([sys.executable, NORMALIZE, "/tmp/no-such-file-p0-1.txt"])
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
