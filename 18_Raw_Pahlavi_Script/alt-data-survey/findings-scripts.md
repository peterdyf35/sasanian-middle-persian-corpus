# Findings — other Pahlavi scripts (Psalter, Inscriptional, Manichaean)

- **Track:** other Pahlavi scripts — Psalter, Inscriptional, Manichaean
- **Date:** 2026-12-03
- **Investigator:** subagent (read-only web + local files; no contact, no email, no git commands, nothing downloaded or staged)
- **Shared goal:** (transliteration → attested Book Pahlavi spelling) pairs, or sources from which such pairs can be derived with documented provenance, to grow data beyond the current 956 KOSH pairs (seq2seq v5 hybrid 61.1% on a 144-word lemma-disjoint test; KOSH M-spellings exhausted).

## 0. Bottom line up front

| Source | Verdict | Why, in one line |
|---|---|---|
| Pahlavi Psalter (BBAW PDF, Durkin-Meisterernst 2012) | **evaluation-only** | Real transliteration↔Psalter-spelling pairs exist (~600 lemmata), but the contract differs systematically from KOSH M gold (logograms where M is phonetic; `r→l`; missing matres). Training on it would teach the wrong target. |
| Inscriptional Pahlavi (Sasanika / Back 1978 / Gignoux 1972 / Paikuli) | **evaluation-only** | Real transliteration exists, but inscriptions write function words as logograms (`PWN`, `MNW`, `MLKAn`) and `ud` as bare `W`, against phonetic M gold; archaic morphology and extra letter distinctions on top. |
| Manichaean Middle Persian (MIRTEXT + TITUS mirma, Durkin-Meisterernst 2004) | **usable-with-caveats** — the only one of the three that is close to the M contract | Manichaean transliteration strings match KOSH M gold on the sample-checked words (`ʾwd`, `dʾd`, `ʾʾz`, `xwdʾy`, `ʾʾzʾd`), because both are phonetic, distinction-preserving spellings with almost no huzwāreš. But it is **not** Book Pahlavi spelling: it cannot teach Book logograms, Book mergers, or Book matres habits, and its alphabet is a superset (extra `ṯ`, `ẖ`, `ʿ`, dotted letters). Usable as *auxiliary* training data for the phonetic side of the mapping and as an extra evaluation set — not as gold. |
| Pārsīg Database (IHCS) — adjacent, not this track's core | **unverifiable** (in this track) | Paper (2023) says it gives Pahlavi spelling + transliteration per word, incl. an inscriptions section and a Manichaean section "to be uploaded soon". Live site not fetched here; do not count it until another track verifies it live. |
| Boyce, *Reader* (1975) / *Word-list* (1977) | **unverifiable as data** | Print-only; no machine-readable text found. The *Word-list* is HathiTrust "limited (search only)". Useful as a bibliography pointer only. |
| Durkin-Meisterernst, *Dictionary of Manichaean MP and Parthian* (2004, Brepols) | **unverifiable as data** | Print-only, 428 pp.; no downloadable text found. Its underlying text file *is* MIRTEXT (below), which is the usable artefact. |

**Headline:** none of the three scripts yields Book Pahlavi gold. The Psalter and the inscriptions are evaluation-only; Manichaean is the closest thing to a compatible auxiliary source, and even it must be labelled by script, never mixed silently into the Book gold.

## 1. Two corrections to the brief — read this first

These change how every compatibility check below must be read.

### 1a. The brief's sample gold `kār → kʾl` does NOT match the dataset

Live KOSH check (2026-12-03, API working — see §1c) and the local clean file agree against the brief:

- `kosh-pairs-clean.jsonl`: `{"trc": "kār", "m": "kʾr", ... "split": "train"}` — gold is **`kʾr`**, not `kʾl`.
- Live KOSH entry for `kār` (id `9a8a93c6…`): xml M-segment `Mkʾr`; JSON `trl` field `["kʾl"]`.

So the brief's `kʾl` is the JSON **`trl`** value, not the **M** gold the dataset actually uses. The other two brief samples check out: `ud → ʾwd` (M `Mʾwd`, id `8b2ad0ed…`) and `dād → dʾd` (M `Mdʾd`, id `ffa011e6…`). Coordinator: please correct the brief — `kār → kʾr` (M) / `kʾl` (trl).

### 1b. What "M gold" actually is — and why it matters for this track

Per `18_Raw_Pahlavi_Script/ml-spelling/build_dataset.py` (read, not run):

> Gold = the `<trcEvid><lang>M</lang><mentioned>` spelling (the manuscript spelling), NOT the JSON `trl` field, which uses a different convention (tooth read as `t`, waw as `l`, trailing stress mark).

Consequences, all verified against live KOSH entries on 2026-12-03:

- `dād`: M = `dʾd`, but `trl` = `dʾtˈ` (tooth-as-`t`).
- `āzād`: M = `ʾʾzʾd`, but `trl` = `ʾcʾtˈ`. (Note: `āzād` has a live KOSH entry, id `8a25cd9a…`, but **no row** in `kosh-pairs-clean.jsonl` — it was dropped somewhere in cleaning; reason not established here.)
- `kār`: M = `kʾr`, but `trl` = `kʾl` (waw-as-`l`).

So M gold is a **distinction-preserving transliteration-level spelling**: it keeps `r` distinct from `l/w`, `z` distinct from `č/c`, `d` distinct from `t`. Book Pahlavi *print* merges exactly those (e.g. the page-35 finding: print writes `r` with lamed; `kār` in print is `kʾl`). The converter then maps M strings onto Book *signs* (`r` → lamed sign, etc.). Compatibility of any other script must therefore be judged **at the M-string level** (does its transliteration string equal the M string?), not at the glyph level — and a source that matches M strings is *not* thereby Book print spelling. This is the single most important framing for the three verdicts below. (Scale of the distinction in the gold itself: in `kosh-pairs-clean.jsonl`, 899 rows, 112 M-spellings contain `z` and 52 contain `c/č` — e.g. `arzān → ʾrzʾn`, `āz → ʾʾz`, `āzardan → ʾʾzyrdn`.)

### 1c. KOSH API — verified working, with the correct parameters

The bare endpoint `https://kosh.uni-koeln.de/mpcd/cpd/restful/entries` returns HTTP 400 (`{"error": "Missing or invalid parameter: 'field'"}` / `'query'`). The working form, taken from the local repo (`TRANSLITERATOR_FINDINGS.md` / `build_dataset.py`) and re-verified live in this track, is:

`https://kosh.uni-koeln.de/mpcd/cpd/restful/entries?field=trc&query=<word>&query_type=wildcard&size=10`

All KOSH sample checks in this file used that form on 2026-12-03. (`field=transliteration` does **not** work; `field=trc` does.)

---

## 2. Pahlavi Psalter — evaluation-only

### 2a. What actually exists

**Candidate 1 — BBAW Turfan PDF (the digital edition). FETCHED AND READ.**
- URL: `https://turfan.bbaw.de/bilder/texte/psaltermpsyrgrengversesglossarysept2012.pdf`
- Title: *The Pahlavi Psalter arranged according to units of the text; glossary and index* — version for the Fourth Summer School on Pahlavi Papyrology, Berlin-Brandenburg Academy (Turfanforschung), 27 Sept 2012; corrections to `durkin-meisterernst@bbaw.de`.
- Content verified by reading: running text (Psalms 94–136, fragmentary; 12 pages, 11×9.6 cm, Bulayïq/Turpan, 6th–7th c.) in **transliteration** (e.g. Ps 95.2 `PWN slw(t)[y … *stʾdmy`, Ps 96.1 `stʾdyˏt … šwbhʾ ZY nwkyʺ`), followed by the Syriac interlinear, Greek (Septuagint), and King James English — then a **glossary of transcribed lemmata with reference to Andreas–Barr 1933** (PDF pp. 28–38, lines ~2493–3862 of the fetched text).
- The glossary is exactly the pair source this survey wants in form: **transcription (lemma) → Psalter spelling (transliteration string) + AB33 page reference**, e.g. `hamag … AB33, 130: hmky`, `dōst … AB33, 125-6 sub dwsty`, `ud … AB33, 122: ʾP and 126: W`, `xwadāy … AB33, 138-9: MRWHY`.
- **No Unicode Psalter-script forms in the PDF** — the "spelling" layer is the transliteration string (Latin letters with `ʾ`, `ʿ`, `š`, `č`, `°` for damaged/uncertain letters, `*` for reconstructions, brackets for conjectures). That is still a usable string-level pairing, but anyone claiming "Unicode Psalter text" for this file would be wrong.
- **Pair-count estimate (not an exact tally):** glossary spans ~1,370 fetched lines at roughly 2 lines per entry → **~500–700 lemmata**. The running text is 12 fragmentary pages (Ps 94.18–136.3, non-contiguous); token count was not tallied in this track. The brief's "~2,173 words" figure for Psalter+Inscriptional Unicode was **not** re-derived here — do not cite it as my count.
- **Licence:** none stated in the PDF; it is a BBAW working document ("corrections welcome"). Treat as scholarly-use, not openly licensed; the underlying edition (Andreas–Barr 1933) is old enough to be public domain in most jurisdictions, but that was not verified — coordinator to confirm before any staging.
- **Provenance fields present:** psalm + verse, folio/recto-verso + line (`Fol.1/R/1–14`), AB33 page per glossary entry, Syriac/Greek parallels, editorial marks (`[]` lost, `()` damaged-but-legible, `*` conjectured). No confidence score per word; uncertainty is carried in the brackets/asterisks.
- **Second Psalter source — Herat Cross:** the only other Psalter-script witness is inscriptions on a bronze processional cross from Herat (Wikipedia / Encyclopaedia Iranica). A handful of words, some undeciphered; no digital edition found. Not a data source; mentioned only so it is not "discovered" again later.

**Candidate 2 — Andreas–Barr 1933 (the edition itself). NOT fetched as a file.**
- Andreas & Barr, "Bruchstücke einer Pehlevi-Übersetzung der Psalmen", *Sitzungsberichte der Preussischen Akademie der Wissenschaften* 1933, pp. 91–152 (with 11 plates). Per Gignoux (Encyclopaedia Iranica, via CAIS): Andreas's transliteration checked against photographs, Syriac interlinear, German translation, glossary pp. 117–150 "contains all the words and all their forms". Print-only; no machine-readable copy located in this track. The BBAW PDF above *is* its usable digital successor — use that, not a re-scan of 1933.

**Candidate 3 — TITUS Psalter text. NOT located.**
- No Psalter text was found in the local TITUS inventory lines inspected, and no TITUS Psalter URL surfaced in search. The repo's 28 TITUS texts have no spelling layer (per brief). Do not assume TITUS has the Psalter; the BBAW PDF is the source.

### 2b. Spelling-contract compatibility — sample checks (Psalter form vs KOSH M gold)

M golds below are from `kosh-pairs-clean.jsonl` (899 rows) except where noted as live-API-only. Psalter forms are from the BBAW glossary as fetched.

| Word (transcription) | Psalter spelling (BBAW glossary) | KOSH M gold | Match? | Note |
|---|---|---|---|---|
| `ud` 'and' | `ʾP` and `W` | `ʾwd` | **No** | Psalter writes `ud` as the logogram `ʾP` or bare `W`; M writes it phonetically `ʾwd`. A model trained on Psalter would learn `ud → W`. |
| `šāh` 'king' | `MLKʾ` | `šʾh` | **No** | Logogram vs phonetic. (Twist: Book *print* also writes `MLKʾ` — so Psalter agrees with print where M disagrees. That is a known M-vs-print gap, not something Psalter can resolve.) |
| `xwadāy` 'lord' | `MRWHY` | `xwdʾy` | **No** | Logogram vs phonetic. |
| `gyān` 'soul' | `HYʾ` | `gyʾn` | **No** | Logogram vs phonetic. |
| `āb` 'water' | `MYʾ` | `ʾb` | **No** | Logogram vs phonetic. |
| `andar` 'in' | `BYN` | `ʾndr` | **No** | Logogram vs phonetic. |
| `az` 'from' | `MN` | `ʾc` | **No** | Logogram vs phonetic. |
| `abāg` 'with' | `LWTH` | `ʾbʾg` | **No** | Logogram vs phonetic. |
| `pad` 'to/in' | `PWN` | `pd` | **No** | Logogram vs phonetic. |
| `ēn` 'this' | `ZNH` | `yn` | **No** | Logogram vs phonetic. |
| `ān` 'that' | `ZK` | `hʾn` | **No** | Logogram vs phonetic. |
| `šab` 'night' | `LYLYʾ` | `šb` | **No** | Logogram vs phonetic. |
| `hamāg` 'all' | `hmky` | `hʾmʾg` | **No** | Two differences at once: Psalter drops both aleph matres (`hmky` vs `hʾmʾg`) and ends `-ky` where M ends `-g`. |
| `zamīg` 'earth' | `zmyk` | `zmyg` | **No** | Final consonant differs: Psalter `-k`, M `-g`. |
| `rōšn` 'light' | `lwšny` | `rwšn` | **No** | Psalter writes `l-` where M writes `r-` (Psalter `l` for etymological `r` — the same merger direction as Book lamed, but M gold keeps `r`). |
| `dōst` 'friend' | `dwsty` | — (not in KOSH clean) | Unchecked | No M gold to compare; do not use as a check. |

That is **0 matches out of 15 checked** — and the failures are not noise, they are systematic: (1) Psalter uses Aramaic logograms for the commonest words where M gold is phonetic; (2) Psalter drops matres (`hmky` vs `hʾmʾg`); (3) Psalter merges `r→l` and writes `-k` for M `-g`. Note also the Psalter is a *translation* of the Syriac Psalter with heavy Syriac loanwords (`šwbhʾ`, `tybwtʾ`, `pwlknʾ`, `hkymʾ`) and Christian vocabulary with no Book-Pahlavi counterpart — those lemmata would be pure noise for Book training.

### 2c. Verdict — Psalter

**Evaluation-only.** The pairs are real and well-provenanced, and the glossary format (transcription → spelling + AB33 page) is exactly what a dataset builder wants — but the target string it teaches contradicts M gold on the most frequent words in the language. Training on it would *lower* Book accuracy (it would teach `šāh → MLKʾ`, `ud → W`, `hamāg → hmky`). As an evaluation set it is usable only with a **separate Psalter contract**: score the model against Psalter spellings as Psalter spellings, never mix them into the Book gold, and expect low scores driven by the logogram/matres differences above — which measures script difference, not model quality. Any future use must also handle the `*`/`[]`/`()` editorial marks (reconstructed/lost letters) by excluding or flagging those tokens. **Estimated yield if ever used as evaluation: ~500–700 lemma pairs, ~2,000 running-text tokens (estimate, not tallied).**

---

## 3. Inscriptional Pahlavi — evaluation-only

### 3a. What actually exists

**Candidate 1 — Sasanika (UCI, Late Antique Near East Project). FETCHED (pages + local inventory).**
- URLs: e.g. `https://sites.uci.edu/sasanika/sapur-is-inscription-kaba-ye-zartost-skz/` (ŠKZ), `…/sapur-is-inscription-hajjiabad-sh/` (ŠH), `…/paikuli-inscription-npi/` (NPi).
- What the pages give, as fetched: **transcription** (phonetic, e.g. ŠKZ §1 `[an maz]desn bay [šābuhr šāhān šāh ērān ud anērān …`), **translation**, bibliography, and (for ŠH at least) a **transliteration** block (`MP (ŠH) Transliteration: tglʾhy ZNE LY mazdysn bgy šhpwhry MLKAn MLKA ʾyrʾn W ʾnyrʾn MNW ctry MN yzdʾn …`). The ŠKZ page as fetched shows transcription + translation and a "see PDF" pointer; whether its transliteration sits on the page or only in the linked PDF was **not established** in this track — do not claim the ŠKZ transliteration was fetched.
- **Licence:** per the local repo inventory (`04_Sasanika_Inscriptions/inscriptions_inventory.jsonl`, read in this track): "© UC Regents, all rights reserved (free to read only)". Free to read, not openly licensed for reuse. The local repo already collected Sasanika (extraction report + inventory + original HTML) — this track adds no new download.
- **Coverage (from the inventory and pages):** the major royal inscriptions (Ardašīr Naqš-e Rostam, Šābuhr I Kaʿba-ye Zardošt / ŠKZ, Hajjiabad / ŠH, Bīšāpūr / ŠVŠ, Paikuli / NPi, Šābuhr II Persepolis, etc.) plus Kartir. Scale markers, all from fetched pages: ŠKZ Middle Persian = **35 lines**; Paikuli Middle Persian = **46 lines** (western wall; Smithsonian/ Herzfeld summary quoted on the Sasanika-adjacent record). Total inscriptional Middle Persian running text is on the order of **a few thousand tokens** — an estimate, not a tally; the exact token count was not counted in this track.
- **Provenance fields present:** inscription siglum (ŠKZ, ŠH, NPi…), king/period, bibliography per inscription (Back 1978, Gignoux 1972, Nyberg 1964, Humbach & Skjærvø 1983, Cereti & Terribili 2014…), transcription + translation. Damage is marked with brackets in the transcription. No per-word confidence.

**Candidate 2 — Back, *Die Sassanidischen Staatsinschriften* (1978). NOT fetched.**
- The standard edition of the royal inscriptions (Tehran/Liège, Bibliothèque Pahlavi). Print-only. Listed in the NYU Ancient World Digital Library catalogue (`dlib.nyu.edu`) — no downloadable text located in this track. This is where a complete, citable transliteration of ŠKZ lives; getting it machine-readable would mean scanning/OCR of print, which is out of scope for this track.

**Candidate 3 — Gignoux, *Glossaire des inscriptions pehlevies et parthes* (1972). NOT fetched.**
- Corpus Inscriptionum Iranicarum, Suppl. Ser. vol. 1, London, 68 pp. (Google Books record verified; full text not located). A glossary of inscriptional lemmata — i.e. the lemma→spelling pairs in print form. Print-only, no digital text found. Lemma count unknown (68 pages total incl. front matter) — do not quote a number.

**Candidate 4 — Paikuli, Humbach & Skjærvø, *The Sassanian Inscription of Paikuli* (1978–1983, 3 vols). NOT verified as downloadable.**
- Sasanika's Paikuli page cites it with a "(PDF)" link; whether that PDF is actually retrievable was **not** verified in this track (link not followed). The 2014 Cereti & Terribili update adds 19 newly identified blocks (11 MP, 8 Parthian). Do not count Paikuli pairs until someone follows that PDF link and confirms it downloads.

**Candidate 5 — Dura-Europos synagogue inscriptions (Wikipedia reproduction). FETCHED as secondary evidence only.**
- Painted inscription no. 42 (Šābuhr I year 15) reproduced with Inscriptional Pahlavi Unicode characters + transliteration, e.g. `BYRḤ prwrtyn QDM`, `ŠNT X III II WYWM lšny`, `ZNH BYTʾ [YʾTWNt] ʾPš ZNH nkʾl`, and the professions ostracon: `nʾnpʾk` 'baker', `kpškly` 'shoemaker', `kštkly` 'plowman', `zyndʾnyk` 'jailer', `dpylpty` 'chief scribe', `šʾpstn` 'harem keeper'. Useful as *examples* of inscriptional spelling habits (final `-y`/`-k` endings, distinct letters); not a dataset (a dozen words, via Wikipedia).

### 3b. Spelling-contract compatibility — sample checks (inscriptional form vs KOSH M gold)

Inscriptional forms from the Sasanika transliterations as fetched (ŠH, ŠPs-I) and the Dura reproduction; M golds from `kosh-pairs-clean.jsonl`.

| Word | Inscriptional spelling | KOSH M gold | Match? | Note |
|---|---|---|---|---|
| `ud` 'and' | `W` (ŠPs: `ʾyrʾn W ʾnyrʾn`; ŠH: `W ʾnyrʾn`) | `ʾwd` | **No** | Bare single waw, not `ʾwd`. The commonest word in the language is spelled differently. |
| `pad` 'to/in' | `PWN` (ŠPs: `PWN ZK yʾwly`, `PWN ZNE lʾsy`) | `pd` | **No** | Logogram vs phonetic. |
| `az` 'from' | `MNW` (ŠPs: `MNW ctry MN yzdʾn`) | `ʾc` | **No** | Logogram vs phonetic. |
| `ān` 'that' | `ZNH`/`ZNE` (ŠPs: `PWN ZNE lʾsy`) | `hʾn` | **No** | Logogram vs phonetic. |
| `šāh` 'king' | `MLKA` / `MLKAn` (ŠH: `šhpwhry MLKAn MLKA`) | `šʾh` | **No** | Logogram (+ archaic `-n` plural/oblique) vs phonetic. |
| `šhpwhry` (Šābuhr) | `šhpwhry` (ŠH) | — (not in KOSH clean) | Unchecked | Archaic `-y` ending; no M gold to compare. Do not use as a check. |
| `mzdysn` (mazdēsn) | `mzdysn` (ŠH, ŠKZ transcription `mazdesn`) | — (not in KOSH clean) | Unchecked | Looks compatible, but no M gold — do not count it. |
| `kār` | (not attested in the samples fetched) | `kʾr` | Unverified | Predicted by the 19-letter inventory (Inscriptional keeps resh distinct from waw, unlike Book's merged sign), but **no attested `kʾr` token was fetched** in this track. Do not claim it. |

Additional systematic differences (from the fetched transliterations, not from single words):
- **19 distinct letters, non-joining** (Unicode U+10B60–U+10B7F, 27 code points, Unicode 5.2, 2009). Inscriptional keeps `d`/`g`/`y`, `w`/`r`/`ʿ`, `h`/`ḥ`, `ṭ` apart — distinctions Book Pahlavi merges into ~13 signs. Any string-level match is therefore partly accidental: the same M string can be written with letters Book cannot distinguish.
- **Archaic morphology:** `MLKAn` (kings, with `-n`), `šhpwhry`, `prwrtyn`, `YʾTWNt` — endings and forms that Book Pahlavi does not use. These are real 3rd-century forms, not Book spellings.
- **Logogram-heavy function words:** `PWN`, `MNW`, `ZNH`, `MLKA`, `YWM`, `ŠNT`, `QDM`, `BYTʾ` dominate the running text; the *content* words are fewer and mostly proper names, titles, and place names (the ŠKZ §2–3 province list: `pʾrs`, `pahlav`, `hūzestān`… — useful as *names*, not as general vocabulary).

### 3c. Verdict — Inscriptional

**Evaluation-only.** Transliteration↔script pairs genuinely exist (Sasanika pages, Back 1978, Gignoux 1972), and the Unicode block makes the script side machine-readable — but the corpus is small (a few thousand tokens, mostly names and titles), 3rd–4th century where the Book corpus is 6th–9th century, and the spelling contract contradicts M gold on the function words that dominate any running text (`ud → W`, `pad → PWN`, `az → MNW`, `ān → ZNH`, `šāh → MLKA`). Training on it would teach logograms and archaisms. As an evaluation set it has one legitimate use: a *script-transfer* probe — does the model recover the right lemma from an inscriptional spelling, ignoring the systematic logogram/archaism differences? That needs a separate inscriptional contract and a lemma-level (not string-level) score. **Estimated yield if ever used as evaluation: low-thousands of tokens, a few hundred distinct lemmata at most (estimate, not tallied); the Gignoux glossaire's lemma count is unknown (print-only).** Before any use, the ŠKZ transliteration and the Paikuli PDF must be confirmed downloadable (both unverified in this track).

---

## 4. Manichaean Middle Persian — usable-with-caveats (auxiliary only)

### 4a. What actually exists

**Candidate 1 — MIRTEXT (BBAW Turfanforschung). FETCHED AND READ — the strongest artefact in this track.**
- Landing page: `https://turfan.bbaw.de/texte-en/mirtext.html` (fetched OK). Data file: `https://turfan.bbaw.de/dta/mirtext/wmirtext.html` (fetched OK, **58,233 lines** as served).
- What it is, per its own header: "Published Manichaean Middle Persian and Parthian texts" — the textual basis of Durkin-Meisterernst's *Dictionary of Manichaean Middle Persian and Parthian* (Brepols 2004). Compiled from digitised published texts (Lieu → MacKenzie → Durkin-Meisterernst, checked against Berlin/St Petersburg originals and facsimiles). Covers all published MP/Parthian texts in Manichaean script in the Berlin Turfan Collection, plus the Salemann collection (St Petersburg), Otani collection, and scattered fragments. **Unpublished texts are NOT included.**
- Format as served: three columns — (1) edition reference, (2) manuscript reference (shelfmark + recto/verso + column + line, e.g. `M3/R/1/`, `M473a+/I/R/1/`), (3) diplomatic text in transliteration (Unicode Latin with `ʾ`, `ʿ`, `š`, `ẖ`, `ṯ`, `°` punctuation, `[]` lost, `()` damaged-but-legible, `*` conjectured, `{}` editorial comments). Example lines actually read: `M3/R/2/ ʿyg trkwmʾn ʾwd kwštyẖ`, `M3/R/12/ ṯw ʾʾyʾn °° ʾwd xwdʾwn ʾbʾc`, `Šbrg(35) M473a+/I/V/12/ dʾd kw (mn) pd ʾšmʾẖ tyswc`.
- **Critical format fact:** the text is transliteration in Latin Unicode, **not** Manichaean-script Unicode (U+10AC0–U+10AFF). The Manichaean *script forms* must be derived from the transliteration by a (nearly 1:1) letter mapping — which is doable precisely because Manichaean transliteration is nearly phonemic, but it is a derivation step, not a fetched fact. Do not describe MIRTEXT as "Manichaean script text".
- **Licence:** none stated on the pages fetched. BBAW academic resource; treat as scholarly-use, not openly licensed. No download button was used and no file was staged — the page was read in the browser only; coordinator decides staging (a plain-HTML scrape would be needed, and the page itself warns it "can be viewed correctly only with Netscape 7.0" — the HTML is legacy and will need cleaning).
- **Size:** 58,233 served lines. Word count was **not** tallied in this track. The sister corpus below (TITUS mirma, same underlying texts) is 232,448 words — MIRTEXT is of the same order, but do not quote that number for MIRTEXT itself.
- **Provenance fields present:** edition abbreviation per text (BBB, MMii, MMiii, MKG, KPT, Šbrg, … with a full abbreviation list on the landing page), manuscript shelfmark + side + line per line, language flags (`{MP.}`, Parthian, Sogdian, Uighur parts distinguished), editorial marks for damage/conjecture. No per-word confidence score; damage is in the brackets.
- **Known limitation (stated on the page):** when a text survives in duplicate manuscripts, a *compiled* text is presented that "will not reflect the text of any given fragment entirely, either in the distribution of the lines or in the words of the text and their spellings" — i.e. some spellings in MIRTEXT are editorial composites, not single-manuscript attestations. Any derived pairs must carry that flag. Publication history per fragment is *not* included (referred to Boyce 1960, Sundermann 1997, Weber 2000).

**Candidate 2 — TITUS, *Corpus of Manichaean Texts* (mirma). ALREADY IN THE LOCAL REPO — verified via the local inventory.**
- Local inventory (`05_TITUS/titus_inventory.jsonl`, read in this track): title "Corpus of Manichaean Texts (arranged by editions)", text_id `mirma`, URL `https://titus.uni-frankfurt.de/texte/etcs/iran/miran/manich/mirmankb/mirma.htm`, **430 chunks** (`mirma001.htm`–`mirma430.htm`), **232,448 words total**, 19,794 manuscript lines, **status: downloaded**, 10,925,432 bytes. Editors: Durkin-Meisterernst, MacKenzie, Sims-Williams, Sundermann et al.; TITUS version 15.10.2021. Language flag: "Mixed: Middle Persian / Parthian / Sogdian (per part)" — **per-chunk language separation is required** before any MP-only use (Parthian is a different language; Sogdian parts must be excluded).
- Licence note in the inventory: "TITUS terms — scholarly use only, no commercial use, no republication without permission."
- Spot-check of live TITUS mirma pages (search results, e.g. Part 13, 164, 289, 333, 379, 412, 423): the pages show the text in a Syriac-derived transliteration rendering (e.g. `frmʾd ʾwšʾn ʾwystyd pd dyn`, `ʾwd pd xwyd ʾwštʾbyhyd`, `ʾwd hft m(r)q ʾwṯ`) with manuscript references (`M_583_II`, `M_5262`, …) and Reader cross-references (Boyce *Reader* chapter/paragraph). The TITUS rendering is **not** Manichaean Unicode either; it is the same transliteration tradition as MIRTEXT, in a different web encoding.
- There is also a second local TITUS Manichaean text, `manre` ("Middle Persian Manichaean texts — Reader edition, arranged by reader texts", Boyce-based). Its inventory line was truncated in the output I received — **size not established in this track**; coordinator can read the rest of `titus_inventory.jsonl`.

**Candidate 3 — Durkin-Meisterernst, *Dictionary of Manichaean Middle Persian and Parthian* (Brepols 2004). NOT fetched as data.**
- Corpus Fontium Manichaeorum, Dictionary of Manichaean Texts III/1, xxx + 428 pp. Entries give transliteration + transcription + attestation references (manuscript + recto/verso + column + line), per the Korn (2005) review and the Onomastikon citations (e.g. s.v. `bʾbyl`, `ywnyg`). Print-only; no downloadable text found. **Its underlying text file is MIRTEXT** — that is the artefact to use, not a scan of the book. (The SOAS "Dictionary of Manichaean Texts" project page describing a searchable electronic database on CD-ROM/Internet dates to ~2001 and was **not** verified as live — do not count it.)

**Candidate 4 — Boyce, *A Reader in Manichaean Middle Persian and Parthian* (1975, Brill; 196 pp.) and *A Word-list of Manichaean Middle Persian and Parthian* (1977, Brill; 172 pp.). NOT fetched as data.**
- The *Reader* transcribes and analyses Manichaean MP/Parthian manuscripts (Google Books: preview unavailable; original University of Michigan, digitised 2010). The *Word-list* (with reverse index by Zwanziger) is HathiTrust "Limited (search only)". No machine-readable text found for either. The *Reader* is already cross-referenced inside TITUS mirma (chapter/paragraph), so its content is effectively reachable through mirma/MIRTEXT. The Pārsīg paper (2023) says the Manichaean texts are translated "based on the selected texts of the Manichaean Manuscripts by Boyce (1975), to be uploaded soon" — i.e. Boyce-via-Pārsīg is also not live-verified.

**Candidate 5 — Berlin Turfan Collection, Digital Turfan Archive (DTA). NOT a text source.**
- `turfan.bbaw.de`: ~3,500 `M`-signature fragments (Middle Iranian, mostly Manichaean script), 3,606 digital images; plus 12 `Ps` (Pahlavi) fragments. Images + metadata, not transcriptions. The DTA is the *image* provenance behind MIRTEXT, not a pair source itself. (Also note: the Turfan collection's `M` signature group is unrelated to KOSH's `<lang>M</lang>` tag — do not confuse the two "M"s.)

### 4b. The script question, stated plainly

Manichaean script (Unicode U+10AC0–U+10AFF, 51 code points, Unicode 7.0, 2014) is **not** Book Pahlavi, and the difference is structural, not cosmetic:

- **It is largely phonetic / contemporary, not historical.** Per Durkin-Meisterernst (via Wikipedia's Manichaean alphabet article, which cites him): "Manichaean spelling was less conservative or historical and corresponded closer to contemporary pronunciation: e.g. *āzād* 'noble, free' was written *ʼčʼt* in Pahlavi, but *ʼʼzʼd* in Manichaean Middle Persian of the same period." (Note the Pahlavi side of that example is the `trl` convention, `ʾcʾt` — see §1b. The Manichaean side, `ʾʾzʾd`, is exactly the KOSH M string.)
- **Almost no huzwāreš.** Manichaean "does not have a high incidence of Semitic language logograms and ideograms … that are an essential characteristic of the Pahlavi system" (same source). Where Book writes `PWN`, `MLKA`, `YWM`, Manichaean writes `pd`, `šāh`-phonetic, `rōz`-phonetic. That is *why* it matches M gold — and also why it can never teach the Book logogram system.
- **A different, larger letter inventory.** Manichaean distinguishes letters Book merges: `z` vs `č` (dotted pairs), `ṯ`, `ẖ`, `γ` (gimel vs ghimel), `δ`/`θ`, `f` vs `p`, `x` vs `q`, plus a dedicated `ud` ligature character (U+10A48). Its transliteration alphabet is therefore a **superset** of the M alphabet: mapping Manichaean → M requires collapsing distinctions (`ṯ→t`, `ẖ→x`/`h`, dotted letters to their base), and each collapse is a judgement call that must be documented per letter.
- **Vowels:** the task brief says Manichaean "spells vowels differently (it is largely phonetic)". What I verified is narrower and more precise: Manichaean is still an abjad (no vowel letters as such), but its consonant writing tracks contemporary pronunciation, including writing sounds Book leaves to matres/historical spelling — e.g. `šhrystʾn` (šahrestān) writes the `/e/` with `y` where Book/M writes `šhrstʾn`-style forms (M gold for `šahrestān` was **not** checked in this track — do not quote it as a verified pair; the `šhrystʾn` form itself is attested in Henning MMii/MMiii as quoted in the provincial-capitals article). And the classic `āzād` example shows the *consonant* difference (`z` vs `č`), which is the dominant effect, not vowels. Do not overstate a "vowel" claim beyond this.

### 4c. Spelling-contract compatibility — sample checks (Manichaean form vs KOSH M gold)

Manichaean forms from MIRTEXT as fetched (line refs given) and Durkin-Meisterernst via the cited secondary sources; M golds from `kosh-pairs-clean.jsonl` or live KOSH API as noted.

| Word | Manichaean spelling | KOSH M gold | Match? | Note |
|---|---|---|---|---|
| `ud` 'and' | `ʾwd` (MIRTEXT M3/R/2, R/4, R/9 … dozens of times; TITUS mirma423 L4 `ʾwd`) | `ʾwd` | **Yes** | Exact match, high-frequency word. (Manichaean also has a dedicated `ud` ligature glyph; the transliteration is `ʾwd`.) |
| `dād` 'law/justice; gave' | `dʾd` (MIRTEXT Šbrg M3/V/12: `dʾd kw (mn) pd ʾšmʾẖ tyswc`; also `bʾr dʾd` M477/I/V/6) | `dʾd` | **Yes** | Exact match. |
| `āz` 'greed' | `ʾʾz` (MIRTEXT Šbrg M477/I/V/17: `ʾwt ʾʾz ʾwd ʾwrzwg`) | `ʾʾz` | **Yes** | Exact match. |
| `āzād` 'free, noble' | `ʾʾzʾd` (Durkin-Meisterernst, cited in Wikipedia/Durkin 2005) | `ʾʾzʾd` (live KOSH API, id `8a25cd9a…`; **not** in clean file — see §1b) | **Yes** | Exact match against M; *mismatch* against `trl` (`ʾcʾt`). This word is the clearest proof that M gold and Manichaean share a contract — and that `trl` does not. |
| `xwadāy` 'lord' | `xwdʾy` (MIRTEXT Šbrg M475a/I/R/2: `ʾw]mʾn xwdʾy`) | `xwdʾy` | **Yes** | Exact match. |
| `kār` 'work, deed' | `kʾr-` in `kʾrycʾr` (MIRTEXT M3/V/6: `kʾ ny ʾw kʾrycʾr` — *kāryzār*) | `kʾr` | **Yes (partial)** | Stem-initial `kʾr-` matches; it is a compound, not a bare `kār` token. Count as supporting, not as a clean pair. |
| `bābel` 'Babylon' | `bʾbyl` (Durkin 2004 s.v. `bʾbyl`, via Onomastikon) | — (not in KOSH clean; not API-checked here) | Unchecked | Manichaean form attested; no M gold to compare. Do not count it. |
| `šahrestān` | `šhrystʾn` (Henning MMii/MMiii, quoted in the provincial-capitals article) | — (not checked) | Unchecked | The extra `y` (writing `/e/`) is the kind of systematic Manichaean-vs-M difference to expect; M gold unverified, so this is a *hypothesis*, not a check. |
| `pad` | `pd` (throughout MIRTEXT, e.g. `pd dyn`, `pd ʾšmʾẖ`) | `pd` | **Yes** | Phonetic, no logogram — matches M, unlike Psalter/Inscriptional `PWN`. |

**6 exact matches out of 6 checked** (plus 1 partial). That is a genuinely different picture from Psalter (0/15) and Inscriptional (0/5). The reason is not luck: both M gold and Manichaean spelling are phonetic, distinction-preserving, logogram-free renderings of the same words. **But** — and this is the caveat that keeps the verdict at "usable-with-caveats" rather than "usable": matching M strings is necessary, not sufficient, for Book Pahlavi training. The model being trained must ultimately produce **Book print spellings** (with logograms `PWN`/`MLKA`, merged signs, and Book matres habits). Manichaean data teaches the *phonetic* half of the mapping (which consonants, which matres in principle) and gives thousands of new lemmas and inflected forms — but it teaches `šāh → šʾh`-style outputs where Book print wants `MLKʾ`, and it never shows a Book logogram. Used naively as gold, it would pull the model *away* from Book print on exactly the words where Psalter/inscriptions agree with print. It must therefore be:
- labelled with `script=manichaean` on every pair,
- used as **auxiliary** training data (e.g. pre-training or a multi-task setup) or as an **extra evaluation set** scored under the M contract, and
- passed through the documented letter-collapse mapping (§4b) with the collapse table versioned, so that `ṯ→t` etc. is reversible/auditable.

### 4d. Estimated yield

- **MIRTEXT:** 58,233 served lines; word count not tallied here. TITUS mirma (same underlying texts, already local): **232,448 words / 430 chunks**, mixed MP/Parthian/Sogdian — after per-chunk language filtering, MP-only tokens are a large fraction but the exact MP count was not established in this track. Distinct MP lemmata derivable: **order of thousands** (the 2004 dictionary is 428 pages; lemma count not stated anywhere I found — do not quote one). Realistic planning figure for the coordinator: **several thousand distinct MP word-forms, tens of thousands of tokens** after filtering out Parthian/Sogdian parts, damaged/reconstructed tokens (`[]`/`()`/`*`), and duplicates — the exact numbers need a counting pass over the local mirma files, which is a small, well-defined follow-up (and does not require new fetching).
- **What it would add over KOSH:** new lemmas and inflected forms unattested in the 956 KOSH pairs (hymns, Šābuhragān, sermons, parables — different genres from the Zoroastrian Book corpus), plus running-text context (word order, enclitics, verb forms) that a dictionary cannot give. What it would **not** add: a single Book logogram, a single Book merger example, or any evidence about Book matres habits beyond what M gold already encodes.

### 4e. Verdict — Manichaean

**Usable-with-caveats.** The only track of the three where the spelling contract is close enough to use at all — and the caveats are load-bearing: (1) label every pair `script=manichaean`; (2) apply and version a documented letter-collapse table for the Manichaean-superset letters; (3) exclude compiled-text spellings that mix duplicates (MIRTEXT's own warning) or flag them; (4) exclude or flag damaged/reconstructed tokens; (5) filter TITUS mirma to Middle Persian chunks only (Parthian/Sogdian excluded); (6) never let Manichaean pairs overwrite or outvote Book gold on logogram words — treat as auxiliary training / extra evaluation under the M contract, with a final evaluation still on Book gold. If the coordinator wants a number before committing: a counting pass over local mirma (MP chunks only, clean tokens only) is the next step, and it needs no new fetching.

---

## 5. Cross-cutting notes for the coordinator

1. **The M-gold contract is the thing to pin down before any other track merges data.** §1b shows M gold already preserves distinctions Book print merges (`r` vs `l`, `z` vs `č`, `d` vs `t`). Every other track's "compatibility" judgement depends on whether the target is M strings or Book print strings — they are different targets, and the brief's `kār → kʾl` error (§1a) shows the two are already being confused. Recommend the coordinator state the target explicitly (M-string vs print-sign) in the survey's shared definitions.
2. **Local repo already holds two of the three corpora.** TITUS mirma (Manichaean, 430 chunks, 232,448 words) is downloaded in `05_TITUS/`; Sasanika inscriptions are collected in `04_Sasanika_Inscriptions/`. The Psalter BBAW PDF and the MIRTEXT HTML are the only artefacts in this track that are *not* already local — and neither was downloaded here (read-only fetch; coordinator decides staging).
3. **Licences are the binding constraint, not availability.** MIRTEXT, the BBAW Psalter PDF, TITUS, and Sasanika are all fetchable/readable but none states an open licence; all are scholarly-use. Nothing in this track is cleared for redistribution — staging for *internal* training use is a coordinator/legal call, not mine.
4. **What was NOT verified (do not treat as done):** exact Psalter lemma/token counts; exact inscriptional token counts; the Gignoux glossaire's lemma count; the Paikuli PDF's downloadability; the ŠKZ transliteration on Sasanika; the Pārsīg Database live (site not fetched); the SOAS Manichaean database (2001-era claim, not verified live); the `manre` TITUS text's size (inventory line truncated in what I received). Each is a small, named follow-up — none of them changes the three verdicts above, which rest on the sample checks, not the counts.
5. **Methods note:** searches + page fetches on 2026-12-03; KOSH API re-verified live with `field=trc`; local files read: `ml-spelling/build_dataset.py`, `ml-spelling/kosh-pairs-clean.jsonl` (899 rows), `05_TITUS/titus_inventory.jsonl`, `04_Sasanika_Inscriptions/inscriptions_inventory.jsonl`, `TRANSLITERATOR_FINDINGS.md`. No email sent, nobody contacted, no git commands run, no files created except this one.

## 6. Sources consulted (all fetched/read 2026-12-03 unless noted)

- BBAW Turfanforschung, *The Pahlavi Psalter arranged according to units of the text; glossary and index* (Durkin-Meisterernst, 27 Sept 2012) — `https://turfan.bbaw.de/bilder/texte/psaltermpsyrgrengversesglossarysept2012.pdf` (fetched, read in full incl. glossary pp. 28–38).
- BBAW Turfanforschung, *Iranian texts in the Turfan collection* — `https://turfan.bbaw.de/texte-en/iranische-texte-in-der-turfansammlung@set_language=en.html` (fetched).
- BBAW Turfanforschung, *MIRTEXT* landing page — `https://turfan.bbaw.de/texte-en/mirtext.html` (fetched); data file — `https://turfan.bbaw.de/dta/mirtext/wmirtext.html` (fetched, 58,233 lines; first ~550 lines read).
- BBAW Turfanforschung, *DTA I* — `https://turfan.bbaw.de/dta-i-en/dta-i@set_language=en.html` (search snippet; signature-group table).
- Sasanika (UCI): ŠKZ — `https://sites.uci.edu/sasanika/sapur-is-inscription-kaba-ye-zartost-skz/` (fetched); ŠH and ŠPs-I transliterations via search results; Paikuli — `https://sites.uci.edu/sasanika/paikuli-inscription-npi/` (search snippet).
- TITUS live Manichaean pages (search results): `titus.fkidg1.uni-frankfurt.de/texte/etcs/iran/miran/manich/mirmankb/mirma{13,164,289,333,379,412,423}.htm` and Arda Viraz `titus.uni-frankfurt.de/texte/etcs/iran/miran/mpers/arda/ardat.htm` (for the TITUS transliteration-vs-transcription contrast).
- KOSH/MPCD API, live: `https://kosh.uni-koeln.de/mpcd/cpd/restful/entries?field=trc&query=<ud|kār|dād|āzād|hamag>&query_type=wildcard&size=10` (fetched 2026-12-03; bare endpoint returns HTTP 400).
- Wikipedia: *Pahlavi scripts*, *Inscriptional Pahlavi*, *Psalter Pahlavi*, *Pahlavi Psalter*, *Manichaean alphabet*, *Paikuli inscription*, *Shapur I's inscription at the Ka'ba-ye Zartosht* (Unicode ranges, letter inventories, the `āzād` Pahlavi-vs-Manichaean example, Dura-Europos inscriptions).
- Wiktionary: *Middle Persian transliteration* (comparative letter table across Inscriptional/ Psalter/Book Pahlavi; "inscriptional attestations usually represent an earlier form … Manichaean … a late form").
- CAIS/Encyclopaedia Iranica (Gignoux), *Pahlavi Psalter* — `https://www.cais-soas.com/CAIS/Languages/pahlavi/pahlavi_psalter.htm` (search snippet; Andreas–Barr 1933 description, glossary pp. 117–150).
- Durkin-Meisterernst (2004) via Korn review (HAL, *Orientalia Suecana* 54, 2005, pp. 206–212) and Onomastikon citations (s.v. `bʾbyl`, `ywnyg`); *Dictionary of Manichaean Texts* III/2 (Sims-Williams & Durkin-Meisterernst 2022) via Bibliographia Iranica.
- Boyce (1975) *Reader* and (1977) *Word-list* via Google Books / HathiTrust catalogue records (no preview / limited search-only).
- Mostafavi (2023), *The Pārsīg Database*, *Ancient Iranian Studies* 1(1), pp. 93–98 (PDF via search; inscriptions + Manichaean sections, incl. "to be uploaded soon").
- Taheri (2026, diss. chapters, Academia.edu) for the MIRTEXT URL citation and the Durkin-Meisterernst (2019) database reference.
- Local repo: `18_Raw_Pahlavi_Script/ml-spelling/build_dataset.py`, `kosh-pairs-clean.jsonl`, `TRANSLITERATOR_FINDINGS.md`; `05_TITUS/titus_inventory.jsonl`; `04_Sasanika_Inscriptions/inscriptions_inventory.jsonl`.
