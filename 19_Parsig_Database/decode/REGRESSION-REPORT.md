# Pārsīg v3 map — regression check (before freeze)

Branch `parsig-extract`, HEAD `03723be67`. All numbers below were **recomputed
from scratch** with the committed `decoder.py` / `lm/rescore.py` machinery and
the committed maps (`codepoint_map.json` = v2, `codepoint_map_v3.json` = c3);
nothing was copied from `EM-REPORT.md`'s tables. The recomputation reproduces
every recorded headline exactly (dev v2 42.41%, dev c3 44.84% / 45.71% at
λ=0.25, test 40.99% / 42.44% / 43.21%, dev LM 45.06% / 49.15% / 48.57%),
so the per-word deltas below are on the same footing as the published numbers.

Reproduction: `/tmp/regression.py` (word-level dev+test decode, both maps,
λ=0.5 and λ=0.25), `/tmp/targeted.py` (per-word accuracy for the named words),
`/tmp/lm_rescue.py`, `/tmp/lm_rescue2.py`, `/tmp/lm_fixed.py` (LM rescue rates
from the cached candidate files via committed `rescore.viterbi`).

## §1. Regression on v3

### 1.1 The three words that went to 0 on dev — how frequent are they?

Occurrence counts are pair counts in `splits_decoder.json`.

| word | train pairs | train_sub pairs | dev pairs | test pairs | dev v2 → v3 (top-1) | test v2 → v3 (top-1) |
|---|---|---|---|---|---|---|
| tan | 116 | 105 | 11 | 31 | 11/11 → 0/11 (v3 picks `tō`) | 0/31 → 0/31 (both pick `tō`) |
| gyāg | 51 | 44 | 7 | 22 | 7/7 → 0/7 (v3 picks `dānāg`) | 22/22 → 0/22 (v3 picks `dānāg`) |
| būd | 167 | 151 | 16 | 39 | 6/16 → 0/16 (6→`band`, 10→`hēnd`) | 14/39 → 0/39 (14→`band`, 25→`hēnd`) |

Three different stories, not one:

- **tan — dev-only artefact, not a test regression.** On test v2 already gets
  0/31 (it picks `tō` for `تاا` 31×), so v3 breaks nothing on test. The dev
  11→0 comes from the lexicon difference: dev is decoded with the
  `train_sub` lexicon, test with the full train lexicon, and the
  tan-vs-tō prior flips between the two. Frequent word (116 train, 31 test),
  but the v3-vs-v2 delta on test is zero.
- **gyāg — genuine total breakage on both splits.** 22/22 → 0/22 on test,
  7/7 → 0/7 on dev, v3 picks `dānāg` every time. It is a swap with `dānāg`
  (see §1.4): v2 picked `gyāg` for `dānāg`'s signs 21× on test; v3 picks
  `dānāg` for `gyāg`'s signs 22×. The two sign strings differ by one sign
  (`صقآغی` vs `صقثآغی`); soft EM flipped which word wins the shared reading.
- **būd — genuine regression, but only on the short spelling.** Test has 39
  `būd` occurrences: 25 use the long spelling (`صقثآاات` / `صقثآااتا`) and go
  to `hēnd` under **both** maps (already lost under v2); 14 use the short
  spelling (`بات` / `باتا`) and go `būd` 14× under v2 → `band` 14× under v3.
  Same on dev: 16 occurrences, v2 gets 6 (short spelling), v3 gets 0.
  So the v3-caused loss is 14 test occurrences, not 39 — but it is real, and
  `būd` is a very frequent word (167 train pairs).

### 1.2 Full dev comparison, v2 vs v3 (recomputed)

Dev: n = 2,761 linguistic pairs, `train_sub` lexicon (2,537 seen, 224 unseen,
8.1% OOV). LM rows recomputed from the cached dev candidate files
(`lm/candidates_dev.json` for v2, `em_v3_work/dev_candidates_v3_*.json` for v3)
with committed `rescore.evaluate`, β=0.5, residual trigram.

| metric | v2, λ=0.5 | v3, λ=0.5 | v3, λ=0.25 |
|---|---|---|---|
| greedy exact@1 (full / minus short vowels) | 10.61% / 12.21% | 10.65% / 12.28% | 10.65% / 12.28% |
| decoder exact@1 | 42.41% | **44.84%** (+2.43pp) | **45.71%** (+3.30pp) |
| decoder exact@1 (minus short vowels) | 42.67% | 45.09% | 46.03% |
| top-5 | 57.33% | 62.26% | 62.08% |
| seen-word exact@1 (n=2,537) | 46.16% | 48.80% | 49.74% |
| unseen-word exact@1 (n=224) | 0% | 0% | 0% |
| decoder + frozen LM (β=0.5) | 45.06% | **49.15%** (+4.09pp) | 48.57% (+3.51pp) |
| +LM, seen words | 49.03% | 53.49% | 52.86% |
| LM changed picks (+right / −wrong) | 846: +141 / −68 | 921: +205 / −86 | 846: +174 / −95 |

Test (same 6,838 words, train lexicon; recomputed, matches the recorded files):

| metric | v2, λ=0.5 | v3, λ=0.5 | v3, λ=0.25 |
|---|---|---|---|
| greedy exact@1 (full / nv) | 9.92% / 12.12% | 9.96% / 12.23% | 9.96% / 12.23% |
| decoder exact@1 | 40.99% | 42.44% (+1.45pp) | 43.21% (+2.22pp) |
| decoder exact@1 (nv) | 40.99% | 42.50% | 43.33% |
| top-5 | 55.59% | 59.53% | 59.83% |
| seen-word exact@1 (n=6,324) | 44.32% | 45.89% | 46.73% |
| unseen-word exact@1 (n=514) | 0% | 0% | 0% |
| decoder + frozen LM (β=0.5) | 43.99% | **47.40%** (+3.41pp) | 46.99% (+3.00pp) |
| +LM, seen words | 47.56% | 51.25% | 50.81% |
| LM changed picks (+right / −wrong) | 2,358: +387 / −182 | 2,374: +548 / −209 | 2,201: +463 / −205 |

Reading the two tables together:

- **The gain transfers dev → test, but shrinks.** Decoder at λ=0.5:
  +2.43pp dev → +1.45pp test. Combined (LM): +4.09pp dev → +3.41pp test.
  No collapse; the gain is real on both splits.
- **λ=0.25 is a dev-tuned plain-decoder optimum, not a combined-system
  optimum.** On dev it beats λ=0.5 on the plain decoder (45.71% vs 44.84%)
  but loses once the LM is applied (48.57% vs 49.15%); same on test
  (43.21% vs 42.44% plain, but 46.99% vs 47.40% with LM). The LM prefers
  the stronger prior in the base scores.
- **Greedy is unchanged** (10.61% → 10.65% dev, 9.92% → 9.96% test): the
  retraining moves the decoder, not the per-sign top-1 reading. The whole
  gain comes from the beam search + prior interaction, i.e. from whole-word
  disambiguation, not from better single-sign emissions at top-1.
- **Seen-word accuracy is where all of it lives** (dev 46.16% → 48.80% /
  49.74%; test 44.32% → 45.89% / 46.73%). Unseen stays 0% by construction.

### 1.3 Churn totals

| split / λ | broken (v2 right, v3 wrong) | fixed (v2 wrong, v3 right) | net |
|---|---|---|---|
| dev, λ=0.5 | 60 occ / 25 words | 127 occ / 64 words | **+67** |
| dev, λ=0.25 | 71 occ / 22 words | 162 occ / 87 words | **+91** |
| test, λ=0.5 | 176 occ / 55 words | 275 occ / 94 words | **+99** |
| test, λ=0.25 | 217 occ / 43 words | 369 occ / 132 words | **+152** |

The net figures match the headline deltas exactly (e.g. test λ=0.5:
99/6,838 = +1.45pp; test λ=0.25: 152/6,838 = +2.22pp; dev λ=0.5:
67/2,761 = +2.43pp). Fixed words outnumber broken words ~2.6× on dev and
~1.7× on test (λ=0.5), and fixed occurrences exceed broken occurrences by
~1.6–1.7×. The churn is real but the balance is clearly positive at both λs.

Per-word accuracy for the other named words (targeted re-decode):

| word | dev v2 → v3 λ=0.5 → λ=0.25 | test v2 → v3 λ=0.5 → λ=0.25 |
|---|---|---|
| dō | 1/1 → 0/1 (→`ud`) → 1/1 | 10/11 → 0/11 (→`ud`) → 10/11 |
| mēnōg | 17/17 → 17/17 → **0/17** (→`mānd`) | 38/39 → 38/39 → **0/39** (→`mānd`) |
| ēstēd | 11/11 → 11/11 → 11/11 | 36/36 → 36/36 → **1/36** (→`ēmēd` 35×) |
| šāyēd | 4/4 → 0/4 (→`pad`) → 0/4 (→`pāyēd`) | 20/20 → 0/20 (→`pad`) → 0/20 (→`pāyēd`) |
| pādixšā | 1/1 → 0/1 (→`pādāšn`) | 10/10 → 0/10 (→`pādāšn`) |
| kard | 2/16 → 16/16 → 16/16 | 0/35 → 34/35 → 34/35 |
| dānāg | 0/4 → 4/4 → 4/4 | 0/21 → 21/21 → 21/21 |
| wināh | 0/11 → 11/11 → 11/11 | 0/15 → 15/15 → 15/15 |
| ēdōn | 0/5 → 5/5 → 5/5 | 0/26 → 13/26 → 13/26 |
| frāz | 0/7 → 7/7 → 7/7 | 0/11 → 11/11 → 11/11 |

Two λ-specific findings that matter for the freeze decision:

- **dō breaks only at λ=0.5** (test 10/11 → 0/11) and recovers at λ=0.25
  (10/11). The λ=0.5 breakage is a prior-strength effect, not an emission
  effect.
- **mēnōg and ēstēd break only at λ=0.25.** `mēnōg` goes 17/17 → 0/17 on
  dev and 38/39 → 0/39 on test (v3 picks `mānd` every time); `ēstēd` stays
  11/11 on dev but goes 36/36 → 1/36 on test (v3 picks `ēmēd` 35×). The
  λ=0.25 decoder gain (+0.77pp over λ=0.5 on test) is bought by breaking
  two of the most frequent words in the corpus (38 + 35 = 73 test
  occurrences). At λ=0.5 neither word is touched.

### 1.4 Category analysis — is the gain limited to a few categories?

Occurrence-weighted shares (λ=0.5 unless noted). "Vowel-initial" = first
letter in {a, ā, e, ē, i, ī, o, ō, u, ū, ə, ʾ}. "Function words" = the closed
set {ud, az, pad, abāg, andar, čiyōn, ka, kū, tā, agar, ēdōn, pas, pēš, ham,
har, čand, ay, be, ān, ī, ēn, ōy, nē, ō} (dō is a numeral and tan a noun, so
neither is counted here).

| | dev broken | dev fixed | test broken | test fixed |
|---|---|---|---|---|
| occurrences / distinct words | 60 / 25 | 127 / 64 | 176 / 55 | 275 / 94 |
| vowel-initial share of occ | 10.0% | 15.7% | 9.7% | 10.9% |
| length ≤ 3 / 4–5 / ≥ 6 (occ) | 23 / 23 / 14 | 4 / 66 / 57 | 33 / 83 / 60 | 11 / 157 / 107 |
| function-word occ | 0 | 7 | 0 | 19 |
| top-5 words' share of occ | 53% | 33% | 43% | 34% |

At λ=0.25 the picture is the same shape, more extreme on the broken side:
test broken top-5 = 59% of broken occurrences (mēnōg 38, ēstēd 35, gyāg 22,
šāyēd 20, būd 14); test fixed top-5 = 28%.

Findings:

1. **The gain is broad, not a single class.** The fixed set spans 64 dev
   words / 94 test words (132 at λ=0.25), across all lengths and both
   initials. Only ~11–16% of fixed occurrences are vowel-initial — so
   `EM-REPORT.md`'s framing ("the vowel-initial words the soft EM learned")
   overstates the mechanism at top-1: soft EM did learn first-char vowel
   emissions (§3 of that report), but most of the words it actually fixes at
   top-1 are consonant-initial mid/long words (kard, wināh, frāz, čašm,
   gēhān, dānāg, …), typically words v2 lost to a short rival (`ka`, `nē`,
   `az`, `ī`, `mad`, `pad`). The fix is whole-word disambiguation, not
   vowel-initial rescue.
2. **The damage is more concentrated than the gain.** Top-5 broken words are
   43–53% of all broken occurrences at λ=0.5 (59–63% at λ=0.25), vs 28–34%
   for the top-5 fixed words. The breakage is a short head of very frequent
   words (gyāg, šāyēd, būd, dō, pādixšā; plus mēnōg/ēstēd at λ=0.25),
   while the gain has a long tail (89 test words beyond the top 5 at λ=0.5).
3. **Breakage skews short, fixes skew mid/long.** Broken: 38% (dev) / 19%
   (test) of occurrences are ≤3-letter words; fixed: 3% / 4%. The words v3
   loses are short words whose sign string is nearly identical to a longer
   rival's (tan/tō, dō/ud, gyāg/dānāg, būd/band).
4. **Only one clean swap pair: gyāg ↔ dānāg** (both splits, both λs).
   v2 reads `dānāg`'s signs as `gyāg`; v3 reads `gyāg`'s signs as `dānāg`.
   Everything else is a one-directional flip.
5. **Prefix-loss is a minor pattern, not the story.** Only 3 dev words
   (dāštan→dāšt, widārdan→widārd, tuwāngarīh→tuwān) and 2 test words
   (dāštan→dāšt, tuwāngarīh→tuwān) break to a prefix of the true word.
6. **No function words break at λ=0.5** (0 occurrences on both splits), and
   7 dev / 19 test fixed occurrences are function words (ēdōn, čand, …).
   The breakage hits content words, several of them among the most frequent
   in the corpus.

**Verdict on breadth: broad gain, concentrated damage.** The improvement is
spread over ~100 words and is not confined to vowel-initial, short, long, or
function words — but the cost is concentrated in ~5 very frequent words that
v3 gets completely wrong at top-1. Both halves of that sentence are true and
both matter for the freeze call.

### 1.5 Does the LM paper over the breakage? (test, λ=0.5)

Rescored from the cached test candidate files with the frozen LM (β=0.5).

- **Broken-set words** (the 55 words v3 breaks; 237 total test occurrences
  of those words): v2 base 181/237 → v2+LM 141/237; v3 base 5/237 → v3+LM
  73/237. The LM recovers 68 of the 176 broken occurrences (38.6%), e.g.
  gyāg 0→8, būd 0→7, pādixšā 0→5, nēkīh 0→6, dō 0→4 — but it recovers
  nothing for gētīg (0/11), ēwēnag (0/7), frašn (0/4), rāyēnīdan (0/4).
  Net on these words the combined system is still worse under v3
  (73 vs 141 correct).
- **Fixed-set words** (the 94 words v3 fixes; 461 total test occurrences):
  v2 base 110/461 → v2+LM 173/461; v3 base 385/461 → v3+LM 332/461. The LM
  actually costs v3 53 occurrences here against its own base (worst single
  overrule: kard 34→16), but v3+LM still beats v2+LM by +159 on these words.
- **Net:** the combined gain (+234 words, 43.99% → 47.40%) is +91 on the
  broken+fixed word sets and ~+143 on all other words — words neither map
  fixes or breaks at top-1, where v3's better top-5 (59.53% vs 55.59%)
  puts the true word in the lattice for the LM to find.

So no: the LM does **not** mostly paper over the breakage (it recovers
~39% of broken occurrences), and the combined gain does **not** come from
the LM rescuing broken words — it comes from the fixed words plus the
wider top-5 lattice. The breakage survives into the combined system as a
real, visible cost on gyāg / šāyēd / būd / dō / pādixšā.

### 1.6 The +2.2pp figure — origin (verified from the result files)

- **+2.22pp is the DECODER-ONLY gain at λ=0.25 on test:** v3 43.21% vs v2
  40.99% (43.21 − 40.99 = 2.22). Sources: `lm_eval_v3.json`,
  `test_lam0.25.base_exact1` = 0.43214; `decoder_eval.json` headline v2 =
  0.40992 (2,803/6,838 vs 2,955/6,838 = +152 words).
- **The headline combined-system gain is +3.41pp:** v3+LM 47.40% vs v2+LM
  43.99% (47.40 − 43.99 = 3.41; 3,242 vs 3,008 = +234 words), λ=0.5,
  β=0.5. Sources: `lm_eval_v3.json` `test_lam0.5.lm_exact1` = 0.47397;
  `lm/eval_test.json` `lm_exact1` = 0.43989.
- **Decoder-only at λ=0.5 is +1.45pp:** 42.44% vs 40.99%
  (`test_eval_v3_lam05.json` decoder_exact1 = 0.42439; +99 words).
- **Caveat on the λ=0.25 comparison:** it pits v3-at-λ=0.25 against
  v2-at-λ=0.5 — v2 was never run at λ=0.25 on test. The like-for-like dev
  figure is +3.48pp (v3-at-λ=0.25 45.71% vs v2-at-λ=0.25 42.23%).
- The clarification note recording this has been added to `EM-REPORT.md`
  next to the +2.2pp mention (§1.6 wording); nothing else in that file was
  changed.

### 1.7 Incidental finding — alphabet sizes

`EM-REPORT.md` §4 note (ii) says "the v3 alphabet has 36 chars vs v2's 37".
Measured from the committed map files (distinct chars in the top-5 rows,
which is also what `decoder.Emissions` builds its alphabet from): **v2 =
35 chars, v3 = 36 chars**. The substantive point of the note still holds —
`ž` never appears in any v3 top-5 row, it occurs in 1 train word and 0
dev/test words, so it cannot affect any reported number — but the "37"
figure does not match the map files. (Recorded here only; `EM-REPORT.md`
was not edited on this point.)

### 1.8 Full broken / fixed lists

### DEV λ=0.5 BROKEN (60 occ, 25 words)
| word | occ | signs | v3 picks |
|---|---|---|---|
| tan | 11 | تاا | tō |
| gyāg | 7 | صقآغی | dānāg |
| būd | 6 | بات | band |
| dāštan | 4 | صقثفقفتاا | dāšt |
| šāyēd | 4 | فقفقثصت | pad |
| gētīg | 3 | ئصتثب | dīd |
| kēn | 3 | یثآا | ān |
| ristāxēz | 2 | جئضتخقثصل | nēst |
| syā | 2 | ضقفقث | šāh |
| zrēh | 2 | گجخقث | rāh |
| ēwēnag | 2 | خقآثآی | āšnāg |
| anōšag | 1 | غآافقثی | huniyāg |
| apādyāb | 1 | خلختخقفل | abāz |
| dō | 1 | ثب | ud |
| frašn | 1 | فلجفقثآا | ān |
| hōmēn | 1 | غآسثآا | mān |
| menēd | 1 | سثآصت | mānēd |
| nēkīh | 1 | اثآیصقث | wāng |
| pādixšā | 1 | فلختغفقفقث | pādāšn |
| spēd | 1 | ئئفلصت | dīd |
| tuwāngarīh | 1 | تابغآئجصقث | tuwān |
| widārdan | 1 | اتغنتاا | widārd |
| wizārišn | 1 | اچغجفقثآا | wārān |
| ēmēd | 1 | غثشصت | kāmēd |
| ēwtāg | 1 | خقآتغی | āšnāg |

### DEV λ=0.5 FIXED (127 occ, 64 words)
| word | occ | signs | v2 picked |
|---|---|---|---|
| kard | 14 | یات | ka |
| wināh | 11 | ااغصق | nē |
| frāz | 7 | فلاخل | az |
| abāyēd | 5 | خلغصت | pād |
| ēdōn | 5 | غصتااا | ī |
| dānāg | 4 | صقثآغی | gyāg |
| gēhān | 4 | ئصقثآ | dēn |
| čašm | 4 | چفقثم | hēm |
| abārōn | 3 | خلغجاا | bār |
| gōspand | 3 | ثآئئفلائ | pad |
| homānāg | 3 | غآسغآغی | mānāg |
| panǰom | 3 | فلاچام | az |
| spitāmān | 3 | ضلصتغمقثآا | stāyēnd |
| azarmān | 2 | غگجمقثآ | kēn |
| dastwar | 2 | ئضتابج | stabr |
| dānāgīh | 2 | صقثآغیصقث | anāgīh |
| garān | 2 | ئجغآ | ān |
| hēnd | 2 | غآهائ | mad |
| pašēmānīh | 2 | فلفقفقمقثآصقث | xēšmēnīh |
| čand | 2 | چائ | ud |
| abarwēztar | 1 | خلجاصلتج | pad |
| andarmāh | 1 | غآئجشخقث | māh |
| asmān | 1 | غضقمقثآا | asēmēn |
| awināhīh | 1 | غآاغصقصقث | anāhīd |
| darmān | 1 | ئجمقثآا | dēn |
| dādestān | 1 | صتضتغآا | stān |
| dādārīh | 1 | صتغجصقث | dārēd |
| dām | 1 | صقثم | hēm |
| dānišn | 1 | صقثآفقثآ | dēwān |
| dārēnd | 1 | صقثنقآئ | hēnd |
| dāšn | 1 | صقثفقثآا | dēn |
| dāšt | 1 | صقثفقفت | bēšēd |
| frārōntar | 1 | فلجغجااتج | pad |
| guftārīh | 1 | ثآفلتغجصقث | dādārīh |
| gāhānbār | 1 | صقثضقثآبغج | dēwār |
| gōwēd | 1 | ثهااصت | mad |
| kayādurbōzēd | 1 | یاصقفتااباچصت | šawēd |
| mehmānīh | 1 | سخقثمقثآصقث | xēšmēnīh |
| mīrēd | 1 | ثشصتااصت | mad |
| nasā | 1 | اضقثث | nē |
| panāh | 1 | فلاخقث | šāh |
| paristišn | 1 | فلجئضتفقثآ | frēstād |
| parwarišn | 1 | فلجاجفقثآ | frašn |
| petyārag | 1 | فلتخقثجی | pārag |
| purrmāh | 1 | فلاجشخقث | māh |
| rēmanīh | 1 | جثهاصقث | nē |
| rōšntar | 1 | جافقثآاتج | nayēnd |
| rōšnīh | 1 | جافقثآصقث | rašnīh |
| srōšōčaranām | 1 | ئئجافقثآچجاغم | wahrām |
| sām | 1 | ضقثم | hēm |
| sār | 1 | ضقثج | har |
| sāsān | 1 | ضقثضقثآا | hēnd |
| sāxtag | 1 | ضقفقفتی | sahēd |
| tuxšāg | 1 | تاغفقفقثی | tāg |
| tuxšāgīh | 1 | تاغفقفقثیصقث | tuhīgīh |
| tīr | 1 | تئج | tar |
| warz | 1 | انلا | war |
| wehān | 1 | اصقثآ | ēn |
| widerēd | 1 | اتئجصتا | widard |
| xrafstar | 1 | غجفلضتج | rāst |
| zyān | 1 | گخقثآ | zāyišn |
| zēnhār | 1 | گثآخقثج | zōhr |
| āsānīh | 1 | غضقثآصقث | sīh |
| čahārom | 1 | چخقثجام | ham |

### DEV λ=0.25 BROKEN (71 occ, 22 words)
| word | occ | signs | v3 picks |
|---|---|---|---|
| mēnōg | 17 | سثآائ | mānd |
| tan | 11 | تاا | tō |
| gyāg | 7 | صقآغی | dānāg |
| būd | 6 | بات | band |
| dāštan | 4 | صقثفقفتاا | dāšt |
| šāyēd | 4 | فقفقثصت | pāyēd |
| gētīg | 3 | ئصتثب | dīd |
| ristāxēz | 2 | جئضتخقثصل | nēst |
| syā | 2 | ضقفقث | šāh |
| zrēh | 2 | گجخقث | rāh |
| ēwēnag | 2 | خقآثآی | āšnāg |
| anōšag | 1 | غآافقثی | huniyāg |
| apādyāb | 1 | خلختخقفل | abāz |
| frašn | 1 | فلجفقثآا | rān |
| menēd | 1 | سثآصت | mānēd |
| nēkīh | 1 | اثآیصقث | wāng |
| pādixšā | 1 | فلختغفقفقث | pādāšn |
| tuwāngarīh | 1 | تابغآئجصقث | anērīh |
| widārdan | 1 | اتغنتاا | widārd |
| wizārišn | 1 | اچغجفقثآا | wārān |
| ēmēd | 1 | غثشصت | kāmēd |
| ēwtāg | 1 | خقآتغی | āšnāg |

### DEV λ=0.25 FIXED (162 occ, 87 words)
| word | occ | signs | v2 picked |
|---|---|---|---|
| kard | 14 | یات | ka |
| wināh | 11 | ااغصق | nē |
| padiš | 9 | فلتفقث | pad |
| frāz | 7 | فلاخل | az |
| mān | 5 | سغآ | ān |
| ēdōn | 5 | غصتااا | ī |
| dānāg | 4 | صقثآغی | gyāg |
| gēhān | 4 | ئصقثآ | dēn |
| čašm | 4 | چفقثم | hēm |
| abārōn | 3 | خلغجاا | bār |
| gōspand | 3 | ثآئئفلائ | pad |
| homānāg | 3 | غآسغآغی | mānāg |
| panǰom | 3 | فلاچام | az |
| spitāmān | 3 | ضلصتغمقثآا | stāyēnd |
| azarmān | 2 | غگجمقثآ | kēn |
| bun | 2 | باا | be |
| dānāgīh | 2 | صقثآغیصقث | anāgīh |
| garān | 2 | ئجغآ | ān |
| hunar | 2 | غآاج | har |
| hunsandīh | 2 | غآاصقآئصقث | narsēh |
| hēnd | 2 | غآهائ | mad |
| pašēmānīh | 2 | فلفقفقمقثآصقث | xēšmēnīh |
| pursīd | 2 | فلاائئصتا | pad |
| uzmāyišn | 2 | غآگشغئفقثآا | zamān |
| čand | 2 | چائ | ud |
| abarwēztar | 1 | خلجاصلتج | pad |
| ahlāyīhiz | 1 | خقثجغئصقثچ | ahlāyīh |
| andarmāh | 1 | غآئجشخقث | māh |
| asmān | 1 | غضقمقثآا | asēmēn |
| awināhīh | 1 | غآاغصقصقث | anāhīd |
| baxtāfrīd | 1 | بختخلجصت | dārēd |
| bādag | 1 | بختی | abāg |
| bārag | 1 | بغجی | bār |
| bōxtēd | 1 | باختصت | bawēd |
| dahišnān | 1 | صقثفقثآغآ | dēwān |
| darmān | 1 | ئجمقثآا | dēn |
| duzdīh | 1 | ثآچئصقث | nē |
| dādārīh | 1 | صتغجصقث | dārēd |
| dām | 1 | صقثم | hēm |
| dānišn | 1 | صقثآفقثآ | dēwān |
| dārēnd | 1 | صقثنقآئ | hēnd |
| dāšn | 1 | صقثفقثآا | dēn |
| dāšt | 1 | صقثفقفت | bēšēd |
| frārōntar | 1 | فلجغجااتج | pad |
| guftārīh | 1 | ثآفلتغجصقث | dādārīh |
| gāhānbār | 1 | صقثضقثآبغج | dēwār |
| gōwēd | 1 | ثهااصت | mad |
| hagriz | 1 | غینلا | agar |
| hamtāg | 1 | غمتغی | hamāg |
| handarz | 1 | غآئنل | har |
| kadār | 1 | یتغج | kār |
| kayādurbōzēd | 1 | یاصقفتااباچصت | šawēd |
| kārd | 1 | یغنتا | kār |
| mehmānīh | 1 | سخقثمقثآصقث | xēšmēnīh |
| mīrēd | 1 | ثشصتااصت | mad |
| nāmag | 1 | اغشی | nām |
| pahlomtar | 1 | فلخقثجاستج | šāyēd |
| panāh | 1 | فلاخقث | šāh |
| paristišn | 1 | فلجئضتفقثآ | frēstād |
| parwarišn | 1 | فلجاجفقثآ | frašn |
| penān | 1 | فلاغآ | ān |
| petyārag | 1 | فلتخقثجی | pārag |
| purrmāh | 1 | فلاجشخقث | māh |
| pāk | 1 | فلغی | abāg |
| pōst | 1 | فلاضتا | pad |
| rēmanīh | 1 | جثهاصقث | nē |
| rōšntar | 1 | جافقثآاتج | nayēnd |
| rōšnīh | 1 | جافقثآصقث | rašnīh |
| spāhbed | 1 | ضلخقثفلتا | spāh |
| srōšōčaranām | 1 | ئئجافقثآچجاغم | wahrām |
| stōr | 1 | ضتاج | sar |
| sām | 1 | ضقثم | hēm |
| sār | 1 | ضقثج | har |
| sāsān | 1 | ضقثضقثآا | hēnd |
| sāxtag | 1 | ضقفقفتی | sahēd |
| tuxšāg | 1 | تاغفقفقثی | tāg |
| tuxšāgīh | 1 | تاغفقفقثیصقث | tuhīgīh |
| tīr | 1 | تئج | tar |
| warz | 1 | انلا | war |
| wehān | 1 | اصقثآ | ēn |
| widerēd | 1 | اتئجصتا | widard |
| xrafstar | 1 | غجفلضتج | rāst |
| zyān | 1 | گخقثآ | zāyišn |
| zēnhār | 1 | گثآخقثج | zōhr |
| ābān | 1 | خلغآا | ān |
| āsānīh | 1 | غضقثآصقث | sīh |
| čahārom | 1 | چخقثجام | ham |

### TEST λ=0.5 BROKEN (176 occ, 55 words)
| word | occ | signs | v3 picks |
|---|---|---|---|
| gyāg | 22 | صقآغی | dānāg |
| šāyēd | 20 | فقفقثصت | pad |
| būd | 14 | بات | band |
| dō | 10 | ثب | ud |
| pādixšā | 10 | فلختغفقفقث | pādāšn |
| nēkīh | 8 | اثآیصقث | wāng |
| ēwēnag | 7 | خقآثآیا | āšnāg |
| dāštan | 5 | صقثفقفتاا | dāšt |
| šādīh | 5 | فقفتصقث | āštīh |
| anōšag | 4 | غآافقثی | huniyāg |
| frašn | 4 | فلجفقثآا | pahān |
| gētīg | 4 | ئصتثب | dīd |
| namāz | 4 | اسخل | wāz |
| pīr | 4 | فلئج | pad |
| rāyēnīdan | 4 | جغصقآصتاا | rāyēnēd |
| kēn | 3 | یثآا | ān |
| spāh | 3 | ئئفلخقث | gāh |
| abēbīm | 2 | خلثبثم | āwām |
| driyōšīh | 2 | ئنقآفقثصقث | drahnāy |
| hamīh | 2 | غشصقث | māh |
| wahrām | 2 | اجغجغم | wārom |
| wizārišn | 2 | اچغجفقثآا | wārān |
| xwarišn | 2 | غآجفقثآ | nišān |
| čīnēd | 2 | چثآصت | čand |
| abespārd | 1 | خلضلغنتا | afsārd |
| aswār | 1 | غصقآبغج | xwār |
| aštād | 1 | غفقفتخت | dād |
| bēwarasp | 1 | بثآجغضلا | bār |
| bīmgēntar | 1 | بثشیثآتج | āmār |
| dusraw | 1 | ثآئئجابا | nē |
| dušxwaršt | 1 | ثآفقفقثآاجفقفت | dārēd |
| dādār | 1 | صقفتغج | dāštār |
| frāydādār | 1 | فلجغصقفتغج | wirāstār |
| frēbēd | 1 | فلجئفلصت | pursīd |
| gumēzišn | 1 | ثآسصلفقثآا | gēhān |
| gōz | 1 | ثآچ | ēn |
| katān | 1 | غمتتغآ | ān |
| mizdwar | 1 | سگثآبج | mār |
| mēnišn | 1 | سثآفقثآا | mānišn |
| pēšyōtan | 1 | فلئفقفقآتاا | pad |
| rasēd | 1 | جئئصتا | nēst |
| razm | 1 | نلم | ram |
| ristāxēz | 1 | جئضتخقثصل | nēst |
| rāyēnāg | 1 | جغصقآغی | āšnāg |
| stariz | 1 | ضتجچ | druz |
| stāyišn | 1 | ضتغئفقثآا | sāsān |
| syā | 1 | ضقفقث | šāh |
| tagīgīh | 1 | تیظصقث | gāh |
| tišnagīh | 1 | تفقثآیصقث | tuxšāgīh |
| tuwāngarīh | 1 | تابغآئجصقث | tuwān |
| wisp | 1 | اضلا | was |
| wāspuhragān | 1 | ااغضلاغجیغآ | aswārān |
| zrēh | 1 | گجخقث | rāh |
| čihrāb | 1 | چصقثجخلا | čahār |
| ēwtāg | 1 | خقآتغیا | āšnāg |

### TEST λ=0.5 FIXED (275 occ, 94 words)
| word | occ | signs | v2 picked |
|---|---|---|---|
| kard | 34 | یات | ka |
| dānāg | 21 | صقثآغی | gyāg |
| wināh | 15 | ااغصق | nē |
| ēdōn | 13 | غصتااا | ī |
| frāz | 11 | فلاخل | az |
| gōwēd | 9 | ثهاااصت | mad |
| rōšnīh | 9 | جافقثآصقث | rašnīh |
| wahmān | 8 | اخقثمقثآ | ān |
| gēhān | 7 | ئصقثآ | dēn |
| zyān | 7 | گخقثآ | zāyišn |
| hēnd | 6 | غآهائ | mad |
| abēzag | 5 | خلصلیا | ī |
| čand | 5 | چائ | ud |
| dām | 4 | صقثم | hēm |
| garān | 4 | ئجغآ | ān |
| homānāg | 4 | غآسغآغی | hōmānāg |
| čahārom | 4 | چخقثجام | čār |
| asmān | 3 | غضقمقثآ | asēmēn |
| dāmān | 3 | صقثمقثآا | dēn |
| dānišn | 3 | صقثآفقثآ | dēwān |
| dānāgīh | 3 | صقثآغیصقث | anāgīh |
| dāšt | 3 | صقثفقفت | bēšēd |
| homānāgīh | 3 | غآسغآغیصقث | hōmānāg |
| spitāmān | 3 | ئئفلصتغمقثآ | daštān |
| spāhbed | 3 | ضلخقثفلتا | spāh |
| tuxšāg | 3 | تاغفقفقثی | tāg |
| framān | 2 | فلجمقثآا | kēn |
| frāsiyāg | 2 | فلجغئصقثی | rāy |
| gāhānbār | 2 | صقثضقثآبغج | dēwār |
| harwisp | 2 | غجاضلا | asp |
| mīrēd | 2 | ثشصتااصتا | mad |
| padīrift | 2 | فلتئجفلتا | pad |
| panāh | 2 | فلاخقثصقث | šādīh |
| parward | 2 | فلجانت | pad |
| parwarišn | 2 | فلجاجفقثآ | frašn |
| petyārag | 2 | فلتخقثجی | pārag |
| tuxšāgīh | 2 | تاغفقفقثیصقث | tuhīgīh |
| xrafstar | 2 | غجفلضتج | rāst |
| zanēd | 2 | گاصت | zad |
| ērānwēz | 2 | غئجغآاصلا | ērān |
| abarwēzīh | 1 | خلجاصلصقث | frabīh |
| abzōnīgān | 1 | خلگااظغآا | pēšagān |
| anespāsān | 1 | غآئئفلغضقثآ | ōyšān |
| awināhīh | 1 | غآاغصقصقث | anāhīd |
| burd | 1 | بانتا | bar |
| bārag | 1 | بغجی | bār |
| bērōn | 1 | بئجااا | bar |
| dastwar | 1 | ئضتابج | stabr |
| drāyānǰōyišnīh | 1 | ئجغصقثآثآئفقثآصقث | rāyēnišnīhā |
| drōd | 1 | ئجات | rad |
| dušxwārīh | 1 | ثآفقفقثآغجصقث | dādārīh |
| dānāgtar | 1 | صقثآغیتج | dēnār |
| dār | 1 | صقثج | har |
| dārišn | 1 | صقثجفقثآا | dēn |
| frasāwandīh | 1 | فلجضقثآائصقث | frašnīh |
| griftār | 1 | ئجفلتغج | dādār |
| gumārdag | 1 | ثآسغنتی | gumārd |
| gōspand | 1 | ثآئئفلائ | pad |
| hamgenīh | 1 | غشیاصقث | may |
| hāwištān | 1 | خقثآفقفتغآا | ōyšān |
| karsāsp | 1 | یجضقثضل | rasēd |
| mehmānīh | 1 | سخقثمقثآصقث | xēšmēnīh |
| mādagwarīhā | 1 | سختیاجصقث | mādar |
| māh | 1 | سصقث | ī |
| māništ | 1 | سغآئفقفتا | mānēd |
| mēdyārim | 1 | سصتصقثجم | hēm |
| mēdōšim | 1 | سصتایفقفقم | dahēm |
| nišāst | 1 | افقفقثضتا | nēst |
| nišēmag | 1 | افقفقشی | hēm |
| nāmčištīg | 1 | اغمچفقفتظ | wāzēd |
| pahrēzišn | 1 | فلخقثجصلفقثآا | pāhrēz |
| pahrēzēd | 1 | فلخقثجصلصت | frēbēd |
| pursīdār | 1 | فلاائئصتغج | wastār |
| pānzdahom | 1 | فلغآچصقثآم | šāyēm |
| pāy | 1 | فلخق | šāh |
| rōšn | 1 | جافقثآ | rašn |
| spāsdār | 1 | ضلغصقصقثج | spāh |
| stōr | 1 | ضتاج | sar |
| sām | 1 | ضقثم | hēm |
| sāmān | 1 | ضقثمقثآ | asēmēn |
| sāsān | 1 | ضقثضقثآ | ēn |
| tom | 1 | تم | tis |
| tīr | 1 | تئج | tar |
| wahāg | 1 | اخقثی | wād |
| wasyār | 1 | ائئصقثج | wīr |
| widerēd | 1 | اتئجصتا | widard |
| wināhgār | 1 | ااغصقیغج | wasyār |
| wināhgārīh | 1 | ااغصقیغجصقث | ayārīh |
| xrafstarān | 1 | غجفلضتجغآ | rāstān |
| xwarāsān | 1 | غآجغضقثآ | rāy |
| zamān | 1 | گمقثآ | kēn |
| ān | 1 | فلجخقثآ | rāy |
| ārāstāyān | 1 | غجغضتغصقثآ | rāstān |
| ōsānēd | 1 | غآضقثآصتا | hēnd |

### TEST λ=0.25 BROKEN (217 occ, 43 words)
| word | occ | signs | v3 picks |
|---|---|---|---|
| mēnōg | 38 | سثآائ | mānd |
| ēstēd | 35 | ظاثهاصت | ēmēd |
| gyāg | 22 | صقآغی | dānāg |
| šāyēd | 20 | فقفقثصت | pāyēd |
| būd | 14 | بات | band |
| pādixšā | 10 | فلختغفقفقث | pādāšn |
| nēkīh | 8 | اثآیصقث | wāng |
| ēwēnag | 7 | خقآثآیا | āšnāg |
| dāštan | 5 | صقثفقفتاا | dāšt |
| šādīh | 5 | فقفتصقث | āštīh |
| anōšag | 4 | غآافقثی | huniyāg |
| frašn | 4 | فلجفقثآا | pahān |
| gētīg | 4 | ئصتثب | dīd |
| rāyēnīdan | 4 | جغصقآصتاا | rāyēnēd |
| spāh | 3 | ئئفلخقث | šāh |
| abēbīm | 2 | خلثبثم | āwām |
| wahrām | 2 | اجغجغم | wārom |
| wizārišn | 2 | اچغجفقثآا | wārān |
| xwarišn | 2 | غآجفقثآ | nihān |
| čīnēd | 2 | چثآصت | čand |
| ī | 2 | ب | be |
| abespārd | 1 | خلضلغنتا | afsārd |
| aswār | 1 | غصقآبغج | xwār |
| bēwarasp | 1 | بثآجغضلا | šnās |
| dādār | 1 | صقفتغج | dāštār |
| frāydādār | 1 | فلجغصقفتغج | wirāstār |
| frēbēd | 1 | فلجئفلصت | pursīd |
| gumēzišn | 1 | ثآسصلفقثآا | gēhān |
| mizdwar | 1 | سگثآبج | mār |
| mēnišn | 1 | سثآفقثآا | mānišn |
| pad | 1 | لاا | ō |
| rasēd | 1 | جئئصتا | nēst |
| razm | 1 | نلم | ram |
| ristāxēz | 1 | جئضتخقثصل | nēst |
| stāyišn | 1 | ضتغئفقثآا | sāsān |
| syā | 1 | ضقفقث | šāh |
| tišnagīh | 1 | تفقثآیصقث | tuxšāgīh |
| tuwāngarīh | 1 | تابغآئجصقث | anērīh |
| ud | 1 | صقي | abāg |
| wisp | 1 | اضلا | was |
| zrēh | 1 | گجخقث | rāh |
| ēwtāg | 1 | خقآتغیا | āšnāg |
| ōyšān | 1 | غآئفقفقثآ | nišān |

### TEST λ=0.25 FIXED (369 occ, 132 words)
| word | occ | signs | v2 picked |
|---|---|---|---|
| kard | 34 | یات | ka |
| dānāg | 21 | صقثآغی | gyāg |
| pursīd | 20 | فلاائئصت | pad |
| wināh | 15 | ااغصق | nē |
| ēdōn | 13 | غصتااا | ī |
| padiš | 12 | فلتفقث | pad |
| frāz | 11 | فلاخل | az |
| gōwēd | 9 | ثهاااصت | mad |
| rōšnīh | 9 | جافقثآصقث | rašnīh |
| wahmān | 8 | اخقثمقثآ | ān |
| gēhān | 7 | ئصقثآ | dēn |
| zyān | 7 | گخقثآ | zāyišn |
| bun | 6 | باا | be |
| hēnd | 6 | غآهائ | mad |
| abēzag | 5 | خلصلیا | ī |
| čand | 5 | چائ | ud |
| dām | 4 | صقثم | hēm |
| garān | 4 | ئجغآ | ān |
| handarz | 4 | غآئنل | har |
| way | 4 | اع | nē |
| wīr | 4 | ائج | war |
| čahārom | 4 | چخقثجام | čār |
| asmān | 3 | غضقمقثآ | asēmēn |
| dāmān | 3 | صقثمقثآا | dēn |
| dānišn | 3 | صقثآفقثآ | dēwān |
| dānāgīh | 3 | صقثآغیصقث | anāgīh |
| dāšt | 3 | صقثفقفت | bēšēd |
| homānāgīh | 3 | غآسغآغیصقث | hōmānāg |
| kadār | 3 | یتغج | kār |
| pēšag | 3 | فلئفقثی | pēš |
| spitāmān | 3 | ئئفلصتغمقثآ | daštān |
| spāhbed | 3 | ضلخقثفلتا | spāh |
| tuxšāg | 3 | تاغفقفقثی | tāg |
| ādurbād | 3 | ختاافلخت | dād |
| ayāsrim | 2 | غصقثئئجم | hēm |
| bārag | 2 | بغجی | bār |
| dard | 2 | ئنت | rad |
| framān | 2 | فلجمقثآا | kēn |
| frāsiyāg | 2 | فلجغئصقثی | rāy |
| grāmīg | 2 | ئجغشظ | rāg |
| gāhānbār | 2 | صقثضقثآبغج | dēwār |
| hunar | 2 | غآاج | har |
| karb | 2 | یجفل | rāz |
| kustag | 2 | یاضتیا | kas |
| kūm | 2 | عطم | kū |
| mīrēd | 2 | ثشصتااصتا | mad |
| padīrift | 2 | فلتئجفلتا | pad |
| panāh | 2 | فلاخقثصقث | šādīh |
| parward | 2 | فلجانت | pad |
| parwarišn | 2 | فلجاجفقثآ | frašn |
| petyārag | 2 | فلتخقثجی | pārag |
| stō | 2 | ضتابا | ast |
| tuxšāgīh | 2 | تاغفقفقثیصقث | tuhīgīh |
| xrafstar | 2 | غجفلضتج | rāst |
| zanēd | 2 | گاصت | zad |
| ābān | 2 | خلغآ | ān |
| ērānwēz | 2 | غئجغآاصلا | ērān |
| abarwēzīh | 1 | خلجاصلصقث | frabīh |
| abzōnīgān | 1 | خلگااظغآا | pēšagān |
| abāyist | 1 | خلغئضت | pad |
| ahunawar | 1 | خقآااج | har |
| anespāsān | 1 | غآئئفلغضقثآ | ōyšān |
| ardašīr | 1 | غنتفقثئج | ardaxšīr |
| awināhīh | 1 | غآاغصقصقث | anāhīd |
| burd | 1 | بانتا | bar |
| bērōn | 1 | بئجااا | bar |
| driyōš | 1 | ئنقآفقث | drahnāy |
| drōd | 1 | ئجات | rad |
| dušxwārīh | 1 | ثآفقفقثآغجصقث | dādārīh |
| dānāgtar | 1 | صقثآغیتج | dēnār |
| dār | 1 | صقثج | har |
| dārišn | 1 | صقثجفقثآا | dēn |
| frasāwandīh | 1 | فلجضقثآائصقث | frašnīh |
| frāztar | 1 | فلاخلتج | pad |
| griftār | 1 | ئجفلتغج | dādār |
| gugārēd | 1 | ثآیغجصتا | dārēd |
| gumārdag | 1 | ثآسغنتی | gumārd |
| gund | 1 | ثآئ | ud |
| gōspand | 1 | ثآئئفلائ | pad |
| hamgenīh | 1 | غشیاصقث | may |
| hamrīt | 1 | غشجصت | mard |
| harwispiz | 1 | غجاضلاچ | rōz |
| hāwištān | 1 | خقثآفقفتغآا | ōyšān |
| kam | 1 | غمتم | ham |
| karsāsp | 1 | یجضقثضل | rasēd |
| kustagān | 1 | یاضتیغآ | kasān |
| kāyōs | 1 | یخقآصق | ān |
| kūt | 1 | عطتا | kū |
| mehmānīh | 1 | سخقثمقثآصقث | xēšmēnīh |
| mādagwarīhā | 1 | سختیاجصقث | mādar |
| māh | 1 | سصقث | ī |
| māništ | 1 | سغآئفقفتا | mānēd |
| mēdyārim | 1 | سصتصقثجم | hēm |
| mēdōšim | 1 | سصتایفقفقم | dahēm |
| nišāst | 1 | افقفقثضتا | nēst |
| nišēmag | 1 | افقفقشی | hēm |
| nāmag | 1 | اغشی | nām |
| pahrēzišn | 1 | فلخقثجصلفقثآا | pāhrēz |
| pahrēzēd | 1 | فلخقثجصلصت | frēbēd |
| pursīdār | 1 | فلاائئصتغج | wastār |
| pāk | 1 | فلغی | abāg |
| pānzdahom | 1 | فلغآچصقثآم | šāyēm |
| pāy | 1 | فلخق | šāh |
| pētišah | 1 | فلصتفقفقث | pēš |
| radān | 1 | نتغآ | ān |
| rāγ | 1 | جغ× | rāy |
| spāsdār | 1 | ضلغصقصقثج | spāh |
| stōr | 1 | ضتاج | sar |
| sām | 1 | ضقثم | hēm |
| sāmān | 1 | ضقثمقثآ | asēmēn |
| sāsān | 1 | ضقثضقثآ | ēn |
| tarr | 1 | تجاا | rad |
| tars | 1 | تجصق | ī |
| tarsēd | 1 | تجئئصت | rasēd |
| tom | 1 | تم | tis |
| tēz | 1 | تصلا | ī |
| tīr | 1 | تئج | tar |
| uzmāyišn | 1 | غآگشغئفقثآا | zamān |
| wahāg | 1 | اخقثی | wād |
| wasyār | 1 | ائئصقثج | wīr |
| widerēd | 1 | اتئجصتا | widard |
| wināhgār | 1 | ااغصقیغج | wasyār |
| wināhgārīh | 1 | ااغصقیغجصقث | ayārīh |
| wizīd | 1 | اچصتا | nē |
| wizōst | 1 | اچاضت | was |
| xrafstarān | 1 | غجفلضتجغآ | rāstān |
| xwarāsān | 1 | غآجغضقثآ | rāy |
| zamān | 1 | گمقثآ | kēn |
| zard | 1 | گنت | rad |
| ārāstāyān | 1 | غجغضتغصقثآ | rāstān |
| čašmag | 1 | چفقثشی | hēm |
| ōsānēd | 1 | غآضقثآصتا | hēnd |


## §2. Freeze recommendation

**Recommendation (dev-based): freeze v3 (`codepoint_map_v3.json`, candidate c3)
as the main map, at λ=0.5 as the default operating configuration. Keep the v2
map file frozen as the fallback/comparison baseline. Do not adopt λ=0.25 as
the default.**

Why, in one line each:

1. **The gain is real, broad, and transfers.** Dev decoder +2.43pp (λ=0.5) /
   +3.30pp (λ=0.25); test +1.45pp / +2.22pp; combined dev +4.09pp, test
   +3.41pp. It spans 94 test words across lengths and initials, not one
   class (§1.4), and top-5 rises 57.33% → 62.26% dev / 55.59% → 59.53%
   test, which is headroom any future reranker can use.
2. **The damage is bounded and named.** At λ=0.5 the cost is 176 test
   occurrences across 55 words, concentrated in five frequent words
   (gyāg 22, šāyēd 20, būd 14 on the short spelling, dō 10, pādixšā 10) —
   and the LM recovers ~39% of the broken occurrences. The net is +99
   decoder / +234 combined on test.
3. **λ=0.5, not λ=0.25, is the right default.** λ=0.25 wins the plain
   decoder on dev (+0.87pp over λ=0.5) and test (+0.77pp), but it breaks
   mēnōg outright on both splits (dev 17/17 → 0/17, test 38/39 → 0/39)
   and ēstēd on test (36/36 → 1/36), and it *loses* on the combined system
   that actually ships (dev LM 48.57% vs 49.15%; test LM 46.99% vs 47.40%).
   Paying two top-frequency words for +0.77pp of plain-decoder accuracy
   that the LM then gives back is a bad trade.
4. **The churn has no cache-based fix — that route is closed by the user's decision.**
   The broken words are exactly the class `EM-REPORT.md` §5.1 names for a
   frequent-form cache (whole sign string → word, train data only) — but the
   user has firmly REJECTED that cache: no manual mapping for nām, šāh, or
   any other word enters the main decoder; the goal is a generalizable
   model, not a lexicon of already-known answers. **Retraction:** the
   suggestion in the earlier draft of this section to "fix the head words
   with the cache" is withdrawn. The standing breakage (gyāg, šāyēd, būd,
   dō, pādixšā) must be fixed by a generalizable mechanism (a better
   alignment/scoring model, roadmap step 6), not by memorized mappings.
   No cache was built or used anywhere in the numbers in this report: every
   figure here comes from the committed `decoder.py`/`rescore.py` machinery
   with the v2/v3 maps and the train lexicons only.

Conditions and open items (for the user, not decided here):

- **The freeze is a map decision, not a code change.** `decoder.py` still
  loads v2's `codepoint_map.json` by default; nothing in the code was
  changed in this check. Switching the default, or the eval scripts, to v3
  needs the user's go-ahead.
- **The tan dev loss (11→0) needs no action:** it does not reproduce on
  test (0/31 under both maps) and is a train_sub-vs-train lexicon prior
  artefact.
- **The standing cost to accept explicitly:** gyāg 0/22, šāyēd 0/20, būd
  0/39 (short spelling), dō 0/11, pādixšā 0/10 at top-1 under v3 λ=0.5 on
  test, with the LM recovering only part of them (§1.5). If that cost is
  unacceptable even temporarily, the alternative is a generalizable fix
  for the class (roadmap step 6), not a cache and not staying on v2.
- **λ=0.25 stays available** as a documented secondary configuration for
  the plain decoder (43.21% test), but it must not become the default
  while it breaks mēnōg and ēstēd.
