#!/usr/bin/env python3
"""Build dataset v2 for the Middle Persian spelling task (KOSH/MPCD M
evidence), adding back the pairs v1 dropped and carving a separate dev
split. The v1 90-word test set is kept VERBATIM so v2 is directly
comparable to v1.

Changes vs v1 (build_dataset.py):
1. Parenthesised pairs are kept: parentheses are stripped, keeping the
   letters inside -- the dictionary's best reading of an uncertain
   letter (e.g. 'm(y)rd' -> 'myrd', '(ʾ)ʾhwg' -> 'ʾʾhwg'). 45 paren
   entries -> 59 pairs (some have 2 variants). One stripped spelling
   keeps an in-variant space ('āgāh' -> 'ʾgʾ h'); kept as-is, like
   v1 kept 'rʾz qrwg'.
2. Variant-mismatch entries are aligned instead of keeping only the
   first pair:
   - (2 trc, 1 m): the m spelling is paired with the trc variant whose
     trailing '-' matches the m's trailing '-' (stem vs infinitive).
     This CORRECTS 44 v1 train pairs that were misaligned (infinitive
     paired with a stem spelling) and 4 v1 test pairs -- the 4 test
     pairs are kept verbatim anyway (fixed test set) and their aligned
     siblings are excluded from train/dev as leakage (see 4).
     2 entries are ambiguous (both trc variants match) -> first pair
     kept, as in v1.
   - (1 trc, 2 m): both spellings are kept as separate pairs (same
     trc, different gold -- genuine dictionary variation). Dedup is by
     (trc, m), not by trc alone. One bare fragment is dropped:
     'tōhm' -> '-g' (hyphen + single letter is not a spelling of a
     full word); the rule is: drop an m variant matching ^-[letter]$
     when the trc does not end with '-'.
3. Dedup by (trc, m) instead of trc alone.
4. Leakage guard (stricter than v1, which already had 12 train pairs
   sharing an entry with a test pair): from the train/dev pool drop
   any pair whose trc is a test word (2 pairs) and any pair from an
   entry that also produced a test pair (16 pairs -- morphological
   siblings of test words, e.g. the stem 'awištāb-' of test word
   'awištāftan', which would leak the test gold).
5. Dev split: ~80 pairs carved out of the train pool by trc-group
   (all spellings of one word stay together), shuffled with seed 7.
   Test = v1's exact 90 pairs (86 reproduced by the v2 rules; the 4
   misaligned ones force-added verbatim and tagged
   source='v1-test-forced').

Baselines on the (unchanged) test set are recomputed here as a check:
they must reproduce v1 exactly (lexicon 1/90, heuristic 17/90).
"""
import json, random, re, subprocess, sys, unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # 18_Raw_Pahlavi_Script
CONV = REPO / 'converter'
RAW = json.load(open(HERE / 'work' / 'kosh-pairs-m.json', encoding='utf-8'))
V1 = [json.loads(l) for l in open(HERE / 'kosh-pairs-clean.jsonl',
                                  encoding='utf-8')]

BAD_M = set('β!?>*/')
FRAGMENT = re.compile(r'^-[^-\s]$')  # bare hyphen + single character
DEV_TARGET = 80
DEV_SEED = 7


def split_vars(s):
    return [x.strip() for x in s.split(',') if x.strip()]


def align_variants(trc_vars, m_vars):
    """Return list of (trc, m) pairs for one entry (m already
    paren-stripped)."""
    if len(trc_vars) == len(m_vars):
        return list(zip(trc_vars, m_vars))
    if len(m_vars) == 1 and len(trc_vars) == 2:
        m = m_vars[0]
        match = [i for i, t in enumerate(trc_vars)
                 if t.endswith('-') == m.endswith('-')]
        if len(match) == 1:
            return [(trc_vars[match[0]], m)]
        return [(trc_vars[0], m)]  # ambiguous: first pair (v1 behaviour)
    if len(trc_vars) == 1 and len(m_vars) == 2:
        out = [(trc_vars[0], m) for m in m_vars
               if not (FRAGMENT.match(m) and not trc_vars[0].endswith('-'))]
        return out or [(trc_vars[0], m_vars[0])]
    return [(trc_vars[0], m_vars[0])]  # other shapes: first pair only


def main():
    v1_test = [p for p in V1 if p['split'] == 'test']
    test_pairs = {(p['trc'], p['m']) for p in v1_test}
    test_trcs = {p['trc'] for p in v1_test}
    test_entries = {p['entry_id'] for p in v1_test}
    v1_pairs = {(p['trc'], p['m']): p for p in V1}

    counts = Counter()
    generated = []
    for p in RAW:
        m = p['m']
        if any(ch in BAD_M for ch in m):
            counts['editorial_marks'] += 1
            continue
        m2 = m.replace('(', '').replace(')', '')
        pairs = align_variants(split_vars(p['trc']), split_vars(m2))
        for t, mm in pairs:
            t = unicodedata.normalize('NFC', t)
            mm = unicodedata.normalize('NFC', mm)
            src = 'paren' if p['has_paren'] else 'v1'
            generated.append({'trc': t, 'm': mm, 'entry_id': p['entry_id'],
                              'source': src})
            counts['generated'] += 1

    # Test set: v1's 90 pairs verbatim.
    test = []
    for p in v1_test:
        row = dict(p)
        row['source'] = ('v1-test-forced'
                         if (p['trc'], p['m']) not in
                         {(g['trc'], g['m']) for g in generated}
                         else row.get('source', 'v1'))
        row['split'] = 'test'
        test.append(row)
        if row['source'] == 'v1-test-forced':
            counts['test_forced'] += 1

    # Train/dev pool: generated pairs minus test pairs, minus leakage.
    pool, seen = [], set()
    for g in generated:
        key = (g['trc'], g['m'])
        if key in test_pairs:
            continue
        if g['trc'] in test_trcs:
            counts['leak_same_trc'] += 1
            continue
        if g['entry_id'] in test_entries:
            counts['leak_sibling_entry'] += 1
            continue
        if key in seen:
            counts['dup_pair'] += 1
            continue
        seen.add(key)
        pool.append({**g, 'split': 'train'})

    # Dev carve by trc-group, seed 7.
    by_trc = {}
    for p in pool:
        by_trc.setdefault(p['trc'], []).append(p)
    trcs = list(by_trc)
    random.Random(DEV_SEED).shuffle(trcs)
    dev_trcs, n_dev = set(), 0
    for t in trcs:
        if n_dev >= DEV_TARGET:
            break
        dev_trcs.add(t)
        n_dev += len(by_trc[t])
    dev = [p for p in pool if p['trc'] in dev_trcs]
    train = [p for p in pool if p['trc'] not in dev_trcs]
    for p in dev:
        p['split'] = 'dev'
    counts['paren_pairs_in_pool'] = sum(1 for p in pool if p['source'] == 'paren')

    rows = train + dev + test
    with open(HERE / 'kosh-pairs-v2.jsonl', 'w', encoding='utf-8') as f:
        for p in rows:
            f.write(json.dumps(p, ensure_ascii=False) + '\n')

    # Baselines on the unchanged test set (must reproduce v1 exactly).
    def signs_of(text, mode):
        r = subprocess.run(
            [sys.executable, str(CONV / 'translit_to_book_pahlavi.py'),
             '--mode', mode, '--target', 'signs', '--format', 'jsonl', '-'],
            input=text + '\n', capture_output=True, text=True)
        if r.returncode != 0:
            return None
        return json.loads(r.stdout.strip().splitlines()[0])['signs']

    lexicon = json.load(open(CONV / 'lexicon.json',
                             encoding='utf-8'))['entries']
    n_lex_hit = n_lex_ok = n_heur_ok = 0
    for p in test:
        gs = signs_of(p['m'], 'translit')
        if p['trc'] in lexicon:
            n_lex_hit += 1
            if lexicon[p['trc']]['spelling'] == p['m']:
                n_lex_ok += 1
        hs = signs_of(p['trc'], 'auto')
        if hs is not None and hs == gs:
            n_heur_ok += 1

    report = {
        'raw_entries': len(RAW),
        'counts': dict(counts),
        'pairs': {'train': len(train), 'dev': len(dev), 'test': len(test),
                  'total': len(rows)},
        'test_set': 'v1 verbatim (seed 42); 4 misaligned pairs force-added',
        'dev': {'size': len(dev), 'seed': DEV_SEED,
                'carve': 'by trc-group from train pool'},
        'baselines_test': {
            'lexicon': {'in_lexicon': n_lex_hit, 'correct': n_lex_ok},
            'heuristic_auto_sign_exact': n_heur_ok},
    }
    json.dump(report, open(HERE / 'report_v2.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
