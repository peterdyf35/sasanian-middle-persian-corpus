#!/usr/bin/env python3
"""Measure quality of the dominant-mapping trl->M conversion on
KOSH-known phonetic pairs: % of converted tokens exactly equal to KOSH M."""
import json, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/work/v3-audit')
pairs = json.load(open(BASE / 'openampd-pairs-raw.json', encoding='utf-8'))
KOSH = json.load(open('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/work/kosh-pairs-m.json', encoding='utf-8'))
kosh_m = {}
for p in KOSH:
    for t in p['trc'].split(','):
        t = unicodedata.normalize('NFC', t.strip())
        if t and t not in kosh_m:
            kosh_m[t] = unicodedata.normalize('NFC', p['m'].split(',')[0].strip())

# dominant mapping from the equal-length analysis (trl char -> M char)
MAP = {'ṭ':'d', 'd':'y', 'l':'r', 'k':'g', 'c':'z', 't':'t', 'g':'g',
       'p':'p', 'b':'b', 'm':'m', 'n':'n', 's':'s', 'h':'h', 'w':'w',
       'y':'y', 'z':'z', 'š':'š', 'r':'r', 'ʾ':'ʾ', 'ẕ':'z', 'ḥ':'x',
       'ʿ':'ʿ', 'q':'q', 'f':'f', 'j':'j', 'x':'x', 'č':'c', 'ā':'ʾ',
       'ē':'y', 'ō':'w', 'ī':'y', 'ū':'w'}
STRESS = set("'ʼ\u02c8\u2032\u2019\u02bc")
def convert(s):
    s = unicodedata.normalize('NFC', s)
    out = []
    for ch in s:
        if ch in STRESS or ch in '()[]':
            continue
        if ch in MAP:
            out.append(MAP[ch])
        elif ch == '̣':  # combining dot below: skip (diacritic on prev char)
            continue
        else:
            out.append('?')
    return ''.join(out)

n = exact = 0
mismatch = Counter()
per_word = defaultdict(lambda: [0, 0])
for a, b, d in pairs:
    bl = b.lower()
    if bl not in kosh_m:
        continue
    if any(c.isupper() for c in a):
        continue  # heterogram, handled separately
    if any(c in a for c in '[](){}©$0123456789'):
        continue
    conv = convert(a)
    if '?' in conv:
        continue
    m = kosh_m[bl].replace('(m)', 'm').replace('(', '').replace(')', '')
    n += 1
    per_word[bl][1] += 1
    if conv == m:
        exact += 1
        per_word[bl][0] += 1
    else:
        mismatch[(a, bl, conv, m)] += 1
print(f'phonetic KOSH-known pairs converted: {n}')
print(f'exact match with KOSH M: {exact} ({exact/n:.1%})')
print()
print('most frequent mismatches (trl, trc, converted, KOSH-M):')
for (a, b, conv, m), c in mismatch.most_common(25):
    print(f'  {a!r:14s} {b:12s} conv={conv!r:12s} M={m!r}  x{c}')
# how many distinct words have ALL attestations converting exactly?
allok = sum(1 for w, (ok, tot) in per_word.items() if ok == tot)
print()
print(f'distinct words: {len(per_word)}; words where every attestation converts exactly: {allok}')
