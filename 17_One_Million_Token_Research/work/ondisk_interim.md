# On-disk counting — interim state (coordinator's own work)

Date: 2026-12-02 ~02:40 +0330. Script: work/count_ondisk.py, output: work/count_ondisk.json.
TITUS harvest STILL RUNNING at this point (worker stuck retrying vdp chunks 004-006, timeouts);
counts below are a PARTIAL snapshot — MUST re-run count_ondisk.py at reconciliation.

## Verified words (whitespace-split, canonical MP layer only; parallel renderings counted once)

| Source | Canonical MP words | Notes |
|---|---|---|
| OpenAMPD (152 docs) | 7,713 | transliteration canonical; transcription dup 6,811; translation 9,273 EN words (excluded). Docs mostly 680s-700s CE = post-Sasanian documentary MP. 151 trl / 129 trc / 125 trans divs. |
| TITUS Zoroastrian (13 works) | 196,197 | arda 10,477; bundahis 15,331; dadden 33,035; dk4 4,665; dk5 8,215; dk6 25,447; dk7 18,519; kap 6,598; mhd 26,450; mx 13,596; pahlriv 27,094; purs 4,992; andoshn 1,778 (canon 1,778, dup rendering 1,650). |
| TITUS Zand (Pahlavi tr. of Avesta) | 81,982 | oavpt 16,604; yavpt 9,462; yvrpt 46,154; vdp 9,762 (ONLY 3 chunks so far — worker stuck). Zand IS MP text (translation layer of Avestan scripture), kept as its own subcorpus. |
| TITUS Psalter | 2,173 | Christian MP, Syriac-script tradition, transliteration. |
| TITUS Sermon of the Soul | 1,858 | Manichaean MP; variant readings 2,894 words EXCLUDED from canonical. |
| TITUS mirma (Manichaean, mixed) | 61,316 | Middle Iranian MIXED (MP+Parthian+Sogdian), Manichaean script. MP share UNVERIFIED — do NOT count as MP. Per-chunk language labels exist on only 19/430 chunks. |
| TITUS manre (Manichaean Reader, mixed) | 23,724 | Same mixed status. 8-word shingle test vs mirma: 14.7% overlap (2,018/13,738) — partial duplicate, not full. Deduped manre ≈ 20,200 words (estimate). |
| Sasanika inscriptions | 1,221 | 28 pages with text; Sasanian-period 886; Early Islamic 146; undated 189; Later MP 0. Translation 3,990 EN words excluded. No Pahlavi-script Unicode anywhere. Texts-section pages are stubs (0 words); their PDFs duplicate TITUS works. |

## Totals (verified words)
- Zoroastrian MP + Zand + Psalter + OpenAMPD + Sasanika = 196,197 + 81,982 + 2,173 + 7,713 + 1,221 = **289,286 words**
- Manichaean MP (serms only, verified): 1,858 words
- Manichaean mixed (mirma+manre, MP share unknown): 85,040 words raw, ~81,500 after manre dedup
- TITUS lexicon files (21): word-lists, excluded from running-text count (lexical data, report separately)

## Token estimates (method: words x ratio, ESTIMATE, no base model chosen)
- Latin transliteration/transcription: x1.35 → Zoroastrian+Zand+Psalter+OpenAMPD+Sasanika ≈ 289,286 x 1.35 ≈ **390,500 tokens**
- Manichaean-script text: x2.0 (unseen Unicode script splits heavily under BPE)
- serms: 1,858 x 2.0 ≈ 3,700 tokens

## Missing from disk (TITUS worker pending)
- vdp chunks 004+ (Videvdad Zand, ch. 1-3, 10-15) — worker timing out on 004-006
- vd19, snstrl, snstrs (Shayast-ne-shayast trl+trc — count ONCE, parallel), zadspram, zwy, jamas (minor texts incl. Ayadgar i Zareeran etc.), mpt
- Re-count at reconciliation; if worker still stuck, decide whether to probe the missing texts lightly (research verification, polite, into work/ only) or report as pending.

## MPCD (from Phase 2 access_investigation.md — reuse, do not redo)
- Corpus NOT downloadable (bot wall 418/403); ~705,000 tokens claimed (project-stated, unverified; CCEH says 687,000 words, 54 texts).
- Only open artefact: UD_Middle_Persian-MPCD treebank, CC BY-SA 4.0; GitHub repo docs-only; CoNLL-U files must be verified in UD LINDAT bundles v2.18/v2.19 (child 1 is checking).
- Legitimate path: email contact-mpcd@uni-koeln.de.
