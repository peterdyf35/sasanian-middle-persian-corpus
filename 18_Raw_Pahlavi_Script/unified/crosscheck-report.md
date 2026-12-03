# Cross-check: Vyshantha vs converter mapping.json

Comparison is by **sign identity**, not codepoint: Vyshantha's Book output is legacy BIL ASCII (PUA U+F000 + ASCII in the BIL-Pahlavi font), ours is Mehraban Arabic-block codepoints. Only the sign a Latin letter stands for can be compared.

Source: `/home/hatch/workspace/unified-sources-work/vyshantha-mapping.json` (cleaned extraction, MIT, Vyshantha/latinpahlavitransliterate, commit 4961987). Our table: `../converter/mapping.json` (29 consonants).

## Summary

- Book-table entries: **83** (latinToBookPahlavi); single-letter entries with a sign name: **14**.
- Match: **10** · Mismatch: **1** · Vyshantha sign but no entry in ours: **3**.
- Single Latin letters with **no** Vyshantha Book entry carrying a sign name: **23** (`a d e f g i j m n o q r s u v w y š ʿ δ ḥ ṣ ṭ`). (`f` has a table entry but no sign name — it maps to a newline, see Anomalies.)
- Of those, covered by our converter: `d f g j m n q r s v w y š ʿ δ ḥ ṣ ṭ` — this is why `drwd` cannot be converted with the Vyshantha table alone (no single-letter entries for d, g, y, w, n, m, r, s).

Upper/lowercase pairs in Vyshantha are folded for the comparison (our converter is lowercase; an ALL-UPPERCASE word is an Aramaeogram, handled per word). Sign-name spellings are normalised before comparing: the first variant before `/` is used (`SADHE / FINAL PE-SADHE` → `SADHE`), spaces become hyphens (`LIGATURE X1` → `LIGATURE-X1`), and `LAMEKH` is treated as the spelling variant of `LAMEDH`.

## Single-letter comparison

| Latin | Vyshantha sign | Our sign | Verdict |
|---|---|---|---|
| `b` | BETH | BETH | match |
| `c` | SADHE | SADHE | match |
| `h` | ALEPH-HETH | HE | MISMATCH |
| `k` | KAPH | KAPH | match |
| `l` | LAMEDH | LAMEDH | match |
| `p` | PE | PE | match |
| `t` | TAW | TAW | match |
| `x` | LIGATURE-X1 | LIGATURE-X1 | match |
| `z` | ZAYIN | ZAYIN | match |
| `ļ` | HOOKED-LAMEDH | - | ours: no entry |
| `ł` | DESCENDING-STROKED-LAMEDH | - | ours: no entry |
| `ʾ` | ALEPH-HETH | ALEPH-HETH | match |
| `γ` | OLD-KAPH | OLD-KAPH | match |
| `χ` | LIGATURE-X2 | - | ours: no entry |

## Recorded discrepancies (report only — mapping never changed)

### 1. daleth / gimel — jeem vs TOOTH (ain)
Verified in the source itself, header comment of `transliterate.js`:

    R Xn Xf BOOK PAHLAVI LETTER DALETH                            ـج ـجـ جـ ج         d D

The DALETH row shows the jeem glyph (ـج) for `d`/`D`. Our converter maps `d`/`g`/`y` to TOOTH, U+0639 (ain), on the MacKenzie basis (d=g=y share one sign; the mapping.json basis note also says 'BIL tooth=ain'). The comment's own GIMEL and YODH rows show a tooth with diacritics, not jeem — so the comment is internally inconsistent and the jeem reading is NOT adopted. Status: **recorded, mapping unchanged, awaiting a specialist/user decision**.

### 2. `h` — ALEPH-HETH vs HE
Vyshantha maps `h`/`H` to ALEPH-HETH; our converter maps `h` to HE = <mem-qoph, short waw> (U+0645 U+0631). Recorded as a mismatch above; mapping unchanged.

## Anomalies in the Vyshantha table

- `f` maps to a newline (U+000A) — bug/placeholder, no glyph
- empty-string key `""` maps to `.`
- five-letter key `åéìøü` maps to `W`

Other known gaps (from SOURCES.md, not re-derived here): `deepCombiningLetters` (26 entries, 8 duplicate keys, JS last-wins) and `flatCombiningLetters` (40 entries, 14 duplicate keys) cover multi-letter combinations only; the inscriptional table (73 entries) is real Unicode U+10B60 and is a separate script, not Book Pahlavi.

