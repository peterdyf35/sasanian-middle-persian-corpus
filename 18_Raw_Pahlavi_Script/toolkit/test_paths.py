#!/usr/bin/env python3
"""Tests for the shared venv-path resolver (toolkit/_paths.py).

Covers the Windows fix for Module D (P0): Module D used to hardcode
``<venv>/mp-lm/bin/python``; the layout now comes from the shared
resolver in ``_paths.py``, used by both ``module_d_normalize.py`` and
``unified/unified_convert.py``.

Run: ~/workspace/venvs/v3test/bin/python test_paths.py
(or: python3 -m unittest test_paths -v)

  * resolver: win32 -> Scripts/python.exe, POSIX -> bin/python
    (platform injected — no Windows machine needed);
  * venv_python: UNIFIED_<NAME>_PY override wins; otherwise derived
    from UNIFIED_VENV_HOME with the platform layout;
  * env overrides (all four variables) read at import time by the
    modules that use them, via subprocess with a clean env;
  * single source of truth: both modules expose the very same
    resolver functions from _paths.py.
"""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
UNIFIED_DIR = BASE / "unified"

sys.path.insert(0, str(HERE))
import _paths
import module_d_normalize as mod_d

VENV_VARS = ("UNIFIED_VENV_HOME", "UNIFIED_V3TEST_PY", "UNIFIED_MP_LM_PY",
             "UNIFIED_WORK_DIR")


def run_py(code, cwd, env_extra):
    env = dict(os.environ)
    for var in VENV_VARS:
        env.pop(var, None)
    env.update(env_extra)
    return subprocess.run([sys.executable, "-c", code],
                          capture_output=True, cwd=str(cwd), env=env)


class TestResolver(unittest.TestCase):
    def test_python_in_venv_win32(self):
        """win32 -> <venv>/Scripts/python.exe (platform injected)."""
        win = _paths.python_in_venv(Path("/tmp/fake-venvs"), "mp-lm",
                                    platform="win32")
        self.assertEqual(str(win),
                         "/tmp/fake-venvs/mp-lm/Scripts/python.exe")

    def test_python_in_venv_posix(self):
        """POSIX -> <venv>/bin/python (platform injected)."""
        posix = _paths.python_in_venv(Path("/tmp/fake-venvs"), "mp-lm",
                                      platform="posix")
        self.assertEqual(str(posix), "/tmp/fake-venvs/mp-lm/bin/python")

    def test_venv_python_win32_derives_from_venv_home(self):
        """venv_python with platform='win32' derives Scripts/python.exe
        from UNIFIED_VENV_HOME when no per-venv override is set."""
        with mock.patch.dict(os.environ,
                             {"UNIFIED_VENV_HOME": "/tmp/fake-venvs"},
                             clear=False):
            os.environ.pop("UNIFIED_MP_LM_PY", None)
            got = _paths.venv_python("mp-lm", platform="win32")
        self.assertEqual(str(got),
                         "/tmp/fake-venvs/mp-lm/Scripts/python.exe")

    def test_venv_python_override_wins_even_on_win32(self):
        """An absolute UNIFIED_MP_LM_PY wins over the venv-home
        derivation, on either platform."""
        with mock.patch.dict(
                os.environ,
                {"UNIFIED_VENV_HOME": "/tmp/fake-venvs",
                 "UNIFIED_MP_LM_PY": r"C:\venvs\mp-lm\Scripts\python.exe"},
                clear=False):
            got = _paths.venv_python("mp-lm", platform="win32")
        self.assertEqual(str(got), r"C:\venvs\mp-lm\Scripts\python.exe")

    def test_default_venv_home(self):
        """Without UNIFIED_VENV_HOME the default is ~/workspace/venvs
        (Path.home() is platform-correct, so this works on Windows)."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("UNIFIED_VENV_HOME", None)
            self.assertEqual(_paths.default_venv_home(),
                             Path.home() / "workspace" / "venvs")

    def test_venv_python_unknown_name(self):
        with self.assertRaises(ValueError):
            _paths.venv_python("no-such-venv")


class TestSharedResolver(unittest.TestCase):
    def test_both_modules_use_the_same_resolver(self):
        """Module D and unified_convert expose the identical functions
        from _paths.py — the layout is defined once, not twice."""
        sys.path.insert(0, str(UNIFIED_DIR))
        import unified_convert as mod_u
        self.assertIs(mod_d.venv_python, _paths.venv_python)
        self.assertIs(mod_d.default_venv_home, _paths.default_venv_home)
        self.assertIs(mod_u._python_in_venv, _paths.python_in_venv)
        self.assertIs(mod_u.venv_python, _paths.venv_python)


class TestEnvOverrides(unittest.TestCase):
    def test_module_d_venv_home_derivation(self):
        """Module D: UNIFIED_VENV_HOME alone derives MP_LM_PY
        (the old hardcoded bin/python is gone)."""
        proc = run_py(
            "import module_d_normalize as d; "
            "print(d.VENV_HOME); print(d.MP_LM_PY)",
            HERE, {"UNIFIED_VENV_HOME": "/tmp/fake-venvs"})
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-venvs",
                                 "/tmp/fake-venvs/mp-lm/bin/python"])

    def test_module_d_mp_lm_override(self):
        """Module D: UNIFIED_MP_LM_PY wins over the derivation."""
        proc = run_py(
            "import module_d_normalize as d; print(d.MP_LM_PY)",
            HERE, {"UNIFIED_VENV_HOME": "/tmp/fake-venvs",
                   "UNIFIED_MP_LM_PY": "/tmp/fake-mp-lm/bin/python"})
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(proc.stdout.decode("utf-8").strip(),
                         "/tmp/fake-mp-lm/bin/python")

    def test_unified_interpreter_overrides(self):
        """unified_convert: UNIFIED_V3TEST_PY / UNIFIED_MP_LM_PY still
        override (same behaviour as before the move to _paths.py)."""
        proc = run_py(
            "import unified_convert as u; "
            "print(u.V3TEST_PY); print(u.MP_LM_PY)",
            UNIFIED_DIR, {"UNIFIED_V3TEST_PY": "/tmp/fake-v3test/bin/python",
                          "UNIFIED_MP_LM_PY": "/tmp/fake-mp-lm/bin/python"})
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-v3test/bin/python",
                                 "/tmp/fake-mp-lm/bin/python"])

    def test_unified_venv_home_derivation(self):
        """unified_convert: UNIFIED_VENV_HOME derives both interpreters."""
        proc = run_py(
            "import unified_convert as u; "
            "print(u.VENV_HOME); print(u.V3TEST_PY); print(u.MP_LM_PY)",
            UNIFIED_DIR, {"UNIFIED_VENV_HOME": "/tmp/fake-venvs"})
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-venvs",
                                 "/tmp/fake-venvs/v3test/bin/python",
                                 "/tmp/fake-venvs/mp-lm/bin/python"])

    def test_work_dir_override(self):
        """UNIFIED_WORK_DIR is still read by crosscheck + validate
        (the fourth variable; untouched by the resolver move)."""
        proc = run_py(
            "import crosscheck_vyshantha as c; "
            "import validate_pahgen as v; "
            "print(c.WORK); print(v.DEFAULT_SAMPLE)",
            UNIFIED_DIR, {"UNIFIED_WORK_DIR": "/tmp/fake-work"})
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        lines = proc.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(lines, ["/tmp/fake-work",
                                 "/tmp/fake-work/pahgen-sample.jsonl"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
