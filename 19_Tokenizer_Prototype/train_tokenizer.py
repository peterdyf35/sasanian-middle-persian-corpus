"""Train the Middle Persian SentencePiece BPE tokenizer (prototype).

Input: titus-train.txt (TITUS transliteration, one line per chunk file).
Output: mp-bpe-4000.model / mp-bpe-4000.vocab (vocab 4000, BPE).

Run: python3 train_tokenizer.py   (needs: pip install sentencepiece)
"""

import sentencepiece as spm

spm.SentencePieceTrainer.train(
    input="titus-train.txt",
    model_prefix="mp-bpe-4000",
    vocab_size=4000,
    model_type="bpe",
    character_coverage=0.9995,
    input_sentence_size=1000000,
    shuffle_input_sentence=True,
    max_sentence_length=16384,
)
print("trained: mp-bpe-4000.model / mp-bpe-4000.vocab")
