#!/usr/bin/env python3
"""Build word-level OCR sets from converter output.

Train: unique TITUS words NOT in the dk6 vocabulary + KOSH M spellings
       (excluding the 90 seq2seq test M spellings).
Val:   500 random dk6 unique words + the same 94 held-out KOSH words used
       for line validation (shuffled with seed 42, first 94).
Each word is rendered once (render_lines.py). Labels are Mehraban strings.
"""
import json
import random

OCR = "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/ocr"
SEED = 42


def main():
    rng = random.Random(SEED)
    titus = {}
    for ln in open(f"{OCR}/titus-mehraban.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        if "?" in r["mehraban"]:
            continue
        titus[r["translit"]] = r["mehraban"]
    dk6 = set()
    for w in open(f"{OCR}/dk6-words.txt", encoding="utf-8").read().splitlines():
        w = w.replace("č", "c").replace("ǰ", "j").strip("()")
        if w:
            dk6.add(w)
    kosh = {}
    for ln in open(f"{OCR}/kosh-mehraban.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        kosh[r["translit"]] = r["mehraban"]
    test_m = set()
    for ln in open("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/18_Raw_Pahlavi_Script/ml-spelling/kosh-pairs-v3.jsonl", encoding="utf-8"):
        r = json.loads(ln)
        if r["split"] == "test":
            test_m.add(r["m"])

    train_words = [(t, m) for t, m in titus.items() if t not in dk6]
    train_words += [(t, m) for t, m in kosh.items() if m not in test_m]
    # dedup by mehraban string (same shape, same label)
    seen, train = set(), []
    for t, m in train_words:
        if m not in seen:
            seen.add(m)
            train.append((t, m))
    rng.shuffle(train)

    kosh_nontest = [(t, m) for t, m in kosh.items() if m not in test_m]
    rng.shuffle(kosh_nontest)
    kosh_val = kosh_nontest[:94]

    dk6_in_titus = [(t, titus[t]) for t in sorted(dk6 & set(titus))]
    rng.shuffle(dk6_in_titus)
    val_words = dk6_in_titus[:500] + kosh_val

    def dump(path, words, prefix):
        with open(path, "w", encoding="utf-8") as f:
            for i, (t, m) in enumerate(words):
                f.write(json.dumps({"id": f"{prefix}-{i:05d}", "text": m,
                                    "label": m, "trc": t}, ensure_ascii=False) + "\n")
    dump(f"{OCR}/words-train.jsonl", train, "w")
    dump(f"{OCR}/words-val.jsonl", val_words, "wv")
    print("train words:", len(train), "val words:", len(val_words))


if __name__ == "__main__":
    main()
