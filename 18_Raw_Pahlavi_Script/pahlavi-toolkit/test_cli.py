#!/usr/bin/env python3
"""End-to-end tests for the pahlavi-toolkit central CLI (P1).

Every test runs the real CLI by subprocess against the real modules
(nothing mocked except the filesystem). The ML model is skipped
(--no-model) so the suite stays fast; Module D's lexicon/heuristic
paths are what these tests exercise.

Run with system python3 (stdlib only):
    python3 test_cli.py
or
    python3 -m unittest test_cli -v

Test sentences (shared with unified/test_unified.py and
toolkit/test_toolkit.py):
  DENKARD — first sentence of Denkard Book VI (Madan 1911), as
    transliterated in TITUS (Shaked 1979 edition; wording may differ
    from Madan — edition difference, not a converter error).
  PAGE35 — line 1 of the textbook page 35 (hakarc hēč kār ī nēvak
    nē kart, "he never did any good deed").
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAUNCHER = HERE / "pahlavi-toolkit"

DENKARD = ("(pad nām ī yazd) šnāyišn ī dādār ohrmazd, frāz āfrīgānīh "
           "ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād.")
PAGE35 = "hakarc hēč kār ī nēvak nē kart"


def run_cli(*argv: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    """Run the CLI as a directory: python3 pahlavi-toolkit ..."""
    return subprocess.run(
        [sys.executable, str(HERE), *argv],
        input=stdin, capture_output=True, text=True, timeout=300)


def write(tmp: Path, name: str, text: str) -> Path:
    path = tmp / name
    path.write_text(text, encoding="utf-8")
    return path


class TestConvert(unittest.TestCase):
    def test_convert_denkard(self):
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "denkard.txt", DENKARD)
            proc = run_cli("convert", str(inp))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.strip())
            self.assertNotIn("mazdēsnān", proc.stdout)
            self.assertNotIn("šnāyišn", proc.stdout)

    def test_convert_page35_line1(self):
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "p35.txt", PAGE35)
            proc = run_cli("convert", str(inp))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.strip())
            self.assertNotIn("hakarc", proc.stdout)

    def test_convert_svg(self):
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "p35.txt", PAGE35)
            proc = run_cli("convert", str(inp), "--format", "svg")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.lstrip().startswith("<svg"))

    def test_convert_signs(self):
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "p35.txt", PAGE35)
            proc = run_cli("convert", str(inp), "--target", "signs")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("KAPH", proc.stdout)
            self.assertIn("TOOTH", proc.stdout)

    def test_convert_stdin_and_out_file(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "out.txt"
            proc = run_cli("convert", "-", "-o", str(out), stdin=PAGE35)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out.read_text(encoding="utf-8").strip())
            self.assertEqual(proc.stdout, "")


class TestReverse(unittest.TestCase):
    def test_reverse_from_signs_roundtrip(self):
        """convert --target signs -> reverse --from-signs: the first
        word (hakarc) must offer 'hkrc' among its readings, and
        certain must always be false."""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp = write(tmp, "p35.txt", PAGE35)
            signs = run_cli("convert", str(inp), "--target", "signs")
            self.assertEqual(signs.returncode, 0, signs.stderr)
            signs_file = write(tmp, "signs.txt", signs.stdout)
            proc = run_cli("reverse", "--from-signs", str(signs_file))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            records = [json.loads(line) for line in
                       proc.stdout.splitlines() if line.strip()]
            self.assertTrue(records)
            self.assertIn("hkrc", records[0]["candidates"])
            for rec in records:
                self.assertIs(rec["certain"], False)

    def test_reverse_mehraban_input(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp = write(tmp, "p35.txt", PAGE35)
            mehraban = run_cli("convert", str(inp))
            self.assertEqual(mehraban.returncode, 0, mehraban.stderr)
            mb_file = write(tmp, "mb.txt", mehraban.stdout)
            proc = run_cli("reverse", str(mb_file))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            records = [json.loads(line) for line in
                       proc.stdout.splitlines() if line.strip()]
            self.assertTrue(records)
            self.assertTrue(all(rec["certain"] is False
                                for rec in records))

    def test_reverse_ranking_strategy_flag(self):
        """--ranking-strategy experimental-v2 passes through to
        Module B (default stays baseline): both runs exit 0 with
        valid JSONL and certain always false."""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp = write(tmp, "p35.txt", PAGE35)
            mehraban = run_cli("convert", str(inp))
            self.assertEqual(mehraban.returncode, 0, mehraban.stderr)
            mb_file = write(tmp, "mb.txt", mehraban.stdout)
            for flag in ([], ["--ranking-strategy", "experimental-v2"]):
                proc = run_cli("reverse", *flag, str(mb_file))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                records = [json.loads(line) for line in
                           proc.stdout.splitlines() if line.strip()]
                self.assertTrue(records)
                self.assertTrue(all(rec["certain"] is False
                                    for rec in records))

    def test_reverse_ranking_strategy_rejects_unknown(self):
        """An unknown --ranking-strategy value is rejected (argparse
        choices), not silently ignored."""
        proc = run_cli("reverse", "--ranking-strategy", "bogus", "-",
                       stdin="x")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("invalid choice", proc.stderr)


class TestNormalize(unittest.TestCase):
    def test_normalize_lexicon_words(self):
        """ud -> ʾwd and dād -> dʾd come from the lexicon (P0-3)."""
        proc = run_cli("normalize", "-", "--no-model",
                       stdin="ud dād kār")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        records = [json.loads(line) for line in
                   proc.stdout.splitlines() if line.strip()]
        by_input = {r["input"]: r for r in records}
        self.assertEqual(by_input["ud"]["output_spelling"], "ʾwd")
        self.assertEqual(by_input["ud"]["source"], "lexicon")
        self.assertEqual(by_input["dād"]["output_spelling"], "dʾd")
        self.assertEqual(by_input["dād"]["source"], "lexicon")
        self.assertEqual(by_input["kār"]["source"], "heuristic")

    def test_normalize_file_input(self):
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "in.txt", "ud dād")
            proc = run_cli("normalize", str(inp), "--no-model")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("ʾwd", proc.stdout)


class TestOcr(unittest.TestCase):
    def test_ocr_is_no_go(self):
        """Module C has no working OCR: exit code must be non-zero and
        the verdict must say NO-GO (never a fake transcription)."""
        proc = run_cli("ocr")
        self.assertNotEqual(proc.returncode, 0)
        combined = proc.stdout + proc.stderr
        self.assertIn("NO-GO", combined)
        self.assertIn("3.3%", proc.stdout)  # best real-print accuracy

    def test_ocr_with_image_path(self):
        with tempfile.TemporaryDirectory() as td:
            img = write(Path(td), "page.png", "not a real image")
            proc = run_cli("ocr", str(img))
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("NO-GO", proc.stdout + proc.stderr)


class TestPipeline(unittest.TestCase):
    def test_pipeline_page35_with_source(self):
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "p35.txt", PAGE35)
            proc = run_cli("pipeline", str(inp),
                           "--source", "textbook-p35", "--no-model")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.strip())
            self.assertNotIn("hakarc", proc.stdout)

    def test_pipeline_denkard_report(self):
        """--report prints a provenance record (JSON) to stderr with
        one entry per stage, all exit code 0."""
        with tempfile.TemporaryDirectory() as td:
            inp = write(Path(td), "denkard.txt", DENKARD)
            proc = run_cli("pipeline", str(inp), "--no-model", "--report")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.strip())
            prov = json.loads(proc.stderr)
            stages = {s["stage"]: s["exit_code"] for s in prov["stages"]}
            self.assertIn("normalize (Module D)", stages)
            self.assertIn("convert (Module A)", stages)
            self.assertTrue(all(code == 0 for code in stages.values()))
            self.assertEqual(prov["pipeline"],
                             "normalize -> convert")
            # Per-word Module D provenance is carried through.
            self.assertTrue(prov["normalize"])
            self.assertEqual(prov["normalize"][0]["input"], "(pad")

    def test_pipeline_provenance_file(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp = write(tmp, "p35.txt", PAGE35)
            prov_file = tmp / "prov.json"
            proc = run_cli("pipeline", str(inp), "--source", "textbook-p35",
                           "--no-model", "--provenance", str(prov_file))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            prov = json.loads(prov_file.read_text(encoding="utf-8"))
            stage_names = [s["stage"] for s in prov["stages"]]
            self.assertIn("source-exceptions (textbook-p35)", stage_names)
            self.assertEqual(prov["source"], "textbook-p35")

    def test_pipeline_stdin(self):
        proc = run_cli("pipeline", "-", "--no-model", stdin=PAGE35)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.strip())


class TestCliItself(unittest.TestCase):
    def test_version(self):
        proc = run_cli("--version")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("0.1.0", proc.stdout)

    def test_no_args_exits_nonzero(self):
        proc = run_cli()
        self.assertNotEqual(proc.returncode, 0)

    def test_launcher_script(self):
        proc = subprocess.run([str(LAUNCHER), "--version"],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("0.1.0", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
