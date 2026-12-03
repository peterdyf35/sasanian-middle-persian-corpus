#!/usr/bin/env python3
"""Build dataset v5 for the Middle Persian spelling task: the
LEMMA-DISJOINT rebuild (user decision 2026-12-03, file
-__-__T-986fbfc1.md, item 3).

Why: the v1/v2/v3 90-word test set is NOT lemma-disjoint from train
(12/90 share an entry_id with a train word), 17-19 documented-lexicon
entries come from that test split, and the v1 checkpoint was selected
ON the test set. None of the 45/90 (v1), 36/90 (v2) or 52/90
(v3 hybrid) numbers is a clean independent benchmark.

What v5 changes (everything else follows the v2/v3 pair-generation
rules verbatim):
1. LEMMA GROUPS: pairs are grouped by union-find over shared
   entry_id OR shared trc string. This merges (a) the infinitive +
   stem variants of one KOSH entry (e.g. 'abaxsayidan, abaxsay-'),
   and (b) the 16 headwords that appear as TWO KOSH entries
   (e.g. 'abar', 'abzar' -- homonyms / duplicate entries). The
   group label (`lemma`) is the alphabetically-first trc in the
   component. Splitting is by GROUP, so no lemma, entry_id or trc
   string can appear in two splits. Verified by asserts.
2. SPLIT: train 75% / dev 10% / test 15% by pair count, shuffled (the validation split is named 'dev' because train_seq2seq_v3.py / ensemble_eval.py select checkpoints on the 'dev' split)
   with SEED = 20261203 (recorded in dataset-v5.json and in every
   row's file-level manifest). Checkpoint selection is on DEV (validation) only;
   TEST is touched only by final evaluation.
3. LEAKAGE FLAGS (per pair): `in_documented_lexicon` (trc is one of
   the 247 transliterations of the documented lexicon, 251 entries,
   read-only from the matres-lexicon-exp branch -- see
   doc-lexicon-trcs.json for provenance), `doc_lexicon_leakage`
   (the 19 old-test words whose lexicon entry IS the old test gold
   -- see below), `in_converter_lexicon` (converter/lexicon.json
   keys: ud, dad, u), `in_huzwaresh_lexicon` (huzwaresh-lexicon
   keys, 21 entries). Flagged words are NOT removed from test
   (that would bias it); metrics are reported both on the full test
   and on the unflagged subset, and the unflagged subset is the
   headline for any lexicon-using baseline.
4. HISTORICAL TEST: the old 90-word v1 test set is preserved
   verbatim in kosh-pairs-v1-test-historical.jsonl and is NEVER
   presented again as an independent benchmark. Note: the new model
   may have trained on some of those 90 words (they are redistributed
   by the new split), so re-scoring it is historical only.
5. SIZE: the pool is still the KOSH M pairs (903 entries -> 944
   pairs after the v3 one-gold-per-trc dedup). A 15% test is ~140
   words instead of 90. KOSH is exhausted (932 entries with M in the
   full dictionary; 903 in work/kosh-pairs-m.json); OpenAMPD
   spellings are NOT imported as gold (their contract differs from
   KOSH M -- v3 audit: 44.2% agreement) and TITUS has no spelling
   layer, so the pool cannot grow from those sources.

The 19 vs 17 discrepancy: the matres report cited 17 documented-
lexicon entries from the seq2seq test split. Recount by the
exact-match rule (transliteration in the old 90-word test AND
written_form == old test gold) gives 19; the independent rule
(KOSH entry_id in the old-test entry set) gives the IDENTICAL 19.
The 19 are: -bed, abresom, dad, histan, hunarawand, im, kiswar,
ke, meh, pahikar, piring, uzdes, winardan, wisbed, wisay-, zistan,
er-kas, oy, ozan-. The counting rule behind the cited 17 is not
reproducible from the repo, so the discrepancy is unresolved; the
operative flag for the NEW test set is in_documented_lexicon (all
247 documented transliterations), which covers every documented-
lexicon word regardless of which 17-subset was meant.

Pair-generation rules (unchanged from v2/v3):
- entries with editorial marks (BAD_M) are dropped;
- parentheses stripped, keeping the letters inside;
- (2 trc, 1 m): pair with the trc variant whose trailing '-'
  matches the m's trailing '-', else the first;
- (1 trc, 2 m): both spellings kept, then the v3 dedup keeps the
  FIRST-listed spelling per trc (recorded in dropped_multi_gold);
- (n trc, n m): zipped; other shapes: first pair only;
- dedup by (trc, m).

Outputs (all in this directory):
- kosh-pairs-v5.jsonl (rows: trc, m, entry_id, lemma,
  lemma_group_size, source, split, in_documented_lexicon,
  doc_lexicon_leakage, in_converter_lexicon, in_huzwaresh_lexicon)
- kosh-pairs-v1-test-historical.jsonl (the old 90, verbatim)
- dataset-v5.json (manifest: seed, sizes, lemma counts, flag
  counts, dropped multi-golds, verification results)

Usage: ~/workspace/venvs/mp-lm/bin/python build_dataset_v5.py
(or plain python3 -- no torch needed)
"""
import json, random, re, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
RAW = json.load(open(HERE / 'work' / 'kosh-pairs-m.json',
                     encoding='utf-8'))
V3 = [json.loads(l) for l in open(HERE / 'kosh-pairs-v3.jsonl',
                                  encoding='utf-8')]
DOC_LEX = json.load(open(HERE / 'doc-lexicon-trcs.json',
                         encoding='utf-8'))
CONV_LEX = json.load(open(REPO / 'converter' / 'lexicon.json',
                          encoding='utf-8'))['entries']
HUZZ_LEX = json.load(open(HERE / 'huzwaresh-lexicon.json',
                          encoding='utf-8'))['entries']

SEED = 20261203
TARGETS = {'train': 0.75, 'dev': 0.10, 'test': 0.15}

BAD_M = set('β!?>*/')
FRAGMENT = re.compile(r'^-[^-\s]$')


def split_vars(s):
    return [x.strip() for x in s.split(',') if x.strip()]


def align_variants(trc_vars, m_vars):
    """v2 rules, verbatim."""
    if len(trc_vars) == len(m_vars):
        return list(zip(trc_vars, m_vars))
    if len(m_vars) == 1 and len(trc_vars) == 2:
        m = m_vars[0]
        match = [i for i, t in enumerate(trc_vars)
                 if t.endswith('-') == m.endswith('-')]
        if len(match) == 1:
            return [(trc_vars[match[0]], m)]
        return [(trc_vars[0], m)]
    if len(trc_vars) == 1 and len(m_vars) == 2:
        out = [(trc_vars[0], m) for m in m_vars
               if not (FRAGMENT.match(m) and not trc_vars[0].endswith('-'))]
        return out or [(trc_vars[0], m_vars[0])]
    return [(trc_vars[0], m_vars[0])]


def main():
    # ---------------------------------------------------------- generate
    counts = Counter()
    generated = []
    for p in RAW:
        if any(ch in BAD_M for ch in p['m']):
            counts['editorial_marks'] += 1
            continue
        m2 = p['m'].replace('(', '').replace(')', '')
        pairs = align_variants(split_vars(p['trc']), split_vars(m2))
        for t, mm in pairs:
            t = unicodedata.normalize('NFC', t)
            mm = unicodedata.normalize('NFC', mm)
            src = 'paren' if p['has_paren'] else 'v1'
            generated.append({'trc': t, 'm': mm,
                              'entry_id': p['entry_id'], 'source': src})
            counts['generated'] += 1

    # dedup by (trc, m)
    seen, pool = set(), []
    for g in generated:
        key = (g['trc'], g['m'])
        if key in seen:
            counts['dup_pair'] += 1
            continue
        seen.add(key)
        pool.append(g)

    # v3 rule, applied GLOBALLY (before splitting): one gold per trc,
    # first-listed M variant wins; the rest are recorded, not silently
    # dropped.
    by_trc = defaultdict(list)
    for g in pool:
        by_trc[g['trc']].append(g)
    dropped_multi = []
    deduped = []
    for trc, gs in by_trc.items():
        if len(gs) > 1:
            dropped_multi.append({'trc': trc, 'kept': gs[0]['m'],
                                  'dropped': [q['m'] for q in gs[1:]],
                                  'entry_ids': [q['entry_id'] for q in gs]})
        deduped.append(gs[0])
    counts['multi_gold_trc_deduped'] = len(dropped_multi)

    # ----------------------------------------------------- lemma groups
    # Union-find over pairs sharing an entry_id or a trc string.
    parent = list(range(len(deduped)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_entry, by_trc_str = defaultdict(list), defaultdict(list)
    for i, g in enumerate(deduped):
        by_entry[g['entry_id']].append(i)
        by_trc_str[g['trc']].append(i)
    for group in list(by_entry.values()) + list(by_trc_str.values()):
        for j in group[1:]:
            union(group[0], j)
    comps = defaultdict(list)
    for i in range(len(deduped)):
        comps[find(i)].append(i)
    comp_list = list(comps.values())
    lemma_of = {}
    for members in comp_list:
        label = min(deduped[i]['trc'] for i in members)  # headword
        for i in members:
            lemma_of[i] = (label, len(members))
    n_multi_entry = sum(1 for m in comp_list
                        if len({deduped[i]['entry_id'] for i in m}) > 1)
    n_multi_trc = sum(1 for m in comp_list
                      if len({deduped[i]['trc'] for i in m}) > 1)
    counts['lemma_groups'] = len(comp_list)
    counts['lemma_groups_multi_entry'] = n_multi_entry
    counts['lemma_groups_multi_trc'] = n_multi_trc
    counts['largest_lemma_group'] = max(len(m) for m in comp_list)

    # ------------------------------------------------------------ split
    rng = random.Random(SEED)
    order = list(range(len(comp_list)))
    rng.shuffle(order)
    target_n = {k: round(v * len(deduped)) for k, v in TARGETS.items()}
    # fix rounding so the targets sum to the pool size
    target_n['train'] += len(deduped) - sum(target_n.values())
    assigned = {'train': 0, 'dev': 0, 'test': 0}
    split_of_comp = {}
    for ci in order:
        size = len(comp_list[ci])
        # split furthest below its target fraction
        split = min(TARGETS,
                    key=lambda s: assigned[s] / max(1, target_n[s]))
        split_of_comp[ci] = split
        assigned[split] += size

    doc_trcs = set(DOC_LEX['transliterations'])
    leak_trcs = set(DOC_LEX['old_test_leakage_19'])
    rows = []
    for ci, members in enumerate(comp_list):
        split = split_of_comp[ci]
        for i in members:
            g = deduped[i]
            label, gsize = lemma_of[i]
            rows.append({'trc': g['trc'], 'm': g['m'],
                         'entry_id': g['entry_id'], 'lemma': label,
                         'lemma_group_size': gsize,
                         'source': g['source'], 'split': split,
                         'in_documented_lexicon': g['trc'] in doc_trcs,
                         'doc_lexicon_leakage': g['trc'] in leak_trcs,
                         'in_converter_lexicon': g['trc'] in CONV_LEX,
                         'in_huzwaresh_lexicon': g['trc'] in HUZZ_LEX})
    rows.sort(key=lambda r: (r['split'], r['lemma'], r['trc']))

    # ------------------------------------------------------- verification
    def check_no_shared(key):
        seen_key = {}
        for r in rows:
            v = r[key]
            if v in seen_key and seen_key[v] != r['split']:
                return False, v
            seen_key[v] = r['split']
        return True, None

    verif = {}
    for key in ('lemma', 'entry_id', 'trc'):
        ok, bad = check_no_shared(key)
        verif[f'no_{key}_across_splits'] = ok
        if not ok:
            verif[f'violating_{key}'] = bad
    split_counts = Counter(r['split'] for r in rows)
    lemma_counts = {s: len({r['lemma'] for r in rows if r['split'] == s})
                    for s in TARGETS}
    flag_counts = {
        s: {'in_documented_lexicon':
            sum(1 for r in rows if r['split'] == s
                and r['in_documented_lexicon']),
            'doc_lexicon_leakage':
            sum(1 for r in rows if r['split'] == s
                and r['doc_lexicon_leakage']),
            'in_converter_lexicon':
            sum(1 for r in rows if r['split'] == s
                and r['in_converter_lexicon']),
            'in_huzwaresh_lexicon':
            sum(1 for r in rows if r['split'] == s
                and r['in_huzwaresh_lexicon'])}
        for s in TARGETS}
    # every flagged test word must be identifiable; leakage words in
    # test are flagged (they are -- by construction), report the count
    verif['test_doc_lexicon_leakage_flagged'] = \
        flag_counts['test']['doc_lexicon_leakage']
    verif['all_splits_pairwise_lemma_disjoint'] = all(
        verif[f'no_{k}_across_splits'] for k in ('lemma', 'entry_id', 'trc'))

    # ------------------------------------------------- historical test 90
    old_test = [dict(r) for r in V3 if r['split'] == 'test']
    assert len(old_test) == 90
    # verify it is exactly v1's test (same (trc, m) pairs as
    # kosh-pairs-clean.jsonl test rows)
    v1 = [json.loads(l) for l in open(HERE / 'kosh-pairs-clean.jsonl',
                                      encoding='utf-8')]
    v1_test = {(p['trc'], p['m']) for p in v1 if p['split'] == 'test'}
    assert {(p['trc'], p['m']) for p in old_test} == v1_test
    hist_rows = []
    for p in old_test:
        hist_rows.append({**p, 'note': 'HISTORICAL ONLY -- v1 90-word '
                          'test set, preserved verbatim; NOT an '
                          'independent benchmark (12/90 share an '
                          'entry_id with v1 train; checkpoint selected '
                          'on it in v1; 19 of its words are in the '
                          'documented lexicon with their gold spelling)'})

    # ------------------------------------------------------------ write
    with open(HERE / 'kosh-pairs-v5.jsonl', 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with open(HERE / 'kosh-pairs-v1-test-historical.jsonl', 'w',
              encoding='utf-8') as f:
        for r in hist_rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    manifest = {
        'version': 'v5-lemma-disjoint',
        'seed': SEED,
        'targets': TARGETS,
        'target_pair_counts': target_n,
        'pool': {'raw_entries': len(RAW), 'generated_pairs': len(pool),
                 'deduped_pairs': len(deduped),
                 'counts': dict(counts)},
        'splits': {s: split_counts[s] for s in TARGETS},
        'lemmas_per_split': lemma_counts,
        'total_lemma_groups': len(comp_list),
        'flag_counts_per_split': flag_counts,
        'dropped_multi_gold': dropped_multi,
        'verification': verif,
        'historical_test_90': 'kosh-pairs-v1-test-historical.jsonl '
                              '(v1 verbatim, NOT a benchmark)',
        'notes': [
            'Checkpoint selection on DEV (validation) only; TEST for final eval only.',
            'doc_lexicon_leakage words are flagged, not removed.',
            'OpenAMPD spellings NOT imported as gold; TITUS has no '
            'spelling layer; KOSH M is exhausted -- pool cannot grow '
            'from these sources.',
        ],
    }
    json.dump(manifest, open(HERE / 'dataset-v5.json', 'w',
                             encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(manifest, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
