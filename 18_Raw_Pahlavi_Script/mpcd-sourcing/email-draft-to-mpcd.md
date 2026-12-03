# MPCD data request — email draft (NOT SENT)

**Status: DRAFT ONLY — do not send without the user's explicit approval of the exact text.**
**Date drafted:** 2026-12-03
**Branch:** `mpcd-data-sourcing`

## Verified recipients (from the official MPCD team page)

Source: https://www.mpcorpus.org/team/ (page crawled 2026-04-26; addresses published as `name[at]domain`, converted to `@` below).
No general project mailbox (e.g. info@mpcorpus.org) is published — the team page is the contact route.

| Role | Name | Address |
|---|---|---|
| **To (primary)** — Principal Investigator, Iranian Studies, Ruhr University Bochum | Prof. Dr. Kianoosh Rezania | kianoosh.rezania@rub.de |
| **Cc** — Principal Investigator, Freie Universität Berlin | Prof. Dr. Alberto Cantera | alberto.cantera@fu-berlin.de |
| **Cc** — Principal Investigator, Digital Humanities, University of Cologne (KOSH host) | Dr. Claes Neuefeind | c.neuefeind@uni-koeln.de |

---

## Draft email (English)

**Subject:** Request for MPCD data access for open-source Middle Persian spelling research

Dear Professor Rezania,

Dear Professor Cantera and Dr. Neuefeind,

I am an independent researcher working on an open, non-commercial digital corpus of Sasanian Middle Persian. The project (public repository: https://github.com/peterdyf35/sasanian-middle-persian-corpus) includes a converter from transliteration to Book Pahlavi script and a sequence-to-sequence model that reconstructs the historical spelling of a word from its transliteration.

Our current model is trained on 956 transliteration→spelling pairs extracted from the M-spellings in the KOSH dictionary, evaluated on a lemma-disjoint test set of 144 words (61.1% exact match with a hybrid lexicon+model setup). The KOSH M-spellings are now exhausted, and further progress depends on more labelled data — above all for improving generalisation to lemmas the model has never seen.

I would therefore like to ask whether the MPCD project can share data for this research use, specifically:

1. **Orthographic and phonographic data** — word-level attested spellings (including variant spellings across manuscripts/editions), in whatever tabular form you hold them;
2. **Transliteration and transcription tables** — the mappings between transliteration, transcription, and attested spelling used in the corpus;
3. **TEI/XML corpus data** — any texts already encoded in TEI/XML, even a subset (e.g. the Denkard or a single book);
4. **Manuscript images**, if available — for building labelled OCR training data from the printed editions;
5. **Licence terms for machine-learning use** — under what terms may the data be used to train a model, and may trained model weights and derived datasets be published under an open licence?

I will of course give full attribution to MPCD, cite the project in all publications, and respect whatever licence or access conditions you set; nothing will be redistributed beyond what the licence allows. The work is non-commercial research, and I am happy to share results (including the trained model and evaluation) back with the project.

Could you please let me know whether such access is possible, and if so, who the right contact is and what the process looks like?

Thank you very much for your time and for the MPCD project itself.

Kind regards,
Ahura
[your email address]
https://github.com/peterdyf35/sasanian-middle-persian-corpus

---

## خلاصهٔ فارسی (ایمیل چه می‌خواهد)

ایمیل به پروفسور رضانیا (PI پروژهٔ MPCD) نوشته شده و رونوشت به کانترا و نوی‌فایند می‌رود. معرفی: پژوهشگر مستقل با کورپوس عمومی و غیرتجاری فارسی میانهٔ ساسانی؛ مدل فعلی با ۹۵۶ جفت از املاهای M دیکشنری KOSH آموزش دیده و روی تست lemma-disjoint به ۶۱٫۱٪ رسیده، ولی دادهٔ KOSH تمام شده است. درخواست مشخص پنج مورد است: (۱) داده‌های orthographic و phonographic (املاهای گواهی‌شدهٔ واژه‌ها)، (۲) جداول transliteration و transcription، (۳) داده‌های TEI/XML (حتی یک زیرمجموعه)، (۴) تصاویر دست‌نوشته‌ها در صورت امکان، (۵) شرایط مجوز استفاده از داده برای آموزش مدل یادگیری ماشین و انتشار وزن‌ها/دیتاست مشتق‌شده با لایسنس باز. قول داده شده: ذکر منبع و ارجاع کامل به MPCD، رعایت لایسنس، عدم بازنشر فراتر از مجوز، کار غیرتجاری، و بازگرداندن نتایج به پروژه.

## Notes for the sender

- Replace `[your email address]` with the address to send from before sending.
- If the user prefers a different primary recipient (e.g. Cantera for the FU Berlin side, or Eide at Cologne), the To/Cc can be swapped — all three addresses are verified above.
- Sending needs the user's separate approval of this exact text.
