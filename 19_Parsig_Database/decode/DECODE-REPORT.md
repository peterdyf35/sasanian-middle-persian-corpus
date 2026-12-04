# Pārsīg Database — decoding the font-mapped Book Pahlavi `Text`

**Status: map built and validated. Not a solved 1:1 decode — see §6.**
**Branch: `parsig-extract` (uncommitted). Data: `19_Parsig_Database/extracted/`. Map: `19_Parsig_Database/decode/codepoint_map.json`.**
**Date: 2026-12-04. No network calls; reads only the already-extracted JSON. No push.**

## 1. Headline numbers

| Item | Number |
|---|---|
| Lines decoded (groups 1+3, Book Pahlavi) | 3,948 with `Text` (group 1: 3,796; group 3: 152) |
| Word pairs used | 29,994 train / 6,841 test (80/20 split by line, seed 42) |
| Distinct codepoints in the map | 52 |
| (codepoint, position) keys | 117 |
| High-confidence keys (top-1 ≥ 0.90) | 11 |
| Medium (0.70–0.90) | 22 |
| Low / ambiguous (< 0.70) | 84 |
| EM convergence | score −274,630 → −196,155; mean top-1 0.635; stable after iter ~8 |
| Stability (map on each half of train) | A vs B top-1 agreement **40/42 = 95.2%** (keys with both halves ≥ 0.5) |
| Held-out word exact match | **763/5,147 = 14.8%** (decoded vs real Transcription minus short vowels) |
| Held-out skeleton exact match | 828/5,147 = 16.1% |
| Held-out char accuracy (equal-length pairs) | **2,695/4,461 = 60.4%** |
| Mehraban cross-check (diagnostic) | agree 9, disagree 23 (fonts differ — expected) |

**Bottom line:** the EM converged to a stable, position-aware map with real signal
(char-level 60% on unseen lines), but a pure codepoint map does **not** decode words
exactly (14.8%). The reason is not a failed fit — it is the data: the same codepoint
genuinely stands for several different Pahlavi signs, and disambiguation needs the
whole word plus lexical context. The single most important finding is §4.1.

## 2. Method

### 2.1 Cleaning and segmentation
- `Text` words: split on spaces; strip ZWNJ (U+200C) and tatweel (U+0640).
  ZWNJ is deterministic shaping noise, not a sign separator (verified earlier:
  P(ZWNJ follows a letter | letter non-final in word) ≈ 0.92–0.999 for one set of
  letters, ≈ 0.000–0.013 for another). Editorial marks (`[^`, `]`, `/`, `^`, `#`,
  `%`, `{`, `}`, `\`) are kept out of word pairs.
- `Transcription` words: split on spaces; strip parenthesised citations, `*`, `[]`,
  `<>`; hyphens removed (morpheme separators). Each transliteration character is
  one symbol (ā ē ī ō ū š č ž x γ δ ʾ etc.).
- `:` (U+003A) is a word by itself: it is the word **ī** (§3.1).
- Word-count match after cleaning: 2,508/3,948 lines match exactly (63.5%); the rest
  differ mostly by ±1–3 words (hyphenated Trc words written as 1 or 2 Text words).

### 2.2 Alignment model
Position-aware pair HMM, one Viterbi alignment per word pair:
- **Sign key = (codepoint, position)** with position ∈ {S single, I initial, M medial,
  F final}. 117 keys.
- A sign aligns to exactly one transliteration character; a character may be **skipped**
  (unwritten vowel) and a sign may be **skipped** (extra sign).
- **Skip probs are fixed, not learned** (learning them caused degenerate collapse in
  v1/v2 — see §2.3): short vowel 0.35, long vowel 0.08, ʾ 0.10, consonant 0.02;
  extra-sign skip 0.10 for all signs, 0.50 for word-final ا (the optional trailing
  aleph, §4.4).
- **Init:** positional alignment on SHORT words only (len ≤ 3, delta = 0 signs − chars),
  which is the most reliable subset (mean top-1 0.656, vs 0.483 for all words).
  Keys with no short-word evidence back off to the all-word delta-0 positional counts.
- **M-step:** damped (0.4 weight kept from the previous distribution) to stop
  Viterbi-EM oscillation. 15 iterations. Logograms (1 sign ↔ 2–3 chars) are excluded
  from char-level EM and recorded separately (§3.3).

### 2.3 What failed first — and the bug that caused it
Three EM variants (v1–v3) all failed before this one:
- v1 (learned skip probs): degenerate — Viterbi score swung −195k → −360k → −115k →
  −54k; mean top-1 fell 0.509 → ~0.42; map nonsense.
- v2 (pair-HMM scoring, still learned skips): full collapse — matches 83,684 → 9,500
  by iter 10; skip-sign ~96k, skip-char ~85k.
- v3 (fixed skips, only emit learned): oscillation (2-cycle), mean top-1 bounced
  0.36 ↔ 0.53; map still nonsense (b/e/n/g/i dominating as top chars for many signs).

**Root cause found while building v4:** the M-step in v1–v3 had an index-vs-ID bug —
it incremented `emit_cnt[sign_id][char_index_in_word]` instead of
`emit_cnt[sign_id][char_id]`. The char column was the character's *position* in the
word, not its identity, so counts piled up in the low-numbered columns (the first-seen
chars b/e/n/g/i). That is why all three runs produced the same b/e/n/g/i-dominated
garbage and why their scores *decreased* while the init was good. **v4 fixes that one
line, keeps the short-word init + fixed skips + damping, and converges cleanly**
(score improves monotonically, matches stabilise ~76k, mean top-1 0.635).
The lesson is recorded here so nobody re-runs v1–v3 expecting a different result.

### 2.4 Shaping-form test (negative result)
Before the EM, I tested whether the Arabic *shaping form* (isolated/initial/medial/final
as determined by the empirical forward-join set) predicts the transliteration char
better than the *index position* in the word. On short delta-0 words:
shaping-form mean top-1 = 0.61 vs index-position = 0.654. **Shaping form is not
better; the map uses index position.** The font has standard Arabic GSUB only
(isol/init/medi/fina + lam-alef ligatures), no Pahlavi-specific ligatures, so
1 codepoint = 1 glyph — the ambiguity is in the *encoding*, not in glyph shaping.

## 3. The map

Full machine-readable map: `decode/codepoint_map.json` (52 codepoints, 117 keys,
top-5 chars with probabilities and alignment counts per key, confidence flag per key,
logograms, ambiguous codepoints).

### 3.1 Confident mappings (top-1 ≥ 0.90)

| Codepoint | Pos | → char | Prob | n | Note |
|---|---|---|---|---|---|
| `:` U+003A | S | ī | 0.99 | 2,228 | the word **ī** (5,999 Text words are exactly `:`) |
| ن U+0646 | M | r | 0.98 | 808 | |
| ض U+0636 | M | s | 0.98 | 980 | Mehraban says z — fonts differ (§5) |
| ض U+0636 | I | s | 0.92 | 257 | |
| ط U+0637 | F | ū | 0.96 | 435 | long-u/o vowel sign, final |
| آ U+0622 | F | n | 0.96 | 957 | |
| ع U+0639 | I | k | 0.96 | 467 | |
| ه U+0647 | I | k | 0.96 | 370 | |
| غ U+063A | M | ā | 0.91 | 3,488 | the most frequent medial sign |
| ش U+0634 | M | m | 0.93 | 593 | |
| ج U+062C | F | r | 0.90 | 1,240 | |

### 3.2 Medium-confidence mappings (0.70–0.90, selection)

| Codepoint | Pos | → char | Prob | n |
|---|---|---|---|---|
| چ U+0686 | I | č | 0.86 | 307 |
| چ U+0686 | F | z | 0.85 | 212 |
| ظ U+0638 | F | g | 0.88 | 244 |
| ظ U+0638 | I | ē | 0.85 | 191 |
| م U+0645 | F | m | 0.81 | 1,087 |
| ب U+0628 | I | b | 0.83 | 1,188 |
| ی U+06CC | I | k | 0.79 | 1,057 |
| ی U+06CC | M | g | 0.76 | 917 |
| ی U+06CC | F | g | 0.78 | 976 |
| خ U+062E | I | a | 0.79 | 1,059 |
| ت U+062A | I | t | 0.76 | 489 |
| ت U+062A | F | d | 0.75 | 1,960 |
| ث U+062B | F | h | 0.74 | 1,235 |
| ه U+0647 | F | ē | 0.72 | 343 |
| ع U+0639 | F | y | 0.75 | 328 |
| س U+0633 | M | m | 0.89 | 500 |
| گ U+06AF | I | z | 0.89 | 226 |
| گ U+06AF | M | z | 0.90 | 202 |
| ق U+0642 | F | h | 0.84 | 249 |

Notes: ی is g medial/final but k initial; ت is t initial but d final (print
convention: final t for d, §4.5); چ is č initial but z medial/final; س is m
(medial 0.89), resolving the earlier "س puzzle" — it is **not** š in this font (§5).

### 3.3 Logograms (single sign ↔ whole word; excluded from char-level EM)

| Sign | Word | Count |
|---|---|---|
| ا U+0627 | ud | 2,416 |
| ه U+0647 | az | 505 |
| ة U+0629 | ān | 397 |
| ج U+062C | man | 63 |
| ﺀ U+FE80 | dah | 14 |
| `$` | ahreman | 12 |
| `@` | ahreman | 7 |

(`:` also appears as ud/pad/ādur/ān a few times — almost certainly alignment noise
where `:` is a divider, not ī.)

### 3.4 Ambiguous codepoints (17 flagged in the JSON)
A codepoint is flagged when a frequent position has top-1 < 0.70 or top-1/top-2 gap
< 0.20. The worst: ف U+0641 (I, M), ق U+0642 (M), ص U+0635 (I, M), ئ U+0626
(I, M, F), ا U+0627 (I, M, F), غ U+063A (I, F), ل U+0644 (M, F), م U+0645 (M),
ه U+0647 (M), ث U+062B (I, M), چ U+0686 (M), س U+0633 (I), ت U+062A (M),
ج U+062C (I), خ U+062E (M), آ U+0622 (M), ب U+0628 (M, F).
For these, **use the full top-5 distribution plus word context, never top-1 alone.**

### 3.5 Characters that (almost) never align to a sign
Short vowels a/e/i/o/u are the expected unwritten set (model skip prob 0.35 each;
long vowels ā/ē/ī/ō/ū 0.08 — long vowels ARE written, as ʾ/y/w matres). In the
final Viterbi alignments, 18,743 of 94,793 characters are skipped (≈ 20%), and the
skipped characters are overwhelmingly short vowels. No consonant is systematically
unwritten.

## 4. Findings

### 4.1 ★ U+0641 (ف) in initial position is NOT one sign — it is p, n, š, d, …
The single most important finding. The same codepoint ف, word-initial, begins words
whose transliteration starts with **p, n, š, d** (and f, b, …). Verified by direct
counts on the word pairs (not by the EM):
- `فلاا` ↔ **pad** — 1,302/1,302 occurrences.
- `فقثم` ↔ **nām** — 52/52.
- `فقفقث` ↔ **šāh** — 13 occurrences.
- `فقثآم` ↔ **drōd** — 16 occurrences.
- Trc words starting with p/š/d/n that have Text starting with ف: pad 1,305;
  šāyēd 103; pursīd 98; dēwān 50; šahrestān 39; nām 52; …

So a codepoint-only map **cannot** tell pad from nām from šāh from drōd at the first
letter. The disambiguation comes from the *rest* of the word (pad = ف-ل-ا-ا,
nām = ف-ق-ث-م, šāh = ف-ق-ف-ق-ث, drōd = ف-ق-ث-آ-م). This is consistent with Book
Pahlavi's own ambiguity (one written sign, several readings) — but p/n/š/d are
*distinct* Pahlavi letters, so the Ham-dibirih encoding collapses distinctions that
the script itself keeps. Whether that collapse is in the site's data entry or in the
font's design, the consequence for us is the same: **word-level decoding needs the
full codepoint sequence plus lexical knowledge, not a per-codepoint lookup.**
The EM reflects this honestly: ف[I] top-1 is f (0.58) with p close behind, and the
stability check splits on exactly this key (half A = f 0.55, half B = p 0.70).

### 4.2 Position matters more than the codepoint
The same codepoint maps to different chars by position, strongly and stably:
- ی: k initial (0.79) vs g medial/final (0.76/0.78).
- ت: t initial (0.76) vs d final (0.75).
- چ: č initial (0.86) vs z medial/final (0.65/0.85).
- ظ: ē initial (0.85) vs g final (0.88) vs ī medial (0.73).
- ا: w initial (0.49) vs a medial (0.64) vs d final (0.59).
- غ: h initial (0.40) vs ā medial (0.91) vs ē final (0.49).
A position-blind map would be strictly worse; the map is keyed (codepoint, position)
throughout.

### 4.3 The س puzzle, resolved: س = m in this font
س was the most diffuse frequent sign in early exploration (č, m, a, n, ā). The EM
settles it: **س medial → m (0.89), س initial → m (0.67) / č (0.29)**. So س is
(usually) the m-sign in Ham-dibirih — the opposite of Mehraban, where U+0633 is š
(§5). This is a font-convention difference, not an error in either map.

### 4.4 The optional trailing aleph is a consonant, not a vowel
Many words have variants with/without a final ا (mad ست/ستا, ka غمت/غمتا,
xrad غنت/غنتا, rāst جغضت/جغضتا, dōst ثآضت/ثآضتا). The EM says word-final ا
maps to **d (0.59) / n (0.28)**, i.e. the trailing aleph is most often an unwritten
consonant's placeholder or a real final d/n, not a vowel. That is why the skip prob
for (ا, F) was set to 0.50 — it is skipped about half the time and read as a
consonant the other half.

### 4.5 Print conventions are visible in the map
- **Final t for d:** ت final → d (0.75) vs ت initial → t (0.76). The same
  convention as the Madan print (and the page-35 textbook): word-final d is written
  with the t-sign.
- **r written with lamed (page-35 pattern) is NOT the general rule here:** ل medial
  → p (0.61) and ل final → z (0.62) — ل is not l in this font at all. The r-signs
  here are ن medial (0.98) and ج final (0.90) / ج medial (0.78).

### 4.6 Multi-codepoint signs: no evidence for them in this font
The font has no Pahlavi-specific GSUB ligatures, and the EM's single-sign model
fits with a 60% char accuracy. The Mehraban 3-codepoint š (seen+ain+ain) has no
analogue here — š is written with the same single codepoints as other sounds
(ف-initial for šāh). So the "one sign = one codepoint" assumption holds for
Ham-dibirih; the difficulty is polyvalency, not multi-codepoint signs.

## 5. Mehraban cross-check (diagnostic only — NOT ground truth)
Compared the learned Ham-dibirih map against `18_Raw_Pahlavi_Script/converter/mapping.json`
(Mehrban sign → Arabic codepoint, a different font). For the 32 (codepoint, position)
keys whose codepoint exists in both: **agree 9, disagree 23**.
Agreements include ا[M]→a, ب[I]→b, ت[I/M]→t, م[F]→m, ع[F/M]→y.
Systematic disagreements (all expected — different fonts, different codepoint
assignments for the same Pahlavi signs):
- ث U+062B: Mehraban s; Ham-dibirih h (final) / g (initial) / ē (medial).
- س U+0633: Mehraban š; Ham-dibirih m.
- ض U+0636: Mehraban z; Ham-dibirih s (0.92–0.98).
- ع U+0639: Mehraban tooth (d/g/y/e/i/š); Ham-dibirih k (initial) / y (final).
- ل U+0644: Mehraban l; Ham-dibirih p (medial) / z (final).
- چ U+0686: Mehraban c/j/ṣ; Ham-dibirih č (initial) / z (medial/final).
- ا U+0627: Mehraban a/ā/ʾ/ḥ; Ham-dibirih d (final) / w (initial).
- م U+0645: Mehraban h/m/q; Ham-dibirih m (final) / k (medial).
- ت U+062A: Mehraban t/ṭ; Ham-dibirih t (initial) / d (final).
**The learned map is the Ham-dibirih map. Mehraban must not override it.**
(A first cross-check attempt returned 0/0/114 because it looked for "U+"-prefixed
strings; mapping.json stores bare hex like "0627" in `out` lists. Fixed.)

## 6. Held-out validation (20% of lines, never used to build the map)

Decoding rule for validation: each sign → its top-1 char from the map
(position-aware); compare against the real Transcription with short vowels removed
(a/e/i/o/u — the expected unwritten set). Test words: 5,147 (after excluding
logograms and junk-char pairs). Unknown sign keys in test: 13 (rare Hebrew/editorial
chars only).

- **Word exact match: 763/5,147 = 14.8%.**
- Skeleton exact match (vowels stripped from the decoded string too): 828/5,147 = 16.1%.
- **Char accuracy on equal-length pairs: 2,695/4,461 = 60.4%.**

The gap between char accuracy (60%) and word accuracy (15%) is expected: a word
needs *every* sign right, and with ~60% per-sign accuracy a 4-sign word is
≈ 0.6⁴ ≈ 13% likely to be fully right. The word accuracy is additionally capped
by genuinely ambiguous signs (p/f share a sign; ف-initial is p/n/š/d) that no
codepoint-only decoder can resolve.

### Good examples (decoded == real minus short vowels)
| Text | Transcription | Decoded |
|---|---|---|
| `:` | ī | ī |
| عط | kū | kū |
| ست | mad | md |
| `:` | ī | ī |

### Bad examples (decoded vs real minus short vowels)
| Text | Transcription | Decoded | Real − short vowels | What went wrong |
|---|---|---|---|---|
| فلاا | pad | fpad | pd | ف[I]→f instead of p (p/f share a sign) |
| فقثم | nām | fhēm | nām | ف[I]→f, ق[M]→h, ث[M]→ē — the ف-initial ambiguity + diffuse medials |
| صقثآ | yazdān | dhēn | yzdān | ص[I]→d (should be y), ق[M]→h (should be z), ث[M]→ē (should be d); only آ[F]→n right |
| صتااتاا | madan | dtaatad | mdn | ص[I]→d (should be m); extra vowels from medial signs |
| اخقثجغم | wahrām | wāhērām | whrām | close: only ق[M]→h (should be r) and an extra ē; the long vowels ā are right |
| غآئنل | handarz | hnsrz | hndrz | غ[I]→h right, but ا→n (should be a, unwritten), ئ→s (should be d) |
| ختاافلخت | adurbād | ataafpād | drbād | خ[I]→a (should be skipped — initial a is unwritten); ل[M]→p (should be r) |

## 7. Stability
EM re-run independently on two interleaved halves of the train pairs (A: even
indices, 14,997 pairs; B: odd indices, 14,997 pairs), same recipe. For the 42 keys
where both halves have top-1 ≥ 0.5: **A vs B agreement 40/42 = 95.2%**;
A vs full 42/42 = 100%; B vs full 40/42 = 95.2%. The only disagreements are the two
genuinely ambiguous keys: ظ[M] (A ī 0.76 / B g 0.75) and ف[I] (A f 0.55 / B p 0.70).
**The map is stable, not an artifact of a data subset.**

## 8. What is still uncertain / limitations
1. **No 1:1 codepoint map exists for this font.** The map is position-aware and
   still leaves 84/117 keys below 0.70 top-1. A decoder that only looks up
   codepoints will get ~15% of words exactly right. Full decoding needs a
   word/lexicon-level model (candidate generation + ranking against known words),
   which is a separate task.
2. **The ف-initial collapse (§4.1) is the biggest single blocker** for word-level
   decoding. It affects the most frequent words (pad, nām, šāh, drōd, …).
3. **Medial signs are the noisiest** (ق, ص, ئ, غ-initial, ف-medial). Mid-word
   shifts from compensating skips (one unwritten vowel + one extra sign cancel in
   count but shift the middle) smear the positional alignment; the EM mitigates
   this but does not eliminate it.
4. **Short-word init bias:** the init comes from short words (len ≤ 3); very long
   words (> 8 signs) are under-represented in the reliable alignments.
5. **No Pārsīg data has entered any train/dev/test split.** This map is a *reading
   aid*, not training data.
6. **Print-vs-M contract still undecided** (kʾl vs kʾr — the user's pending
   decision). It does not affect this map (the map is learned from Pārsīg's own
   Transcription, which is its own contract), but it will matter before any Pārsīg
   pairs are used for training.

## 9. Files
- `19_Parsig_Database/decode/codepoint_map.json` — the map (this report's
  machine-readable companion).
- Scratch (not in the repo): `~/workspace/parsig-recon/decode_stage1.py`,
  `decode_em.py`, `decode_em2.py`, `decode_em3.py`, `decode_em4.py` (the working
  one), `validate_decode.py`, `build_map_json.py`, `decode_work/{pairs.json,
  init_counts.json, model.json, model_halfA.json, model_halfB.json}`.
- Nothing was pushed; main untouched at `dc668a4`; `converter/` and `mapping.json`
  untouched.

## 10. Suggested next steps (for the user's decision, not started)
1. **Word-level decoder:** use this map's distributions as the emission model in a
   lexicon-constrained decoder (candidate words from the Pārsīg Transcription
   vocabulary itself, or from KOSH), so the ف-initial and medial ambiguities are
   resolved by "which known word fits this codepoint sequence". That is the
   natural continuation and the only route to a usable word accuracy.
2. **Decide the print-vs-M contract** before any Pārsīg pairs enter a dataset.
3. If a 1:1 display mapping is ever needed (e.g. rendering Pārsīg Text in a
   Mehraban-based viewer), it will have to be a *lossy* approximation — §5 shows
   the two fonts assign codepoints differently, and §4.1 shows no lossless
   codepoint mapping exists.
