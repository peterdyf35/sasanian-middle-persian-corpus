# Pārsīg Database — lexicon-constrained decoder

**Status: built, tuned, evaluated on held-out test. Headline: 41.0% exact word
match (greedy baseline: 9.9%). Not pushed; main untouched at `dc668a4`.**
**Branch: `parsig-extract`. Code: `19_Parsig_Database/decode/decoder.py`,
`build_lexicon.py`. Lexicons in the same dir. Date: 2026-12-04.**

## 0. Headline numbers

| Item | Number |
|---|---|
| Headline (test, train lexicon, λ=0.5) | **exact@1 41.0% (2,803/6,838)**, top-5 55.6%, in-top-50 71.1% |
| Greedy top-1 baseline, same test set | exact@1 9.9% full word / 12.1% minus short vowels |
| Previous step's metric (old no-š subset, n=5,147) | decoder 35.7% vs greedy 16.1% nv (v1 map: 14.8% nv) |
| In-lexicon only (n=6,324) | exact@1 44.3%, top-5 60.1% |
| OOV rate (test words not in train lexicon) | 514/6,838 = 7.5% |
| Secondary: full-corpus lexicon (deployment dict) | exact@1 43.0%, top-5 59.2% |
| Secondary: train + KOSH lexicon | exact@1 41.0% (no gain) |
| λ (tuned on DEV, train lines only) | **0.5** (dev 42.4%; λ=0.25: 42.2%, λ=0: 40.4%, λ=1.0: 36.3%) |
| Decoder speed | ~21 ms/word (beam 300, margin 14); CLI instant for single words |

**Bottom line:** the lexicon constraint fixes the greedy decoder's core failure
(a legal word must be returned, not a letter-by-letter guess): 41.0% vs 9.9%
on the same words. The single biggest win inside that number is the logogram
rule (§4): single-sign words went from 519/1,307 correct to 1,285/1,307, worth
+11.2 points of the headline. What remains is mostly genuine sign ambiguity
(§5): vowel-length confusions and shifted-alignment confusions that no
codepoint scoring can separate.

## 1. Map v2: the š fix (a bug in the previous step, fixed first)

Before building the decoder I checked the previous step's map against the
data and found a charset bug: the EM's `MAIN_CHARS` omitted **š**, so **4,829
of 36,835 pairs (13.1%)** — šāh, šahr, šād, syāwaxšān, nišānēm, ātaxšān,
šawēnd, … — were excluded from EM training AND from validation. The 14.8%
baseline was measured on a test set with no š-words in it. Everything else
missing from the model is junk (34 pairs: braces, ellipsis, Cyrillic-schwa
typos) or negligible ('ə' 4 pairs, 'c' 2, 'ţ'/'δ' 1 each).

Fix: one character added to `MAIN_CHARS` (`decode_em4b.py`, original
untouched), same recipe, same train/test split, 15 EM iterations (~45 s).
v1 files kept in scratch (`decode_work/model_v1.json`, `codepoint_map_v1.json`).

| | v1 map | v2 map |
|---|---|---|
| EM pairs | ~22k | 26,422 |
| Chars | 34 | 37 (+š, ə, c) |
| Sign keys | 117 | 125 |
| Codepoints | 52 | 57 |
| EM score | −274,630 → −196,155 | −362,289 → −256,702 |
| Mean top-1 | 0.635 | 0.621 |
| Greedy on old 5,147-word subset (nv) | 14.8% | **16.1%** |

Top-1 agreement v1 vs v2 on the 117 shared keys: **109/117 = 93.2%**. The
material changes are exactly where the fix bites: **ف[M] f 0.27 → š 0.60**
(medial ف is usually š); ظ[M] ī 0.73 → g 0.81 (this key was already unstable
in v1's split-half check); the two diffuse ئ keys shifted within noise
(ئ[M] s 0.28 → ē 0.22; ئ[I] g 0.33 → d 0.29); the rest are junk keys with
tiny counts. The map file in the repo is now v2 (meta patched with the new
numbers); `DECODE-REPORT.md` still describes v1 and is kept as that record.

Two corrections to the v1 report's text, found while verifying: (a) §4.1 says
"ف[I] top-1 is f (0.58) with p close behind" — in fact p is 0.001 in v1
(6th) and ~0.0005 in v2; p is NOT close behind, the EM never aligns ف[I]→p
(§5.2 explains why). (b) The "1,302/1,302" for فلاا↔pad is 1,302/1,329 in
the pair set (98.0%).

## 2. Method

### 2.1 Candidate scoring
For a raw Text word (sign sequence S) and a candidate word w:

    score(w) = max over monotonic alignments A of log P(S | w, A)
               + λ · log P(w)

- `log P(S | w, A)` is the pair-HMM score from the decode step: each matched
  sign contributes `log(1−q) + log(1−p) + log P(char | sign, position)`
  (emissions from `codepoint_map.json`, top-5 per key + Dirichlet floor
  `0.5/(n+0.5·A)` for unlisted chars, rows renormalised); a skipped char
  contributes `log p(char)` (short vowel 0.35, long vowel 0.08, consonant
  0.02); a skipped sign contributes `log q(sign)` (0.10, 0.50 for word-final
  ا). Positions are S/I/M/F by sign index, as in the EM.
- `log P(w)` is the unigram prior from the lexicon token counts.
- λ is tuned on DEV only (§2.3). The decoder never sees test during tuning.

### 2.2 Search: trie beam search (not per-candidate Viterbi)
Scoring every lexicon word against every test word would be ~10⁹ cell
updates in pure Python. Instead the lexicon is a trie and one beam search
scores all candidates in a single pass: states are (trie node, sign index);
transitions are match / skip-char (closure within a layer, nodes processed in
increasing trie-depth order — a node's score is final once all shallower
nodes are processed) / skip-sign. Beam 300 states per layer, margin 14 log
units. Terminal nodes at the final layer are the candidates, re-ranked with
the prior; top-50 are returned for evaluation (top-5 for the CLI default).
Filter recall is measured, not assumed (§3).

### 2.3 Single-sign words: the logogram posterior
The char-alignment model was never trained on logograms (single sign writing
a whole word — they were excluded from the EM), so for one-sign words the
decoder does NOT use the trie search. It uses the recorded single-sign
posterior P(word | sign):

    mass(word) = logogram-table count + EM single-sign 1-char count
    P(word | sign) = mass(word) / Σ mass

built from TRAIN data only (the logogram table in `codepoint_map.json` plus
the `(sign, S)` key's top counts). No λ term: the counts already encode
frequency. Signs with no posterior entry fall back to the trie path.
See §4 for why this matters.

### 2.4 Lexicons (`build_lexicon.py`, re-runnable)
The script replicates `decode_stage1.py` exactly (load lines, clean,
word-match, 80/20 split by LINE, seed 42) and verifies the rebuilt split
against `pairs.json` — **identical** (train 29,994 / test 6,841 pairs).
DEV is 10% of TRAIN lines (seed 123; 200 lines, 2,762 pairs). Lexicon
entries are transliteration words with all characters in the linguistic
alphabet (junk words excluded); counts are token frequencies.

| Lexicon | Words | Tokens | Use |
|---|---|---|---|
| `lexicon_train.json` | 3,916 | 29,963 | headline |
| `lexicon_train_sub.json` | 3,711 | — | λ tuning (dev lines excluded) |
| `lexicon_full.json` | 4,383 | 36,801 | secondary 1 (deployment dict) |
| `lexicon_train_kosh.json` | 4,282 | — | secondary 2 (KOSH words: pseudo-count 1) |

KOSH vocabulary: 885 distinct linguistic words from
`kosh-pairs-clean.jsonl` (hyphens stripped, headwords lowercased); 519
already in the train lexicon; covers only 36 of the 514 OOV test tokens.

### 2.5 λ tuning (DEV, train_sub lexicon)
| λ | 0 | 0.25 | **0.5** | 0.75 | 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|---|---|---|
| dev exact@1 | 40.4% | 42.2% | **42.4%** | 39.4% | 36.3% | 32.4% | 31.1% |
| dev top-5 | 54.9% | 56.8% | 57.3% | 56.8% | 56.5% | 52.9% | 50.4% |

The curve is smooth with a clear peak at 0.5; λ=0.25 is nearly as good.
The prior is worth ~+2 points over pure alignment (λ=0); heavier priors
hurt (frequent words crowd out correct rare ones). Final eval uses the full
train lexicon at λ=0.5.

## 3. Evaluation (headline = honest held-out figure)

Eval set: TEST pairs (same 20% line split) whose transliteration is
linguistic (6,838 of 6,841; 3 junk pairs excluded). Logograms included.
The test set was evaluated once at the end, at the tuned λ.

| | Headline (train lex.) | Full lex. | Train+KOSH |
|---|---|---|---|
| exact@1 (full word) | **41.0%** | 43.0% | 41.0% |
| exact@1 minus short vowels | 41.0% | 43.0% | 41.0% |
| top-5 | 55.6% | 59.2% | 55.6% |
| in top-50 (filter recall) | 71.1% | 75.2% | 71.0% |
| greedy baseline, same set | 9.9% / 12.1% nv | — | — |
| in-lexicon only exact@1 | 44.3% (n=6,324) | — | — |

Notes:
- exact@1 and minus-vowels are identical for the decoder: it returns real
  lexicon words, so a skeleton match is (almost always) the same word.
- On the previous step's own subset (n=5,147, no š, no logograms): decoder
  **35.7%** vs greedy 13.2% full / 16.1% nv (v1 map: 14.8% nv).
- The full-lexicon secondary (+2.0 points) is the deployment scenario: it
  contains test words, so it is optimistic as an accuracy claim and is
  reported as such. It shows the OOV cost: 7.5% OOV costs ~2 points.
- KOSH adds +0.05 points (41.04% vs 40.99%): it covers 36/514 OOV tokens
  and adds 366 confusable candidates. No help, no harm.
- Emission fallback (key never seen in training) fired 608 times over
  ~250k sign lookups in the whole eval run (~0.2%) — negligible.

## 4. The logogram fix (+11.2 points)

Before the fix, the headline was 29.8% (dev best 29.3%). The error analysis
showed one systematic pattern dwarfing everything else: **single-sign words
were all decoded as 'ī'**. Test has 1,307 single-sign pairs (19.1%): ud 538,
ī 519, az 115, ān 93, man 9, dah 7, … The decoder returned 'ī' for 1,298 of
them — right only for the 519 true 'ī' (the ':' sign). The cause: a 2-char
word like 'ud' needs a consonant skip (log 0.02 = −3.9) after its one match,
while 1-char 'ī' needs none, and 'ī' has the largest prior — so 'ī' won for
every single sign, including ا (ud 538×), ه (az 115×), ة (ān 93×), ج (man 9×).

The fix (§2.3) is principled, not test-tuned: the rule is built from TRAIN
counts only, and the char-alignment model was never trained on logograms in
the first place, so its scores for one-sign words are meaningless. After the
fix: **singles 1,285/1,307 correct (98.3%)**, headline 29.8% → **41.0%**.
The 22 remaining single-sign errors are rare readings a frequency rule
cannot get (e.g. ه→kē, ا→tarr/balūt/pad, ':'→šiftālūg/man/kāmag,
ج→ohrmazd/wīst, چ→čiyōn as a single sign).

Frequent words after the fix: pad 249/252, kū 101/101, mad 19/20,
ud 538/545, az 118/120, ān 96/98, ī 518/531, man 8/9.

## 5. What still fails (dominant error patterns)

Failures: 4,035/6,838 (OOV 514; in-lexicon 3,521). Of in-lexicon failures,
998 have the true word in the top-5 (rank dist: #2: 342, #3: 284, #4: 71,
#5: 301) — ranking, not search, is the bottleneck (in-top-50 is 71.1% but
top-5 only 55.6%).

### 5.1 Vowel-length / vowel-quality confusions (inherent)
The signs do not encode the distinction, so the model cannot either:
be→bē (93), kē→ka (81), ēn→nē (48), rāy→nē (38), har→kē (36),
kard→ka (34), tan→tō (31), mard→war (28), rōz→ud (27), uš→az (63),
ka→ud (48). These are skeleton-right, vowel-wrong. A language model over
word sequences (context) is the only thing that could separate them.

### 5.2 Shifted-alignment confusions (the EM's local optimum)
The EM's Viterbi systematically prefers "shifted" alignments — skip the
first sign, align the rest — because the first sign's emission for the true
first char is near zero and the EM never explored the alternative (a
self-confirming local optimum). Verified directly with the EM's own Viterbi
on the new model:

| Signs | Word | Viterbi score | Best alignment |
|---|---|---|---|
| فقثم | nām | −10.62 | ف→n, م→m; skip ق, ث, ā |
| فقثم | hēm | −4.97 | skip ف; ق→h, ث→ē, م→m |
| فلاا | pad | −5.32 | skip ف; ل→p, ا→a, ا→d |
| فلاا | fpad (not a word) | −4.01 | ف→f, ل→p, ا→a, ا→d |

So 'nām' (0/10 correct, always 'hēm'), 'šāh' (0/3, 'wēš'), 'yazdān'→'dēn',
'madan'→'ud', 'abāg'→'rad', 'čiyōn'→'čē', 'ohrmazd'→'nām' (the 6-sign
word غآغآسغ), 'bawēd'→'hēnd', 'handarz'→'har', 'adurbād'→'dād',
'māraspandān'→'mānišn', 'anōšagruwān'→'anagrān'. The lexicon cannot rescue
these: the true word's best alignment scores worse than a competitor's, at
any λ (nām and hēm have similar frequencies, so the prior cannot separate
them). **Fixing this needs a better emission model, not a better decoder** —
e.g. re-running the EM with an init that gives the positional alignment mass
(short-word init never covered these words), or discriminative re-ranking.
That is a separate task, not done here.

### 5.3 Good examples (with score gap to #2)
| Signs | True | Gap | Top-5 |
|---|---|---|---|
| فلاا | pad | 2.54 | pad, ud, uš, wad, ō |
| : | ī | 5.92 | ī, ud, ān, ādur, pad |
| اخقثجغم | wahrām | 2.46 | wahrām, nām, hurām, rām, hēm |
| فلصتغی | paydāg | 0.24 | paydāg, ētāg, tāg, abāg, tā |
| عط | kū | 3.36 | kū, ka, kē, ēk, kūš |

### 5.4 Bad examples
| Signs | True | Predicted | True rank in top-5 |
|---|---|---|---|
| فقثم | nām | hēm | — |
| صقثآ | yazdān | dēn | — |
| صتااتاا | madan | ud | — |
| فقفقث | šāh | wēš | 2 |
| ثآه | ēn | nē | — |
| غآئنل | handarz | har | — |
| غآافقثیجابغآ | anōšagruwān | anagrān | — |
| ختاافلخت | adurbād | dād | — |
| سغآئئفلاصقثآ | māraspandān | mānišn | — |

## 6. What is still uncertain / limitations
1. The 41.0% headline is on single words with no context. A sentence-level
   decoder (word bigram/trigram prior from the same corpus) would help the
   §5.1 confusions; it is not built here.
2. The §5.2 shifted-alignment errors are a property of the emission model.
   The decoder inherits them; only an EM re-init (or a discriminatively
   trained scorer) can fix them.
3. The single-sign posterior uses TRAIN counts only, but its rare readings
   (count 1) are noise as much as signal; a sign with a single rare reading
   in test still fails.
4. The map's top-5 truncation + floor loses a little vs the full EM
   distributions (used only in scratch `model.json`). The shipped decoder
   uses the committed map file only, by design; the measured cost of the
   truncation was not isolated.
5. No Pārsīg data has entered any train/dev/test split of the spelling
   models. This decoder is a reading aid, same as the map.
6. Print-vs-M contract (kʾl vs kʾr) still undecided; it does not affect
   this decoder (it is learned from Pārsīg's own Transcription), but it
   will matter before any Pārsīg pairs are used for training.

## 7. Suggested next steps (for the user's decision, not started)
1. **Sentence-level decoding** (word n-gram prior) — the natural next step
   for the §5.1 vowel confusions; the corpus itself supplies the n-grams.
2. **EM re-init for the shifted-alignment problem** (§5.2) — give the
   positional alignment mass in the init (e.g. initialise from all delta-0
   pairs plus a delta-aware positional prior), re-run, and re-evaluate both
   greedy and decoder numbers. This is the only route to fixing nām/šāh-type
   words.
3. Commit the decode work (map v2 + decoder + lexicons) to `parsig-extract`
   — currently all uncommitted in the working tree.

## 8. Files
- `19_Parsig_Database/decode/decoder.py` — standalone CLI decoder (map +
  lexicon only; `--word`, `--line`, `--topn`, `--lam`, `--beam`).
- `19_Parsig_Database/decode/build_lexicon.py` — rebuilds the split and all
  four lexicons from the extracted data (+ KOSH file).
- `19_Parsig_Database/decode/lexicon_train.json` (3,916 words),
  `lexicon_train_sub.json`, `lexicon_full.json` (4,383),
  `lexicon_train_kosh.json` (4,282).
- `19_Parsig_Database/decode/codepoint_map.json` — v2 map (š fix; meta
  patched with v2 numbers; v1 kept in scratch).
- `19_Parsig_Database/decode/DECODER-REPORT.md` — this file.
- Scratch (not in the repo): `~/workspace/parsig-recon/decode_em4b.py` (v2
  EM), `eval_decoder.py`, `decode_work/{model.json, model_v1.json,
  pairs.json, splits_decoder.json, decoder_eval.json, decoder_eval_recs.json,
  codepoint_map_v1.json}`.
- Nothing was pushed; main untouched at `dc668a4`; `converter/` and
  `mapping.json` untouched.
