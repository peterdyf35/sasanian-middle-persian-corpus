#!/usr/bin/env python3
"""P0-4 tests: source-dependent spelling exceptions (textbook-p35).

Run: python3 -m unittest test_source_exceptions -v
(or: python3 source_exceptions.py --test)

Heuristic outputs below are MEASURED, not assumed — captured from the
v3 converter itself on 2026-12-03 (``kār kart``):

  auto mode,     --target signs: KAPH+WAW-NUN-AYIN-RESH
                                KAPH+WAW-NUN-AYIN-RESH+TAW
                                (vowels dropped; r -> WAW-NUN-AYIN-RESH)
  translit mode, --target signs: KAPH?WAW-NUN-AYIN-RESH
                                KAPH?WAW-NUN-AYIN-RESH+TAW
                                (ā/a -> '?' gap; r -> WAW-NUN-AYIN-RESH)

Note on the sign name: the architecture text writes KAPH+ALEPH+LAMEDH
for ``kʾl``, but the converter's mapping.json names the ʾ sign
``aleph-heth``, so the converter actually emits
KAPH+ALEPH-HETH+LAMEDH. The tests assert the MEASURED name; the written
string ``kʾl`` is identical either way.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
STAGE = HERE / "source_exceptions.py"
REGISTRY = HERE / "source_exceptions.json"

SOURCE_ID = "textbook-p35"
SOURCE_REF = ("Middle Persian teaching book, p. 35, header «جمله» "
              "(pre-MacKenzie transliteration system; title/author "
              "unknown — do not attribute)")

# Measured heuristic output of the v3 converter for "kār kart"
# (2026-12-03; see module docstring). The general rule r -> waw stands.
HEURISTIC_AUTO_SIGNS = ("KAPH+WAW-NUN-AYIN-RESH "
                        "KAPH+WAW-NUN-AYIN-RESH+TAW")
HEURISTIC_TRANSLIT_SIGNS = ("KAPH?WAW-NUN-AYIN-RESH "
                            "KAPH?WAW-NUN-AYIN-RESH+TAW")
# Measured converter output for the attested written forms "kʾl klt"
# in translit mode, --target signs.
WRITTEN_TRANSLIT_SIGNS = "KAPH+ALEPH-HETH+LAMEDH KAPH+LAMEDH+TAW"


def run(cmd, input_text=None):
    return subprocess.run([str(c) for c in cmd],
                          input=(input_text.encode("utf-8")
                                 if input_text is not None else None),
                          capture_output=True)


def run_stage(args, input_text):
    return run([sys.executable, STAGE, *args, "-"], input_text)


def run_converter(mode, target, input_text):
    return run([sys.executable, CONVERTER, "-", "--mode", mode,
                "--target", target], input_text)


class TestSourceExceptions(unittest.TestCase):
    def test_registry_format_and_attestation(self):
        """Registry: source id/ref exact; entries carry page/sentence/layer."""
        reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
        self.assertEqual(reg["source_id"], SOURCE_ID)
        self.assertEqual(reg["source_ref"], SOURCE_REF)
        by_reading = {e["reading"]: e for e in reg["entries"]}
        kar = by_reading["kār"]
        self.assertEqual(kar["written"], "kʾl")
        self.assertEqual(kar["attestation"],
                         {"page": 35, "sentence": 1, "layer": "الف"})
        kart = by_reading["kart"]
        self.assertEqual(kart["written"], "klt")
        self.assertEqual(kart["attestation"],
                         {"page": 35, "sentence": "1–5", "layer": "الف"})

    def test_no_source_input_unchanged(self):
        """No --source: the stage passes the input through untouched."""
        proc = run_stage([], "kār kart\n")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8"), "kār kart\n")
        proc = run_stage([], "hakarč hēč kār ī nēvak nē kart\n")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8"),
                         "hakarč hēč kār ī nēvak nē kart\n")

    def test_heuristic_unchanged_without_source(self):
        """Without the stage, the converter's heuristic for kār/kart is
        the measured output (r -> waw; vowels dropped / '?' in translit)."""
        proc = run_converter("auto", "signs", "kār kart")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8").strip(),
                         HEURISTIC_AUTO_SIGNS)
        proc = run_converter("translit", "signs", "kār kart")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8").strip(),
                         HEURISTIC_TRANSLIT_SIGNS)

    def test_with_source_rewrites_text(self):
        """--source textbook-p35: kār -> kʾl, kart -> klt; the rest stays."""
        proc = run_stage(["--source", SOURCE_ID],
                         "hakarč hēč kār ī nēvak nē kart")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8"),
                         "hakarč hēč kʾl ī nēvak nē klt")

    def test_with_source_signs_end_to_end(self):
        """Stage output through the converter (translit, signs) gives the
        attested written signs: KAPH+ALEPH-HETH+LAMEDH and KAPH+LAMEDH+TAW."""
        stage = run_stage(["--source", SOURCE_ID], "kār kart")
        self.assertEqual(stage.returncode, 0, stage.stderr.decode())
        self.assertEqual(stage.stdout.decode("utf-8"), "kʾl klt")
        conv = run_converter("translit", "signs",
                             stage.stdout.decode("utf-8"))
        self.assertEqual(conv.returncode, 0, conv.stderr.decode())
        self.assertEqual(conv.stdout.decode("utf-8").strip(),
                         WRITTEN_TRANSLIT_SIGNS)

    def test_report_carries_both_forms_and_source(self):
        """--report: each mapping has word, reading, written, source,
        source_ref — reading and written form kept separate."""
        proc = run_stage(["--source", SOURCE_ID, "--report"], "kār kart")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        report = json.loads(proc.stderr.decode("utf-8"))
        self.assertEqual(report, [
            {"word": "kār", "reading": "kār", "written": "kʾl",
             "source": SOURCE_ID, "source_ref": SOURCE_REF},
            {"word": "kart", "reading": "kart", "written": "klt",
             "source": SOURCE_ID, "source_ref": SOURCE_REF},
        ])

    def test_unknown_source_exits_2(self):
        """Unknown --source id is an error (exit code 2), not a fallback."""
        proc = run_stage(["--source", "madan-1911"], "kār kart")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown source", proc.stderr.decode())
        sys.path.insert(0, str(HERE))
        from source_exceptions import (UnknownSourceError,
                                       apply_source_exceptions)
        with self.assertRaises(UnknownSourceError):
            apply_source_exceptions("kār kart", "madan-1911")

    def test_importable_function(self):
        """apply_source_exceptions: same rewrite + report, importable."""
        sys.path.insert(0, str(HERE))
        from source_exceptions import apply_source_exceptions
        text, report = apply_source_exceptions(
            "kār, kart.", SOURCE_ID)
        self.assertEqual(text, "kʾl, klt.")
        self.assertEqual([r["reading"] for r in report], ["kār", "kart"])
        self.assertEqual([r["written"] for r in report], ["kʾl", "klt"])
        self.assertTrue(all(r["source"] == SOURCE_ID
                            and r["source_ref"] == SOURCE_REF
                            for r in report))

    def test_unregistered_words_pass_through(self):
        """Words not in the registry are left alone (no general rule)."""
        sys.path.insert(0, str(HERE))
        from source_exceptions import apply_source_exceptions
        text, report = apply_source_exceptions(
            "nēvak garān šahrestān", SOURCE_ID)
        self.assertEqual(text, "nēvak garān šahrestān")
        self.assertEqual(report, [])


if __name__ == "__main__":
    unittest.main()
