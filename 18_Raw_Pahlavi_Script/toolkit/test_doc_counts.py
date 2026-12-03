#!/usr/bin/env python3
"""Doc-count guard: the test-count table in toolkit/README.md is the
single source of truth for suite sizes. This test re-counts every suite
listed there and fails if README disagrees with reality, so the numbers
can never go stale silently again.

Counting method — no suite is executed in full:
- unittest suites (test_unified, test_normalize_input,
  test_source_exceptions, test_toolkit): the module is imported from its
  file path and unittest.TestLoader.loadTestsFromModule counts the test
  methods. Discovery only — zero test bodies run, so this is fast.
- plain-function suites (test_converter, test_render_svg, test_divider):
  they define no TestCase classes, so the file is run once as a
  subprocess with the same interpreter and the trailing "N/N ... pass"
  line is parsed; the subprocess must exit 0 and passed == total ==
  documented. These three suites are small (a few seconds together).

This guard test itself is deliberately NOT listed in the README table:
it checks the table, so counting it there would be self-referential.

Run: ~/workspace/venvs/v3test/bin/python test_doc_counts.py
(or: python3 -m unittest test_doc_counts -v)
"""

import importlib.util
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent  # 18_Raw_Pahlavi_Script/
README = HERE / "README.md"

ROW_RE = re.compile(r"^\|\s*[^|]+?\s*\|\s*`([^`]+)`\s*\|\s*(\d+)\s*\|$")
PASS_RE = re.compile(r"(\d+)\s*/\s*(\d+)\b[^\n]*\bpass", re.IGNORECASE)


def read_counts_table():
    """Parse the single test-count table under '## Test counts' in README.

    Returns a list of (suite_name, test_file_relative_to_BASE, count).
    """
    lines = README.read_text(encoding="utf-8").splitlines()
    try:
        start = next(i for i, ln in enumerate(lines)
                     if ln.strip() == "## Test counts")
    except StopIteration:
        raise AssertionError("README has no '## Test counts' section")
    rows = []
    for ln in lines[start + 1:]:
        stripped = ln.strip()
        if not stripped.startswith("|"):
            if rows:
                break
            continue
        m = ROW_RE.match(stripped)
        if m:
            rows.append((m.group(1), int(m.group(2))))
    if not rows:
        raise AssertionError("no rows parsed from the README test-count table")
    return rows


def count_suite(path):
    """Count the tests in one suite file, without running the suite in
    full. Returns the count. Raises AssertionError on any mismatch."""
    source = path.read_text(encoding="utf-8")
    if "unittest.TestCase" in source:
        # unittest suite: import the module and count discovered tests.
        # The module's own directory goes on sys.path first, because
        # these test modules import sibling modules at module level.
        sys.path.insert(0, str(path.parent))
        try:
            spec = importlib.util.spec_from_file_location(
                "doccount_" + path.stem, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        finally:
            sys.path.remove(str(path.parent))
        return unittest.TestLoader().loadTestsFromModule(module).countTestCases()
    # Plain-function suite: run the file once, parse "N/N ... pass".
    proc = subprocess.run([sys.executable, str(path)],
                          capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise AssertionError(
            f"{path}: suite run failed (exit {proc.returncode}):\n"
            f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
    m = PASS_RE.search(proc.stdout)
    if not m:
        raise AssertionError(
            f"{path}: no 'N/N ... pass' line in suite output:\n"
            f"{proc.stdout[-2000:]}")
    passed, total = int(m.group(1)), int(m.group(2))
    if passed != total:
        raise AssertionError(
            f"{path}: suite itself is not green ({passed}/{total})")
    return total


class TestDocCounts(unittest.TestCase):
    def test_readme_counts_match_reality(self):
        """Every count in the README table equals the suite's real size."""
        for test_file, documented in read_counts_table():
            with self.subTest(suite=test_file):
                path = (BASE / test_file).resolve()
                self.assertTrue(path.is_file(), f"missing suite file: {path}")
                self.assertEqual(count_suite(path), documented,
                                 f"README says {documented} for {test_file}")

    def test_table_covers_known_suites(self):
        """The table must list every suite file that exists in the repo
        (a new suite that is not in the table is a gap, not a pass)."""
        known = {
            "converter/test_converter.py",
            "unified/test_unified.py",
            "unified/test_normalize_input.py",
            "unified/test_divider.py",
            "unified/test_source_exceptions.py",
            "svg-renderer/test_render_svg.py",
            "toolkit/test_toolkit.py",
            "toolkit/test_paths.py",
            "toolkit/test_b_evaluation.py",
            "toolkit/test_d_confidence.py",
            "toolkit/test_ranking_experimental.py",
            "toolkit/test_b_eval_heldout.py",
            "toolkit/test_evaluate_b_ab.py",
            "toolkit/lexicon-documented/test_lexicon.py",
            "toolkit/test_b_candidates_exp.py",
            "toolkit/test_evaluate_b_phase4.py",
            "pahlavi-toolkit/test_cli.py",
        }
        listed = {f for f, _ in read_counts_table()}
        self.assertEqual(listed, known,
                         f"table lists {sorted(listed)}, expected {sorted(known)}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
