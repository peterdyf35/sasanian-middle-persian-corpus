# Source Evaluation — Phase 1 (Discovery)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Access date (investigators):** 2026-12-01
**Coordinator spot-checks:** 2026-12-02 ~00:45 +0330 (curl HEAD/GET status per URL; results noted below)
**Method:** Six parallel investigators (one per primary source + additional-source search + ParsiPy/tooling). The ParsiPy/tooling investigator stalled and was closed with no result; repo-level ParsiPy facts in this inventory come from the additional-sources investigator plus the coordinator's spot-check. No bulk downloads were made in Phase 1; only small probe fetches (one OpenAMPD document page, one Sasanika PDF, one MPCD project deck).

**Verdict scale:** Tier 1 = primary academic source; Tier 2 = established scholarly source; Tier 3 = secondary digital collection; Tier 4 = unverified (kept only in `tier4_discovery_notes.md`, never in the verified inventory).

---

## Tier 1 — Primary academic sources (5)

### 1. MPCD — Zoroastrian Middle Persian Digital Corpus and Dictionary — Tier 1
- **Verdict:** The single most important corpus for the project — and the hardest to actually harvest. Live (homepage readable via text fetch; CCEH project page HTTP 200), but curl is bot-walled (HTTP 418 "Bot Detection"; 500 with a Chrome UA — confirmed by coordinator spot-check) and the corpus UI itself could not be opened (fetch of `/corpus/` returned 403).
- **Collectable (claimed, not yet proven):** ~50–54 texts / ~687,000–705,000 tokens, TEI-encoded with morphological/syntactic annotation, transliteration + transcription, ~7,000-lemma dictionary, IIIF manuscript images, GraphQL/REST APIs.
- **Blocked/unclear:** No bulk download, no public Git repo, no TEI file observed, no public API endpoint URL found, no license statement anywhere. Manuscripts section reported incomplete; app still beta.
- **Phase 2 must:** Open the Corpus UI in a live browser; list available texts; check each text view for TEI/XML/JSON export; hunt for API docs/endpoints; contact the project (Rezania, Eide) about bulk TEI access and license. This is the likely path to machine-readable data — and the biggest single dependency of the whole project.

### 2. OpenAMPD — Open Archive of Middle Persian Documents — Tier 1
- **Verdict:** The most immediately harvestable primary source. Live (landing page HTTP 200, confirmed by coordinator), actively maintained (content last modified 2026-08-20), openly licensed.
- **Collectable:** 152 documents (site-stated, confirmed twice via pagination metadata), each with transcription + transliteration + English translation. Probe-confirmed: `MP0003` fetched as TEI-transformed HTML (5,322 bytes, saved at `~/workspace/openampd_MP0003_probe.html`), all three layers present. Browse API serves 10 docs/page; full OpenAPI/Swagger spec live.
- **Blocked/unclear:** Raw TEI XML export 404s via the API (`/api/document/MP0003` → `errors:NOT_FOUND_404`); ePUB export 500s; DTS API is an empty stub; direct eXist REST access 403; facsimile images/IIIF unverified; no Git data repo (org has only a `.github` profile repo); no bulk download (only a whole-app `.xar`, unprobed).
- **Phase 2 must:** Resolve the raw-XML path with a live-browser click on a document's XML download button; probe PDF/TeX endpoints and the `.xar` download (check auth/size first); verify one IIIF image URL; enumerate all 152 IDs via the paged browse API; read the JS-rendered About page in a live browser. **License: CC BY-NC-SA 4.0** — usable for research, but NC/SA constrains redistribution and any commercial training use.

### 3. Sasanika — Late Antique Near East Project (Inscriptions) — Tier 1 (with qualifications)
- **Verdict:** Live (HTTP 200, confirmed by coordinator), university-hosted, scholarly — but an edition website, not a structured corpus. The epigraphic backbone of the project.
- **Collectable:** ~110 named inscription entries (investigator count), 65 with dedicated pages; 11 royal rock relief inscriptions incl. ŠKZ, ŠVŠ, Paikuli; Kartir inscriptions; grave inscriptions; Christian MP inscriptions; ostraca; objects. ŠKZ page carries full MP transliteration + English translation in HTML. Some PDFs and photographs.
- **Blocked/unclear:** Per-page depth uneven (ŠKZ full edition vs. Paikuli stub: metadata + bibliography + photos, no text in HTML). No license stated (© 2026 UC Regents — treat as all-rights-reserved, free to read only). No bulk/API access — harvesting means scraping ~65 WordPress pages one by one. One confirmed PDF mismatch: `NAQSH.pdf` linked from the ŠKZ page appears to contain the Naqš-e Rostam text.
- **Phase 2 must:** Crawl the 65 linked pages and classify each as full-text / partial / stub-only; verify each linked PDF's actual contents against its parent page (starting with NAQSH.pdf); inspect the sibling "Middle Persian Texts" section the same way; contact the project to clarify reuse terms.

### 4. TITUS — Thesaurus Indogermanischer Text- und Sprachmaterialien (Middle Persian) — Tier 1
- **Verdict:** Live (HTTP 200, `Last-Modified: 23 Nov 2026`, confirmed by coordinator), the most text-rich immediately accessible source. The literary/religious backbone.
- **Collectable:** 28 HTML text links in the Middle Persian section (investigator count), including all six spec targets (Ayādgār ī Zarērān, Draxt ī Asūrīg, Šahrestānīhā ī Ērān, Xusrav ī Kavādān ud Rēdag-ē, Andarz ī Ādurpād ī Māraspandān, Wizārišn ī Čatrang) plus Denkard books 4–7, Bundahišn, Mēnōg-i xrad, Ardā-virāf-nāmag, Pahlavi Yasna/Visperad/Vidēvdād, Šāyast-nē-šāyast, Manichaean MP texts (3 editions). Probe-confirmed: Ayādgār ī Zarērān chunk `jamas001.htm` (243,892 bytes, 119 sentences, opening "pad nām ī dādār ohrmazd…").
- **Blocked/unclear:** HTML transcription only — no .txt/.xml/TEI/PDF, no API, no bulk download. Frameset + JS navigation: content lives in numbered chunks with no per-text URLs on the index, so chunk-to-text mapping must be built. Translation layer unverified (fetched chunk shows transcription only). No Pahlavi script in the fetched chunk. Some texts may be members-only (unverified for MP). Terms: free for scholarly use with citation, **no commercial usage, no republication without permission** — no open licence.
- **Phase 2 must:** Read the TITUS text retrieval engine documentation; map `jamasNNN.htm` chunk ranges to texts via chunk headers only (HEAD + first lines, no bulk fetch); test in a live browser whether a translation view and the word-index work; confirm members-only status for MP texts; record exact citation strings (editor + last-change date) per text.

### 5. Pārsīg Database — Tier 1 (with a live-access caveat)
- **Verdict:** A genuine dedicated annotated MP corpus, corroborated by a peer-reviewed article (DOI 10.22034/AIS.2023.406877.1015, CC-BY) — but live access was flaky during this check: the investigator's homepage fetch timed out once; the coordinator's spot-check on 2026-12-02 returned HTTP 200, so the site is up. Treat as Tier 1 with a re-verification flag, not as a dead source.
- **Collectable:** Annotated corpus (Zoroastrian, Zand, Sasanian/post-Sasanian private inscriptions, plus 59 Manichaean texts from Boyce's Reader); six annotation layers per word (transliteration, transcription + Persian translation, syntactic category, lemma, huzwāreš flag, references); text and word search. Launched Dec 2020 with ~40,000 words.
- **Blocked/unclear:** No confirmed API or data export; no current total word count published; "free for all researchers, provided the source is cited" — no formal open licence.
- **Phase 2 must:** Re-verify live access; probe for any export/API; determine whether the six annotation layers are extractable per word.

---

## Tier 2 — Established scholarly sources (8)

### 6. Digital Turfan Archive (DTA) — Tier 2
- **Verdict:** Live (HTTP 200, confirmed by coordinator). The image backbone for the Manichaean sub-corpus: ~40,000 fragments / 69,890 images (stated); group M (MP/Parthian, Manichaean script) ca. 3,500 fragments / 3,606 images; Ps (MP, Pahlavi script) only 12 fragments / 22 images.
- **Collectable:** JPEG images (2700 dpi masters, compressed web versions) + HTML catalogue metadata.
- **Blocked/unclear:** Images + metadata only — no transcriptions/translations in the DTA itself (those live in MIRTEXT/TITUS/IDP). No open licence; publication/reproduction requires notifying BBAW, no redistribution without permission.
- **Phase 2 must:** Map signature groups to the MP holdings precisely; check image download mechanics and per-image rights.

### 7. MIRTEXT — Tier 2
- **Verdict:** Live (HTTP 200, confirmed by coordinator). The published Turfan MP/Parthian text material with translation, linked to DTA images; basis of the *Dictionary of Manichaean Middle Persian and Parthian* (Brepols 2004).
- **Collectable:** Selected Iranian texts with translation (Unicode-encoded), glossary, concordances. A linked file for the published MP/Parthian material is mentioned on the page.
- **Blocked/unclear:** Descriptive/index pages verified, not a public queryable database endpoint — the database may be internal to BBAW. No licence stated. No token count.
- **Phase 2 must:** Determine whether the underlying database file is obtainable from BBAW; probe the linked file.

### 8. Database of Manichaean Texts (eDbMT 2026.1) — Tier 2
- **Verdict:** Live (HTTP 200, confirmed by coordinator). A fragment-by-fragment index (PDF, 1,395 lines fetched) linking to full PDF editions (*The Art of the Manichaean Scribe* I–VII, *Anthologia Manichaica Orientalia* I, II, IV).
- **Collectable:** Hundreds of fragment entries in transcription/translation (PDF).
- **Blocked/unclear:** An index + PDF editions, not a searchable corpus database; no bulk machine-readable text confirmed; no licence stated.
- **Phase 2 must:** Harvest the linked PDFs and assess whether their text is extractable (embedded text vs. scans).

### 9. Invisible East Digital Corpus (IEDC) — Tier 2
- **Verdict:** Live at `invisible-east.org` (HTTP 200, confirmed by coordinator). Documentary MP (7th–8th c.) with transcription, translation, transliteration per record — a genuine complement to OpenAMPD's documentary holdings. Note the old host `invisibleeast.web.ox.ac.uk` now returns "Website disabled" (Oxford migrating Mosaic→Fresco).
- **Collectable:** 30+ MP records visible in the fetched filter view (Berk. 5–255 etc.); companion inventory page with bibliographical references.
- **Blocked/unclear:** Total MP record count not stated; many records metadata-only ("Type: Unknown"); licence not stated on the fetched page (a secondary source describes IEDC content as CC BY — unconfirmed); underlying data format not stated.
- **Phase 2 must:** Paginate the MP collection filter to get the exact record count; check licence and export options.

### 10. International Dunhuang Programme (IDP) — Tier 2
- **Verdict:** Live per investigator (language filter "Middle Persian" returns hits, e.g. Or.8212/1872(f), Or.12452A(3)); coordinator spot-check curl returned 403 (bot protection), so live access needs a browser or the search API in Phase 2.
- **Collectable:** Catalogue + digitised images of Silk Road manuscripts/artefacts; 50,000+ items overall; MP Manichaean fragments.
- **Blocked/unclear:** MP-specific count not stated (obtainable via the filterable search); transcriptions/translations sparse for MP items; per-item terms vary.
- **Phase 2 must:** Run the language-filtered collection search to get an exact MP item count; confirm image access.

### 11. Avestan Digital Archive (ADA) — Tier 2 (adjacent)
- **Verdict:** Live (HTTP 200, confirmed by coordinator). Avestan-first archive; Pahlavi appears as Zand/translation layers (Pahlavi Yasna, Vidēvdād, Visperad, Nērangestān manuscripts), not as a standalone MP corpus.
- **Collectable:** Manuscript images + PDF editions (ADA Series); ~150 manuscripts digitised as of 2013, ~80 online (per Cantera 2013 — current totals not verified).
- **Blocked/unclear:** Licence not stated; overlaps MPCD's manuscript base.
- **Phase 2 must:** Identify which ADA manuscripts carry substantial Pahlavi (Zand) text and whether their images/texts are downloadable.

### 12. Pahlavazh (پهلواژ) — Tier 2
- **Verdict:** Live (HTTP 200, confirmed by coordinator). First online MP dictionary, from nine MP texts: transliteration, Persian meanings, text references.
- **Collectable:** Dictionary entries (entry count not stated).
- **Blocked/unclear:** Small source base (9 texts), no expansion mechanism, Persian-only interface, no export confirmed, licence not stated.
- **Phase 2 must:** Count entries; probe for any export; assess whether its nine source texts overlap TITUS/MPCD.

### 13. Corpus Inscriptionum Iranicarum (CII) — Tier 2 (print corpus; no digital text)
- **Verdict:** The authoritative print corpus of Iranian inscriptions (Part III = Pahlavi). Verified via search results; coordinator spot-check curl to the British Academy page returned 403 (bot protection).
- **Collectable:** Nothing machine-readable. Bibliographic baseline for the epigraphic sub-corpus; publications list PDF.
- **Blocked/unclear:** Commercial print publications (priced £20–75 per portfolio). A SOAS project ("Beyond Discovery") promises a future online electronic dataset — not yet delivered.
- **Phase 2 must:** Use CII as the edition baseline for Sasanika/UCLA epigraphy; monitor the "Beyond Discovery" dataset.

---

## Tier 3 — Secondary digital collections (8)

### 14. avesta.org — Pahlavi Texts — Tier 3
- **Verdict:** English translations of ~28 Pahlavi works (HTML), mostly West's *Sacred Books of the East* (public domain); CC BY 4.0 stated on the Bundahishn page. Useful for the parallel-texts collection (MP→English), not for original text.
- **Blocked/unclear:** Translations only — no Pahlavi original, no transliteration/transcription for most items; 19th-century translations; personal site. Coordinator spot-check: curl connection failed (000) on 2026-12-02 — investigator reported live via fetch; **re-verify in Phase 2**.
- **Phase 2 must:** Re-verify live access; confirm which titles have usable HTML text.

### 15. Internet Archive — Pahlavi editions — Tier 3
- **Verdict:** Live (HTTP 200, confirmed by coordinator). Scanned public-domain Pahlavi editions (Dinkard, Bundahishn facsimile, Jamasp-Asana's *Pahlavi Texts*, Jamaspi) — public domain (pre-1929).
- **Collectable:** Page images + raw OCR (DjVu text).
- **Blocked/unclear:** Scans + noisy OCR only; no structured text, no consistent metadata; OCR quality on Pahlavi script is poor. Useful as page images for OCR experiments, not as clean corpus text.
- **Phase 2 must:** Enumerate the Pahlavi volumes (scattered, no dedicated collection page); assess OCR quality on a sample.

### 16. ParsiPy — NLP Toolkit for Parsig — Tier 3 (tool, not corpus)
- **Verdict:** Repo live (HTTP 200, confirmed by coordinator); paper URL live (HTTP 200, contents not reviewed). Python toolkit (MIT, v0.1, 26 stars, 16 commits, created 2025-01-09): tokenization, lemmatization, POS tagging, phoneme-to-transliteration, transliteration-to-Book-Pahlavi.
- **⚠️ UNVERIFIED — deep capability evaluation:** The dedicated ParsiPy/tooling investigator stalled and was closed with no result. Nothing in this inventory claims ParsiPy's features actually work well for Middle Persian, that it installs cleanly, or that its models/data are available. Repo-level facts only.
- **Phase 2 must:** Read the ACL paper (2025.alp-1.17); clone the repo; run it on a TITUS/MPCD sample; test tokenization/lemmatization/POS quality against known text; check model/data availability and input formats. Do not assume features work equally well for every historical script.

### 17. PahGen — English→Pahlavi parallel dataset — Tier 3
- **Verdict:** 200 expert-validated + 360 generated sentence pairs (560 total), CC BY 4.0 per Lanfrica. Tiny and mostly synthetic (360/560).
- **Blocked/unclear:** **Dataset availability unverified** — no public download link or code repository found.
- **Phase 2 must:** Contact authors or check ACL Anthology supplementary material for the actual data.

### 18. UCLA Sasanian Epigraphic Collection — Tier 3 (physical; no public digital corpus)
- **Verdict:** Described as "the only complete holding of Sasanian royal and private inscriptions" (silicone imprints + digitized in-situ photographs), feeding a new critical edition (M. Rahim Shayegan). No public online corpus/database found.
- **Collectable:** Nothing ingestible yet — a contact/collaboration lead.
- **Phase 2 must:** Contact the Pourdavoud Center about access to the digitized photographs and the edition's timeline.

### 19. Bibliographia Iranica — Tier 3 (discovery layer, not a corpus)
- **Verdict:** Live (HTTP 200, confirmed by coordinator). Bibliographic blog with tagged MP coverage — useful for staying current, no texts or data.
- **Phase 2 must:** Monitor for new MP publications/editions.

### 20. Wiktionary — Middle Persian entries — Tier 3
- **Verdict:** Live (HTTP 200, confirmed by coordinator). Community-curated MP lexical entries, MacKenzie-based transliteration system, three Pahlavi scripts with Unicode characters. CC BY-SA. Extractable via dumps/API.
- **Blocked/unclear:** Community-edited, uneven coverage, no corpus texts; entry count not verified.
- **Phase 2 must:** Count MP entries via dump/API; assess coverage vs. MacKenzie's *Concise Pahlavi Dictionary*.

### 21. Princeton — Middle Persian/Parthian/Pahlavi Texts and Resources — Tier 3
- **Verdict:** A curated link hub, not a corpus. Verified via search results; coordinator spot-check curl returned 403 (bot protection).
- **Phase 2 must:** Link-check every outbound link; keep only live, citable targets.

---

## Negative results (verified absences — also findings)

- **Hugging Face:** No usable Middle Persian dataset found. `Sanyarr/Pahlavi` and `mahyargbn/pahlavi` are empty placeholders (`.gitattributes` + 31-byte README, 1 commit each). Other hits were false positives (Pahlavi *dynasty* QA data, etc.).
- **Zenodo:** No dedicated Middle Persian corpus/dataset found; hits were incidental (a Manichaean Harmony essay, a 19th-c. Yasna article, etymology papers). (The MPCD intro deck, Zenodo 7853680, is project documentation, not corpus data.)
- **CLARIN:** No Middle Persian/Pahlavi resource found in CLARIN search.
- **Pahlavi OCR:** No dedicated Pahlavi OCR model or tool found (search returned only unrelated Khmer/Persian-Nastaliq OCR work). Genuine gap — if manuscript images (DTA/ADA/IA) are to be used, transcription will be manual or a new-model effort.
- **French/German searches:** Returned only MPCD/TITUS/KAKEN/IA hits; no additional French- or German-language MP corpus found.

---

## Summary counts (verified only)

| Tier | Count | Sources |
|---|---|---|
| Tier 1 | 5 | MPCD, OpenAMPD, Sasanika, TITUS, Pārsīg Database |
| Tier 2 | 8 | DTA, MIRTEXT, eDbMT, IEDC, IDP, ADA, Pahlavazh, CII |
| Tier 3 | 8 | avesta.org, Internet Archive, ParsiPy, PahGen, UCLA Epigraphic, Bibliographia Iranica, Wiktionary, Princeton |
| **Total verified** | **21** | |
| Tier 4 (separate note) | 10 leads | See `tier4_discovery_notes.md` |

**Verified Tier 1–2 sources: 13.**
