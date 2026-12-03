# pahlavi-toolkit — one central CLI for the Middle Persian Digital Writing Toolkit

Version 0.1.0 (P1, 2026-12-03). One entry point for the four toolkit
modules. The CLI is **coordination only**: it holds no converter,
reverse, OCR or normalization logic. Every subcommand runs the
existing module by subprocess (the same pattern as
`unified/unified_convert.py`) and only passes arguments through,
chains stages, and carries provenance.

**Nothing in `converter/`, `mapping.json`, `unified_convert.py` or the
modules was touched.** Architecture of the modules themselves lives in
`toolkit/ARCHITECTURE.md` (owned by another executor — not edited
here); this README documents only the CLI layer.

## Run it

```sh
cd 18_Raw_Pahlavi_Script/pahlavi-toolkit
python3 . convert input.txt --format svg     # or ./pahlavi-toolkit ...
python3 test_cli.py                          # 18 end-to-end tests
```

System `python3` (stdlib only) is enough for the CLI itself. The
modules pick their own interpreters internally: the SVG renderer runs
in the `v3test` venv (uharfbuzz) and the ML model in the `mp-lm` venv
(torch), both via `unified_convert.py` / `module_d_normalize.py`.
Interpreter paths are overridable with `UNIFIED_VENV_HOME`,
`UNIFIED_V3TEST_PY`, `UNIFIED_MP_LM_PY` (see `unified/README.md`).

## Subcommands

| Command | Module | What it does |
|---|---|---|
| `convert` | A (`unified/unified_convert.py`) | transliteration / transcription → Book Pahlavi (Mehraban text, signs, SVG, HTML, JSONL) |
| `reverse` | B (`toolkit/module_b_reverse.py`) | Book Pahlavi / sign names → ranked transliteration readings (JSONL; `certain` is always false) |
| `ocr` | C (`toolkit/module_c_ocr/status.py`) | reports the OCR verdict — **NO-GO**, exit code 3; never pretends OCR works |
| `normalize` | D (`toolkit/module_d_normalize.py`) | transcription → normalized Book Pahlavi spelling, JSONL with provenance |
| `pipeline` | D → [source exceptions] → A | normalize, then (with `--source`) source-specific spellings, then convert; provenance per stage |

Input is a file or `-` for stdin; output is stdout or `-o FILE` —
the same convention as the converter. Exit codes: 0 success; the
failing module's exit code otherwise; 3 for `ocr` (NO-GO is a property
of the OCR route, not a crash); 2 for CLI misuse / a missing module.

## Examples (all verified live)

```sh
# Module A — Denkard Book VI opening, and page-35 line 1 as SVG
pahlavi-toolkit convert denkard.txt
pahlavi-toolkit convert p35.txt --format svg
pahlavi-toolkit convert p35.txt --target signs

# Module B — round-trip through signs: convert to signs, read back
pahlavi-toolkit convert p35.txt --target signs > signs.txt
pahlavi-toolkit reverse --from-signs signs.txt
pahlavi-toolkit reverse manuscript.txt --source textbook-p35

# Module D — lexicon spellings (ud -> ʾwd, dād -> dʾd), no ML model
echo "ud dād kār" | pahlavi-toolkit normalize - --no-model

# Module C — honest NO-GO, exit code 3
pahlavi-toolkit ocr page.png; echo $?
# Module C — Manuscript OCR: NO-GO
#   best real-print word accuracy: 3.3% (CRNN v1, epoch 8: 5/151 words, Madan p. 7)
#   acceptance gate: ~50% word accuracy on a held-out real-print page
#   ...plus the three unblockers (see toolkit/module_c_ocr/CONTRACT.md)

# Pipeline — normalize -> source spellings -> convert, with provenance
pahlavi-toolkit pipeline p35.txt --source textbook-p35 --no-model
pahlavi-toolkit pipeline denkard.txt --no-model --report   # provenance JSON to stderr
pahlavi-toolkit pipeline p35.txt --source textbook-p35 --no-model \
    --provenance prov.json -o out.txt
```

`--normalize-c` adds the opt-in P0-1 first stage (č → c, lossy,
reported by `unified/normalize_input.py`); without it, č stays
un-normalized and the converter renders it as `?`, exactly as before.
`--source` applies `unified/source_exceptions.py` (P0-4), e.g.
`textbook-p35` rewrites kār → kʾl and kart → klt before converting.

## Pipeline and provenance

`pipeline` chains, by subprocess, in temp files (cleaned up after):

1. *(opt-in `--normalize-c`)* `unified/normalize_input.py --report`
2. `toolkit/module_d_normalize.py` → JSONL; the CLI parses that
   documented JSONL format only (word order preserved, words joined
   with single spaces) to build the plain spelling text — it does not
   re-implement any normalization.
3. *(with `--source`)* `unified/source_exceptions.py` (stdout-captured;
   it has no `-o` option).
4. `unified/unified_convert.py --mode transcription` → the final
   output (stdout or `-o`).

The provenance record (`--report` to stderr, `--provenance FILE` as
JSON) contains the pipeline shape, one entry per stage (stage name,
command, exit code), the `--source` id, and Module D's per-word
provenance records verbatim.

## Known differences (honest, by construction)

- `pipeline` output is **not** identical to `convert` on the same
  input: the normalize stage first rewrites each word to its Book
  Pahlavi spelling (lexicon → model → heuristic), so e.g. the page-35
  line renders `hēč` as `?` through the pipeline (the heuristic has no
  spelling for it) while direct `convert` renders it. That is the
  pipeline's documented purpose, not a CLI bug.
- `reverse` readings are ambiguous by construction (`certain` is
  always false); `ocr` has no working model at all (see CONTRACT.md).

## Files

```
pahlavi-toolkit/
  __main__.py        entry point (python3 pahlavi-toolkit ...)
  cli.py             argument parsing + subprocess delegation + pipeline
  pahlavi-toolkit    launcher script (./pahlavi-toolkit ...)
  test_cli.py        18 end-to-end tests (system python3, --no-model)
  README.md          this file
```
