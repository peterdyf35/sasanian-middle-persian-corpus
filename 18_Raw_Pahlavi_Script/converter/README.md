# Transliteration → Book Pahlavi converter (display-only)

Converts MacKenzie-transliterated Middle Persian text into Mehraban Book
Pahlavi encoding (Arabic codepoints), for display in the Mehraban font.
Small and table-driven: the whole mapping is `mapping.json`, the converter
is one short script, and `test_converter.py` checks 24 cases.

## Scope — read this first

- **The transliteration is always the primary data.** This tool never
  touches the corpus; it only produces a separate display rendering.
  The Book Pahlavi output is a visual aid, not a new edition.
- **Forward direction only.** Transliteration → script is a lookup table
  plus the font's joining. The reverse direction (script → transliteration)
  is NOT solved here and cannot be solved by a table: d/g/y share one sign
  and w/r/n/ʿ share one sign, so script text cannot be read back
  unambiguously. That is a property of the script, not a bug in this tool.
- **Vowels are the weakest part.** Vowels are not written in Book Pahlavi
  except as matres lectionis. Word-initial long vowels take a mater
  (ā→alef, ī→yodh, ū→waw, ō→alef+waw); all other vowels are dropped.
  These are documented approximations — check the output against a
  manuscript before publishing anything.

## What changed vs. the first sample (2026-12-02)

The first Mehraban sample mapped waw (w/r/n/ʿ) to jeem (U+062C), which
made words fully connected. That was wrong, and it was circular: the
mapping was chosen because the font rendered it smoothly. The scholarly
sources say otherwise:

- Pandey's proposal (§5): WAW-NUN-AYIN-RESH is **right-joining (R)** —
  it does not connect to the following letter.
- The transliterator's table (BIL font): WAW = reh forms (U+0631).
- MPCD handbook (Rezania 2020): the waw sign is a short vertical stroke.
- Mehraban's own `.fea` spec: reh has **only a final form** (no init/medi),
  i.e. the font itself treats reh as the right-joining letter.

So waw is now **reh (U+0631)**. `drwd` renders as two connected pairs
[d-w][w-d] with a break between them — that is the correct Book Pahlavi
behaviour, not a rendering failure. The earlier sample (message 607) used
the over-connected form; `sample-v2.png` in the parent folder replaces it.

The rest of the table was validated the same way — each Mehraban glyph
matched by shape against Pandey's proposal (§6.1 composite letters) and
the MPCD letter images, with the transliterator's table as a cross-check
only (it is incomplete: it returns empty for `drwd`, so its table is not
trusted on its own).

## Licenses (checked 2026-12-02)

- **Mehraban Book Pahlavi font — GPL-3.0.** The font is redistributed here
  under GPL-3.0 with its LICENSE file (`../mehraban-sample/`).
- **Vyshantha transliterator — MIT** (Simha, 2024). Only its mapping table
  was consulted; no code was copied.
- **MPCD handbook — NO license stated** (GitLab API: visibility public,
  license null). Its letter images are therefore NOT reproduced in this
  repo; `../mpcd-letters/HANDBOOK.md` records only the factual letter
  inventory and the URL.

## Usage

    python3 translit_to_book_pahlavi.py input.txt > display.txt
    python3 test_converter.py          # 24/24 checks

To view `display.txt`, open it in a browser/page with the Mehraban font
loaded (see `../mehraban-sample/sample.html` for the pattern) — plain
text editors will show Arabic letters, not Book Pahlavi.

## Gaps

- **χ (ligature x2)** has no codepoint in the production font (the glyph
  exists in the source but is not mapped), so it is emitted as `?`.
- **Mehraban heh (U+0680)** is unassigned: it matches neither Pandey's
  `he` (<mem-qoph, short waw>) nor the belly. Not used by the converter.
- **j** is mapped to the sadhe sign as an approximation (needs a
  specialist's check). **ṭ** is rendered as t (it has no Book Pahlavi
  sign of its own). **f** is rendered as p.
