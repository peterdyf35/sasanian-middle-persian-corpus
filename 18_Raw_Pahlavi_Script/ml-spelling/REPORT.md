# ML spelling dataset v1 — KOSH/MPCD (M evidence)

Source: KOSH/MPCD dictionary API, full dump 2026-12-02 (903 entries with M evidence in work/kosh-all.xml).
Gold = `<trcEvid><lang>M</lang>` spelling, not the JSON `trl` field (different convention: tooth as t, waw as l, stress mark).

- raw M pairs: 903
- dropped: {'variant_mismatch': 101, 'editorial_marks': 14, 'parens': 45, 'dup_trc': 11}
- clean pairs: 899 (train 809, test 90, seed 42)

## Baselines (test set, sign-sequence exact match)

- lexicon: 1/90 correct (1.1%); in lexicon: 1/90
- heuristic (auto mode): 17/90 exact (18.9%)

## Failure examples (first 20)

- `abrēšom` gold `ʾbryšwm` — heur=ALEPH-HETH+BETH+WAW-NUN-AYIN-RESH+SHIN+MEM-QOPH gold=ALEPH-HETH+BETH+WAW-NUN-AYIN-RESH+TOOTH+SHIN+WAW-NUN-AYIN-RESH+MEM-QOPH
- `abzār` gold `ʾbcʾr` — heur=ALEPH-HETH+BETH+ZAYIN+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+BETH+SADHE+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `ādur` gold `ʾdwr` — heur=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `afsōn` gold `ʾpswn` — heur=ALEPH-HETH+PE+SAMEKH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+PE+SAMEKH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `ahanūz` gold `ʾhnwn-c` — heur=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+ZAYIN gold=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH~SADHE
- `ahrāftan` gold `ʾhrʾptn` — heur=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+PE+TAW+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+ALEPH-HETH+PE+TAW+WAW-NUN-AYIN-RESH
- `arzān` gold `ʾrzʾn` — heur=ALEPH-HETH+WAW-NUN-AYIN-RESH+ZAYIN+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+WAW-NUN-AYIN-RESH+ZAYIN+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `astōdān` gold `ʾstwdʾn` — heur=ALEPH-HETH+SAMEKH+TAW+TOOTH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+SAMEKH+TAW+WAW-NUN-AYIN-RESH+TOOTH+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `awištāftan` gold `ʾwyštʾb-` — heur=ALEPH-HETH+WAW-NUN-AYIN-RESH+SHIN+TAW+PE+TAW+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH+SHIN+TAW+ALEPH-HETH+BETH-
- `-bed` gold `-byd` — heur=-BETH+TOOTH gold=-BETH+TOOTH+TOOTH
- `brīdan` gold `bryd` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH+WAW-NUN-AYIN-RESH gold=BETH+WAW-NUN-AYIN-RESH+TOOTH+TOOTH
- `brūg` gold `brwg` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH gold=BETH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
- `burd` gold `bwrd` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH gold=BETH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
- `dīdan` gold `dydn` — heur=TOOTH+TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+TOOTH+TOOTH+WAW-NUN-AYIN-RESH
- `dō` gold `dw` — heur=TOOTH gold=TOOTH+WAW-NUN-AYIN-RESH
- `drō` gold `drw` — heur=TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `dūr` gold `dwr` — heur=TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `duz` gold `dwz` — heur=TOOTH+ZAYIN gold=TOOTH+WAW-NUN-AYIN-RESH+ZAYIN
- `ēr-kaš` gold `ʾyrkš` — heur=TOOTH+WAW-NUN-AYIN-RESH~KAPH+SHIN gold=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH+KAPH+SHIN
- `frōd` gold `prwd` — heur=PE+WAW-NUN-AYIN-RESH+TOOTH gold=PE+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
