# Expected outputs — AUTHORS' DOCUMENTED outputs, NOT observed
# Source: README.md of openscilab/parsipy v0.1 (identical text on PyPI).
# These are what the authors claim `pipeline(...)` returns for Sentence 1.
# They are recorded here ONLY as a comparison baseline for the follow-up
# live run. Nothing in this file was produced by running ParsiPy.
#
# Input sentence:
#   ān uzīd frāmōš kun ud ān nē mad ēstēd rāy tēmār bēš ma bar
#
# Call (README):
#   from parsipy import pipeline, Task
#   result = pipeline(sentence='ān uzīd frāmōš kun ud ān nē mad ēstēd rāy tēmār bēš ma bar',
#                     tasks=[Task.TOKENIZER, Task.LEMMA, Task.POS, Task.P2T])

## tokenizer (README)
[{"id": 0, "text": "ān"}, {"id": 1, "text": "uzīd"}, {"id": 2, "text": "frāmōš"},
 {"id": 3, "text": "kun"}, {"id": 4, "text": "ud"}, {"id": 5, "text": "ān"},
 {"id": 6, "text": "nē"}, {"id": 7, "text": "mad"}, {"id": 8, "text": "ēstēd"},
 {"id": 9, "text": "rāy"}, {"id": 10, "text": "tēmār"}, {"id": 11, "text": "bēš"},
 {"id": 12, "text": "ma"}, {"id": 13, "text": "bar"}]

## lemma (README) — note key is "stem", NOT "lemma" as printed in the paper §4.2
[{"stem": "ān", "text": "ān"}, {"stem": "uzīd", "text": "uzīd"},
 {"stem": "frāmōš", "text": "frāmōš"}, {"stem": "kun", "text": "kun"},
 {"stem": "ud", "text": "ud"}, {"stem": "ān", "text": "ān"},
 {"stem": "nē", "text": "nē"}, {"stem": "mad", "text": "mad"},
 {"stem": "ēst", "text": "ēstēd"}, {"stem": "rāy", "text": "rāy"},
 {"stem": "tēmār", "text": "tēmār"}, {"stem": "bēš", "text": "bēš"},
 {"stem": "ma", "text": "ma"}, {"stem": "bar", "text": "bar"}]

## POS (README)
[{"POS": "DET", "text": "ān"}, {"POS": "N", "text": "uzīd"},
 {"POS": "N", "text": "frāmōš"}, {"POS": "V", "text": "kun"},
 {"POS": "CONJ", "text": "ud"}, {"POS": "DET", "text": "ān"},
 {"POS": "ADV", "text": "nē"}, {"POS": "V", "text": "mad"},
 {"POS": "V", "text": "ēstēd"}, {"POS": "POST", "text": "rāy"},
 {"POS": "N", "text": "tēmār"}, {"POS": "N", "text": "bēš"},
 {"POS": "ADV", "text": "ma"}, {"POS": "N", "text": "bar"}]
# DISCREPANCY: the paper (§4.2) tags "uzīd" as V ("the word uzīd, which means
# go, should be tagged as a verb"), while the README tags it N. The live run
# settles which one the shipped code actually produces.

## P2T (README) — note key is "transliteration", NOT "translite" as in the paper
[{"text": "ān", "transliteration": "ZK"},
 {"text": "uzīd", "transliteration": "ʾwcyt"},
 {"text": "frāmōš", "transliteration": "plʾmwš"},
 {"text": "kun", "transliteration": "OḆYDWNt͟y"},
 {"text": "ud", "transliteration": "W"},
 {"text": "ān", "transliteration": "ZK"},
 {"text": "nē", "transliteration": "LA"},
 {"text": "mad", "transliteration": "mt"},
 {"text": "ēstēd", "transliteration": "YKOYMWyt'"},
 {"text": "rāy", "transliteration": "lʾd"},
 {"text": "tēmār", "transliteration": "tymʾl"},
 {"text": "bēš", "transliteration": "byš"},
 {"text": "ma", "transliteration": "AL"},
 {"text": "bar", "transliteration": "YḆLWN"}]
# DISCREPANCY: the paper prints kun -> "O.BYDWNty" and bar -> "Y.BLWN"
# (different diacritic placement from the README's "OḆYDWNt͟y" / "YḆLWN").
# The live run settles which rendering the shipped code produces.

## Sentence 2 documented outputs (paper Fig. 2 only — partial)
# Input: frazaft pad drōd šādīh
# POS (paper Fig. 2): frazaft=V, pad=PREP, drōd=N, šādīh=N
# P2T (paper Fig. 2): pad -> PWN, drōd -> ŠRM, šādīh -> šʾtyh
# (frazaft's transliteration is rendered unclearly in the PDF as "plcpt")
