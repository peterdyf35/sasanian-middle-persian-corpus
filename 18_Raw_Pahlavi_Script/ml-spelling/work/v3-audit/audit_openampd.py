#!/usr/bin/env python3
"""Audit OpenAMPD TEI: line-aligned (transliteration-token, transcription-token)
pairs, and check the trl alphabet against KOSH M spellings for known words."""
import json, re, unicodedata
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/03_OpenAMPD/original')
KOSH = json.load(open('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/work/kosh-pairs-m.json', encoding='utf-8'))
kosh_m = {}
for p in KOSH:
    for t in p['trc'].split(','):
        t = t.strip()
        if t and t not in kosh_m:
            kosh_m[t] = p['m'].split(',')[0].strip()

def div_lines(t, typ):
    m = re.search(r'<div type="%s"[^>]*>(.*?)</div>' % typ, t, re.S)
    if not m:
        return []
    out = []
    for ab in re.finditer(r'<ab[^>]*>(.*?)</ab>', m.group(1), re.S):
        # split by <lb n="k"/>
        parts = re.split(r'<lb[^>]*n="(\d+)"[^>]*/>', ab.group(1))
        # parts[0] is text before first lb (usually whitespace), then n, text, n, text...
        lines = []
        for i in range(1, len(parts), 2):
            txt = re.sub(r'<[^>]+>', ' ', parts[i+1] if i+1 < len(parts) else '')
            lines.append(txt.split())
        out.append(lines)
    return out

pairs = []          # (trl_token, trc_token, doc)
line_mismatch = 0
line_match = 0
tok_mismatch_lines = 0
for f in sorted(BASE.glob('*.xml')):
    t = f.read_text(encoding='utf-8', errors='replace')
    trl = div_lines(t, 'transliteration')
    trc = div_lines(t, 'transcription')
    if len(trl) != len(trc):
        line_mismatch += 1
        continue
    line_match += 1
    for ab_trl, ab_trc in zip(trl, trc):
        if len(ab_trl) != len(ab_trc):
            tok_mismatch_lines += 1
            continue
        for l_trl, l_trc in zip(ab_trl, ab_trc):
            if len(l_trl) != len(l_trc):
                tok_mismatch_lines += 1
                continue
            for a, b in zip(l_trl, l_trc):
                pairs.append((a, b, f.stem))
print('docs with matching ab structure:', line_match, 'mismatch:', line_mismatch)
print('token-mismatched lines skipped:', tok_mismatch_lines)
print('aligned token pairs:', len(pairs))
json.dump(pairs, open('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/work/v3-audit/openampd-pairs-raw.json', 'w', encoding='utf-8'), ensure_ascii=False)

# For known words (in KOSH), compare OpenAMPD trl token vs KOSH M spelling.
by_trc = defaultdict(Counter)
for a, b, d in pairs:
    bl = b.lower()
    by_trc[bl][a] += 1
print()
print('=== sample known words: trc -> KOSH M | OpenAMPD trl variants ===')
for w in ['ud', 'pad', 'dād', 'ī', 'az', 'ān', 'kē', 'nē', 'mard', 'kār', 'ohrmazd', 'yazd', 'dēn', 'bun', 'māh', 'sāl', 'hamāg', 'dādēn', 'hordād', 'rāy', 'abār', 'andar', 'ēn', 'ō', 'frāz', 'ka', 'čē', 'kū']:
    if w in by_trc:
        print(f'{w:10s} KOSH-M={kosh_m.get(w, "?"):12s} OpenAMPD-trl={dict(by_trc[w])}')
# alphabet inventory of trl tokens
chars = Counter()
for a, b, d in pairs:
    for ch in a:
        chars[ch] += 1
print()
print('trl alphabet:', ''.join(sorted(chars)))
print('trl char counts:', dict(chars.most_common(40)))
