# Transliteration → Book Pahlavi converter (display-only), v2

Table-driven converter from Latin transliteration of Middle Persian to
(a) Mehraban Book Pahlavi text (Arabic codepoints) or (b) abstract sign names.
Mapping: `mapping.json`. Code: `translit_to_book_pahlavi.py`. Tests: `test_converter.py`.
See `REVIEW.md` (Persian) for the list of bugs found in v1 and what was fixed.

## Scope

- **The transliteration is always the primary data.** Output is a derived,
  display/dataset rendering — never a new edition.
- **Forward direction only.** d/g/y share one sign, w/r/n/ʿ share one sign, so
  script → transliteration is ambiguous by design.
- **Two input kinds, handled per word (`--mode auto`):**
  - *translit* (`drwd`, `zydʾn`, `pws`): letter-for-letter, deterministic. **Use this for corpus work.**
  - *transcription* (`drōd`, `ziyān`, `pus`): phonemic, **heuristic**. Book Pahlavi
    spelling is historical (e.g. `pgtʾm` for *paygām*), so no table can map sound → script
    reliably; v2 only adds word-initial maters and drops other vowels, and flags every such
    word as `heuristic` in `--report`.
  - An ALL-UPPERCASE word (Aramaeogram) is always treated as translit.

## Usage

    python3 translit_to_book_pahlavi.py in.txt                    # Mehraban text
    python3 translit_to_book_pahlavi.py in.txt --target signs     # TOOTH+WAW-NUN-AYIN-RESH+...
    python3 translit_to_book_pahlavi.py in.txt --format jsonl     # {"translit","mehraban","signs"} per line
    python3 translit_to_book_pahlavi.py in.txt --format html > page.html   # uses font/ (GPL-3.0)
    python3 translit_to_book_pahlavi.py in.txt --strict --report  # exit 1 on unknown letters; stats to stderr
    python3 translit_to_book_pahlavi.py in.txt --apostrophe-aleph # ASCII ' or ’ = ʾ
    python3 test_converter.py                                     # exit code 0 = pass

`--target signs` is the migration path for when Unicode encodes Book Pahlavi
(the Mehraban README says its Arabic-codepoint encoding will change then): keep
sign names in your data, regenerate font text later.

## Input handling

NFC-normalised (so `s` + U+030C works), `ʼ ʾ`/`ʻ ʿ` variants folded, UTF-8 BOM
tolerated, stdout forced to UTF-8 (Windows). Unknown letters are **reported and
emitted as `?`**, never silently passed through as Latin.

## Verified against the real font (v2)

`test_converter.py` loads `font/MehrabanBookPahlavi-Rg.ttf` and checks that every
emitted codepoint is in the cmap and that HarfBuzz shaping yields no `.notdef`.
This is independent of `mapping.json`. (v1 emitted U+0626 for aleph; the font has
only U+0627 — fixed.)

## Punctuation

`.` and `,` both render as U+003A, whose Mehraban glyph is the two-dot divider.
Honest limits: printed texts carry more dividers than a transliteration encodes;
and U+003A is a hack — in any other font it shows as an ASCII colon, and `.`/`,`
cannot be told apart afterwards.

## Known gaps / doubtful items

- **χ (x2)** has no font codepoint: `?` in the Mehraban target, `LIGATURE-X2` in the signs target.
- **Approximations** (lossy): ṭ→t, f→p, v→w, j→c, δ→d-tooth. `--report` counts them.
- **Transcription mode** is unverified against manuscripts. In particular word-initial
  *u* is written with the bare waw sign here, except for *ud* 'and', which is
  spelled **ʾwd** (KOSH/MPCD dictionary, entry "ud", trcEvid M: ʾwd — confirmed
  2026-12-02) and is handled by a word-spelling exception. Medial ā is dropped,
  although it is often written with ʾ.
- **U+F0000** (x1) is a private-use codepoint; its bidi/joining behaviour was not checked visually.
- Mehraban heh (U+0680) is unassigned and unused.

## Licenses

- Mehraban Book Pahlavi font — GPL-3.0 (`font/LICENSE`); the font is the project's beta.
- Vyshantha transliterator — MIT; only its mapping table was consulted.
- MPCD handbook — no license stated; its images are not reproduced.
