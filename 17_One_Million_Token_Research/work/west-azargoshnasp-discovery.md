# گزارش تحقیق منابع — وست، آزَرگُشنَسب و کشف گسترده

**مأموریت:** شناسایی و راستی‌آزمایی منابع برای دیتاست یک‌میلیون‌توکنی فارسی میانهٔ ساسانی
**دامنهٔ این گزارش:** هدف ۱ (Pahlavi Texts وست) + هدف ۲ (Pahlavi Sources آزَرگُشنَسب) + هدف ۳ (کشف گستردهٔ انگلیسی + نامزدهای کتابی/علمی)
**تاریخ بررسی:** ۱–۲ دسامبر ۲۰۲۶
**روش شمارش توکن (شفاف):** مگر خلافش گفته شود، «توکن» = واژهٔ جدا‌شده با فاصله (whitespace token) در متن استخراج‌شده با `pdftotext` یا OCR (Tesseract 5، فقط `eng`/`fas`؛ هیچ traineddata پهلوی در دسترس نبود). توکن پهلویِ خط اصلی فقط وقتی شمرده شده که نویسهٔ پهلوی (U+10B60–U+10B7F) یا نویسه‌گردانی لاتینِ خوانا در فایلِ قابل‌استخراج وجود داشته باشد. **ترجمه، نویسه‌گردانی، واژه‌نامه و توضیح هرگز با هم جمع نشده‌اند و هیچ‌یک به‌جای متن اصلی پهلوی شمرده نشده‌اند.** اعداد دارای برچسب «تخمین» فقط برآوردند و مبنایشان نوشته شده است. توکنایزر مدل پایه هنوز انتخاب نشده؛ بنابراین شمار واژه و نویسه هم گزارش شده است.

## خلاصهٔ اجرایی — اعداد تأییدشده (فقط همین گزارش)

| دسته | توکن تأییدشده | وضعیت |
|---|---|---|
| فارسی میانه به **خط اصلی پهلوی، ماشین‌خوان** | **۰** | در همهٔ فایل‌های بررسی‌شده، متن خط پهلوی فقط به‌صورت تصویر است؛ هیچ لایهٔ متنی/یونیکد پهلوی استخراج نشد |
| فارسی میانه به **نویسه‌گردانی لاتین** (OCR، نویزی، نیازمند پاک‌سازی) | **≈ ۹٬۰۰۰–۱۱٬۰۰۰** فقط از Dinkard جلد ۱۷ (سنجانا)؛ بقیهٔ منابع نویسه‌گردانی فقط تصویری‌اند و بدون OCR تخصصی قابل‌شمارش نیستند | تخمین از ۱۱٬۰۹۶ توکن ASCII در ناحیهٔ متن+نویسه‌گردانی (۱۰۶ صفحه)؛ شامل سرصفحه/پانویس انگلیسی |
| **ترجمهٔ انگلیسی** (موازی، به‌حساب MP نمی‌آید) | وست جلد ۴۷: ≈ ۵۰٬۰۰۰ واژهٔ انگلیسی از ۷۰٬۳۱۲ واژهٔ استخراج‌شدهٔ کل؛ Dinkard ۱۷: ≈ ۲۵٬۰۰۰ توکن ASCII در ناحیهٔ ترجمهٔ انگلیسی (۸۲ صفحه) | تأییدشده از متن استخراج‌شده |
| واژه‌نامه (هرگز متن اصلی نیست) | مکنزی: ≈ ۴٬۰۰۰ مدخل؛ نیبرگ جلد II: ≈ ۳٬۰۰۰ مدخل (اظهار مؤلف/ناشر) | جدا نگه داشته شود |
| **جمع متن اصلی MP قابل‌استفادهٔ مستقیم برای هستهٔ دیتاست از این گزارش** | **۰ توکن ماشین‌خوانِ تمیز؛ ≈ ۱۰٬۰۰۰ توکن نویسه‌گردانیِ نویزی (Dinkard ۱۷) پس از پاک‌سازی OCR** | کسری تا یک میلیون توکن از این منابع پر نمی‌شود |

**نتیجهٔ کلیدی:** نه وست و نه آزَرگُشنَسب هیچ متن ماشین‌خوان فارسی میانه به دیتاست اضافه نمی‌کنند. ارزش واقعی این گزارش: (۱) اثبات مستندِ ترجمه‌بودنِ وست، (۲) فهرست کامل ۶۸ فایل تصویری آزَرگُشنَسب با ۸۵۹ صفحه، (۳) کشف مهم: **چاپ سنجانای Dinkard (جلد ۱۷ و جلدهای دیگر، مالکیت عمومی) تنها منبع تازهٔ این گزارش است که نویسه‌گردانی لاتینِ قابل‌استخراج دارد** (≈ ۱۰ هزار توکن در یک جلد؛ کل ۱۹ جلد اگر همین الگو را داشته باشند می‌تواند به ≈ ۱۰۰–۱۵۰ هزار توکن نویسه‌گردانی برسد — **تخمین، نیازمند بررسی جلدبه‌جلد**)، و (۴) اثبات اینکه در Hugging Face و Zenodo هیچ دیتاست متن پیوستهٔ فارسی میانه وجود ندارد.

---

## ۱. هدف ۱ — Pahlavi Texts وست (SBE Vol. XLVII)

**شناسه:** `WEST-SBE47` · **نشانی:** https://archive.org/download/PahlaviTexts/PahlaviTexts.pdf

### چه چیزی واقعاً داخل فایل است؟
فایل دانلود شد (HTTP 200، ‏۱۹٬۲۴۷٬۴۳۷ بایت). `pdfinfo`: **۲۵۱ صفحه**، اسکن HP Labs سال ۲۰۰۴ (Million Book Collection). این جلد، **جلد پنجم و آخر** از ترجمهٔ پنج‌جلدی وست است: *Pahlavi Texts, Part V: Marvels of Zoroastrianism*، انتشارات کلارندون، آکسفورد، **۱۸۹۷** (SBE جلد XLVII، ویراستار F. Max Müller).

محتوا (از فهرست خود کتاب + بررسی CUP):
- مقدمه (ص ix–xlvii) + فهرست اختصارات (xlviii)
- **Dinkard کتاب VII** (ص ۱–۱۱۸) — ترجمهٔ انگلیسی
- **Dinkard کتاب V** (ص ۱۱۹–۱۳۰) — ترجمهٔ انگلیسی
- **Selections of Zâd-sparam** (ص ۱۳۱–۱۷۰) — ترجمهٔ انگلیسی
- نمایه (۱۷۱–۱۸۲)، غلط‌نامه، جدول نویسه‌گردانی الفباهای شرقی

### شمارش خودم از متن استخراج‌شده
- `pdftotext -layout` روی کل PDF: **۷۰٬۳۱۲ واژه** (۴۷۱٬۵۸۳ نویسه) در ۲۵۲ صفحهٔ جدا‌شده با form-feed؛ میانگین ≈ ۲۸۰ واژه در هر صفحهٔ ترجمه (صفحات ۵۵–۶۵ نمونه‌برداری شد: ۲۵۴–۳۲۷ واژه در صفحه).
- **نویسهٔ خط پهلوی (U+10B60–U+10B7F): ۰ نویسه.**
- **نویسهٔ دارای مکرون (ā ē ī ō ū): ۰ نویسه** — لایهٔ OCR حتی نویسه‌گردانی‌های پراکندهٔ پانویس را هم درست نخوانده است (متن OCR پر از غلط تایپی است، مثل «TUB EAST» به‌جای «THE EAST»).
- نمونهٔ متن میانی (مقدمه، ص xvii): بحث انگلیسی دربارهٔ دست‌نویس‌های Dinkard (نسخهٔ ۱۶۵۹، رونویس‌های ۱۵۱۶ و ۱۰۲۰ میلادی، تکمیل ویراستاری حدود ۹۰۰ میلادی) — **صرفاً شرح انگلیسی منشأ متن است، نه خود متن.**

### تفکیک توکن‌ها
| لایه | توکن تأییدشده |
|---|---|
| متن اصلی فارسی میانه به خط پهلوی | **۰** |
| نویسه‌گردانی لاتینِ پیوسته | **۰** (فقط واژه‌های پراکندهٔ پهلوی در پانویس/متن انگلیسی، مثل نام‌های خاص؛ قابل‌شمارش به‌عنوان متن پیوسته نیست — برآورد سقفی < ۵۰۰ واژه، تأییدنشده) |
| ترجمهٔ انگلیسی | ≈ ۵۰٬۰۰۰ واژه (بخش ترجمه ص ۱–۱۷۰ + مقدمهٔ انگلیسی؛ از ۷۰٬۳۱۲ واژهٔ کل) |
| توضیح/فراداده/آگهی‌های انتهای کتاب | بقیهٔ ≈ ۲۰٬۰۰۰ واژه (مقدمه، نمایه، آگهی‌های Clarendon Press) |

### ارزیابی
- **زبان/دوره:** متن‌های زیرین فارسی میانهٔ زرتشتی‌اند (Dinkard کتاب‌های V و VII و گزیده‌های زادسپرم، تألیف/تدوین سدهٔ ۹ میلادی، مبتنی بر سنت ساسانی)؛ **اما آنچه در این فایل هست فقط ترجمهٔ انگلیسی ۱۸۹۷ است.** تاریخ نسخهٔ خطی ≠ تاریخ تألیف ≠ تاریخ ترجمه — هر سه جدا ثبت شدند.
- **مجوز:** مالکیت عمومی (منتشرشدهٔ ۱۸۹۷؛ نویسنده درگذشتهٔ ۱۹۰۵). AI-training: **نامشخص/اعلام‌نشده** — مالکیت عمومی بودن به‌معنای مجوز صریح آموزشی نیست؛ در گزارش ذکر شود.
- **هم‌پوشانی:** محتوای زیرین (Dinkard VII/V + زادسپرم) همان آثاری است که در TITUS و MPCD (متن اصلی) و در ترجمهٔ جلدهای دیگر وست آمده‌اند؛ **ترجمهٔ انگلیسی آن‌ها تکراریِ لایهٔ ترجمه است، نه متن تازهٔ MP.**
- **کیفیت: C** — برای هستهٔ دیتاست MP ارزشی ندارد (متن MP ندارد)؛ فقط به‌عنوان **موازی انگلیسی–MP** (در صورت جفت‌شدن با متن اصلی از TITUS/MPCD) ارزش دارد. OCR نویزی است و نیازمند بازبینی.
- **وضعیت دسترسی/راستی‌آزمایی:** دانلود مستقیم، بدون API؛ راستی‌آزمایی‌شده با دانلود و استخراج کامل.

### چهار جلد دیگر وست (بررسی نشده با دانلود، فقط از روی فهرست سری)
SBE جلد ۵ (بندهشن، زادسپرم، بهمن‌یشت، شایست‌ناشایست)، ۱۸ (دادستان دینیگ + رساله‌های مانوشچیهر)، ۲۴ (دین‌کرد؟ نه: مینوی خرد، شکند گمانیک ویچار، صد در)، ۳۷ (Dinkard VIII و IX — «محتوای نسک‌ها»). هر پنج جلد **ترجمهٔ انگلیسی‌اند** و قاعدهٔ جلد ۴۷ بر آن‌ها هم صدق می‌کند؛ برای شمارش دقیق، هر جلد باید جداگانه دانلود و استخراج شود (در این گزارش انجام نشد — وضعیت: استنتاج‌شده از ماهیت سری، نه راستی‌آزمایی فایل‌به‌فایل).

---

## ۲. هدف ۲ — Pahlavi Sources آزَرگُشنَسب

**شناسه:** `AZAR-PAHLAVI` · **نشانی:** https://www.azargoshnasp.net/languages/Pahlavi/pahlavi.htm (زنده، بررسی ۱ دسامبر ۲۰۲۶)

### سایت چیست؟
صفحهٔ فهرست یک سایت شخصی/پژوهشی (azargoshnasp.net، موضوع تاریخ و هویت ایران) با پیوند به مقاله‌ها و کتاب‌های اسکن‌شده دربارهٔ پهلوی/پارتی/مانوی. **هیچ بیانیهٔ مجوز، کپی‌رایت یا «درباره» در صفحهٔ فهرست و صفحهٔ اصلی پیدا نشد** (صفحهٔ اصلی یک خروجی Word با موضوع تاریخ ایران است) — مجوز **نامشخص** و باید صریح اعلام شود.

### شمارش خودم — همهٔ فایل‌ها دانلود و بررسی شدند
- پیوندهای PDF در صفحه: **۷۰ فایل یکتا** در HTML؛ دانلود موفق: **۶۸ فایل** (۲ پیوند `../../history/Parthians/*.pdf` خارج از پوشهٔ Pahlavi‌اند و در این شمار نیامده‌اند).
- **مجموع: ۸۵۹ صفحه، ۶۴٫۶ مگابایت.**
- **متن قابل‌استخراج با pdftotext در هر ۶۸ فایل: ۰ واژه** (فایل‌هایی با بیش از ۵۰ واژهٔ استخراج‌شدنی: ۰). همهٔ PDFها **تصویریِ خالص**‌اند (بررسی `pdfimages` روی reader1: هر صفحه یک تصویر خاکستری CCITT ‏۶۰۰ dpi).
- OCR آزمایشی با Tesseract (فقط eng/fas):
  - `reader1.pdf` ص ۱: سرلوح Acta Iranica 9 — «A Reader in Manichaean Middle Persian and Parthian»، مری بویس، Bibliothèque Pahlavi، تهران–لیژ/لیدن، بریل ۱۹۷۵، «© 1975 … All rights reserved».
  - `reader1.pdf` ص ۳: فهرست — ۱۸ بخش (متن‌های منثور مانی، سرودهای پدر بزرگی، سرودهای عیسی، …).
  - `reader1.pdf` ص ۵ و ۷: ص ۵ تصویر خط مانوی است (OCR خروجی تقریباً خالی)؛ ص ۷ فهرست مطالب.
  - `hymn1.pdf` ص ۵: مقدمهٔ انگلیسی با واژه‌های نویسه‌گردانی‌شدهٔ پارتی/MP (مثل `’zg’myg B’’I’n`، `angad rosnan`) — **مقالهٔ انگلیسی دربارهٔ متن است، نه خود متن.**
  - `DADISTAN.pdf` ص ۲: مقالهٔ انگلیسی منصور شکی دربارهٔ Mādayān ī Hazār Dādestān (نویسه‌گردانی‌های پراکنده مثل `’ywkyn’`).
  - `wordlist1.pdf` ص ۳: تصویر خط مانوی/پهلوی — OCR خروجی خالی.

### تفکیک زیرمجموعه‌ها (همه تصویری، بدون متن ماشین‌خوان)
| زیرمجموعه | فایل‌ها | صفحات | محتوا | زبان‌ها |
|---|---|---|---|---|
| Boyce, *A Reader in Manichaean MP and Parthian* | reader1–21 | ۲۰۵ (۲۰×۱۰ + ۵) | متن مانوی + نویسه‌گردانی + ترجمه (ساختار سه‌لایهٔ کتاب) | MP مانوی + پارتی (باید جدا شوند!) + ترجمهٔ انگلیسی |
| Boyce, *Manichaean Hymn-Cycles in Parthian* + *World List of Manichaean MP and Parthian* | hymn1–14، hymncycle15–16، wordlist1–15 | سرودها ≈ ۱۹۰ ص؛ فهرست واژگان ≈ ۱۷۰ ص | سرودها (عمدتاً پارتی)؛ فهرست واژگان مانوی MP/پارتی (دادهٔ واژگانی، نه متن پیوسته) | پارتی غالب + MP مانوی |
| مقاله‌های تکی | DADISTAN، PAHLAVIMESHKINSHAHR، pahlavipoem، sitikarnamak، shegoftisistan، zampask_namak(×۲)، soroodmorvaarid، armaghaanbahaar، adabiyatpahlavijalal، thematiclinguisticparallels، onthecompositionayatkar، floodzoroastriantradition، parthianhymns، parthianchristianhymns، parthianpahlaviwords، somenamesnisa | ≈ ۲۹۴ ص | مقاله‌های علمی انگلیسی/فارسی دربارهٔ متون؛ بعضی (مثل shegoftisistan، zampask_namak) متن پهلوی هم دارند | انگلیسی/فارسی + واژه‌های پراکندهٔ MP |

### برآورد خام (تخمین، نیازمند OCR تخصصی — نه عدد تأییدشده)
- Reader: ≈ ۱۵۰ صفحهٔ متن × ≈ ۱۰۰ واژهٔ نویسه‌گردانی در صفحه ≈ **≈ ۱۵٬۰۰۰ واژهٔ نویسه‌گردانی (MP + پارتیِ مخلوط)** — روش: شمار صفحه × چگالی نمونهٔ صفحه‌های متنی؛ خطای بالا.
- سرودها + فهرست واژگان: واژگانی/پارتی‌محور؛ برای هستهٔ MP پیوسته قابل‌اتکا نیست.
- **جمع تأییدشدهٔ MP از آزَرگُشنَسب: ۰ توکن ماشین‌خوان.** هر عدد دیگری تخمین است.

### ارزیابی
- **اعتبار علمی:** بالا از نظر محتوا (بويس، هنینگ، شکی، دريايي، اسکیاروه و…)، ولی **سایت واسط اعتبار علمی ندارد** و فایل‌ها رونوشت اسکن‌شده از کتاب‌ها/مقاله‌های دارای کپی‌رایت‌اند (نمونهٔ صریح: © 1975 Brill).
- **مجوز/AI-training: نامشخص** (سایت بیانیه ندارد)؛ محتوای زیرین عمدتاً **دارای کپی‌رایت** است (بریل ۱۹۷۵ و مقالات BSOAS) — **بدون روشن‌شدن مجوز، وارد دیتاست نشود.**
- **هم‌پوشانی (مهم):** متن‌های Reader بويس همان پیکرهٔ مانوی TITUS + MIRTEXT + بخش مانوی Pārsīg Database است؛ **تکراری محسوب می‌شود و فقط یک بار شمرده شود.**
- **کیفیت: C** — محتوای علمی معتبر ولی فقط تصویری، بدون متن، با مجوز نامشخص؛ نیازمند OCR خط مانوی/پهلوی (که Tesseract معمولی ندارد) + بازبینی متخصص + روشن‌شدن مجوز.
- **دسترسی:** دانلود مستقیم تک‌فایل (HTTP 200)؛ بدون bulk/API؛ راستی‌آزمایی‌شده.

---

## ۳. نامزدهای کتابی/علمی

### ۳٫۱ نیبرگ — *A Manual of Pahlavi* (جلد I و II)
**شناسه:** `NYBERG-MANUAL` · **نشانی:** https://archive.org/stream/a-manual-of-pahlavi-1-henrik-samuel-nyberg/ (item ‏`a-manual-of-pahlavi-1-henrik-samuel-nyberg`؛ جلد II هم در همان item است + PDF جداگانه در parsianjoman.org)

- جلد I (۱۹۶۴، تجدید چاپ اساطیر تهران ۲۰۰۳): «۱۲۸ صفحه متن پهلوی که ۶ صفحه نمونهٔ کتیبه و زبور تورفان است؛ ۱۲۱ صفحه ≈ **۳۳٬۰۰۰ واژه**» — **اظهار خود مؤلف در پیشگفتار است، نه شمارش من.**
- شمارش خودم از `_djvu.txt` جلد I: **۸۱٬۷۷۲ توکن با جداکنندهٔ فضای یونیکد (Python split؛ ‏۵۲٬۲۰۰ با `wc -w` در لوکال C که فاصله‌های یونیکد را نمی‌شمرد)** در کل فایل (۵۰۴٬۶۲۷ بایت) — ولی نمونهٔ میانی فایل نشان می‌دهد صفحات متن (خط پهلوی) به‌صورت **نویسه‌های درهم/گاربل OCR** درآمده‌اند (میانگین طول واژه در ناحیهٔ میانی ۲٫۹ حرف؛ پر از قطعات فارسی/لاتینِ بی‌معنا). **توکن MP قابل‌استفاده از OCR: ۰.** نویسهٔ پهلوی یونیکد: ۰؛ مکرون: فقط ۱۳۰ نویسه در کل فایل.
- جلد II (۱۹۷۴): واژه‌نامه با **≈ ۳٬۰۰۰ مدخل** (اظهار ناشر/Google Books) — دادهٔ واژگانی، نه متن پیوسته.
- **مجوز: محدود/نامشخص برای آموزش مدل** — © Otto Harrassowitz Wiesbaden 1964/1974، «Alle Rechte vorbehalten»؛ تجدید چاپ اساطیر ۲۰۰۳ هم دارای کپی‌رایت است. استفاده در دیتاست نیازمند مجوز ناشر است.
- **هم‌پوشانی:** گزیدهٔ متن‌های نیبرگ همان آثار کلاسیک (بندهشن، مینوی خرد، …) است که در TITUS/MPCD هم هستند — تکراری.
- **کیفیت: B برای مرجع علمی، C برای استخراج** (متن واقعی هست ولی فقط تصویریِ خط پهلوی؛ نیازمند OCR تخصصی یا رونویسی دستی). **توکن MP تأییدشده: ۰؛ تخمین مؤلف: ≈ ۳۳٬۰۰۰ واژهٔ خط پهلوی (تأییدنشده با OCR).**

### ۳٫۲ مکنزی — *A Concise Pahlavi Dictionary* (۱۹۷۱)
**شناسه:** `MACKENZIE-CPD`
- **واژه‌نامه است، نه متن.** ≈ **۴٬۰۰۰ واژهٔ سادهٔ رایج** (اظهار مقدمه: «the commonest 4,000 simple words»)، ۲۳۶ صفحه، OUP ۱۹۷۱، تجدید چاپ Routledge ۲۰۱۴.
- متن کامل در archive.org دیده شد (داخل یک item دیگر) و PDF آن در parsianjoman.org هم هست: https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Concise-Pahlavi-Dictionary.pdf
- **مجوز: © D. N. MacKenzie 1971 / OUP — «All rights reserved»؛** استفادهٔ گسترده نیازمند مجوز است.
- **کیفیت: B به‌عنوان منبع واژگانی/دستوری (جدا از هسته)؛ هرگز به‌عنوان متن پیوسته شمرده نشود. توکن متن اصلی: ۰.**

### ۳٫۳ چاپ سنجانای Dinkard — ⭐ مهم‌ترین یافتهٔ تازهٔ این گزارش
**شناسه:** `DINKARD-SANJANA` · **نشانی نمونه:** https://archive.org/stream/in.ernet.dli.2015.534229/2015.534229.dinkard-vol17_djvu.txt (جلد ۱۷؛ جلدهای ۱، ۸، ۱۳ هم در archive.org یافت شدند)

- ویراستار: Peshotan / Darab Dastur Sanjana، بمبئی، **۱۸۷۴–۱۹۲۲**، ۱۹ جلد (در بعضی فهرست‌ها ۱۷+ جلد). هر جلد: **متن اصلی پهلوی + نویسه‌گردانی رومی + ترجمهٔ انگلیسی و گجراتی + حاشیه + واژه‌نامهٔ گزیده.**
- **بررسی عمیق جلد ۱۷** (Dinkard کتاب IX، بخش I، فصل‌های I–XXXI، ۱۹۲۲) با `_djvu.xml` صفحه‌به‌صفحه (۲۷۴ صفحهٔ اسکن):
  | ناحیه | صفحات اسکن | کل توکن OCR | توکن ASCII (لاتین) |
  |---|---|---|---|
  | مقدمه | ۹–۱۷ (۹ ص) | ۳٬۰۸۵ | ۲٬۶۶۲ |
  | **متن پهلوی + نویسه‌گردانی رومی (ص ۱–۱۰۸ کتاب)** | **۱۹–۱۲۴ (۱۰۶ ص)** | **۲۴٬۲۸۱** | **۱۱٬۰۹۶** |
  | ترجمهٔ انگلیسی | ۱۲۵–۲۰۶ (۸۲ ص) | ۳۲٬۷۷۴ | ۲۵٬۰۵۲ |
  | ترجمهٔ گجراتی | ۲۰۷–۲۶۷ (۶۱ ص) | ۱۵٬۴۴۴ | ۳٬۱۲۲ |
  | واژه‌نامه | ۲۶۹–۲۷۳ (۵ ص) | ۷۹۱ | ۲۵۵ |
  | **کل فایل** | **۲۷۴** | **۷۷٬۶۳۴** | — |
- نمونهٔ خوانا از نویسه‌گردانی (ص ۳۲–۳۳): «*va hamih zaga…an amdih i Yasdan gehan…*» — نویسه‌گردانی واقعی و قابل‌خواندن است، ولی خطوط متن پهلوی در OCR به‌صورت نویسه‌های درهم درآمده‌اند.
- **تخمین نویسه‌گردانی MP در جلد ۱۷: ≈ ۹٬۰۰۰–۱۱٬۰۰۰ توکن** (۱۱٬۰۹۶ توکن ASCII منهای سرصفحه/پانویس انگلیسی ≈ ۱۰–۱۵٪؛ OCR نویزی، نیازمند پاک‌سازی). این **تنها عدد نویسه‌گردانیِ اندازه‌گیری‌شدهٔ این گزارش** است.
- **مجوز:** مالکیت عمومی (۱۸۷۴–۱۹۲۲؛ ویراستاران درگذشته). AI-training: اعلام‌نشده، ولی مالکیت عمومی کم‌ریسک‌ترین نامزد این گزارش است.
- **هم‌پوشانی:** Dinkard IX همان اثری است که وست در SBE ۳۷ ترجمه کرده و TITUS/MPCD متن آن را دارند — **لایهٔ نویسه‌گردانی سنجانا مکمل است، نه اثر تازه؛ در جمع نهایی فقط یک بار شمرده شود.**
- **کیفیت: B** — نویسه‌گردانی علمیِ قابل‌استخراج با نویز OCR؛ نیازمند پاک‌سازی و اعتبارسنجی متخصص.
- **پتانسیل (تخمین):** اگر ۱۹ جلد همین الگو را داشته باشند، ≈ ۱۰۰–۱۵۰ هزار توکن نویسه‌گردانی — **تخمین خام، نیازمند بررسی جلدبه‌جلد؛ در این گزارش فقط جلد ۱۷ اندازه‌گیری شد.**

### ۳٫۴ Jamasp-Asa — *The Pahlavi Texts, Vol 2* (کدکس MK، ۱۹۱۸/۱۹۱۳)
**شناسه:** `JAMASP-ASA-2` · **نشانی:** https://archive.org/stream/in.ernet.dli.2015.217497/2015.217497.The-Pahlavi_djvu.txt
- متن‌های پهلوی کدکس MK (رونویس ۱۳۲۲ میلادی): آیاتکار زریران، شترستانیهای ایران، شگفتی سیستان، خسرو کواتان و ریتک، اندرزهای پیشینیان و… (فهرست مقدمه).
- شمارش خودم: **۵۶٬۶۱۰ واژهٔ OCR در کل فایل**؛ نمونهٔ میانی مقدمهٔ انگلیسی است؛ صفحات متن به **خط پهلوی چاپی**‌اند و OCR آن‌ها گاربل است (در ناحیهٔ میانی فقط ۸٬۵۷۰ از ۱۸٬۸۷۰ توکن، حروف لاتین‌اند و بیشترشان متن انگلیسی مقدمه/حاشیه است).
- **توکن MP تأییدشده از OCR: ۰.** متن واقعی فقط به‌صورت تصویر خط پهلوی است؛ نیازمند OCR تخصصی یا رونویسی.
- **مجوز:** مالکیت عمومی (۱۹۱۸). **کیفیت: C** (منبع دست‌اول معتبر ولی فقط تصویری).

### ۳٫۵ Anklesaria — *Bundahishn* (فاکسیمیلهٔ دست‌نویس TD2، ۱۹۰۸)
**شناسه:** `BUNDAHISHN-ANKLESARIA` · **نشانی:** https://archive.org/stream/in.ernet.dli.2015.61778/2015.61778.The-Bundahishn_djvu.txt
- فاکسیمیلهٔ عکس‌رویی (photo-zinco) از دست‌نویس ایرانی بندهشن بزرگ (TD2، کتابت ۱۵۳۰ میلادی به‌گفتهٔ وست) + مقدمهٔ انگلیسی؛ چاپ ۱۹۰۸.
- **فقط تصویر خط پهلوی؛ OCR قابل‌استفاده ندارد.** مالکیت عمومی (۱۹۰۸). **کیفیت: C** (سند تصویری ارزشمند برای پروژهٔ OCR، نه متن آماده). هم‌پوشانی با بندهشنِ وست (SBE ۵) و TITUS.

### ۳٫۶ Corpus Inscriptionum Iranicarum (CII)
**شناسه:** `CII-PRINT`
- **هیچ پیکرهٔ دیجیتال/آنلاینی ندارد.** CII یک سری چاپی است (لندن، از ۱۹۵۵؛ بخش III: کتیبه‌های پهلوی، از جمله کتیبه‌های خصوصی، نقش رستم، کرتیر، استراکا/پاپیروس، مهرها و سکه‌ها). بررسی وب چیزی جز فهرست کتابخانه‌ای و مقالهٔ ۲۰۰۹ نیبرگ نیافت.
- استثنا/آینده: پروژهٔ SOAS «Beyond Discovery» (۸۲۴ بولای گلی تخت سلیمان) وعدهٔ دیتاست الکترونیکی عکس/مدل سه‌بعدی داده، ولی **هنوز منتشر نشده و متنی ندارد.**
- **کیفیت: D برای دیتاست (دادهٔ قابل‌جمع‌آوری ندارد) — صفر توکن شمرده شود.** فقط به‌عنوان مرجع کتاب‌شناختی برای کتیبه‌ها ثبت شود؛ متن کتیبه‌ها باید از Sasanika / TITUS / مقالات گرفته شود.

---

## ۴. کشف گسترده (جست‌وجوهای انگلیسی)

جست‌وجوها (هر یک با browser.search + بررسی مستقیم): «Middle Persian corpus»، «Pahlavi manuscript digital archive»، «Middle Persian lexical database»، «Sasanian inscriptions corpus»، «Middle Persian documents»، «Manichaean Middle Persian texts»، «Pahlavi text edition»، «Middle Persian linguistic resources» + Hugging Face + Internet Archive + GitHub + Zenodo.

### ۴٫۱ Hugging Face — هیچ دیتاست متن پیوستهٔ MP نیست
- جست‌وجوی API (`huggingface.co/api/datasets?search=pahlavi` و `middle persian`) از این محیط **دو بار بی‌پاسخ ماند** (نشست ناپدید شد) — وضعیت API: **تأییدنشده از این مسیر**؛ ولی جست‌وجوی وب HF نتیجه داد:
- `Asakiri/langdex`: فهرست هم‌ریشه‌ها (۲۱۱M ردیف در کل دیتاست؛ شامل صورت‌های MP تکی مثل *pust*، *murw* با ISO ‏`xmn`) — **دادهٔ واژگانی پراکنده، نه متن؛ توکن MP پیوسته: ۰.**
- `mahyargbn/pahlavi`: «مدل» ۱٫۵۲ کیلوبایت، فقط `.gitattributes`، یک کامیت — **خالی؛ دیتاست نیست.**
- بقیهٔ نتایج (wiki QA و…) فقط **اشارهٔ گذرا** به MP در متن انگلیسی دارند، نه دادهٔ MP.
- **نتیجه: در HF هیچ دیتاست متن فارسی میانه یافت نشد. کیفیت: D/ناموجود.**

### ۴٫۲ Zenodo — هیچ دیتاست MP نیست
- جست‌وجوی Zenodo نتیجهٔ مستقیمی برای MP نداد. نزدیک‌ترین‌ها: OpenITI (متن‌های اسلامی؛ **عربی و فارسی نو**، نه MP) و رکورد IEDC ‏`zenodo.org/records/20490171` که **قبلاً در فاز ۱ شناخته شده** و اینجا تکرار نمی‌شود. **توکن: ۰.**

### ۴٫۳ UCLA Yarshater — Iranian Library (برنامه، نه داده)
- https://yarshater.ucla.edu/research/iranian-library/ — صفحهٔ دامنهٔ کاری: «متون ایرانی میانه شامل کتیبه‌های MP و پارتی؛ متون زرتشتی MP (Book Pahlavi)؛ … ویراست‌ها شامل نویسه‌گردانی/رونویسی و ترجمهٔ انگلیسی». **هیچ متن منتشرشده‌ای در صفحه نیست؛ پروژه در مرحلهٔ اعلام دامنه است.** وضعیت: **آینده/نامشخص؛ ۰ توکن.** (پیگیری در فاز بعد.)

### ۴٫۴ PahGen — مصنوعی؛ از هسته حذف شود
- مقالهٔ NAACL 2025 (Farsi و همکاران): تولید متن پهلوی با LLM + دستور زبان؛ دیتاست موازی انگلیسی–پهلوی **۲۰۰ جفت جملهٔ اعتبارسنجی‌شده + ۳۶۰ جفت ساخته‌شده**. **متن مصنوعی است و طبق قواعد مأموریت (D-tier) هرگز وارد هسته نمی‌شود.** فقط به‌عنوان مرجع روشی ثبت شود.

### ۴٫۵ ParsiPy — قبلاً در فاز ۲ بررسی شده، تکرار نمی‌شود
- ابزارک NLP (openscilab/parsipy)؛ طبق حافظهٔ پروژه، بررسی استاتیک فاز ۲ کامل شد (v0.1 فقط نیمی از ادعاهای مقاله را پیاده کرده) و اجرای زنده بلاک است. **در این گزارش دوباره بررسی نشد.**

### ۴٫۶ نامزدهای واژگانی/دست‌نوشته‌ایِ تأییدنشده
| نامزد | وضعیت |
|---|---|
| Phalavazh (واژه‌نامهٔ آنلاین بر پایهٔ ۹ متن) و Pahlavica | فقط در مقالهٔ Pārsīg Database ذکر شده‌اند؛ **هیچ نشانی زنده‌ای یافت نشد — UNVERIFIED** |
| *Frahang ī Pahlawīg* (متن انتقادی، Academia.edu) | پشت دیوار ورود Academia؛ دانلود بررسی نشد — **UNVERIFIED** |
| Royal Asiatic Society — دو واژه‌نامهٔ پهلوی (IIIF) | **فقط تصویر دست‌نویس**؛ بدون متن؛ لینک: royalasiaticcollections.org (رکوردهای ‏`4g1yg-ngm89`، ‏`t8x8c-6f079`) |
| Haug/Anklesaria — *An Old Pahlavi-Pazand Glossary* (فرهنگ پهلوی، ۱۸۷۰) | در فهرست کتابخانه‌ای دیده شد؛ فایل دانلود و بررسی نشد — **UNVERIFIED** (نامزد فاز بعد) |
| GitHub | جست‌وجوی «Pahlavi / Middle Persian github corpus» چیز تازه‌ای جز MPCD (شناخته‌شده) و ParsiPy نیافت؛ **هیچ مخزن متن MP تازه‌ای پیدا نشد** |

### ۴٫۷ منابعِ از پیش شناخته‌شده که عمداً تکرار نشدند
MPCD، OpenAMPD، Sasanika، TITUS، Pārsīg Database، MIRTEXT، Digital Turfan، eDbMT، IDP، ADA، CII (به‌جز بخش ۳٫۶ بالا)، avesta.org، PahGen (به‌جز ۴٫۴)، Wiktionary — طبق دستور مأموریت دوباره بررسی نشدند. توجه: MPCD طبق پروژهٔ اصلی «حدود ۵۴ متن، ≈ ۶۸۷٬۰۰۰ واژه نویسه‌گردانی/رونویسی» را هدف گرفته (سایت CERES) و در صفحهٔ اصلی‌اش «≈ ۵۰ متن، ≈ ۷۰۵٬۰۰۰ توکن» می‌گوید — این‌ها **هدف پروژه‌اند، نه دادهٔ قابل‌دانلودِ تأییدشده**؛ فاز ۲ دسترسی به آن را گزارش کرده است.

---

## ۵. جدول موجودی (فیلدهای source_inventory.csv)

ستون‌ها: source_id | source_name | source_url | institution | language | language_variant | historical_period | composition_period | manuscript_or_document_date | script | genre | number_of_works | number_of_documents | estimated_words | verified_words | verified_tokens | token_count_method | translation_available | transliteration_available | transcription_available | annotation_available | download_format | bulk_download | api_available | license | ai_training_permission | quality_tier | access_status | verification_status | overlap_status | limitations | evidence_url

| WEST-SBE47 | Pahlavi Texts, Part V (SBE XLVII), E. W. West | https://archive.org/download/PahlaviTexts/PahlaviTexts.pdf | Clarendon Press, Oxford | Middle Persian (underlying) / English (actual file) | Zoroastrian Middle Persian (Book Pahlavi) | Sasanian tradition; compilation 9th c. CE | 9th c. CE (Dinkard VII/V, Zad-sparam selections) | MSS 1020–1659 CE; translation 1897 | Latin (translation only) | religious literature / translation | 3 | 1 | 70312 (extracted EN words) | 70312 (EN) / 0 (MP) | 0 MP; ~50000 EN translation | pdftotext whitespace count; Pahlavi Unicode scan = 0 | yes (EN, whole book) | no (running text) | no | no | PDF (scan) | no (single file) | no | Public domain (1897) | unknown (not stated) | C | live, downloaded | verified (full download + extraction) | overlaps TITUS/MPCD (same works, MP layer) + West vols 5/18/24/37 (EN layer) | OCR noisy; no MP text at all | https://archive.org/download/PahlaviTexts/PahlaviTexts.pdf |
| WEST-SBE-OTH | Pahlavi Texts Parts I–IV (SBE vols 5, 18, 24, 37), E. W. West | https://archive.org (series) | Clarendon Press, Oxford | Middle Persian (underlying) / English (actual) | Zoroastrian Middle Persian | Sasanian tradition; 9th c. CE | 9th c. CE | MSS medieval; translations 1880–1892 | Latin (translation only) | religious literature / translation | ~9 | 4 | not counted | 0 MP | 0 MP | not extracted in this report | yes (EN) | no | no | no | PDF (scan) | no | no | Public domain (1880–1892) | unknown | C | not downloaded here | inferred from series (not file-verified) | same works as TITUS/MPCD | needs per-volume download + extraction | https://linguistlist.org/issues/23/5212/ |
| AZAR-PAHLAVI | Pahlavi Sources (Azargoshnasp.net Pahlavi page) | https://www.azargoshnasp.net/languages/Pahlavi/pahlavi.htm | azargoshnasp.net (personal/research site) | Middle Persian / Parthian / English / Persian | Zoroastrian MP; Manichaean MP; Parthian | Sasanian–early Islamic | 3rd–9th c. CE (works); editions 1937–2003 | MSS medieval; editions 20th c. | Manichaean + Book Pahlavi (images only) | mixed: editions, articles, wordlists | ~50 items | 68 PDFs | not countable (image-only) | 0 extractable | 0 | pdftotext on all 68 files = 0 words; pdfimages check | yes (EN/FA articles + EN translations inside scans) | yes (inside scans, image-only) | yes (inside scans, image-only) | no | PDF (image-only scans) | no (per-file links only) | no | unknown (no statement on site) | unknown | C | live, all 68 files downloaded | verified (all files downloaded; 859 pp, 64.6 MB, 0 extractable words) | Boyce Reader = TITUS Manichaean corpus + MIRTEXT + Parsig DB Manichaean section (duplicate) | image-only; needs specialist OCR; mixed MP/Parthian; copyrighted underlyings (e.g. © Brill 1975) | https://www.azargoshnasp.net/languages/Pahlavi/pahlavi.htm |
| AZAR-READER | Boyce, A Reader in Manichaean MP and Parthian (21 parts) | https://www.azargoshnasp.net/languages/Pahlavi/reader1.pdf (…reader21.pdf) | Bibliothèque Pahlavi / Brill (1975) via azargoshnasp.net | Manichaean Middle Persian + Parthian | Manichaean MP (subset) | Sasanian–early Islamic | 3rd–9th c. CE | MSS Turfan; edition 1975 | Manichaean script (images) | Manichaean religious texts | 59 texts (per Parsig news) | 21 PDFs | ~15000 (rough estimate) | 0 extractable | 0 | page count × sampled density (estimate only); OCR sample | yes (EN, inside scans) | yes (inside scans, image-only) | yes (inside scans) | no | PDF (image-only) | no | no | © 1975 Brill, All rights reserved (from scan p.3) | unknown / restricted | C | live, downloaded | verified (files + OCR samples; counts estimated) | duplicates TITUS/MIRTEXT/Parsig Manichaean | image-only; MP/Parthian mixed; copyrighted | https://www.azargoshnasp.net/languages/Pahlavi/reader1.pdf |
| NYBERG-MANUAL | Nyberg, A Manual of Pahlavi, vols I–II | https://archive.org/stream/a-manual-of-pahlavi-1-henrik-samuel-nyberg/ | Harrassowitz (1964/1974); reprint Asatir, Tehran (2003) | Middle Persian | Zoroastrian MP (Book Pahlavi) | Sasanian tradition | 9th c. CE (texts) | MSS medieval; edition 1964/1974 | Book Pahlavi (images) + Latin (intro/index) | chrestomathy + glossary | ~20 texts (vol I) | 2 vols | 33000 (author statement, vol I texts) | 0 usable from OCR | 0 | djvu.txt token count 81772 (whole file, Python Unicode split; mostly OCR garbage on script pages); author statement for 33000 | no (texts only; glossary vol II) | no (script, not Latin) | no | yes (index, paradigms, notes) | PDF + djvu.txt | no | no | © Harrassowitz 1964/1974, All rights reserved | unknown / restricted | B/C | live, djvu.txt downloaded | verified (file downloaded; script pages OCR-garbage, sampled) | same classic works as TITUS/MPCD | script pages need specialist OCR/transcription; copyrighted; 33000 is author claim, not verified | https://archive.org/stream/a-manual-of-pahlavi-1-henrik-samuel-nyberg/A%20MANUAL%20OF%20PAHLAVI%201%20-%20HENRIK%20SAMUEL%20NYBERG_djvu.txt |
| MACKENZIE-CPD | MacKenzie, A Concise Pahlavi Dictionary | https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Concise-Pahlavi-Dictionary.pdf | Oxford University Press (1971); Routledge reprint (2014) | Middle Persian / English | Zoroastrian MP | Sasanian | 3rd–7th c. CE (lexicon) | — | Latin transcription | dictionary | 0 running texts | 1 | 4000 headwords (author statement) | 0 running-text words | 0 | headword count from preface | yes (EN glosses) | yes (transcription headwords) | yes | no | PDF | no | no | © D. N. MacKenzie 1971 / OUP, All rights reserved | unknown / restricted | B (lexical only) | live (PDF found) | verified (bibliographic + full-text seen) | lemmata overlap MPCD dictionary scope | dictionary only — never core running text | https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Concise-Pahlavi-Dictionary.pdf |
| DINKARD-SANJANA | Sanjana (ed.), The Dinkard: Original Pahlavi Text (19 vols, 1874–1922) | https://archive.org/stream/in.ernet.dli.2015.534229/ (vol 17) | Duftur Ashkara Press, Bombay / Sir Jamshedji Translation Fund | Middle Persian | Zoroastrian MP | Sasanian tradition; compilation 9th c. CE | 9th c. CE | MS DM etc.; edition 1874–1922 | Book Pahlavi (images) + Latin transliteration | religious encyclopedia | 9 books (Dinkard) | 19 vols (vol 17 probed) | ~10000 transliteration tokens in vol 17 (estimate) | 11096 ASCII tokens in text+transliteration zone (106 pp) | ~9000–11000 transliteration (estimate) | per-page DjVuXML token counts (measured); ASCII-token filter | yes (EN, 82 pp, ~25052 ASCII tokens) | yes (Roman, pp. 1–108) | no | yes (footnotes, glossary) | PDF + djvu.txt + djvu.xml | no (per-volume) | no | Public domain (1874–1922) | unknown (not stated; PD = lowest risk) | B | live, vol 17 fully measured | verified (vol 17 page-level XML counts) | Dinkard IX = West SBE 37 (EN) + TITUS/MPCD (MP) — transliteration layer is complementary | OCR noisy; only vol 17 measured; other vols need same treatment | https://archive.org/download/in.ernet.dli.2015.534229/2015.534229.dinkard-vol17_djvu.txt |
| JAMASP-ASA-2 | Jamasp-Asana (ed.), The Pahlavi Texts, Vol 2 (Codex MK, 1918) | https://archive.org/stream/in.ernet.dli.2015.217497/2015.217497.The-Pahlavi_djvu.txt | Fort Printing Press, Bombay | Middle Persian | Zoroastrian MP | Sasanian tradition | 9th c. CE (texts) | Codex MK copied 1322 CE; edition 1918 | Book Pahlavi (printed type, images) | religious / wisdom literature | ~21 texts (per intro) | 1 | not countable (script images) | 0 usable from OCR | 0 | djvu.txt 56610 words (mostly EN intro + OCR garbage) | no (intro EN only) | no | no | yes (intro, critical notes) | PDF + djvu.txt | no | no | Public domain (1918) | unknown (not stated) | C | live, djvu.txt downloaded | verified (file downloaded; sampled) | same works as TITUS/MPCD | script-only images; needs specialist OCR | https://archive.org/stream/in.ernet.dli.2015.217497/2015.217497.The-Pahlavi_djvu.txt |
| BUNDAHISHN-ANK | Anklesaria (ed.), Bundahishn (facsimile of MS TD2, 1908) | https://archive.org/stream/in.ernet.dli.2015.61778/2015.61778.The-Bundahishn_djvu.txt | Parsi Punchayet / Victoria Jubilee Pahlavi Text Fund | Middle Persian | Zoroastrian MP | Sasanian tradition | 9th c. CE | MS TD2 copied 1530 CE; facsimile 1908 | Book Pahlavi (facsimile images) | cosmology | 1 | 1 | not countable (images) | 0 | 0 | not extracted (facsimile) | no | no | no | yes (EN intro) | PDF + djvu.txt | no | no | Public domain (1908) | unknown (not stated) | C | live (found) | partially verified (bibliographic + text seen) | same work as West SBE 5 (EN) + TITUS/MPCD | facsimile only; OCR project material, not text | https://archive.org/stream/in.ernet.dli.2015.61778/2015.61778.The-Bundahishn_djvu.txt |
| CII-PRINT | Corpus Inscriptionum Iranicarum (Part III: Pahlavi Inscriptions) | https://www.cambridge.org/core/journals/bulletin-of-the-school-of-oriental-and-african-studies/article/abs/new-corpus-inscriptionum-iranicarum/D4B0F0AE4B136DE3B23CB24CBEF63C4E | SOAS / international committee (London, from 1955) | Middle Persian (inscriptional) | Inscriptional MP | Sasanian (224–651 CE) | 3rd–7th c. CE | 3rd–7th c. CE | Inscriptional Pahlavi | inscriptions | ~100s (portfolios) | many portfolios, print only | 0 digital | 0 | 0 | no digital text exists | yes (print) | yes (print) | no | no | print only | no | no | unknown (print, in copyright) | unknown | D (no data) | no digital access | verified (no digital corpus found) | inscriptions covered by Sasanika/TITUS | no bulk text; SOAS bullae dataset forthcoming, not published | https://www.soas.ac.uk/research/beyond-discovery-religion-economics-and-administration-sasanian-iran-through-new-clay |
| HF-NONE | Hugging Face — no Middle Persian running-text dataset found | https://huggingface.co/datasets/Asakiri/langdex (nearest hit) | Hugging Face (various uploaders) | Middle Persian (word forms only) | — | Sasanian | — | — | Latin | cognate wordlists | 0 texts | 0 | 0 running words | 0 | 0 | web search + API attempt (API unanswered twice) | no | no | no | no | parquet (langdex) | yes (langdex) | yes (HF API) | varies (langdex: check card) | unknown | D | search-verified | partially verified (search yes; API no) | langdex MP forms overlap dictionaries | no running text; mahyargbn/pahlavi is an empty 1.52 kB model | https://huggingface.co/datasets/Asakiri/langdex |
| ZENODO-NONE | Zenodo — no Middle Persian dataset found | https://zenodo.org (search) | Zenodo | — | — | — | — | — | — | — | 0 | 0 | 0 | 0 | 0 | web search | no | no | no | no | — | no | no | — | unknown | D (absent) | search-verified | partially verified | IEDC record 20490171 already known (Phase 1) | OpenITI is Arabic/New Persian, not MP | https://zenodo.org/records/20490171 |
| UCLA-IRANLIB | UCLA Yarshater Center — Iranian Library (planned) | https://yarshater.ucla.edu/research/iranian-library/ | UCLA Yarshater Center | Middle Persian (planned) | Book Pahlavi (planned) | Sasanian | — | — | Latin transliteration (planned) | editions (planned) | 0 published | 0 | 0 | 0 | 0 | scope page read | planned | planned | planned | planned | — | no | no | unknown | unknown | UNVERIFIED (forthcoming) | scope page live | verified (no texts published yet) | — | monitor for future releases | https://yarshater.ucla.edu/research/iranian-library/ |
| PAHGEN | PahGen (NAACL 2025) — synthetic Pahlavi generation | https://lacuna.tiptreesystems.com/work/pahgen-generating-ancient-pahlavi-text-via-grammar-guided | NAACL 2025 authors | Middle Persian (synthetic) | — | — | — | — | Latin transliteration | synthetic parallel data | 0 authentic texts | 1 paper + 560 sentence pairs | 560 sentences (200 verified + 360 generated) | 0 authentic | 0 | paper abstract | yes (EN–Pahlavi pairs) | yes (generated) | no | no | paper | no | no | unknown (paper) | unknown | D (synthetic — excluded from core) | paper live | verified (paper summary) | — | synthetic data must never fill the 1M target | https://lacuna.tiptreesystems.com/work/pahgen-generating-ancient-pahlavi-text-via-grammar-guided |
| UNVERIFIED-OTH | Phalavazh / Pahlavica; Frahang ī Pahlawīg (critical text); Haug Old Pahlavi-Pazand Glossary | — (no live URL found) | various | Middle Persian | — | — | — | — | — | dictionary / glossary | — | — | — | — | — | not probed | — | — | — | — | — | — | — | unknown | unknown | UNVERIFIED | not verified | unverified | — | need live URL / access check in next phase | https://irr.urd.ac.ir/article_184873_0b3ac982a83455c45172268c6f0e9abb.pdf (source mentioning Phalavazh/Pahlavica) |

---

## ۶. جمع‌بندی توکن و فاصله تا یک میلیون

| منبع | MP اصلی (خط پهلوی، ماشین‌خوان) | MP نویسه‌گردانی (تأییدشده/تخمین) | ترجمهٔ انگلیسی (موازی، جدا) |
|---|---|---|---|
| وست SBE ۴۷ | ۰ | ۰ | ≈ ۵۰٬۰۰۰ واژهٔ EN |
| آزَرگُشنَسب (۶۸ فایل) | ۰ | ۰ تأییدشده؛ ≈ ۱۵٬۰۰۰ تخمین خام (Reader، MP+پارتی مخلوط) | درون اسکن‌ها، شمرده‌نشده |
| نیبرگ جلد I | ۰ | ۰ تأییدشده؛ ≈ ۳۳٬۰۰۰ اظهار مؤلف (تأییدنشده) | — |
| مکنزی | ۰ (واژه‌نامه) | ۴٬۰۰۰ مدخل (واژگانی) | — |
| Dinkard سنجانا جلد ۱۷ | ۰ (خط پهلوی تصویری) | **≈ ۹٬۰۰۰–۱۱٬۰۰۰ (اندازه‌گیری‌شده، نویزی)** | ≈ ۲۵٬۰۰۰ توکن ASCII |
| Jamasp-Asa جلد ۲ | ۰ | ۰ | — |
| بندهشن فاکسیمیله | ۰ | ۰ | — |
| CII / HF / Zenodo / UCLA | ۰ | ۰ | — |
| **جمع این گزارش** | **۰** | **≈ ۱۰٬۰۰۰ تأییدشدهٔ نویزی + ≈ ۴۸٬۰۰۰ تخمینِ تأییدنشده** | ≈ ۷۵٬۰۰۰ واژهٔ EN موازی |

**فاصله تا هدف:** حتی با خوش‌بینانه‌ترین تخمین‌ها، این گزارش **کمتر از ۶٪ هدف یک‌میلیون‌توکنی** را پوشش می‌دهد و **هیچ توکن تمیزِ ماشین‌خوانِ خط اصلی** ندارد. پر کردن هدف فقط از مسیر MPCD (هدف اعلامی ≈ ۷۰۵٬۰۰۰ توکن، دسترسی در فاز ۲ گزارش شد)، TITUS، OpenAMPD و Pārsīg Database ممکن است — و Dinkard سنجانا تنها مکمل تازهٔ واقعی این گزارش است.

## ۷. توصیهٔ اولویت‌بندی (برای نقشهٔ راه)
1. **فوری/کم‌ریسک:** استخراج نویسه‌گردانی همهٔ جلدهای Dinkard سنجانا (مالکیت عمومی) با همان روش DjVuXML صفحه‌به‌صفحه + پاک‌سازی OCR — تنها مسیر تازهٔ این گزارش به ≈ ۱۰۰ هزار توکن.
2. **نیازمند OCR تخصصی:** آزَرگُشنَسب Reader (بويس) — ولی اول مجوز Brill/وارث و جداسازی MP از پارتی؛ بدون مجوز وارد دیتاست نشود.
3. **موازی:** ترجمه‌های وست (مالکیت عمومی) را فقط به‌عنوان **لایهٔ موازی انگلیسی** نگه دار، جفت‌شده با متن اصلی TITUS/MPCD؛ هرگز به‌حساب MP نیاید.
4. **کنار گذاشته شوند:** PahGen (مصنوعی)، CII (بدون دادهٔ دیجیتال)، HF/Zenodo (چیزی ندارند)، مکنزی/نیبرگ جلد II (فقط واژگانی).
5. **پیگیری:** UCLA Iranian Library (انتشار آینده)، Phalavazh/Pahlavica (پیدا کردن نشانی زنده)، جلدهای دیگر وست (دانلود و استخراج جداگانه)، فهرست کامل جلدهای Dinkard سنجانا در archive.org.

## ۸. محدودیت‌ها و کارهای تأییدنشده (صادقانه)
- API هاگینگ‌فیس از این محیط دو بار بی‌پاسخ ماند (نشست ناپدید شد)؛ نتیجهٔ HF بر پایهٔ جست‌وجوی وب است، نه فراخوانی موفق API.
- دانلود Dinkard ۱۷ از archive.org یک بار HTTP 500 داد و در تلاش دوم موفق شد؛ `_djvu.xml` هم اول ۵۰۰ داد.
- جلدهای ۱، ۸، ۱۳ Dinkard و جلدهای دیگر وست فقط «یافت» شدند، نه اندازه‌گیری.
- برآورد ≈ ۱۵٬۰۰۰ واژه برای Reader بويس و ≈ ۱۰۰–۱۵۰ هزار برای کل Dinkard **تخمین خام** است و باید با OCR/استخراج جلدبه‌جلد جایگزین شود.
- هیچ توکنایزر مدل پایه‌ای به‌کار نرفت؛ همهٔ اعداد «واژه با فاصله»‌اند و برای مقایسه با هدف یک‌میلیون‌توکنی باید با توکنایزر نهایی بازمحاسبه شوند.

## ۹. پیوندهای اصلیِ هر ادعای کلیدی
- وست SBE ۴۷ (PDF): https://archive.org/download/PahlaviTexts/PahlaviTexts.pdf
- فهرست پنج جلد وست: https://linguistlist.org/issues/23/5212/
- آزَرگُشنَسب پهلوی: https://www.azargoshnasp.net/languages/Pahlavi/pahlavi.htm
- نیبرگ جلد I (djvu.txt): https://archive.org/stream/a-manual-of-pahlavi-1-henrik-samuel-nyberg/A%20MANUAL%20OF%20PAHLAVI%201%20-%20HENRIK%20SAMUEL%20NYBERG_djvu.txt
- مکنزی (PDF): https://www.parsianjoman.org/wp-content/uploads/2015/09/A-Concise-Pahlavi-Dictionary.pdf
- Dinkard جلد ۱۷ (djvu.txt): https://archive.org/download/in.ernet.dli.2015.534229/2015.534229.dinkard-vol17_djvu.txt
- Jamasp-Asa جلد ۲: https://archive.org/stream/in.ernet.dli.2015.217497/2015.217497.The-Pahlavi_djvu.txt
- بندهشن فاکسیمیله: https://archive.org/stream/in.ernet.dli.2015.61778/2015.61778.The-Bundahishn_djvu.txt
- MPCD (هدف اعلامی ۶۸۷٬۰۰۰/۷۰۵٬۰۰۰ توکن): https://ceres.rub.de/en/research/projects/mpcd/ و https://www.mpcorpus.org/
- مقالهٔ Pārsīg Database (ذکر Phalavazh/Pahlavica): https://irr.urd.ac.ir/article_184873_0b3ac982a83455c45172268c6f0e9abb.pdf
- UCLA Iranian Library: https://yarshater.ucla.edu/research/iranian-library/
- SOAS Beyond Discovery (بولاها): https://www.soas.ac.uk/research/beyond-discovery-religion-economics-and-administration-sasanian-iran-through-new-clay
- HF langdex: https://huggingface.co/datasets/Asakiri/langdex
- PahGen: https://lacuna.tiptreesystems.com/work/pahgen-generating-ancient-pahlavi-text-via-grammar-guided
