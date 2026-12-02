#!/usr/bin/env python3
"""MacKenzie transliteration -> Mehraban Book Pahlavi (display-only).

Reads transliterated Middle Persian text and writes the same text encoded
in Mehraban's Arabic codepoints, for display in the Mehraban Book Pahlavi
font. The transliteration is ALWAYS the primary data: this tool never
modifies the source, it only produces a separate display rendering.

    python3 translit_to_book_pahlavi.py INPUT.txt > OUTPUT.txt
    python3 translit_to_book_pahlavi.py --test   # run the built-in checks

Mapping table: mapping.json (same directory). Each entry records its
scholarly basis (Pandey's Unicode proposal, MacKenzie/Wiktionary,
MPCD/Rezania handbook). The reverse direction (script -> transliteration)
is NOT solved here: d/g/y and w/r/n share one sign, so script text cannot
be unambiguously read back.

Known limitations (see README.md):
  - Word-initial vowels use matres lectionis approximations.
  - χ (ligature x2) has no codepoint in the production font -> emitted as '?'.
  - Vowels inside words are dropped (they are not written in Book Pahlavi).
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAPPING = json.loads((HERE / "mapping.json").read_text(encoding="utf-8"))

CONSONANTS = {
    ch: [chr(int(cp, 16)) for cp in v["out"]]
    for ch, v in MAPPING["consonants"].items()
}
# Aliases: variant codepoints that mean the same transliteration letter.
for alias, info in MAPPING.get("aliases", {}).items():
    CONSONANTS[alias] = CONSONANTS[info["maps_to"]]
INITIAL_VOWELS = {
    ch: [chr(int(cp, 16)) for cp in cps]
    for ch, cps in MAPPING["vowels"]["initial"].items()
}
VOWELS = set("aāeēiīoōuū")
DROPPED = set(MAPPING["dropped"])
PUNCTUATION = {
    ch: [chr(int(cp, 16)) for cp in v["out"]]
    for ch, v in MAPPING.get("punctuation", {}).items()
}
GAP = "?"  # χ and anything else with no codepoint

# Digraphs that must be matched before single letters (longest first).
DIGRAPHS = {"š": None, "ṣ": None, "ṭ": None, "ḥ": None, "ʿ": None, "ʾ": None}


def convert_word(word: str) -> str:
    """Convert one transliteration word to Mehraban-encoded text."""
    # Aramaeograms (uppercase) are treated like minuscules.
    w = word.lower()
    out: list[str] = []
    i = 0
    # Word-initial vowel -> mater lectionis (approximation, see README).
    if w and w[0] in INITIAL_VOWELS:
        out.extend(INITIAL_VOWELS[w[0]])
        i = 1
    while i < len(w):
        ch = w[i]
        if ch == "χ":
            out.append(GAP)
        elif ch in CONSONANTS:
            out.extend(CONSONANTS[ch])
        elif ch in PUNCTUATION:
            out.extend(PUNCTUATION[ch])
        elif ch in VOWELS or ch in DROPPED:
            pass  # not written in Book Pahlavi
        else:
            # other punctuation / digits / brackets pass through unchanged
            out.append(ch)
        i += 1
    return "".join(out)


def convert_text(text: str) -> str:
    """Convert running text, word by word (whitespace preserved)."""
    return re.sub(r"\S+", lambda m: convert_word(m.group(0)), text)


def main(argv: list[str]) -> int:
    if "--test" in argv:
        import test_converter  # noqa: F401  (runs its checks on import)
        return 0
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        print("usage: translit_to_book_pahlavi.py INPUT.txt", file=sys.stderr)
        return 2
    text = Path(argv[1]).read_text(encoding="utf-8")
    sys.stdout.write(convert_text(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
