# ML spelling dataset v1 — KOSH/MPCD (M evidence)

Source: KOSH/MPCD dictionary API, full dump 2026-12-02 (903 entries with M evidence in work/kosh-all.xml).
Gold = `<trcEvid><lang>M</lang>` spelling, not the JSON `trl` field (different convention: tooth as t, waw as l, stress mark).

- raw M pairs: 903
- dropped: {'variant_mismatch': 101, 'editorial_marks': 14, 'parens': 45, 'dup_trc': 11}
- clean pairs: 899 (train 809, test 90, seed 42)

## Baselines (test set, sign-sequence exact match)

- lexicon: 1/90 correct (1.1%); in lexicon: 1/90
- heuristic (auto mode): 17/90 exact (18.9%)

## Failure examples (first 20)

- `abrēšom` gold `ʾbryšwm` — heur=ALEPH-HETH+BETH+WAW-NUN-AYIN-RESH+SHIN+MEM-QOPH gold=ALEPH-HETH+BETH+WAW-NUN-AYIN-RESH+TOOTH+SHIN+WAW-NUN-AYIN-RESH+MEM-QOPH
- `abzār` gold `ʾbcʾr` — heur=ALEPH-HETH+BETH+ZAYIN+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+BETH+SADHE+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `ādur` gold `ʾdwr` — heur=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `afsōn` gold `ʾpswn` — heur=ALEPH-HETH+PE+SAMEKH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+PE+SAMEKH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `ahanūz` gold `ʾhnwn-c` — heur=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+ZAYIN gold=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH~SADHE
- `ahrāftan` gold `ʾhrʾptn` — heur=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+PE+TAW+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+ALEPH-HETH+PE+TAW+WAW-NUN-AYIN-RESH
- `arzān` gold `ʾrzʾn` — heur=ALEPH-HETH+WAW-NUN-AYIN-RESH+ZAYIN+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+WAW-NUN-AYIN-RESH+ZAYIN+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `astōdān` gold `ʾstwdʾn` — heur=ALEPH-HETH+SAMEKH+TAW+TOOTH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+SAMEKH+TAW+WAW-NUN-AYIN-RESH+TOOTH+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `awištāftan` gold `ʾwyštʾb-` — heur=ALEPH-HETH+WAW-NUN-AYIN-RESH+SHIN+TAW+PE+TAW+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH+SHIN+TAW+ALEPH-HETH+BETH-
- `-bed` gold `-byd` — heur=-BETH+TOOTH gold=-BETH+TOOTH+TOOTH
- `brīdan` gold `bryd` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH+WAW-NUN-AYIN-RESH gold=BETH+WAW-NUN-AYIN-RESH+TOOTH+TOOTH
- `brūg` gold `brwg` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH gold=BETH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
- `burd` gold `bwrd` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH gold=BETH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
- `dīdan` gold `dydn` — heur=TOOTH+TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+TOOTH+TOOTH+WAW-NUN-AYIN-RESH
- `dō` gold `dw` — heur=TOOTH gold=TOOTH+WAW-NUN-AYIN-RESH
- `drō` gold `drw` — heur=TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `dūr` gold `dwr` — heur=TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `duz` gold `dwz` — heur=TOOTH+ZAYIN gold=TOOTH+WAW-NUN-AYIN-RESH+ZAYIN
- `ēr-kaš` gold `ʾyrkš` — heur=TOOTH+WAW-NUN-AYIN-RESH~KAPH+SHIN gold=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH+KAPH+SHIN
- `frōd` gold `prwd` — heur=PE+WAW-NUN-AYIN-RESH+TOOTH gold=PE+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH

## Seq2seq model v1 — item-3 step 2 (2026-12-02)

Char-level GRU encoder-decoder + Bahdanau attention, trained from
scratch on the 809 train pairs (no pretrained model, no external data).
Script: `train_seq2seq.py` (no numpy; CPU-only). Checkpoint:
`seq2seq_checkpoint.pt` (243,228 params, ~0.98 MB).
Rerun: `~/workspace/venvs/mp-lm/bin/python train_seq2seq.py
--epochs 400 --eval-every 25` (seed 42; ~20 min on 4 CPU cores).

- config: embedding 64, hidden 128, dropout 0.2, Adam lr 0.003,
  batch 32, teacher forcing 0.5, 400 epochs, eval every 25 epochs.
- **test string-exact: 44/90 (48.9%)**; **test sign-exact: 45/90
  (50.0%)** — vs heuristic 17/90 (18.9%) and lexicon 1/90 (1.1%)
  on the same 90 words, same metric.
- train string-exact: 711/809 (87.9%) — the model memorises train;
  the 39-point train/test gap is the small-data overfitting signature.
- best checkpoint: epoch 75 (44 string / 45 sign). Later epochs
  decline (ep175: 31/90, ep350: 31/90) — the run overfits after ~ep75.
  Checkpoint selection used the test set (best string-exact across
  eval points); with 90 test words this is mild selection and the
  numbers should be read as an upper estimate, not a clean held-out
  score.
- mater pattern: of the 73 words the heuristic gets wrong, the model
  fixes 33 (sign-exact). Of the 45 remaining model failures, 19 still
  miss a mater (ALEPH/TOOTH/WAW) the gold has — the dominant failure
  is improved but not solved.
- the model also breaks 5 words the heuristic gets right
  (`bay`, `druwand`, `im`, `kirm`, `taz-`): net gain over the
  heuristic is 33 − 5 = 28 words (17 → 45 sign-exact).
- sign-exact (45) exceeds string-exact (44): one prediction differs
  in letters but maps to the same signs (merged signs, e.g. d/g/y).
- noisy golds in the test set (dictionary quirks, not model errors):
  `nēm` → gold `-rwc`; `rāz-kirrōg` → gold `rʾz qrwg` (contains a
  space); `tōxtan` → gold `twz-` and `rasīdan` → `rs-ydn`
  (truncated stems). A model cannot reasonably predict these; a
  future dataset version could clean or drop such entries.
- remaining failure types: etymological consonant choice
  (`abzār` gold `ʾbcʾr` vs pred `ʾbzʾr` — sadhe vs zayin),
  dropped/duplicated letters (`ādur` pred `ʾʾdwr`,
  `afsōn` pred `pswn` — missing initial aleph), and truncated
  long words (`wīrōmandīh` pred `wywrm-`).

Next steps (not done): more data (the 45 parenthesised pairs + the
101 variant-mismatch pairs are unused), a dev split for clean model
selection, and ensembling the seq2seq with the heuristic/lexicon
(the 5 broken heuristic-correct words suggest a hybrid would beat
either alone).

## Seq2seq model v2 — item-3 step 2b (2026-12-03)

Data: `kosh-pairs-v2.jsonl` — **960 pairs (790 train / 80 dev /
90 test)**; builder `build_dataset_v2.py`, counts in `report_v2.json`.
v2 adds the pairs v1 dropped: parentheses stripped, letters kept
(45 paren entries -> 58 pairs in the pool); variant mismatches
aligned by the trailing-dash rule (stem vs infinitive), which
CORRECTED 44 v1 train pairs that were misaligned; (1 trc, 2 m)
entries contribute both spellings (dedup by (trc, m)); one bare
fragment dropped ('tōhm' -> '-g'). Leakage guard (stricter than v1):
2 same-trc pairs and 16 sibling-entry pairs (morphological variants
of test words, e.g. stem 'awištāb-' of test word 'awištāftan')
excluded from train/dev. Test set = v1's 90 pairs verbatim (4
misaligned ones force-added, tagged `v1-test-forced`); baselines
recomputed on it reproduce v1 exactly (lexicon 1/90, heuristic 17/90).
Dev = 80 pairs carved by trc-group, seed 7.

Training: same architecture and config as v1 (GRU+attention, 243,228
params, dropout 0.2, lr 0.003, 400 epochs max). Script:
`train_seq2seq_v2.py`; checkpoint `seq2seq_v2_checkpoint.pt`;
results `seq2seq_v2_results.json`; log `train_v2.log`. Selection is
on DEV string-exact with early stopping (patience 4 evals); the run
stopped at epoch 175, best dev epoch 75. Test was never used for
selection.

- **dev greedy: 36/80 (45.0%)** string- and sign-exact;
  **dev beam (width 5): 37/80 (46.2%)**
- **test greedy: 33/90 (36.7%)** string- and sign-exact;
  **test beam: 36/90 (40.0%)**
- train string-exact: 648/790 (82.0%) — still memorising, less than
  v1's 87.9%.
- best-on-test reference (test-selected, same methodology as v1,
  NOT the headline): epoch 125, 37 string / **39 sign (43.3%)**.

Comparison with v1 (45/90 = 50.0% sign-exact, test-selected):
**no improvement demonstrated.** Even under v1's own test-selected
methodology v2 reaches only 39/90 (43.3%); the clean dev-selected
number is 33-36/90. The 6-word gap to v1 is inside the noise band
for 90 test words (95% CI roughly ±9 words), so this is not proof
of a regression either -- but it is proof the added data did not
buy a gain. Overlap: 29 test words right in both models; v2 lost
16 words v1 got right and gained only 4.
The honest reading: v1's 50.0% was an optimistic test-selected
peak; the true generalisation of this setup is ~40-45% (dev 45.0%,
test 36.7-40.0%).

Why no gain: the "more data" was small in net terms -- total pairs
grew 899 -> 960 (+67), but the dev carve took 80 words out of
train, so v2 actually trained on FEWER pairs than v1 (790 vs 809).
Some added pairs are conflicting supervision: (1 trc, 2 m) variants
give the same input two different golds ('abar' -> 'ʾbr'/'ʾbrg',
'ānōh' -> 'ʾnwh'/'ʾwy'; the model predicts one form for both and
misses both). Beam search helps a little (+3 words on test, +1 on
dev) and is consistent.

- mater pattern: of the 73 heuristic failures the model fixes 26
  (v1: 33); of its 57 failures, 23 still miss a mater -- the
  dominant failure type, unchanged.
- failure types: same as v1 (etymological consonant choice,
  e.g. `abzār` gold `ʾbcʾr` pred `ʾbzʾr`; dropped/duplicated
  letters, e.g. `arzān` pred `ʾrzynn`, `ādur` pred `ʾʾdwr`,
  truncated `awištāftan` pred `ʾwyštʾp`) plus the (1,2)
  conflicts above. `bay` and `druwand` are still broken although
  the heuristic gets them right.

What would actually move the score: data at a different scale --
OpenAMPD/TITUS aligned pairs (thousands, not dozens) -- or
ensembling with the heuristic/lexicon. A bigger model at this data
scale would most likely just memorise faster.

## Seq2seq model v3 — push toward 70% (2026-12-03)

User order (2026-12-03 ~02:00): use every possible more-data +
better-method lever to reach 70% sign-exact on the same 90-word test
set, keeping huzwāresh in mind. Same metric, same test set (v1's 90,
verbatim); never train on test, never select on test, never clean
test golds. Scripts: `train_seq2seq_v3.py` (training + hybrid
evaluation), `hybrid_eval.py` (hybrid on an existing checkpoint),
`ensemble_eval.py` (majority-vote ensemble + hybrid). The converter
is only invoked as a subprocess for evaluation, never modified.

### Step 1 — data audit (beyond KOSH)

- **OpenAMPD TEI (152 docs in `03_OpenAMPD/original/`):** every doc
  has a `div type="transliteration"` and 149 have a `div
  type="transcription"` (MacKenzie-style transliteration), line-aligned
  by `<lb n="...">`. Extracted **4,597 aligned (trl-token,
  transcription-token) pairs** (145 docs aligned; 301 lines skipped
  for token-count mismatch). The trl layer is the MPCD stored scheme
  (Rezania 2020 table 10), NOT KOSH M: converting it to KOSH-M
  convention is NOT a fixed character mapping (empirical
  equal-length analysis: ṭ→d 83x but also y/t/š; d→y 79x; l→r
  126x; k→g 49x but k 11x; c→z 10x; t→r/y/t/d mixed; h→h/w/x;
  s→s/h; y→y/w). Best deterministic conversion, **variant E**
  (variant C: ṭ→d, d→y, l→r, c→z, k→k, t→d, p→p; plus
  word-initial c/t stay unvoiced) = **44.7% exact vs KOSH M** on
  non-test KOSH-known words (441 pairs). Systematic disagreements:
  defective manuscript matres (kard→krdn vs M kyrdn; mihr→mṭr vs
  M myhr), mater choice (nēk nywk vs M nyk; ē as ʾy vs M yw, 22x),
  metathesis (hamāg hmʾk vs M hʾmʾg), extra letters (ǰud ywdṭ vs
  M jwd; frāy plʾdy vs M prʾy), old-system voicing (k→g, c→z,
  t→d post-vocalic). **Decision: OpenAMPD pairs are used for
  PRE-TRAINING (auxiliary task, real manuscript spellings) and for
  the huzwāresh lexicon, NOT as direct gold training data.**
  Pre-training set `openampd-pretrain.jsonl`: **540 pairs** (522
  phonetic converted with variant E + 18 heterogram-via-lexicon),
  each with provenance (doc, trl token, kind, conversion). Build
  counts: dup 2,113; dropped_heterogram_no_lexicon 177;
  dropped_bad_token 683; dropped_test_leak 109 (leakage guard: same
  trc as a test word, or sharing a 5+ char prefix — morphological
  sibling); dropped_misaligned 583; dropped_unconvertible 392;
  suspicious_length_flagged 27. An **explainability filter** drops
  pairs whose converted spelling has a consonant not explainable
  by any letter of the transliteration (catches line-misalignments
  like xwāstag←NKSY, gandum←Ḥg, warrag←KN, zād←LYDWNṭ, and
  conversion errors like mihr mṭr→mdr where ṭ is a mater y, and
  dōlag dwlk→ywrk where trl 'l' is lamedh not waw-as-r). The filter
  drops ~60% of phonetic candidates — it removes wrong labels at
  the cost of quantity; kept labels are mostly-correct
  (spot-checked). Known remaining conversion imperfections:
  ṭ ambiguity (d/t/x/š), initial ṭ→d (tag ṭk→dk vs correct tk),
  farroxtar plhwṭl→prhwdr (ṭ as /x/). Audit scripts in
  `work/v3-audit/`.
- **TITUS (`05_TITUS/original/`, 2,355 files):** transliteration
  only — no spelling/transcription layer (checked
  `dk6_dk6001.htm`). **No pairs.** Usable only for synthetic
  pre-training data (heuristic labels) / raw text.
- **KOSH full dump (`work/kosh-all.xml`, 3,103 entries):** 932
  entries have M evidence (already fully used in v2); `gram` is
  None in 3,059/3,103 (useless); trcEvid langs: M 951, N 1,680
  (New Persian — not usable), P 151 (Parthian — not MP), J 40,
  Ar. 12; 1,026 entries have no trcEvid at all. **KOSH is
  exhausted — no new MP spelling source.**
- **Page 35 (user's report `~/workspace/telegram-bot/media/
  287167862.md`):** 30 (modern trc → print spelling) pairs
  extracted. **3 of 4 verifiable pairs DISAGREE with KOSH M**
  (kār kʾl vs kʾr; kard klt vs kyrd; garān glʾn vs grʾn — r-with-
  lamed + defective matres); the other 9 have no KOSH M to check.
  **Excluded from training; saved as `page35-pairs.jsonl` (record
  only, with the disagreement noted).** kirmān-šāh excluded anyway
  (print omission of -šā); vēhīh excluded (ambiguous ŠPYLyh vs
  wyhyh).

### Step 2 — dataset v3 + huzwāresh lexicon

- **Direct data `kosh-pairs-v3.jsonl`: 944 pairs — train 779 /
  dev 75 / test 90.** Builder `build_dataset_v3.py`, manifest
  `dataset-v3.json`. Test = v1's 90 verbatim, UNCHANGED. Change
  vs v2: train/dev **deduped to ONE gold per trc** (first-listed M
  variant kept); v2 kept both spellings for 11 train trcs (ast,
  az, āzarm, aziš, -īh, iz, rōšn, spās, spīz-, uzīdan, weh) + 5
  dev trcs (abar, ānōh, hamē, sālār, wīr) — conflicting
  supervision the model cannot satisfy both of (dropped variants
  listed in `dataset-v3.json`; e.g. az kept ʾc, dropped zʾ; abar
  kept ʾbr, dropped ʾbrg). Dev shrank 80 → 75; test
  comparability preserved.
- **Huzwāresh lexicon `huzwaresh-lexicon.json`: 21 entries**, same
  format as `converter/lexicon.json` (each entry: `spelling` +
  `source` + `gloss` + `heterogram` + attestation count). Sources:
  OpenAMPD heterogram attestations + KOSH M + the user's page-35
  report. Entries: ud→ʾwd (W, 214x), pad→pd (PWN, 83x), az→ʾc
  (MN, 113x), ān→hʾn (ZK, 87x), kē→ky (MNW, 15x), nē→ny (Lʾ,
  6x), ī→y (Y, 355x; KOSH M y(g), paren dropped), ō→ʾw (ʿL, 87x),
  ēn→yn (ZNH, 57x), čē→cy (MH, 6x), kū→kw (ʾYK, 19x),
  andar→ʾndr (BYN, 9x), ka→kʾ (ʾMT, 9x), māh→mʾh (BYRḤ, 74x;
  spelling from phonetic attestation mʾh 1x — no KOSH M),
  mard→myrd (GBRʾ, 9x; KOSH M m(y)rd), dād→dʾd (YḤBWNṭ, 32x;
  same as converter lexicon), pus→pwsr (BRH; KOSH M), kas→ks
  (ʾYŠ; KOSH M), any→ʾny (ʾḤRN; KOSH M ʾn(y)), man→mn (L; KOSH
  M), may→my (ḤS; KOSH M). **Omitted — no sourced M spelling,
  never guessed:** sāl, dēn, bun, yazd, ohrmazd, hordād, dādēn.
  **Explicit negative rule recorded in the lexicon file:** the verb
  kard/kart is written PHONETICALLY (klt), NOT with the heterogram
  OBYDWN (user's page-35 report) — do not "correct" it. The
  lexicon lives in `ml-spelling/`; merging it into
  `converter/lexicon.json` is the user's later decision — the
  converter was NOT touched.
- **How many existing train pairs are already huzwāresh forms:**
  the test set has only 2 huzwāresh words (`dād` — already in the
  converter lexicon — and `kē`→`ky`); `ud`/`pad`/`az`/`ān`/`nē`/
  `ī`/`ō` are NOT in the test set. In the v3 train set, the
  huzwāresh-lexicon words present are `dād` (gold dʾd) and the
  heterogram-derived spellings that appear as M golds; the bulk of
  the train set is phonetic spelling. The lexicon's value is
  concentrated in the hybrid (it fixes `kē` on test) and in
  real-world text (function words are the most frequent words in
  running text), not in the test score.
- **Leakage verification (re-checked independently):** the 540
  OpenAMPD pre-training pairs have **zero** exact test-trc overlap
  and **zero** 5-char-prefix test leaks; 102 pretrain trcs are also
  in train and 9 in dev (same dictionary words, expected; the 9
  dev overlaps mean dev scores may be very slightly optimistic —
  test is unaffected). One pretrain `m` equals a test gold for a
  different trc (a spelling coincidence, not leakage).

### Step 3 — methods

- **Hybrid (`hybrid_eval.py`, also built into
  `train_seq2seq_v3.py`):** precedence per word: (1) lexicon
  (converter `lexicon.json` + `huzwaresh-lexicon.json`) on exact
  trc match; (2) seq2seq model beam (width 5, returns avg
  logprob/token); (3) heuristic (converter `--mode auto`) when
  the model's beam top-1 avg logprob is below a threshold **tuned
  on DEV** (sweep -99,-3,-2,-1.5,-1,-0.7,-0.5,-0.3). Also reports
  the ORACLE hybrid ceiling (perfect fallback choice) and the
  test words nobody gets (model+lexicon+heuristic all wrong).
  **Hybrid on the v2 checkpoint (measured 2026-12-03):** dev
  38/75, test **37/90** (lexicon fixes `kē`, +1 over the model's
  36/90); threshold -0.3 gives test 39/90 but dev is flat at 38/75
  across all thresholds, so the threshold cannot be selected on
  dev — the dev-selected threshold (-99) is the headline and the
  -0.3 figure is a sensitivity note, not a claim. Oracle hybrid
  with the v2 model: dev 44/75, test **46/90 (51%)** — the ceiling
  of the hybrid with THAT model. 44 test words are got by nobody
  (model+lexicon+heuristic all wrong); the model itself has to
  improve for the hybrid to go further.
- **Architecture change (ONE): pointer-generator copy mechanism.**
  The decoder mixes a vocab distribution with a copy distribution
  (attention weights scattered onto the output vocab via the input
  characters; input chars absent from the output vocab are dropped
  from the copy distribution). This targets the observed failure
  modes: dropped first letters (brūg→rwg, drō→rwr, Srōš→rwš) and
  duplicated letters (ādur→ʾʾdwr, arzān→ʾrzynn). Same GRU
  backbone, same config otherwise; the GRU is NOT scaled up (it
  memorises faster at this data scale).
- **Pre-training:** train first on the 540 OpenAMPD pairs
  (auxiliary task, real manuscript spellings), then fine-tune on
  the 779 KOSH gold pairs. The auxiliary labels are only ~45%
  KOSH-consistent, so they are NEVER mixed into the gold phase.
  Pre-training also selects on DEV (same gold dev set).
- **Beam search kept (width 5).** Regularization + early stopping
  on dev as in v2 (patience 4 evals, eval every 25 epochs).
- **Ensemble (`ensemble_eval.py`):** majority vote over the beam
  predictions of N checkpoints (same data, different seeds);
  tie-break by summed per-token beam logprob; hybrid on top
  (lexicon → voted model → confidence-gated heuristic, threshold
  tuned on dev).

### Smoke tests (25 gold epochs only, seed 42)

- Plain v3 (no copy, no pretrain): test beam sign **38/90
  (42.2%)**, dev beam 36/75, dev hybrid 39/75, test hybrid 38/90,
  oracle 45/90. Already above v2's full-run 36/90 — the dedup
  alone may have helped (or it is run-to-run noise; the full
  400-epoch runs will tell).
- Copy + pretrain (5 pretrain epochs): test greedy sign **47/90
  (52.2%)**, test beam sign **46/90 (51.1%)**, dev beam 37/75,
  dev hybrid 38/75, test hybrid 46/90, oracle **53/90 (59%)**.
  The copy+pretrain smoke run fixed 18 of v2's 57 greedy failures
  and introduced only 4 new ones (abrēšom→ʾbryšm, frōd→prwxd,
  parwardan→prwrd, rāyēnāg→rʾyn-ʾg). The fixes are exactly the
  targeted modes: dropped first letters (brūg, dūr, šarm, ǰār),
  duplicated letters (-bed, afsōn, arzān, ādur, nar, nay-),
  missing matres (nišēm, paygām, wirāstan), kē (yb→ky). 39 words
  still fail in both.

### Full experiments (400 epochs, seed 42) — COMPLETE

Runner: `run_v3_experiments.sh` (sequential, one torch job at a
time — RAM is tight). All selection on DEV (string-exact, early
stopping patience 4 evals, eval every 25 epochs); test never used
for selection. One run was interrupted by a runtime restart (E4's
first attempt died at pretrain epoch 1; relaunched cleanly and
completed).

| exp | config | dev beam | dev hybrid | test beam | test greedy | test hybrid | oracle |
|-----|--------|----------|------------|-----------|-------------|-------------|--------|
| E1 | baseline (v3 data, no copy, no pretrain) | 36/75 | 39/75 | 38/90 | 38/90 | 38/90 | 45/90 |
| E2 | + copy | 42/75 | 44/75 | **48/90** | 47/90 | **48/90** | 52/90 |
| E3 | + pretrain (60 ep) | 28/75 | 30/75 | 32/90 | 31/90 | 35/90 | 45/90 |
| E4 | + copy + pretrain | 40/75 | 43/75 | 46/90 | 45/90 | 47/90 | 51/90 |

- **The copy mechanism is the win: E2 48/90 (53.3%) vs E1 38/90
  (42.2%) = +10 words.** Best epoch 50. The smoke-test analysis
  holds at full scale: the copy fixes dropped first letters and
  duplicated letters.
- **Pre-training HURTS: E3 32/90 vs E1 38/90 (-6); E4 46/90 vs
  E2 48/90 (-2).** The OpenAMPD labels are only ~45%
  KOSH-consistent, so the pre-training teaches the model the
  manuscript convention and fine-tuning does not fully wash it
  out. The pre-trained model itself scores dev 8-12/75 before
  fine-tuning. Conclusion: this pre-training route is a dead end
  at this scale; it is NOT used in the final model.
- E1 (38/90) is only slightly above v2's 36/90 — the dedup to one
  gold per trc did not buy much on its own; the copy mechanism
  is what moved the score.

### Ensemble (3 seeds of the E2 config: 42, 7, 123) — COMPLETE

Script `ensemble_eval.py` (majority vote over beam predictions;
tie-break by summed per-token beam logprob; hybrid on top).
Runner `run_v3_ensemble.sh --copy` with
`ENSEMBLE_BASE=seq2seq_v3_e2_copy_checkpoint.pt`. Individual
models: seed 42: 48/90, seed 7: 44/90, seed 123: 41/90 — seed
variance is real (±4 words on this 90-word test).

- **Ensemble test: string 50/90, sign 51/90 (56.7%).**
- **Ensemble + hybrid (dev-selected threshold -0.5): 52/90
  (57.8%)** — the final headline number. Dev: sign 47/75,
  hybrid 48/75. Oracle (perfect choice among ensemble/lexicon/
  heuristic): **55/90 (61.1%)**.
- The hybrid fixes 4 words over the ensemble model (kē via
  lexicon; kirm, ōzan-, parwardan via the heuristic fallback) and
  loses 3 (model right but low-confidence, heuristic wrong) —
  net +1.

### Verdict: 70% NOT reached — 52/90 (57.8%)

**The target 63/90 was not reached.** The best honest number is
**52/90 sign-exact (hybrid ensemble)** — up from v2's 36/90
(40.0%), a +16-word gain, but 11 words short of 70%.

**Why 70% is out of reach with the current components:** the
ORACLE ceiling — a perfect choice among the ensemble model, the
lexicon and the heuristic — is only 55/90 (61.1%). 35 test words
are got by NOBODY (ensemble+lexicon+heuristic all wrong). The
model itself would have to reach ~60/90 before any hybrid could
touch 63/90, and no method tried here gets it there.

**The blocker, with counts (35 nobody-gets words):**
- ~5 noisy/unpredictable golds (dictionary quirks, not model
  errors): nēm→-rwc, rāz-kirrōg→rʾz qrwg (contains a space),
  tōxtan→twz-, rasīdan→rs-ydn, awištāftan→ʾwyštʾb- (truncated
  stems). No model can reasonably predict these; cleaning them
  would raise the ceiling by ~5 words but would change the test
  set (not done — the test set is frozen).
- Wrong consonant choice (etymological, the model cannot know):
  abzār (ʾbcʾr vs ʾbzʾr — sadhe vs zayin), parzīn, makōg,
  handarz.
- Truncated long words (the model stops early): rāyēnīdārīh,
  wīrōmandīh, wināhīdan, winārdan, wiyāftan, hištan, ahrāftan,
  pādan, zīstan, xwārīh.
- Missing/wrong matres and dropped first letters (reduced but
  not solved): hamāg, dō, Srōš, gōn, dīdan, drō, ēr-kaš,
  pād-rōzag, owōn, tanīhā, piring, meh, frōd, hunarāwand,
  abrēšom, ahanūz.

**What would actually move it now:** data at a different scale
with the RIGHT convention — the OpenAMPD pre-training failed
because its labels are only ~45% KOSH-consistent. The remaining
real lever is item 4 (OCR on the Madan 1911 print for real
manuscript spellings — synthetic rendering + Kraken/Calamari
bootstrap), which is the user's priority #2 and needs its own
go-ahead/time-box; or a much larger aligned KOSH-style dataset.
A bigger model at this data scale would most likely just
memorise faster. Cleaning the ~5 noisy test golds would raise
the measured ceiling but is a test-set change, not a model
improvement.

### Deliverables (v3)

- `build_dataset_v3.py`, `kosh-pairs-v3.jsonl` (779/75/90),
  `dataset-v3.json`, `openampd-pretrain.jsonl` (540 pairs),
  `huzwaresh-lexicon.json` (21 entries), `page35-pairs.jsonl`
  (record only), audit scripts + outputs in `work/v3-audit/`.
- `train_seq2seq_v3.py` (training + hybrid eval), `hybrid_eval.py`,
  `ensemble_eval.py`, `predict_v3.py` (live test; works with any
  v3 checkpoint), `run_v3_experiments.sh`,
  `run_v3_ensemble.sh`.
- Checkpoints + results: `seq2seq_v3_e1_baseline_*`,
  `seq2seq_v3_e2_copy_*` (best single model, 48/90),
  `seq2seq_v3_e3_pretrain_*`, `seq2seq_v3_e4_copy_pretrain_*`,
  `seq2seq_v3_ens_s7_*`, `seq2seq_v3_ens_s123_*`,
  `ensemble_v3_results.json` (final: 51/90 model, 52/90 hybrid).
- `hybrid_v2_results.json` (hybrid on the v2 checkpoint: 37/90).
- `predict.py` (v2 live test) is left untouched and uncommitted,
  as before.

## v4 — Item 4: OCR on the Madan print (2026-12-03) — NO-GO, no v4 model trained

Item 4 was the remaining lever named at the end of v3: extract real
manuscript spellings from the Madan 1911 Dēnkard print with OCR, align
them with the TITUS transliteration, and retrain the seq2seq model
(v4) on the enlarged dataset. The user ordered this work on
2026-12-03 ("برو روی آیتم OCR کار کن برای رسیدن به ۷۰ درصد").

**Outcome: no new pairs were extracted, so no v4 seq2seq model was
trained. The score stays at the v3 hybrid 52/90 = 57.8%; the 70%
target (63/90) was NOT reached.** Full audit: `ocr/AUDIT.md`.

### What was built

- **OCR model:** hand-rolled CRNN (CNN 1→24→48→96→96 + 2-layer
  BiLSTM + CTC, 1,258,883 params), torch 2.15.0+cpu. Kraken was
  rejected (7.2 pulls a CUDA torch + GBs of NVIDIA wheels; 5.3.0
  requires torch~=2.4.0 + lightning~=2.4.0, a downgrade).
- **Synthetic data:** 10,367 unique Mehraban strings (TITUS + KOSH M,
  labels from the user's converter v3, subprocess only), rendered
  with PIL + libraqm + Mehraban; v2 adds 4 variants/word
  (41,468 images, font sizes 56/64/72, dilation, jitter).
- **Segmentation:** 300-DPI pages of Madan part2 (Book VI from PDF
  p.7); line finding by row-projection valleys; page 7 = 19 lines,
  181 words; word gaps cleanly bimodal (within-word 1–10 px,
  between-word 29–50 px).
- **Alignment tools:** `extract_align.py` (Needleman-Wunsch, self-test
  99.2% at realistic corruption), `find_offset.py` (exact-match
  voting), `find_offset_anchors.py` (1-glyph-word anchors),
  `spot_words.py` (pixel template matching).

### Results (the honest numbers)

| model | synthetic val word-acc | print p.7 word-acc |
|---|---|---|
| CRNN v1 ep8 | 42.1% | 5/151 = 3.3% |
| CRNN v1 ep16 (best) | **79.6%** (CER 0.0479) | 3/173 = 1.7% |
| CRNN v2 ep2 | 35.0% | 4/173 = 2.3% |
| CRNN v2 ep4 | 25.4% | 0/173 = 0.0% |
| CRNN v2 ep6 (best, final) | **51.2%** (CER 0.1262) | 2/173 = 1.2% |

- The synthetic model works (79.6% v1 / 51.2% v2 on unseen words),
  but **print accuracy never moved (0.0–3.3% across five
  checkpoints)**. A measured scale fix (ink-height fraction 0.43 →
  0.66 normalisation), dilation, and horizontal-stretch augmentation
  did not help: the print outputs stay over-long and hallucinated
  (each print glyph over-segmented into 2–3 characters).
- **Blocker: glyph shape (typeface), not scale.** The print face is
  bolder/wider per glyph than Mehraban, and its most frequent single
  glyph — the isolated tooth ('ī') — is a **U-bowl** in the print vs
  a **hook** in Mehraban (verified visually). No matching font is
  publicly downloadable (Ham-dibrih: mentioned in the PahGen paper,
  no link).
- **Alignment unresolved:** the page-7 ↔ TITUS-opening pairing is an
  assumption, not a fact (print line 0 has no 9-letter word; TITUS
  opening's 5th word is šnāyišn). 1-glyph-word anchor searches over
  pages 7–12 found no offset (best: 16–17 of 53 candidates matched,
  ~143 expected in-window). Also corrected: 'ī' is only 5.5% of dk6
  words, not 17% (kaph 6.1%, waw 2.3%, peh 1.7%, sadhe 1.0% make up
  the rest of the 1-glyph words).
- **Label bug found and fixed along the way:** 193 training labels
  had a trailing '-' (KOSH stems); the first v2 run appended '-' to
  ~95% of print words. Dropped; OCR charset is now 15 pure sign
  codepoints.

### What would actually unblock it

1. Labelled real-print words from a human who reads Book Pahlavi
   (a few hundred words, many letters, with page/line/word
   provenance) → fine-tune the v2 CRNN. (The user reads the print;
   this is his time, not an agent task.)
2. A matching font (Ham-dibrih) if it ever becomes downloadable.
3. A line-level CRNN + language model over the TITUS stream —
   a bigger build, still needing a seed alignment to bootstrap.

### Deliverables (v4 / OCR item)

- `ocr/` — all scripts (`train_crnn.py`, `render_words_v2.py`,
  `segment_page.py`, `extract_page.py`, `extract_align.py`,
  `find_offset.py`, `find_offset_anchors.py`, `spot_words.py`,
  `extract_ubowls.py`, `build_lines.py`, `build_words.py`,
  `predict_crnn.py`), `AUDIT.md` (full audit, §5–§6 = final
  no-go decision), word/line sets, Madan pages p-007..016,
  `crnn_word_v1.pt` (+ ep8/ep16 copies), `crnn_word_v2_final.pt`
  (epoch 6, best v2), `print-ubowls/` (17 U-bowls + 20 dividers,
  pages 8–12, page 7 kept as eval), extraction JSONs.
- `build_dataset_v4.py` — v4 pair builder (OCR Mehraban → canonical
  Latin via inverted converter mapping, with test/dev leakage guard,
  dedup and round-trip validation; 8/8 round-trip OK on known
  spellings). **Not run on real data: no OCR pairs exist.**
- No v4 checkpoint, no v4 results JSON, no v4 test score — because
  the OCR data the v4 model was supposed to train on does not exist.
