# Alternative Middle Persian spelling-data sources — survey report

- **Branch:** `alt-data-survey` (from main `dc668a4`); **date:** 2026-12-03
- **Goal:** sources of (transliteration → attested Book Pahlavi spelling) pairs, or sources from which such pairs can be derived with documented provenance, to grow data beyond the current 956 KOSH pairs and improve generalisation on fully unseen lemmas. Current clean benchmark: seq2seq v5, hybrid 61.1% on a 144-word lemma-disjoint test; KOSH M-spellings exhausted (932 entries with M).
- **Method:** five investigator tracks (dictionaries, Hugging Face, GitHub, other scripts, libraries/repositories). Three tracks completed and are the basis of this report (`findings-dictionaries.md`, `findings-libraries.md`, `findings-scripts.md`). **Two tracks did NOT deliver** — Hugging Face and GitHub were closed during the wrap-up before reporting, so they have **no findings file and no coverage** in this report; the only Hugging Face evidence is what the libraries track checked incidentally (§16 of its file). Do not treat their absence as "nothing found".
- **Constraints honoured:** no one contacted, no email sent; no data merged into any train/dev/test split; nothing staged into the repo; v5 files and the benchmark untouched; main untouched at `dc668a4`.

## 0. Read this first — two corrections that change the verdicts

### 0a. The brief's sample gold `kār → kʾl` is wrong at M level

Verified live by the scripts track (KOSH API with `field=trc`, 2026-12-03) and against the local clean file:

- `kosh-pairs-clean.jsonl`: `{"trc": "kār", "m": "kʾr", ...}` — M gold is **`kʾr`**, not `kʾl`.
- Live KOSH entry for `kār`: M-segment `Mkʾr`; JSON `trl` field `["kʾl"]`.

So `kʾl` is the **`trl`** value, not the M gold the dataset uses. The other two brief samples check out (`ud → ʾwd`, `dād → dʾd`). **Consequence for this report:** every contract judgement in the dictionaries and libraries tracks that used `kʾl` as the KOSH pattern has been re-read at M-string level below. In particular the libraries track's claim that TITUS/CPD spellings are "contract-compatible in the main" because they write `l` for `r` is **reversed at M level**: CPD writes `l` where M gold writes `r` — the same systematic difference as MacKenzie, not an agreement.

### 0b. The target is M strings, not Book print strings

Gold = the `<trcEvid><lang>M</lang>` manuscript spelling, NOT the JSON `trl` field (tooth read as `t`, waw as `l`, trailing stress mark). Verified examples: `dād`: M `dʾd` vs `trl` `dʾtˈ`; `āzād`: M `ʾʾzʾd` vs `trl` `ʾcʾtˈ`; `kār`: M `kʾr` vs `trl` `kʾl`. M gold is a **distinction-preserving** spelling: it keeps `r` distinct from `l/w`, `z` from `č/c`, `d` from `t`. Book Pahlavi *print* merges exactly those (page-35 finding: print writes `r` with lamed; `kār` in print is `kʾl`). The converter maps M strings onto Book *signs*. **Compatibility of any source must therefore be judged at the M-string level** (does its transliteration string equal the M string?), and a source matching M strings is *not* thereby Book print spelling.

### 0c. The contract gap, stated once

All pre-KOSH printed sources (MacKenzie, Nyberg, CPD via TITUS) use the **historical convention**: `l` for `r`, final `t` for etymological `d`, `p` for `f`. KOSH M gold uses the **distinction-preserving normalisation**: `r`, `d`, `f`. Re-scored against true M gold, MacKenzie is **0/3 exact** (kār `k'l` vs M `kʾr` — l/r; dād `dʾt'` vs `dʾd` — t/d; kard `kʾrt'` vs `kyrd` — mater + t/d), not the 1/3 the dictionaries track reported against the wrong `kʾl` gold. A contract-mapping layer (`l→r`, final `t→d`, `p→f`) is conceivable, but it must be **validated on a larger overlap sample first** — not every `l` is an `r`, not every final `t` is a `d`. Merging without that measurement would repeat the OpenAMPD mistake (only ~45% contract-compatible; pretraining on it hurt).

## 1. Verdict table (deduped across tracks)

Verdicts: **usable** / **usable-with-caveats** / **evaluation-only** / **not-usable** / **unverifiable**. "Estimated pairs" are headword/word counts from publishers and prefaces, or claimed figures — not measured extractions — unless marked as fetched.

| # | Source | Verdict | Est. pairs | Why, in one line |
|---|---|---|---|---|
| 1 | **Pārsīg Database** (Mostafavi Kashani, from 2020) | **unverifiable — highest-value follow-up** | ~40,000 words claimed at launch; 40 Zoroastrian texts + 59 Manichaean texts since | Per-word Pahlavi spelling + transliteration + transcription + manuscript refs claimed, "free for researchers provided the source is cited" — but no dump, mirror, or public API found; live site serves a JS shell with no extractable content |
| 2 | **TITUS lexicon query (titusinx) — CPD / WMMPP entries** | usable-with-caveats | ~4,000 CPD headwords (lemma-level) | Per-word queries return attested spellings (sample-checked live); query-by-query only, no bulk export; spellings use the historical convention (l for r), so they need the contract mapping of §0c; record lexicon source + `{B}`/`{P}`/`{N}` variant per pair |
| 3 | **TITUS text pages beyond the 28 harvested** (Avesta-PT, Denkard, MPT, Rivayats) | usable-with-caveats | Unknown; needs inventory diff | Word-aligned transliteration (= spelling) + transcription on live pages; Avesta-PT word numbers run past 55,000, Denkard Book 6 past 16,000 — but overlap with the local 28 is unconfirmed, no bulk download, TITUS no-republication terms |
| 4 | **Manichaean Middle Persian** (MIRTEXT + TITUS mirma, already local) | usable-with-caveats — auxiliary only | Several thousand distinct word-forms; tens of thousands of tokens after filtering (counting pass still needed) | 6/6 sample words match M gold exactly (`ʾwd`, `dʾd`, `ʾʾz`, `xwdʾy`, `ʾʾzʾd`, `pd`); phonetic, distinction-preserving, logogram-free — but it is not Book Pahlavi: never teaches logograms, mergers, or Book matres habits; label `script=manichaean`, version a letter-collapse table, filter to MP chunks, exclude compiled/damaged spellings |
| 5 | **MacKenzie, *Concise Pahlavi Dictionary* (1971)** | usable-with-caveats | ~4,000 headwords | OCR text fetched (archive.org, 31,526 lines); entries carry bracketed transliteration = Book spelling; but in copyright (OUP), OCR needs cleanup + image verification, and the historical convention needs the §0c mapping (0/3 vs true M gold) |
| 6 | **Nyberg, *Manual of Pahlavi* II, Glossary (1964/1974)** | usable-with-caveats | ~3,000 words | OCR text fetched (38,181 lines); bracketed spellings + per-entry text/line references (better provenance than MacKenzie); same historical convention; in copyright (Harrassowitz); overlap with MacKenzie likely large, so marginal yield is smaller than 3,000 |
| 7 | **West & Haug, *Glossary and Index of the Pahlavi Texts* (1874)** | usable-with-caveats | Not counted | Public domain — the only clearly-licensed spelling-bearing source; Pahlavi type in print, OCR destroys the script, so scan-image level only; best test case for an extraction pipeline |
| 8 | **Pahlavi Psalter** (BBAW PDF, Durkin-Meisterernst 2012) | evaluation-only | ~500–700 lemmata | Real transcription→Psalter-spelling pairs, well provenanced — but 0/15 sample words match M gold (logograms where M is phonetic, dropped matres, `r→l`, `-k` for `-g`); training on it would teach the wrong target |
| 9 | **Inscriptional Pahlavi** (Sasanika / Back 1978 / Gignoux 1972 / Paikuli) | evaluation-only | Few thousand tokens, mostly names/titles | Real transliteration exists, but function words are logograms (`ud→W`, `pad→PWN`, `az→MNW`, `šāh→MLKA`), archaic morphology, 19 distinct letters Book merges; 0/5 vs M gold; ŠKZ transliteration and Paikuli PDF downloadability unverified |
| 10 | **Haug & Jamaspji, *Frahang ī Pahlavīg* (1867)** | usable-with-caveats, low priority | ~1,300 words incl. forms, ~500 heterograms | Public domain; mostly huzwāreš logograms, thematic order, 19th-century edition, image-level extraction only |
| 11 | **Mansouri, *Pahlavi Dictionary*, 5 vols (2015–2021)** | unverifiable | Claims "all words in MP texts" | Print only; no digital copy found (only a Vol. II preface on Academia); highest-value "ask" — not contacted per task |
| 12 | **Farahvashi, *Pahlavi Dictionary* (1967)** | unverifiable | — | Print only; no digital copy found |
| 13 | **Boyce, *Word-List of Manichaean MP and Parthian* (1977)** | not-usable | — | HathiTrust limited/search-only; and Manichaean script, not Book Pahlavi |
| 14 | **Durkin-Meisterernst, *Dictionary of Manichaean MP and Parthian* (2004)** | not-usable / unverifiable | — | Brepols print only; underlying SOAS DbMT restricted/unpublished, "not yet presented as a database"; Manichaean script anyway |
| 15 | **Avesta.org** | not-usable | — | English translations only; no script or transliteration layer |
| 16 | **LINDAT / CLARIAH** | not-usable (none found) | — | No Middle Persian / Pahlavi item; Persian holdings are modern Persian only; MPCD is not in LINDAT |
| 17 | **"Digital Corpus of Middle Persian" / Frankfurt / Göttingen projects** | not-usable (no such separate project) | — | The "Digital Corpus" IS MPCD (Bochum/Berlin/Cologne, excluded); no Frankfurt or Göttingen Pahlavi corpus exists |
| 18 | **OpenAMPD** | no newer release | — | Landing page fetched 2026-12-03 still shows 152 Documents, matching the known harvest |
| 19 | **Universal Dependencies — Middle Persian treebank** | not-usable (no files) | — | Guidelines for `pal` exist (MPCD-authored, "as of February 2026") but the UD 2.19 languages list shows an empty treebank column; recheck at UD 2.20; even when released it would be a scaffold (lemmas/POS/syntax), not spellings, unless its columns carry transliteration |
| 20 | **Sasanika (UCI)** | not-usable at scale | Tens of words | A few inscriptions/short texts, transliteration+transcription, no script layer, no bulk; 37/65 inscription pages without text (phase 2) |
| 21 | **Invisible East (Oxford)** | unverifiable / not-usable now | — | Middle Persian page is a bibliography only; TEI corpus v2.0 live but no downloadable MP texts verified; documents overlap OpenAMPD |
| 22 | **Avestan Digital Archive (FU Berlin)** | not-usable directly | — | Manuscript facsimile images/PDFs only; no transcription layer (image pool exists if the OCR track ever needs more manuscript images) |
| 23 | **Turfanforschung / Manichaean texts (BBAW)** | not-usable (out of scope) | — | Manichaean script, not Book Pahlavi (covered properly under #4) |
| 24 | **SOAS Dictionary of Manichaean Texts** | not-usable | — | Print only (Brepols 2004); "not yet presented as a database" (2023); Manichaean script anyway |
| 25 | **UCLA Yarshater Iranian Library** | not-usable yet | — | Planned, not built; editions "shall encompass" transliteration/transcription |
| 26 | **Hugging Face "Parsig/Pahlavi" datasets** (checked incidentally by the libraries track; the dedicated HF track did not deliver) | not-usable | — | `PahGen/Parsig-English` (<1K rows, 26.3 kB), `parsig_pos` (POS tagging, no spelling layer), `Sanyarr/Pahlavi` and `mahyargbn/pahlavi` (~1.5 kB stubs) |
| 27 | **ParsiPy** (arXiv:2503.17810) | not-usable as gold | — | Its transliteration→Book Pahlavi module *generates* spellings (rules/LSTM); using its outputs as training gold would be circular |
| 28 | **Pahlavazh / Pahlavica** (online dictionaries) | not-usable / unverifiable | — | Transliteration + meanings only, no spellings (Pahlavazh, 9 texts); Pahlavica's "transliteration" field not verified as sign-level spelling; no bulk access evidenced |
| 29 | **Lexicon of Iranian Languages (Cologne)** | unverifiable (dead) | ~4,200 entries (historical claim) | Former online home of MacKenzie; old `cpd-search.html` URL returns 404 (verified 2026-12-03) |
| 30 | **Jamasp-Asa, *Pahlavi, Gujarati and English Dictionary* (1877–)** | unverifiable | — | HathiTrust full view v.1; no downloadable structured text found |
| — | **Middle Persian Dictionary Project (Shaked/Cereti)** | unverifiable / superseded by MPCD | — | Discontinued predecessor of MPCD; no public dictionary/database found |
| — | **Wiktionary, Middle Persian entries** | not-usable | — | Book Pahlavi script largely missing (standing "Requests for Book Pahlavi script" category); derivative of MacKenzie |

## 2. Ranked shortlist

1. **Pārsīg Database** — the only source that could change the numbers (~40,000 claimed words with per-word Pahlavi spelling + transcription + transliteration + manuscript references, "free for researchers provided the source is cited"). Blocked only on access: no dump, mirror, or public API found; live site did not render for fetch. See §3.
2. **TITUS lexicon (CPD) + TITUS texts beyond the 28** — the cheapest certain gain, same source family already in the repo. Lexicon: ~4,000 headwords, verified live, query-by-query. Texts: Avesta-PT / Denkard / MPT / Rivayats live, size unknown until the inventory diff. Both need the §0c contract mapping validated and lemma-overlap measured against KOSH before any training use; dictionary-normalised spellings should be flagged as such and probably kept out of the *test* set.
3. **Manichaean mirma / MIRTEXT (already local)** — the only verified contract-close auxiliary source (6/6 vs M gold). Needs only a counting + filtering pass over local files (MP chunks only, clean tokens only, `script=manichaean` labels, letter-collapse table). Adds thousands of new lemmas/forms and running-text context; adds no Book logogram or merger evidence.
4. **MacKenzie + Nyberg** — ~4,000 + ~3,000 headwords, OCR already fetched; extraction cost (cleanup + image verification) plus the §0c mapping validation plus a licence judgement (both in copyright). Start extraction with the public-domain West & Haug 1874 as the pipeline test case before touching the in-copyright scans.
5. **Mansouri 5-volume dictionary** — print-only, unverified; the highest-value "ask" if a digital edition exists (publisher enquiry — not done, needs user approval to contact).

## 3. Most promising source — Pārsīg Database

**Why it wins:** it is the only candidate that claims exactly the needed layer at scale — per-word Pahlavi spelling paired with transliteration and transcription, with source-text and manuscript references per word, across 40 Zoroastrian texts plus inscriptions plus (later) 59 Manichaean texts — and it claims to be free for researchers who cite the source. Even a 10% usable yield would dwarf the current 956 KOSH pairs. No other candidate combines scale, spelling layer, and provenance.

**Why it is not usable today:** two tracks searched independently and neither recovered a working URL, dump, mirror, or public API. The libraries track's fetch of `parsigdatabase.com` returned a JS app shell with no extractable content; the dictionaries track found no URL in the 2023 paper itself (its footnotes link other dictionaries, not Pārsīg) and did not verify the `parsig.org` address reported via Omniglot. Its word counts are the project's own claims, not fetched counts.

**Concrete next step to obtain it (read-only, no contact yet):**
1. Locate the live site: try the reported `http://www.parsig.org/` address and the author's institutional pages (IHCS / Ferdowsi University); confirm the site loads and word search works.
2. Test word search for the KOSH golds (`ud`, `dād`, `kār`, `kard`) and record whether the returned spelling field matches M strings or the historical convention — contract-check a sample against KOSH M *before* any ingest decision.
3. Check for an export/API/download mechanism on the site; if none exists, the follow-up is an access request to the project — **that contact needs the user's explicit approval first** (none is given here; the MPCD email was cancelled by the user on the same day, so do not assume correspondence is welcome).

If Pārsīg cannot be located or accessed, fall back to shortlist items 2–3 in order (TITUS lexicon/texts, then the Manichaean counting pass) — both are actionable without any third party.

## 4. What the survey establishes for the next dataset version

- **Target definition:** state explicitly whether a new dataset version targets M strings or Book print strings (§0b). They differ systematically; the v5 benchmark is M-string.
- **Contract mapping is a prerequisite, not an afterthought:** any source in the historical convention (MacKenzie, Nyberg, CPD, TITUS lexicon) needs a validated mapping to M strings before training use, measured on a few hundred shared lemmas — the OpenAMPD lesson applies to all of them.
- **Script must be a labelled field:** Book vs Manichaean vs Psalter vs Inscriptional spellings must never be mixed silently; Psalter and Inscriptional are evaluation-only under their own contracts.
- **Provenance schema (per pair):** source, text, manuscript/edition, lexicon-vs-running-text, script, variant (`{B}`/`{P}`/`{N}`, CPD vs WMMPP), confidence/flags (damaged, reconstructed, compiled-text, dictionary-normalised). The TITUS lexicon and Manichaean sources already carry most of these fields; MacKenzie/Nyberg carry only work-list-level provenance.
- **Overlap control:** every new pair must be checked for lemma overlap against the v5 train/dev/test splits (and against the 19 leakage-flagged entries) before entering any split; splits stay independent by source AND lemma, as the user ordered.
- **Licences are the binding constraint, not availability:** MIRTEXT, the BBAW Psalter PDF, TITUS, Sasanika, MacKenzie, Nyberg are all fetchable/readable but none states an open licence; all are scholarly-use. Nothing here is cleared for redistribution — staging for internal training use is a coordinator/legal call per source.

## 5. What was NOT done / limits

- **Hugging Face and GitHub tracks did not deliver** (closed during wrap-up; no findings files). Their absence is a coverage gap, not a negative result. A dedicated HF + GitHub pass is still outstanding.
- No one was contacted and no email was sent. Nothing was downloaded or staged into the repo; no file besides the four in this folder was written; no git commands were run by the investigators.
- The libraries track's KOSH sample-check failed (bare `/entries` endpoint returns HTTP 400; not retried per instructions) and the dictionaries track's live KOSH check was blocked by a timed-out approval — so their contract statements rest on the brief's golds, corrected at M level in §0a/§0c. The scripts track re-verified KOSH live with the correct parameters (`field=trc&query=…&query_type=wildcard`); `field=transliteration` does not work.
- Pair-count estimates are publisher/preface figures or project claims, not measured extractions. TITUS-beyond-28 and Pārsīg counts are claimed/inferred, labelled as such.
- Unverified leftovers for a later pass: Pahlavazh/Pahlavica entry inspection (is the "transliteration" field sign-level spelling?); Mansouri digital availability; ŠKZ transliteration on Sasanika; Paikuli PDF downloadability; `manre` TITUS text size; UD recheck at v2.20; exact Psalter/inscriptional counts; Gignoux lemma count.
- **Detail files:** `findings-dictionaries.md` (MacKenzie, Nyberg, Boyce, Durkin-Meisterernst, Mansouri, Pārsīg, others), `findings-libraries.md` (TITUS, Pārsīg recheck, LINDAT, UD, OpenAMPD, digital libraries), `findings-scripts.md` (Psalter, Inscriptional, Manichaean + the M-gold corrections).
