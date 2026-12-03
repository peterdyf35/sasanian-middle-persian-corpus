#!/usr/bin/env python3
"""Build dataset v3 for the Middle Persian spelling task.

Audit findings (see REPORT.md v3 section for the full audit):
- OpenAMPD TEI: 4,597 line-aligned (trl-token, transcription-token)
  pairs, but the trl spelling convention differs from KOSH M:
  best deterministic conversion (variant C, tuned on NON-TEST words)
  agrees with KOSH M on only 44.2% of non-test KOSH-known words.
  The rest differ by defective matres, mater choice, metathesis and
  the old-system voicing. => OpenAMPD pairs are used for PRE-TRAINING
  (auxiliary task, real manuscript spellings) and for the huzwāresh
  lexicon, NOT as direct gold training data.
- TITUS: transliteration only, no spelling layer. No pairs.
- KOSH: exhausted (M evidence fully used in v2; gram is ~always
  None; P/J/N trcEvid is not Middle Persian).
- Page 35 (user's report): 3 of 4 verifiable pairs disagree with
  KOSH M (r-with-lamed, defective matres). Excluded from training;
  saved as a record only.

v3 changes vs v2:
1. Train/dev deduped to ONE gold per trc (first-listed M variant);
   v2 kept both spellings for 11 train + 5 dev trcs (conflicting
   supervision: the model cannot satisfy both). Test is UNCHANGED
   (v1's 90 verbatim).
2. Huzwāresh lexicon (huzwaresh-lexicon.json): heterogram-written
   function words -> M spelling, each with a source. From OpenAMPD
   heterogram attestations + KOSH M + the user's page-35 report.
   kart/kard is EXPLICITLY phonetic (klt), NOT OBYDWN (user's report).
3. OpenAMPD pre-training set (openampd-pretrain.jsonl): converted
   phonetic pairs (variant C) + heterogram pairs via the lexicon,
   with provenance and a leakage guard against the test set.
4. Page-35 pairs saved as a record only (page35-pairs.jsonl).
"""
import json, re, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = [json.loads(l) for l in open(HERE / 'kosh-pairs-v2.jsonl',
                                  encoding='utf-8')]
KOSH = json.load(open(HERE / 'work' / 'kosh-pairs-m.json',
                      encoding='utf-8'))
OA = json.load(open(HERE / 'work' / 'v3-audit' / 'openampd-pairs-raw.json',
                    encoding='utf-8'))

kosh_m = {}
for p in KOSH:
    for t in p['trc'].split(','):
        t = unicodedata.normalize('NFC', t.strip())
        if t and t not in kosh_m:
            kosh_m[t] = unicodedata.normalize('NFC', p['m'].split(',')[0].strip())

TEST_TRCS = {p['trc'] for p in V2 if p['split'] == 'test'}

# ---------------------------------------------------------------- v3 direct
# One gold per trc in train/dev (first-listed variant); test verbatim.
seen = defaultdict(list)
for p in V2:
    seen[(p['split'], p['trc'])].append(p)
v3, dropped_multi = [], []
for (split, trc), ps in seen.items():
    if split == 'test':
        v3.extend(ps)
        continue
    if len(ps) > 1:
        dropped_multi.append({'trc': trc, 'split': split,
                              'kept': ps[0]['m'],
                              'dropped': [q['m'] for q in ps[1:]]})
    v3.append(ps[0])
with open(HERE / 'kosh-pairs-v3.jsonl', 'w', encoding='utf-8') as f:
    for p in v3:
        f.write(json.dumps(p, ensure_ascii=False) + '\n')

# ------------------------------------------------------- huzwāresh lexicon
# Heterogram attestations from OpenAMPD: (trc word, heterogram, count).
het = defaultdict(Counter)   # trc -> {heterogram: count}
het_docs = defaultdict(set)
for a, b, d in OA:
    bl = b.lower()
    # heterogram tokens: contain an uppercase letter sequence that is a
    # known heterogram, or are all-uppercase (Aramaic spelling)
    if re.search(r'[A-ZḤṬẔ]{2,}', a) and not re.search(r'[a-z]', a):
        het[bl][a] += 1
        het_docs[bl].add(d)
# Curated heterogram -> (trc, M spelling, gloss, source) mapping.
# M spelling from KOSH M first; phonetic OpenAMPD attestation second.
# Words with no sourced M spelling are OMITTED (never guessed).
LEX = [
    # trc, heterogram(s), gloss, M spelling, source
    ('ud', ['W'], 'and', 'ʾwd',
     "KOSH/MPCD dictionary, entry 'ud' (id 8b2ad0edae21f9cd360cba69cb5bcc1af815a362), trcEvid M: ʾwd; heterogram W attested 214x in OpenAMPD"),
    ('pad', ['PWN'], 'to, in, at', 'pd',
     "KOSH/MPCD dictionary, entry 'pad', trcEvid M: pd; heterogram PWN attested 83x in OpenAMPD"),
    ('az', ['MN'], 'from', 'ʾc',
     "KOSH/MPCD dictionary, entry 'az', trcEvid M: ʾc (first of two variants ʾc/zʾ); heterogram MN attested 113x in OpenAMPD"),
    ('ān', ['ZK', 'ẔK', 'ẔK'], 'that', 'hʾn',
     "KOSH/MPCD dictionary, entry 'ān', trcEvid M: hʾn; heterogram ZK attested 87x in OpenAMPD"),
    ('kē', ['MNW'], 'who, which, that', 'ky',
     "KOSH/MPCD dictionary, entry 'kē', trcEvid M: ky; heterogram MNW attested 15x in OpenAMPD"),
    ('nē', ['Lʾ'], 'not', 'ny',
     "KOSH/MPCD dictionary, entry 'nē', trcEvid M: ny; heterogram Lʾ attested 6x in OpenAMPD"),
    ('ī', ['Y'], 'ezāfe / relative', 'y',
     "KOSH/MPCD dictionary, entry 'ī', trcEvid M: y(g) (parenthesised g dropped, as in dataset v2); heterogram Y attested 355x in OpenAMPD"),
    ('ō', ['ʿL'], 'to, towards', 'ʾw',
     "KOSH/MPCD dictionary, entry 'ō', trcEvid M: ʾw; heterogram ʿL attested 87x in OpenAMPD"),
    ('ēn', ['ZNH', 'ẔNH', 'ẔNH'], 'this', 'yn',
     "KOSH/MPCD dictionary, entry 'ēn', trcEvid M: yn; heterogram ZNH attested 57x in OpenAMPD"),
    ('čē', ['MH'], 'what, why', 'cy',
     "KOSH/MPCD dictionary, entry 'čē', trcEvid M: cy; heterogram MH attested 6x in OpenAMPD"),
    ('kū', ['ʾYK', 'ʾYḴ'], 'where', 'kw',
     "KOSH/MPCD dictionary, entry 'kū', trcEvid M: kw; heterogram ʾYK attested 19x in OpenAMPD"),
    ('andar', ['ḆYN', 'BYN'], 'in, into', 'ʾndr',
     "KOSH/MPCD dictionary, entry 'andar', trcEvid M: ʾndr; heterogram BYN attested 9x in OpenAMPD"),
    ('ka', ['ʾMT', 'ʾMṬ'], 'when, if', 'kʾ',
     "KOSH/MPCD dictionary, entry 'ka', trcEvid M: kʾ; heterogram ʾMT attested 9x in OpenAMPD"),
    ('māh', ['BYRḤ', 'BYRḤ'], 'month, moon', 'mʾh',
     "Phonetic spelling mʾh attested 1x in OpenAMPD (MP corpus); heterogram BYRḤ attested 74x; no KOSH M evidence for 'māh'"),
    ('mard', ['GBRʾ'], 'man', 'myrd',
     "KOSH/MPCD dictionary, entry 'mard', trcEvid M: m(y)rd (parenthesised y kept, as in dataset v2); heterogram GBRʾ attested 9x in OpenAMPD"),
    ('pus', ['BRH'], 'son', 'pwsr',
     "KOSH/MPCD dictionary, entry 'pus', trcEvid M: pwsr; heterogram BRH attested in OpenAMPD"),
    ('kas', ['ʾYŠ', 'ʾYS'], 'person, someone', 'ks',
     "KOSH/MPCD dictionary, entry 'kas', trcEvid M: ks; heterogram ʾYŠ attested in OpenAMPD"),
    ('any', ['ʾḤRN', 'ʾHRN'], 'other, any', 'ʾny',
     "KOSH/MPCD dictionary, entry 'any', trcEvid M: ʾn(y) (parenthesised y kept, as in dataset v2); heterogram ʾḤRN attested in OpenAMPD"),
    ('man', ['L'], 'me', 'mn',
     "KOSH/MPCD dictionary, entry 'man', trcEvid M: mn; heterogram L attested in OpenAMPD"),
    ('may', ['ḤS', 'HS'], 'wine', 'my',
     "KOSH/MPCD dictionary, entry 'may', trcEvid M: my; heterogram ḤS attested in OpenAMPD"),
    ('dād', ['YḤBWNṭ', 'YḤBWNṭˈ'], 'gave, created; law', 'dʾd',
     "KOSH/MPCD dictionary, entry 'dād' n=1, trcEvid M: dʾd; heterogram YḤBWNṭ attested 32x in OpenAMPD (verb); same spelling as the converter lexicon entry"),
]
entries = {}
for trc, hets, gloss, spelling, source in LEX:
    att = sum(het[trc][h] for h in hets if h in het[trc])
    entries[trc] = {'gloss': gloss, 'heterogram': '+'.join(hets),
                    'openampd_attestations': att, 'spelling': spelling,
                    'source': source}
lexicon = {
    '_comment': ('Attested Book Pahlavi spellings for frequent function '
                 'words written with Aramaic heterograms (huzwāresh) in '
                 'the manuscripts. Each entry has a dictionary source; '
                 'words with no sourced M spelling (e.g. sāl, dēn, bun) '
                 'are OMITTED, never guessed. EXPLICIT NEGATIVE RULE '
                 '(user\'s page-35 report): the verb kard/kart is written '
                 'PHONETICALLY (klt), NOT with the heterogram OBYDWN -- '
                 'do not "correct" it to a heterogram. Format matches '
                 'converter/lexicon.json (entries keyed by transliteration, '
                 'each with spelling + source).'),
    'entries': entries}
json.dump(lexicon, open(HERE / 'huzwaresh-lexicon.json', 'w',
                        encoding='utf-8'), ensure_ascii=False, indent=1)

# ------------------------------------------------- OpenAMPD pre-training set
# Variant C conversion (tuned on non-test words): ṭ->d, d->y, l->r, c->z,
# k->k, t->d, p->p; stress marks dropped; combining dot-below dropped.
# Uppercase letters map like their lowercase counterparts (MPCD stored
# scheme lists both cases for the same sign); tokens that ARE a known
# heterogram are routed to the lexicon FIRST, before any conversion.
MAP_C = {'ṭ': 'd', 'd': 'y', 'l': 'r', 'c': 'z', 'k': 'k', 't': 'd',
         'p': 'p', 'g': 'g', 'b': 'b', 'm': 'm', 'n': 'n', 's': 's',
         'h': 'h', 'w': 'w', 'y': 'y', 'z': 'z', 'š': 'š', 'r': 'r',
         'ʾ': 'ʾ', 'ẕ': 'z', 'ḥ': 'x', 'ʿ': 'ʿ', 'q': 'q', 'f': 'f',
         'j': 'j', 'x': 'x', 'č': 'c',
         'Ṭ': 'd', 'D': 'y', 'L': 'r', 'C': 'z', 'K': 'k', 'T': 'd',
         'P': 'p', 'G': 'g', 'B': 'b', 'M': 'm', 'N': 'n', 'S': 's',
         'H': 'h', 'W': 'w', 'Y': 'y', 'Z': 'z', 'Š': 'š', 'R': 'r',
         'Ḥ': 'x', 'Ẕ': 'z'}
# Known heterograms (normalised: stress marks, parens and combining
# dot-below stripped). Any token normalising to one of these is a
# heterogram, not a phonetic spelling. (Heterograms whose word has no
# sourced M spelling -- e.g. LKWM/smah, YḤWWNṭ/būd, YKʿYMW/ēstēd --
# are dropped, never converted phonetically into garbage.)
KNOWN_HET = {'W', 'PWN', 'MN', 'ZK', 'MNW', 'Lʾ', 'Y', 'ʿL', 'CL', 'ZNH',
             'MH', 'ʾYK', 'BYN', 'ʾMT', 'BYRH', 'SNT', 'GBRʾ', 'YHBWNt',
             'YHBWN', 'SPYL', 'ʾDWNK', 'MTʾ', 'YHWWNt', 'HST',
             'ZKʾ', 'MNWʾ', 'ʾL', 'LʾY', 'BYT', 'ʾBYT',
             'L', 'YDH', 'ʾYS', 'BRH', 'HS', 'NYSH', 'HTYMWNT',
             'MKBLWNym', 'LʿYN', 'NKSY', 'Hg', 'KHDH', 'GBʾ', 'KN',
             'LYDWNt', 'HZYTNT', 'nc', 'YHBWNyts', 'BʿYHWN', 'YʾTWN',
             'LKWM', 'YKʿYMW', 'YKʿYMWNYt'}
STRESS = set("'ʼ\u02c8\u2032\u2019\u02bc")


def convert_trl(s):
    """Variant E: like C, but a word-initial c/t stays unvoiced
    (44.7% exact vs KOSH M on non-test words, best of the variants)."""
    s = unicodedata.normalize('NFC', s)
    out = []
    for i, ch in enumerate(s):
        if ch in STRESS or ch in '()[]':
            continue
        if ch == '̣':
            continue
        if i == 0 and ch in ('c', 't'):
            out.append(ch)
        else:
            out.append(MAP_C.get(ch, '?'))
    return ''.join(out)


def explainable(trc, m):
    """Every consonant of the converted spelling must be explainable by
    some letter of the transliteration (via the known sign/reading
    correspondences). Catches line-misalignments (e.g. xwāstag <- NKSY).
    Matres (ʾ, y, w) are skipped: they can be vowels or consonants."""
    explain = {'d': set('dtx'), 't': set('td'), 'g': set('gk'),
               'k': set('kg'), 'z': set('zcṣ'), 'c': set('cčṣz'),
               'b': set('bpf'), 'p': set('pbf'), 's': set('sh'),
               'h': set('hx'), 'x': set('xh'), 'š': set('š'),
               'r': set('r'), 'l': set('r'), 'n': set('n'),
               'm': set('m'), 'f': set('f'), 'j': set('j'),
               'q': set('q'), 'ḥ': set('ḥ'), 'ʿ': set('ʿ')}
    trc_letters = set(trc)
    for ch in m:
        if ch in ('ʾ', 'y', 'w', '-'):
            continue
        allowed = explain.get(ch)
        if allowed is None:
            return False
        if not (allowed & trc_letters):
            return False
    return True


def norm_het(s):
    """Normalise a trl token for heterogram matching: NFKD (so Ẕ->Z,
    Ṭ->T, Ḥ->H, Š->S), strip combining marks, stress marks, parens."""
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = ''.join(c for c in s if c not in STRESS and c not in '()[]')
    return s


def clean_trc(b):
    b = unicodedata.normalize('NFC', b.strip().lower())
    b = b.lstrip('*').rstrip('.,;:!?')
    return b


def sibling_of_test(trc):
    """Conservative leakage guard: same word (modulo trailing '-'), or
    sharing a 5+ char prefix with any test word (morphological sibling)."""
    t = trc.rstrip('-')
    for tt in TEST_TRCS:
        u = tt.rstrip('-')
        if t == u:
            return True
        if len(t) >= 5 and len(u) >= 5 and (t[:5] == u[:5] or u[:5] == t[:5]):
            return True
    return False


BAD_TOK = re.compile(r'[\[\](){}©$0-9!?*_/\\]')
pretrain, seen_pt = [], set()
counts = Counter()
suspicious = []
dropped_mis = []
for a, b, d in OA:
    trc = clean_trc(b)
    if not trc or BAD_TOK.search(a) or BAD_TOK.search(trc):
        counts['dropped_bad_token'] += 1
        continue
    if sibling_of_test(trc):
        counts['dropped_test_leak'] += 1
        continue
    # Heterogram token (known heterogram, after normalisation) -> M
    # spelling via the lexicon (if the word has one).
    if norm_het(a) in KNOWN_HET:
        if trc in entries:
            m = entries[trc]['spelling']
            kind = 'heterogram_via_lexicon'
        else:
            counts['dropped_heterogram_no_lexicon'] += 1
            continue
    else:
        m = convert_trl(a)
        if '?' in m or not m:
            counts['dropped_unconvertible'] += 1
            continue
        if not explainable(trc, m):
            counts['dropped_misaligned'] += 1
            dropped_mis.append({'trc': trc, 'm': m, 'trl_token': a,
                                'doc': d})
            continue
        kind = 'phonetic_converted'
    key = (trc, m)
    if key in seen_pt:
        counts['dup'] += 1
        continue
    seen_pt.add(key)
    # Flag gross length mismatches (probable line-misalignment) for review.
    sus = abs(len(m) - len(trc)) >= 3
    if sus:
        suspicious.append({'trc': trc, 'm': m, 'trl_token': a, 'doc': d})
    pretrain.append({'trc': trc, 'm': m, 'kind': kind, 'trl_token': a,
                     'doc': d, 'source': 'OpenAMPD TEI (03_OpenAMPD)',
                     'conversion': 'variant-C trl->M (see build_dataset_v3.py)',
                     'suspicious_length': sus})
    counts['kept_' + kind] += 1
counts['suspicious_length_flagged'] = len(suspicious)
json.dump(suspicious, open(HERE / 'work' / 'v3-audit' / 'openampd-suspicious.json',
                           'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(dropped_mis, open(HERE / 'work' / 'v3-audit' / 'openampd-dropped-misaligned.json',
                             'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(HERE / 'openampd-pretrain.jsonl', 'w', encoding='utf-8') as f:
    for p in pretrain:
        f.write(json.dumps(p, ensure_ascii=False) + '\n')

# ------------------------------------------------------------- page-35 record
P35 = [
    ('hakarč', 'hklc'), ('hēč', 'ʾyc'), ('kār', 'kʾl'), ('ī', 'Y'),
    ('nēwag', 'nywk'), ('nē', 'Lʾ'), ('kard', 'klt'), ('saxt', 'sht'),
    ('framūd', 'plmwt'), ('ud', 'W'), ('bār', 'bʾl'),
    ('a-dādīhā', 'ʾdʾtyhʾ'), ('garān', 'glʾn'), ('pad', 'PWN'),
    ('kust', 'kwst'), ('nēmrōz', 'nymlwc'), ('šahrestān', 'štlstʾn'),
    ('kābul', 'kʾpwl'), ('ardašīr', 'ʾlthštl'),
    ('spandyādān', 'spndyʾtʾn'), ('kirmān', 'klmʾn'),
    ('pērōzān', 'pylwcʾn'), ('zarand', 'zlnd'), ('naxwist', 'nhwst'),
    ('gizistag', 'gwcstk'), ('frāsyāb', 'plʾsyʾk'), ('tūr', 'twl'),
    ('bōwandag-tar', 'bwndktl'), ('ān', 'ZK'), ('dānāg-tar', 'dʾnʾktl'),
]
with open(HERE / 'page35-pairs.jsonl', 'w', encoding='utf-8') as f:
    for trc, m in P35:
        f.write(json.dumps(
            {'trc': trc, 'm': m,
             'source': "User's page-35 report (telegram-bot/media/287167862.md), layer-الف print spelling",
             'note': 'RECORD ONLY -- NOT training data: 3 of 4 verifiable pairs disagree with KOSH M (r-with-lamed, defective matres)',
             'in_test': trc in TEST_TRCS}, ensure_ascii=False) + '\n')

# ------------------------------------------------------------------- manifest
def split_counts(rows):
    c = Counter(p['split'] for p in rows)
    return {k: c[k] for k in ('train', 'dev', 'test')}

manifest = {
    'v3_direct': split_counts(v3),
    'v3_direct_total': len(v3),
    'dedup_multi_gold_dropped': dropped_multi,
    'test_set': 'v1 verbatim (90 words, seed 42) -- UNCHANGED',
    'huzwaresh_lexicon_entries': len(entries),
    'huzwaresh_lexicon_omitted_no_source': ['sāl', 'dēn', 'bun', 'yazd',
                                            'ohrmazd', 'hordād', 'dādēn'],
    'openampd_pretrain': len(pretrain),
    'openampd_pretrain_counts': dict(counts),
    'openampd_conversion': 'variant C (44.2% exact vs KOSH M on non-test words) -- pre-training only, never direct gold',
    'page35_record_only': len(P35),
}
json.dump(manifest, open(HERE / 'dataset-v3.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps(manifest, ensure_ascii=False, indent=1))
