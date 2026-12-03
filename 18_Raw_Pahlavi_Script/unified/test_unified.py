#!/usr/bin/env python3
"""Unified converter tests (run: python3 -m unittest test_unified -v).

Every test exercises the real components by subprocess — the v3 converter,
the SVG renderer (v3test venv), the cross-check, the PahGen validator and
the ML predictor — never a re-implementation of them.

  (a) Dēnkard VI opening sentence, end to end, against the converter's
      own pinned output (codepoints, never typed Arabic by hand).
  (b) Page-35 line 1 as SVG: exactly 2 dots under sadhe, no <text>.
  (c) Cross-check runs and builds its report.
  (d) signs_to_mehraban for TOOTH and WAW-NUN-AYIN-RESH.
  (e) č is a RECORDED gap: output contains '?' (ASCII U+003F) and
      --strict exits 1. The alias is NOT fixed here — it awaits the user.
  (f) PahGen validation: 50 sentences, 45 clean (90.0%), 8 gaps, all č.
  (g) --ml smoke test on one transcription word (skipped if the E2
      checkpoint is missing).
  (h) --tokenize returns integer token IDs.
"""

import os
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = BASE.parent
CONVERTER = BASE / "converter" / "translit_to_book_pahlavi.py"
UNIFIED = HERE / "unified_convert.py"
CROSSCHECK = HERE / "crosscheck_vyshantha.py"
VALIDATE = HERE / "validate_pahgen.py"
ML_CHECKPOINT = BASE / "ml-spelling" / "seq2seq_v3_e2_copy_checkpoint.pt"
TOKENIZER_MODEL = REPO / "19_Tokenizer_Prototype" / "mp-bpe-4000.model"

# --- CI skip probes (no venv on a GitHub runner) -------------------------
# A runner has no ~/workspace/venvs: no uharfbuzz (SVG), no torch (ML),
# no sentencepiece (tokenizer). Tests that need them skip cleanly instead
# of failing the run. Only skip logic lives here — no test logic changed.
# The probes run one quick subprocess each, once, at import time.
sys.path.insert(0, str(HERE))
import unified_convert as _uc  # noqa: E402  (stdlib-only; V3TEST_PY/MP_LM_PY)


def _interp_imports(interp, *modules):
    """True when interpreter `interp` can import every named module."""
    proc = subprocess.run([str(interp), "-c", "import " + ", ".join(modules)],
                          capture_output=True)
    return proc.returncode == 0


def _ml_interpreter():
    """Interpreter that would run predict_v3.py / sentencepiece: MP_LM_PY
    when it exists, else this interpreter."""
    return _uc.MP_LM_PY if _uc.MP_LM_PY.is_file() else Path(sys.executable)


_HAVE_SVG = (_uc.V3TEST_PY.is_file()
             and _interp_imports(_uc.V3TEST_PY, "uharfbuzz", "fontTools"))
_HAVE_ML = (ML_CHECKPOINT.is_file()
            and _interp_imports(_ml_interpreter(), "torch"))
_HAVE_TOKENIZER = (TOKENIZER_MODEL.is_file()
                   and _interp_imports(_ml_interpreter(), "sentencepiece"))

DENKARD = ("(pad nām ī yazd) šnāyišn ī dādār ohrmazd, frāz āfrīgānīh "
           "ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād.")
# Pinned converter output (auto mode), as codepoints — captured from the
# v3 converter itself (105/105 checks passing) on 2026-12-03.
DENKARD_CPS = [
    0x28, 0x67e, 0x639, 0x20, 0x631, 0x645, 0x20, 0x639, 0x20, 0x639,
    0x636, 0x639, 0x29, 0x20, 0x633, 0x639, 0x639, 0x631, 0x639, 0x633,
    0x639, 0x639, 0x631, 0x20, 0x639, 0x20, 0x639, 0x639, 0x631, 0x20,
    0x627, 0x631, 0x645, 0x631, 0x631, 0x645, 0x636, 0x639, 0x3a, 0x20,
    0x67e, 0x631, 0x636, 0x20, 0x627, 0x67e, 0x631, 0x639, 0x631, 0x645,
    0x631, 0x20, 0x639, 0x20, 0x639, 0x631, 0x20, 0x639, 0x20, 0x645,
    0x636, 0x639, 0x62b, 0x631, 0x631, 0x639, 0x636, 0x20, 0x627, 0x631,
    0x639, 0x20, 0x67e, 0x631, 0x639, 0x62a, 0x6a9, 0x633, 0x639, 0x639,
    0x631, 0x20, 0x639, 0x627, 0x639, 0x3a,
]
PAGE35_LINE1 = "hklc ʾyc kʾl Y nywk Lʾ klt"  # translit, exact spelling


def run(cmd, input_text=None, cwd=None):
    return subprocess.run([str(c) for c in cmd],
                          input=(input_text.encode("utf-8")
                                 if input_text is not None else None),
                          capture_output=True, cwd=cwd)


class TestUnified(unittest.TestCase):
    def test_denkard_end_to_end(self):
        """(a) Dēnkard VI opening through the unified CLI == pinned output."""
        proc = run([sys.executable, UNIFIED, "-", "--mode", "auto"],
                   input_text=DENKARD)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        out = proc.stdout.decode("utf-8")
        expected = "".join(chr(c) for c in DENKARD_CPS)
        self.assertEqual(out, expected)
        self.assertNotIn("?", out)
        self.assertNotRegex(out, r"[A-Za-z]")  # no Latin survives

    def test_denkard_matches_converter_directly(self):
        """(a) Unified output is byte-identical to the converter alone."""
        uni = run([sys.executable, UNIFIED, "-", "--mode", "auto"],
                  input_text=DENKARD)
        direct = run([sys.executable, CONVERTER, "-", "--mode", "auto"],
                     input_text=DENKARD)
        self.assertEqual(uni.stdout, direct.stdout)

    @unittest.skipUnless(_HAVE_SVG,
                          "v3test venv (uharfbuzz) not available")
    def test_page35_svg_two_dots(self):
        """(b) Page-35 line 1 as SVG: 21 paths, exactly 2 dots, no <text>."""
        proc = run([sys.executable, UNIFIED, "-", "--mode", "translit",
                    "--format", "svg"], input_text=PAGE35_LINE1)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        root = ET.fromstring(proc.stdout.decode("utf-8"))
        ns = {"s": "http://www.w3.org/2000/svg"}
        paths = root.findall(".//s:path", ns)
        ellipses = root.findall(".//s:ellipse", ns)
        texts = root.findall(".//s:text", ns)
        self.assertEqual(len(paths), 21, "glyph paths")
        self.assertEqual(len(ellipses), 2, "one dot per sadhe (hakarč, hēč)")
        self.assertEqual(len(texts), 0, "font-independent: no <text>")

    def test_crosscheck_builds_report(self):
        """(c) Cross-check runs and its report records the discrepancies."""
        report = HERE / "crosscheck-report.md"
        if report.exists():
            report.unlink()
        proc = run([sys.executable, CROSSCHECK])
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertTrue(report.is_file())
        text = report.read_text(encoding="utf-8")
        self.assertIn("DALETH", text)
        self.assertIn("TOOTH", text)
        self.assertIn("Match: **10** · Mismatch: **1**", text)
        self.assertIn("newline", text)  # the `f` bug

    def test_signs_to_mehraban(self):
        """(d) Sign names -> Mehraban codepoints via the inverted mapping."""
        sys.path.insert(0, str(HERE))
        from unified_convert import signs_to_mehraban
        self.assertEqual(signs_to_mehraban("TOOTH"), "\u0639")
        self.assertEqual(signs_to_mehraban("WAW-NUN-AYIN-RESH"), "\u0631")
        self.assertEqual(signs_to_mehraban("TOOTH WAW-NUN-AYIN-RESH"),
                         "\u0639 \u0631")
        self.assertEqual(signs_to_mehraban("TOOTH+WAW-NUN-AYIN-RESH"),
                         "\u0639\u0631")
        unknown: list = []
        self.assertEqual(signs_to_mehraban("LIGATURE-X2", unknown), "?")
        self.assertEqual(unknown, ["LIGATURE-X2"])

    def test_signs_flag_end_to_end(self):
        """(d) --from-signs through the CLI."""
        proc = run([sys.executable, UNIFIED, "--from-signs", "-"],
                   input_text="TOOTH WAW-NUN-AYIN-RESH")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8"), "\u0639 \u0631")

    def test_c_gap_is_recorded_not_fixed(self):
        """(e) č -> '?' (ASCII U+003F); --strict exits 1. Gap, not a fix."""
        proc = run([sys.executable, UNIFIED, "-", "--mode", "translit"],
                   input_text="č")
        self.assertEqual(proc.returncode, 0)
        out = proc.stdout.decode("utf-8")
        self.assertEqual(out, "?")
        self.assertEqual([hex(ord(c)) for c in out if c == "?"], ["0x3f"])
        strict = run([sys.executable, UNIFIED, "-", "--mode", "translit",
                      "--strict"], input_text="č")
        self.assertEqual(strict.returncode, 1)

    def test_validate_pahgen_stats(self):
        """(f) PahGen: 50 sentences, 45 clean, 8 gaps, all č."""
        proc = run([sys.executable, VALIDATE])
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        out = proc.stdout.decode("utf-8")
        self.assertIn("45/50 clean (90.0%)", out)
        self.assertIn("8 gap(s) total", out)
        self.assertIn("'č': 8", out)

    @unittest.skipUnless(_HAVE_ML, "ML venv (torch) not available")
    def test_ml_smoke(self):
        """(g) --ml rewrites one transcription word and still converts."""
        if not ML_CHECKPOINT.is_file():
            self.skipTest("E2 checkpoint missing")
        proc = run([sys.executable, UNIFIED, "-", "--mode", "auto", "--ml"],
                   input_text="kār")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        out = proc.stdout.decode("utf-8")
        self.assertNotIn("?", out)
        self.assertNotRegex(out, r"[A-Za-z]")

    @unittest.skipUnless(_HAVE_TOKENIZER,
                          "sentencepiece (ML venv) not available")
    def test_tokenize(self):
        """(h) --tokenize prints integer token IDs."""
        if not TOKENIZER_MODEL.is_file():
            self.skipTest("tokenizer model missing")
        proc = run([sys.executable, UNIFIED, "-", "--tokenize"],
                   input_text="drwd")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        ids = proc.stdout.decode("utf-8").strip().split()
        self.assertTrue(ids, "no token IDs printed")
        self.assertTrue(all(i.lstrip("-").isdigit() for i in ids), ids)
        self.assertEqual(ids, ["103", "3956", "3945"])

    def test_env_overrides_interpreter_paths(self):
        """(i) UNIFIED_V3TEST_PY / UNIFIED_MP_LM_PY override the venv paths.

        Review of commit 0245261 (2026-12-03): hardcoded
        ~/workspace/venvs paths blocked running anywhere else.
        """
        env = dict(os.environ)
        env["UNIFIED_V3TEST_PY"] = "/tmp/fake-v3test/bin/python"
        env["UNIFIED_MP_LM_PY"] = "/tmp/fake-mp-lm/bin/python"
        proc = subprocess.run(
            [sys.executable, "-c",
             "import unified_convert as u; "
             "print(u.V3TEST_PY); print(u.MP_LM_PY)"],
            capture_output=True, cwd=str(HERE), env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-v3test/bin/python",
                                 "/tmp/fake-mp-lm/bin/python"])

    def test_venv_home_derives_interpreter_paths(self):
        """(ii) UNIFIED_VENV_HOME derives V3TEST_PY / MP_LM_PY from its root.

        The individual overrides (test i) still win when set; here they are
        unset so the derivation from the venv root is what is exercised.
        """
        env = dict(os.environ)
        env["UNIFIED_VENV_HOME"] = "/tmp/fake-venvs"
        env.pop("UNIFIED_V3TEST_PY", None)
        env.pop("UNIFIED_MP_LM_PY", None)
        proc = subprocess.run(
            [sys.executable, "-c",
             "import unified_convert as u; "
             "print(u.VENV_HOME); print(u.V3TEST_PY); print(u.MP_LM_PY)"],
            capture_output=True, cwd=str(HERE), env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-venvs",
                                 "/tmp/fake-venvs/v3test/bin/python",
                                 "/tmp/fake-venvs/mp-lm/bin/python"])

    def test_work_dir_override(self):
        """(iii) UNIFIED_WORK_DIR is read by crosscheck + validate scripts.

        With the variable set at import time, crosscheck's WORK and
        validate's DEFAULT_SAMPLE both move under it. unified_convert.py
        does NOT read it (no WORK attribute), which is why the README
        documents the variable next to those two scripts only.
        """
        env = dict(os.environ)
        env["UNIFIED_WORK_DIR"] = "/tmp/fake-work"
        proc = subprocess.run(
            [sys.executable, "-c",
             "import crosscheck_vyshantha as c; "
             "import validate_pahgen as v; "
             "import unified_convert as u; "
             "print(c.WORK); print(v.DEFAULT_SAMPLE); "
             "print(hasattr(u, 'WORK'))"],
            capture_output=True, cwd=str(HERE), env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-work",
                                 "/tmp/fake-work/pahgen-sample.jsonl",
                                 "False"])

    def test_windows_venv_layout(self):
        """(iv) Windows layout: resolver with platform='win32' returns
        Scripts/python.exe — no Windows machine needed, platform injected."""
        sys.path.insert(0, str(HERE))
        from unified_convert import _python_in_venv
        win = _python_in_venv(Path("/tmp/fake-venvs"), "v3test",
                              platform="win32")
        self.assertEqual(str(win),
                         "/tmp/fake-venvs/v3test/Scripts/python.exe")
        posix = _python_in_venv(Path("/tmp/fake-venvs"), "v3test",
                                platform="posix")
        self.assertEqual(str(posix), "/tmp/fake-venvs/v3test/bin/python")


    def test_kart_sentence_u_is_lexicon_awd(self):
        """(P0-3) the kart sentence renders `u` as ʾwd (lexicon alias).

        Input (page-35 sentence 2, older transliteration): the conjunction
        is written `u`; in auto mode it must resolve through the lexicon
        entry `u` to the attested spelling ʾwd — signs
        ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH.
        """
        proc = run([sys.executable, UNIFIED, "-", "--mode", "auto",
                    "--target", "signs"],
                   input_text="kart girān a-dātihā bār u framut saxt kār")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        tokens = proc.stdout.decode("utf-8").strip().split()
        self.assertEqual(len(tokens), 8, tokens)
        self.assertEqual(tokens[4], "ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH")


if __name__ == "__main__":
    unittest.main()
