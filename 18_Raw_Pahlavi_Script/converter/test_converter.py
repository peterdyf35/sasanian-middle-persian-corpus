#!/usr/bin/env python3
"""Tests for translit_to_book_pahlavi.py.

Expected outputs are derived from mapping.json, so a test failure means
either the table or the converter disagrees with itself. Run:

    python3 test_converter.py
    # or: python3 translit_to_book_pahlavi.py --test
"""

from translit_to_book_pahlavi import convert_text, convert_word

# Each case: (transliteration, expected Mehraban codepoints, note)
CASES = [
    ("drwd", ["0639", "0631", "0631", "0639"], "drōd 'greeting' — waw is reh, NOT jeem (Pandey WAW is right-joining)"),
    ("zydʾn", ["0636", "0639", "0639", "0626", "0631"], "ziyān 'harm' — Pandey proposal's own example word"),
    ("pws", ["067E", "0631", "062B"], "pus 'son' — KOSH dictionary entry"),
    ("mrd", ["0645", "0631", "0639"], "mard 'man'"),
    ("šnāyišn", ["0633", "0639", "0639", "0631", "0639", "0633", "0639", "0639", "0631"],
     "šnāyišn 'praise' — š is the 3-glyph shin composite"),
    ("dādār", ["0639", "0639", "0631"], "dādār 'creator' — medial vowels dropped"),
    ("ohrmazd", ["0626", "0631", "0645", "0631", "0631", "0645", "0636", "0639"],
     "ohrmazd — initial o takes the ʾw mater; h is mem+reh"),
    ("ī", ["0639"], "ī (particle) — standalone vowel word takes the yodh mater"),
    ("ud", ["0631", "0639"], "ud 'and' — initial u takes the waw mater"),
    ("x", ["F0000"], "x — huzwaresh x1 ligature"),
    ("γ", ["0643"], "γ — old kaph"),
    ("b", ["0628"], "b — beth"),
    ("k", ["06A9"], "k — kaph"),
    ("l", ["0644"], "l — lamedh"),
    ("t", ["062A"], "t — taw"),
    ("z", ["0636"], "z — zayin"),
    ("s", ["062B"], "s — samekh (precomposed two hooks)"),
    ("h", ["0645", "0631"], "h — he composite"),
    ("š", ["0633", "0639", "0639"], "š — shin composite"),
    ("q", ["0645"], "q merges with m"),
    ("ḥ", ["0626"], "ḥ merges with ʾ"),
    ("ṣ", ["0686"], "ṣ merges with c"),
    ("ṭ", ["062A"], "ṭ has no own sign; rendered as t (approximation)"),
    ("χ", ["003F"], "χ — GAP: no codepoint in the production font (emitted as '?')"),
    ("dād.", ["0639", "0639", "003A"], "dād + sentence end — '.' renders as the two-dot divider (Mehraban colon), not a tiny Latin dot"),
    ("ohrmazd,", ["0626", "0631", "0645", "0631", "0631", "0645", "0636", "0639", "003A"],
     "ohrmazd + editorial comma — ',' renders as the same two-dot divider"),
]


def _cps(s: str) -> list[str]:
    return [f"{ord(c):04X}" for c in s]


def main() -> int:
    fails = 0
    for word, expected, note in CASES:
        got = _cps(convert_word(word))
        ok = got == expected
        if not ok:
            fails += 1
        print(f"{'PASS' if ok else 'FAIL'}  {word:<10} -> {' '.join(got)}"
              f"{'' if ok else '  (expected ' + ' '.join(expected) + ')'}  # {note}")
    # A real sentence (Dēnkard VI opening, TITUS dk6_dk6001.htm).
    sent = "šnāyišn ī dādār ohrmazd"
    print("\nSentence:", sent)
    print("Rendered codepoints:", " ".join(_cps(convert_text(sent))))
    print(f"\n{len(CASES) - fails}/{len(CASES)} tests passed.")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
