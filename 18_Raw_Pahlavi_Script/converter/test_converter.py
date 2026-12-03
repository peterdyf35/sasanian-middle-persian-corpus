#!/usr/bin/env python3
"""Tests for translit_to_book_pahlavi.py (v2).

    python3 test_converter.py            # exit code 0 = all pass
    python3 translit_to_book_pahlavi.py --test

Three kinds of checks:
  1. GOLDEN   - hand-written expected codepoints (regression guard).
  2. PROPERTY - things that must hold regardless of the table's exact values
                (equivalence classes from MacKenzie, NFC/NFD invariance, ...).
  3. FONT     - checks against the real Mehraban font, NOT derived from
                mapping.json: every emitted codepoint must be in the font's
                cmap, and HarfBuzz shaping must not produce .notdef.
                Skipped (with a notice) if fontTools / uharfbuzz / the font
                file are unavailable. Set MEHRABAN_FONT to point at a .ttf.
"""

import os
import unicodedata
from pathlib import Path

import translit_to_book_pahlavi as T
from translit_to_book_pahlavi import ConversionError, convert_text, convert_text_ex, convert_word

HERE = Path(__file__).resolve().parent


def _cps(s):
    return [f"{ord(c):04X}" for c in s]


# word, expected codepoints, note
GOLDEN = [
    ("drwd", ["0639", "0631", "0631", "0639"], "drōd - w is the reh-like waw sign, not jeem"),
    ("zydʾn", ["0636", "0639", "0639", "0627", "0631"], "ziyān - aleph is U+0627 (U+0626 is not in the font)"),
    ("pws", ["067E", "0631", "062B"], "pus"),
    ("mrd", ["0645", "0631", "0639"], "mard"),
    ("šnāyišn", ["0633", "0639", "0639", "0631", "0639", "0633", "0639", "0639", "0631"], "š is 3-glyph composite"),
    ("dādār", ["0639", "0639", "0631"], "medial vowels dropped (heuristic)"),
    ("ohrmazd", ["0627", "0631", "0645", "0631", "0631", "0645", "0636", "0639"], "initial o -> ʾw mater"),
    ("ī", ["0639"], "standalone ī -> yodh mater"),
    ("ud", ["0627", "0631", "0639"], "ud 'and' — lexicon spelling ʾwd (KOSH/MPCD, trcEvid M: ʾwd)"),
    ("u", ["0627", "0631", "0639"], "u 'and' — transcription-mode alias of lexicon entry 'ud' (KOSH/MPCD, trcEvid M: ʾwd)"),
    ("ud,", ["0627", "0631", "0639", "003A"], "ud + comma — lexicon applies with trailing punctuation"),
    ("dād", ["0639", "0627", "0639"], "dād — lexicon spelling dʾd (KOSH/MPCD, trcEvid M: dʾd)"),
    ("x", ["F0000"], "ligature x1"),
    ("γ", ["0643"], "old kaph"), ("b", ["0628"], "beth"), ("k", ["06A9"], "kaph"),
    ("l", ["0644"], "lamedh"), ("t", ["062A"], "taw"), ("z", ["0636"], "zayin"),
    ("s", ["062B"], "samekh"), ("h", ["0645", "0631"], "he composite"),
    ("š", ["0633", "0639", "0639"], "shin composite"),
    ("q", ["0645"], "q = m"), ("ḥ", ["0627"], "ḥ = ʾ"), ("ṣ", ["0686"], "ṣ = c"),
    ("ṭ", ["062A"], "ṭ rendered as t (approximation)"),
    ("χ", ["003F"], "x2: no font codepoint -> '?'"),
    ("dād.", ["0639", "0627", "0639", "003A"], "'.' -> two-dot divider (dād via lexicon: dʾd)"),
    ("ohrmazd,", ["0627", "0631", "0645", "0631", "0631", "0645", "0636", "0639", "003A"], "',' -> divider"),
    # regressions for bugs fixed in v2
    ("[ohrmazd]", ["005B", "0627", "0631", "0645", "0631", "0631", "0645", "0636", "0639", "005D"],
     "leading bracket must not swallow the initial mater"),
    ("(abc)", ["0028", "0627", "0628", "0686", "0029"], "same, with a/b/c"),
]


def check_golden():
    for word, exp, note in GOLDEN:
        got = _cps(convert_word(word))
        yield got == exp, f"{word:<10} -> {' '.join(got)}" + ("" if got == exp else f"  (expected {' '.join(exp)})"), note


def check_properties():
    # MacKenzie equivalence classes (one graphic sign)
    for cls in ("dgy", "wrnʿ", "qm", "ʾḥ", "cṣ"):
        outs = {convert_word(c, mode="translit") for c in cls}
        yield len(outs) == 1, f"class {cls} -> one sign", "MacKenzie / Wiktionary table"
    # NFC/NFD invariance (š as s + U+030C used to leak U+030C into the output)
    nfd = unicodedata.normalize("NFD", "šnāyišn")
    yield convert_word(nfd) == convert_word("šnāyišn"), "NFD == NFC input", "bug fixed in v2"
    # unknown letters are reported, never silently passed through
    r = convert_text_ex("žaz")
    yield any(d.kind == "unknown" for d in r.diags) and "ž" not in r.text, "unknown letter flagged", "no silent Latin leak"
    try:
        convert_text_ex("žaz", strict=True)
        ok = False
    except ConversionError:
        ok = True
    yield ok, "--strict raises on unknown letter", ""
    # vowel letters inside a forced-translit word are errors, not silently dropped
    r = convert_text_ex("pus", mode="translit")
    yield any(d.kind == "vowel-in-translit" for d in r.diags), "vowel in translit mode flagged", ""
    # auto mode detection
    yield convert_text_ex("pws").modes == {"translit": 1}, "pws -> translit", ""
    yield convert_text_ex("pus").modes == {"transcription": 1}, "pus -> transcription", ""
    yield convert_text_ex("ZNH").modes == {"translit": 1}, "uppercase Aramaeogram -> translit", ""
    # ASCII apostrophe: only aleph when asked
    yield convert_word("zyd'n") != convert_word("zyd'n", apostrophe_aleph=True), "apostrophe option", ""
    yield convert_word("zyd'n", apostrophe_aleph=True) == convert_word("zydʾn"), "apostrophe -> ʾ", ""
    # whitespace/newlines preserved
    yield convert_text("pws\nmrd  pws\n").count("\n") == 2 and "  " in convert_text("a  b"), "whitespace preserved", ""
    # signs target
    yield convert_word("drwd", target="signs") == "TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH", "signs target", ""
    yield convert_word("χ", target="signs") == "LIGATURE-X2", "x2 has a sign name even without a codepoint", ""
    yield convert_word("ohrmazd", target="signs").startswith("ALEPH-HETH+WAW-NUN-AYIN-RESH+HE"), "signs: mater + he", ""
    # d/g/y indistinguishable in both targets (reverse direction is ambiguous by design)
    yield convert_word("dgy", mode="translit") == convert_word("ddd", mode="translit"), "d/g/y identical output", ""
    # lexicon: attested spellings win over the heuristic rules, but only in
    # transcription mode (forced translit stays letter-for-letter)
    yield convert_word("ud", mode="translit") != convert_word("ud"), "lexicon ignored in forced translit mode", ""
    import json as _json
    _lex = _json.loads((HERE / "lexicon.json").read_text(encoding="utf-8"))
    yield all(v.get("spelling") and v.get("source") for v in _lex["entries"].values()), "every lexicon entry has a spelling and a source", ""
    yield convert_text_ex("ud dād").lexicon == {"ud": 1, "dād": 1}, "lexicon hits are counted in the report", ""
    # P0-3: 'u' is a transcription-mode input alias of the 'ud' lexicon
    # entry — transcription/auto renders ʾwd, forced translit never
    # consults the lexicon and reports the vowel letter as '?'.
    yield convert_word("u") == convert_word("ud"), "u -> ʾwd in auto mode (lexicon alias of 'ud')", "P0-3"
    yield convert_word("u", target="signs") == "ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH", "u signs == ʾwd signs", "P0-3"
    yield convert_word("u", mode="translit") == "?", "forced translit: u -> '?' (lexicon never used)", "P0-3"
    yield convert_text_ex("u", mode="translit").lexicon == {}, "forced translit: no lexicon hit for u", "P0-3"
    yield convert_text_ex("u").lexicon == {"u": 1}, "auto mode: lexicon hit counted for u", "P0-3"
    # attached units: a hyphen BETWEEN letters means "written together" (no space,
    # no hyphen glyph) so the cursive font can join across the boundary
    yield convert_word("kt-bt") == convert_word("kt") + convert_word("bt"), "hyphen between letters -> units concatenated, no separator", "attached words"
    yield "\u002D" not in convert_word("a-dātihā") and convert_word("a-dātihā") == convert_word("a") + convert_word("dātihā"), "no literal '-' in attached output; each part converted as a unit", ""
    yield convert_word("ud-ī") == convert_word("ud") + convert_word("ī"), "lexicon applies per attached part", ""
    yield convert_word("kt-bt", join=False) == convert_word("kt") + "-" + convert_word("bt"), "join=False keeps the old literal hyphen", ""
    yield convert_word("-ī").startswith("-") and convert_word("dād-").endswith("-"), "leading/trailing hyphen is not a join mark", ""
    yield convert_word("kt-bt", target="signs") == "KAPH+TAW~BETH+TAW", "signs target marks attachment with '~'", ""
    yield convert_text("kt-bt kt bt").count(" ") == 2, "spaces between separate words are preserved", ""
    yield convert_text_ex("a-dātihā").modes == {"transcription": 2}, "attached parts counted individually in the report", ""


def _find_font():
    cands = [os.environ.get("MEHRABAN_FONT", ""),
             HERE / "font" / "MehrabanBookPahlavi-Rg.ttf",
             HERE.parent / "font" / "MehrabanBookPahlavi-Rg.ttf"]
    for c in cands:
        if c and Path(c).is_file():
            return Path(c)
    return None


def check_font():
    font_path = _find_font()
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        print("SKIP  font tests: fontTools not installed")
        return
    if not font_path:
        print("SKIP  font tests: Mehraban .ttf not found (set MEHRABAN_FONT)")
        return
    cmap = TTFont(str(font_path)).getBestCmap()
    emitted = set()
    for text, _s, _a in T.CONSONANTS.values():
        emitted |= set(text)
    for text, _ids in T.INITIAL_VOWELS.values():
        emitted |= set(text)
    for text in T.PUNCTUATION.values():
        emitted |= set(text)
    missing = sorted(f"{ord(c):04X}" for c in emitted if ord(c) not in cmap)
    yield not missing, "every emitted codepoint is in the font cmap" + (f" - MISSING: {missing}" if missing else ""), "independent of mapping.json"

    try:
        import uharfbuzz as hb
    except ImportError:
        print("SKIP  shaping tests: uharfbuzz not installed")
        return
    face = hb.Face(font_path.read_bytes())
    font = hb.Font(face)
    words = ["drwd", "zydʾn", "pws", "mrd", "šnāyišn", "dādār", "ohrmazd", "ud", "u", "ī", "dād.", "ʾḥbdgy"]
    for w in words + list(T.CONSONANTS):
        s = convert_word(w)
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(font, buf, {})
        bad = [i.codepoint for i in buf.glyph_infos if i.codepoint == 0]
        yield not bad, f"shape {w!r} has no .notdef", "HarfBuzz + real font"

    # attached words must really JOIN in the font: the shaped glyphs of an attached
    # pair differ from the spaced pair (medial/initial forms, no space glyph)
    names = TTFont(str(font_path)).getGlyphOrder()

    def shaped(s):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(font, buf, {})
        return [names[i.codepoint] for i in buf.glyph_infos]

    for joined, spaced in (("kt-bt", "kt bt"), ("a-dātihā", "a dātihā"), ("pad-ēw", "pad ēw")):
        g_j, g_s = shaped(convert_text(joined)), shaped(convert_text(spaced))
        yield g_j != g_s and "u0020" not in g_j and "u002D" not in g_j and ".notdef" not in g_j, \
            f"attached {joined!r} shapes differently from spaced, no space/hyphen glyph", "joining verified in the real font"


def main():
    fails = total = 0
    for group in (check_golden, check_properties, check_font):
        for item in group() or ():
            ok, msg, note = item
            total += 1
            fails += (not ok)
            print(f"{'PASS' if ok else 'FAIL'}  {msg}" + (f"   # {note}" if note else ""))
    print(f"\n{total - fails}/{total} checks passed.")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
