# ParsiPy — Technical Test Report (Phase 2, Priority 5)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Date:** 2026-12-02
**Worker:** Phase 2 Priority 5 (ParsiPy technical testing ONLY)
**Status:** PARTIAL — static (read-only) evaluation COMPLETE; live install + live test runs BLOCKED (see §1)

> **ParsiPy is a TOOL, not a dataset.** Nothing in this report belongs in any dataset manifest.

---

## 1. Execution block — read this first

**What happened:** The shallow clone (`git clone --depth 1 https://github.com/openscilab/parsipy.git`) succeeded, but the runtime flagged the cloned content with an **execution-risk check** and prohibited running, installing, testing, importing, or loading it. I complied: **no `pip install`, no `python -m venv` population, no import, no test run was performed.**

**Consequence:** Tasks 3, 4, 5, 6 (install log, live feature tests, verbatim observed I/O, quality judgement from observed output) are **UNVERIFIED — not failed, blocked**. Everything below that concerns runtime behaviour is either (a) read from the source code (static analysis, files read with plain viewing only), or (b) quoted from the paper / README (labelled as the authors' claims, not my observations).

**What is needed to finish:** An explicit go-ahead from the parent agent / user to execute the cloned code (or, equivalently, to `pip install parsipy==0.1` from PyPI and run it). Once given, the remaining work is small and fully prepared: test inputs and a ready-to-run script are in `test_outputs/` (§8). Estimated time for the blocked part: ~15–30 min (venv + `pip install parsipy==0.1` + run script on 3 sentences).

**What was NOT blocked and IS complete:** paper read in full (all 13 pages + appendices), repo cloned and read in full (every `.py` file, README, LICENSE, setup.py, requirements, CHANGELOG, CI workflows), PyPI metadata checked, bundled data files measured + hashed, claims-vs-code audit.

---

## 2. Identity and license (verified)

| Item | Value |
|---|---|
| Repo | https://github.com/openscilab/parsipy |
| Paper | Farsi et al. 2025, "ParsiPy: NLP Toolkit for Historical Persian Texts in Python", Proc. 2nd Workshop on Ancient Language Processing (ALP), NAACL 2025. ACL Anthology: https://aclanthology.org/2025.alp-1.17/ (HTTP 200), PDF: https://aclanthology.org/2025.alp-1.17.pdf, DOI 10.18653/v1/2025.alp-1.17 |
| Version tested (code) | 0.1, released 2025-03-21 (CHANGELOG.md; PyPI upload 2025-03-21T14:23:35Z) |
| License | **MIT, confirmed** — `LICENSE` file: "Copyright (c) 2025 OpenSciLab", full MIT text. Also stated in `setup.py` (`license='MIT'`) and PyPI metadata (`license: MIT`). |
| Python support (declared) | `python_requires='>=3.6'`; classifiers list 3.6–3.13 |
| Dependencies (declared) | **Exactly one: `pandas>=0.24.2`** (`requirements.txt`, `setup.py`, PyPI `requires_dist`). No other runtime dependency. |
| PyPI | `parsipy==0.1`, not yanked. Wheel `parsipy-0.1-py3-none-any.whl`, 129,936 bytes, SHA-256 `68efa712c924475e6f72a5bd8c773f8419c05a0df0780dd621a5c5c3ac5b0e76`. sdist `parsipy-0.1.tar.gz`, 130,836 bytes, SHA-256 `92fc48f20d9ba7e8c34c477774bc471143265eb492e1187c024731673fc5e5ca`. Owners on PyPI: `s.haghighi`, `sadrasabouri`. |
| Repo contents | 11 Python files in `parsipy/` (+ 4 bundled data files), `setup.py`, `requirements.txt`, `dev-requirements.txt`, `README.md`, `CHANGELOG.md`, `LICENSE`, `AUTHORS.md`, `SECURITY.md`, `.github/` (CI + issue templates), `otherfiles/` (donation.png, requirements-splitter.py, version_check.py). **No `tests/` directory, no test files of any kind, no example scripts.** CI (`test.yml`) runs only lint/static checks (vulture, bandit, pydocstyle) + version check across Python 3.6–3.13 on ubuntu-20.04 / windows-2022 / macOS-13. `dev-requirements.txt` lists pytest/pytest-cov but nothing ever invokes them. `parsipy/__main__.py` is a stub (`pass`) — there is no CLI. |

**Page-number discrepancy (minor, for citation):** the ACL Anthology landing page lists the paper as pages **137–149**, but the PDF footer says pages **238–250**. Cite by Anthology ID (2025.alp-1.17), not page numbers.

---

## 3. Paper summary — claims vs. evidence

The paper was read in full (abstract, §§1–9, Appendices A–B, references). Authors: Farhan Farsi (Amirkabir), Parnian Fazel (Univ. of Tehran), Sepand Haghighi (OpenSciLab), Sadra Sabouri (USC), Farzaneh Goshtasb & Nadia Hajipour (IHCS), Ehsaneddin Asgari (QCRI), Hossein Sameti (Sharif).

### 3.1 What the paper claims (§§1, 4)

- "The first NLP toolkit in Python specifically designed for Parsig (Middle Persian)."
- Modules: **tokenization, lemmatization, POS tagging, phoneme-to-transliteration (P2T) conversion, and word embedding** (abstract + §4).
- Input is **phonetic (transcribed) form**, because Book Pahlavi has no standard Unicode encoding (§4). Transliteration is a middle form convertible to Book Pahlavi characters.
- POS tagger: **three models** — HMM+Viterbi, logistic regression, random forest (§1, §4.2, §6.3).
- P2T: **rule-based and LSTM** models (§1, §4.2).
- Tokenizer: **SentencePiece unigram language model, vocabulary 40,000** (§4.2).
- Embeddings: **FastText, GloVe, Word2Vec** integration (§4.1).
- Transliteration → Book Pahlavi: an enhanced font set + a Windows executable converter; font "included in the supplementary materials" (§4.3).
- Future work promised: open-sourcing training code; Pymilo model transport (§7).

### 3.2 What the paper demonstrates (§§5–6) — the evaluation

Dataset: the **Pārsīg Database** (parsigdatabase.com; the same source as Phase 1 Tier 1 #5 — NOT bundled with ParsiPy). 120 documents, **93,518 words, 8,839 unique tokens, 4,641 distinct lemmas**; each entry annotated with lemma, POS, transliteration, plus English and Persian translations. Evaluation texts drawn from Jamasp-Asana (1913), Dhabhar (1930), Anklesaria & Modi (1913), Anklesaria (1935). Train/test split: 10% held out for POS; LR/RF tuned with 10-fold cross-validation.

| Module | Metric (paper, §6) | Result |
|---|---|---|
| P2T rule-based | WER / CER | **29.764% / 13.525%** |
| P2T LSTM | WER / CER | 31.009% / 22.125% (rule-based beats LSTM) |
| Lemmatizer | Accuracy | **0.894** |
| POS HMM+Viterbi | Accuracy / F1 macro | 0.98319 / 0.74465 (precision micro 0.89071, recall macro 0.70933) |
| POS Logistic Regression | Accuracy / F1 macro | 0.98984 / 0.8213 |
| POS Random Forest | Accuracy / F1 macro | **0.98874 / 0.84832** (best F1) |
| Tokenizer | — | **No metric reported.** No evaluation of any kind. |
| Word embeddings | — | **No metric reported, no evaluation of any kind.** §4.1 only describes the idea. |

Notes on the numbers:
- POS accuracy (~0.98) is inflated by class imbalance (most tokens are nouns/verbs); the macro-F1 values (0.74–0.85) are the honest figures. Per-class F1 for the RF model (Table 4) is weakest for PART (0.78) and "Unknown" (0.36); for HMM+Viterbi (Table 5, Appendix B) PART F1 is 0.0 and PRON recall 0.58.
- The paper's own headline example sentence is from *Andarz ī Ādurpād ī Māraspandān*: "ān uzīd frāmōš kun ud ān nē mad ēstēd rāy tēmār bēš ma bar" ("Forget what is gone and do not worry about what has not yet come").
- The paper promises "we will open-source the training code" (§7) — as of the cloned HEAD, **no training code is in the repo**.

### 3.3 Claims vs. evidence — verdict table

| Paper claim | Evidence in paper | Present in shipped v0.1 code? |
|---|---|---|
| Tokenization (SentencePiece unigram, 40k vocab) | No evaluation | **NO** — see §4.1 |
| Lemmatization (rule-based, 89.4% acc.) | Yes, accuracy 0.894 on Pārsīg DB | Yes (rule-based, see §4.2) |
| POS tagging, 3 models (HMM, LR, RF) | Yes, full metrics for all three | **PARTIAL — HMM/Viterbi only**; LR and RF absent |
| P2T rule-based (WER 29.8%) | Yes | Yes (rule-based) |
| P2T LSTM | Yes (worse than rule-based) | **NO** — no model, no code |
| Word embeddings (FastText/GloVe/Word2Vec) | **No evaluation at all** | **NO — no embedding module exists in the code** |
| Transliteration → Book Pahlavi | Described (§4.3); font "in supplementary materials" | **NO in the Python package** — only a Windows .exe + font via a Google Drive link in the README |
| Training code open-sourced | Promised as future work (§7) | No |

**Headline finding (proven by reading the code, no execution needed): the shipped v0.1 implements roughly half of what the paper claims.** The abstract's "word embedding" and the "three POS models" / "LSTM P2T" / "SentencePiece tokenizer" claims describe the paper's experiments, not the released package.

---

## 4. Code audit (static — every file read)

### 4.1 Architecture

Entry point: `parsipy.pipeline(sentence, tasks)` with `Task` enum (`TOKENIZER`, `LEMMA`, `POS`, `P2T`). Each task is an independent `run(sentence)` function. Input: a Python `str` in **phonetic transcription** (Latin letters with macrons, e.g. `ā ē ī ō š č`). Output: a dict keyed by task name, each a list of per-token dicts (formats in §5).

### 4.2 Tokenizer (`tokenizer.py`) — NOT what the paper describes

- Implementation: `preprocess()` replaces `-` with space and strips `* (w) [ ] < >`; `run()` is a plain **`sentence.split()`** (whitespace split) returning `[{"id": i, "text": word}]`.
- **No SentencePiece, no subword model, no vocabulary file.** There is no `sentencepiece` dependency and no model file in the repo. The paper's §4.2 SentencePiece claim is not reflected in the shipped code.
- Consequence for our corpus work: tokenization is trivially correct on clean space-separated transcription (it cannot fail at splitting), but it does nothing about enclitics, hyphenated compounds (it splits them), editorial brackets (it silently deletes them), or any real segmentation problem. Quality verdict: **works (trivially) — but only because it does almost nothing. UNVERIFIED by execution; predicted from code.**

### 4.3 Lemmatizer / word stemmer (`word_stemmer.py`, `data.py`)

- Rule-based affix stripping (BFS): strips known prefixes (8: `a, an, abē, duš, ham, hām, hu, jud`) and postfixes (~40: `am, ēd, ēnd, ag, āg, agān, an, ān, ānag, ār, āwand, bān, bad/bed, dān, ēn, endag, estān, gāh, gānag, gar, gār, gēn, īg, īgān, īh, īha, īhā, išn, išt, īzag, om, mand, ōmand, rōn, tar, dar, dār, tom, dom, war, wār, zār, īd`) until the remaining stem is found in `roots.json` (3,305 entries). If nothing matches, the word itself is returned as its own stem.
- Note the mismatch: the paper's dataset has 4,641 distinct lemmas, but the shipped `roots.json` has only **3,305** entries — the shipped lexicon is a subset of the paper's data. `stems.csv` has 6,924 stem→transliteration rows.
- `roots.json` contains multi-word entries (e.g. `"hašt dah"`, `"har kas"`, `"andar zamān"`) that a single-word lookup can never match — dead entries.
- **Static bug spotted (read from source, not executed):** in `p2t.py::oov_transliterate`, the `first_letter` flag is never set to `False`, so the `else` branch (word-medial character mapping) is dead code — every character uses the word-initial mapping. Also, any character not in `TRANSLITERATION_TO_TRANSCRIPTION_RULES` (e.g. `q`, `v`, `θ`) raises `KeyError` — there is no fallback. This affects only out-of-vocabulary words in the P2T path.
- Also note: `word_stemmer.run` and `p2t.run` split on raw whitespace **without** the tokenizer's `preprocess()` cleaning, so a hyphenated or bracketed token is looked up verbatim and will usually miss the lexicon.
- Quality verdict: **UNVERIFIED by execution.** From code + paper: expected to work for in-lexicon words (paper: 89.4% accuracy on their own database) and to silently pass through OOV words unchanged. The lexicon is small (3.3k roots) relative to real MP vocabulary, so OOV pass-through will be common on unseen texts (e.g. TITUS).

### 4.4 POS tagger (`pos_tagger.py`)

- Only model shipped: `POSTaggerRuleBased` — HMM with Viterbi decoding over bundled `emission.csv` (7,260 word rows × 13 tags + `<S>`) and `transition.csv` (14×14 tag transitions). Hard rule: any word ending in `īhā` is tagged ADV. Unknown words get smoothing constant 0.0001 (paper §6.3 says 0.001 — small code/paper drift).
- Tagset (12 + Unknown): N, ADJ, DET, V, ADV, PRON, PREP, POST, CONJ, EZ, NUM, PART (+ Unknown in the emission table).
- `POSTaggerModel` enum contains **only `RULE_BASED`**; the `else: pass` branches for any other model return `None`. **Logistic regression and random forest — the paper's best models (F1 0.82 / 0.85 vs HMM 0.74) — are not in the package**, and there is no scikit-learn dependency and no serialized model file.
- Quality verdict: **UNVERIFIED by execution.** From code + paper: the shipped HMM is the paper's *weakest* POS model (macro-F1 0.745); expect frequent errors on rarer classes (PART, PRON) and on OOV words (smoothing makes them follow the most likely transition, which biases toward N/V).

### 4.5 P2T — phoneme-to-transliteration (`p2t.py`)

- Dictionary lookup: stem → transliteration via `stems.csv` (6,924 rows), with prefix/postfix transliterations prepended/appended from hardcoded maps. OOV stems fall back to the character map in `oov_transliterate` (with the bugs noted in §4.3).
- Huzwāreš (Aramaeogram) forms are returned in capitals (e.g. `ān` → `ZK`, `ud` → `W`, `nē` → `LA`) — this is the correct scholarly behaviour for transliteration.
- Quality verdict: **UNVERIFIED by execution.** From code + paper: expect ~30% word error rate on unseen text (paper's own WER 29.764% on their own database — i.e. roughly 3 in 10 words wrong even in-domain). No LSTM model ships despite the paper evaluating one.
- **Transliteration → Book Pahlavi is NOT in the Python package.** README §P2T points to a Windows `.exe` + font on Google Drive (`drive.google.com/drive/folders/1hja6fXt9zZHBs1Hf8YFZl8utygVqbsyd`). That link was not downloaded or executed (Windows-only binary from a Drive folder — unverifiable from here, and outside the scope of a Python-tool test). The paper's claim that the font is "included in the supplementary materials" does not correspond to anything in the repo or on the ACL page (no supplementary files listed).

### 4.6 Word embeddings — ABSENT

- There is **no embedding module** anywhere in the package: no `embedding*.py`, no gensim/fasttext dependency, no vector file, no mention of "embed" in any source file. The paper's §4.1 (FastText/GloVe/Word2Vec) and the abstract's "word embedding" claim have **no counterpart in v0.1**. Verdict: **FAILS (not shipped)** — proven by full file listing + full source read, no execution needed.

---

## 5. Input / output formats (from source code + README; NOT observed at runtime)

All tasks take `sentence: str` in **phonetic transcription** (Latin + macrons). There is no support for Pahlavi script input, no file input, no batch API, no CLI.

| Task | Input | Output (list of dicts) | Example (from README — authors' documented output, NOT observed by me) |
|---|---|---|---|
| TOKENIZER | `"ān uzīd frāmōš kun ..."` | `[{"id": 0, "text": "ān"}, ...]` | `{"id": 0, "text": "ān"}, {"id": 1, "text": "uzīd"}, ...` (14 tokens) |
| LEMMA | same | `[{"text": w, "stem": s}]` | `ēstēd` → `{"stem": "ēst", "text": "ēstēd"}`; all other words unchanged |
| POS | same | `[{"text": w, "POS": tag}]` | `ān`→DET, `uzīd`→N *(README)* — but the paper (§4.2) tags `uzīd`→**V** and says "the word uzīd, which means go, should be tagged as a verb". README and paper disagree; actual runtime output UNVERIFIED |
| P2T | same | `[{"text": w, "transliteration": t}]` | `ān`→`ZK`, `kun`→`OḆYDWNt͟y` *(README)* vs `O.BYDWNty` *(paper)*; `bar`→`YḆLWN` *(README)* vs `Y.BLWN` *(paper)* — README/paper transliteration renderings differ in diacritic placement |
| Embeddings | — | — | **Does not exist in v0.1** |
| Translit. → Book Pahlavi | — | — | **Not in Python package**; Windows .exe + font on Google Drive only |

Pipeline call (README):
```python
from parsipy import pipeline, Task
result = pipeline(sentence='ān uzīd frāmōš kun ud ān nē mad ēstēd rāy tēmār bēš ma bar',
                  tasks=[Task.TOKENIZER, Task.LEMMA, Task.POS, Task.P2T])
```
Returns a dict keyed `"tokenizer"`, `"lemma"`, `"POS"`, `"P2T"`.

**README vs paper output-key drift (verified by reading both):** README lemma output uses key `"stem"`; the paper (§4.2) shows key `"lemma"`. README P2T uses key `"transliteration"`; the paper shows `"translite"`. The **code** (`word_stemmer.run`, `p2t.run`) returns `"stem"` and `"transliteration"` — i.e. the code matches the README, not the paper. The paper's printed outputs do not match the shipped code's output keys.

---

## 6. Bundled data / model files (measured, not downloaded separately)

All four data files ship inside the package (`parsipy/files/`), i.e. inside the 129,936-byte wheel. No separate model download is needed or offered. No embedding vectors exist.

| File | Size (bytes) | SHA-256 | Contents |
|---|---|---|---|
| `parsipy/files/roots.json` | 63,399 | `8bedae050861b80ffcc4aaf9be130e34712a0c701619f1df6e84bf4b214aee39` | 3,305 root entries (JSON `{"data": [...]}`) |
| `parsipy/files/stems.csv` | 109,156 | `a677f349da4ca7879041b46f8d4c538a172b41b77b496b5d5bff4024029a3235` | 6,924 stem→transliteration rows (`stem,stem_translit`; e.g. `pad,PWN`, `nām,ŠM`, `šāh,šh`) |
| `parsipy/files/emission.csv` | 681,444 | `e3b6bdc2748a78341d9626f66b17ad30a0e27ac0465bc85a1bdbdbf2a0fcf2eb` | 7,260 word rows × 13 tags + `<S>` (HMM emission probs) |
| `parsipy/files/transition.csv` | 2,447 | `64edadf0409340085b57c0d3ab8c1933d8c52d4f8c095921d924492905765cb3` | 14×14 tag-transition matrix |
| **Total bundled data** | **~856 KB** | — | — |

License of the data files: no separate license statement; they ship under the repo's MIT license (same package). Provenance: derived from the Pārsīg Database (120 docs / 93,518 words per the paper) — but the **Pārsīg Database itself is not included** and its full text is not redistributable from here; only these derived tables ship.

---

## 7. Install log

**BLOCKED — not attempted.** The runtime execution-risk check (see §1) prohibited `pip install` / venv creation with this code. What can be stated without installing:

- Declared install surface is minimal: one dependency (`pandas>=0.24.2`), `python_requires>=3.6`, pure-Python package, no build step, no OS-specific code. `pip install parsipy==0.1` from PyPI (wheel, 129,936 bytes, hashes in §2) is the expected path; `pip install .` from source is the alternative. The CI workflow installs on ubuntu-20.04 / windows-2022 / macOS-13 for Python 3.6–3.13, which suggests installation is routine — but that is the project's own CI claim, not a result observed here.
- Host Python available for the follow-up run: Python 3.12.3, pip 24.0 (checked 2026-12-02).
- **No venv was created** (`~/workspace/venvs/parsipy` does not exist yet) — creating it is part of the blocked follow-up.
- No dependency versions were installed, so none can be recorded.

---

## 8. Live test results

**NONE — blocked (see §1).** No Middle Persian sentence was run through any feature by me. No verbatim observed outputs exist.

Prepared for the follow-up run (in `test_outputs/`):

- `test_inputs.txt` — 3 real MP sentences with sources: (1) the paper's own *Andarz* example (14 tokens, with the authors' documented outputs in `expected_outputs_from_readme.md` for comparison); (2) the paper's Fig. 2 sentence "frazaft pad drōd šādīh" (with its documented POS/transliteration); (3) the opening of *Ayādgār ī Zarērān* as verified in Phase 1 from TITUS ("pad nām ī dādār ohrmazd" — first words only; full passage to be pulled from TITUS chunk `jamas001.htm` at run time).
- `run_parsipy_tests.py` — ready-to-run script: creates the venv path, installs `parsipy==0.1`, runs the pipeline on all 3 sentences, dumps JSON outputs to `observed_outputs/`, and prints a comparison against the README-documented outputs (including the `uzīd` N-vs-V discrepancy and the `kun`/`bar` transliteration rendering differences).
- `expected_outputs_from_readme.md` — the README's documented outputs, verbatim, labelled as **authors' claims, not observations**.

Predicted (not observed) quality notes for the follow-up to check:
- Tokenizer: will split on whitespace; expect exact match with README on clean input.
- Lemma: expect `ēstēd`→`ēst`; OOV words (e.g. `dādār`, `ohrmazd`, `zarērān` if absent from `roots.json`) will pass through unchanged — check `roots.json`/`stems.csv` membership first.
- POS: expect the HMM to tag `uzīd` as N or V (README vs paper disagree — the run settles it); expect errors on rare classes.
- P2T: expect Huzwāreš capitals for in-lexicon words; expect `KeyError` risk on OOV words containing characters outside the mapping (e.g. `q`, `v`) — the run should test one such word deliberately.

---

## 9. Tests / examples / scripts in the repo

- **Tests: none.** No `tests/` directory, no `test_*.py`, no pytest/unittest invocation anywhere. CI runs lint only (vulture, bandit, pydocstyle) + a version check.
- **Example scripts: none.** The only usage example is the README's `pipeline(...)` snippet (also on PyPI).
- **Model/data files:** the four CSV/JSON tables in §6 only. No SentencePiece model, no LSTM weights, no sklearn models, no embedding vectors, no font, no `.exe`.
- **Other:** `otherfiles/requirements-splitter.py`, `otherfiles/version_check.py` (dev tooling only).

---

## 10. Verdicts

| Item | Verdict |
|---|---|
| License | **Confirmed MIT** (LICENSE file + setup.py + PyPI) |
| Install (clean `pip install`) | **UNVERIFIED (blocked, not failed)** — declared surface is trivial (1 dep, pure Python); CI claims multi-platform installs; needs the go-ahead run |
| Tokenization | **UNVERIFIED by execution; code is a whitespace split, NOT the paper's SentencePiece model** — the paper's tokenizer claim does not match the shipped code |
| Lemmatization | **UNVERIFIED by execution; plausible** — rule-based, 3,305-root lexicon; paper reports 0.894 accuracy on its own database |
| POS tagging | **UNVERIFIED by execution; PARTIAL by design** — only the weakest of the paper's three models (HMM, macro-F1 0.745) ships; LR/RF absent |
| Phoneme→transliteration (P2T) | **UNVERIFIED by execution; PARTIAL by design** — rule-based only (paper WER 29.8%); LSTM absent; static bugs in the OOV path (§4.3) |
| Word embeddings | **FAILS — not shipped** (no module, no vectors, no evaluation in the paper either) |
| Transliteration→Book Pahlavi | **UNVERIFIED / not in package** — Windows .exe + font via Google Drive only; no source, no license stated for that binary |
| Test suite / examples | **FAILS — none exist** |
| Overall usefulness for the corpus project | **Limited, conditional.** As a Python helper it can (in principle) tokenize/lemmatize/POS-tag/P2T phonetic MP text with a small built-in lexicon, under MIT. It is **not** a corpus, **not** a source of MP text, and **not** a validated pipeline: the shipped code is a subset of the paper, the paper's own error rates are high (P2T ~30% WER; POS macro-F1 0.74 for the shipped model), the lexicon (3.3k roots) is small, and input must already be phonetic transcription — it cannot read Pahlavi script or TITUS/MPCD HTML. Any use in the corpus pipeline would need independent validation on our own texts (the prepared follow-up run) and should treat its POS/P2T output as a noisy first pass, not ground truth. |

## 11. What remains unverified and why

1. **Whether it installs cleanly** (venv + `pip install parsipy==0.1` + import) — blocked by the execution-risk check (§1). Needs explicit go-ahead.
2. **Whether each feature actually runs and what it outputs on real MP text** (TITUS *Ayādgār* opening; the paper's *Andarz* sentence) — same block. Inputs + runner script prepared in `test_outputs/`.
3. **Quality judgement against known text** — cannot be honestly made without observed outputs; §4 gives code-based predictions only.
4. **The Google Drive .exe + font** (transliteration→Book Pahlavi) — Windows-only binary, not in the repo, not downloaded, no license/version info; verifying it needs a Windows host and a decision about running an unsigned third-party binary.
5. **Whether the LR/RF POS models or LSTM P2T or embeddings exist anywhere else** (e.g. a `dev` branch or a separate repo) — only `main` (v0.1, shallow clone) was inspected; the paper promises training code "will" be open-sourced, which had not happened in the inspected tree.
6. **The Pārsīg Database itself** (the paper's 120-doc / 93,518-word training data) — not bundled with ParsiPy; it is a separate Tier 1 source with its own Phase 2 work.

## 12. Sources consulted

- Paper (full text): https://aclanthology.org/2025.alp-1.17.pdf (13 pp., read 2026-12-02)
- Repo (shallow clone, HEAD at 2026-12-02): https://github.com/openscilab/parsipy — README.md, LICENSE, setup.py, requirements.txt, dev-requirements.txt, CHANGELOG.md, AUTHORS.md, .github/workflows/test.yml, .github/workflows/publish_pypi.yml, parsipy/*.py (all 8 modules), parsipy/files/* (4 data files, measured + hashed)
- PyPI metadata: https://pypi.org/pypi/parsipy/json (version 0.1, wheel/sdist hashes, 2025-03-21)
- Phase 1 inventory: `~/workspace/Sasanian_Middle_Persian_Corpus/01_Source_Inventory/source_evaluation.md` §16 (repo-level facts only; the Phase 1 ParsiPy investigator stalled with no result)
- TITUS *Ayādgār ī Zarērān* opening ("pad nām ī dādār ohrmazd") as verified in Phase 1 (chunk `jamas001.htm`, 243,892 bytes, 119 sentences)
