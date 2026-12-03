#!/usr/bin/env python3
"""Shared venv interpreter-path resolution (Windows + POSIX).

Single source of truth for where a venv's Python lives:
``<venv>/Scripts/python.exe`` on Windows (win32), ``<venv>/bin/python``
on POSIX. Used by ``toolkit/module_d_normalize.py`` (mp-lm) and by
``unified/unified_convert.py`` (v3test, mp-lm) — both import from here
instead of each hardcoding the layout, so the layout is defined once.

Rules (unchanged from the original ``unified_convert._python_in_venv``):
  * absolute env overrides always win over the venv root:
    ``UNIFIED_V3TEST_PY`` / ``UNIFIED_MP_LM_PY`` (interpreter paths),
    ``UNIFIED_VENV_HOME`` (venv root — the interpreter paths derive
    from it unless overridden individually);
  * ``UNIFIED_WORK_DIR`` is NOT read here (only
    ``unified/crosscheck_vyshantha.py`` and
    ``unified/validate_pahgen.py`` read it).

``platform`` is injectable so the Windows layout is testable without a
Windows machine (pass ``platform="win32"``).

This module imports only the stdlib and imports nothing from the repo,
so neither direction can form an import cycle: toolkit modules import
it directly, ``unified_convert.py`` adds the toolkit dir to ``sys.path``
and imports it from there.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# venv name -> env var holding an absolute interpreter override.
INTERPRETER_ENV_VARS = {
    "v3test": "UNIFIED_V3TEST_PY",
    "mp-lm": "UNIFIED_MP_LM_PY",
}


def python_in_venv(venv_home, name, platform=sys.platform):
    """Interpreter path inside a venv: ``<venv>/Scripts/python.exe`` on
    Windows (win32), ``<venv>/bin/python`` on POSIX. `platform` is
    injectable so the Windows layout is testable without a Windows
    machine."""
    venv_home = Path(venv_home)
    if platform == "win32":
        return venv_home / name / "Scripts" / "python.exe"
    return venv_home / name / "bin" / "python"


def default_venv_home():
    """Venv root: ``UNIFIED_VENV_HOME`` or ``~/workspace/venvs``.

    ``Path.home()`` is platform-correct, so the default works on
    Windows too (``%USERPROFILE%\\workspace\\venvs``)."""
    return Path(os.environ.get("UNIFIED_VENV_HOME",
                               Path.home() / "workspace" / "venvs"))


def venv_python(name, venv_home=None, platform=sys.platform):
    """Interpreter for venv `name` ("v3test" or "mp-lm").

    An absolute ``UNIFIED_<NAME>_PY`` override wins; otherwise the path
    is derived from `venv_home` (default: :func:`default_venv_home`)
    with the platform layout from :func:`python_in_venv`."""
    if name not in INTERPRETER_ENV_VARS:
        raise ValueError(f"unknown venv: {name!r} "
                         f"(known: {sorted(INTERPRETER_ENV_VARS)})")
    override = os.environ.get(INTERPRETER_ENV_VARS[name])
    if override:
        return Path(override)
    home = Path(venv_home) if venv_home is not None else default_venv_home()
    return python_in_venv(home, name, platform=platform)
