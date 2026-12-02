# MIRTEXT ↔ TITUS overlap — verified by coordinator (2026-12-02)

## Method
- Downloaded MIRTEXT HTML (turfan.bbaw.de/dta/mirtext/wmirtext.html, 2,255,770 B) to work/wmirtext.html.
- TITUS mirma/manre words are Latin transliteration (NOT Manichaean Unicode):
  mimptl anchors use U+055A (՚) for aleph, U+0559 (ՙ) for ayin, š/ẅ/ṯ, ܀ paragraph marks.
- 8-word shingle test (normalized: strip diacritics/aleph/ayin, fold long vowels)
  gave only 8.4% overlap — UNRELIABLE: my MIRTEXT line parser overcounted
  (91k raw words vs child's verified 29,720 refined MP words; language-tag
  attribution in the flat HTML is messy), and 8-word shingles are brittle to
  editorial differences (lacuna reconstructions, punctuation, segmentation).

## Decisive verbatim check (M3 — Mani's last audience)
MIRTEXT M3/R/1-3: "ʾmd kš ʾn nwhzʾdg / ʿyg trkwmʾn ʾwd kwštyẖ / d(h.)r ʾwd ʾbzxyʾ ʿy pʾrsyg"
- TITUS mirma_mirma405.htm: "՚md kš ՚n nwhz՚dg ... ʙyg trkwm՚n ʾwd kwštyẖ ... d(xy)r ʾwd ʾbzxyʾ ʙy pʾrsyg" — SAME text, same line breaks.
- TITUS manre_manre012.htm: same text + transcription layer.
CONCLUSION: MIRTEXT's published Berlin texts ARE inside TITUS mirma/manre.
MIRTEXT is largely a SUBSET (published texts), not an addition.

## Budget consequence (dedup rule for the Manichaean subcorpus)
- Do NOT add MIRTEXT 29,720 + TITUS mirma/manre 85,040. They overlap heavily.
- Verified language-separated Manichaean MP: MIRTEXT 29,720 + serms 1,858 = 31,578 words.
- MIRTEXT's own measured language split (published texts): MP 29,720 / (MP 29,720 + Parthian ~38,500 + Sogdian ~3,450) ≈ 41% MP.
- Planning estimate (basis stated): apply 41% to TITUS mirma+manre mixed total
  (~81,500 words after manre↔mirma dedup) → ~33,400 Manichaean MP words total,
  which INCLUDES most of MIRTEXT's 29,720. Additional beyond MIRTEXT ≈ 3,700 words.
- Genuinely new in MIRTEXT vs TITUS: Salemann (St. Petersburg) + Otani texts — unquantified, likely small.
- Overlap scripts: work/overlap_mirtext_titus.py (shingle test), work/wmirtext.html (source file).
