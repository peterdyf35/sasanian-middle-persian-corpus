#!/usr/bin/env python3
"""Toolkit tests — Modules B, D, C (ARCHITECTURE.md).

Run: ~/workspace/venvs/v3test/bin/python test_toolkit.py
(or: python3 -m unittest test_toolkit -v)

Every test exercises the real components by subprocess where the
architecture says so (converter v3, predict_v3.py E2, converter auto
mode); nothing is re-implemented for the tests. The 90-word seq2seq
test set is never used here.

  B: Dēnkard VI opening round-trip (consonantal skeleton among the
     candidates); page-35 line 1 exact-spelling round-trip; TOOTH
     alone -> [d, g, y, δ], no single answer; CLI JSONL shape;
     --source with the exceptions file missing (graceful) and with a
     fixture file (source readings appear).
  D: ud -> ʾwd (lexicon, sourced); dād -> dʾd; kē via the huzwaresh
     lexicon; full Dēnkard sentence run with provenance per word;
     heuristic fallback (uncertain: true) via --no-model and via a
     broken model interpreter.
  C: status.py prints NO-GO + the AUDIT.md §5 numbers and contains no
     OCR code; CONTRACT.md carries the same numbers.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
MODULE_B = HERE / "module_b_reverse.py"
MODULE_D = HERE / "module_d_normalize.py"
STATUS = HERE / "module_c_ocr" / "status.py"
CONTRACT = HERE / "module_c_ocr" / "CONTRACT.md"

sys.path.insert(0, str(HERE))
import module_b_reverse as mod_b
import module_d_normalize as mod_d

# --- CI skip probe (no venv on a GitHub runner) ---------------------------
# The ML tests need torch in the mp-lm venv; without it predict_v3.py
# cannot run and test_model_output_present would fail the run instead of
# skipping. Only skip logic — no test logic changed. One quick subprocess
# probe, once, at import time.
def _ml_available():
    """True when predict_v3.py can actually run: E2 checkpoint present and
    the ML interpreter (mod_d.MP_LM_PY, else this interpreter) imports
    torch."""
    if not mod_d.ML_CHECKPOINT.is_file():
        return False
    interp = mod_d.MP_LM_PY if mod_d.MP_LM_PY.is_file() else Path(sys.executable)
    proc = subprocess.run([str(interp), "-c", "import torch"],
                          capture_output=True)
    return proc.returncode == 0


_HAVE_ML = _ml_available()

DENKARD = ("(pad nām ī yazd) šnāyišn ī dādār ohrmazd, frāz āfrīgānīh "
           "ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād.")
PAGE35_LINE1 = "hklc ʾyc kʾl Y nywk Lʾ klt"  # translit, exact spelling
VOWELS = set("aāeēiīoōuū")


def skeleton(word: str) -> str:
    return "".join(c for c in word
                   if c not in VOWELS and c not in "-\u2011")


def is_subseq(needle: str, haystack: str) -> bool:
    it = iter(haystack)
    return all(ch in it for ch in needle)


def run(cmd, input_text=None, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([str(c) for c in cmd],
                          input=(input_text.encode("utf-8")
                                 if input_text is not None else None),
                          capture_output=True, env=e)


def forward(text: str, mode: str) -> str:
    proc = run([sys.executable, CONVERTER, "-", "--mode", mode],
               input_text=text)
    assert proc.returncode == 0, proc.stderr.decode()
    return proc.stdout.decode("utf-8")


class TestModuleB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rev = mod_b.Reverser()

    def test_denkard_roundtrip(self):
        """B: forward auto -> reverse: each original word's consonantal
        skeleton appears among the candidates (as a subsequence: mater
        vowels may sit inside a candidate)."""
        mehraban = forward(DENKARD, "auto")
        self.assertEqual(len(mehraban.split()), len(DENKARD.split()))
        for orig, mtoken in zip(DENKARD.split(), mehraban.split()):
            word = orig.strip("()[]<>,.;:!?\"'’‘«»“”…")
            if not word:
                continue
            core = mod_b.strip_edges(mtoken)
            cands, _trunc, _prov = self.rev.reverse_word(core)
            skel = skeleton(word)
            if not skel:
                self.assertIn(word, cands, f"mater word {word!r}: {cands}")
            else:
                self.assertTrue(
                    any(is_subseq(skel, c) for c in cands),
                    f"skeleton {skel!r} of {word!r} not in {cands}")

    def test_page35_exact_roundtrip(self):
        """B: forward translit -> reverse: the exact print spellings
        appear among the candidates."""
        mehraban = forward(PAGE35_LINE1, "translit")
        self.assertEqual(len(mehraban.split()), 7)
        for spelling, mtoken in zip(PAGE35_LINE1.split(),
                                    mehraban.split()):
            cands, _trunc, _prov = self.rev.reverse_word(
                mod_b.strip_edges(mtoken))
            lowered = [c.lower() for c in cands]
            self.assertIn(spelling.lower(), lowered,
                          f"exact spelling {spelling!r} not in {cands}")

    def test_tooth_alone(self):
        """B: TOOTH alone -> all four candidates [d, g, y, δ], no single
        answer (certain is always false)."""
        cands, _trunc, prov = self.rev.reverse_word("TOOTH",
                                                    from_signs=True)
        self.assertEqual(cands[:4], ["d", "g", "y", "δ"])
        self.assertIn("ī", cands)  # huzwaresh Y -> ī (and mater ī)
        kinds = [p.get("kind") for p in prov if "candidate" in p]
        self.assertIn("huzwaresh-lexicon", kinds)

    def test_reverse_cli_jsonl_shape(self):
        """B: CLI emits one JSONL record per word with the fixed fields;
        certain is always false."""
        mehraban = forward(PAGE35_LINE1, "translit")
        proc = run([sys.executable, MODULE_B, "-"], input_text=mehraban)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        recs = [json.loads(l) for l in
                proc.stdout.decode("utf-8").splitlines() if l.strip()]
        self.assertEqual(len(recs), 7)
        for rec in recs:
            self.assertEqual(set(rec), {"input", "candidates", "certain",
                                        "truncated", "provenance"})
            self.assertIs(rec["certain"], False)
            self.assertIsInstance(rec["truncated"], bool)
            self.assertTrue(rec["candidates"])
            self.assertTrue(rec["provenance"])

    def test_source_missing_file_is_graceful(self):
        """B: unified/source_exceptions.json is built in parallel and
        may not exist yet; --source must skip source readings, not crash."""
        proc = run([sys.executable, MODULE_B, "-", "--source",
                    "textbook-p35"], input_text="klt")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())

    def test_source_exception_fixture(self):
        """B: with a registry file, written klt -> reading kart with
        source-exception provenance."""
        registry = {"source_id": "textbook-p35",
                    "source_ref": "Middle Persian teaching book, p. 35",
                    "entries": [
                        {"reading": "kār", "written": "kʾl",
                         "attestation": {"page": 35, "sentence": 1,
                                         "layer": "الف"}},
                        {"reading": "kart", "written": "klt",
                         "attestation": {"page": 35, "sentence": 1,
                                         "layer": "الف"}}]}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "source_exceptions.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            proc = run([sys.executable, MODULE_B, "--from-signs", "-",
                        "--source", "textbook-p35", "--exceptions-file",
                        str(path)],
                       input_text="KAPH+LAMEDH+TAW")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        rec = json.loads(proc.stdout.decode("utf-8").splitlines()[0])
        self.assertIn("kart", rec["candidates"])
        kinds = [p.get("kind") for p in rec["provenance"]
                 if p.get("candidate") == "kart"]
        self.assertEqual(kinds, ["source-exception textbook-p35"])

    def test_unknown_source_id_exits_2(self):
        """B: an existing registry without the requested id exits 2."""
        registry = {"source_id": "other-source", "source_ref": "x",
                    "entries": []}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "source_exceptions.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            proc = run([sys.executable, MODULE_B, "-", "--source",
                        "textbook-p35", "--exceptions-file", str(path)],
                       input_text="klt")
        self.assertEqual(proc.returncode, 2)


class TestModuleD(unittest.TestCase):
    def test_ud_lexicon(self):
        """D: ud -> ʾwd via the converter lexicon, with its source."""
        recs = list(mod_d.Normalizer(allow_model=False)
                    .normalize_text("ud"))
        self.assertEqual(len(recs), 1)
        rec = recs[0]
        self.assertEqual(rec["output_spelling"], "ʾwd")
        self.assertEqual(rec["source"], "lexicon")
        self.assertIs(rec["uncertain"], False)
        self.assertEqual(rec["confidence"], 1.0)
        self.assertIn("KOSH/MPCD", rec["provenance"]["source_ref"])
        self.assertIn("ud", rec["provenance"]["source_ref"])

    def test_dad_lexicon(self):
        """D: dād -> dʾd via the lexicon."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("dād"))[0]
        self.assertEqual(rec["output_spelling"], "dʾd")
        self.assertEqual(rec["source"], "lexicon")
        self.assertIs(rec["uncertain"], False)

    def test_ke_huzwaresh_lexicon(self):
        """D: kē -> ky via the huzwaresh lexicon (not the converter's)."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("kē"))[0]
        self.assertEqual(rec["output_spelling"], "ky")
        self.assertEqual(rec["source"], "lexicon")
        self.assertIn("huzwaresh", rec["provenance"]["source_ref"])
        self.assertIn("MNW", rec["provenance"]["source_ref"])

    def test_denkard_full_run(self):
        """D: the whole Dēnkard sentence gets a provenance record per
        word; the lexicon words are lexicon-sourced."""
        norm = mod_d.Normalizer(allow_model=True)
        recs = list(norm.normalize_text(DENKARD))
        self.assertEqual(len(recs), 17)
        by_input = {}
        for rec in recs:
            self.assertEqual(set(rec), {"input", "output_spelling",
                                        "source", "confidence", "uncertain",
                                        "provenance"})
            self.assertIn(rec["source"], ("lexicon", "model", "heuristic"))
            self.assertTrue(rec["provenance"]["rule_or_entry"])
            self.assertTrue(rec["provenance"]["source_ref"])
            self.assertTrue(rec["output_spelling"])
            by_input.setdefault(rec["input"], rec)
        for w in ("(pad", "ud", "dād."):
            self.assertEqual(by_input[w]["source"], "lexicon", w)
        self.assertEqual(by_input["(pad"]["output_spelling"], "pd")
        self.assertEqual(by_input["ud"]["output_spelling"], "ʾwd")
        self.assertEqual(by_input["dād."]["output_spelling"], "dʾd")

    @unittest.skipUnless(_HAVE_ML, "ML venv (torch) not available")
    def test_model_output_present(self):
        """D: dādār goes through the E2 model (beam dʾdʾr) and is
        flagged uncertain (no logprob from predict_v3.py)."""
        rec = list(mod_d.Normalizer(allow_model=True)
                   .normalize_text("dādār"))[0]
        self.assertEqual(rec["source"], "model")
        self.assertEqual(rec["output_spelling"], "dʾdʾr")
        self.assertIs(rec["uncertain"], True)
        self.assertIsNone(rec["confidence"])

    def test_heuristic_fallback_no_model(self):
        """D: with the model off, kār falls back to the heuristic and
        is flagged uncertain."""
        rec = list(mod_d.Normalizer(allow_model=False)
                   .normalize_text("kār"))[0]
        self.assertEqual(rec["source"], "heuristic")
        self.assertIs(rec["uncertain"], True)
        self.assertEqual(rec["output_spelling"], "kw")

    def test_heuristic_fallback_model_failure(self):
        """D: a broken model interpreter warns and falls back to the
        heuristic instead of crashing."""
        proc = run([sys.executable, MODULE_D, "-"], input_text="kār",
                   env={"UNIFIED_MP_LM_PY": "/nonexistent/python"})
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        rec = json.loads(proc.stdout.decode("utf-8").splitlines()[0])
        self.assertEqual(rec["source"], "heuristic")
        self.assertIs(rec["uncertain"], True)
        self.assertIn("model call failed", proc.stderr.decode())


class TestModuleC(unittest.TestCase):
    def test_status_prints_no_go(self):
        """C: status.py prints NO-GO and the AUDIT.md §5 numbers."""
        proc = run([sys.executable, STATUS])
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        out = proc.stdout.decode("utf-8")
        self.assertIn("NO-GO", out)
        self.assertIn("3.3%", out)
        self.assertIn("50%", out)
        self.assertIn("U-bowl", out)
        self.assertIn("57.8%", out)

    def test_status_has_no_ocr_code(self):
        """C: status.py must not contain OCR code pretending to work."""
        src = STATUS.read_text(encoding="utf-8")
        for banned in ("import torch", "import cv2", "from PIL",
                       "crnn", "CTC", "predict_crnn"):
            self.assertNotIn(banned, src)

    def test_contract_numbers(self):
        """C: CONTRACT.md carries the §5 numbers, the gate, and the
        unblockers in order."""
        text = CONTRACT.read_text(encoding="utf-8")
        for needle in ("3.3%", "1.7%", "2.3%", "0.0%", "1.2%", "~50%",
                       "79.6%", "51.2%", "U-bowl", "Ham-dibrih",
                       "Labelled real-print words"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
