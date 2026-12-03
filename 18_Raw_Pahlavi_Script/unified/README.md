# Unified Pahlavi converter

One CLI over the existing Book Pahlavi pieces — the v3 converter, the SVG
renderer, the seq2seq spelling model and the SentencePiece tokenizer —
without re-implementing or modifying any of them. The converter code is the
user's; this folder only **orchestrates** it by subprocess.

> **The transliteration is always the primary data.** Everything here
> produces display/derived output, never a new edition.

## Architecture

```
input file / stdin (UTF-8)
  │
  ├─ NFC normalise; unknown characters reported, never silently dropped
  │
  ├─ [--from-signs] sign names ──► signs_to_mehraban()
  │      (mapping.json inverted at runtime; the file is never touched)
  │
  ├─ [--ml] transcription words outside the lexicon ──► predict_v3.py
  │      (seq2seq v3, E2 checkpoint; on failure: warn + heuristic fallback)
  │
  ├─ converter v3 (subprocess, system python3)
  │      ../converter/translit_to_book_pahlavi.py
  │
  ├─ [--format svg] render_svg.py (subprocess, v3test venv: uharfbuzz)
  │      ../svg-renderer/render_svg.py
  │
  ├─ [--tokenize] SentencePiece BPE (mp-lm venv: sentencepiece)
  │      ../../19_Tokenizer_Prototype/mp-bpe-4000.model
  │
  └─ output: Mehraban text | signs | SVG | HTML | JSONL | token IDs
```

Three Python runtimes exist because the dependencies live in different
venvs; the wrapper picks them automatically. Paths are overridable via
environment variables (`UNIFIED_VENV_HOME`, `UNIFIED_V3TEST_PY`,
`UNIFIED_MP_LM_PY`, `UNIFIED_WORK_DIR`) so the project runs outside
`~/workspace` — defaults keep the current behaviour on this machine.

| Runtime | Used for | Why |
|---|---|---|
| system `python3` | this wrapper + converter v3 | stdlib only |
| `~/workspace/venvs/v3test/bin/python` | SVG rendering | has `uharfbuzz` + `fontTools` |
| `~/workspace/venvs/mp-lm/bin/python` | ML prediction + tokenisation | has `torch` + `sentencepiece` |

## Usage

```bash
python3 unified_convert.py in.txt                                  # Mehraban text
python3 unified_convert.py in.txt --mode translit --target signs    # sign names
python3 unified_convert.py in.txt --format jsonl
python3 unified_convert.py in.txt --format svg -o out.svg           # font-independent SVG
python3 unified_convert.py in.txt --ml --report                     # ML spelling assist
python3 unified_convert.py in.txt --tokenize                        # token IDs
echo "TOOTH WAW-NUN-AYIN-RESH" | python3 unified_convert.py --from-signs -
python3 unified_convert.py --test                                   # test_unified.py
python3 crosscheck_vyshantha.py                                     # -> crosscheck-report.md
python3 validate_pahgen.py                                          # aggregate stats only
```

Exit codes: `0` success · `1` `--strict` with an unknown letter/gap ·
`2` a required component is missing.

## Input / output matrix

| Input | Flags | Output |
|---|---|---|
| MacKenzie/TITUS transliteration (`drwd`, `zydʾn`) | (default) `--mode auto` | Mehraban text (txt) · signs · SVG · HTML · JSONL |
| Transcription with historical spelling (`drōd`, `ziyān`) | `--mode transcription` (or auto) | Mehraban text via lexicon → ML → heuristic |
| Sign names (`TOOTH`, `WAW-NUN-AYIN-RESH`) | `--from-signs` | Mehraban codepoints |
| Mehraban codepoints (converter output) | `--format svg` | standalone SVG (no `<text>`, no font needed) |
| Transliteration text | `--tokenize` | SentencePiece token IDs (BPE 4000) |
| Any input | `--report` | conversion report on stderr |
| Any input | `--strict` | exit 1 on unknown letters / gaps |

`--ml` only applies to transcription-mode words that are **not** in
`lexicon.json`; lexicon words keep the converter's attested spelling, and
predicted spellings are transliteration strings, so auto mode renders them
letter-for-letter. The model never trains or selects on the 90-word test
set — inference only. `--format svg` requires `--target mehraban`.

## What was taken from each source, and why

| Source | Taken | Why / status |
|---|---|---|
| Converter v3 (`../converter/`) | called by subprocess; `mapping.json` read + inverted at runtime | the user's code — never modified, never copied |
| SVG renderer (`../svg-renderer/`) | called by subprocess | font-independent output; draws the missing dot under sadhe |
| ML spelling (`../ml-spelling/`) | `predict_v3.py` + E2 checkpoint (`seq2seq_v3_e2_copy_checkpoint.pt`, best single model, 48/90 = 53.3% beam on the 90-word test) | transcription → spelling; fallback to heuristic on any failure |
| Tokenizer (`../../19_Tokenizer_Prototype/`) | `mp-bpe-4000.model` (SentencePiece BPE, vocab 4000, trained on TITUS) | token IDs for downstream ML work |
| **Vyshantha** (`latinpahlavitransliterate`, MIT) | nothing but a **cross-check**: `vyshantha-mapping.json` (83 Book entries, cleaned, no token) compared with `mapping.json` | its table cannot convert `drwd` (no single-letter entries for d/g/y/w/n/m/r/s) and its output is legacy BIL ASCII, not Unicode — so it is a check, not a converter. See `crosscheck-report.md`: **10 match, 1 mismatch (`h`: ALEPH-HETH vs HE), 3 with no entry in ours (ļ, ł, χ)**; 23 single letters have no Vyshantha entry at all. Recorded discrepancy: the header comment's DALETH row shows jeem (U+062C) while we map d/g/y to TOOTH (U+0639) — mapping **not** changed. Bug found: `f` maps to a newline. |
| **ParsiPy v0.1** (MIT) | nothing copied into the pipeline; its audit (`parsipy-audit.md`) is the reference | of the paper's 7 claims only 2 are fully implemented, 2 partial, 3 absent (no LSTM, no embedding, no Book Pahlavi output). Usable as a spelling cross-check later: `stems.csv` (6,924 stems) + emission table (7,260 rows). Warning: `oov_transliterate` raises `KeyError` on letters outside its 30-letter table. |
| **PahGen** (Parsig-English, HF) | **no data file committed** — licence undeclared | the 50-pair sample is read from outside the repo (`~/workspace/unified-sources-work/pahgen-sample.jsonl`) and only aggregate statistics are reported: **45/50 clean (90.0%), 8 gaps, all `č`**. The 'Parsig' column is Latin transliteration, not script, so this validates input handling, not rendering. |
| **KOSH / MPCD** | live API as the spelling authority behind `lexicon.json` (`ud` → M: `ʾwd`, N: `u`, 'and'; HTTP 200, no key) | handbooks have **no licence — no handbook images are copied**. |
| **Mehraban font** (v1.000, 322 glyphs) | the renderer's font; codepoints from `mapping.json` | **open licence conflict**: the repo `LICENSE` file says GPL-3.0 but the font's name table (ID 14) points to CC BY-ND 4.0 — recorded in `LICENSES.md`, unresolved. |

## Test results (measured 2026-12-03, nothing fudged)

| Test | Result |
|---|---|
| Converter v3 `--test` (v3test venv, uharfbuzz) | **105/105** |
| `test_unified.py` (`python3 -m unittest test_unified -v`) | **10/10** |
| Dēnkard VI opening, end to end | byte-identical to the converter alone; no `?`, no Latin left |
| Page-35 line 1 as SVG | 21 paths, **exactly 2** dots (hakarč, hēč), 0 `<text>` |
| Cross-check | runs; report records 10 match / 1 mismatch / 3 no-entry |
| `signs_to_mehraban` | `TOOTH` → U+0639, `WAW-NUN-AYIN-RESH` → U+0631 |
| `č` gap | `č` → `?` (ASCII U+003F); `--strict` exits 1 |
| PahGen validation | 45/50 clean (90.0%), 8 gaps, all `č` |
| `--ml` smoke (`kār`) | converts, 0 gaps (ML rewrote the word, lexicon kept `ud`) |
| `--tokenize` (`drwd`) | `103 3956 3945` |

## Pending user decisions (all: awaiting the user's decision)

| # | Decision | Current behaviour |
|---|---|---|
| 1 | Alias for `č` (→ `c`/sadhe?) | `č` is unknown → `?` (U+003F). Nothing added to `mapping.json`. |
| 2 | Sentence divider: U+003A or U+2026 | `.`/`,` render as U+003A (two stacked dots, approximation). U+2026 (…) has the right count but the wrong (horizontal) layout. The real mark is a three-dot triangle; Mehraban has no glyph for it. |
| 3 | Add `u` to the lexicon | word-initial *u* is written with the bare waw sign, except for lexicon entries. |
| 4 | Rule "r written with lamed" (from the Madan p. 35 print: `kʾl`, `klt`) | `r` maps to waw (U+0631) per MacKenzie/Pandey. The print contradicts this in at least those words; unclear whether it is a general rule or this print's convention. |

## Honest gaps (still open)

- **χ (x2)** has no font codepoint: `?` in Mehraban output, `LIGATURE-X2` in signs. Only Inscriptional/Psalter Pahlavi (~2,173 words) exist in Unicode at all.
- **Ligatures are font-limited**: Mehraban carries only ~9 Pahlavi ligature pairs; most joined combinations (e.g. kaph+waw in `kār`) are just positional forms side by side, so joined words render "weakly" — a font limit, not a converter bug.
- **Transcription mode is heuristic** (except lexicon words). The ML hybrid ceiling is **57.8%** (oracle ceiling 61.1% on the 90-word test); 70% is impossible with the current components.
- **The divider problem**: printed texts carry ~4–5 dividers where TITUS encodes 1–2; a faithful rendering needs divider positions read from the print and marked in the input.
- **OCR is not at threshold**: v1 reached 79.6% word accuracy on synthetic data but 1.7% on the real Madan print (scale ~2×, thicker letterforms); v2 (scale normalisation + diverse synthetic data) is in progress, threshold ~50% on real print.
- **Medial bare vowels in translit mode**: a bare `a` in translit input (e.g. `ha`) also yields `?` — the converter only writes maters word-initially.
- **Vyshantha `h` mismatch** and the **daleth/jeem** comment discrepancy are recorded, not resolved.
- **Mehraban licence conflict** (GPL-3.0 vs CC BY-ND 4.0) and **PahGen's undeclared licence** are open; nothing ships with the font bundled until the first is clarified.

## Files in this folder

| File | What it is |
|---|---|
| `unified_convert.py` | the orchestrator CLI (+ `signs_to_mehraban`) |
| `crosscheck_vyshantha.py` | Vyshantha ↔ mapping.json comparison (report only) |
| `crosscheck-report.md` | generated cross-check report |
| `validate_pahgen.py` | PahGen sample validation (reads the sample from outside the repo) |
| `test_unified.py` | 10 unified tests |
| `README.md` | this file |
| `LICENSES.md` | licence of every source, with links |
| `graph/` | Graphify knowledge graph of all components (see `graph/CONNECTIVITY.md`) |
