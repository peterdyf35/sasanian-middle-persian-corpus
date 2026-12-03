#!/usr/bin/env python3
"""Cross-check Vyshantha's Latin->Book Pahlavi table against our converter.

Compares *sign identities* (ALEPH-HETH, BETH, TOOTH, ...), never raw
codepoints: Vyshantha's Book output is ASCII that only renders through the
legacy BIL-Pahlavi font (PUA U+F000 + ASCII), while our converter emits
Mehraban Arabic-block codepoints. The two encodings are incompatible as
numbers; only the sign a Latin letter stands for can be compared.

This script ONLY reports. It never touches mapping.json.

Sources (read-only):
  * vyshantha-mapping.json — cleaned extraction of latinToBookPahlavi
    (83 entries) + combining tables + inscriptional table + Pandey table,
    in ~/workspace/unified-sources-work/ (default --vyshantha path).
  * ../converter/mapping.json — our table (29 consonants).
  * transliterate.js header comment (clone, same work folder) — the
    DALETH row, for the recorded daleth/gimel discrepancy.

Usage:
    python3 crosscheck_vyshantha.py [--vyshantha PATH] [--out REPORT.md]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Work dir overridable via UNIFIED_WORK_DIR (review of commit 0245261).
WORK = Path(os.environ.get("UNIFIED_WORK_DIR",
                           Path.home() / "workspace" / "unified-sources-work"))
DEFAULT_VYS = WORK / "vyshantha-mapping.json"
DEFAULT_JS = WORK / "vyshantha" / "transliterate.js"
MAPPING_PATH = HERE.parent / "converter" / "mapping.json"


def _sign_id(label: str) -> str:
    head = re.split(r"\s*[(=]", label, maxsplit=1)[0].strip()
    return re.sub(r"\s+", "-", head).upper()


# Sign-name spellings that denote the same sign in the two sources.
# Applied to BOTH sides before comparison, and documented in the report.
SIGN_ALIASES = {
    "LAMEKH": "LAMEDH",
    "DESCENDING-STROKED-LAMEKH": "DESCENDING-STROKED-LAMEDH",
}


def normalise_sign(name: str) -> str:
    """'SADHE / FINAL PE-SADHE' -> 'SADHE'; spaces -> hyphens; aliases."""
    name = name.replace(" (?)", "").strip().upper()
    name = name.split("/")[0].strip()  # first variant named
    name = re.sub(r"\s+", "-", name)
    return SIGN_ALIASES.get(name, name)


def load_ours():
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    ours = {}
    for ch, info in mapping.get("consonants", {}).items():
        ours[ch] = _sign_id(info["sign"])
    return ours, mapping


def load_vyshantha(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    book = [e for e in data["entries"] if e.get("table") == "latinToBookPahlavi"]
    return data, book


def daleth_comment_row(js_path: Path):
    """Return the DALETH header-comment line, or None if not found."""
    if not js_path.is_file():
        return None
    for line in js_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "BOOK PAHLAVI LETTER DALETH" in line:
            return line.strip()
    return None


def crosscheck(vys_path: Path, js_path: Path):
    data, book = load_vyshantha(vys_path)
    ours, mapping = load_ours()

    single = {}  # latin single letter (case-folded) -> vyshantha sign name
    for e in book:
        latin = e.get("latin", "")
        if len(latin) == 1 and e.get("sign_name"):
            # Vyshantha lists upper- and lowercase separately with the same
            # sign; our converter is lowercase (uppercase words are
            # Aramaeograms handled per word), so fold case for comparison.
            key = latin.lower()
            single.setdefault(key, normalise_sign(e["sign_name"]))

    rows = []  # (latin, vys_sign, our_sign, verdict)
    for latin in sorted(single):
        vys = single[latin]
        our = ours.get(latin)
        our_n = normalise_sign(our) if our else None
        if our is None:
            verdict = "ours: no entry"
        elif vys == our_n:
            verdict = "match"
        else:
            verdict = "MISMATCH"
        rows.append((latin, vys, our or "-", verdict))

    # Single Latin letters with no Vyshantha Book entry at all.
    candidates = set("abcdefghijklmnopqrstuvwxyz")
    candidates.update(ours.keys())
    missing_in_vys = sorted(c for c in candidates
                            if len(c) == 1 and c not in single)
    # Single letters we have but Vyshantha lacks (the drwd case).
    missing_ours_covered = sorted(c for c in missing_in_vys if c in ours)

    # Anomalies recorded in SOURCES.md, re-checked against the entries.
    anomalies = []
    for e in book:
        latin = e.get("latin", "")
        bil = e.get("bil_output", "")
        if latin == "f" and bil == "\n":
            anomalies.append("`f` maps to a newline (U+000A) — bug/placeholder, no glyph")
        if latin == "":
            anomalies.append("empty-string key `\"\"` maps to `.`")
        if latin == "åéìøü":
            anomalies.append("five-letter key `åéìøü` maps to `W`")
    anomalies = sorted(set(anomalies))

    daleth_line = daleth_comment_row(js_path)
    return {
        "n_book_entries": len(book),
        "n_single": len(single),
        "rows": rows,
        "n_match": sum(1 for r in rows if r[3] == "match"),
        "n_mismatch": sum(1 for r in rows if r[3] == "MISMATCH"),
        "n_no_ours": sum(1 for r in rows if r[3] == "ours: no entry"),
        "missing_in_vys": missing_in_vys,
        "missing_ours_covered": missing_ours_covered,
        "anomalies": anomalies,
        "daleth_line": daleth_line,
        "coverage_field": data.get("coverage", {}),
    }


def render_report(res: dict, vys_path: Path) -> str:
    lines = []
    lines.append("# Cross-check: Vyshantha vs converter mapping.json")
    lines.append("")
    lines.append("Comparison is by **sign identity**, not codepoint: Vyshantha's "
                 "Book output is legacy BIL ASCII (PUA U+F000 + ASCII in the "
                 "BIL-Pahlavi font), ours is Mehraban Arabic-block codepoints. "
                 "Only the sign a Latin letter stands for can be compared.")
    lines.append("")
    lines.append(f"Source: `{vys_path}` (cleaned extraction, MIT, "
                 "Vyshantha/latinpahlavitransliterate, commit 4961987). "
                 "Our table: `../converter/mapping.json` (29 consonants).")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Book-table entries: **{res['n_book_entries']}** "
                 f"(latinToBookPahlavi); single-letter entries with a sign "
                 f"name: **{res['n_single']}**.")
    lines.append(f"- Match: **{res['n_match']}** · Mismatch: "
                 f"**{res['n_mismatch']}** · Vyshantha sign but no entry in "
                 f"ours: **{res['n_no_ours']}**.")
    lines.append(f"- Single Latin letters with **no** Vyshantha Book entry "
                 f"carrying a sign name: **{len(res['missing_in_vys'])}** "
                 f"(`{' '.join(res['missing_in_vys'])}`). "
                 f"(`f` has a table entry but no sign name — it maps to a "
                 f"newline, see Anomalies.)")
    lines.append(f"- Of those, covered by our converter: "
                 f"`{' '.join(res['missing_ours_covered'])}` — this is why "
                 f"`drwd` cannot be converted with the Vyshantha table alone "
                 f"(no single-letter entries for d, g, y, w, n, m, r, s).")
    lines.append("")
    lines.append("Upper/lowercase pairs in Vyshantha are folded for the "
                 "comparison (our converter is lowercase; an ALL-UPPERCASE "
                 "word is an Aramaeogram, handled per word). Sign-name "
                 "spellings are normalised before comparing: the first "
                 "variant before `/` is used (`SADHE / FINAL PE-SADHE` → "
                 "`SADHE`), spaces become hyphens (`LIGATURE X1` → "
                 "`LIGATURE-X1`), and `LAMEKH` is treated as the spelling "
                 "variant of `LAMEDH`.")
    lines.append("")
    lines.append("## Single-letter comparison")
    lines.append("")
    lines.append("| Latin | Vyshantha sign | Our sign | Verdict |")
    lines.append("|---|---|---|---|")
    for latin, vys, our, verdict in res["rows"]:
        lines.append(f"| `{latin}` | {vys} | {our} | {verdict} |")
    lines.append("")
    lines.append("## Recorded discrepancies (report only — mapping never changed)")
    lines.append("")
    lines.append("### 1. daleth / gimel — jeem vs TOOTH (ain)")
    if res["daleth_line"]:
        lines.append("Verified in the source itself, header comment of "
                     "`transliterate.js`:")
        lines.append("")
        lines.append(f"    {res['daleth_line']}")
        lines.append("")
        lines.append("The DALETH row shows the jeem glyph (ـج) for `d`/`D`. "
                     "Our converter maps `d`/`g`/`y` to TOOTH, U+0639 (ain), "
                     "on the MacKenzie basis (d=g=y share one sign; the "
                     "mapping.json basis note also says 'BIL tooth=ain'). "
                     "The comment's own GIMEL and YODH rows show a tooth "
                     "with diacritics, not jeem — so the comment is "
                     "internally inconsistent and the jeem reading is NOT "
                     "adopted. Status: **recorded, mapping unchanged, "
                     "awaiting a specialist/user decision**.")
    else:
        lines.append("Header comment not found in this run; recorded per "
                     "SOURCES.md §1: the DALETH row of the `transliterate.js` "
                     "header comment shows jeem (U+062C) for `d`, while our "
                     "converter gives TOOTH (U+0639). Mapping unchanged.")
    lines.append("")
    lines.append("### 2. `h` — ALEPH-HETH vs HE")
    lines.append("Vyshantha maps `h`/`H` to ALEPH-HETH; our converter maps "
                 "`h` to HE = <mem-qoph, short waw> (U+0645 U+0631). "
                 "Recorded as a mismatch above; mapping unchanged.")
    lines.append("")
    lines.append("## Anomalies in the Vyshantha table")
    lines.append("")
    if res["anomalies"]:
        for a in res["anomalies"]:
            lines.append(f"- {a}")
    else:
        lines.append("- (none found in this run)")
    lines.append("")
    lines.append("Other known gaps (from SOURCES.md, not re-derived here): "
                 "`deepCombiningLetters` (26 entries, 8 duplicate keys, "
                 "JS last-wins) and `flatCombiningLetters` (40 entries, 14 "
                 "duplicate keys) cover multi-letter combinations only; the "
                 "inscriptional table (73 entries) is real Unicode "
                 "U+10B60 and is a separate script, not Book Pahlavi.")
    lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vyshantha", type=Path, default=DEFAULT_VYS)
    ap.add_argument("--js", type=Path, default=DEFAULT_JS,
                    help="transliterate.js clone (for the DALETH comment row)")
    ap.add_argument("--out", type=Path, default=HERE / "crosscheck-report.md")
    args = ap.parse_args(argv)
    if not args.vyshantha.is_file():
        print(f"crosscheck: vyshantha mapping not found: {args.vyshantha}",
              file=sys.stderr)
        return 2
    res = crosscheck(args.vyshantha, args.js)
    report = render_report(res, args.vyshantha)
    args.out.write_text(report, encoding="utf-8")
    print(f"cross-check: {res['n_match']} match, {res['n_mismatch']} mismatch, "
          f"{res['n_no_ours']} no-our-entry, "
          f"{len(res['missing_in_vys'])} single letters missing in Vyshantha; "
          f"report -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
