#!/usr/bin/env python3
"""Build lexicons for the Pārsīg lexicon-constrained decoder.

Replicates decode_stage1.py exactly (load lines, clean, word-match, 80/20
train/test split by LINE, seed 42) and verifies the rebuilt split against
decode_work/pairs.json. Then carves a DEV slice (10% of train LINES, seed 123)
for lambda tuning, and writes three lexicons into the repo decode/ dir:

  lexicon_train.json       train lines only (headline lexicon)
  lexicon_full.json        train + test lines (deployment dictionary)
  lexicon_train_kosh.json  train lines + KOSH transliteration vocabulary
                           (KOSH words get pseudo-count 1)

Lexicon entries are transliteration words whose characters are all in the
linguistic alphabet LING (the v2 EM charset, incl. š). Words with editorial
junk characters are excluded. Counts are token frequencies in the source lines.
"""
import json
import random
import re
from collections import Counter
from pathlib import Path

BASE = Path("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/extracted")
WORK = Path("/home/hatch/workspace/parsig-recon/decode_work")
REPO = Path("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus")
OUTDIR = REPO / "19_Parsig_Database/decode"
KOSH = REPO / "18_Raw_Pahlavi_Script/ml-spelling/kosh-pairs-clean.jsonl"

# Linguistic transliteration alphabet (v2 EM charset, incl. š).
LING = set("aābcdčeēfghiījǰklmn oōpqrstuūvwxyzžγδθβʾəš".replace(" ", ""))

EDITORIAL = set("#%{}[]\\^()")


def clean_text_word(w):
    w = w.replace("\u200c", "").replace("\u0640", "")
    w = w.strip("/")
    return w


def text_words(t):
    return [clean_text_word(w) for w in t.replace("\xa0", " ").split()]


def clean_trc(tr):
    prev = None
    while prev != tr:
        prev = tr
        tr = re.sub(r"\([^()]*\)", "", tr)
    tr = tr.replace("\xa0", " ")
    tr = tr.replace("[", "").replace("]", "").replace("<", "").replace(">", "")
    tr = tr.replace("*", "")
    words = []
    for w in tr.split():
        w = w.strip(".,;:!?\"'“”")
        w = w.replace("-", "")
        if w:
            words.append(w)
    return words


def load_lines():
    lines = []
    for g in ("1", "3"):
        for p in sorted((BASE / "raw" / g).rglob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            for para in data:
                t = para.get("Text")
                tr = para.get("Transcription")
                if not t or not tr:
                    continue
                tsec = t[0].get("Section", "") if isinstance(t, list) else t
                trsec = tr[0].get("Section", "") if isinstance(tr, list) else tr
                lines.append({"file": str(p), "seq": para.get("Sequence"),
                              "text": tsec, "trc": trsec})
    return lines


def is_editorial_tw(w):
    return any(c in EDITORIAL for c in w)


def is_linguistic(w):
    return all(c in LING for c in w)


def pairs_of(lns):
    out = []
    for ln in lns:
        tw = text_words(ln["text"])
        cw = clean_trc(ln["trc"])
        for a, b in zip(tw, cw):
            if a == "" or b == "":
                continue
            if is_editorial_tw(a):
                continue
            out.append((a, b))
    return out


def split_lines(lines):
    """Replicate stage1: word-matched lines only, 80/20 split by line, seed 42."""
    matched_lines = []
    for ln in lines:
        tw = text_words(ln["text"])
        cw = clean_trc(ln["trc"])
        if len(tw) != len(cw):
            continue
        matched_lines.append(ln)
    rng = random.Random(42)
    idx = list(range(len(matched_lines)))
    rng.shuffle(idx)
    ntest = len(idx) // 5
    test_idx = set(idx[:ntest])
    train_lines = [ln for i, ln in enumerate(matched_lines) if i not in test_idx]
    test_lines = [ln for i, ln in enumerate(matched_lines) if i in test_idx]
    return train_lines, test_lines


def lexicon_from_pairs(pairs):
    cnt = Counter()
    for a, b in pairs:
        if is_linguistic(b):
            cnt[b] += 1
    return cnt


def load_kosh_words():
    words = set()
    for line in open(KOSH, encoding="utf-8"):
        row = json.loads(line)
        w = row.get("trc", "").replace("-", "")
        # normalise capitalised headwords to lowercase (Ābān -> ābān)
        w = w[0].lower() + w[1:] if w else w
        if w and is_linguistic(w):
            words.add(w)
    return words


def main():
    lines = load_lines()
    print("lines with Text:", len(lines))
    train_lines, test_lines = split_lines(lines)
    print("train lines:", len(train_lines), " test lines:", len(test_lines))
    train_pairs = pairs_of(train_lines)
    test_pairs = pairs_of(test_lines)
    print("train pairs:", len(train_pairs), " test pairs:", len(test_pairs))

    # verify against the previous step's pairs.json (same split, same cleaning)
    old = json.load(open(WORK / "pairs.json", encoding="utf-8"))
    old_train = [tuple(p) for p in old["train_pairs"]]
    old_test = [tuple(p) for p in old["test_pairs"]]
    print("rebuilt train == saved train:", train_pairs == old_train)
    print("rebuilt test  == saved test :", test_pairs == old_test)
    if train_pairs != old_train or test_pairs != old_test:
        print("WARNING: rebuilt split differs from pairs.json — investigate before use")
    # dev carve: 10% of TRAIN lines, seed 123
    rng = random.Random(123)
    idx = list(range(len(train_lines)))
    rng.shuffle(idx)
    ndev = len(idx) // 10
    dev_idx = set(idx[:ndev])
    dev_lines = [ln for i, ln in enumerate(train_lines) if i in dev_idx]
    train_sub_lines = [ln for i, ln in enumerate(train_lines) if i not in dev_idx]
    dev_pairs = pairs_of(dev_lines)
    train_sub_pairs = pairs_of(train_sub_lines)
    print("dev lines:", len(dev_lines), " dev pairs:", len(dev_pairs),
          " train_sub pairs:", len(train_sub_pairs))

    lex_train = lexicon_from_pairs(train_pairs)
    lex_train_sub = lexicon_from_pairs(train_sub_pairs)
    lex_full = lexicon_from_pairs(train_pairs + test_pairs)
    print("lexicon train: %d words, %d tokens" % (len(lex_train), sum(lex_train.values())))
    print("lexicon train_sub: %d words" % len(lex_train_sub))
    print("lexicon full: %d words, %d tokens" % (len(lex_full), sum(lex_full.values())))

    # OOV: test words (linguistic) not in train lexicon
    test_ling = [(a, b) for a, b in test_pairs if is_linguistic(b)]
    oov = sum(1 for a, b in test_ling if b not in lex_train)
    print("test linguistic pairs:", len(test_ling), " OOV vs train lexicon:",
          oov, "(%.1f%%)" % (100.0 * oov / len(test_ling)))

    # KOSH
    kosh = load_kosh_words()
    print("KOSH distinct linguistic words:", len(kosh))
    print("KOSH words already in train lexicon:", len(kosh & set(lex_train)))
    print("KOSH words covering test OOV:", len([b for a, b in test_ling
          if b not in lex_train and b in kosh]), "of", oov, "OOV tokens")
    lex_kosh = Counter(lex_train)
    for w in kosh:
        if w not in lex_kosh:
            lex_kosh[w] = 1
    print("lexicon train+kosh: %d words" % len(lex_kosh))

    OUTDIR.mkdir(parents=True, exist_ok=True)
    for name, lex in (("lexicon_train.json", lex_train),
                      ("lexicon_train_sub.json", lex_train_sub),
                      ("lexicon_full.json", lex_full),
                      ("lexicon_train_kosh.json", lex_kosh)):
        json.dump(dict(sorted(lex.items())), (OUTDIR / name).open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=0)
        print("wrote", OUTDIR / name)
    # save the splits for the eval harness (scratch, not a deliverable)
    json.dump({"train_pairs": train_pairs, "test_pairs": test_pairs,
               "dev_pairs": dev_pairs, "train_sub_pairs": train_sub_pairs,
               "train_lines_n": len(train_lines), "test_lines_n": len(test_lines),
               "dev_lines_n": len(dev_lines)},
              (WORK / "splits_decoder.json").open("w", encoding="utf-8"),
              ensure_ascii=False)
    print("wrote", WORK / "splits_decoder.json")


if __name__ == "__main__":
    main()
