#!/usr/bin/env python3
"""Transliteration -> Book Pahlavi (display-only), v2.

Reads Middle Persian text in Latin transliteration/transcription and writes
either
  * Mehraban Book Pahlavi encoding (Arabic codepoints, for the Mehraban font), or
  * abstract SIGN names (TOOTH, WAW-NUN-AYIN-RESH, ...), independent of any
    font or of the still-unpublished Unicode encoding.

The source text is ALWAYS the primary data; this tool only produces a
separate display/derived rendering and never modifies the input.

    python3 translit_to_book_pahlavi.py INPUT.txt                 # Mehraban text
    python3 translit_to_book_pahlavi.py INPUT.txt --target signs  # sign names
    python3 translit_to_book_pahlavi.py INPUT.txt --format html > page.html
    python3 translit_to_book_pahlavi.py INPUT.txt --format jsonl  # dataset pairs
    python3 translit_to_book_pahlavi.py INPUT.txt --strict --report
    python3 translit_to_book_pahlavi.py --test

INPUT MODES (per word, see README):
  translit       letter-for-letter (drwd, zydʾn, pws). Deterministic.
  transcription  phonemic (drōd, ziyān, pus). HEURISTIC: Book Pahlavi spelling
                 is historical, so phonemic -> script cannot be done by a table.
  auto (default) a word containing a vowel letter (aāeēiīoōuū) is
                 transcription; an ALL-UPPERCASE word is an Aramaeogram and is
                 treated as translit; everything else is translit.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAPPING = json.loads((HERE / "mapping.json").read_text(encoding="utf-8"))

GAP = "?"                       # emitted for signs the font cannot encode
VOWELS = set("aāeēiīoōuū")
DIVIDER_ID = "DIVIDER"
# Letters that are folded to the canonical mapping keys before lookup.
FOLD = {
    "\u02BC": "ʾ",   # modifier letter apostrophe -> ʾ
    "\u02BB": "ʿ",   # modifier letter turned comma -> ʿ
    "\u02BF": "ʿ",   # modifier letter left half ring -> ʿ
    "\u02BE": "ʾ",   # modifier letter right half ring -> ʾ
}


# --------------------------------------------------------------------------
# Mapping tables (validated on load)
# --------------------------------------------------------------------------
def _cps(hexes):
    return "".join(chr(int(h, 16)) for h in hexes)


def _sign_id(label: str) -> str:
    """'tooth (daleth-gimel-yodh)' -> 'TOOTH'; 'he = <mem-qoph, ...>' -> 'HE'."""
    head = re.split(r"\s*[(=]", label, maxsplit=1)[0].strip()
    return re.sub(r"\s+", "-", head).upper()


def _load_tables(m: dict):
    cons: dict[str, tuple[str, str, bool]] = {}   # letter -> (text, sign id, approx)
    for ch, v in m["consonants"].items():
        if not v.get("out") or not all(re.fullmatch(r"[0-9A-Fa-f]{4,6}", h) for h in v["out"]):
            raise ValueError(f"mapping.json: bad 'out' for {ch!r}")
        approx = "approximation" in v.get("basis", "").lower()
        cons[ch] = (_cps(v["out"]), _sign_id(v["sign"]), approx)
    for alias, info in m.get("aliases", {}).items():
        if info["maps_to"] not in cons:
            raise ValueError(f"mapping.json: alias {alias!r} -> unknown {info['maps_to']!r}")
        cons[alias] = cons[info["maps_to"]]
    # reverse lookup single codepoint -> sign id (for vowel maters, signs target)
    single = {t: sid for (t, sid, _a) in cons.values() if len(t) == 1}
    init: dict[str, tuple[str, str]] = {}
    for ch, cps in m["vowels"]["initial"].items():
        text = _cps(cps)
        ids = []
        for c in text:
            if c not in single:
                raise ValueError(f"mapping.json: initial vowel {ch!r} uses unmapped codepoint")
            ids.append(single[c])
        init[ch] = (text, "+".join(ids))
    punct = {ch: _cps(v["out"]) for ch, v in m.get("punctuation", {}).items()}
    return cons, init, punct, set(m.get("dropped", []))


CONSONANTS, INITIAL_VOWELS, PUNCTUATION, DROPPED = _load_tables(MAPPING)


def _load_lexicon():
    """lexicon.json: attested spellings for frequent words. Every entry needs
    a dictionary source; a spelling is only a transliteration string, so it
    must use letters the converter knows."""
    path = HERE / "lexicon.json"
    out = {}
    if not path.is_file():
        return out
    raw = json.loads(path.read_text(encoding="utf-8"))
    for word, info in raw.get("entries", {}).items():
        if not info.get("spelling") or not info.get("source"):
            raise ValueError(f"lexicon.json: entry {word!r} needs 'spelling' and 'source'")
        out[word] = info["spelling"]
    return out


LEXICON = _load_lexicon()


# --------------------------------------------------------------------------
# Conversion core
# --------------------------------------------------------------------------
@dataclass
class Diag:
    kind: str          # unknown | gap | vowel-in-translit | heuristic
    char: str
    line: int = 0
    col: int = 0

    def __str__(self):
        return f"{self.line}:{self.col}: {self.kind} {self.char!r}"


@dataclass
class Result:
    text: str
    diags: list = field(default_factory=list)
    modes: Counter = field(default_factory=Counter)
    approx: Counter = field(default_factory=Counter)
    lexicon: Counter = field(default_factory=Counter)


class ConversionError(ValueError):
    pass


def _normalize(s: str, apostrophe_aleph: bool) -> str:
    s = unicodedata.normalize("NFC", s)
    s = "".join(FOLD.get(c, c) for c in s)
    if apostrophe_aleph:
        s = s.replace("'", "ʾ").replace("\u2019", "ʾ")
    return s


def _detect_mode(word: str, requested: str) -> str:
    if requested != "auto":
        return requested
    letters = [c for c in word if c.isalpha()]
    if len(letters) > 1 and all(c.isupper() for c in letters):
        return "translit"            # Aramaeogram
    return "transcription" if any(c.lower() in VOWELS for c in letters) else "translit"


def _join_signs(parts):
    out, prev_sign = [], False
    for p in parts:
        is_sign = bool(re.fullmatch(r"[A-Z][A-Z0-9\-+]*", p))
        if is_sign and prev_sign:
            out.append("+")
        out.append(p)
        prev_sign = is_sign
    return "".join(out)


def _convert_part(word: str, target: str, mode: str, apostrophe_aleph: bool):
    """Convert ONE unit (no attachment marks inside).
    Return (text, diags, mode_used, approx_counter, lexicon_word_or_None).
    Diags have no position yet."""
    used = _detect_mode(_normalize(word, apostrophe_aleph), mode)
    w = _normalize(word, apostrophe_aleph).lower()
    lexicon_hit = None
    if used == "transcription":
        # Attested spellings first (lexicon.json), then the heuristic rules.
        # The letter core is looked up; leading/trailing punctuation ([ud], ud,)
        # does not block it.
        pre, core, post = "", w, ""
        while core and not core[0].isalpha():
            pre += core[0]
            core = core[1:]
        while core and not core[-1].isalpha():
            post = core[-1] + post
            core = core[:-1]
        if core in LEXICON:
            w = pre + LEXICON[core] + post
            lexicon_hit = core
    parts: list[str] = []
    diags: list[Diag] = []
    approx: Counter = Counter()
    seen_letter = False

    for ch in w:
        initial = not seen_letter        # leading brackets/punctuation don't count
        if ch.isalpha():
            seen_letter = True
        if ch == "χ":
            if target == "signs":
                parts.append("LIGATURE-X2")
            else:
                parts.append(GAP)
                diags.append(Diag("gap", ch))
        elif ch in CONSONANTS:
            text, sid, is_approx = CONSONANTS[ch]
            parts.append(sid if target == "signs" else text)
            if is_approx:
                approx[ch] += 1
        elif ch in PUNCTUATION:
            parts.append(DIVIDER_ID if target == "signs" else PUNCTUATION[ch])
        elif ch in VOWELS:
            if used == "translit":
                diags.append(Diag("vowel-in-translit", ch))
                parts.append(GAP)
            elif initial and ch in INITIAL_VOWELS:
                text, ids = INITIAL_VOWELS[ch]
                parts.append(ids if target == "signs" else text)
            # medial/final vowels are not written -> dropped silently
        elif ch in DROPPED:
            pass
        elif ch.isalpha():
            diags.append(Diag("unknown", ch))
            parts.append(GAP)
        else:
            parts.append(ch)             # digits, brackets, hyphen
    out = _join_signs(parts) if target == "signs" else "".join(parts)
    if used == "transcription" and any(c.isalpha() for c in w) and not lexicon_hit:
        diags.append(Diag("heuristic", word))
    return out, diags, used, approx, lexicon_hit


# A hyphen BETWEEN two letters marks an attached (written-together) unit, e.g.
# a-dātihā, ud-ī. Book Pahlavi is cursive: attached units are written with no
# space, so the letters join and take initial/medial/final forms across the
# boundary. A space (even a thin one) or a literal '-' glyph breaks that joining,
# which is why such words used to look wrong. Leading/trailing hyphens and
# hyphens next to digits/brackets are NOT join marks and pass through unchanged.
JOIN_RE = re.compile(r"(?<=[^\W\d_])[-\u2011](?=[^\W\d_])")
SIGN_JOIN = "~"     # attached-unit boundary in the 'signs' target


def _convert_word(word: str, target: str, mode: str, apostrophe_aleph: bool,
                  join: bool = True):
    """Convert one whitespace-delimited token. Returns
    (text, diags, [modes per part], approx_counter, [lexicon words]).
    Each attached part is converted on its own (so the lexicon and the
    word-initial mater rules see it as a unit) and the parts are concatenated
    with NO separator, so the font can join them."""
    parts = JOIN_RE.split(word) if join else [word]
    outs, diags, modes, hits = [], [], [], []
    approx: Counter = Counter()
    for p in parts:
        o, d, used, a, hit = _convert_part(p, target, mode, apostrophe_aleph)
        outs.append(o)
        diags += d
        modes.append(used)
        approx.update(a)
        if hit:
            hits.append(hit)
    return (SIGN_JOIN if target == "signs" else "").join(outs), diags, modes, approx, hits


def convert_word(word: str, target: str = "mehraban", mode: str = "auto",
                 apostrophe_aleph: bool = False, join: bool = True) -> str:
    """Convert one word. Backward-compatible: returns just the string."""
    return _convert_word(word, target, mode, apostrophe_aleph, join)[0]


def convert_text_ex(text: str, target: str = "mehraban", mode: str = "auto",
                    apostrophe_aleph: bool = False, strict: bool = False,
                    join: bool = True) -> Result:
    """Convert running text; returns text plus diagnostics with line:col."""
    res = Result(text="")
    out_lines = []
    for ln, line in enumerate(text.splitlines(keepends=True), 1):
        def repl(m, ln=ln):
            o, diags, used, approx, hits = _convert_word(m.group(0), target, mode, apostrophe_aleph, join)
            for u in used:
                res.modes[u] += 1
            res.approx.update(approx)
            for h in hits:
                res.lexicon[h] += 1
            for d in diags:
                d.line, d.col = ln, m.start() + 1
                res.diags.append(d)
            return o
        out_lines.append(re.sub(r"\S+", repl, line))
    res.text = "".join(out_lines)
    if strict:
        bad = [d for d in res.diags if d.kind in ("unknown", "gap", "vowel-in-translit")]
        if bad:
            raise ConversionError("; ".join(str(d) for d in bad[:10])
                                  + (f" (+{len(bad) - 10} more)" if len(bad) > 10 else ""))
    return res


def convert_text(text: str, **kw) -> str:
    """Convert running text (whitespace preserved). Backward-compatible."""
    return convert_text_ex(text, **kw).text


# --------------------------------------------------------------------------
# Output formats / CLI
# --------------------------------------------------------------------------
def render_html(src: str, font_url: str, converted_lines) -> str:
    rows = []
    for original, conv in zip(src.splitlines(), converted_lines):
        if not original.strip():
            continue
        rows.append(f'<p dir="rtl" lang="pal" title="{html.escape(original)}">{html.escape(conv)}</p>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Book Pahlavi display</title>
<style>
@font-face {{ font-family: "Mehraban Book Pahlavi"; src: url("{html.escape(font_url)}") format("woff2"); }}
body {{ font: 18px/1.5 system-ui, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; }}
p {{ font-family: "Mehraban Book Pahlavi", serif; font-size: 2.2rem; line-height: 1.8; margin: .4rem 0; }}
@media (prefers-color-scheme: dark) {{ body {{ background: #1b1b1b; color: #eee; }} }}
</style></head><body>
{chr(10).join(rows)}
</body></html>
"""


def _report(res: Result, stream):
    print("--- conversion report ---", file=stream)
    print("words by input mode:", dict(res.modes), file=stream)
    if res.lexicon:
        print("lexicon-resolved words (attested spelling, see lexicon.json):", dict(res.lexicon), file=stream)
    if res.approx:
        print("approximated letters (lossy, see mapping.json):", dict(res.approx), file=stream)
    for kind in ("unknown", "gap", "vowel-in-translit"):
        items = [d for d in res.diags if d.kind == kind]
        if items:
            print(f"{kind}: {len(items)}", file=stream)
            for d in items[:20]:
                print("  ", d, file=stream)
    n_h = sum(1 for d in res.diags if d.kind == "heuristic")
    if n_h:
        print(f"heuristic (transcription) words: {n_h} - spelling NOT verified against manuscripts",
              file=stream)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("input", nargs="?", help="UTF-8 text file ('-' for stdin)")
    ap.add_argument("--target", choices=["mehraban", "signs"], default="mehraban")
    ap.add_argument("--format", choices=["txt", "jsonl", "html"], default="txt")
    ap.add_argument("--mode", choices=["auto", "translit", "transcription"], default="auto")
    ap.add_argument("--strict", action="store_true", help="exit 1 on unknown letters / gaps")
    ap.add_argument("--report", action="store_true", help="print a conversion report to stderr")
    ap.add_argument("--apostrophe-aleph", action="store_true",
                    help="treat ASCII ' and ’ as aleph (ASCII-style transliteration)")
    ap.add_argument("--no-join", action="store_true",
                    help="do NOT treat a hyphen between letters as an attachment mark "
                         "(old behaviour: the hyphen is emitted as a literal '-')")
    ap.add_argument("--font-url", default="font/MehrabanBookPahlaviWeb-Rg.woff2",
                    help="font URL used by --format html")
    ap.add_argument("--test", action="store_true", help="run the test-suite")
    a = ap.parse_args(argv[1:])

    if a.test:
        import test_converter
        return test_converter.main()
    if not a.input:
        ap.print_usage(sys.stderr)
        return 2

    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")      # Windows consoles default to cp125x
    raw = sys.stdin.buffer.read() if a.input == "-" else Path(a.input).read_bytes()
    text = raw.decode("utf-8-sig")               # tolerate a BOM

    kw = dict(mode=a.mode, apostrophe_aleph=a.apostrophe_aleph, join=not a.no_join)
    try:
        res = convert_text_ex(text, target=a.target, strict=a.strict, **kw)
    except ConversionError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    if a.format == "txt":
        sys.stdout.write(res.text)
    elif a.format == "html":
        sys.stdout.write(render_html(text, a.font_url, res.text.splitlines()))
    else:  # jsonl: aligned pairs for datasets (both targets always included)
        both_m = convert_text_ex(text, target="mehraban", **kw).text.splitlines()
        both_s = convert_text_ex(text, target="signs", **kw).text.splitlines()
        for i, (src, m, s) in enumerate(zip(text.splitlines(), both_m, both_s), 1):
            if src.strip():
                print(json.dumps({"line": i, "translit": src, "mehraban": m, "signs": s},
                                 ensure_ascii=False))
    if a.report:
        _report(res, sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
