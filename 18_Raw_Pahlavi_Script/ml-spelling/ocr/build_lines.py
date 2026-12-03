#!/usr/bin/env python3
"""Build synthetic line sets for OCR training from converter output.

Sources (all already converted to Mehraban strings, one word per line):
  titus-mehraban.jsonl  (translit -> mehraban, auto/heuristic)
  kosh-mehraban.jsonl   (M spelling -> mehraban, translit/exact)

Line types:
  ordered  - consecutive words from the TITUS stream (excluding dk6 words,
             which are reserved for validation), 8-14 words/line
  shuffled - random TITUS vocabulary words, 8-14 words/line
  kosh     - consecutive KOSH M spellings, 8-12 words/line
Validation (never trained on):
  dk6 ordered lines (Book VI vocabulary/order, the actual target text)
  held-out KOSH words (10%)

Leakage guards:
  - the 90 seq2seq test words' M spellings are excluded from KOSH lines
    (their trc forms are in ../kosh-pairs-v3.jsonl, split == 'test')
  - words whose mehraban contains '?' are dropped
"""
import json
import random
import re

OCR = "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/ocr"
SEED = 42


def load_mehraban(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        r = json.loads(ln)
        if "?" in r["mehraban"]:
            continue
        out.append((r["translit"], r["mehraban"]))
    return out


def main():
    rng = random.Random(SEED)
    titus = load_mehraban(f"{OCR}/titus-mehraban.jsonl")
    kosh = load_mehraban(f"{OCR}/kosh-mehraban.jsonl")
    print("titus words:", len(titus), "kosh:", len(kosh))

    # test-set M spellings to exclude from OCR training lines
    test_m = set()
    for ln in open("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/kosh-pairs-v3.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        if r["split"] == "test":
            test_m.add(r["m"])
    print("test M spellings excluded:", len(test_m))

    # dk6 words (ordered) for validation lines
    dk6_words = open(f"{OCR}/dk6-words.txt", encoding="utf-8").read().splitlines()
    dk6_words = [w.replace("č", "c").replace("ǰ", "j").strip("()") for w in dk6_words]
    dk6_words = [w for w in dk6_words if w and not re.search(r"[0-9]", w)]
    titus_by_trc = {t: m for t, m in titus}
    dk6_meh = [(w, titus_by_trc[w]) for w in dk6_words if w in titus_by_trc]
    print("dk6 words with mehraban:", len(dk6_meh), "of", len(dk6_words))

    # ordered TITUS pool excluding dk6 vocabulary sequences: use the titus
    # stream order but drop any word that appears in dk6? No -- sequences
    # matter, not vocabulary. Simpler: use titus stream, but the stream is
    # file-ordered; dk6 files are a contiguous block in titus-train.txt order
    # (files sorted). We approximate by excluding lines whose words are all
    # in the dk6 set -- too strict. Instead: ordered lines are built from the
    # titus stream with a sliding window, skipping windows that overlap the
    # dk6 block. The dk6 block position: find first index where 20
    # consecutive words match dk6 order.
    titus_trc = [t for t, _ in titus]
    dk6_trc = [w for w, _ in dk6_meh]
    # find dk6 block start in the titus stream
    start = -1
    for i in range(len(titus_trc) - 20):
        if titus_trc[i:i + 20] == dk6_trc[:20]:
            start = i
            break
    print("dk6 block starts at titus index:", start)
    if start >= 0:
        ordered_pool = titus[:start] + titus[start + len(dk6_trc):]
    else:
        ordered_pool = titus
    print("ordered pool:", len(ordered_pool))

    # KOSH train/val split (exclude test M spellings entirely)
    kosh_train = [(t, m) for t, m in kosh if m not in test_m]
    rng.shuffle(kosh_train)
    n_val = max(50, len(kosh_train) // 10)
    kosh_val = kosh_train[:n_val]
    kosh_train = kosh_train[n_val:]
    print("kosh train:", len(kosh_train), "val:", len(kosh_val))

    def make_lines(pool, n_lines, min_w, max_w, prefix, shuffle_words=False):
        lines = []
        idx = 0
        vocab = [m for _, m in pool]
        for i in range(n_lines):
            n = rng.randint(min_w, max_w)
            if shuffle_words:
                ws = [rng.choice(vocab) for _ in range(n)]
            else:
                ws = [m for _, m in pool[idx:idx + n]]
                idx += n
                if idx + max_w > len(pool):
                    idx = 0
            text = " ".join(ws)
            lines.append({"id": f"{prefix}-{i:05d}", "text": text, "label": text})
        return lines

    train = []
    train += make_lines(ordered_pool, 1500, 8, 14, "ord")
    train += make_lines(titus, 750, 8, 14, "shuf", shuffle_words=True)
    train += make_lines(kosh_train, 750, 8, 12, "kosh")
    rng.shuffle(train)
    val = []
    val += make_lines(dk6_meh, 150, 8, 14, "dk6val")
    val += make_lines(kosh_val, 50, 8, 12, "koshval")
    with open(f"{OCR}/lines-train.jsonl", "w", encoding="utf-8") as f:
        for r in train:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(f"{OCR}/lines-val.jsonl", "w", encoding="utf-8") as f:
        for r in val:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("train lines:", len(train), "val lines:", len(val))


if __name__ == "__main__":
    main()
