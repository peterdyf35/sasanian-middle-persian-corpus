# Transliteration → Book Pahlavi converter (display-only), v3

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

## Attached (joined) words — v3

Book Pahlavi is cursive and some units are written **together with no space**
(prefixes, clitics, compounds). Letters then take initial/medial/final forms
across the boundary, so the attached unit looks different from the same two
words written apart. Mark such units in the input with a **hyphen between
letters**:

    a-dātihā    ud-ī    kt-bt

- Each part is converted on its own (lexicon + word-initial mater rules apply
  per part) and the parts are concatenated with **no separator** — no space and
  no `-` glyph — so the font joins them. `test_converter.py` verifies in the real
  font (HarfBuzz) that the attached text shapes differently from the spaced text.
- Only a hyphen **between two letters** is a join mark. Leading/trailing hyphens
  (`-ī`, `dād-`), `--` and hyphens next to digits/brackets pass through unchanged.
- `--no-join` restores the old behaviour (literal `-`). In `--target signs` the
  boundary is written `~` (`KAPH+TAW~BETH+TAW`).
- **Which words are attached is NOT decided by the converter.** It only follows
  your marks. An automatic list (ud, ī, ō, pad, …) would need a cited source per
  entry, like `lexicon.json`; nothing is guessed.
- Letters that join only to the right (aleph, waw/reh) end the join, so the
  next unit starts a fresh initial form even without a space — this is the font's
  normal Arabic-style joining, not something the converter controls.

## Lexicon (attested spellings)

`lexicon.json` maps frequent words to their **attested** Book Pahlavi spelling,
with a dictionary source per entry (KOSH/MPCD entry id or MacKenzie). In
transcription mode (`auto` included) a word is looked up in the lexicon **first**;
only if it is not there do the heuristic vowel rules apply, and only then is the
word flagged `heuristic` in `--report`. Forced `--mode translit` never uses the
lexicon (it is strictly letter-for-letter). Current entries (all verified
2026-12-02 against the KOSH/MPCD dictionary, `trcEvid M` = Middle Persian
spelling): `ud` 'and' → `ʾwd`; `dād` 'law, justice / gave, created' → `dʾd`.
Add a word only with a cited source — never guess a spelling.

## Input handling

NFC-normalised (so `s` + U+030C works), `ʼ ʾ`/`ʻ ʿ` variants folded, UTF-8 BOM
tolerated, stdout forced to UTF-8 (Windows). Unknown letters are **reported and
emitted as `?`**, never silently passed through as Latin.

## Verified against the real font (v2)

`test_converter.py` loads `font/MehrabanBookPahlavi-Rg.ttf` and checks that every
emitted codepoint is in the cmap and that HarfBuzz shaping yields no `.notdef`.
This is independent of `mapping.json`. (v1 emitted U+0626 for aleph; the font has
only U+0627 — fixed.)

## Punctuation marks (Book Pahlavi, Zoroastrian manuscripts)

Zoroastrian scribes and mobeds used dot-and-line marks, in three strengths
(see `mapping.json`, `divider_marks`):

- **Sentence / short-section end — three dots in a triangle** (two above, one
  below, petal-shaped). The most common end mark. Verified in the Madan 1911
  print: three dividers in the Dēnkard VI opening, all three-dot triangles
  (6x zoom: `../grading/dividers-madan-zoom.png`).
- **Section / chapter (fragard) end — three dots plus a horizontal or diagonal
  line.** A larger break: end of a section, change of topic, end of a fragard.
- **Topic / Q&A end — a cluster of small hollow or filled circles.** End of a
  topic or of a question-and-answer unit (e.g. Shayest Nashayest, Dēnkard),
  drawn to make the boundary unmistakable.

**Font limit (honest):** the Mehraban font has NO glyph for the three-dot
triangle (no U+061E ؞, U+2234 ∴, U+205A ⁚, and no such glyph name) and no
circle glyphs. So `.` and `,` currently render as U+003A (two vertically
stacked dots) — a stand-in, not the real mark. U+2026 (…) has the right count
(three dots) but the wrong layout (a horizontal row); the choice between them
is the user's. The section-end and topic-end marks have no TITUS marker and no
font glyph at all: a faithful rendering needs them marked explicitly in the
input (marker not yet defined) and a font that carries them.
Honest limits: printed texts carry more dividers than a transliteration encodes;
and U+003A is a hack — in any other font it shows as an ASCII colon, and `.`/`,`
cannot be told apart afterwards.

## Known gaps / doubtful items

- **χ (x2)** has no font codepoint: `?` in the Mehraban target, `LIGATURE-X2` in the signs target.
- **Approximations** (lossy): ṭ→t, f→p, v→w, j→c, δ→d-tooth. `--report` counts them.
- **Transcription mode** is unverified against manuscripts, except for words
  resolved by the lexicon (see above). Word-initial *u* is written with the
  bare waw sign here, except for lexicon entries. Medial ā is dropped,
  although it is often written with ʾ.
- **U+F0000** (x1) is a private-use codepoint; its bidi/joining behaviour was not checked visually.
- Mehraban heh (U+0680) is unassigned and unused.

## Licenses

- Mehraban Book Pahlavi font — GPL-3.0 (`font/LICENSE`); the font is the project's beta.
- Vyshantha transliterator — MIT; only its mapping table was consulted.
- MPCD handbook — no license stated; its images are not reproduced.
