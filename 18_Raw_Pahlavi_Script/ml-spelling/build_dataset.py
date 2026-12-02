#!/usr/bin/env python3
"""Build the aligned transliteration -> Middle Persian spelling dataset (v1)
from the KOSH/MPCD dictionary (M evidence), and measure the current
converter baselines on a held-out test set.

Source: https://kosh.uni-koeln.de/mpcd/cpd/restful/entries
  (full dump saved at work/kosh-all.xml -- the API returns JSON despite
  the .xml name; each entry's `xml` field holds one <entry> fragment)

Gold = the <trcEvid><lang>M</lang><mentioned> spelling (the manuscript
spelling), NOT the JSON `trl` field, which uses a different convention
(tooth read as 't', waw as 'l', trailing stress mark).

Cleaning (v1, documented so it can be revisited):
- drop pairs whose M contains editorial marks outside the converter
  alphabet: beta, !, ?, >, *, /  (14 pairs)
- split comma-separated lemma/stem variants in parallel on both sides;
  if the counts differ, keep only the first pair
- drop parenthesised (uncertain-letter) pairs from the CLEAN set
  (they stay in the raw file with has_paren=true)
- deduplicate by trc, keeping the first occurrence
- 90/10 train/test split, seed 42

Baseline (sign-sequence exact match, --target signs):
- lexicon: trc in converter/lexicon.json AND its spelling == gold M
- heuristic: converter auto mode on trc vs translit mode on gold M
"""
import json, random, re, subprocess, sys, unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # 18_Raw_Pahlavi_Script
CONV = REPO / 'converter'
RAW = json.load(open(HERE / 'work' / 'kosh-pairs-m.json', encoding='utf-8'))

BAD_M = set('β!?>*/')

def split_vars(s):
    return [x.strip() for x in s.split(',') if x.strip()]

clean, dropped = [], Counter()
for p in RAW:
    m, trc = p['m'], p['trc']
    if any(ch in BAD_M for ch in m):
        dropped['editorial_marks'] += 1
        continue
    if p['has_paren']:
        dropped['parens'] += 1
        continue
    trc_vars, m_vars = split_vars(trc), split_vars(m)
    if len(trc_vars) != len(m_vars):
        dropped['variant_mismatch'] += 1
        trc_vars, m_vars = trc_vars[:1], m_vars[:1]
    for t, mm in zip(trc_vars, m_vars):
        clean.append({'trc': unicodedata.normalize('NFC', t),
                      'm': unicodedata.normalize('NFC', mm),
                      'entry_id': p['entry_id']})

seen, dedup = set(), []
for p in clean:
    if p['trc'] in seen:
        dropped['dup_trc'] += 1
        continue
    seen.add(p['trc'])
    dedup.append(p)

rng = random.Random(42)
idx = list(range(len(dedup)))
rng.shuffle(idx)
n_test = max(1, round(len(dedup) * 0.10))
test_idx = set(idx[:n_test])
train = [p for i, p in enumerate(dedup) if i not in test_idx]
test = [p for i, p in enumerate(dedup) if i in test_idx]

def signs_of(text, mode):
    r = subprocess.run(
        [sys.executable, str(CONV / 'translit_to_book_pahlavi.py'),
         '--mode', mode, '--target', 'signs', '--format', 'jsonl', '-'],
        input=text + '\n', capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr.strip()
    return json.loads(r.stdout.strip().splitlines()[0])['signs'], None

lexicon = json.load(open(CONV / 'lexicon.json', encoding='utf-8'))['entries']

n_lex_hit = n_lex_ok = n_heur_ok = 0
failures = []
for p in test:
    gold_signs, err = signs_of(p['m'], 'translit')
    if gold_signs is None:
        failures.append((p, 'gold-unconvertible: ' + (err or '')))
        continue
    if p['trc'] in lexicon:
        n_lex_hit += 1
        if lexicon[p['trc']]['spelling'] == p['m']:
            n_lex_ok += 1
    heur_signs, err = signs_of(p['trc'], 'auto')
    if heur_signs is None:
        failures.append((p, 'heur-unconvertible: ' + (err or '')))
        continue
    if heur_signs == gold_signs:
        n_heur_ok += 1
    else:
        failures.append((p, f'heur={heur_signs} gold={gold_signs}'))

n = len(test)
report = {
    'raw_pairs': len(RAW),
    'dropped': dict(dropped),
    'clean_pairs': len(dedup),
    'train': len(train),
    'test': n,
    'lexicon': {'in_lexicon': n_lex_hit, 'correct': n_lex_ok,
                'accuracy_on_test': round(n_lex_ok / n, 4) if n else None},
    'heuristic_auto': {'exact_sign_match': n_heur_ok,
                       'accuracy_on_test': round(n_heur_ok / n, 4) if n else None},
    'failures_shown': len(failures),
}
with open(HERE / 'kosh-pairs-clean.jsonl', 'w', encoding='utf-8') as f:
    for p in dedup:
        f.write(json.dumps({**p, 'split': 'test' if p in test else 'train'},
                           ensure_ascii=False) + '\n')
with open(HERE / 'REPORT.md', 'w', encoding='utf-8') as f:
    f.write('# ML spelling dataset v1 — KOSH/MPCD (M evidence)\n\n')
    f.write('Source: KOSH/MPCD dictionary API, full dump 2026-12-02 '
            f'({len(RAW)} entries with M evidence in work/kosh-all.xml).\n')
    f.write('Gold = `<trcEvid><lang>M</lang>` spelling, not the JSON `trl` '
            'field (different convention: tooth as t, waw as l, stress mark).\n\n')
    f.write(f"- raw M pairs: {len(RAW)}\n")
    f.write(f"- dropped: {dict(dropped)}\n")
    f.write(f"- clean pairs: {len(dedup)} (train {len(train)}, test {n}, seed 42)\n\n")
    f.write('## Baselines (test set, sign-sequence exact match)\n\n')
    f.write(f"- lexicon: {n_lex_ok}/{n} correct "
            f"({report['lexicon']['accuracy_on_test']:.1%}); "
            f"in lexicon: {n_lex_hit}/{n}\n")
    f.write(f"- heuristic (auto mode): {n_heur_ok}/{n} exact "
            f"({report['heuristic_auto']['accuracy_on_test']:.1%})\n\n")
    f.write('## Failure examples (first 20)\n\n')
    for p, why in failures[:20]:
        f.write(f"- `{p['trc']}` gold `{p['m']}` — {why}\n")
json.dump(report, open(HERE / 'report.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False, indent=1))
print('failures (first 10):')
for p, why in failures[:10]:
    print(' ', p['trc'], '->', p['m'], '|', why[:120])
