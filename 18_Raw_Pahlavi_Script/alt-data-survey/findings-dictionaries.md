# Alternative spelling-data sources — Track: digitised dictionaries

- **Track:** digitised dictionaries / wordlists (MacKenzie, Nyberg, Boyce, Durkin-Meisterernst, others)
- **Date checked:** 2026-12-03
- **Goal (shared):** (transliteration → attested Book Pahlavi spelling) pairs, or sources
  from which such pairs can be derived with documented provenance, to grow data beyond
  the current 956 KOSH pairs (seq2seq v5 hybrid 61.1% on a 144-word lemma-disjoint test;
  KOSH M-spellings exhausted).
- **Method:** web search + fetched page text (archive.org djvu text, parsianjoman PDFs,
  publisher/catalogue pages). No one was contacted, no email sent, no file staged into
  the repo. Catalogue listings are NOT treated as confirmed data; each verdict below
  says what was actually fetched.
- **KOSH golds used for contract checks** (task-supplied known facts, NOT re-fetched
  live in this track — see "Live KOSH check — blocked" at the end):
  `ud → ʾwd`, `dād → dʾd`, `kār → kʾl` (Madan print), `kard → kyrd` (KOSH M;
  Madan print gives `klt` for *kart* — a known conflict).
  Local cross-check: `ml-spelling/build_dataset.py` documents gold =
  `<trcEvid><lang>M</lang>` spelling, NOT the JSON `trl` field (different convention:
  tooth read as `t`, waw as `l`, trailing stress mark).

## Verdicts at a glance

| # | Candidate | Spellings? | Format actually found | Est. pairs | Verdict |
|---|-----------|------------|----------------------|------------|---------|
| 1 | MacKenzie, *A Concise Pahlavi Dictionary* (1971) | YES — bracketed transliteration per entry; Pahlavi Key is spelling→transcription | OCR text (archive.org, garbled); PDF rehosts | ~4,000 headwords | **usable-with-caveats** |
| 2 | Nyberg, *A Manual of Pahlavi* II, Glossary (1964/1974) | YES — bracketed transliteration per entry | OCR text of PDF (parsianjoman), garbled in places | ~3,000 words | **usable-with-caveats** |
| 3 | Boyce, *A Word-List of Manichaean MP and Parthian* (1977) | Manichaean script only, NOT Book Pahlavi | HathiTrust limited (search-only); no full text found | — | **not-usable** (for this goal) |
| 4 | Durkin-Meisterernst, *Dictionary of Manichaean MP and Parthian* (2004) | Manichaean script only, NOT Book Pahlavi | Print only (Brepols); underlying DB restricted/unpublished | — | **not-usable / unverifiable** |
| 5 | Mansouri, *Pahlavi Dictionary*, 5 vols (2015–2021) | Presumably yes (print) | Print only; no digital copy found | claims "all words in MP texts" | **unverifiable** |
| 6 | Farahvashi, *Pahlavi Dictionary* (1967) | Presumably yes (print) | Print only; no digital copy found | — | **unverifiable** |
| 7 | West & Haug, *Glossary and Index of the Pahlavi Texts* (1874) | In print, Pahlavi type; OCR destroys the script | archive.org full OCR text (public domain) | not counted | **usable-with-caveats** (scan-image level only) |
| 8 | Haug & Jamaspji, *Frahang ī Pahlavīg* (1867/1870) | In print, Pahlavi script; mostly huzwaresh | archive.org full OCR text (public domain) | ~1,300 words incl. forms, ~500 heterograms | **usable-with-caveats**, low priority |
| 9 | Pārsīg Database (Mostafavi Kashani, from 2020) | YES per its paper — spelling + transliteration + transcription per word | **No working URL recovered in this track** | ~40,000 words at launch; 40 Zoroastrian texts + inscriptions + Boyce Manichaean | **unverifiable** (most promising lead — needs follow-up) |
| 10 | Pahlavazh (IHCS, online) | NO — transliteration + Persian meaning + refs only | Online dictionary (not live-verified here) | 9 source texts | **not-usable** |
| 11 | Pahlavica (online) | NO — transcription + transliteration + meanings + example only | Online dictionary (not live-verified here) | — | **not-usable** |
| 12 | TITUS (Middle Persian section) | NO — transliteration (+ occasionally transcription) only | Online corpus | ~200,000 tokens | **not-usable** as spelling source |
| 13 | Wiktionary, Middle Persian entries | Mostly NO — Book Pahlavi script largely missing (request category) | Online, secondary | — | **not-usable** |
| 14 | Lexicon of Iranian Languages (Cologne; ex-host of MacKenzie online) | n/a | **Dead: old URL returns 404** (verified 2026-12-03) | ~4,200 entries (historical claim) | **unverifiable** (dead) |
| 15 | Jamasp-Asa, *Pahlavi, Gujarati and English Dictionary* (1877–) | In print (Pahlavi script) | HathiTrust full view v.1 (Columbia); no downloadable structured text found | — | **unverifiable** |
| — | MPCD/CERES digital dictionary (same project as KOSH) | n/a — not yet released | Project page only; corpus ~687k words, dict. ~7,000 lemmata planned, 2021–2027 (to 2030) | — | **not available** (out of scope) |
| — | Middle Persian Dictionary Project (Shaked/Cereti) | n/a | Discontinued predecessor of MPCD; no public dictionary/database found | — | **unverifiable** |

**Headline:** no digitised dictionary in this track yields clean, ready-to-use
(transliteration → Book Pahlavi spelling) pairs. The two real spelling-bearing
sources (MacKenzie, Nyberg) exist only as in-copyright PDFs/scan OCR whose
Pahlavi-script glyphs OCR as garbage; their *transliteration* strings mostly
survive in OCR, so pairs are recoverable only with substantial cleanup and
verification against scan images. Both also disagree with the KOSH M contract
on a systematic point (final `-t` where KOSH M has `-d`; see §1–2). The
potentially largest clean source, the Pārsīg Database, could not even be located
as a live site in this track — that is the single most important follow-up.

---

## 1. MacKenzie, D. N. — *A Concise Pahlavi Dictionary* (OUP, 1971; repr. with corrections 1986; Routledge reissue 2014)

### What it is
- ~4,000 commonest simple words (Preface: "the commonest 4,000 simple words").
  CAIS-SOAS, quoting the (now dead) Cologne online version, says ~4,200 entries.
- **Headwords are phonemic transcription** (MacKenzie's "Sasanian" transcription,
  reconstructing 3rd-c. pronunciation). Introduction, p. xiv–xv: "Within its terms
  all the entries in this dictionary are transcribed."
- **BUT each entry also carries a bracketed transliteration — i.e. the Book Pahlavi
  spelling in Latin transliteration.** This was verified directly in the fetched
  OCR text (see samples below). It also gives Manichaean (`M`) and New Persian (`N`)
  equivalents where they exist. So the common claim "MacKenzie gives only
  transcription" is wrong for the main body: the spelling is there, in transliterated
  form, once per headword (plus inflected/derived forms in many entries).
- The **Appendix "Pahlavi Key" (pp. 145–236)** is a reverse key: Pahlavi-script form
  → transcription. In principle the richest spelling list in the book — but its
  left-hand column *is* Pahlavi script, so in OCR text it is destroyed (see below).
- No textual references per entry by design (Preface: references would have turned
  it "from a map to a historical atlas-cum-gazetteer"). Source texts named in the
  Introduction: Kārnāmag ī Ardaxšīr, Dādestān ī Mēnōg ī Xrad, Ardā Wirāz Nāmag,
  Bundahišn, Jamasp-Asana Pahlavi Texts, plus Pahlavi Vendidad/Yasna/Visperad.
  Provenance per word is therefore **coarse (work-list level), not per-attestation**.

### Availability — actually fetched
- **archive.org full OCR text, fetched and read 2026-12-03:**
  `https://archive.org/stream/al-hawi-fi-al-tibb-razi-abu-bakr-muhammad-ibn-zakariya/A-Concise-Pahlavi-Dictionary.%20%D9%81%D8%B1%D9%87%D9%86%DA%AF%20%D9%84%D8%BA%D8%AA%20%D9%BE%D9%87%D9%84%D9%88%DB%8C_djvu.txt`
  (31,526 lines). Caveat: this scan is filed inside an unrelated archive.org item
  (al-Ḥāwī fī al-Ṭibb) — an odd upload provenance; the text itself is complete
  (title page → Pahlavi Key, p. 235).
- **Cleaner PDF rehost (not fetched in full, URL from search results):**
  `https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Concise-Pahlavi-Dictionary.pdf`
  and `http://www.rabbinics.org/pahlavi/MacKenzie-PahlDict.pdf` (linked from Omniglot).
- Google Books: 1971 OUP edition (id `I-IF-GJkZWAC`) and 2014 Routledge ebook
  (id `tRegBAAAQBAJ`) — limited preview / preview unavailable; no extractable data.
- **Licence: © D. N. MacKenzie / OUP 1971, "All rights reserved"** (stated on the
  title-page verso in the fetched text). In copyright. Neither the archive.org copy
  nor the parsianjoman/rabbinics rehosts is a publisher open-access release. Any
  extraction would be a fair-use/research judgement for the coordinator, not a
  clearly-licensed download. **Nothing was downloaded or staged.**

### Format
- Scanned print + OCR text. Latin transliteration in brackets mostly survives OCR,
  but with heavy noise: `ʾ` renders as `?`, `P`, `'` or disappears; `š/č` and
  macrons are inconsistent; Pahlavi-script glyphs (Pahlavi Key, Table I/II, and any
  script in entries) OCR as random Cyrillic/Greek/gibberish (e.g. `М?-]`, `Pf?m`).
- No structured JSON/CSV/XML version found anywhere (see §14 for the dead Cologne
  online version).

### Estimated pair count
- ~4,000 headwords, each with (usually) one bracketed transliteration; compounds and
  derived forms add more, but many share the same stem spelling. Realistic ceiling
  for *new* (transliteration → spelling) pairs is in the low thousands before
  de-duplication against KOSH and before OCR losses. No count was produced in this
  track (no extraction was run).

### Spelling-contract check vs KOSH M gold (from the fetched OCR text)
`?` = glyph OCR could not read; `'` = OCR rendering of `ʾ`/final-aleph mark.
Readings below are as printed in the OCR text, with the uncertainty flagged.

| Word (transcription) | MacKenzie bracketed spelling (OCR) | KOSH M gold | Match? |
|---|---|---|---|
| *kār* (in *ham-kār* "collaborator") | `[hmk'l]` → *kār* element `k'l` | `kār → kʾl` | **YES** |
| *dād* (in *ahlaw-dād* "alms"; also *dādār* `[d't?l]`, *dādīg* `[d'tyk']`, *bāmdād* `[bʾmdʾt']`) | `dʾt'` (final **t**) | `dād → dʾd` (final **d**) | **NO — final t vs d** |
| *kard* (root of *a-kard* "not done") | `[kʾrt']` (OCR: `Pārt!`) | `kard → kyrd` | **NO — ʾ vs y mater, t vs d** |
| *abrēšom* "silk" | `[ʾplyš(u)m]` (l for r) | not in known-gold set | — (l-for-r pattern as in KOSH/Madan `klt`) |
| *kārezār* "battlefield" | bracket garbled; `M kʾryzʾr` (Manichaean form) | — | — |

- **Score on checkable KOSH golds: 1/3 exact** (*kār* ✓; *dād* ✗, *kard* ✗).
- **The mismatches are systematic, not noise:** MacKenzie's Book Pahlavi
  transliterations write final `-t` where KOSH M writes `-d` (*dād* `dʾt'`,
  *kard* `kʾrt'`, *bāmdād* `bʾmdʾt'` — and the same entries' Manichaean forms
  give `-d`: *bāmdād* `M bmdʾd`). This is the known historical-spelling pattern
  (Book Pahlavi often writes `t` for etymological `d`), while KOSH M spellings
  come from specific manuscript evidence with a different normalisation. The
  `kʾrt'` vs `kyrd` pair also differs in the mater (`ʾ` vs `y`).
- **Consequence:** MacKenzie pairs CANNOT be merged into the KOSH-M training set
  as-is. They would need either (a) a contract-mapping layer (`t→d` final,
  mater normalisation) validated on a larger overlap sample, or (b) treatment as a
  separate, explicitly-flagged spelling convention (like the OpenAMPD lesson:
  only ~45% contract-compatible, and pretraining on it *hurt*). A larger overlap
  measurement (a few hundred shared lemmas, once extraction exists) is the
  necessary next step before any training use. Do not assume the 1/3 above
  generalises — n=3, and OCR uncertainty affects two of the three readings.

### Provenance fields
- Per entry: transcription headword, bracketed transliteration, `M`/`N` equivalents,
  English gloss, grammatical notes, `*` marking doubtful words. **No manuscript,
  no page/line attestation, no per-word confidence beyond the `*` flag.**
- Edition: 1971 first ed., reprinted with corrections 1986 (the fetched scan is the
  1986 reprint).

### Verdict: **usable-with-caveats**
- The only large spelling-bearing dictionary actually fetched in machine-readable
  (OCR) form. Usable as a *candidate* pair source after: OCR cleanup + verification
  against scan images, a contract-mapping decision vs KOSH M (final `-t`/`-d`,
  matres), and a licence judgement (in-copyright, rehosted scans). The Pahlavi Key
  is not recoverable from OCR text at all — it needs image-level (Pahlavi-aware
  OCR) work.

---

## 2. Nyberg, H. S. — *A Manual of Pahlavi*, Part II: Ideograms, Glossary, Abbreviations, Index, Grammatical Survey, Corrigenda to Part I (Harrassowitz, 1964; 2nd ed. 1974)

### What it is
- Glossary of **~3,000 words** (publisher description, repeated in Google Books:
  "This Glossary comprises about 3,000 words"), being the vocabulary of the texts
  in Part I, with "ample references to, and analyses of, the passages where they
  occur" — i.e. **per-entry text + line references, a real provenance trail**.
- **Entries DO give Book Pahlavi spellings**, in square brackets, in Nyberg's
  transliteration — verified directly in the fetched text (samples below).
  Nyberg's system is the "archaistic" one MacKenzie criticises (Preface to
  MacKenzie: "the 'archaistic' tradition of transcription followed therein is no
  longer universally acceptable"), and Nyberg himself stresses the glossary is
  "wholly based on my own first hand interpretation of the texts".
- Part II opens with a separate **Ideograms** list (~pp. 1–8) giving Aramaic
  logograms with transliteration + Pazand vocalisation (e.g. `BYT' : BAYTA house`,
  `'L : 'AL not`) — huzwaresh spellings, not Iranian-word spellings.

### Availability — actually fetched
- **PDF OCR text, fetched and read 2026-12-03 (38,181 lines):**
  `https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Manual-of-Pahlavi-II-Dictionary.pdf`
  (parsianjoman.org — a Persian community rehost, not the publisher).
- Google Books: Part 2, 1964, 284 pp. (id `gkcIAQAAIAAJ`) — snippet view only.
- Harrassowitz still sells the 1974 reprint (print-on-demand, €64):
  `https://www.harrassowitz-verlag.de/A_Manual_of_Pahlavi/title_4334.ahtml`
- **Licence: © Harrassowitz, Wiesbaden 1974, "Alle Rechte vorbehalten"** (stated in
  the fetched PDF). In copyright; the parsianjoman copy is a rehost. **Nothing
  downloaded or staged.**

### Format
- Scanned print + OCR text. Bracketed transliterations largely survive, but the
  OCR is noisy: `ʾ` renders as `>`, `'`, `"` or vanishes; `y/w/r/l` are often
  confusable in the OCR output; Pahlavi-script characters (where printed) are
  garbage. Entry text is dense two-column print, so line order in OCR sometimes
  interleaves columns.

### Estimated pair count
- ~3,000 glossary words + ~several hundred ideograms. Most glossary entries carry
  a bracketed spelling; inflected forms listed inside entries add more. Realistic
  ceiling low-thousands before de-duplication vs KOSH/MacKenzie and OCR losses.

### Spelling-contract check vs KOSH M gold (from the fetched OCR text)
Samples read off the fetched glossary (line refs are to the fetched PDF text):

| Word | Nyberg bracketed spelling (OCR) | KOSH / Madan comparison | Match? |
|---|---|---|---|
| *kart* "knife" | `[k'lt' ; SKYN']` | Madan *kart* → `klt` (verb form) | **partial** — skeleton `k-l-t` matches Madan `klt`; Nyberg adds mater `ʾ` (`k'lt'`) |
| *1kartan* "to do/make" | `[krtn' ; klty ; (ʿBYDWN-t']` | KOSH *kard* → `kyrd` | **no** — `krtn'` vs `kyrd` (different stem/form; infinitive vs past stem, so not a clean pair) |
| *a-kart* "not carried out" | `[>krtl]` (`>` = OCR for `ʾ`) | — | uncertain reading (OCR) |
| *dar* "tree" | `[d>l]` | — | `l` for `r`, as in MacKenzie/KOSH pattern |
| *guman* "doubt" | `[gwm'n']` | — | mater `ʾ` present |
| *fraskart* "regeneration" | `[plskrt']` (also `[plskrt]`) | — | `p` for `f`, `l` for `r` — archaistic spelling |
| *den-kart* | `[dyn'krt']` | — | — |
| *kartak* "made, done" | `[krtk']` | — | — |

- No exact KOSH-gold word (ud/dād/kār/kard) was cleanly found in the Nyberg
  glossary sample in this track (the glossary uses *kart/kartan* forms, and the
  `kār` string search returned no glossary hit — Nyberg spells it via compounds).
  So **no exact-match score vs KOSH M is claimed for Nyberg**; the comparison
  above is against the Madan-print pattern only.
- The visible pattern matches MacKenzie, not KOSH M: `l` written for `r`
  (`k'lt'`, `d>l`, `plskrt'`), final `-t` written where transcription has `-d`,
  historical `p` for `f` (`plskrt'`). I.e. Nyberg's spellings are the *same
  historical-spelling convention* as MacKenzie's bracketed forms, and would need
  the same contract-mapping decision before any merge with KOSH M.

### Provenance fields
- **Good:** every glossary entry cites the Part I texts by page/line (e.g. *kart*
  "knife 2220", *fraskart* "11311"), plus Manichaean (MPrs/MHC), Avestan, Old
  Persian, Armenian/Aramaic loanword equivalents and Pazand forms where relevant.
  Source texts are the Part I selection (Zoroastrian texts). Manuscript/edition
  per attestation is via the Part I text sigla, not spelled out per word.
- **Caveat:** single-scholar readings (Nyberg, 1974, "my own first hand
  interpretation"); no confidence score per spelling beyond the discussion in
  the entry itself.

### Verdict: **usable-with-caveats**
- Second-largest spelling-bearing source actually fetched. Same extraction cost
  as MacKenzie (OCR cleanup + image verification) and the same contract problem
  (historical spellings vs KOSH M). Its per-entry text references make it the
  *better-provenanced* of the two. Overlap with MacKenzie is likely large (both
  cover the core Zoroastrian vocabulary), so the *marginal* new-pair yield after
  MacKenzie is probably much smaller than 3,000.

---

## 3. Boyce, M. — *A Word-List of Manichaean Middle Persian and Parthian* (Brill, Leiden, 1977; with reverse index by R. Zwanziger), 172 pp.

- **Script caveat (decisive):** Manichaean Middle Persian and Parthian are written
  in the **Manichaean script**, not Book Pahlavi. Even a perfect digitisation would
  yield (transliteration → Manichaean spelling) pairs. Those are a different
  learning target; they could only help the Book Pahlavi task via a cross-script
  mapping, which is a separate research question, not a data source for this goal.
- **Availability:** HathiTrust catalogue record
  `https://catalog.hathitrust.org/Record/000718788` — **"Limited (search only)"**,
  University of Michigan copy. No full text, no downloadable OCR found; Google
  Books has no preview. Brill 1977, in copyright.
- **Note:** the *texts* behind it (Boyce, *A Reader in Manichaean Middle Persian
  and Parthian*, 1975, 59 texts) are reported to be in the Pārsīg Database with
  "spelling, transcription, translation and words", searchable by Manichaean
  script (Ancient Iran News, 2024) — again Manichaean script, and see §9 on
  Pārsīg's unverified location.
- **Verdict: not-usable** for (transliteration → Book Pahlavi spelling) pairs.

## 4. Durkin-Meisterernst, D. — *Dictionary of Manichaean Texts*, Vol. III/1: *Dictionary of Manichaean Middle Persian and Parthian* (Brepols, Turnhout, 2004), xxx + 428 pp.

- **Script caveat (decisive):** same as Boyce — Manichaean script (Turfan
  fragments). Entries give inflected forms with fragment locations (manuscript
  number + recto/verso + column + line, keyed to the Digitales Turfan-Archiv).
- **Availability:** print only, as far as found. No digital edition, no PDF, no
  online database. The underlying SOAS "Database of Manichaean Texts" (DbMT) is
  described in Lieu's 2019 compilation as "unpubl. – pr. restricted access", and
  Mostafavi Kashani (2023) states the SOAS Dictionary of Manichaean Texts has
  "not yet been presented as a database". The 2022 revised Vol. III/2 (Sogdian
  and Bactrian, Sims-Williams & Durkin-Meisterernst) is likewise a Brepols print
  volume. No download link exists to verify against.
- **Verdict: not-usable / unverifiable** for this goal (wrong script, and no
  accessible digital form in any case).

## 5. Mansouri, Y. — *Pahlavi Dictionary (Pahlavi–Persian–English)*, 5 vols, Shahid Beheshti University Press, Tehran, 2015–2021

- Claimed (Mostafavi Kashani 2023) to include "all the words of this language
  found in Middle Persian texts" — if true and digitised, the largest candidate
  in this track. Vol. II (B–G) alone is ~1,200 pages of dictionary + indexes
  (Persian index, English index, **Pahlavi index** — the last is the spelling
  bearing part). ISBN set 9789644574023.
- **Availability: print only, as far as found.** No PDF, ebook, or online edition
  surfaced in search. Academia.edu carries only the *Preface* of Vol. II
  (`https://www.academia.edu/43012921/Preface_of_Pahlavi_Dictionary_vol_II`),
  not the dictionary. No publisher digital edition found.
- **Verdict: unverifiable.** Cannot be used without a digital copy; the follow-up
  would be to ask the publisher (Shahid Beheshti University Press) whether a
  digital edition exists — **not done in this track (no contact allowed)**.
  Flag to coordinator as the highest-value "ask" in this track.

## 6. Farahvashi, B. — *Pahlavi Dictionary* (Tehran, 1967; cited as 1967 in Mostafavi Kashani 2023)

- Print only; no digitised copy, PDF, or online edition found in search.
- **Verdict: unverifiable.** (No format, count, or contract check possible.)

## 7. West, E. W. (rev. M. Haug) — *Glossary and Index of the Pahlavi Texts of the Book of Arda Viraf, the Tale of Gosht-i Fryano, the Hadokht Nask, and to some extracts from the Din-Kard and Nirangistan* (Bombay, 1874)

- **Availability — actually fetched (full OCR text):**
  `https://archive.org/stream/glossaryindexofp00west/glossaryindexofp00west_djvu.txt`
  (also `https://archive.org/stream/in.ernet.dli.2015.49419/2015.49419.Glossary-And-Index_djvu.txt`).
  **Public domain (1874)** — the only clearly-licensed spelling-bearing source
  in this track.
- **Content:** "all the Pahlavi words which are found in the Book of Arda Viraf
  and the two other texts … besides … all those Pahlavi words which occur in
  extracts from the Din-kard and Nirangistan" (Preface). Words "arranged in the
  alphabetical order of the original Pahlavi letters" — i.e. the headwords ARE
  ordered by spelling — with transliteration, English gloss, and references
  (AV/GF/Hn/Dk/N + chapter/line). No pair count was produced in this track.
- **Format problem:** the Pahlavi forms are printed in Pahlavi type, so in OCR
  text they are garbage; the transliterations survive. Recovering pairs needs
  the scan images + Pahlavi-aware OCR (the same OCR track as MacKenzie/Nyberg,
  but on a public-domain book, so no licence blocker).
- **Provenance:** good for its scope — per-word text references (chapter/line in
  AV, GF, Hn, Dk, N). 19th-century readings, pre-dating the Turfan evidence.
- **Verdict: usable-with-caveats** (scan-image level only; licence-clean; smaller
  and older than MacKenzie/Nyberg).

## 8. Haug, M. & Jamaspji Asa, H. — *An Old Zand-Pahlavi Glossary* [Frahang ī Pahlavīg] (Bombay, 1867; Pahlavi–Pazand glossary 1870)

- **Availability — actually fetched (full OCR text):**
  `https://archive.org/stream/dli.ministry.04896/20399.177%2520F%25201_djvu.txt`
  and `https://archive.org/stream/dli.csl.7737/7737_djvu.txt`.
  **Public domain (1867).** A critical edition also exists on Academia.edu
  (Klingenschmitt-based text) — not used here (login-walled preview).
- **Content:** the indigenous *Frahang ī Pahlavīg*: Aramaic logograms (huzwaresh)
  with Middle Persian translations **in Pahlavi script** and transliterations in
  Pazand script, arranged thematically in ~30 chapters. Wikipedia's summary:
  ~500 heterograms (not counting variations), ~1,300 words including word forms.
  The MP translations are the spelling-bearing part — but the bulk of the entries
  are logograms, not Iranian-word spellings, so the yield of *Iranian*
  (transliteration → spelling) pairs is a fraction of 1,300, and the Pazend
  transliteration is a different (Avestan-script) reading aid, not a
  transliteration of the Pahlavi spelling.
- **Format problem:** as §7 — Pahlavi script in print, OCR destroys it; the
  Roman transliteration column survives in OCR.
- **Verdict: usable-with-caveats, low priority** — licence-clean, but mostly
  logograms, thematic order, 19th-century edition, and image-level extraction only.

## 9. Pārsīg Database (Mostafavi Kashani; launched Dec 2020, ~40,000 words)

- **Why it matters:** per Mostafavi Kashani (2023, *Ancient Iranian Studies*
  1(1): 93–98, DOI 10.22034/AIS.2023.406877.1015 — open access, fetched as PDF
  `https://irr.urd.ac.ir/article_184873_0b3ac982a83455c45172268c6f0e9abb.pdf`):
  the database presents Zoroastrian MP texts, Zand texts, and Sasanian/post-Sasanian
  private inscriptions, with **per-word: Pahlavi spelling, transcription,
  transliteration, meaning, syntactic category, morphological analysis, and
  references to Pahlavi texts and critical editions**; word search by "Pahlavi
  spelling, transliteration, transcription, Persian meaning, or root", with all
  occurrences. 40 Zoroastrian texts were uploaded at the time of writing; the
  Manichaean section (Boyce *Reader*, 59 texts, with Manichaean spelling) was
  added later (Ancient Iran News, 2024). "Free for all researchers, provided the
  source is cited." If the spelling field is real and exportable, this is the
  single largest clean pair source in this track — potentially thousands of pairs
  with per-attestation provenance.
- **Availability: NOT verified.** No working URL was recovered in this track:
  - The Ancient Iran News article ends "To access you can click on the following
    link:" with the link target not exposed in the fetched text.
  - The 2023 paper gives no URL for the database itself (its footnotes give
    `http://pahlavazh.ihcs.ac.ir`, `http://pahlavica.org`, `http://titus.uni-frankfurt.de`
    for the *other* dictionaries, but none for Pārsīg).
  - Omniglot's Middle Persian page lists `http://www.parsig.org/` among its links —
    **reported, not opened or verified in this track**; do not treat as a confirmed
    live address.
  - No API, download, or export mechanism was found or verified.
- **Verdict: unverifiable** — do NOT present as confirmed data. **Recommended
  follow-up for the coordinator:** locate the live site (try the reported
  parsig.org address and the author's institutional pages), test word search for
  the KOSH golds (ud/dād/kār/kard), and check whether there is any export/API.
  This is the highest-priority follow-up in this track.

## 10. Pahlavazh (IHCS online dictionary) — http://pahlavazh.ihcs.ac.ir

- Per Mostafavi Kashani (2023): "the first online dictionary of the Middle
  Persian language … developed solely based on nine Middle Persian texts. **It
  only includes transliteration, Persian meanings, and references to Pahlavi
  texts.** Furthermore, there is no possibility for its expansion."
- No spellings → no pairs. Site not live-verified in this track (URL from the
  paper's footnote, not opened).
- **Verdict: not-usable.**

## 11. Pahlavica — http://pahlavica.org

- Per Mostafavi Kashani (2023): "only comprised of transcription, transliteration,
  English and Persian meanings, word etymology, and an example of each word's
  usage" — no Pahlavi spelling field. Site not live-verified in this track.
- **Verdict: not-usable.**

## 12. TITUS — Thesaurus Indogermanischer Text- und Sprachmaterialien, Middle Persian (Pahlavi) section — http://titus.uni-frankfurt.de

- Per Mostafavi Kashani (2023): "In the Pahlavi section, the Titus database only
  provides transliteration and occasionally transcription of texts without their
  translation. … The transliteration and word meanings in Titus are based on the
  MacKenzie dictionary." ~200,000 tokens (B2FIND dataset record).
- No spellings → no pairs. (TITUS texts are a *transliteration* source, already
  used by other tracks; its wordlist is MacKenzie-derived, so it adds nothing
  over §1.)
- **Verdict: not-usable** as a spelling source.

## 13. Wiktionary — Middle Persian entries

- Wiktionary's own transliteration guide
  (`https://en.wiktionary.org/wiki/Wiktionary:Parthian_transliteration` — the
  Middle Persian page) states its system "is based on the system given in the
  'Introduction' of David Neil MacKenzie's *A Concise Pahlavi Dictionary*".
- But the Book Pahlavi script forms are largely **absent**: there is a standing
  maintenance category "Requests for Book Pahlavi script for Middle Persian
  terms" (`https://en.wiktionary.org/wiki/Category:Requests_for_Book_Pahlavi_script_for_Middle_Persian_terms`),
  i.e. entries carry a transliteration and a "[Book Pahlavi needed]" flag.
  Secondary, incomplete, and derivative of MacKenzie in any case.
- **Verdict: not-usable.**

## 14. Lexicon of Iranian Languages (Cologne) — former online home of MacKenzie

- CAIS-SOAS (`https://www.cais-soas.com/CAIS/Languages/pahlavi/pahlavi.htm`,
  fetched 2026-12-03) still links "A Concise Pahlavi Dictionary Online" at
  `http://www.uni-koeln.de/phil-fak/indologie/lil/cpd-search.html`, saying the
  Lexicon "contains Professor MacKenzie's Pahlavi-English Dictionary with approx.
  4200 entries", searchable by Pahlavi or English.
- **That URL returns 404 (verified 2026-12-03 via the CAIS link).** No live
  mirror or successor URL was found in search. The underlying data may survive
  in Cologne (it fed the KOSH/MPCD project — the KOSH API host is the same
  university), but there is no accessible online version to verify.
- **Verdict: unverifiable (dead link).** Do not cite as a live source.

## 15. Jamasp-Asa, J. M. — *Pahlavi, Gujarati and English Dictionary* (London, 1877–)

- HathiTrust catalogue record `https://catalog.hathitrust.org/Record/008399800`:
  **"Full view v.1"** (Columbia University copy); vols. 2–3 limited (search only).
  No downloadable structured text was found in this track, and the volume was
  not examined page by page.
- **Verdict: unverifiable** (not checked in detail; Gujarati-mediated, 19th-c.).

## Ruled out / out of scope (noted so they are not re-checked)

- **MPCD / Zoroastrian Middle Persian: Digital Corpus and Dictionary (CERES,
  Bochum)** — `https://dh.ceres.rub.de/en/projects/project/mpcd/` (fetched
  2026-12-03) and `https://www.mpcorpus.org/`: the project *is* the KOSH/MPCD
  project. Corpus of ~54 texts / ~687,000 words (transliteration + transcription,
  TEI) and a digital dictionary of ~7,000 lemmata are *planned* (duration
  04/2021–03/2027, to 03/2030); no dictionary is released yet. Nothing to extract.
- **Middle Persian Dictionary Project (Shaked / Cereti, Israel Academy)** —
  discontinued predecessor of MPCD (per MPCD team page: "Predecessor project,
  discontinued (Jerusalem)"). The Israel Academy page
  (`https://academy.ac.il/Branches/Branch.aspx?nodeId=830&branchId=354`) says
  texts were uploaded to a dedicated site, but no public dictionary/database was
  found. Shaked d. 2021.
- **Rastorgueva / Edel'man etymological dictionaries** — no Middle Persian
  dictionary volume by Rastorgueva was found; the name surfaces only in general
  Iranian-etymology bibliographies (Abaev, Steblin-Kamenskii, Morgenstierne,
  Rastorgueva/Edel'man 2000–, Cheung 2007). No digitised Pahlavi wordlist
  attributable to her. Not a lead.
- **SOAS Dictionary of Manichaean Texts as a database** — see §4: not presented
  as a database (Mostafavi Kashani 2023).

## The contract problem (applies to §1, §2, §7, §8)

All pre-KOSH printed dictionaries give spellings in the *historical* convention:
`l` written for `r` (`k'l`, `k'lt'`, `d>l`, `plskrt'`), final `-t` for etymological
`-d` (`dʾt'`, `kʾrt'`, `bʾmdʾt'`), `p` for `f` (`plskrt'`). KOSH M golds use a
different normalisation (`dād → dʾd`, `kard → kyrd`, `kār → kʾl` — note `kār`
*does* agree). Measured on the only three KOSH golds checkable in this track
(MacKenzie): **1/3 exact**. That is not a usable estimate (n=3, OCR noise), but
it proves the two conventions are *not* interchangeable and that a merge without
a validated mapping would repeat the OpenAMPD mistake (only ~45%
contract-compatible; pretraining on it hurt). Before any training use of
MacKenzie/Nyberg pairs, the coordinator needs:
1. an extraction (OCR cleanup + image verification) producing a few hundred
   pairs, and
2. an overlap measurement against KOSH M on shared lemmas, with the
   `t/d` and mater discrepancies quantified per position — then a decision:
   mapping layer, separate-convention flag, or rejection.

## What was NOT done / limits of this track

- **Live KOSH re-check — blocked, still needs approval.** A live sample-check
  against `https://kosh.uni-koeln.de/mpcd/cpd/restful/entries` was attempted
  2026-12-03: the bare endpoint returns HTTP 400 ("Missing or invalid
  parameter: 'query'"), and with `?query=` it requires a further `field`
  parameter; the follow-up live check needed an approval that timed out
  unanswered, so **no fresh live KOSH sample was pulled in this track**. The
  KOSH golds used above are the task-supplied known facts, cross-checked only
  against the local `ml-spelling/build_dataset.py` documentation (gold =
  `<trcEvid><lang>M</lang>` spelling). A fresh live KOSH check still needs that
  approval — it is not done, and nothing above should be read as a live
  re-verification.
- No extraction, counting, or staging was run on any source (per task: record
  URL/licence/size/sample only; coordinator decides staging). Pair-count
  estimates are headword/word counts from publishers and prefaces, not measured
  extractions.
- Pārsīg (§9), Pahlavazh (§10), Pahlavica (§11) and TITUS (§12) were assessed
  from the secondary literature (chiefly Mostafavi Kashani 2023) and catalogue
  pages, not from live use of the sites — except where "fetched" is stated.
- OCR readings marked `?`/`>` are uncertain by construction; the MacKenzie and
  Nyberg sample spellings should be re-verified against the scan images before
  anyone quotes them as gold.
- Nothing in this file was downloaded, staged, or committed; no git commands
  were run; no one was contacted.

## Recommended next steps (for the coordinator, not taken here)

1. **Locate the Pārsīg Database live site** (reported link `http://www.parsig.org/`
   via Omniglot; also the author's pages) and test word search + export/API —
   the only candidate that could yield thousands of *provenanced* pairs.
2. **Ask Shahid Beheshti University Press** whether a digital edition of
   Mansouri's 5-volume dictionary exists (§5).
3. Decide the **contract-mapping question** for MacKenzie/Nyberg (§1–2) on a
   measured overlap sample before any extraction at scale.
4. If extraction is approved, start with the **public-domain** West & Haug 1874
   (§7) — licence-clean — as the extraction pipeline's test case, before touching
   the in-copyright MacKenzie/Nyberg scans.
