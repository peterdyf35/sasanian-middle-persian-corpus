# گزارش راستی‌آزمایی (جزئی): Invisible East Digital Corpus و SKZ

> وضعیت: **گزارش جزئی — نوشته‌شده به درخواست سرپرست در میانه‌ی کار.**
> تاریخ بررسی: ۲ دسامبر ۲۰۲۶. روش شمارش: شمارش مستقیم از فایل‌های دانلودشده با پایتون (جداکننده‌ی فضای خالی).
> نکته‌ی مهم: مأموریت اصلی این ایجنت دو منبع دیگر بود (UD_Middle_Persian-MPCD و Pārsīg Database)؛ این دو منبع
> در این فایل فقط با بررسی سریع زنده پوشش داده شده‌اند، نه با پژوهش کامل. موارد بررسی‌نشده با برچسب **UNVERIFIED** مشخص شده‌اند.

---

## ۱. Invisible East Digital Corpus (IEDC) — Zenodo 20490171

- **source_id:** `invisible-east-digital-corpus`
- **source_name:** Invisible East Digital Corpus: JSON Dataset
- **source_url:** https://zenodo.org/records/20490171
- **DOI:** 10.5281/zenodo.20490171
- **institution:** University of Oxford (creator در رکورد زنودو: `Invisible_East`، وابستگی University of Oxford)
- **language:** چندزبانه؛ فارسی میانه فقط یکی از زبان‌هاست
- **language_variant:** Middle Persian (Pahlavi script) — فقط در سطح رکورد/فراداده
- **historical_period:** قرون وسطی؛ اسناد افغانستان و مناطق پیرامون، سده‌های ۴/۱۰ تا ۷/۱۳ میلادی (پساساسانی — نه هم‌زمان با دوره‌ی ساسانی)
- **composition_period:** UNVERIFIED (تاریخ دقیق هر سند در فیلد `dates` است ولی استخراج و بررسی نشده)
- **manuscript_or_document_date:** سده‌های ۱۰ تا ۱۳ میلادی (طبق توضیح رکورد)
- **script:** Pahlavi script (طبق برچسب `primaryLanguage`؛ ولی **متن به خط پهلوی در فایل JSON نیست**)
- **genre:** اسناد اداری، حقوقی، نامه، فهرست (Administrative / Legal / Letter)
- **number_of_works / number_of_documents:** ۱٬۳۱۶ رکورد در کل فایل؛ **۱۵۸ رکورد** با `primaryLanguage = "Middle Persian (Pahlavi script)"`
- **estimated_words:** نامشخص — هیچ متن فارسی میانه‌ای در فایل نیست، پس تخمین معتبر ممکن نیست
- **verified_words:** **۰** (متن MP تأییدشده: صفر)
- **verified_tokens:** **۰**
- **token_count_method:** دانلود مستقیم فایل `IEDC_01.06.2026.json` (۵٬۶۰۸٬۳۹۵ بایت) از API زنودو و بازرسی همه‌ی کلیدهای رکوردها با پایتون
- **translation_available:** در فایل JSON خیر (فیلد ترجمه وجود ندارد)
- **transliteration_available:** در فایل JSON خیر
- **transcription_available:** در فایل JSON خیر (فیلد متن/رونویسی وجود ندارد؛ رشته‌ی «transcription» ۱٬۳۸۱ بار در متن خام JSON ظاهر می‌شود، ولی به‌عنوان فیلد مستقل رکورد نیست)
- **annotation_available:** خیر (فقط فراداده‌ی توصیفی)
- **download_format:** JSON (تک‌فایل)
- **bulk_download:** بله — دانلود مستقیم فایل از زنودو (HTTP 200، ۵٫۶ مگابایت) تأیید شد
- **api_available:** بله — Zenodo API (`https://zenodo.org/api/records/20490171`)
- **license:** **CC BY 4.0** (در رکورد زنودو: `cc-by-4.0`)
- **ai_training_permission:** مجاز طبق CC BY 4.0 (با ذکر منبع) — ولی چون متن MP در فایل نیست، عملاً چیزی برای آموزش ندارد
- **quality_tier:** **C** — کاتالوگ معتبر (آکسفورد؛ ۹۵۵ رکورد Gold با داوری خارجی، ۳۵۸ Silver با داوری داخلی)، ولی فایل قابل‌دانلود فقط فراداده است، نه متن؛ تا وقتی متن کامل راستی‌آزمایی نشود، سهم آن در دیتاست صفر است
- **access_status:** زنده و قابل‌دانلود (زنودو، HTTP 200)
- **verification_status:** تأیید جزئی (فراداده و شمار رکوردها شمارش شد؛ متن کامل بررسی نشد)
- **overlap_status:** هم‌پوشانی با MPCD/OpenAMPD/TITUS بررسی نشده — **UNVERIFIED**
- **limitations:**
  - فایل JSON فقط **کاتالوگ فراداده** است: `shelfmark`، `collection`، `contentSummary` (خلاصه‌ی انگلیسی، مجموعاً فقط ۳۸۰ واژه برای ۱۵۸ رکورد MP)، `folios`، `personsInText` و غیره — هیچ فیلد متن اصلی، رونویسی، نویسه‌گردانی یا ترجمه ندارد.
  - توضیح رکورد زنودو ادعا می‌کند که پیکره «تصاویر با وضوح بالا با رونویسی و ترجمه‌ی تخصصی» دارد، ولی این‌ها در خروجی JSON نیستند؛ دسترسی به آن‌ها از سایت IEDC بررسی نشده — **UNVERIFIED**.
  - اسناد MP این پیکره **پساساسانی**‌اند (سده‌های ۱۰–۱۳ میلادی، افغانستان/طبرستان)؛ حتی اگر متن‌شان به دست آید، باید جدا از متون هم‌زمان با ساسانیان برچسب بخورند.
  - توزیع رکوردهای MP: نوع سند برای ۱۱۰ رکورد خالی (null)، حقوقی ۳۳، اداری ۱۵؛ مجموعه‌ها: Bancroft Library برکلی ۶۲، FU Berlin ۴۰، طبرستان (مکان نامشخص) ۳۳.
- **evidence_url:** https://zenodo.org/api/records/20490171 ؛ https://zenodo.org/records/20490171

### نتیجه‌ی کلیدی IEDC
زنده و معتبر است، مجوز CC BY 4.0 دارد و دانلود انبوه ممکن است — **اما سهم تأییدشده‌ی آن در دیتاست یک‌میلیون‌توکنی صفر است**، چون فایل قابل‌دانلود هیچ متن فارسی میانه‌ای ندارد. نباید در بودجه‌ی توکن حساب شود مگر اینکه متن کامل (تصویر/رونویسی) از سایت IEDC راستی‌آزمایی شود.

---

## ۲. SKZ — کتیبه‌ی سه‌زبانه‌ی شاپور یکم در کعبه‌ی زرتشت

- **source_id:** `skz-shapur-inscription`
- **source_name:** Named Entities in the Trilingual Inscription at Ka'ba-ye Zartošt (ŠKZ)
- **source_url:** https://github.com/farnoosh-shamsian/SKZ
- **institution:** پروژه‌ی فردیِ پژوهشی — Farnoosh Shamsian (همراه M. Berti)؛ مقاله: *Digital Classics Online* 12,2 (2026)، doi:10.11588/dco.2026.12.112297
- **language:** Middle Persian (در کنار یونانی و پارتی — کتیبه‌ی سه‌زبانه)
- **language_variant:** Inscriptional Middle Persian (فارسی میانه‌ی کتیبه‌ای)
- **historical_period:** ساسانی، قرن سوم میلادی (شاپور یکم، حدود ۲۶۲ میلادی)
- **composition_period:** قرن سوم میلادی
- **manuscript_or_document_date:** همان تاریخ کتیبه (سده‌ی ۳ میلادی)
- **script:** **فقط transcription لاتین** — در فایل `SKZ-sentence-level.csv` هیچ ستون متن به خط پهلوی نیست؛ ستون MP با عنوان `Middle Persian transčription` است
- **genre:** کتیبه‌ی سلطنتی/تاریخی (فهرست سرزمین‌ها و رویدادهای جنگی)
- **number_of_works:** ۱ کتیبه (ŠKZ)
- **number_of_documents:** ۵۱ سطر (line) در فایل جمله‌به‌جمله
- **estimated_words:** برابر شمارش تأییدشده (فایل کامل شمارش شد)
- **verified_words:** **۱٬۶۳۷ واژه** (ستون Middle Persian transcription، شمارش با جداکننده‌ی فضای خالی؛ همه‌ی ۵۱ سلول پر است)
- **verified_tokens:** **۱٬۶۳۷** (توکن = واژه با جداکننده‌ی فضای خالی؛ توکنایزر مدل پایه هنوز انتخاب نشده — روش در ادامه)
- **token_count_method:** دریافت فایل `SKZ-sentence-level.csv` از طریق GitHub API (base64 blob) و شمارش واژه‌ها به‌ازای هر ستون با پایتون؛ توجه: `curl` مستقیم به `raw.githubusercontent.com` در این محیط چند بار نشست را از کار انداخت، پس فایل از API گیتهاب گرفته شد
- **translation_available:** خیر (ترجمه‌ی انگلیسی/فارسی در فایل نیست؛ فقط متن یونانی موازی)
- **transliteration_available:** برای پارتی بله؛ برای فارسی میانه **خیر** — فقط transcription لاتین
- **transcription_available:** بله (ستون MP همان transcription است)
- **annotation_available:** بله — تراز جمله‌به‌جمله و واژه‌به‌واژه (۱٬۰۱۳ جفت تراز)، ۴۱۲ مورد نام‌موجودیت (PER/LOC/LOCderiv)، گازتیر ۱۵۰ مکان با پیوند به Pleiades و Wikidata
- **download_format:** CSV / TSV / XLSX (+ ZIP فایل‌های جداگانه به‌ازای هر سطر)
- **bulk_download:** بله — کل مخزن کوچک (۹۳۱ کیلوبایت) و قابل کلون/دانلود است
- **api_available:** بله — GitHub API (contents/blob)
- **license:** **CC BY-SA 4.0** (در مخزن؛ `LICENSE` با ۲۰٬۱۳۸ بایت)
- **ai_training_permission:** مجاز طبق CC BY-SA 4.0 (با ذکر منبع و اشتراک مشابه) — متن کوتاه است و سهم آن در آموزش ناچیز است
- **quality_tier:** **A** — تصحیح علمی معتبر (مبنای ویرایش Huyse 1999)، شماره‌گذاری سطرها، تراز دستی با ابزار Ugarit، مقاله‌ی داوری‌شده؛ کسر نمره فقط به‌خاطر نبود متن به خط پهلوی و حجم بسیار کوچک (۱٬۶۳۷ واژه)
- **access_status:** زنده (GitHub؛ آخرین پوش ۱۶ اکتبر ۲۰۲۶)؛ سایت مرور هم هست: https://farnoosh-shamsian.github.io/SKZ/
- **verification_status:** تأییدشده (فایل واقعی خوانده و شمارش شد)
- **overlap_status:** هم‌پوشانی با OpenAMPD/Sasanika: کتیبه‌ی ŠKZ احتمالاً در Sasanika هم هست — **UNVERIFIED** (بررسی نشده)
- **limitations:**
  - فقط **۱٬۶۳۷ واژه** — حدود ۰٫۱۶٪ هدف یک‌میلیون‌توکنی.
  - **بدون خط پهلوی:** متن MP فقط به‌صورت transcription لاتین است؛ برای آموزش مدل روی خط اصلی پهلوی قابل‌استفاده نیست (فقط به‌عنوان داده‌ی transcription قابل‌ورود است و نباید دو بار شمرده شود).
  - پارتی و یونانی موازی در همان فایل‌اند (پارتی transliteration ‏۱٬۴۸۱ واژه، پارتی transcription ‏۱٬۴۸۴ واژه، یونانی ۱٬۶۹۶ واژه) — این‌ها **نباید** به‌عنوان فارسی میانه شمرده شوند.
  - لایه‌ی جغرافیایی با Claude Opus 5 و OCR ساخته شده (طبق README مخزن) — آن بخش برای دیتاست متنی اصلی نامربوط است.
  - شمارش واژه‌ها در فایل نام‌موجودیت‌ها (۴۱۲ مورد) و جفت‌های تراز (۱٬۰۱۳ جفت) جداگانه انجام نشده — **UNVERIFIED** (ولی حجم‌شان ناچیز و عمدتاً تکراری با متن اصلی است).
- **evidence_url:** https://github.com/farnoosh-shamsian/SKZ ؛ https://raw.githubusercontent.com/farnoosh-shamsian/SKZ/main/SKZ-sentence-level.csv ؛ https://doi.org/10.11588/dco.2026.12.112297

### نتیجه‌ی کلیدی SKZ
منبع کوچک ولی باکیفیت و دارای مجوز روشن (CC BY-SA 4.0)؛ **۱٬۶۳۷ واژه‌ی MP تأییدشده — همه به‌صورت transcription لاتین، صفر واژه به خط پهلوی.** برای دیتاست اصلی قابل‌ورود است (Tier A)، ولی سهم آن در هدف یک‌میلیون‌توکنی ناچیز است.

---

## ۳. جمع‌بندی جزئی (فقط این دو منبع)

| منبع | زنده؟ | فایل بررسی‌شده؟ | واژه‌ی MP تأییدشده (خط پهلوی) | واژه‌ی MP تأییدشده (transcription) | Tier | مجوز |
|---|---|---|---|---|---|---|
| IEDC (Zenodo 20490171) | بله | بله (JSON کامل، ۵٫۶ MB، ۱٬۳۱۶ رکورد) | **۰** | **۰** | C | CC BY 4.0 |
| SKZ (GitHub) | بله | بله (CSV کامل، ۵۱ سطر) | **۰** | **۱٬۶۳۷** | A | CC BY-SA 4.0 |

**مجموع تأییدشده‌ی این دو منبع: ۱٬۶۳۷ واژه‌ی MP (فقط transcription)؛ صفر واژه به خط پهلوی.**

## ۴. موارد باز / UNVERIFIED
- دسترسی به متن کامل/تصویر/رونویسی IEDC از سایت اصلی پروژه (خارج از JSON زنودو).
- هم‌پوشانی SKZ با Sasanika و IEDC با MPCD/OpenAMPD/TITUS.
- شمارش جداگانه‌ی توکن‌ها در فایل‌های `named-entities.csv` و `alignment-pairs.csv` در SKZ.
- شمارش با توکنایزر مدل پایه (هنوز انتخاب نشده) — همه‌ی اعداد بالا «واژه با جداکننده‌ی فضای خالی»‌اند.
