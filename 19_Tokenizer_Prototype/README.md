# Middle Persian tokenizer prototype (SentencePiece BPE, vocab 4000)

The first concrete step toward training a model on the ancient text: a
tokenizer that turns Middle Persian transliteration into token IDs. A model
never needs the Book Pahlavi script itself (it has no Unicode) — it learns
the language from the transliteration, and the script is only display output
(our converter + the Mehraban font).

## Files

- `titus-train.txt` — training text: 304,751 words from the TITUS corpus
  (1,455 chunk files, `05_TITUS/original/`, anchor text `id=miphts16`,
  editorial `*` stripped, NFC-normalised). One line per chunk file.
- `mp-bpe-4000.model` / `mp-bpe-4000.vocab` — SentencePiece BPE tokenizer,
  vocab size 4000, character coverage 0.9995, alphabet 57 chars.
- `train_tokenizer.py` — the training script (reproducible).

## How it was trained

```bash
python3 -m venv venv && venv/bin/pip install sentencepiece
venv/bin/python train_tokenizer.py   # BPE, vocab 4000, max_sentence_length 16384
```

9 of 1,455 lines were skipped (longer than 16,384 chars — whole chapters on
one line). The "Sermon of the Soul" (Parthian/Sogdian, not MP) is inside this
sample; a production tokenizer would filter it out.

## Results (verified 2026-12-02)

- Corpus: 304,751 words → **414,961 tokens, 1.362 tokens/word**.
- Frequent words are single tokens: `ud`, `dād`, `ohrmazd`, `yazd`, `dēn`,
  `mard`, `kār`, `gōwēd`, `pursīd`, `pad`, `nām`, `šnāyišn`, `dādār`,
  `frāz`, `āfrīgānīh`, `mazdēsnān`, `pōryōtkēšān`.
- Frequent morphemes are single pieces too: `ān` (plural), `īh` (abstract
  nouns), `ēd`, `iš`, `ēn`, `ar`, `ad`.
- Rare words fall back to subwords, as BPE should: `kart` → `kar + t`,
  `girān` → `g + ir + ān`, `a-dātihā` → `a + - + d + āt + ih + ā`.
- `drwd` (vowel-less transliteration of drōd) splits into 3 pieces — it is
  rarer in the corpus than the full form `drōd`.

Examples (▁ = word start):

```
pad nām ī yazd šnāyišn ī dādār ohrmazd frāz āfrīgānīh ī dēn ī mazdēsnān-iz ud pōryōtkēšān dād
  → 19 pieces (17 words): ▁pad ▁nām ▁ī ▁yazd ▁šnāyišn ▁ī ▁dādār ▁ohrmazd ▁frāz ▁āfrīgānīh ▁ī ▁dēn ▁ī ▁mazdēsnān - iz ▁ud ▁pōryōtkēšān ▁dād

kart girān a-dātihā bār u framut saxt kār
  → 17 pieces (8 words): ▁kar t ▁g ir ān ▁a - d āt ih ā ▁bār ▁u ▁fram ut ▁saxt ▁kār
```

## What this enables next

1. **Fine-tuning**: load this tokenizer into a small multilingual model
   (e.g. mT5-small or a from-scratch LM) and train on the same
   `titus-train.txt` — the model then generates transliteration, and the
   converter renders it in Book Pahlavi.
2. **Sign-level variant**: train the same way on the converter's `--target
   signs` output (TOOTH, WAW-NUN-AYIN-RESH, ...) instead of letters — the
   model then works on sign IDs and never sees Latin at all.
3. **Bigger vocab**: 4000 is a prototype. With the full 1M-token corpus
   (once MPCD is reachable) a vocab of 8000–16000 would split fewer words.
