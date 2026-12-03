# Graph Report - unified-graph-stage  (2026-12-03)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 343 nodes · 705 edges · 15 communities (12 shown, 3 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 12 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- __init__.py
- train_seq2seq_v3.py
- translit_to_book_pahlavi.py
- json
- unified_convert.py
- train_seq2seq_v2.py
- run
- train_seq2seq.py
- render_svg.py
- sys
- crosscheck_vyshantha.py
- transliterate.js
- pathlib

## God Nodes (most connected - your core abstractions)
1. `main()` - 16 edges
2. `main()` - 12 edges
3. `TestUnified` - 11 edges
4. `main()` - 11 edges
5. `run()` - 11 edges
6. `convert_text_ex()` - 10 edges
7. `signs_batched()` - 10 edges
8. `Decoder` - 9 edges
9. `encode()` - 9 edges
10. `main()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `POSTagger` --uses--> `POSTaggerModel`  [INFERRED]
  parsipy/pos_tagger.py → parsipy/params.py
- `pipeline()` --uses--> `Task`  [INFERRED]
  parsipy/pipeline.py → parsipy/params.py
- `check_properties()` --uses--> `ConversionError`  [INFERRED]
  converter/test_converter.py → converter/translit_to_book_pahlavi.py
- `hybrid()` --calls--> `signs_batched()`  [EXTRACTED]
  ml-spelling/ensemble_eval.py → ml-spelling/train_seq2seq_v3.py
- `score()` --calls--> `signs_batched()`  [EXTRACTED]
  ml-spelling/ensemble_eval.py → ml-spelling/train_seq2seq_v3.py

## Import Cycles
- None detected.

## Communities (15 total, 3 thin omitted)

### Community 0 - "__init__.py"
Cohesion: 0.07
Nodes (15): get_data_path(), get_transliteration(), oov_transliterate(), run(), POSTaggerModel, Task, pipeline(), POSTagger (+7 more)

### Community 1 - "train_seq2seq_v3.py"
Cohesion: 0.11
Nodes (24): load_model(), main(), ensemble_predict(), hybrid(), score(), main(), beam_decode(), beam_decode_lp() (+16 more)

### Community 2 - "translit_to_book_pahlavi.py"
Cohesion: 0.09
Nodes (25): check_font(), check_golden(), check_properties(), _cps(), _find_font(), main(), ConversionError, _convert_part() (+17 more)

### Community 3 - "json"
Cohesion: 0.09
Nodes (13): signs_of(), align_variants(), main(), split_vars(), clean_trc(), convert_trl(), explainable(), norm_het() (+5 more)

### Community 4 - "unified_convert.py"
Cohesion: 0.11
Nodes (18): build_parser(), find_unknown_chars(), known_characters(), load_lexicon_words(), load_mapping(), main(), ml_rewrite(), read_input() (+10 more)

### Community 5 - "train_seq2seq_v2.py"
Cohesion: 0.19
Nodes (13): load_model(), main(), beam_decode(), build_vocab(), Decoder, encode(), Encoder, evaluate() (+5 more)

### Community 7 - "train_seq2seq.py"
Cohesion: 0.17
Nodes (10): build_vocab(), Decoder, encode(), Encoder, evaluate(), greedy_decode(), load_rows(), main() (+2 more)

### Community 8 - "render_svg.py"
Cohesion: 0.18
Nodes (5): glyph_bowl_center_x(), glyph_path_and_bounds(), main(), render(), shape()

### Community 9 - "sys"
Cohesion: 0.26
Nodes (8): counts(), run_svg(), test_deterministic(), test_dot_below_baseline_and_clear_of_tail(), test_hakarc_dots(), test_hec_dots(), test_line1_two_dots(), test_no_dot_flag()

### Community 10 - "crosscheck_vyshantha.py"
Cohesion: 0.27
Nodes (8): crosscheck(), daleth_comment_row(), load_ours(), load_vyshantha(), main(), normalise_sign(), render_report(), _sign_id()

### Community 11 - "transliterate.js"
Cohesion: 0.19
Nodes (5): loadAvestan(), loadBookPahlavi(), loadInscriptionalPahlavi(), openTab(), transliterate()

### Community 12 - "pathlib"
Cohesion: 0.19
Nodes (5): beam_decode_lp(), load_lexicon(), main(), run(), signs_batched()

## Knowledge Gaps
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run()` connect `run` to `sys`, `json`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Should `__init__.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07482993197278912 - nodes in this community are weakly interconnected._
- **Why does `TestUnified` connect `run` to `sys`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `train_seq2seq_v3.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10782241014799154 - nodes in this community are weakly interconnected._
- **Should `translit_to_book_pahlavi.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08902439024390243 - nodes in this community are weakly interconnected._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.08677098150782361 - nodes in this community are weakly interconnected._
- **Should `unified_convert.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11290322580645161 - nodes in this community are weakly interconnected._
## Provenance (added by the unified build, 2026-12-03)

- Built with Graphify 0.9.124 (`graphify extract . --code-only`, then
  `graphify cluster-only .`) from a staging copy of 30 code files:
  `unified/` + `converter/` + `svg-renderer/` + `ml-spelling/` +
  `tokenizer/` (train script) + ParsiPy package + Vyshantha
  `transliterate.js`. The staging copy was deleted after the build; the
  raw `transliterate.js` is NOT in this repo and the graph was checked to
  contain no credential string.
- Node provenance per component: see `CONNECTIVITY.md`.
- Verification queries (full results in `CONNECTIVITY.md`):
  1. `graphify query "how does unified_convert reach the converter
     translit_to_book_pahlavi"` — both endpoints found, **no static edge**:
     the link is the subprocess call in `run_converter()`.
  2. `graphify query "how does predict_v3 reach the lexicon"` —
     `predict_v3` imports `load_lexicon` from `train_seq2seq_v3`, which
     reads the converter lexicon and the huzwaresh lexicon.
- Limit: the graph shows static structure only. The pipeline's real wiring
  (subprocess calls) and all data files (mapping, lexicons, checkpoints,
  BPE model) are documented in `CONNECTIVITY.md`, not in the graph.
