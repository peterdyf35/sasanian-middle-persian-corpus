# Middle Persian Digital Writing Toolkit — Architecture

**Status:** v0.1 design (2026-12-03). Implements the user's four P0 decisions
(document `-__-__T-ba2fec7e.md`) and the four-module toolkit strategy.
**Not a font converter anymore:** this is a computational-linguistics tool.
PahGen is an auxiliary NLP resource, not the final authority on Pahlavi
spelling. The final authority is attested historical spelling (KOSH/MPCD
dictionary evidence, printed editions such as Madan 1911, the page-35
textbook print).

## Principles (all binding)

1. **The user's converter v3 is preserved untouched** (`converter/`).
   New work lives in `unified/` (orchestrator + stages) and `toolkit/`
   (modules). The converter is only ever called by subprocess.
2. **Provenance on every output.** Each output carries: source, conversion
   rule, and uncertainties. Model guesses are never mixed with attested
   historical readings.
3. **Unknown characters are never silently dropped.** They are reported
   (as `?`, ASCII U+003F) and counted.
4. **Linguistic ambiguity is shown as multiple readings**, never as one
   certain answer — above all in the reverse direction (Module B).
5. **OCR is independent of the text-conversion engine** (Module C).
6. **Validation uses real, documented historical samples**: the Dēnkard VI
   opening sentence, page-35 line 1 (exact spelling), KOSH pairs.
7. **No unresolved spelling rule is applied on the agent's own initiative.**
   Every exception carries its source.

## Evidence notes (verified 2026-12-03)

- Hybrid v3 **52/90 = 57.8%** is supported: `ml-spelling/ensemble_v3_results.json`
  exists and `ml-spelling/REPORT.md:354,383,449` records it. (An audit
  that reported it "not found" searched for a differently named file.)
- `ml-spelling/ocr/AUDIT.md` has §§1–5 only (no §6); the final NO-GO
  verdict is in §5.
- `UNIFIED_WORK_DIR` is read only by `unified/crosscheck_vyshantha.py`
  and `unified/validate_pahgen.py`, **not** by `unified_convert.py`;
  `unified/README.md` previously listed all four env vars together, which
  was misleading — fixed in the Windows work below.

## Module A — Transliteration → Book Pahlavi (EXISTS, preserved)

- **Components:** converter v3 (`converter/translit_to_book_pahlavi.py`,
  tests 105/105 with uharfbuzz) + orchestrator
  (`unified/unified_convert.py`, tests 11/11) + SVG renderer
  (`svg-renderer/render_svg.py`, tests 6/6).
- **Input:** MacKenzie/TITUS transliteration (auto), transcription with M
  spelling, sign names (`--from-signs`), Mehraban codepoints (SVG direct).
- **Output:** Mehraban text (txt), signs, font-independent SVG, HTML,
  JSONL, `--report`, token IDs (`--tokenize`).
- **Contract:** letter-for-letter in `--mode translit`; transcription
  consults `converter/lexicon.json` first, then heuristic; forced translit
  **never** uses the lexicon (proven by test). Unknown letters → `?` and
  are reported, never dropped.
- **Status:** working. Known gaps: χ (x2) has no codepoint (gap, `?`);
  font ligatures limited (~9 pairs); sentence divider has no exact font
  glyph (see P0-2).

## P0 decisions (user's orders, 2026-12-03) — implementation contracts

### P0-1 — č: NO global alias; optional independent normalization

- `converter/mapping.json` is **not** changed. No `č → c` alias anywhere
  in the converter.
- New stage `unified/normalize_input.py` (standalone CLI + importable
  function): `normalize_pahgen(text)` → `(normalized_text, replacements)`.
  Each replacement records `{char: "č", position, replacement: "c",
  lossy: true}`. Only `č → c` for now (ǰ → j is **not** included —
  no decision exists for it).
- The original character is preserved in the report; every lossy
  conversion is logged. Default behaviour (no flag) is unchanged:
  `č` → `?`.
- `unified/validate_pahgen.py` may call this stage (opt-in flag) for
  PahGen compatibility.
- **Tests:** default off (`hakarč` → `?`); flag on (`hakarč` converts,
  no `?`); report lists the original char and its position.

### P0-2 — Sentence divider: U+003A stays the text fallback; real display is SVG

- Text output keeps **U+003A** as the fallback. **U+2026 is NOT used**
  as the main replacement (three horizontal dots ≠ the triangular mark).
- Independent identifier: **`DIVIDER-SENTENCE-END`** (signs layer).
  New stage `unified/divider.py` post-processes signs output: whatever
  token the converter emits for U+003A (probe it empirically with
  `--target signs` on `.` input) is mapped to `DIVIDER-SENTENCE-END`.
- SVG: `svg-renderer/render_svg.py` draws the mark directly. When the
  input contains U+003A, instead of the font's colon glyph it draws **three
  filled ellipses in a triangle (two above, one below)** at the glyph's
  advance position. Geometry: measure the font's U+003A glyph bounds and
  place the top pair at the upper dot's centre and the bottom dot at the
  lower dot's centre; ellipse radii default to the tcheh-dot values
  (`dot_rx=0.085em`, `dot_ry=0.07em`), overridable with
  `--divider-rx` / `--divider-ry`. Flag `--no-divider-triangle` restores
  the font glyph. Default is ON (faithful display is the renderer's job).
- `mapping.json` `divider_marks` stays documentation-only (no codepoint
  mapping added).
- **Tests:** SVG of text containing a divider has a `<g class="divider">`
  with exactly 3 ellipses; text output still U+003A; `--no-divider-triangle`
  restores the font path; signs output contains `DIVIDER-SENTENCE-END`;
  existing SVG tests (6/6) and unified tests stay green.

### P0-3 — u: transcription-mode alias to the `ud` lexicon entry

- Add **one entry** to `converter/lexicon.json` (`entries`):
  key `"u"`, spelling `ʾwd`, gloss `"and — transcription input form
  of 'ud'"`, source `"KOSH/MPCD dictionary, entry 'ud' (id
  8b2ad0edae21f9cd360cba69cb5bcc1af815a362), trcEvid M: ʾwd — 'u' is a
  transcription-mode input alias of entry 'ud', not a separate lemma"`.
- This is the **only** permitted change inside `converter/` in this task.
  The loader already requires `spelling` + `source` per entry; match the
  existing schema exactly (`gloss` + `source` + `spelling`).
- Behaviour: transcription/auto mode — word `u` → `ʾwd` (lexicon hit).
  Forced `--mode translit` — `u` → `?` (a vowel letter; lexicon is never
  consulted). Prove both with tests.
- No general rule for all u-initial words is created.
- **Tests:** converter suite stays 105/105 (run with the v3test venv
  python, `~/workspace/venvs/v3test/bin/python`); new converter test for
  the alias + the translit-mode exclusion; unified test: the kart sentence
  `kart girān a-dātihā bār u framut saxt kār` in auto mode renders `u`
  as `ʾwd` (signs ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH — the converter's
  sign name for ʾ is `aleph-heth`, measured 2026-12-03).

### P0-4 — r with lamed: NO general rule; source-dependent exceptions

- The general rule is unchanged: `r` → waw (reh U+0631), per
  MacKenzie/Pandey.
- New registry `unified/source_exceptions.json` + stage
  `unified/source_exceptions.py` (standalone CLI + importable function).
  Registry format:
  `{source_id, source_ref (full citation), entries: [{reading, written,
  attestation: {page, sentence, layer}}]}`.
- First registered source: **`textbook-p35`** — "Middle Persian teaching
  book, p. 35, header «جمله» (pre-MacKenzie transliteration system;
  title/author unknown — do not attribute)". Entries (verified against
  the original image `~/workspace/telegram-bot/media/287167861.jpg` and
  the user's three-layer report
  `~/workspace/telegram-bot/media/287167862.md`):
  - reading `kār` → written `kʾl` (sentence 1, layer الف:
    `hklc · ʾyc · kʾl · Y · nywk · Lʾ · klt`).
  - reading `kart` → written `klt` (sentences 1–5, layer الف; `kart`
    is written `klt` in all five narrative sentences, huzwāresh OBYDWN
    is not used).
- **Precision note:** these are attested in the page-35 textbook print,
  **not** in Madan 1911. The registry records the actual source; a
  `madan-1911` source may be added later only with its own page/line
  evidence. Do not relabel the source.
- Behaviour: a preprocessing stage maps reading → written spelling for
  words registered under the selected source (the written spelling is
  then converted letter-for-letter in translit mode). The stage emits a
  mapping report `{word, reading, written, source, source_ref}`.
  **Reading and written form are preserved separately**: the rendered
  output shows the written form (faithful to the print); the report /
  JSONL carries both reading and written form plus the source ref.
  Default (no `--source`) behaviour is unchanged.
- **Tests:** default `kār`/`kart` → heuristic output (record what it is,
  do not assume); with `--source textbook-p35`, `kār` → signs
  KAPH+ALEPH-HETH+LAMEDH (`kʾl`), `kart` → KAPH+LAMEDH+TAW (`klt`);
  report/JSONL contain both forms + source ref; unknown `--source` id
  exits with an error (exit code 2).

## Module B — Book Pahlavi → Transliteration (NEW; reverse)

- **File:** `toolkit/module_b_reverse.py` (standalone CLI + importable).
- **Input:** Mehraban text (file/stdin) or sign names
  (`--from-signs`, space-separated, same names as the converter's
  `--target signs`).
- **Ambiguity table:** derived at runtime by **inverting
  `converter/mapping.json`** (never a second hardcoded table — the
  mapping stays the single source of truth). Per-sign candidates include:
  TOOTH → d / g / y / δ; WAW-NUN-AYIN-RESH → w / r / n / ʿ / v;
  ALEPH-HETH → ʾ / ḥ (plus word-initial mater readings a / ā / e / ē /
  i / ī / o / ō / u / ū, flagged `mater`); SADHE → c / ṣ; and the rest
  per the inverted table. Vowel matres dropped by the forward heuristic
  cannot be recovered — the module says so in its output.
- **Huzwāresh readings:** when a sign sequence matches a
  `ml-spelling/huzwaresh-lexicon.json` entry (21 entries, e.g. Lʾ → nē,
  PWN → pad, W → u/ud, Y → ī, MNW → kē, ZK → ān), offer the attested
  reading with provenance `huzwaresh-lexicon`.
- **Source readings:** with `--source <id>`, include readings from
  `unified/source_exceptions.json` (e.g. written `klt` → reading `kart`
  when source is `textbook-p35`, provenance `source-exception
  textbook-p35`). The exceptions file is optional — if missing, skip
  source readings gracefully.
- **Output (JSONL per word):** `{input, candidates: [ranked readings],
  certain: false, truncated: bool, provenance: [...]}`. `certain` is
  **always false** — the reverse direction never claims a single certain
  recovery. Candidates are capped at 8 per word, ranked: (1) lexicon /
  huzwāresh-attested, (2) heuristic frequency; `truncated: true` when
  more exist.
- **Confidence split (2026-12-03):** `source_validity` and
  `interpretation_confidence` are SEPARATE levels on every candidate
  in `provenance` (the top-level record shape is unchanged).
  `source_validity` is `"attested"` when the reading is documented
  (converter/huzwaresh lexicon, source exception, attested historical
  spelling) and `"inferred"` otherwise (TITUS skeleton, bare inverted
  mapping). `interpretation_confidence` is a number in (0, 1), NEVER
  1.0: base by provenance kind — 0.8 lexicon / source-exception, 0.7
  attested spelling, 0.5 corpus skeleton, 0.3 bare inverted mapping —
  minus 0.02 per rank position, floored at 0.10. A lexicon entry's high
  validity is about the source being documented, never a claim that
  this reading is certainly right in context. The values are an ordinal
  heuristic, not a calibrated probability. (Module D keeps its own
  `confidence: 1.0` for lexicon entries — the split is applied in B
  only; D is a separate executor's work.)
- **Quantitative evaluation (2026-12-03, `toolkit/evaluate_b.py`,
  set `toolkit/b-eval-set.jsonl`, results
  `toolkit/b-eval-results.json`):** 833 items — Dēnkard VI opening (17),
  page-35 line 1 exact spelling (7), KOSH train pairs (809). The
  90-word seq2seq test set is never used; 13 items are flagged
  `overlaps_seq2seq_test` and excluded from the headline numbers
  (denkard-17 "dād", plus 12 KOSH pairs sharing a dictionary entry —
  same lemma, different form — with a test word). 32 KOSH items fail
  forward (č/ǰ/γ have no codepoint) and are excluded from scoring.
  On the 788 scored items, the CORRECT transliteration: rank-1 **1.5%**,
  top-3 **2.5%**, MRR **0.022**, in-list **4.1%**. The consonantal
  skeleton instead: rank-1 **47.7%**, top-3 **77.3%**, MRR **0.631**,
  in-list **89.6%**. Per group — denkard (n=16): exact rank-1 6.2%,
  skeleton rank-1 62.5%, skeleton in-list 100%; page35 (n=7, translit
  mode preserves the exact spelling): exact rank-1 85.7%, top-3 100%,
  MRR 0.905; kosh-train (n=765): exact rank-1 0.7%, in-list 2.5%,
  skeleton rank-1 47.1%, top-3 77.2%. Mean candidates 7.62, truncated
  86.3%.
- **Honest weakness (measured, not a ranking bug):** the exact reading
  is almost never recoverable, because the forward heuristic drops the
  vowel matres — e.g. kār → kw signs can never yield "kār" again, and
  only 19/765 KOSH-train readings are even in the emitted list. What
  ranking can affect is the skeleton order, and there the binding
  weaknesses are structural: (a) any rank-1 attested spelling of
  ANOTHER word outranks all rank-2 skeletons (e.g. dēn signs → "ēn",
  a mater reading of a different word, ahead of consonantal "dn" at
  rank 6); (b) the small-word path emits pure mapping order with
  attested readings appended, so a mater reading such as ī sits last
  (rank 8 of 8) and page-35 "Y" sits at rank 3. Two within-rank-1
  orderings were tried and both measured neutral (skeleton rank-1
  47.8% → 47.9%) and were reverted: TITUS skeleton frequency, and
  fewest maters then frequency. The phased ranking for the small-word
  path was then implemented as the opt-in `experimental-v2` strategy
  (not the default) and measured in the A/B below; the rank-1/rank-2
  merge was considered and REJECTED (condition 8, see below).
- **Ranking A/B experiment (2026-12-03, phase 2; harness
  `toolkit/evaluate_b_ab.py`, results
  `toolkit/b-eval-ab-results.json`, tests
  `toolkit/test_evaluate_b_ab.py` 5/5):** both strategies
  (`baseline` = the default above; `experimental-v2` = the staged
  construction applied to small words too, + TITUS-frequency order
  inside rank 1) were run with the UNCHANGED `evaluate_b.evaluate`
  on both sets — the main set (833 items) and the independent
  held-out OpenAMPD set (202 items, zero word overlap with the main
  set). MRR in the table is the exact MRR; skeleton MRR is an extra
  column. Deltas are experimental-v2 minus baseline.

  | metric (main, n=788 scored) | baseline | experimental-v2 | delta |
  |---|---|---|---|
  | Exact rank-1 | 1.52% | 2.16% | +0.64pp |
  | Exact top-3 | 2.54% | 3.17% | +0.63pp |
  | Exact in-list | 4.06% | 4.06% | 0 |
  | Skeleton rank-1 | 47.72% | 50.38% | +2.66pp |
  | Skeleton top-3 | 77.28% | 77.92% | +0.64pp |
  | Exact MRR | 0.022 | 0.028 | +0.006 |
  | Skeleton MRR | 0.631 | 0.647 | +0.016 |
  | Candidate truncation rate | 86.29% | 86.29% | 0 |
  | Mean candidates | 7.62 | 7.62 | 0 |

  | metric (held-out, n=186 scored) | baseline | experimental-v2 | delta |
  |---|---|---|---|
  | Exact rank-1 | 2.15% | 2.15% | 0 |
  | Exact top-3 | 2.69% | 2.69% | 0 |
  | Exact in-list | 2.69% | 2.69% | 0 |
  | Skeleton rank-1 | 36.02% | 37.10% | +1.08pp |
  | Skeleton top-3 | 61.83% | 61.83% | 0 |
  | Exact MRR | 0.023 | 0.023 | 0 |
  | Skeleton MRR | 0.492 | 0.498 | +0.006 |
  | Candidate truncation rate | 90.32% | 90.32% | 0 |
  | Mean candidates | 7.66 | 7.66 | 0 |

  Forward-failed / flagged-excluded are identical for both
  strategies (main 32 / 13; held-out 10 / 6) — the forward step and
  the exclusions are strategy-independent.
- **In-list ceiling (ranking only; candidate generation untouched):**
  the exact in-list rate is the highest exact rank-1 any ranking of
  the current candidate lists can reach. Main set: **4.06%** for both
  strategies — so the maximum rank-1 gain ranking alone can still
  deliver is 2.54pp over baseline (1.90pp over experimental-v2).
  Held-out: **2.69%** for both — max remaining gain 0.54pp. The
  exact scores are ceiling-bound, not ranking-bound: no reordering
  can lift exact rank-1 past ~4% / ~3% without generating better
  candidates first.
- **Verdict:** experimental-v2 is a small, consistent improvement on
  the main set (every metric ≥ baseline, none worse) and essentially
  neutral on the held-out set (only skeleton rank-1 +1.08pp and
  skeleton MRR +0.006 move; all exact metrics identical). The gain
  is real but small in absolute terms, and it does not generalise
  beyond the skeleton ordering on unseen words. **No default was
  changed** (conditions 1 and 9): `baseline` remains the default
  ranking strategy in `module_b_reverse.py` and in the unified CLI;
  experimental-v2 is opt-in only (`--ranking-strategy
  experimental-v2`, also wired into `pahlavi-toolkit reverse`).
- **Provenance-kind note (condition 8):** the staged small-word path
  now computes rank 1 where the baseline small-word path never did,
  so the rank-1 candidate's kind moves from inferred to
  attested-spelling for **22 words** on the main set (of 801
  reversed; 3 on held-out, of 192) — **never the reverse** (0
  downgrades on either set). Counting any position in the emitted
  list, not just rank 1, the upgrade touches **34 words** on the
  main set (3 on held-out). The other 25 rank-1 kind changes on the
  main set are also moves toward more documented kinds
  (inverted-mapping → corpus-skeleton 12, corpus-skeleton →
  huzwaresh-lexicon 11, inverted-mapping → huzwaresh-lexicon 2).
  The kind-derivation rule itself is unchanged; the staged path
  simply applies it where the baseline path skipped it.
- **Rank-1/rank-2 merge: REJECTED (condition 8).** Ordering attested
  spellings and TITUS skeletons together by frequency was considered
  and NOT implemented: it would let an inferred corpus skeleton
  outrank a documented spelling on frequency alone. Tiers stay
  strictly ordered rank 0 > rank 1 > rank 2 > rank 3 in both
  strategies; frequency only orders WITHIN a tier.
- **Next work (NOT done in this round):** the user's long-term
  priority for Module B is (a) recovering the vowel matres the
  forward heuristic drops — the structural cause of the ~4% exact
  ceiling — and (b) growing the documented lexicon (attested
  spellings with sources), which is what rank 1 is built from. Both
  are data work, not ranking work, and neither was attempted here:
  this round was ranking-only (condition 7).
- **Experiment conditions (all 9 met):** (1) default behaviour
  unchanged — baseline is still the default everywhere, and the A/B
  harness changes nothing; (2) evaluation via the existing
  `evaluate_b.evaluate`, unmodified; (3) the experimental strategy is
  a separate, opt-in code path (`strategy="experimental-v2"`); (4)
  all seven metrics reported per strategy per set, plus skeleton MRR
  as an extra column; (5) `b-eval-set.jsonl` untouched, no data or
  metric tampering (the harness only reads the sets); (6) the
  independent OpenAMPD held-out set used in the A/B; (7) ranking
  only — candidate generation is identical in both strategies; (8)
  provenance and source validity preserved — tiers strictly ordered,
  rank-1/rank-2 merge rejected, kind changes only ever toward more
  documented kinds, 0 downgrades; (9) no change to any default,
  whatever the A/B outcome.
- **Caveat:** B's rank-1 attested-spelling list is built from the same
  KOSH M spellings the eval set draws on, so the KOSH skeleton scores
  partly measure that construction working, not generalisation. The
  exact-reading scores are the informative ones.
- **Tests:** round-trip on the Dēnkard VI opening sentence (forward auto
  → reverse): the consonantal skeleton of each original word must appear
  among the candidates. Exact-spelling round-trip on page-35 line 1
  (translit-mode input `hklc ʾyc kʾl Y nywk Lʾ klt` → forward → reverse):
  the exact sign spellings must appear among the candidates. Unit test:
  TOOTH alone → all four candidates [d, g, y, δ], no single answer.
  `toolkit/test_b_evaluation.py` (20 tests): metric unit tests, eval-set
  integrity (833 items, no test-set word, 13 flagged), a live small
  eval subset, and the confidence split (lexicon reading attested with
  confidence < 1.0; no candidate ever reaches 1.0; CLI record shape
  unchanged).

## Module C — Manuscript Image → OCR → Transcription (CONTRACT ONLY)

- **Files:** `toolkit/module_c_ocr/CONTRACT.md` (the contract) +
  `toolkit/module_c_ocr/status.py` (prints the verdict; contains no
  OCR code that pretends to work).
- **Honest status: NO-GO for the pure-Mehraban route** (verified in
  `ml-spelling/ocr/AUDIT.md` §5, commit `bf2c7ff`). Synthetic data works
  (CRNN v1 79.6% word-acc, v2 51.2% at epoch 6) but real Madan print does
  not transfer: best real-print word-acc across five checkpoints is
  **3.3%** (v1 ep8 3.3%, v1 ep16 1.7%, v2 ep2 2.3%, v2 ep4 0.0%,
  v2 ep6 1.2%), while ~50% is needed before any pair extraction.
  Root cause (measured): **typeface shape, not scale** — the lone tooth
  (ī) is a U-bowl in print but a hook in Mehraban; the model splits each
  print letter into 2–3 letters. Page-7 ↔ TITUS alignment is also
  unsolved. No pairs were extracted; no v4 model exists.
- **Interface (defined, not implemented):** input = manuscript page image
  (PNG/JPG, ≥300 DPI, Book Pahlavi print); output = JSONL
  `{page, line, word_index, bbox, transcription, confidence, provenance}`.
  Acceptance gate: ≥~50% word-acc on a held-out real-print page before
  any extraction.
- **Unblockers, in order:** (1) labelling a few hundred real-print words
  by someone who reads Pahlavi (with page/line/word provenance) +
  fine-tuning — this is the user's time, not agent time; (2) the
  Ham-dibrih font if it ever becomes downloadable (currently not
  downloadable); (3) line-level CRNN + a TITUS language model.
- **Seed data already on disk:** `ml-spelling/ocr/print-ubowls/` (17 real
  U-bowls + 20 dividers, Madan pp. 8–12) for future fine-tuning.
- **Independence:** this module shares no code with the text-conversion
  engine; it only consumes its outputs as reference data.

## Module D — Transcription → Normalization → Book Pahlavi (NEW)

- **File:** `toolkit/module_d_normalize.py` (standalone CLI + importable).
- **Pipeline (per word, in order):** (1) lexicon — converter
  `lexicon.json` + `ml-spelling/huzwaresh-lexicon.json` (attested);
  (2) ML model v3 — `ml-spelling/predict_v3.py` via subprocess (E2
  copy checkpoint; beam search); (3) heuristic — converter auto mode.
  Reuse the existing `--ml` machinery of `unified_convert.py` by
  subprocess; do **not** re-implement the model call or the converter.
- **Output (JSONL per word):** `{input, output_spelling,
  source: lexicon | model | heuristic, confidence (model logprob when
  applicable), uncertain: bool, provenance: {rule_or_entry, source_ref}}`.
  Lexicon hits are `attested` (not guessed). Heuristic fallback is
  **always** `uncertain: true`. Model output below the dev-tuned
  threshold is `uncertain: true`.
- **Tests:** `ud` → `ʾwd` via lexicon with source; `dād` → `dʾd`;
  `kē` via the huzwāresh lexicon; full Dēnkard sentence run produces a
  provenance record for every word; heuristic fallback is flagged
  uncertain.

## Provenance matrix

| Output | Source | Rule | Uncertain when |
|---|---|---|---|
| A: Mehraban text / signs | converter v3 table (Pandey/MacKenzie) | table + lexicon + heuristic | gap `?`, heuristic mater drop, lossy normalization |
| A: SVG | Mehraban outlines + drawn marks | HarfBuzz shaping (v1) + drawn tcheh dot / divider triangle | form selection still from font shaping (v2 = own joining rules) |
| B: reverse candidates | inverted mapping.json + huzwaresh lexicon + source exceptions | ambiguity enumeration | always (`certain: false`) |
| C: OCR transcription | — (not implemented) | — | NO-GO; see CONTRACT.md |
| D: normalized spelling | lexicon (attested) / model v3 / heuristic | lexicon → model → heuristic | heuristic fallback; model below threshold |

## Windows / install / environment variables

- Interpreter resolution (in `toolkit/_paths.py`, the single source of
  truth — imported by `unified/unified_convert.py` and by
  `toolkit/module_d_normalize.py`; toolkit never imports unified, so
  there is no cycle): helper
  `python_in_venv(venv_home, name, platform=sys.platform)` —
  `win32` → `<venv>/Scripts/python.exe`, POSIX → `<venv>/bin/python`.
  Absolute env overrides always win:
  `UNIFIED_V3TEST_PY`, `UNIFIED_MP_LM_PY` (interpreter paths);
  `UNIFIED_VENV_HOME` (venv root — `V3TEST_PY`/`MP_LM_PY` derive from it
  unless overridden individually).
- `UNIFIED_WORK_DIR` is read only by `unified/crosscheck_vyshantha.py`
  and `unified/validate_pahgen.py` (work dir for source staging), **not**
  by `unified_convert.py`. The README must document each variable next
  to the script that reads it.
- **Tests (all env vars, not just the two interpreters):**
  (i) existing override test for `UNIFIED_V3TEST_PY`/`UNIFIED_MP_LM_PY`;
  (ii) new test for `UNIFIED_VENV_HOME` derivation;
  (iii) new test for `UNIFIED_WORK_DIR` in the two scripts that read it;
  (iv) Windows-layout test: resolver with `platform="win32"` returns
  `Scripts/python.exe` (no Windows machine needed — inject the platform).
- Dependencies / licences (see `unified/LICENSES.md`): Mehraban font has
  an **open conflict** (repo LICENSE says GPL-3.0, font name table says
  CC BY-ND 4.0) — do not ship anything bundling the font until clarified.
  PahGen has no stated licence; MPCD API has no official usage licence.
  PahGen data files are **not** committed to the public repo.

## Testing strategy

- Existing suites stay green: converter 105/105 (v3test venv python),
  unified 11/11 (+ new tests), svg-renderer 6/6.
- Every P0 item has its own tests (see the P0 contracts above).
- Validation corpus (real, documented): Dēnkard VI opening sentence;
  page-35 line 1 exact spelling (`hklc ʾyc kʾl Y nywk Lʾ klt`);
  KOSH pairs (`ud`→`ʾwd`, `dād`→`dʾd`, `mard`→`m(y)rd`).
- Never train or select on the 90-word seq2seq test set.

## File layout

```
18_Raw_Pahlavi_Script/
  converter/                  # user's v3 — DO NOT TOUCH (except lexicon.json +1 entry, P0-3)
  unified/                    # orchestrator + stages
    unified_convert.py        # module A orchestrator (Windows helper here)
    normalize_input.py        # P0-1 č normalization (NEW)
    divider.py                # P0-2 DIVIDER-SENTENCE-END (NEW)
    source_exceptions.json    # P0-4 registry (NEW)
    source_exceptions.py      # P0-4 stage (NEW)
    test_*.py                 # per-stage tests (NEW)
  svg-renderer/               # divider triangle drawing (P0-2) — our code
  toolkit/                    # this toolkit
    ARCHITECTURE.md           # this file
    module_b_reverse.py       # Module B (NEW)
    module_d_normalize.py     # Module D (NEW)
    module_c_ocr/             # Module C: CONTRACT.md + status.py (NEW)
    test_toolkit.py           # toolkit tests (NEW)
    README.md                 # toolkit overview (NEW)
  ml-spelling/                # model v3, huzwaresh lexicon, OCR audit
```

## Honest gaps (still open after this task)

- χ (x2) has no codepoint; the SVG renderer does not draw it yet.
- Font ligatures limited (~9 pairs); joined rendering still "weak" for
  most combinations — the user's core complaint, unsolved by this task.
- Model spelling ceiling: hybrid 52/90 = 57.8%, oracle 61.1% — 70% is
  impossible with current components (OCR NO-GO removes the data lever).
- Reverse direction can never be certain; candidate lists explode for
  long words (capped at 8, flagged truncated).
- Windows support is tested via injected-platform unit tests only — no
  real Windows run has happened.
- The four pending decisions from before (č alias, divider codepoint,
  `u` in lexicon, r-with-lamed) are now decided by this task's P0
  section — except anything the user changes later.
