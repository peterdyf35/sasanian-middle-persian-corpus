# Middle Persian Digital Writing Toolkit

The four modules of `ARCHITECTURE.md` (v0.1, 2026-12-03). Module A
already exists (converter v3 + `unified/` + SVG renderer); this
directory holds Modules B, C and D, their tests, and this overview.

The user's converter v3 (`converter/`) is never modified and never
re-implemented: Modules B and D call it only by subprocess (D), or
invert its `mapping.json` at runtime (B).

## Module A — Transliteration → Book Pahlavi (exists, preserved)

`converter/translit_to_book_pahlavi.py` (tests 105/105) +
`unified/unified_convert.py` (tests 11/11) +
`svg-renderer/render_svg.py` (tests 6/6). Not in this directory.

## Module B — Book Pahlavi → Transliteration (`module_b_reverse.py`)

Reads Mehraban text (file/stdin) or sign names (`--from-signs`) and
offers ranked transliteration readings per word, as JSONL:

    {"input": ..., "candidates": [...], "certain": false,
     "truncated": bool, "provenance": [...]}

`certain` is **always false**. The ambiguity table is built at runtime
by inverting `converter/mapping.json` (never a second hardcoded
table). Huzwaresh readings come from
`ml-spelling/huzwaresh-lexicon.json` (21 entries); with
`--source <id>` source-specific readings come from
`unified/source_exceptions.json` (optional — if the file is not built
yet, source readings are skipped gracefully; an unknown id in an
existing file exits 2).

Ranking: (1) attested in the converter/huzwaresh lexicon or source
exceptions; (2) attested historical spelling (KOSH M, `kosh-m.txt`,
page-35 print spellings) or a TITUS corpus skeleton; (3) mapping
order. No frequency table exists in the repo, so rank (2) is corpus
membership + TITUS frequency, not a measured per-letter frequency.
Candidates are CONSTRUCTED by rank (attested spellings checked letter
by letter; TITUS skeletons found by walking a skeleton trie), because
blind enumeration of a long word's combinations (āfrīgānīh: 23,520)
can stop at the cap before the true reading is generated. Within rank
(2), skeletons needing fewer mater vowels come first, then higher
TITUS frequency. Mater readings apply to any sign (an attached part
restarts the word, so a medial sign can carry a part-initial mater,
e.g. the `iz` of `mazdēsnān-iz`); they are flagged `mater` in
provenance. When the whole candidate list fits the cap of 8 it is
emitted in mapping order with attested readings appended.

    python3 module_b_reverse.py in.txt
    echo "..." | python3 module_b_reverse.py -
    python3 module_b_reverse.py --from-signs signs.txt
    python3 module_b_reverse.py in.txt --source textbook-p35

## Module C — Manuscript Image → OCR → Transcription (contract only)

**Status: NO-GO for the pure-Mehraban route (final, 2026-12-03).**
See `module_c_ocr/CONTRACT.md` and run `module_c_ocr/status.py` for
the verdict and the numbers. Best real-print word accuracy across
five checkpoints is **3.3%** (v1 ep8), against a ~50% gate; root cause
is typeface shape, not scale (the print's tooth is a U-bowl,
Mehraban's is a hook). No OCR code exists here and none will be
written until the gate is met. Unblockers, in order: (1) labelled
real-print words by a human reader + fine-tuning; (2) the Ham-dibrih
font if it ever becomes downloadable; (3) a line-level CRNN + TITUS
language model.

    python3 module_c_ocr/status.py

## Module D — Transcription → Normalization → Book Pahlavi (`module_d_normalize.py`)

Normalizes each transcription word to its Book Pahlavi spelling, with
provenance, as JSONL:

    {"input": ..., "output_spelling": ..., "source": "lexicon|model|heuristic",
     "confidence": ..., "uncertain": bool,
     "provenance": {"rule_or_entry": ..., "source_ref": ...}}

Pipeline per word: (1) lexicon — `converter/lexicon.json` +
`ml-spelling/huzwaresh-lexicon.json` (attested; confidence 1.0,
uncertain false); (2) ML model v3 — `ml-spelling/predict_v3.py` via
subprocess (E2 copy checkpoint, beam search); (3) heuristic —
converter v3 auto mode via subprocess (`--target signs`), the spelling
being the primary-letter reconstruction of the sign sequence
(TOOTH → d, WAW-NUN-AYIN-RESH → w, ...). The model is only asked for
vowel-bearing words, mirroring `unified_convert.py`'s `ml_rewrite`;
a failed model call warns and falls back to the heuristic; `--no-model`
skips step (2). Heuristic fallback is always `uncertain: true`.
Model outputs are also `uncertain: true`: `predict_v3.py` emits no
logprob, so the dev-tuned threshold (-0.5 avg logprob/token,
`REPORT.md:383`) cannot be applied through the prescribed interface,
and `confidence` is null for them. Malformed model spellings (e.g.
beam `šnʾy-` with a trailing hyphen) are rejected and fall through
to the heuristic, never silently repaired.

    python3 module_d_normalize.py in.txt
    echo "ud dād kār" | python3 module_d_normalize.py -
    python3 module_d_normalize.py in.txt --no-model

## Tests

    ~/workspace/venvs/v3test/bin/python test_toolkit.py

17 tests, all passing (2026-12-03, ~15 s): B — Dēnkard VI opening
round-trip (consonantal skeleton among the candidates), page-35 line 1
exact-spelling round-trip, TOOTH alone → [d, g, y, δ] with no single
answer, CLI JSONL shape, `--source` graceful without the exceptions
file and working with a fixture; D — `ud` → `ʾwd`, `dād` → `dʾd`,
`kē` → `ky` via the huzwaresh lexicon, full Dēnkard sentence run with
provenance per word, heuristic fallback flagged uncertain (via
`--no-model` and via a broken model interpreter); C — status prints
NO-GO + the AUDIT.md §5 numbers and contains no OCR code.

The 90-word seq2seq test set is never used here (no training, no
selection on it). Existing converter/unified/svg suites were not run
(they belong to the parallel executors) and no file outside `toolkit/`
was modified.
