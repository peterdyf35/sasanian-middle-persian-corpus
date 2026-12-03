#!/usr/bin/env python3
"""Derive the phonetic trl -> KOSH-M character mapping empirically.
Hypothesis: fixed char substitution + drop stress marks (', ', '', ').
Only lowercase (phonetic) trl tokens, KOSH-known trc words."""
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

STRESS = set("''\u02c8\u02c8\u2032\u2019")  # ', ', ', prime
def strip_stress(s):
    return ''.join(c for c in s if c not in STRESS)

# phonetic = no uppercase A-Z letters (heterograms are uppercase)
phon = [(a, b.lower(), d) for a, b, d in pairs
        if not any(c.isupper() for c in a) and b.lower() in kosh_m]
print('phonetic pairs with KOSH-known trc:', len(phon))
# how many distinct (trl, trc)?
by_word = defaultdict(Counter)
for a, b, d in phon:
    by_word[b][a] += 1
print('distinct trc words:', len(by_word))
# length comparison after stripping stress
len_diff = Counter()
char_map = defaultdict(Counter)
conflicts = []
for a, b, d in phon:
    m = kosh_m[b]
    a2 = strip_stress(a)
    if len(a2) == len(m):
        len_diff['equal'] += 1
        for ca, cm in zip(a2, m):
            char_map[ca][cm] += 1
    else:
        len_diff[f'trl{len(a2)}_vs_m{len(m)}'] += 1
        conflicts.append((a, b, m))
print('length classes:', dict(len_diff))
print()
print('=== char correspondences (equal-length pairs) ===')
for ca in sorted(char_map):
    tot = sum(char_map[ca].values())
    print(f'  {ca!r} -> {dict(char_map[ca].most_common(6))}  (n={tot})')
print()
print('=== unequal-length examples (first 25) ===')
for a, b, m in conflicts[:25]:
    print(f'  trl={a!r} trc={b} KOSH-M={m!r}')
