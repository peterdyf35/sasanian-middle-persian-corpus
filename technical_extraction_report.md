# Technical Extraction Report — Phase 2 (Data Acquisition + Technical Validation)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Phase:** 2
**Access / retrieval date:** 2026-12-01 (UTC times in manifests)
**Report date:** 2026-12-02
**Method:** Five parallel workers (one per priority), pilots first, then scale. Coordinator re-verified every manifest row against disk (file exists + size matches) and spot-checked SHA-256 checksums and one parsed file per source. No model training was begun.

## Summary — measured totals only

| Measure | Value |
|---|---|
| Unique files on disk | **3,024** |
| Manifest rows | 3,025 (one Sasanika path listed twice — see §4) |
| Total size on disk | **268,728,302 bytes (~256.3 MiB)** |
| Sources with downloads | 4 (OpenAMPD, TITUS, MPCD-docs only, Sasanika) |
| Extraction-result records | 628 (`extraction_results.jsonl`) |
| Failed download attempts logged | 51 (`failed_downloads.csv`) |
| Unique SHA-256 values | 3,023 |

## Per-source results

| Source | Available | Tested | Downloaded | Parsed | Files | Size (bytes) | Formats | Success rate |
|---|---|---|---|---|---|---|---|---|
| OpenAMPD | 152 docs | 152 | 152 | 152 | 457 | 9,709,190 | TEI XML, HTML, JSON, XAR | 100% documents |
| TITUS | 28 texts | 28 | 28 | 28 | 2,355 | 54,388,649 | HTML | 100% texts |
| MPCD | 54 texts | 25 probes | 0 texts | 0 | 2 | 2,992,084 | PDF (docs only) | 0% corpus texts |
| Sasanika | 96 entries | 95 | 96 | 96 | 210 | 201,638,379 | HTML, PDF, JPG, PNG | 100% inscriptions; 97% Texts |
| ParsiPy (tool) | — | static only | — | — | 0 | 0 | Python package | live test blocked |

---

## 1. OpenAMPD — raw TEI XML proven retrievable in bulk

**Most important proven fact:** raw TEI XML for **all 152 documents is retrievable, unauthenticated, in bulk** — overturning Phase 1's "XML export 404s". The 404 was an addressing mistake, not a block: `GET /api/document/{id}` treats `{id}` as a relative file path under the data root, so bare `MP0003` 404s but `data/docs/MP0003_Berk003.xml` returns HTTP 200 `application/xml`. Real filenames are exposed by the DTS collection endpoint (`/api/dts/collection?id=documents&page=N`), which Phase 1 had written off as an empty stub — only its bare-ID *document* endpoint is empty; the *collection* endpoint fully works. Root cause confirmed by reading the app's own code in the downloaded `.xar` (`config.xqm`/`document.xql`, read-only).

**Downloaded:** 152 XML + 152 transformed HTML + 152 meta JSON + whole-app `.xar` (457 files). All 152 XML well-formed; `xml:id` matches filename 152/152. Manifest re-verification: 0 checksum mismatches (coordinator spot-checks also passed).

**Most important unproven fact:** facsimile images. 129/152 TEI files carry `@facs` (Berkeley record ids + IIIF suffix), but no tested URL serves an image: IIIF manifest endpoint 500s, e-editiones Cantaloupe 404s, Berkeley digicoll returns empty HTTP 202s. **Zero image files collected.**

**Other findings:**
- Translations are **not all English** — live divs: German 58, English 51, French 16. Phase 1 assumed English throughout.
- Missing layers are content gaps, not access gaps: transliteration 151/152, transcription 129/152, translation 125/152. 20 docs carry transcription only as an XML comment ("transcription not published"), 27 likewise for translation; **MP3258 has no live text at all** (header-only).
- ePUB/PDF/TeX exports are server-side broken (0/15, all HTTP 500: XPTY0004 at `document.xql:357`, FORX0003 regex error in stock `css.xql:41`). A live-browser click would fail identically — the in-browser buttons hit the same endpoints. Local generation from the harvested TEI (ODD is in the `.xar`) is the fallback.
- The `.xar` contains no documents (164 entries: app code, ODDs, registers, taxonomy) — not a bulk-data path, but it documents endpoint behaviour and supplies the ODD + authority registers.
- No rate limiting observed (~550 requests, polite UA, 0.7–1 s delays); `robots.txt` does not exist (404).
- **Licence: CC BY-NC-SA 4.0** — research use OK; NC/SA constrain redistribution and any commercial training.

**Remaining obstacles:** working IIIF/image endpoint (needs a live-browser digicoll session or asking Benkato/Zeini); ePUB/PDF generation (upstream fix or local ODD-based generation); corpus design must handle multilingual translations and transliteration-only docs.

**Files:** `03_OpenAMPD/original/` (457 files), `extraction_report_openampd.md`, `extraction_results_openampd.jsonl` (472 lines), `manifest_fragment.csv`, `failed_downloads_fragment.csv` (15 export 500s), `work/` (rerunnable `bulk_download.sh`, logs, enumeration pages, ID↔filename map).

## 2. TITUS — entire listed MP holdings harvested

**Most important proven fact:** TITUS's entire publicly listed Middle Persian holdings — **all 28 texts, 2,187 chunks, ~52 MB** — are harvestable as static HTML and are now on disk, checksum-verified. The single most consequential correction to Phase 1: the **"Sermon of the Soul" is Parthian/Sogdian, not Middle Persian** (chunk 001 header proves it; Sundermann 1988) — downloaded but flagged `non-mp-excluded`.

**Downloaded:** 28/28 texts in full (2,187 content chunks + 140 nav/word-index files = 2,355 files, 54,388,649 bytes). Sentences/words/ms-lines approx. 5,063 / 976,816 / 20,910 (worker count from HTML text, **not independently re-measured**). All six spec targets confirmed by chunk header (Ayādgār ī Zarērān, Draxt ī Asūrīg, Šahrestānīhā ī Ērān, Xusrav ī Kavādān ud Rēdag-ē, Andarz ī Ādurpād ī Māraspandān, Wizārišn ī Čatrang). No MP text was members-only. 10 transient timeouts, all recovered and SHA-verified.

**Chunk mapping:** each text is a frameset loading sequential `<prefix>NNN.htm` chunks. Ranges were mapped by parsing the JS lookup forms **and** sequential probing to two consecutive 404s — probing proved authoritative, because the forms undercount multi-book texts (mirma 430 parts, form said 5; dadden 93, form said 41; yvrpt 96, form said 72; snstrl/snstrs 23 each, form said 10).

**Language separation:**
- Six Pahlavi-Avestan texts are MP translations (Zand), flagged as such; `vdp` embeds heavy interlinear Avestan; `snstrl`/`snstrs` (transliteration vs transcription) stored separately, never merged.
- **Most important open item:** per-chunk MP-vs-Parthian-vs-Sogdian separation inside the two Manichaean corpora (mirma 430 parts, manre 134 texts) — only 52/430 and 4/134 chunks state a language in their headers; completing that split needs the source editions' language assignments, not more header parsing.
- No Pahlavi script in any fetched chunk; translation layer effectively absent (transcription/transliteration only); plain-text retrieval is members-only; word-index is a dynamic ASP search form, not a static file.
- **Source-data glitch:** `snstr002.htm` and `zwy005.htm` each contain 2 invalid UTF-8 bytes (lone combining-mark bytes); re-fetch byte-identical, so the corruption is in TITUS's own files. Preserved unmodified.

**Licence:** no open licence — scholarly use with citation (editor + last-change date recorded per text), **no commercial use, no republication without permission**. Kept in the separately licensed `05_TITUS/` collection.

**Files:** `05_TITUS/original/` (2,355 files), `titus_inventory.jsonl` (35 records: 28 downloaded + 7 unavailable), `chunk_map.json` (per-chunk mapping for all 2,187 chunks), `extraction_report_titus.md`, `extraction_results_titus.jsonl`, `manifest_fragment.csv`, `failed_downloads_fragment.csv`, `_work/` (scripts, logs, header parses).

## 3. MPCD — corpus data not publicly downloadable

**Most important proven fact:** MPCD corpus data is **not publicly downloadable by any legitimate means found** — the whole domain is bot-walled (every mpcorpus.org path: 418 curl / 403 text fetch, including `/`, `/corpus/`, `/robots.txt`, `/sitemap.xml`, `/dictionary/`, `/manuscripts/`, `/about/`, `/api/`; `/graphql` 403 with a distinct 93-byte body). No TEI, bulk download, public API endpoint, or licence exists publicly. No access control was bypassed.

**What was collected:** 2 documentation PDFs only (Zenodo, md5s match Zenodo's own published values): `MPCD-intro_LexWorkshop2023.pdf` (2,977,997 B, 26 pp., states the stack: Django, GraphQL + REST APIs, Kosh, IIIF, Zotero, React; beta app testing) and `MPCD_DHd2022_paper.pdf` (14,087 B, 2 pp.). **Documentation, not corpus data.**

**The one real open artefact:** UD Middle Persian–MPCD treebank — public repo `UniversalDependencies/UD_Middle_Persian-MPCD` (created 2026-10-24, in UD since v2.18, 15 May 2026), **CC BY-SA 4.0**, README states 40,233 sentences / 47 texts as of 5 Feb 2026, 5,012 sentences fully annotated in 23 texts, contact `contact-mpcd@uni-koeln.de`. **But the public GitHub repo is docs-only** (verified by clone + file listing: exactly 3 files, zero `.conllu` files; clone deleted afterwards).

**Most important unproven fact:** whether the UD v2.18/v2.19 LINDAT bundles actually contain the MPCD CoNLL-U files (hdl.handle.net/11234/1-6149 / 1-6316). If yes, a large openly licensed annotated slice is obtainable with no negotiation; if no, MPCD data requires a direct request to the project.

**Legitimate alternatives (no email sent, no form exists):** email `contact-mpcd@uni-koeln.de` (cc Rezania, Neuefeind, Eide, Colditz) requesting bulk TEI access + licence terms; live-browser check of the corpus UI (untested whether a real browser session opens `/corpus/` and whether text views offer export); eLex 2023 paper full text (claims two APIs but gives no URLs). GitLab handbooks reachability unverified (fetch timed out). Corpus size recorded as **~705,000 tokens** (project pages also say 54 texts / ~687,000 "words" — an inconsistency in the project's own materials).

**Files:** `02_MPCD/original/` (2 PDFs), `access_investigation.md` (30-probe log), `extraction_results_mpcd.jsonl` (25 records), `manifest_fragment.csv`, `failed_downloads_fragment.csv` (12 rows).

## 4. Sasanika — thin text source, not a corpus

**Most important proven fact:** Sasanika is a thin text source, not a corpus — **37/65 inscription pages and 28/30 Texts pages have no text in HTML at all**, and the two most prominent links point at the wrong content. Any downstream use must apply the per-PDF verification notes, not trust link placement.

**Downloaded:** 210 files, 201,638,379 bytes — 97 HTML pages (65 inscriptions + 30 texts + 2 index pages), 27 PDFs (15 inscription + 12 texts), 86 photographs (87 linked; 1 HTTP 404). Success: 100% inscription pages, 97% Texts pages, 113/116 assets (97%) after one retry pass. Robots.txt checked (only `/wp-admin/` disallowed); polite UA, 2 s page / 1 s asset delays.

**Inventory:** 65 inscriptions + 31 Texts entries. Periods classified from page evidence only — **Sasanian 27, Early Islamic 10, Later Middle Persian 2, undated 26** (26 pages carry no dating evidence and were left `undated`, not assumed Sasanian). Categories: Sasanian 27, Objects/pottery 17, Early Islamic 11, Grave 9, Graffiti 6, Later MP 3. Completeness (inscriptions): **full 15, partial 13, stub 37**. Only 28/65 pages carry any MP text in HTML. **No page carries Pahlavi-script Unicode text** — all MP text is Latin transliteration/transcription.

**PDF verification:**
- **NAQSH.pdf mismatch CONFIRMED:** the PDF linked from the ŠKZ page (4 pp., from `naghsh.docx`, 2012) is titled "The Inscription Of Shapur I At Naqsh-E Rustam In Fars" — the Naqš-e Rostam version, not ŠKZ. And ŠKZ's own page is **partial, not full** (Transliteration section empty; Translation stops at §9 with "see PDF") — correcting the Phase 1 note.
- **Second mismatch:** the Kal Jangal PDF is the "Mehr Worship in Lākh Mazār" article (0 mentions of Kal Jangal). The Šahrestānīhā page links 1 matching edition + 4 different/related texts.
- Texts section is mostly empty: 28/30 fetched pages are stubs (13 completely empty, 9 template-labels-only); only Sūr ī Saxwan is full-text and Abar Madan partial. Its real content is 12 linked PDFs (Denkard, Mēnōg ī Xrad, Madayan, Šahrestānīhā editions) — all downloaded; 7 are image-only scans with no text layer.

**Genuine failures (3):** Zand ī Wahman Yasn page (404), one Dura Europos photo (404), both Meshginshahr JSTOR PDFs (JSTOR returns HTML block pages, not PDFs). 11 other first-attempt failures were the worker's own downloader non-ASCII URL bug; all 11 recovered on retry (original failures kept logged).

**Licence:** unstated — **© UC Regents, all rights reserved (free to read only)**. Reuse terms beyond that need direct contact before any republication.

**Files:** `04_Sasanika_Inscriptions/original/` (210 files), `inscriptions_inventory.jsonl` (65 records), `extraction_results_sasanika.jsonl` (96 records), `manifest_fragment.csv` (211 rows — the 17,483,901-byte Denkard PDF is listed twice, same path, two hosts), `failed_downloads_fragment.csv` (14 rows), `extraction_report_sasanika.md`, reproducible scripts (`crawl_sasanika.py`, `crawl_texts.py`, `download_assets.py`, `build_outputs.py`).

## 5. ParsiPy — static evaluation complete; live test blocked

**Most important proven fact:** the shipped v0.1 implements **only about half of what the paper claims** — embeddings, the two best POS models, the LSTM transliteration model, and the SentencePiece tokenizer are paper-only. What ships is a small rule-based toolkit (3,305-root lexicon, HMM POS, dictionary transliteration) with the paper's own error rates already high (transliteration ~30% word error rate).

**Most important unproven fact:** whether any of it actually installs and runs. The shallow clone succeeded, but the runtime flagged the cloned content with an execution-risk check and prohibited running, installing, testing, importing, or loading it. The worker complied — **no `pip install`, no venv, no import, no test run**. Install and all live feature tests are therefore **UNVERIFIED (blocked, not failed)**. The remaining live work is small and fully prepared (test inputs + ready-to-run script in `test_outputs/`); it needs an explicit go-ahead to execute the code (or `pip install parsipy==0.1` from PyPI). Estimated 15–30 min once approved.

**Static findings (paper read in full, ACL 2025.alp-1.17; repo read in full):**
- Paper claims tokenization, lemmatization, POS (3 models), transliteration (rule-based + LSTM), embeddings; demonstrates on the Pārsīg Database (120 docs, 93,518 words). **No evaluation of tokenization or embeddings at all.**
- Tokenization: paper claims SentencePiece unigram (40k vocab); code is plain whitespace `split()` + strip of `* (w) [ ] < >`. No SentencePiece anywhere — the paper claim is false for shipped code.
- Lemmatization: rule-based affix stripping vs 3,305-root lexicon; paper reports 0.894 accuracy on its own database. Shipped lexicon is a subset of the paper's 4,641 lemmas.
- POS tagging: only HMM/Viterbi ships (paper's weakest model, macro-F1 0.745). Logistic regression and random forest (F1 0.82/0.85) are absent — no code, no models, no sklearn dependency.
- Phoneme→transliteration: rule-based only (paper WER 29.8%); LSTM absent. Static bugs found by reading: `oov_transliterate` never flips its `first_letter` flag (medial-char branch dead); chars outside the map (e.g. `q`, `v`) raise `KeyError`.
- Word embeddings: **FAILS — not shipped.** No embedding module, no vectors, no dependency; the paper describes FastText/GloVe/Word2Vec but never evaluates them either.
- Transliteration→Book Pahlavi: only a Windows .exe + font via a Google Drive link in the README; not in the repo, no licence/version info.
- Tests/examples: **FAILS — none exist.** No `tests/` dir; CI runs lint only. `__main__.py` is a stub — no CLI.
- README vs paper disagree on outputs (README tags `uzīd`→N, paper→V; lemma key `"stem"` vs paper's `"lemma"`; transliteration key differences) — the live run will settle which the shipped code produces.
- Bundled data measured + hashed: `roots.json` 63,399 B / 3,305 roots, `stems.csv` 109,156 B / 6,924 rows, `emission.csv` 681,444 B / 7,260 rows, `transition.csv` 2,447 B — all inside the wheel, no separate download needed.
- **Licence confirmed MIT** (LICENSE file + setup.py + PyPI). One dependency (`pandas>=0.24.2`), pure Python, `python_requires>=3.6`, PyPI wheel 129,936 bytes. Host Python 3.12.3 available.

**Files:** `00_Project_Documentation/parsipy_test/parsipy_test_report.md`, `test_outputs/test_inputs.txt` (3 real MP sentences, sourced), `test_outputs/expected_outputs_from_readme.md` (authors' claims, labelled as claims), `test_outputs/run_parsipy_tests.py` (ready-to-run). Nothing written to any dataset manifest — ParsiPy is a tool, not data.

## Top 3 remaining obstacles

1. **MPCD access** — the largest corpus (~705,000 tokens, TEI) is behind bot detection with an unverified corpus UI and no known public API endpoint or licence. Next steps: verify the UD v2.18/v2.19 LINDAT bundles for the CoNLL-U files; email the project for bulk TEI access + licence; live-browser check of the corpus UI. Likely needs direct contact.
2. **No verified bulk/structured download for images or ePUB/PDF anywhere** — OpenAMPD's IIIF image endpoints fail and its ePUB/PDF/TeX exports are server-side broken (local ODD-based generation from harvested TEI is the fallback); TITUS is HTML-only; Sasanika is per-page HTML. Every further artefact needs per-source extraction work and licence clarification (only OpenAMPD has a clear licence, CC BY-NC-SA 4.0; TITUS forbids commercial use; Sasanika/MPCD state none).
3. **ParsiPy live verification blocked + Manichaean language separation open** — the ParsiPy live install/run awaits an explicit go-ahead to execute the code; and inside TITUS's mirma/manre corpora, per-chunk MP-vs-Parthian-vs-Sogdian separation needs the source editions' language assignments (headers alone are insufficient). Pahlavi OCR remains a genuine gap (no dedicated model found in Phase 1).

## Licensing summary

| Source | Licence | Commercial training | Redistribution |
|---|---|---|---|
| OpenAMPD | CC BY-NC-SA 4.0 | No (NC) | Yes, share-alike |
| TITUS | No open licence (TITUS terms) | No | No (no republication without permission) |
| MPCD | Unknown / not verified | Unknown | Unknown |
| Sasanika | None stated (© UC Regents) | No | No (contact project) |
| ParsiPy (tool) | MIT | Yes (tool use) | Yes |

Full per-source licensing: `licensing_manifest.csv`.

## Deliverables produced in this phase

- `01_Source_Inventory/source_inventory_v2.csv` — 21 Phase 1 records + Phase 2 status/numbers/notes
- `extraction_results.jsonl` — 628 per-record extraction outcomes (OpenAMPD 472, TITUS 35, MPCD 25, Sasanika 96)
- `downloaded_files_manifest.csv` — 3,025 rows, every row verified on disk (file exists + size matches; spot SHA-256 checks passed)
- `licensing_manifest.csv` — 5 rows (4 sources + ParsiPy tool)
- `technical_extraction_report.md` — this file
- `failed_downloads.csv` — 51 rows (OpenAMPD 15 export 500s, TITUS 10 transient timeouts all recovered, MPCD 12 blocked/unreachable, Sasanika 14 incl. 11 recovered downloader-bug failures)
- `dataset_statistics.json` — measured numbers only (see caveats inside)
- Downloaded files under the doc's layout: `02_MPCD/original/` (2 files), `03_OpenAMPD/original/` (457 files), `04_Sasanika_Inscriptions/original/` (210 files), `05_TITUS/original/` (2,355 files); per-source reports and fragment manifests kept alongside.

## Caveats

- TITUS word count (~976,816) is the worker's approximate count from HTML text, not independently re-measured.
- MPCD available-records uses 54 (CCEH/CERES) while the homepage says ~50 texts; tokens ~705,000 vs ~687,000 words is an inconsistency in the project's own materials.
- Sasanika manifest has 211 rows for 210 files on disk: the 17,483,901-byte Denkard PDF is listed twice (same path, two source hosts). A second duplicate-content pair (two JPGs, 331,024 bytes each) are two distinct files. Totals use on-disk bytes (268,728,302), not row sums.
- TITUS `failed_downloads.csv` rows are transient timeouts, all recovered and SHA-verified; Sasanika rows include 11 recovered downloader-bug failures.
- No model training was begun in Phase 2.
