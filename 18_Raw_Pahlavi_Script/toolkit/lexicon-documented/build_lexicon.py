#!/usr/bin/env python3
"""Build the documented lexicon (lexicon.jsonl + rejected.jsonl).

Sources (read, never modified):
  * ml-spelling/kosh-pairs-v3.jsonl  -- 944 (trc, M spelling, entry_id)
    pairs; the M spelling is the gold attested spelling.
  * ml-spelling/huzwaresh-lexicon.json -- 21 heterogram function words.
  * converter/lexicon.json -- 3 keys (dād, u, ud).
  * ml-spelling/page35-pairs.jsonl -- 30 Madan-print words (p. 35).
  * The user's page-35 report (telegram-bot/media/287167862.md) for
    sentence numbers, the print-vs-modern transliteration map, and the
    three words missing from page35-pairs.jsonl (kirmān-šā, wehīh, kē).

Selection rule for KOSH entries (phase-1 matres audit, section D):
a word is included iff its M spelling has a mater for a SHORT vowel
e/i/o, or a mater with no corresponding vowel (root/historical mater:
word-initial aleph doubling, the kard/mard y-for-a tradition,
doubled y/w, the -āwand y, ...). Short-u matres are a near-rule
(94.5%) and short-a matres are almost always noise, so neither is
in scope. Nothing is added by frequency or by guessing.

The selection is done by a small DP aligner (transliteration tokens
vs M signs) with a fixed consonant-correspondence table. An entry is
accepted only when the alignment is clean:
  * no transliteration character is dropped, except a geminate
    consonant written single (farrox -> prwx, kirbakkar -> kyrbkr,
    passox -> pswx: degemination is a real spelling convention);
  * no M sign is dropped;
  * no consonant pair outside the correspondence table;
  * alignment cost < 3.0.
Everything else that looked like a candidate is written to
rejected.jsonl with its reason, so nothing is silently dropped.

Evidence discipline (the MPCD model: attested spelling kept strictly
apart from phonetic interpretation and from the lemma):
  * evidence_type is exactly "attested" or "inferred", never mixed.
  * "attested" = the Written Form is quoted from a named source
    (KOSH/MPCD dictionary M evidence, OpenAMPD corpus counts, or
    the Madan 1911 print as read in the user's report).
  * "inferred" = derived by convention, not attested as a lemma
    (exactly one entry: the converter input alias "u" for "ud").
  * confidence is never 1.0. Attested confidence reflects the
    quality of the source (dictionary transcription 0.8/0.75,
    print 0.85, OpenAMPD-backed 0.85, single attestation 0.7,
    ambiguous print reading 0.6); inferred is 0.5.
  * license is stated per entry. KOSH/MPCD has no explicit licence,
    recorded honestly as "unspecified".

Run: python3 build_lexicon.py  (writes lexicon.jsonl, rejected.jsonl)
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent  # 18_Raw_Pahlavi_Script/
ML = BASE / "ml-spelling"
CONVERTER = BASE / "converter"

FIELDS = [
    "written_form", "transliteration", "transcription", "lemma",
    "source", "page_line", "attested_variants", "evidence_type",
    "confidence", "license",
]

LIC_KOSH = "unspecified \u2014 KOSH/MPCD dictionary (no explicit licence)"
LIC_KOSH_OA = ("unspecified \u2014 KOSH/MPCD; "
               "CC BY-NC-SA 4.0 \u2014 OpenAMPD (heterogram counts)")
LIC_OA = "CC BY-NC-SA 4.0 \u2014 OpenAMPD"
LIC_MADAN = "public domain \u2014 Madan 1911"

# ---------------------------------------------------------------- aligner
# Transliteration consonant -> M signs it may be written with.
# Correspondences verified against all 944 KOSH v3 pairs: x is written
# x 79x vs h 3x; f is written p 48x vs f 7x; j is written j, and z in
# the -anj suffix only (2x: ahanj-, eranj-).
CONS = {
    "b": {"b"}, "c": {"c"}, "\u010d": {"c"}, "d": {"d", "t"},
    "f": {"p", "f"}, "g": {"g", "k"}, "h": {"h"}, "j": {"j"},
    "\u01f0": {"j", "z"}, "k": {"k", "q"}, "l": {"l"}, "m": {"m"},
    "n": {"n"}, "p": {"p"}, "q": {"q"}, "r": {"r", "l"}, "s": {"s"},
    "\u0161": {"\u0161"}, "t": {"t"}, "v": {"b", "w"}, "w": {"w"},
    "x": {"h", "x"}, "y": {"y"}, "z": {"z", "c"}, "\u017e": {"z"},
    "\u03b3": {"g"},
}
VOWELS = set("a\u0101e\u0113i\u012bo\u014d" "u\u016b")
LONG = set("\u0101\u0113\u012b\u014d\u016b")
VMAP = {
    "\u0101": {"\u02be"}, "\u0113": {"y"}, "\u012b": {"y"},
    "\u014d": {"w"}, "\u016b": {"w"},
    "a": {"\u02be"}, "e": {"y"}, "i": {"y"}, "o": {"w"}, "u": {"w"},
}
MATRES = {"\u02be", "y", "w"}


def _tokens(trc):
    return list(unicodedata.normalize("NFC", trc).replace("-", "").lower())


def align(trc, m):
    """DP-align transliteration tokens to M signs.

    Returns (pairs, cost); a pair is (kind, trc_char_or_None,
    m_sign_or_None) with kind in vm (vowel+mater), vd (vowel dropped),
    cc (consonant match), cx (consonant outside table), hm
    (mater with no vowel -- historical/root), sd (M sign dropped),
    td (transliteration char dropped).
    """
    A = _tokens(trc)
    B = list(m.replace("-", "").replace(" ", ""))
    n, k = len(A), len(B)
    INF = float("inf")
    dp = [[INF] * (k + 1) for _ in range(n + 1)]
    bp = [[None] * (k + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(n + 1):
        for j in range(k + 1):
            c = dp[i][j]
            if c == INF:
                continue
            if i < n and j < k:
                a, b = A[i], B[j]
                if a in VOWELS:
                    if b in VMAP[a]:
                        cost = 0.0 if a in LONG else 0.2
                        if c + cost < dp[i + 1][j + 1]:
                            dp[i + 1][j + 1] = c + cost
                            bp[i + 1][j + 1] = ("vm", i, j)
                    cost = 1.5 if a in LONG else 0.0
                    if c + cost < dp[i + 1][j]:
                        dp[i + 1][j] = c + cost
                        bp[i + 1][j] = ("vd", i, j)
                elif a in CONS:
                    if b in CONS[a]:
                        if c < dp[i + 1][j + 1]:
                            dp[i + 1][j + 1] = c
                            bp[i + 1][j + 1] = ("cc", i, j)
                    elif c + 4 < dp[i + 1][j + 1]:
                        dp[i + 1][j + 1] = c + 4
                        bp[i + 1][j + 1] = ("cx", i, j)
                elif c + 4 < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = c + 4
                    bp[i + 1][j + 1] = ("cx", i, j)
            if j < k and B[j] in MATRES and c + 1.0 < dp[i][j + 1]:
                dp[i][j + 1] = c + 1.0
                bp[i][j + 1] = ("hm", i, j)
            if j < k and c + 3 < dp[i][j + 1]:
                dp[i][j + 1] = c + 3
                bp[i][j + 1] = ("sd", i, j)
            if i < n and c + 3 < dp[i + 1][j]:
                dp[i + 1][j] = c + 3
                bp[i + 1][j] = ("td", i, j)
    pairs = []
    i, j = n, k
    while (i, j) != (0, 0):
        step = bp[i][j]
        if step is None:
            return None, dp[n][k]
        kind, pi, pj = step
        if kind in ("vm", "cc", "cx"):
            pairs.append((kind, A[pi], B[pj]))
        elif kind == "vd":
            pairs.append(("vd", A[pi], None))
        elif kind in ("hm", "sd"):
            pairs.append((kind, None, B[pj]))
        else:
            pairs.append(("td", A[pi], None))
        i, j = pi, pj
    pairs.reverse()
    return pairs, dp[n][k]


def _geminate_drop_ok(trc, pairs):
    """A dropped transliteration char is excused only if it is one half
    of a geminate (same consonant immediately next to it in trc)."""
    toks = _tokens(trc)
    # positions of dropped consonants in the token stream, in order
    ti = 0
    for kind, a, _ in pairs:
        if kind in ("vm", "vd", "cc", "cx"):
            ti += 1
        elif kind == "td":
            neighbours = []
            if ti > 0:
                neighbours.append(toks[ti - 1])
            if ti + 1 < len(toks):
                neighbours.append(toks[ti + 1])
            if a not in neighbours:
                return False
            ti += 1
    return True


def select_kosh(rows):
    """Apply the phase-1 section-D selection rule to KOSH v3 pairs.

    Returns (included, rejected): included is a list of row dicts with
    alignment info; rejected is a list of {trc, m, entry_id, reasons}.
    """
    cands = {}
    rank = {"train": 0, "dev": 1, "test": 2}
    for r in rows:
        pairs, cost = align(r["trc"], r["m"])
        if pairs is None:
            continue
        has_short = any(k == "vm" and a in ("e", "i", "o")
                        for k, a, _ in pairs)
        has_hist = any(k == "hm" for k, _, _ in pairs)
        if not (has_short or has_hist):
            continue
        rec = dict(r)
        rec["pairs"] = pairs
        rec["cost"] = cost
        rec["has_short"] = has_short
        rec["has_hist"] = has_hist
        key = r["trc"]
        if key not in cands or (cost, rank[r["split"]]) < (
                cands[key]["cost"], rank[cands[key]["split"]]):
            cands[key] = rec
    included, rejected = [], []
    for key in sorted(cands):
        rec = cands[key]
        kinds = [p[0] for p in rec["pairs"]]
        reasons = []
        n_excused_td = 0
        if "td" in kinds:
            if _geminate_drop_ok(rec["trc"], rec["pairs"]):
                # degemination: the dropped consonant costs 3.0 in the
                # raw alignment; it must not count toward the threshold
                n_excused_td = kinds.count("td")
            else:
                reasons.append("dropped-transliteration-char")
        if "sd" in kinds:
            reasons.append("dropped-m-sign")
        if "cx" in kinds:
            reasons.append("consonant-outside-correspondence-table")
        eff_cost = rec["cost"] - 3.0 * n_excused_td
        if eff_cost >= 3.0:
            reasons.append(f"alignment-cost-{rec['cost']:.1f}")
        if reasons:
            rejected.append({"trc": rec["trc"], "m": rec["m"],
                             "entry_id": rec["entry_id"],
                             "reasons": reasons})
        else:
            included.append(rec)
    return included, rejected


# ------------------------------------------------------- huzwaresh entries
def build_huzwaresh(kosh_by_trc):
    data = json.loads((ML / "huzwaresh-lexicon.json").read_text("utf-8"))
    entries = []
    for trc, e in data["entries"].items():
        kosh = kosh_by_trc.get(trc)
        source = e["source"]
        if kosh:
            source += f" (KOSH entry id {kosh['entry_id']})"
        variants = []
        hg = e.get("heterogram")
        if hg:
            # count must come from the heterogram clause itself, not
            # from an earlier "attested Nx" (māh: the 1x belongs to
            # the phonetic spelling, the heterogram is 74x)
            m = re.search(r"heterogram [^;]*?attested (\d+)x", e["source"])
            if m:
                hg_src = (f"OpenAMPD \u2014 heterogram {hg} attested "
                          f"{m.group(1)}x")
            elif e.get("openampd_attestations"):
                hg_src = (f"OpenAMPD \u2014 heterogram {hg} attested "
                          f"{e['openampd_attestations']}x")
            else:
                hg_src = (f"OpenAMPD \u2014 heterogram {hg} attested "
                          f"(count not stated in source)")
            variants.append({"form": hg.split("+")[0], "source": hg_src,
                             "note": "heterogram spelling; further forms: "
                                     + hg if "+" in hg else "heterogram spelling"})
        # the dictionary's own parenthesised variant, where v3 differs
        if trc == "\u012b" and kosh and kosh["m"] != e["spelling"]:
            variants.append({
                "form": kosh["m"],
                "source": (f"KOSH/MPCD dictionary, entry '\u012b' "
                           f"(id {kosh['entry_id']}), trcEvid M: y(g)"),
                "note": "parenthesised g kept in kosh-pairs-v3; dropped "
                        "in huzwaresh-lexicon.json following dataset v2"})
        if trc == "az":
            variants.append({
                "form": "z\u02be",
                "source": ("KOSH/MPCD dictionary, entry 'az', "
                           "trcEvid M: \u02bec/z\u02be (second variant)"),
                "note": "second M variant listed in the source"})
        lic = LIC_KOSH_OA
        conf = 0.85
        if trc == "m\u0101h":
            lic = LIC_OA
            conf = 0.7
        entries.append({
            "written_form": e["spelling"],
            "transliteration": trc,
            "transcription": trc,
            "lemma": trc,
            "source": source,
            "page_line": None,
            "attested_variants": variants,
            "evidence_type": "attested",
            "confidence": conf,
            "license": lic,
        })
    return entries


# ------------------------------------------------------------ Madan p. 35
# Print transliteration (layer b of the user's report) -> modern standard.
PRINT_TO_MODERN = {
    "hakar\u010d": "hakar\u010d", "h\u0113\u010d": "h\u0113\u010d",
    "k\u0101r": "k\u0101r", "\u012b": "\u012b",
    "n\u0113vak": "n\u0113wag", "n\u0113": "n\u0113",
    "kart": "kard", "saxt": "saxt", "framut": "fram\u016bd",
    "u": "ud", "b\u0101r": "b\u0101r", "a-d\u0101t\u012bh\u0101": "a-d\u0101d\u012bh\u0101",
    "gar\u0101n": "gar\u0101n", "pat": "pad", "kust": "kust",
    "n\u0113mr\u014d\u010d": "n\u0113mr\u014dz",
    "\u0161atrist\u0101n": "\u0161ahrest\u0101n",
    "k\u0101pul": "k\u0101bul", "artax\u0161\u0113r": "arda\u0161\u012br",
    "spandy\u0101t\u0101n": "spandy\u0101d\u0101n",
    "kirm\u0101n": "kirm\u0101n", "p\u0113r\u014d\u010d\u0101n": "p\u0113r\u014dz\u0101n",
    "kirm\u0101n-\u0161\u0101": "kirm\u0101n-\u0161\u0101h",
    "zarand": "zarand", "naxvist": "naxwist",
    "gojastak": "gizistag", "fr\u0101sy\u0101k": "fr\u0101sy\u0101b",
    "tur": "t\u016br", "bavandak-tar": "b\u014dwandag-tar",
    "h\u0101n": "\u0101n", "d\u0101n\u0101k-tar": "d\u0101n\u0101g-tar",
    "v\u0113h\u012bh": "weh\u012bh", "k\u0113": "k\u0113",
}
# Modern lemma -> sentence numbers on p. 35 (report table).
MADAN_SENTENCES = {
    "hakar\u010d": [1], "h\u0113\u010d": [1], "k\u0101r": [1, 2],
    "\u012b": [1, 3, 4, 5, 6], "n\u0113wag": [1], "n\u0113": [1],
    "kard": [1, 2, 3, 4, 5], "saxt": [2], "fram\u016bd": [2],
    "ud": [2], "b\u0101r": [2], "a-d\u0101d\u012bh\u0101": [2],
    "gar\u0101n": [2], "pad": [3, 6], "kust": [3],
    "n\u0113mr\u014dz": [3], "\u0161ahrest\u0101n": [3, 4, 5],
    "k\u0101bul": [3], "arda\u0161\u012br": [3], "spandy\u0101d\u0101n": [3],
    "kirm\u0101n": [4], "p\u0113r\u014dz\u0101n": [4],
    "kirm\u0101n-\u0161\u0101h": [4], "zarand": [5], "naxwist": [5],
    "gizistag": [5], "fr\u0101sy\u0101b": [5], "t\u016br": [5],
    "weh\u012bh": [6], "k\u0113": [6], "b\u014dwandag-tar": [6],
    "\u0101n": [6], "d\u0101n\u0101g-tar": [6],
}
# Words in the report but missing from page35-pairs.jsonl:
# (modern lemma, written form, print transliteration).
MADAN_MANUAL = [
    ("kirm\u0101n-\u0161\u0101h", "klm\u02ben",
     "kirm\u0101n-\u0161\u0101"),
    ("weh\u012bh", "wyhyh", "v\u0113h\u012bh"),
    ("k\u0113", "MNW", "k\u0113"),
]
MADAN_SOURCE = ("Madan 1911, p. 35 (user-photographed Pahlavi teaching "
                "book; book title unidentified \u2014 see report "
                "287167862.md)")


def _page_line(sentences):
    if len(sentences) == 1:
        return f"p. 35, sentence {sentences[0]}"
    return "p. 35, sentences " + ", ".join(str(s) for s in sentences)


def build_madan(kosh_by_trc):
    rows = [json.loads(l) for l in
            (ML / "page35-pairs.jsonl").read_text("utf-8").splitlines()
            if l.strip()]
    # jsonl trc is already the modern transliteration; the Written Form
    # is the print spelling (layer a). Print transliteration comes
    # from the report's table, keyed by modern form.
    modern_to_print = {v: k for k, v in PRINT_TO_MODERN.items()}
    entries = {}
    for r in rows:
        modern = r["trc"]
        entries[modern] = {"written": r["m"],
                           "print_trc": modern_to_print[modern]}
    for modern, written, print_trc in MADAN_MANUAL:
        entries[modern] = {"written": written, "print_trc": print_trc}
    out = []
    for modern in sorted(entries):
        e = entries[modern]
        sents = MADAN_SENTENCES[modern]
        variants = []
        kosh = kosh_by_trc.get(modern)
        if kosh:
            variants.append({
                "form": kosh["m"],
                "source": (f"KOSH/MPCD dictionary, entry '{modern}' "
                           f"(id {kosh['entry_id']}), trcEvid M: {kosh['m']}"),
                "note": "KOSH spelling of the same word"})
        conf = 0.85
        if modern == "weh\u012bh":
            conf = 0.6
            variants.append({
                "form": "\u0160PYLyh",
                "source": MADAN_SOURCE,
                "note": "ambiguous reading: wyhyh or \u0160PYLyh "
                        "(user's report, sentence 6)"})
        if modern == "kirm\u0101n-\u0161\u0101h":
            conf = 0.7
        out.append({
            "written_form": e["written"],
            "transliteration": e["print_trc"],
            "transcription": modern,
            "lemma": modern,
            "source": MADAN_SOURCE,
            "page_line": _page_line(sents),
            "attested_variants": variants,
            "evidence_type": "attested",
            "confidence": conf,
            "license": LIC_MADAN,
        })
    return out


# ------------------------------------------------------------------ build
def build():
    kosh_rows = [json.loads(l) for l in
                 (ML / "kosh-pairs-v3.jsonl").read_text("utf-8")
                 .splitlines() if l.strip()]
    kosh_by_trc = {}
    for r in kosh_rows:
        kosh_by_trc.setdefault(r["trc"], r)

    included, rejected = select_kosh(kosh_rows)
    huz = build_huzwaresh(kosh_by_trc)
    huz_lemmas = {e["lemma"] for e in huz}

    entries = []
    test_lemmas = []
    for rec in included:
        # huzwaresh entries carry the same lemma with richer sourcing
        if rec["trc"] in huz_lemmas:
            continue
        variants = []
        if rec["trc"] == "kard":
            variants.append({
                "form": "klt",
                "source": MADAN_SOURCE + ", sentences 1\u20135",
                "note": "phonetic spelling; the heterogram OBYDWN is "
                        "NOT used (user's page-35 report)"})
        conf = 0.8 if rec["cost"] < 1.5 else 0.75
        entries.append({
            "written_form": rec["m"],
            "transliteration": rec["trc"],
            "transcription": rec["trc"],
            "lemma": rec["trc"],
            "source": (f"KOSH/MPCD dictionary, entry '{rec['trc']}' "
                       f"(id {rec['entry_id']}), trcEvid M: {rec['m']}"),
            "page_line": None,
            "attested_variants": variants,
            "evidence_type": "attested",
            "confidence": conf,
            "license": LIC_KOSH,
        })
        if rec["split"] == "test":
            test_lemmas.append(rec["trc"])

    entries.extend(huz)
    entries.extend(build_madan(kosh_by_trc))

    # converter/lexicon.json: dād and ud duplicate huzwaresh entries;
    # "u" is a transcription-mode input alias of "ud", not a lemma.
    conv = json.loads((CONVERTER / "lexicon.json").read_text("utf-8"))
    u = conv["entries"]["u"]
    entries.append({
        "written_form": u["spelling"],
        "transliteration": "u",
        "transcription": "ud",
        "lemma": "ud",
        "source": ("converter/lexicon.json \u2014 transcription-mode "
                   "input alias of entry 'ud', not a separate lemma "
                   "(KOSH/MPCD dictionary, entry 'ud', id "
                   "8b2ad0edae21f9cd360cba69cb5bcc1af815a362, "
                   "trcEvid M: \u02bewd)"),
        "page_line": None,
        "attested_variants": [],
        "evidence_type": "inferred",
        "confidence": 0.5,
        "license": LIC_KOSH,
    })

    entries.sort(key=lambda e: (e["transliteration"], e["source"]))
    return entries, rejected, sorted(test_lemmas)


def main():
    entries, rejected, test_lemmas = build()
    with open(HERE / "lexicon.jsonl", "w", encoding="utf-8") as f:
        for e in entries:
            assert list(e.keys()) == FIELDS, e
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    with open(HERE / "rejected.jsonl", "w", encoding="utf-8") as f:
        for r in rejected:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_att = sum(1 for e in entries if e["evidence_type"] == "attested")
    n_inf = sum(1 for e in entries if e["evidence_type"] == "inferred")
    print(f"entries: {len(entries)} (attested {n_att}, inferred {n_inf})")
    print(f"rejected KOSH candidates: {len(rejected)}")
    print(f"KOSH entries from the ml-spelling test split "
          f"({len(test_lemmas)}): {', '.join(test_lemmas)}")


if __name__ == "__main__":
    main()
