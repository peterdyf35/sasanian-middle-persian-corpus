#!/usr/bin/env python3
"""Pick the trl->M conversion mapping on NON-TEST KOSH-known words only
(no test leakage in the mapping choice). Variants differ in the
voicing treatment of k/t/c/p and in ṭ."""
import json, unicodedata
from collections import Counter
from pathlib import Path

BASE = Path('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/work/v3-audit')
pairs = json.load(open(BASE / 'openampd-pairs-raw.json', encoding='utf-8'))
KOSH = json.load(open('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/work/kosh-pairs-m.json', encoding='utf-8'))
V2 = [json.loads(l) for l in open('/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/kosh-pairs-v2.jsonl', encoding='utf-8')]
TEST_TRCS = {p['trc'] for p in V2 if p['split'] == 'test'}
kosh_m = {}
for p in KOSH:
    for t in p['trc'].split(','):
        t = unicodedata.normalize('NFC', t.strip())
        if t and t not in kosh_m:
            kosh_m[t] = unicodedata.normalize('NFC', p['m'].split(',')[0].strip())

STRESS = set("'ʼ\u02c8\u2032\u2019\u02bc")
BASE_MAP = {'ṭ':'d', 'd':'y', 'l':'r', 'c':'z', 'g':'g',
            'p':'p', 'b':'b', 'm':'m', 'n':'n', 's':'s', 'h':'h', 'w':'w',
            'y':'y', 'z':'z', 'š':'š', 'r':'r', 'ʾ':'ʾ', 'ẕ':'z', 'ḥ':'x',
            'ʿ':'ʿ', 'q':'q', 'f':'f', 'j':'j', 'x':'x', 'č':'c'}
VARIANTS = {
  'A_dom(k=g,t=d,c=z,p=b)': {**BASE_MAP, 'k':'g', 't':'d', 'c':'z', 'p':'b'},
  'B_ident(k=k,t=t,c=c,p=p)': {**BASE_MAP, 'k':'k', 't':'t', 'c':'c', 'p':'p'},
  'C_mixed(k=k,t=d,c=z,p=p)': {**BASE_MAP, 'k':'k', 't':'d', 'c':'z', 'p':'p'},
  'D_taw(t=t)': {**BASE_MAP, 'k':'g', 't':'t', 'c':'z', 'p':'b'},
}
def convert(s, mp):
    s = unicodedata.normalize('NFC', s)
    out = []
    for ch in s:
        if ch in STRESS or ch in '()[]':
            continue
        if ch == '̣':
            continue
        out.append(mp.get(ch, '?'))
    return ''.join(out)

eval_pairs = []
for a, b, d in pairs:
    bl = b.lower()
    if bl not in kosh_m or bl in TEST_TRCS:
        continue
    if any(c.isupper() for c in a):
        continue
    if any(c in a for c in '[](){}©$0123456789'):
        continue
    eval_pairs.append((a, bl))
print('non-test KOSH-known phonetic pairs:', len(eval_pairs))
for name, mp in VARIANTS.items():
    n = ex = 0
    for a, bl in eval_pairs:
        conv = convert(a, mp)
        if '?' in conv:
            continue
        m = kosh_m[bl].replace('(m)', 'm').replace('(', '').replace(')', '')
        n += 1
        if conv == m:
            ex += 1
    print(f'{name}: {ex}/{n} = {ex/n:.1%}')
