# Findings — Track: Digital libraries, repositories, and the Pārsīg recheck

- **Investigator track:** digital libraries / repositories / Pārsīg recheck (alt-data-survey)
- **Date:** 2026-12-03
- **Scope / goal (shared):** find sources of (transliteration → attested Book Pahlavi spelling) pairs, or sources from which such pairs can be derived with documented provenance, to grow training/test data beyond the current 956 KOSH pairs and improve generalisation on fully unseen lemmas. Current clean benchmark: seq2seq v5, hybrid 61.1% on a 144-word lemma-disjoint test; KOSH M-spellings exhausted (932 entries with M).
- **Method:** read-only web search + page fetches (`browser.search` / `browser.open`), plus read-only cross-checks against local repo files (`05_TITUS/manifest_fragment.csv`, `18_Raw_Pahlavi_Script/` tree). No one was contacted, no email sent, nothing downloaded into the repo, no git commands run.
- **Spelling-contract reference (from the task brief, not re-proved):** KOSH M gold uses matres ʾ (aleph), y (tooth), w (waw). Sample golds: `ud→ʾwd`, `dād→dʾd`, `kār→kʾl` (note: word-final `r` written with lamed `l`).
- **KOSH live sample-check — NOT completed:** `browser.open` on `https://kosh.uni-koeln.de/mpcd/cpd/restful/entries` (URL exactly as given in the brief) failed with HTTP 400. Per instructions the failed call was not repeated unchanged and not routed around (no curl/workaround). So no fresh KOSH sample was pulled this round; the contract reference above is the task brief's stated golds.

## Verdict scale used below

- **usable** — downloadable / queryable now, licence allows the use, spelling layer present, provenance recordable.
- **usable-with-caveats** — real spelling data exists but with a material limitation (licence, no bulk access, dictionary-normalised rather than running-text, OCR job needed, overlap unknown).
- **not-usable** — checked and contains no (transliteration → spelling) layer, or is out of scope (wrong script), or does not exist yet.
- **unverifiable** — could not be confirmed or denied with the access available; the exact blocker is stated. Catalogue listings are NOT treated as confirmed data.

## Summary table

| # | Candidate | Verdict | Est. pairs (if usable) | Why, in one line |
|---|-----------|---------|------------------------|------------------|
| 1 | TITUS text pages beyond the 28 harvested (Avesta-PT, Denkard, MPT, Rivayats…) | usable-with-caveats | Unknown; needs inventory diff vs local `05_TITUS/` | Transliteration layer on text pages IS the spelling, word-aligned with transcription; but no bulk download, TITUS no-republication terms, and overlap with the 28 is unconfirmed |
| 2 | TITUS lexicon query (titusinx) — CPD / WMMPP entries | usable-with-caveats | ~4,000 CPD headwords (lemma-level) | Per-word queries return attested spellings (sample-checked); query-by-query only, no bulk export found |
| 3 | MacKenzie, *A Concise Pahlavi Dictionary* (1971/1986), print/PDF | usable-with-caveats | ~4,000 headwords (same data as #2, in print) | Spellings exist in print; OUP ©, scanned PDF → OCR/structuring job; dictionary-normalised |
| 4 | Pārsīg Database | **unverifiable — highest-value follow-up** | ~40,000 words at launch (2020), 40 Zoroastrian texts + 59 Manichaean texts since | Real Pahlavi-script + transliteration per word, but no dump / mirror / public API found; site itself would not render for fetch |
| 5 | Avesta.org (incl. SBE West translations) | not-usable | — | English translations only; no script or transliteration layer in the served editions |
| 6 | LINDAT / CLARIAH (incl. VLO) | not-usable (none found) | — | No Middle Persian / Pahlavi item found; Persian holdings are modern Persian only |
| 7 | "Digital Corpus of Middle Persian" / Frankfurt / Göttingen projects | not-usable (no such separate project) | — | The "Digital Corpus" IS MPCD (Bochum/Berlin/Cologne, excluded); no Frankfurt or Göttingen Pahlavi corpus exists |
| 8 | OpenAMPD — newer release check | no newer release | — | Landing page fetched 2026-12-03 still shows **152 Documents**, matching the known harvest |
| 9 | Universal Dependencies — Middle Persian treebank | not-usable (no files) | — | UD documentation for `pal` exists, but the UD 2.19 languages list shows **no treebank** for Middle Persian; in development inside MPCD |
| 10 | Sasanika (UCI) | not-usable at scale | tens of words | A few inscriptions/short texts, transliteration+transcription, no script layer, no bulk |
| 11 | Invisible East (Oxford) | unverifiable / not-usable now | — | MP page is a bibliography only; TEI corpus v2.0 is live but no downloadable MP texts verified; MP documents overlap OpenAMPD |
| 12 | Avestan Digital Archive (FU Berlin) | not-usable directly | — | Manuscript facsimile images/PDF books only; no transcription layer |
| 13 | Turfanforschung / Manichaean texts (BBAW) | not-usable (out of scope) | — | Manichaean script, not Book Pahlavi (Pahlavi Psalter is Psalter script) |
| 14 | SOAS Dictionary of Manichaean Texts | not-usable | — | Print only (Brepols 2004); "not yet presented as a database" (2023); Manichaean script anyway |
| 15 | UCLA Yarshater Iranian Library | not-usable yet | — | Planned, not built; editions "shall encompass" transliteration/transcription |
| 16 | Hugging Face "Parsig/Pahlavi" datasets | not-usable | — | `PahGen/Parsig-English` (<1K rows, 26.3 kB) and `parsig_pos` show no spelling layer; `Sanyarr/Pahlavi`, `mahyargbn/pahlavi` are ~1.5 kB stubs |
| 17 | ParsiPy (arXiv:2503.17810) | not-usable as gold | — | Its transliteration→Book Pahlavi module *generates* spellings (rules/LSTM); not attested gold |
| 18 | Mansouri 5-volume Pahlavi Dictionary (2015–2021) | unverifiable | — | Print only as far as found; no digital version located |
| 19 | sacred-texts.com / archive.org SBE editions | not-usable | — | Translations; no script layer (Denkard Madan print already in repo) |

---

## 1. TITUS — text pages beyond the 28 already harvested

- **What it is:** Thesaurus Indogermanischer Text- und Sprachmaterialien (TITUS), Frankfurt a.M. — `titus.uni-frankfurt.de` (text server also at `titus.fkidg1.uni-frankfurt.de`).
- **Availability:** actually fetched. Text pages are public HTML, no login observed. BUT every text page carries: "Copyright TITUS Project, Frankfurt a/M … No parts of this document may be republished in any form without prior permission by the copyright holder." Local manifest records the same terms: "TITUS terms — scholarly use only, no commercial use, no republication without permission" (`05_TITUS/manifest_fragment.csv`). No bulk-download / export endpoint was found in searches ("TITUS database download full texts Pahlavi bulk export" returned only individual text pages and the lexicon query interface).
- **Format:** HTML text pages. Each page shows, per verse/paragraph, a **transliteration line** (in TITUS transliteration characters, e.g. Videvdad 19: `LALA *ʾwzwyhyt' … OL gnnʾmynwg …`) **and a transcription line directly below it** (`ul uz-wēhīd zardušt [kū padist burd] ō gannāmēnōg …`). Manuscript variants are also given in transliteration (e.g. `L4a, K3a, Jmp. *ʾngwšt`). So the transliteration layer on these pages *is* a spelling layer, word-aligned with transcription by line — the same kind of layer the phase-2 harvest used.
- **What is beyond the 28? — NOT established.** Local `05_TITUS/manifest_fragment.csv` (read 2026-12-03) shows harvested groups including Andarz (`andoshn/`), Arda Viraf (`arda/`, 101+ chapter files), Bundahishn (`bundahis/`, 29+ files), Dadestan-i Denig (`dadden/`, …). Live TITUS search results additionally show these Pahlavi holdings: **Pahlavi Translation of the Avesta (Avesta-PT — Yasna, Visperad, Videvdad, Yašt subdivisions), Denkard Books 3–7, Minor Pahlavi Texts (MPT), Pahlavi Rivayat (Riv.), Rivayat-i Adur-Farroxbay (RivAF), Manichaean Reader**. Whether those are inside or outside the local "28 texts" count could NOT be determined from outside the repo — the count "28" is a text-group count and the local inventory file (`05_TITUS/titus_inventory.jsonl`) was not fully cross-tabulated in this track. **Coordinator action:** diff `05_TITUS/titus_inventory.jsonl` against the live TITUS Pahlavi text list; any Avesta-PT / Denkard / MPT / Rivayat group absent from the local inventory is harvestable by the same page-fetch method as phase 2 (subject to the TITUS terms above).
- **Estimated pair count:** unknown until that diff is done. For scale: the Avesta-PT alone is very large (TITUS word-numbering for Avesta-PT runs past 55,000 in the samples seen, e.g. Videvdad 15, word no. 55066), and Denkard Book 6 alone runs past word no. 16,000. If Avesta-PT is not among the 28, it is the largest single unharvested transliteration source in this track — but that "if" is unverified.
- **Spelling-contract compatibility:** the transliteration on TITUS pages uses the same sign-level notation as the harvested texts (e.g. `ʾ`, `w`, `y`, `k`, `l` for the r/l merger). No new contract check was needed beyond phase 2's handling; the caveat from phase 2 stands (TITUS has no orthographic layer — its transliteration IS the spelling, with manuscript variants noted).
- **Provenance fields present:** text siglum + book/chapter/paragraph/verse location, word numbers, manuscript sigla for variants (e.g. `L4a, K3a, Jmp., DPS`), edition page numbers ("Page of ed."). No per-word confidence field.
- **Verdict: usable-with-caveats.** Real, fetchable, word-aligned transliteration↔transcription — but only after the inventory diff, only by page-by-page fetching (no bulk), and under TITUS no-republication terms (internal research use; do not republish the harvested text).

## 2. TITUS lexicon query (titusinx) — CPD / WMMPP dictionary entries

- **What it is:** the TITUS word-search interface (`titus.fkidg1.uni-frankfurt.de/database/titusinx/titusinx.asp`, language PAHLAVI). For a queried transcription it returns the lexicon entry/entries, including an "Equivalent(s) in Book Pahlavi" / CPD spelling.
- **Availability:** actually fetched (live query-result pages returned by search and readable). No login. Same TITUS copyright terms as §1 presumably apply; no bulk export found — it is a one-word-at-a-time query form.
- **Format:** HTML query results. Each hit gives: word form (transcription), type, presumptive lemma, lexicon entries with spelling, English gloss, and every textual occurrence with location + word number.
- **Sample-checks actually performed (from fetched query pages, 2026-12-03):**

  | Transcription (query) | CPD spelling returned | Note vs KOSH M contract |
  |---|---|---|
  | `ōšyār` "conscious" | `ʾwšdʾl` | ʾ…w…ʾ…l; matres present; final `l` for `r` — matches the KOSH pattern (`kār→kʾl`) |
  | `sāstār` "commander; tyrant" | `sʾstʾl` (also `{P} sʾstʾr` variant noted) | Same `l`-for-`r`; the `{B}` (Book Pahlavi) form is the `l` form |
  | `mar` "number, reckoning" | `ml` | Short; consistent |
  | `bāš` (imperative) | `YHWWNš` | Huzwāreš (Aramaeogram) — spelling is the logogram, as in the v3 huzwāreš lexicon |
  | `gādan` "copulate with" | `SLYTWN-tn` (huzwāreš); `{B} gʾtn` | Both the logogram and the phonetic spelling are given |
  | `sāstār` in WMMPP | `sʾstʾr` | WMMPP (Manichaean) gives the `r` form — i.e. the two lexica disagree on r/l, so the source of each spelling must be recorded per pair |

  The CPD spellings look **contract-compatible in the main** (matres ʾ/w/y present where KOSH M has them; the `l`-for-`r` convention agrees with KOSH `kʾl`). But these are **dictionary headword spellings**, normalised by MacKenzie, not running-text manuscript spellings — they may differ from what a given manuscript writes, and one transcription can map to several spellings (huzwāreš vs phonetic; `{B}` vs `{P}` vs `{N}` variants).
- **Estimated pair count:** MacKenzie's *Concise Pahlavi Dictionary* covers "the commonest 4,000 simple words" (preface, fetched via the PDF's text layer — see §3). So the ceiling for CPD-derived lemma pairs is ~4,000 headwords (plus inflected forms cited in entries). Overlap with the 956 KOSH pairs is unknown and must be measured — CPD is one of the sources KOSH itself draws on, so overlap may be substantial; the value is in the *non-overlapping* headwords and in the variant spellings.
- **Provenance fields present:** lexicon source per entry (CPD p. number / WMMPP), gloss, occurrence locations (text, chapter, word no.). Manuscript/edition per occurrence is given via the location string; no confidence field.
- **Verdict: usable-with-caveats.** The only verified source in this track that yields *new* (transcription → spelling) pairs beyond running text — but harvesting it means thousands of individual queries against a query-only interface with no bulk export, under TITUS terms, and every pair needs its lexicon source (`CPD` vs `WMMPP`, `{B}`/`{P}`/`{N}`) recorded, plus a lemma-disjointness check against the KOSH train/test split before any pair enters training data.

## 3. MacKenzie, *A Concise Pahlavi Dictionary* (1971, repr. with corrections 1986) — print / PDF

- **What it is:** D. N. MacKenzie, *A Concise Pahlavi Dictionary* (Oxford University Press). The same data as §2's CPD entries, in print. A PDF copy is served at `https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Concise-Pahlavi-Dictionary.pdf` (found via search; the search engine had extracted its text layer, so the PDF is OCR'd or has embedded text — not verified by opening the file itself, and no file was downloaded).
- **Availability / licence:** fetched only as search-result text. The book itself states "© D. N. MacKenzie 1971 … All rights reserved. No part of this publication may be reproduced, stored in a retrieval system, or transmitted, in any form or by any means … without the prior permission of Oxford University Press." **Not openly licensed.** Any extraction would be a fair-dealing / research-use judgement for the coordinator, not a clean open-licence ingest. (Contrast: the *data* — individual word spellings — is also available via the TITUS lexicon, §2, under TITUS terms.)
- **Format:** scanned print PDF (front matter + dictionary A–Z + English–Pahlavi index + appendix incl. "Pahlavi key"). Entries give transcription (MacKenzie's phonemic transcription) and, in the entry, the transliteration/spelling — the TITUS quotations in §2 are drawn from exactly this.
- **Estimated pair count:** ~4,000 headwords (preface: "the commonest 4,000 simple words"), same ceiling as §2.
- **Spelling-contract compatibility:** same as §2 (it IS the CPD data). Sample: `sāstār : sʾstʾl`, `ōšyār : ʾwšdʾl` (via TITUS quotations).
- **Provenance fields:** headword + page; occurrences are NOT listed in the dictionary itself (unlike TITUS, which adds occurrence locations). So CPD-alone pairs are weaker on provenance than TITUS-lexicon pairs; prefer §2 as the derivation route, §3 as the print cross-check.
- **Verdict: usable-with-caveats.** Real data, but closed licence + OCR/structuring job + dictionary-normalised spellings. Do not stage the PDF into the repo without a coordinator licence decision.

## 4. Pārsīg Database — RECHECK (the track's highest-value item)

- **What it is:** `https://www.parsigdatabase.com/` — private project, Tehran, directed by Farzaneh Goshtasp (Goshtasb), launched December 2020. Described in Mostafavi Kashani, "The Pārsīg Database", *Ancient Iranian Studies* 1(1), 2023, pp. 93–98 (open access, CC BY; DOI 10.22034/AIS.2023.406877.1015 — PDF fetched via search results).
- **What the paper says it contains (the claim, not independently verified):** all Middle Persian texts with words examined at six levels — transcription, transliteration, translation, syntactic category, morphological analysis, lexical status — plus textual references, manuscript references, and a critical edition (image) per text. Text Search shows "uploaded texts, including the Pahlavi script, transliteration, and Persian translation"; clicking a word reveals "Pahlavi spelling, transcription, transliteration, meaning, syntactic category, morphological analysis, references to Pahlavi texts, and critical editions". Word Search by Pahlavi spelling, transliteration, transcription, Persian meaning, or root. Coverage claimed: 40 Zoroastrian Middle Persian texts uploaded (some incomplete at time of writing), ~40,000 words at launch; Manichaean texts added later (first phase: Mary Boyce's *A Reader in Manichaean Middle Persian and Parthian*, 59 texts, "their spelling, transcription, translation and words" — Ancient Iran News). "Free for all researchers, provided the source is cited."
- **Recheck performed 2026-12-03:**
  - `browser.open` on `https://www.parsigdatabase.com/` **failed**: "Page not found … (page had no extractable content)", service_status 200 — i.e. the site responds but serves a JS app shell with no extractable text. Per instructions this call was NOT repeated. So the live site could not be verified this round, and no API endpoint, export button, or dump link could be confirmed.
  - Web searches for mirrors / GitHub copies / downloadable exports / API: **none found**. Queries tried: "Parsig Database Middle Persian Pahlavi dump download", "github parsig Pahlavi Middle Persian database mirror", plus the project-overview pages (ferdowsi.org, vezveze-kandu.de) — all describe the site, none link a dump or repo. No GitHub organisation/repo for Pārsīg surfaced.
  - Hugging Face datasets with "Parsig"/"Pahlavi" in the name are NOT the database (see §16): `PahGen/Parsig-English` (<1K rows, 26.3 kB parquet), `Mahdi-Salahshour/parsig_pos` (465 kB, POS tagging), `Sanyarr/Pahlavi` and `mahyargbn/pahlavi` (~1.5 kB stubs). None evidences a spelling layer.
  - Phase-2 status (from the brief) is unchanged: "the API 404'd without auth". No new evidence of a public API.
- **Estimated pair count if access were obtained:** ~40,000+ words (launch figure; grown since, with 40 Zoroastrian texts + 59 Manichaean texts). Even a 10% usable yield would dwarf the current 956 KOSH pairs — but this is a *claimed* figure from the project's own paper, not a fetched count.
- **Spelling-contract compatibility:** NOT sample-checked — no live data could be read. The paper's "Pahlavi script" layer is described as calligraphy/spelling per word, which is exactly the needed layer, but its transliteration convention (which matres, how huzwāreš is written) is unknown until a sample is seen.
- **Provenance fields (claimed):** source text, manuscript references, critical-edition image per text, per-word morphological/syntactic analysis. If true, provenance is the best of any source in this track.
- **Verdict: unverifiable.** Still closed as far as can be established from the outside: no public dump, no mirror, no public API, and the live site would not render for a fetch. This is the single most valuable follow-up in the whole track — but it requires a coordinator decision (request access / permission from the project; **this investigator did not contact anyone**, per the brief) — it cannot be used as-is, and its word counts must not be quoted as confirmed data.

## 5. Avesta.org and other digital libraries with Pahlavi texts

- **Avesta.org** (`avesta.org`, incl. `avesta.org/pahlavi/`, `avesta.org/mp/*`): actually fetched (multiple pages via search results). Content is **English translations only** — SBE West translations (Bundahishn, etc., CC-BY 4.0 per the Bundahishn PDF footer), Tarapore/Zaehner translations of short texts, Sanjana's Karnamag translation. The Pahlavi-texts index page lists ~20 texts (Arda Viraf, Bundahishn, Dadestan-i Denig, Denkard, Menog-i Khrad, Rivayats, Zand-i Vohuman Yasht, Karnamag, etc.) but each page serves the translation, with at most transliterated technical terms inline (normalised spelling, e.g. "chinwad" per Kotwal & Boyd). The Dhalla *Nyaishes* page notes the print edition had "the complete Pahlavi text … in transliteration" — but the site serves Dhalla's translation, not that transliteration. **No Pahlavi-script layer, no downloadable transliteration layer, no word-aligned data.** Verdict: **not-usable**.
- **sacred-texts.com (Internet Sacred Text Archive)** — SBE Pahlavi Texts Parts I–V (West) and Zend Avesta: translations with indexes of transliterated names; no script layer. Verdict: **not-usable**.
- **archive.org** — scans of the same 19th-century editions (Sanjana's Denkard 1891, West SBE). The Denkard Madan 1911 print is already in the repo (`18_Raw_Pahlavi_Script/work/dinkard-madan-1911-part1.pdf`, `part2`). No new machine-readable spelling layer. Verdict: **not-usable** (for this goal).
- **Royal Asiatic Society Online Collections (IIIF)** — manuscript images (e.g. "Notes on Pahlavi syntax, chiefly from the Dēnkart", Middle Persian/English). Images only, no transcription. Same OCR-only route as the Madan print. Verdict: **not-usable directly**.

## 6. LINDAT / CLARIAH — other Iranian / Middle Persian items besides MPCD

- **Searches performed:** `site:lindat.mff.cuni.cz` + "Middle Persian / Pahlavi / MPCD" → **no results**; "LINDAT CLARIAH repository search Iranian languages corpus handle" → only modern-Persian items; "CLARIN Virtual Language Observatory 'Middle Persian' resource" → **no VLO record for Middle Persian** (results were the FU Berlin MPCD workshop page, UCLA Iranian Library, Invisible East, and Pārsīg papers — no LINDAT item).
- **What LINDAT does hold for Persian (found, for the record):** modern Persian only — LSCP Large Scale Colloquial Persian (`hdl.handle.net/11234/1-3195`), "Persian morphologically segmented lexicon 0.5". Both are contemporary Persian (Twitter-era), useless for Book Pahlavi spelling.
- **MPCD is NOT in LINDAT:** MPCD lives at `mpcorpus.org` (Bochum/Berlin/Cologne) and is not deposited in the LINDAT repository as far as any search shows. No handle exists to record.
- **Verdict: not-usable (none found).** No LINDAT/CLARIAH item for Middle Persian, Pahlavi, or any Iranian historical language was located. (Absence-of-evidence caveat: this is search-based; a VLO/ LINDAT catalogue search by the coordinator with a CLARIN account could double-check, but three differently-angled searches all came back empty.)

## 7. "Digital Corpus of Middle Persian" and Frankfurt / Göttingen / SOAS / Oxford projects

- **The "Digital Corpus of Middle Persian" IS MPCD (excluded).** `mpcorpus.org` and CERES Bochum describe the "Zoroastrian Middle Persian: Digital Corpus and Dictionary (MPCD)": ~50 texts, ~705,000 tokens (CERES page says ~54 texts / 687,000 words), based on the ~20 oldest Pahlavi codices (13th–17th c.), DFG long-term project 2021–2030, run by Ruhr-Universität Bochum + FU Berlin + University of Cologne. There is **no separate Frankfurt or Göttingen project of this name** — Frankfurt is TITUS (§1–2); Göttingen appears only as MacKenzie's former chair and as the Göttingen Academy (which hosts e.g. Greek-manuscript cataloguing, not a Pahlavi corpus). No downloadable MPCD corpus was found in this track (that is the sibling coordinator's MPCD-in-UD / MPCD-access question, not re-litigated here).
- **Pre-history worth noting for provenance:** the MPCD grew out of a 2017 Bochum / 2018 Berlin workshop series ("Pahlavi Digital Corpus and Dictionary", FU Berlin Institute of Iranian Studies, 8–9 March 2018, participants incl. Cantera, Durkin-Meisterernst, Jügel, König, Rezania, Shaked, Zeini). No data product came out of the workshops themselves.
- **SOAS:** the "Dictionary of Manichaean Texts" project is print only — Durkin-Meisterernst, *Dictionary of Manichaean Middle Persian and Parthian*, Corpus Fontium Manichaeorum III/1 (Brepols, 2004), xxx+428 pp. The Pārsīg paper (2023) states explicitly that the SOAS dictionary has "not yet been presented as a database". And it is Manichaean script, not Book Pahlavi — out of scope even if digitised. Verdict: **not-usable**.
- **Oxford:** see Invisible East (§11) and the Oxford Centre for Late Antiquity (Cantera's Corpus Avesticum Berolinense is an *Avestan* edition project, Berlin-based, not Pahlavi). No Oxford Pahlavi corpus project found.
- **Verdict: not-usable (no such separate project).** Do not list "Frankfurt/Göttingen Digital Corpus" as a source — it is MPCD under a different description.

## 8. TEI corpora beyond OpenAMPD (incl. OpenAMPD newer-release check)

- **OpenAMPD recheck — no newer release.** Landing page `https://mp.melc.berkeley.edu/exist/apps/OpenAMPD/landing.html` fetched 2026-12-03: still **"152 Documents"**, founded 2022, "Middle Persian documents from the 3rd to 8th centuries CE". This matches the known harvest (152/152 TEI docs, CC BY-NC-SA). No new release count or version was found (Zeini's publications page lists a Nov 2025 OpenAMPD talk, no new release). Nothing to add here.
- **Other TEI Pahlavi corpora — none found.** MPCD *promises* TEI encoding ("encoded according to the guidelines developed by the Text Encoding Initiative") but no TEI release is public. Invisible East encodes in TEI/XML (§11) but no downloadable MP TEI was verified. No other TEI corpus of Zoroastrian Middle Persian surfaced in any search.
- **Verdict:** OpenAMPD unchanged (152 docs); no additional TEI corpus exists to survey.

## 9. Universal Dependencies — Middle Persian / Pahlavi treebank recheck

- **Documentation exists; treebank does not (in UD 2.19).** `https://universaldependencies.org/pal/index.html` fetched 2026-12-03: full annotation guidelines for Middle Persian, explicitly MPCD-authored ("The MPCD makes use of all PoS categories except for SYM (as of February 2026)"), with tokenisation notes that read like MPCD working notes (words separated by space in the annotation vs. manuscript spacing/ligatures; punctuation as independent tokens). BUT the UD languages list (`universaldependencies.org/languages.html`, UD 2.19) shows Middle Persian (`pal`, Indo-European / Iranian, Script: Arab) with the **"Treebanks in UD 2.19" column empty** — compare Persian (`fa`), which lists PerDT and Seraji. No `UD_Middle_Persian-*` repository surfaced in search either (queries for `UD_Middle_Persian`, `pal_mpcd`, "treebank sentences tokens" returned only the `fa` treebanks).
- **Interpretation:** the UD-Middle Persian treebank is in development inside MPCD (the sibling coordinator's MPCD-in-UD track) and has not been released into UD as of v2.19. There are **no CoNLL-U files to fetch**.
- **Forward note for the coordinator:** even when released, the UD FORM column's content needs checking before it can feed spelling pairs — UD guidelines discuss tokenisation and morphology, not a script layer, and MPCD's own layers are transliteration + transcription. A UD release would give (transcription, lemma, POS, syntax) — valuable as a *scaffold* for aligning spellings, not as spellings themselves — unless its MISC/extra columns carry the transliteration. Recheck at UD 2.20.
- **Verdict: not-usable (no files exist).** The question "does a UD Pahlavi treebank exist at all" is answered: **no, not in any public UD release as of 2026-12-03.**

## 10. Sasanika: Late Antique Near East Project (UCI)

- **What it is:** `sites.uci.edu/sasanika/` — editions of inscriptions and a few short Middle Persian texts, with transliteration / transcription / translation per item (e.g. Towers of Lajim inscription gives both the transliteration and the transcription; the Tabarestān Tab. 13 document gives transcription + translation).
- **Availability:** actually fetched (multiple pages via search). Public HTML, no login. No bulk download, no index/dump; each item is a hand-made page.
- **Format:** HTML pages, item by item. No script layer (transliteration is the spelling notation, as in TITUS, but only for a handful of items).
- **Estimated pair count:** tens of words. The inventory is small (royal/private inscriptions + a few short texts such as *Māh ī Frawardīn rōz ī Hordād*, whose page shows empty Transcription/Translation fields in the fetched copy). The project's own assessment in the repo (phase 2) already characterised Sasanika as a thin source (37/65 inscription pages without text).
- **Provenance:** bibliography per item, good; no per-word confidence.
- **Verdict: not-usable at scale.** Not worth a harvesting pass for spelling pairs; the few transliterated words it has are already covered by the same editions elsewhere (TITUS/MPCD).

## 11. Invisible East (Oxford)

- **What it is:** Oxford's Invisible East programme (Arezou Azad), digital corpus v2.0 live at `https://www.invisible-east.org/` (announced via H-Net; corpus explorer toggles languages incl. New Persian, Arabic, Bactrian). Middle Persian is one of its seven languages.
- **What was actually verified:** the Middle Persian *inventory* page (`invisibleeast.web.ox.ac.uk/editions-middle-persian`) is **bibliographic only** — a table of shelfmarks (Berk./Berl./LA/Tab./Tehran) with published-edition references (Weber, Gignoux, Macuch), no texts, no transcriptions. Interviews with the programme director confirm documents are encoded in tailor-made TEI/XML on eXist, with a corpus explorer — but **no downloadable Middle Persian TEI or text was located**, and the v2.0 announcement's feature list does not name Middle Persian texts as viewable.
- **Overlap warning:** the MP documents inventoried are the Berkeley/Berlin/LA/Tabarestān documentary collections — i.e. the same documentary corpus as OpenAMPD (which already harvested 152 documents). Any future Invisible East MP release would largely duplicate OpenAMPD, and documentary Pahlavi (administrative cursive) is a different register from the Zoroastrian Book Pahlavi the spelling model targets.
- **Verdict: unverifiable / not-usable now.** Revisit if a Middle Persian text view or TEI download appears on invisible-east.org; until then, catalogue listing only — not confirmed data.

## 12. Avestan Digital Archive (ADA, FU Berlin)

- **What it is:** `ada.geschkult.fu-berlin.de` — Cantera's Avestan Digital Archive: digitised manuscripts from Bombay, Navsari, Poona, etc., published as facsimile book volumes (ADA Series, 2008–2010, e.g. Pahlavi Vīdēvdād MSS E10, G25, G34, F10, L4, M3, Bh11, B1; Pahlavi Yasna MSS; Pahlavi Visperad MSS).
- **Availability/format:** manuscript **images** (facsimile PDFs/books), no transcription or transliteration layer. The Pahlavi translation is present *in the images* (interlinear with Avestan), so the spelling data exists only as ink on pages.
- **Verdict: not-usable directly.** Same route as the Madan print: usable only via the OCR/labelling pipeline (track: Madan OCR), not as a text source. Noted here so the coordinator knows the image pool exists (dozens of Pahlavi Vīdēvdād/Yasna manuscripts) if the OCR path ever needs more manuscript images.

## 13. Turfanforschung / Manichaean texts (BBAW, Berlin)

- **What it is:** `turfan.bbaw.de` — Iranian texts in the Turfan collection; MIRTEXT file (published Middle Persian and Parthian material in Manichaean script, basis of the *Dictionary of Manichaean Middle Persian and Parthian*, 2004); linked to the Digital Turfan Archive; Unicode-encoded.
- **Verdict: not-usable (out of scope).** The Middle Persian here is in **Manichaean script**, not Book Pahlavi — its spellings do not transfer to the Book Pahlavi spelling task (different script, different orthographic conventions). The one Book Pahlavi-adjacent item, the **Pahlavi Psalter**, is in Psalter script (a distinct script). Recorded only to close the loop: the BBAW Turfan material is not a Book Pahlavi spelling source.

## 14–15. SOAS dictionary; UCLA Iranian Library

- Covered in §7 (SOAS, print-only, Manichaean script) and here: **UCLA Yarshater Center — Iranian Library** (`yarshater.ucla.edu/research/iranian-library/`): a *planned* digital library. Scope text uses future tense throughout — Old Iranian texts and Middle Iranian texts (incl. "Middle Persian Zoroastrian texts (Book Pahlavi)") "shall" be edited with "text in transliteration/transcription and English translation as well as the possible inclusion of manuscripts as a digital resource". **Nothing is published yet.** Verdict: **not-usable yet**; worth a recheck in a year, not now.

## 16. Hugging Face datasets named Parsig / Pahlavi

- `PahGen/Parsig-English` — fetched 2026-12-03 (dataset page, crawled 2026-11-27): **<1K rows, 26.3 kB parquet**, 2 commits, README 305 bytes. Name suggests transliteration→English sentence pairs; no spelling layer is evidenced on the page (no columns shown in the fetched text). Verdict: **not-usable** for spelling pairs (and far too small even if it had them).
- `Mahdi-Salahshour/parsig_pos` — 465 kB, 4 commits: POS-tagging dataset (transcription-based, per the ParsiPy-adjacent work). No spelling layer evidenced. Verdict: **not-usable**.
- `Sanyarr/Pahlavi`, `mahyargbn/pahlavi` — ~1.5 kB each, single "initial commit", essentially `.gitattributes` only. Stubs. Verdict: **not-usable**.
- (For completeness: `MatinaAI/matina_persian_text_corpus` is 73B tokens of *modern* Persian — irrelevant.)

## 17. ParsiPy (arXiv:2503.17810, code github.com/openscilab/parsipy)

- **What it is:** "ParsiPy: NLP Toolkit for Historical Persian Texts in Python" — tokenisation, lemmatisation, POS tagging, phoneme-to-transliteration, word embeddings for Pārsīg; demo example from "Corpus Of Pahlavi Texts" (*Andarze Azarabade Mehrsepandan*).
- **Why it is NOT a gold source:** its transliteration→Book Pahlavi conversion is a **rule-based + LSTM model that generates spellings** — i.e. it does the same job as our converter, with the same risk of inventing spellings. Its training/eval data is transcription-based. Using its outputs as training gold would be circular (training the spelling model on another model's spelling guesses). The paper itself notes Book Pahlavi "lacks a Standard Unicode encoding" and that "most digital resources rely on phonetic transcriptions".
- **Verdict: not-usable as gold.** (Its dataset/code could be useful for *evaluation* comparison or as a baseline converter, but that is a different track's decision.)

## 18. Mansouri 5-volume Pahlavi Dictionary (2015–2021)

- **What it is:** Yadollah Mansouri's *Pahlavi Dictionary*, 5 volumes, 2015–2021 — cited in the Pārsīg paper as including "all the words of this language found in Middle Persian texts".
- **Availability:** no digital version found in any search; print only as far as established. No licence, no file list, no pair count can be recorded.
- **Verdict: unverifiable.** If a digital copy ever surfaces it would be a major dictionary source (same class as §2–3), but nothing was located to verify.

## 19. Other items checked and closed

- **Frahang-ī Pahlavīg** (the Pahlavi glossary of Aramaeograms): ~1,300 words incl. forms; editions are print (Asa & Haug 1867 etc.); the glossary gives logogram → Middle Persian equivalent with Pazand interlinear — i.e. it *is* a huzwāreš spelling source in principle, but only in print, and its ~500 headwords are mostly logograms already covered by the v3 huzwāreš lexicon (21 entries) and by CPD. No digital edition found. Verdict: **not-usable** in digital form; noted for the huzwāreš track.
- **Middle Persian Dictionary Project (Shaked & Cereti, 2005; `mpdp.mpdict.com`)**: cited in a 2020 paper as a source for Zoroastrian MP occurrences; the site was not reachable/verifiable in this track and the project was folded into MPCD. No separate data. Verdict: **unverifiable / superseded by MPCD**.
- **Pahlavazh (`pahlavazh.ihcs.ac.ir`) and Pahlavica (`pahlavica.org`)**: online dictionaries cited in the Pārsīg paper. Pahlavazh: transliteration + Persian meanings + text references only, from nine MP texts, no expansion possible. Pahlavica: transcription + transliteration + English/Persian meanings + etymology + one example per entry — **transliteration is given, but whether the "transliteration" field is the spelling (as in TITUS/CPD) or a phonemic rendering was not verified** (neither site rendered content for a fetch in this track). Both are single-entry web dictionaries with no bulk access evidenced. Verdict: **unverifiable** — worth one targeted check by a follow-up (open both sites, inspect one entry each, record whether the transliteration field carries sign-level spelling); not counted as a source now.

---

## Recommendations to the coordinator (in priority order)

1. **Pārsīg Database (§4) is the one source that could change the numbers.** ~40k words with per-word Pahlavi spelling + provenance, "free for researchers provided the source is cited" — but no public dump/API/mirror exists and the site did not render for fetch. Next step is a *coordinator* decision: request access / export permission from the project (do not scrape; the site is a JS app with no public API). If access is granted, contract-check a sample against KOSH M before ingesting, and keep Pārsīg pairs lemma-disjoint from the v5 test set.
2. **TITUS inventory diff (§1) is the cheapest certain gain.** Diff local `05_TITUS/titus_inventory.jsonl` against the live TITUS Pahlavi list; harvest any missing Avesta-PT / Denkard / MPT / Rivayat groups by the phase-2 page-fetch method. This is the same source family already in the repo, so licence handling is already understood — but confirm whether Avesta-PT is actually missing before spending effort.
3. **TITUS lexicon / CPD (§2–3) is the second-cheapest gain, lemma-level.** ~4,000 CPD headwords, sample-checked as contract-compatible (incl. the `l`-for-`r` and huzwāreš cases). Cost: thousands of single-word queries, no bulk export; each pair needs lexicon-source and variant (`{B}`/`{P}`/`{N}`, CPD vs WMMPP) recorded, and a lemma-overlap measurement against KOSH before use. Dictionary-normalised spellings should be flagged as such (weaker provenance than running-text tokens) and probably kept out of the *test* set.
4. **UD recheck at v2.20 (§9).** No treebank exists now; when MPCD's UD treebank lands it will be a scaffold (lemmas/POS/syntax), not spellings — check whether its columns carry a transliteration layer.
5. **Do not spend time on:** Avesta.org, LINDAT, Sasanika, Invisible East (until an MP text view appears), ADA images (unless the OCR track wants more manuscript images), Turfan/Manichaean material, HF Parsig stubs, ParsiPy outputs as gold. All checked and closed above with reasons.
6. **Open follow-ups for a later pass (not verified this round):** Pahlavazh / Pahlavica entry inspection (§19); Mansouri dictionary digital availability (§18); KOSH API sample-check retry with correct query parameters (the bare `/entries` endpoint returned HTTP 400 — the brief's URL may need parameters; retry with the documented query form, not the bare URL).

## What was NOT done (limits of this track)

- No one was contacted and no email was sent, per the brief.
- Nothing was downloaded or staged into the repo; no file besides this findings file was written; no git commands were run.
- The KOSH API sample-check failed (HTTP 400 on the bare endpoint) and was not retried or worked around, per instructions.
- `parsigdatabase.com` failed to render for fetch (JS shell, no extractable content) and was not retried, per instructions.
- Pair-count estimates for TITUS-beyond-28 and Pārsīg are *claimed / inferred* figures, labelled as such — they are not fetched counts.
- Spelling-contract sample-checks were done only where live data could be read (TITUS lexicon, §2). All other contract statements are by analogy to the brief's KOSH golds.
