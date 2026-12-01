# MPCD Access Investigation — Phase 2 (Data Acquisition + Technical Validation)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Investigator:** Priority 3 worker (MPCD only)
**Investigation date:** 2026-12-01 21:22–21:30 UTC (2026-12-02 00:52–01:00 +0330)
**Scope:** MPCD (Zoroastrian Middle Persian Digital Corpus and Dictionary) ONLY.
**Method:** Legitimate public access only. No evasion of bot detection, no header
spoofing, no headless-browser evasion, no login-wall circumvention. Probes were
plain `curl` requests (default user agent) for HTTP statuses and `browser.open`
text fetches / `browser.search` for readable content.

## 1. Verdict (one paragraph)

The MPCD corpus data itself is **not harvestable from the public web**.
Every path on `mpcorpus.org` returns HTTP 418 ("Bot Detection") to curl and
HTTP 403 to the text-fetch reader, except the homepage, which is readable only
as a search-engine-cached copy (crawled 2026-07-24). No TEI/XML/JSON sample,
no bulk download, no public API endpoint URL, no data-request form and no
licence statement for the corpus was found anywhere public. The **only**
verified openly licensed MPCD-derived data is the **UD Middle Persian–MPCD
treebank** (CC BY-SA 4.0, in UD since v2.18, May 2026) — but its public GitHub
repository's `master` branch contains **only documentation (README, LICENSE,
CONTRIBUTING), zero data files**, so the actual CoNLL-U files still have to be
verified inside the UD LINDAT release bundle. The legitimate path to bulk TEI
access is a direct request to the project: `contact-mpcd@uni-koeln.de` (or the
PIs listed in §6). **Nothing in this report claims MPCD corpus text was
collected — no corpus file is on disk.**

## 2. Corpus size (as stated by the project — note the discrepancy)

| Source | Texts | Size | Wording |
|---|---|---|---|
| mpcorpus.org homepage (cached 2026-07-24) | roughly 50 | ~705,000 **tokens** | "roughly 50 texts, containing some 705,000 tokens" |
| CCEH project page / CERES RUB page | 54 | ~687,000 words | "54 texts totaling approximately 687,000 words" |
| Zenodo intro deck 7853680 (Apr 2023) | 54 | ca. 700k tokens | "20 oldest codices, 54 texts, ca. 700k tokens, ca. 7000 lemmata" |
| UD_Middle_Persian-MPCD README (status 5 Feb 2026) | 47 texts in corpus | 40,233 sentences | 5,012 sentences fully annotated in 23 texts (33,866 sentences) |

Per the task instruction, the corpus size is recorded as **~705,000 tokens**
(not words) wherever stated in this report. The 687,000 figure is the project's
own older/alternative wording ("words") on its institutional pages; the
difference (705k tokens vs 687k words, 50 vs 54 texts) is a genuine
inconsistency in the project's public materials, not a measurement error here.
The UD README's 40,233 sentences / 47 texts (Feb 2026) is the freshest
progress figure found.

Other project-stated facts: DFG long-term project 2021–2030 (CERES: 04/2021–
03/2027, extended to 03/2030); cooperation of Ruhr-Universität Bochum, Freie
Universität Berlin, University of Cologne (+ Hebrew University Jerusalem,
Prof. Shaul Shaked d. 2021); ~20 oldest Pahlavi codices (CERES says 15 oldest
codices photographed); ~7,000-lemma Middle Persian–English dictionary;
annotation layers: transliteration + transcription, morpho-syntactic, semantic,
intertextual (Zand↔Avestan); TEI encoding per project statements (no TEI file
observed); IIIF manuscript images; Django backend + PostgreSQL + Elastic +
GraphQL/REST APIs + Kosh glossaries + Zotero bibliography + React frontend
(per the 2023 intro deck); app in beta ("Testing the beta version of the MPCD
app", deck; site nav shows "BETA").

## 3. URL probe table (every URL probed, with status)

All curl probes used the default user agent, `--max-time 25`, following
redirects. All mpcorpus.org curl responses carried the identical 6,414-byte
body (the bot-detection page).

| URL | curl status | browser.open / other | What it returned |
|---|---|---|---|
| https://www.mpcorpus.org/ | 418 | text fetch OK — **cached copy only** (crawled 2026-07-24 05:34 UTC) | Homepage text (see §4). Live site bot-walled. |
| https://mpcorpus.org/ | 418 | not tried | Same 6,414 B bot-detection body |
| https://www.mpcorpus.org/corpus/ | 418 | **403** — "access denied" | Blocked both ways |
| https://www.mpcorpus.org/robots.txt | 418 | **403** — "access denied" | Blocked; robots rules unobtainable |
| https://www.mpcorpus.org/sitemap.xml | 418 | **403** — "access denied" | Blocked; sitemap unobtainable |
| https://www.mpcorpus.org/dictionary/ | 418 | not tried | Bot-walled |
| https://www.mpcorpus.org/manuscripts/ | 418 | not tried | Bot-walled |
| https://www.mpcorpus.org/about/ | 418 | not tried | Bot-walled |
| https://www.mpcorpus.org/api/ | 418 | not tried | Bot-walled; no API docs reachable |
| https://www.mpcorpus.org/graphql | 403 (93 B) | not tried | Blocked (different body size — 93 B, not the bot page) |
| https://cceh.uni-koeln.de/en/portfolio/middle-persian/ | 200 (97,776 B) | text fetch OK (crawled 2026-12-01 21:22 UTC) | Project page, full text (§5) |
| https://ceres.rub.de/en/research/projects/mpcd/ | not curled | text fetch OK (crawled 2026-12-01 21:23 UTC) | Project page, full text (§5) |
| https://zenodo.org/records/7853680 | 200 (70,139 B) | text fetch OK (crawled 2026-01-10) | Intro deck record; PDF downloaded (§7) |
| https://zenodo.org/records/6328117 | not curled | text fetch OK (crawled 2026-05-07) | DHd 2022 paper record; PDF downloaded (§7) |
| https://gitlab.cceh.uni-koeln.de/mpcd/handbooks/-/wikis/Handbook%20Morphology | not curled | **fetch timed out** (no HTTP status) | Reachability UNVERIFIED (see §8) |
| https://github.com/UniversalDependencies/UD_Middle_Persian-MPCD | n/a (API + web fetch) | text fetch OK (crawled 2026-12-01 21:23 UTC) | Docs-only repo (§8) |
| https://github.com/mlmason1/mpcorpus | n/a | text fetch OK (crawled 2026-12-01 21:23 UTC) | Unrelated repo (§8) |

Notes:
- The 418 responses are the site's own bot protection ("Bot Detection",
  confirmed in Phase 1). No attempt was made to evade it.
- The homepage is reachable through the text-fetch reader only because a
  cached crawl (2026-07-24) exists; a fresh live read was not possible.
- `/corpus/`, `/robots.txt`, `/sitemap.xml` fail even through the text-fetch
  reader (403), so there is no cached fallback for the corpus UI, sitemap or
  robots file.

## 4. What the homepage says (cached text, 2026-07-24)

Full homepage text was recovered from the cached fetch. Key passages:
- "The corpus consists of roughly 50 texts, containing some 705,000 tokens.
  As its point of departure, the project relies on the ca. 20 oldest Pahlavi
  codices (from the 13th–17th centuries CE)."
- Annotation layers: (1) orthographical (transliteration) and phonographical
  (transcription); (2) grammatical (morpho-syntactic); (3) semantic
  (semasiological and onomasiological); (4) intertextual (linking Zand texts
  with their Avestan original).
- "The same environment will also provide a public user interface for
  enquiries into those resources that have already been processed at a given
  point in time." — i.e. public access is explicitly planned, but no public
  UI content could be verified as reachable in this investigation.
- Site navigation (from search-index snippets): BETA, About, Methodology,
  Resources, Team, Contact.
- Resources page (search snippet): "Handbook Text encoding" (workflow from
  manuscript to digital text), "Handbook Bibliography", "MPCD Zotero Library"
  (collaborative bibliography of Middle Persian publications).
- **No licence statement, no download link, no API documentation link, no
  TEI/XML sample appears anywhere in the recovered homepage text.**

## 5. Institutional project pages (reachable, HTTP 200)

### 5.1 CCEH, University of Cologne — https://cceh.uni-koeln.de/en/portfolio/middle-persian/
- PIs: Alberto Cantera (FU Berlin), Øyvind Eide and Claes Neuefeind
  (University of Cologne), Kianoosh Rezania (Ruhr-Universität Bochum).
- CCeH staff: Francisco Mondaca, Moritz Esser, Malte Rudius.
- Runtime 2021–2030; DFG-funded long-term project.
- "54 texts totaling approximately 687,000 words… transliterations and
  transcriptions, alongside photographic reproductions of manuscripts from the
  15 oldest codices… morphological and syntactic annotation, adhering to the
  guidelines of the Text Encoding Initiative (TEI)… a Middle Persian-English
  dictionary, comprising around 7,000 lemmas."
- Publications listed: Neuefeind et al. (2022) "Introducing MPCD – Middle
  Persian Corpus and Dictionary", DH2022 Book of Abstracts (Tokyo); Neuefeind
  et al. (2022) "Das zoroastrische Mittelpersische – Digitales Corpus und
  Wörterbuch (MPCD)", DHd 2022, DOI 10.5281/zenodo.6328117.

### 5.2 CERES, Ruhr-Universität Bochum — https://ceres.rub.de/en/research/projects/mpcd/
- Same scope statement ("online open-access corpus of all Zoroastrian Middle
  Persian texts in the Pahlavi script… around 54 texts, some 687,000 words…
  digital photographic documentation of the 15 oldest codices… TEI…
  estimated 7,000 lemmata"). Duration 04/2021–03/2027 (03/2030).
- Bochum team: Kianoosh Rezania (PI), Iris Colditz, Thomas Jügel,
  Mohammadmahdi Mostafavinia, Raha Musavi, Allegra Goldstraß, Andrea Ramos
  Troncoso. Notes the death of partner Shaul Shaked (27 Oct 2021).

### 5.3 FU Berlin, Institute of Iranian Studies — https://www.geschkult.fu-berlin.de/en/e/iranistik/forschung/MPCD/index.html
- (Found via search; page not re-fetched in this run.) FU Berlin is
  responsible for a defined group of Pahlavi texts; work by Benedikt Peschl
  with the Bochum/Cologne teams; Alberto Cantera is PI. Project described as
  presenting "the bulk of the Zoroastrian literature in Middle Persian
  (Pahlavi)… in the form of an annotated digital corpus, based directly on
  the most authoritative manuscripts of each text."

## 6. Contacts and the legitimate data-request path

**There is no public data-request form, no public API documentation page, no
bulk-download endpoint and no stated data-access procedure.** The legitimate
path for a researcher is direct email to the project. Verified contact points:

- **Project contact (from the UD treebank README metadata block):
  `contact-mpcd@uni-koeln.de`** — the single official contact address found.
  This is the recommended first address for a bulk-TEI request.
- PIs (from the mpcorpus.org Team page, via search-index snippet):
  - Prof. Dr. Kianoosh Rezania (Bochum, PI) — kianoosh.rezania[at]rub.de
  - Dr. Iris Colditz (Bochum, Research Associate) — iris.colditz[at]rub.de
  - Prof. Dr. Øyvind Eide (Cologne, PI) — oeide[at]uni-koeln.de
  - Dr. Claes Neuefeind (Cologne, PI) — c.neuefeind[at]uni-koeln.de
  - Prof. Dr. Alberto Cantera (FU Berlin, PI) — no email found in this run;
    reachable via the FU Berlin Institute of Iranian Studies.
- Technical team (CCeH): Francisco Mondaca, Moritz Esser, Malte Rudius
  (app developers per UD README: Mondaca built the MPCD annotation app in
  use since 2025; Esser and Rudius further developed it).
- Annotation lead: Thomas Jügel (formulation of the UD standard for Middle
  Persian; most annotation).

Recommended request: email `contact-mpcd@uni-koeln.de` (cc the relevant PI)
asking for (a) bulk TEI/XML export of the annotated texts, (b) the applicable
licence / terms of use for research reuse, and (c) whether the REST/GraphQL
APIs described in the project publications are publicly accessible. **No
email was sent in this investigation** — sending is a parent/coordinator
decision.

## 7. Publications and documentation (all documentation, NOT data)

| Publication | Where | What it states about size / access / licensing |
|---|---|---|
| Neuefeind, Mondaca & Esser (2023), "The MPCD project (in brief)", workshop "Towards a Comprehensive Middle Persian Dictionary", Cologne, 20–21 Apr 2023 | Zenodo 7853680 — **PDF downloaded, 26 pp., 2,977,997 B** (see manifest) | 54 texts, ca. 700k tokens, ca. 7,000 lemmata; API-centric stack: Django backend (PostgreSQL + Elastic), GraphQL and REST APIs, Kosh glossaries, IIIF images, Zotero bibliography, React platform at www.mpcorpus.org; "Testing the beta version of the MPCD app". No endpoint URLs, no licence. |
| Neuefeind et al. (2022), "Das zoroastrische Mittelpersische – Digitales Corpus und Wörterbuch (MPCD)", DHd 2022 | Zenodo 6328117 — **PDF downloaded, 2 pp., 14,087 B** (see manifest) | German conference paper introducing the project (Apr 2021 start, DFG long-term project, 9-year runtime; Cologne/CCeH responsible for technical implementation, data modelling, system architecture). No data, no licence. |
| Neuefeind et al. (2022), "Introducing MPCD – Middle Persian Corpus and Dictionary", DH2022 Book of Abstracts, Tokyo | Listed on CCEH page; full text not retrieved in this run | Not verified beyond the CCEH listing. |
| Mondaca, Rezania, Čéplö & Neuefeind (2023), "Towards a Comprehensive Dictionary of Middle Persian", eLex 2023 proceedings, Brno, 27–29 Jun 2023 | Open access at elex.link (OJS); abstract retrieved via search | Corpus-based bilingual dictionary model for Zoroastrian Middle Persian, focus on termini technici and multi-word expressions. **States: "The project offers two distinct API solutions… a dedicated API designed specifically for the web application… [and] a REST API"** — but no public URLs are given in the abstract; full paper not downloaded in this run. No licence stated. |

Note on the Zenodo downloads: both files are **project documentation, not
corpus data**. They are the only files that could legitimately be downloaded.
Their MD5 checksums match the values Zenodo itself publishes on the record
pages (deck md5 `384c55e5bed62c2a5aab47dee40bf429`; DHd paper md5
`da6efbfcc420ab2ee49167f21c31e1a7`), confirming intact downloads.

## 8. GitHub / institutional repositories / related code

### 8.1 GitHub API searches (2026-12-01, unauthenticated API)
- `search/repositories?q=mpcorpus` → **2 hits**: `mlmason1/mpcorpus`
  (unrelated, §8.2) and `UniversalDependencies/UD_Middle_Persian-MPCD`
  (§8.3). No other repo named mpcorpus exists.
- `search/repositories?q=MPCD+middle+persian` → **2 hits**: the same two
  repos (the UD repo matched).
- `search/users?q=Neuefeind` → 5 users incl. `claesn` (Claes Neuefeind).
  `claesn`'s public repos (21 listed via API) contain **no MPCD repo**
  (closest: `vedaweb`, `drc`/`drcwebapp`, `maalr-core`, `sinist`).
  No MPCD code/data repo exists under the PI's personal GitHub account.
- GitHub API rate limit was hit on the subsequent contents call
  ("API rate limit exceeded for 104.29.196.211") — that one call failed for
  rate-limiting, not for absence of the repo.

### 8.2 `mlmason1/mpcorpus` — UNRELATED (name collision)
Created 2020-06-15 (before MPCD started, Apr 2021); 22 commits; 1 star;
Jupyter Notebook; no licence; README "DIGHUM 101" student group project:
counts unique words in a corpus of **Renaissance** texts and compares with
Latin/neo-Latin/Italian texts. Not MPCD in any sense.

### 8.3 `UniversalDependencies/UD_Middle_Persian-MPCD` — the one real MPCD data artefact
- Public repo, created 2026-10-24, default branch `master`, 2 commits,
  0 stars/forks, current commit `5afdb810a62ce05c9e43621d8ac3ed34e8eab19d`.
- **Verified by clone + file listing: `master` contains exactly three files
  — `README.md`, `LICENSE.txt`, `CONTRIBUTING.md`. No `.conllu` data file,
  no other file.** (The clone was removed after listing; it is not kept as a
  project file because it contains no data — see note in §10.)
- README content (verified via web fetch): "UD Middle Persian MPCD is a
  product of the Zoroastrian Middle Persian Corpus and Dictionary Project
  (www.mpcorpus.org)… Data available since: UD v2.18. **License: CC BY-SA
  4.0.** Includes text: yes… Contact: contact-mpcd@uni-koeln.de."
- Status (5 Feb 2026, per README): 40,233 sentences in 47 texts; 5,012
  sentences fully annotated in 23 texts (33,866 sentences); each text has
  full semantic + morphological annotation and ≥10% syntactic annotation.
  Full per-text table in the README (47 text sigla, e.g. GBd-TD1, GBd-DH,
  GBd-TD2, PY-Pt4, Dk5-B, Dk7-B, Dk8-B, Dk9-B, MHD-MHDC, WZ-K35, ZWY-K20,
  DMX-K43a, DD1-K35, DD2-K35, NM-K35, RĀF-TD2, RFS-TD2, ŠnŠ-K20, ZPJ̌-TD2…),
  with annotators (Colditz, Jügel, Musavi, Peschl; external: Gaspari,
  Kłagisz, Marchetti) and the note that transcription data came from
  Prods Oktor Skjærvø and the TITUS project.
- Changelog: "2026-05-15 v2.18 — Initial release in Universal Dependencies."
- Handbooks linked from the README (documentation, not data):
  `https://gitlab.cceh.uni-koeln.de/mpcd/handbooks/-/wikis/Handbook%20Morphology`
  and `.../Handbook%20Syntax`.
- **Implication:** the CoNLL-U data files are NOT in the public GitHub
  `master` branch. The repo's single commit message reads "Initialization
  and the last commit to the master branch; switching to dev now", so data
  development happens on `dev` and/or the release files are distributed via
  the UD release bundles. UD distributes releases through LINDAT/CLARIAH-CZ:
  v2.18 (353 treebanks, 193 languages, released 15 May 2026) at
  `http://hdl.handle.net/11234/1-6149`; v2.19 (402 treebanks, 226 languages,
  released 15 Nov 2026) at `http://hdl.handle.net/11234/1-6316`.
  **Whether the MPCD `.conllu` files are actually inside those bundles was
  NOT verified in this run** — downloading the multi-hundred-MB UD release
  bundle is the concrete next step (parent/coordinator decision). The
  treebank also appears in the Hugging Face `universal_dependencies` mirror
  (config naming unconfirmed for this treebank).

### 8.4 GitLab (CCeH) — handbooks
`gitlab.cceh.uni-koeln.de/mpcd/handbooks` is referenced by the UD README as
the home of the Morphology and Syntax handbooks. A direct text fetch of the
Morphology wiki page **timed out with no HTTP status** — reachability is
therefore UNVERIFIED (not proven blocked, not proven open). The handbooks are
annotation documentation, not corpus data, in any case. Do not treat the
timeout as evidence of blocking.

### 8.5 What does NOT exist (verified absences)
- No public MPCD code or data repository on GitHub (only the docs-only UD
  repo and an unrelated name collision).
- No MPCD repository under PI Claes Neuefeind's personal GitHub account.
- No TEI/XML/JSON sample, bulk download, or public API endpoint URL found
  on the public site, in publications, or via search.
- No licence statement for the MPCD corpus itself found anywhere public.
  (The UD treebank's CC BY-SA 4.0 covers the UD derivative, not the MPCD
  corpus as such.)

## 9. Sitemap / robots.txt
Unobtainable: both `/sitemap.xml` and `/robots.txt` return 418 (curl) and 403
(text-fetch reader). No sitemap or robots content could be read, and no
alternative public index of the site's URLs was found. The only public index
of site sections comes from search-index snippets: Home, About, Methodology,
Resources, Team, Contact (+ BETA label), and the corpus/dictionary/
manuscripts sections named in the URL structure.

## 10. Files downloaded (the complete harvest)

`02_MPCD/original/` contains exactly two files, both **documentation, not
corpus data**:

| File | Size | SHA-256 | Source |
|---|---|---|---|
| `MPCD-intro_LexWorkshop2023.pdf` | 2,977,997 B | `5755051f8d854ec0070bc0032afd9132d3d7b1fbb3053bd35ef11fc24f3eb75e` | https://zenodo.org/records/7853680/files/MPCD-intro@LexWorkshop2023.pdf |
| `MPCD_DHd2022_paper.pdf` | 14,087 B | `d5886eea765eeb4941cc5b8ccd2d0e849d21aec22e4e5fce94e3e552ccc88d0b` | https://zenodo.org/records/6328117/files/NEUEFEIND_Claes_Das_zoroastrische_Mittelpersische___digitale.pdf |

- The UD repo clone (`/tmp/UD_Middle_Persian-MPCD`) was listed and then
  deleted; it held no data files, so nothing from it was kept. (Its README
  content is fully captured in §8.3 above.)
- **No MPCD corpus text (TEI, CoNLL-U, JSON, or plain text) was downloaded,
  because none is publicly downloadable.** Any claim that MPCD data was
  collected would be false.

## 11. Limitation statement

- The MPCD corpus (~705,000 tokens, ~50–54 texts) is a live, DFG-funded,
  beta-stage project whose data is **not openly downloadable**: the whole
  `mpcorpus.org` domain is bot-walled (418/403), there is no bulk download,
  no public TEI sample, no public API endpoint URL, and no licence statement.
- The public web interface could not be opened in this investigation at all
  (403 on `/corpus/` even via the text reader). Whether a live browser
  session can open the corpus UI and whether individual text views offer
  export (TEI/XML/JSON) remains **untested** — that is the Phase 2
  live-browser follow-up, not something this report can answer.
- The most promising open-data lead — the UD Middle Persian–MPCD treebank,
  CC BY-SA 4.0, 40,233 sentences / 47 texts as of Feb 2026 — is real but its
  CoNLL-U files were **not** found in the public GitHub repo; they must be
  verified in the UD v2.18/v2.19 LINDAT release bundles.
- The GitLab handbooks' reachability is unverified (fetch timeout).
- All size figures are project-stated, not independently measured; the
  705,000-tokens vs 687,000-words inconsistency is in the project's own
  materials.

## 12. Legitimate alternatives (in priority order)

1. **UD treebank via LINDAT release bundle** — verify whether
   `UD_Middle_Persian-MPCD` `.conllu` files are in UD v2.18
   (hdl.handle.net/11234/1-6149) or v2.19 (hdl.handle.net/11234/1-6316);
   if present, that is CC BY-SA 4.0 MPCD-derived data (transliteration +
   transcription + morphological + partial syntactic annotation, 40,233
   sentences / 47 texts as of Feb 2026). Also check the Hugging Face
   `universal_dependencies` mirror for a `pal_mpcd`-style config.
2. **Email the project** — `contact-mpcd@uni-koeln.de` (cc K. Rezania /
   C. Neuefeind) requesting bulk TEI access and licence terms. This is the
   only route to the full ~705,000-token TEI corpus.
3. **Live-browser check of the corpus UI** — a browser session may be able
   to open `https://www.mpcorpus.org/corpus/` where curl and the text reader
   cannot; check per-text views for export buttons (TEI/XML/JSON) and any
   API documentation linked from the UI. (Parent/coordinator to arrange;
   no evasion techniques.)
4. **GitLab handbooks** — re-probe
   `gitlab.cceh.uni-koeln.de/mpcd/handbooks` (Morphology/Syntax wikis) for
   the annotation guidelines; documentation only, but needed to interpret
   any TEI/CoNLL-U data obtained via (1) or (2).
5. **eLex 2023 paper full text** — retrieve the open-access paper from
   elex.link for the API description (two APIs claimed) and any endpoint
   details it may contain.
6. **Fall back to TITUS / Pārsīg / OpenAMPD** for the actual text harvest
   while MPCD access is pending — those sources are covered by other Phase 2
   workers and are the reason the project is not blocked on MPCD alone.

## 13. Single most important facts

- **Most important PROVEN fact:** The MPCD corpus data is not publicly
  downloadable by any legitimate means found: the entire `mpcorpus.org`
  domain is bot-walled (HTTP 418 to curl, 403 to the text reader, on every
  path probed including `/corpus/`, `/robots.txt`, `/sitemap.xml`), and no
  TEI file, bulk download, public API endpoint, or licence statement exists
  anywhere public. The only verified open artefact is the UD treebank's
  documentation (CC BY-SA 4.0) — its data files are absent from the public
  GitHub repo.
- **Most important UNPROVEN fact:** Whether the UD v2.18/v2.19 LINDAT
  release bundles actually contain the MPCD CoNLL-U files covering 40,233
  sentences / 47 texts — if yes, a large, openly licensed, morphologically
  annotated slice of the ~705,000-token corpus is already obtainable without
  any negotiation; if no, MPCD data is obtainable only by direct request to
  the project.

## 14. Probe log (condensed; machine-readable version: `extraction_results_mpcd.jsonl`)

| # | Probe | Method | Result |
|---|---|---|---|
| 1 | `https://www.mpcorpus.org/` | curl | 418, 6,414 B bot page |
| 2 | `https://www.mpcorpus.org/` | browser.open | OK, cached copy crawled 2026-07-24 |
| 3 | `https://mpcorpus.org/` | curl | 418 |
| 4 | `https://www.mpcorpus.org/corpus/` | curl | 418 |
| 5 | `https://www.mpcorpus.org/corpus/` | browser.open | 403 access denied |
| 6 | `https://www.mpcorpus.org/robots.txt` | curl | 418 |
| 7 | `https://www.mpcorpus.org/robots.txt` | browser.open | 403 access denied |
| 8 | `https://www.mpcorpus.org/sitemap.xml` | curl | 418 |
| 9 | `https://www.mpcorpus.org/sitemap.xml` | browser.open | 403 access denied |
| 10 | `https://www.mpcorpus.org/dictionary/` | curl | 418 |
| 11 | `https://www.mpcorpus.org/manuscripts/` | curl | 418 |
| 12 | `https://www.mpcorpus.org/about/` | curl | 418 |
| 13 | `https://www.mpcorpus.org/api/` | curl | 418 |
| 14 | `https://www.mpcorpus.org/graphql` | curl | 403, 93 B |
| 15 | CCEH project page | curl + browser.open | 200, full text |
| 16 | CERES RUB project page | browser.open | 200 (via reader), full text |
| 17 | Zenodo 7853680 (record + PDF) | curl + browser.open | 200; PDF downloaded, md5 verified |
| 18 | Zenodo 6328117 (record + PDF) | browser.open + curl | 200; PDF downloaded, md5 verified |
| 19 | GitHub API repo search `mpcorpus` | API | 2 hits (UD repo + unrelated) |
| 20 | GitHub API repo search `MPCD middle persian` | API | 2 hits (same two) |
| 21 | GitHub API user search `Neuefeind` + `claesn` repos | API | No MPCD repo |
| 22 | GitHub API repo contents (UD repo) | API | Rate-limited (not an absence finding) |
| 23 | UD repo web page | browser.open | Docs-only listing confirmed |
| 24 | UD repo clone + file listing | git clone (public repo) | 3 files only, no data; clone deleted afterwards |
| 25 | `mlmason1/mpcorpus` web page | browser.open | Confirmed unrelated (Renaissance DH project) |
| 26 | GitLab handbooks Morphology wiki | browser.open | Timeout, no HTTP status — unverified |
| 27 | Web search: MPCD contact / team | browser.search | Team emails + nav structure (cached snippets) |
| 28 | Web search: eLex 2023 paper | browser.search | Abstract + two-APIs claim; full text not fetched |
| 29 | Web search: UD 2.18/2.19 downloads | browser.search | LINDAT handles confirmed; MPCD files in bundle unverified |
| 30 | Web search: UD-MPCD conllu files | browser.search | No direct confirmation found |

---
*End of report. No MPCD corpus text was collected. No access control was
bypassed. All URLs, statuses and checksums above are as observed on
2026-12-01 21:22–21:30 UTC.*
