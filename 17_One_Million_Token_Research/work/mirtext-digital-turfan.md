# گزارش بررسی منابع: MIRTEXT و Digital Turfan (DTA)

**مأموریت:** شناسایی و راستی‌آزمایی منابع برای دیتاست یک‌میلیون‌توکنی فارسی میانه ساسانی
**تاریخ بررسی:** ۱ دسامبر ۲۰۲۶ (۱۱ آذر ۱۴۰۵)
**بررسی‌کننده:** ایجنت زیرمجموعه (source investigator)
**سند مأموریت:** `~/workspace/user/files/-__-__T-127334a2.md` (بخش‌های ۲–۶، ۹، ۱۱)

---

## خلاصه اجرایی

| منبع | وضعیت | واژه‌های MP تأییدشده | توکن MP تأییدشده | سطح کیفی | مجوز AI training |
|---|---|---|---|---|---|
| **MIRTEXT** | زنده، دانلود و شمارش شد | **≈ ۲۹٬۷۲۰ واژه** (نویسه‌گردانی لاتین) | **≈ ۳۶٬۰۰۰–۴۵٬۰۰۰ (تخمین)** | **A** | **نامشخص** |
| **Digital Turfan / DTA** | زنده، تصویر واقعی دانلود شد | **۰** (فقط تصویر، بدون متن) | **۰** | **C** (به‌عنوان منبع متنی) | **نامشخص / داده نشده** |

**نکته کلیدی که نباید گم شود:** MIRTEXT **هیچ متن فارسی میانه‌ای به خط اصلی (مانوی) ندارد** — کل فایل نویسه‌گردانی لاتین است. توکن‌های خط اصلی = صفر. DTA خط اصلی را فقط به‌صورت **تصویر JPEG** دارد، بدون هیچ متن ماشین‌خوان. پس سهم واقعی این دو منبع از هدف یک میلیون توکن، فقط ≈ ۳۶–۴۵ هزار توکن تخمینی نویسه‌گردانی مانوی است (≈ ۴٪ هدف) — و آن هم در **زیرمجموعه مستقل مانوی**، نه در هسته زرتشتی/ساسانی.

---

## روش بررسی (شفاف)

1. **بررسی زنده با curl:** هر دو سایت HTTP 200 دادند (سرور nginx، BBAW). فایل‌ها واقعاً دانلود شدند، نه فقط مشاهده صفحه.
2. **MIRTEXT — دو تجزیه مستقل:** فایل PDF (`mirtext-2.pdf`، ۱۳۰۳ صفحه، ۲٬۰۰۵٬۴۰۱ بایت، ساخته‌شده ۸ ژوئیه ۲۰۱۴) با `pdftotext` استخراج شد و فایل HTML (`wmirtext.html`، ۱٬۹۹۵٬۳۴۲ بایت) جداگانه تجزیه شد. هر دو همان محتوا را دارند (شروع با M3، پایان با M7201 + نقل‌قول‌های فهرست Boyce).
3. **جداسازی زبان:** متن به‌صورت خط‌به‌خط بر اساس برچسب‌های زبانی خود فایل (`{MP.}`، `{Parth.}`، `{Sogd.}` و…) به بخش‌های MP / پارتی / سغدی تقسیم شد. واژه‌ها فقط از ستون سوم (متن) شمرده شدند؛ ستون‌های ارجاع (شماره نسخه و سطر) شمرده نشدند.
4. **شمارش واژه (refined):** بعد از حذف توضیحات `{...}`، علامت `°` و `*`، توکن‌هایی که هیچ حرفی نداشتند (فقط نشانگرهای جای خالی مثل `[‧‧‧‧]` و `(...)`) حذف شدند. عدد خام (همه توکن‌های جدا با فاصله) هم جداگانه گزارش شده است.
5. **DTA — رکورد واقعی:** صفحه فهرست گروه M، یک صفحه قطعه (`dta_m0001.html`) و یک تصویر واقعی (`m0001_seite1.jpg`، ‏۱۳۶۱×۱۰۷۱، ‏۱۳۱KB) دانلود و تأیید شد.

### اعتبارسنجی متقابل شمارش MP

| تجزیه | واژه MP (refined) | واژه MP (خام) | سطرهای متنی MP |
|---|---|---|---|
| PDF | ۲۹٬۷۵۶ | ۳۷٬۳۸۶ | ۱۴٬۲۱۸ (سطر فیزیکی؛ سطرهای بلند دو تکه شده‌اند) |
| HTML | ۲۹٬۶۸۹ | ۳۶٬۸۷۲ | ۱۱٬۶۰۸ (سطر منطقی) |
| **مبنای گزارش** | **≈ ۲۹٬۷۲۰** (میانگین؛ اختلاف دو تجزیه ۰٫۲٪) | **≈ ۳۷٬۰۰۰** | — |

توافق ۰٫۲٪ بین دو تجزیه مستقل، عدد MP را قابل‌اعتماد می‌کند. (برای پارتی اختلاف بیشتر است: ۳۵٬۸۵۰ در PDF در برابر ۴۱٬۱۵۴ در HTML — علت تفاوت در نحوه شکست سطرها و ستون‌هاست؛ پارتی هدف این مأموریت نیست و به‌صورت بازه گزارش می‌شود.)

### روش محاسبه توکن (شفاف، طبق بند ۵ سند مأموریت)

- **توکنایزر مدل پایه هنوز انتخاب نشده است**، پس شمارش مستقیم با توکنایزر انجام **نشد**.
- مبنا: واژه‌های تأییدشده با فاصله (whitespace words) + تعداد حروف (MP: ≈ ۱۱۷٬۲۳۶ حرف، بدون براکت و نقطه‌گذاری).
- **تخمین توکن:** ۲۹٬۷۲۰ واژه × ۱٫۲ تا ۱٫۵ توکن به‌ازای هر واژه (بازه معمول برای نویسه‌گردانی لاتین با علائم تشخیص در توکنایزرهای چندزبانه زیر-واژه‌ای) = **≈ ۳۶٬۰۰۰–۴۵٬۰۰۰ توکن**. این عدد **تخمین** است، نه شمارش تأییدشده، و نباید به‌عنوان عدد قطعی نقل شود.
- **اصل مهم:** متن به خط مانوی و نویسه‌گردانی لاتینِ آن **یک محتوا**ست؛ چون فقط نویسه‌گردانی در دسترس است، هیچ دوبرابرشماری رخ نداده است. خط اصلی = ۰ توکن.

---

## منبع ۱: MIRTEXT

### شناسنامه

- **نام:** MIRTEXT — Manichaean Middle Persian and Parthian Texts / «Database of Middle Persian and Parthian Manichaean Texts»
- **URL صفحه معرفی:** https://turfan.bbaw.de/texte/mirtext.html
- **فایل متن (PDF):** https://turfan.bbaw.de/bilder/mirtext-2.pdf
- **فایل متن (HTML):** https://turfan.bbaw.de/dta/mirtext/wmirtext.html
- **نهاد:** Berlin-Brandenburgische Akademie der Wissenschaften (BBAW) — Akademienvorhaben **Turfanforschung** (مسئول: Prof. Dr. Abdurishid Yakup — yakup@bbaw.de). صفحه اصلی پروژه: https://turfan.bbaw.de/
- **گردآورنده علمی:** D. Durkin-Meisterernst (مجموعه را S. N. C. Lieu برای Manichaean Database گرد آورد؛ D. N. MacKenzie بازبینی و تکمیل کرد، با متن‌های W. Sundermann؛ Durkin-Meisterernst آن را به قالب پایگاه‌داده درآورد و همه مواد را گاه با اصل نسخه‌ها در برلین و سن‌پترزبورگ و گاه با عکس/فاکسیمیله بازبینی کرد).
- **مبنای علمی چاپی:** مبنای متنیِ کتاب *Dictionary of Manichaean Middle Persian and Parthian* (D. Durkin-Meisterernst, **Dictionary of Manichaean Texts, Vol. III, 1: Texts from Central Asia and China**, Turnhout: Brepols, **2004**، ‏Corpus Fontium Manichaeorum) — لینک ناشر در خود صفحه آمده است.
- **وضعیت دسترسی (تأییدشده ۱ دسامبر ۲۰۲۶):** هر دو فایل بدون لاگین، با HTTP 200 در دسترس‌اند. صفحه معرفی آخرین‌بار ۱۲ سپتامبر ۲۰۲۲ تغییر کرده؛ PDF در ۸ ژوئیه ۲۰۱۴ ساخته شده است (یعنی محتوا از ۲۰۱۴ به‌روز نشده است).

### چه محتوایی دارد؟

- **همه متون منتشرشده پارتی و فارسی میانه به خط مانوی** در مجموعه تورفان برلین + متون منتشرشده مجموعه Salemann در سن‌پترزبورگ + متون معادل مجموعه Otani + چند قطعه پراکنده دیگر. متون **منتشرنشده** وارد نشده‌اند. قطعه‌ای که رونوشتِ متن شناخته‌شده‌ای تشخیص داده شده، جداگانه نیامده بلکه در متن تلفیقی ادغام شده است.
- **فقط متن منتشرشده و نقل‌قول‌های منتشرشده** (از جمله نقل‌قول‌های کوتاه از متون منتشرنشده و نقل‌قول‌های فهرست Boyce در انتهای فایل).
- ساختار سه‌ستونه: (۱) ارجاع به ویرایش متن، (۲) ارجاع به نسخه خطی (با `=` برای چند نسخه)، (۳) متن در **ویرایش دیپلماتیک** (diplomatic edition) که هر سطر اصل را به‌صورت قابل‌تبدیل بازتولید می‌کند؛ توضیحات گاه در `{...}` آمده است. در صورت چند نسخه، متن تلفیقی (compiled) ارائه شده که دقیقاً متن هیچ قطعه‌ای نیست.
- **زبان‌ها در یک فایل مخلوط‌اند** اما برچسب‌گذاری شده‌اند: MP، پارتی، و گاه بخش‌هایی به سغدی و اویغوری. ترتیب متن‌ها تابع هیچ اصل سخت‌گیرانه‌ای نیست و ترتیب افزوده‌شدن به پایگاه‌داده را نشان می‌دهد.
- **ترجمه ندارد.** ترجمه‌ها فقط در ویرایش‌های چاپی (مثل Berliner Turfantexte) موجود‌اند، نه در این فایل.
- **خط اصلی ندارد.** فایل فقط نویسه‌گردانی لاتین با علائم تشخیص (ʾ, ʿ, š, ṯ, ẖ و…) است؛ تصویر خط مانوی در DTA است.

### شمارش تأییدشده (جداسازی زبان)

| زبان | مدخل متنی (سربرگ با سیگلوم) | سطر متنی | واژه تأییدشده (refined) | واژه خام | وضعیت در دیتاست |
|---|---|---|---|---|---|
| **فارسی میانه (MP)** | ۶۶۷ (+ ۳۵ سربرگ قطعه‌ای) | ۱۴٬۲۱۸ | **۲۹٬۷۲۰** | ≈ ۳۷٬۰۰۰ | **زیرمجموعه مستقل مانوی** |
| پارتی (Pa) | ۱٬۱۴۵ (+ ۵۴) | ۲۰٬۴۶۹ | ۳۵٬۸۵۰–۴۱٬۱۵۴ (بازه، وابسته به تجزیه) | ≈ ۵۰٬۰۰۰–۵۶٬۰۰۰ | **حذف از MP؛ جداگانه نگهداری شود** |
| سغدی | ۸۶ (+ ۱۲) | ۲٬۳۷۱ | ۲٬۸۰۰–۴٬۱۰۰ | ≈ ۴٬۵۰۰–۶٬۲۰۰ | **حذف از MP** |
| ترکی/اویغوری | ۲–۳ | ۲۴ | ≈ ۳۱–۶۵ | ≈ ۶۵ | حذف |
| **جمع کل فایل** | ≈ ۱٬۹۰۰ | ۳۷٬۰۸۲ | **≈ ۶۹٬۸۰۰–۷۳٬۷۰۰** | ≈ ۹۸٬۰۰۰–۱۰۴٬۰۰۰ | — |

- **تعداد اسناد:** حدود ۲٬۵۳۸ رشته سیگلوم M متمایز در فایل دیده شد (عدد تقریبی، شامل ارجاع‌ها؛ نه شمارش دقیق اسناد). صفحه معرفی تعداد دقیق قطعه نمی‌دهد.
- **میزان جای خالی:** اختلاف واژه خام و refined (≈ ۷٬۶۰۰ توکن در MP، حدود ۲۰٪) نشانگرهای جای خالی/بازسازی (`[‧‧‧‧]`، `(...)` و…) هستند، نه واژه واقعی — در شمارش تأییدشده حذف شده‌اند.
- **نمونه متن واقعی (M3، سطر ۱–۳):** `ʾmd kš ʾn nwhzʾdg / ʿyg trkwmʾn ʾwd kwštyẖ / d(h.)r ʾwd ʾbzxyʾ ʿy pʾrsyg` — نویسه‌گردانی MP با بازسازی در پرانتز.
- **متون شاخص MP در فایل:** `Šbrg` (Šābuhragān مانی، قرن ۳م)، `M3` (آخرین باریابی مانی نزد شاه)، `KawA` و…؛ همچنین سرودها، مزامیر، موعظه‌ها، متن‌های کیهان‌شناختی و تمثیلی، نامه‌ها، متن جادویی (M389) و متن فال (M556).

### دوره تاریخی — تفکیک الزامی

- **زبان:** فارسی میانه مانوی. **تاریخ تألیف اصل‌ها:** قرن ۳ تا ۷ میلادی (Šābuhragān قرن ۳م، تقدیم به شاپور یکم).
- **تاریخ نسخه‌های خطی:** نسخه‌های تورفان عمدتاً **رونوشت‌های قرن ۹ و ۱۰ میلادی** از اصل‌های قرن ۳ تا ۷ هستند (به نقل از معرفی *Grammatik des Westmitteliranischen* دورکین-مایستررنست: «9th and 10th-century copies of originals from the 3rd up to the 7th century»).
- پس این متن‌ها **هم‌زمان با دوره ساسانی نیستند**؛ زبانشان فارسی میانه است ولی نسخه‌ها پساساسانی‌اند. طبق بند ۲ سند مأموریت، باید با همین توضیح وارد زیرمجموعه مانوی شوند، نه به‌عنوان سند هم‌زمان ساسانی.

### اعتبار علمی

- بسیار بالا از نظر متن‌شناسی: گردآوری‌شده از ویرایش‌های صد سال پژوهش، بازبینی‌شده با اصل نسخه‌ها یا عکس‌ها، با ارجاع دقیق نسخه/رو/ستون/سطر برای هر سطر، و مبنای فرهنگ لغت معتبر Brepols 2004. سرپرست پروژه (Durkin-Meisterernst) رئیس وقت پروژه Turfanforschung در BBAW و استاد ایران‌شناسی دانشگاه آزاد برلین است.
- محدودیت: قالب فایل تخت (PDF/HTML) است، نه TEI/XML؛ حاشیه‌نویسی صرفی/نحوی ندارد؛ تاریخ انتشار هر قطعه در فایل نیامده (ارجاع به Boyce 1960، Sundermann 1997، Weber 2000 داده شده)؛ محتوای فایل از ۲۰۱۴ به‌روز نشده و پایگاه‌داده وعده‌داده‌شده (متن + فهرست + تصویر) که در صفحه «در سال‌های آینده» وعده داده شده، تا امروز تحویل نشده است.

### دسترسی فنی و مجوز

- **فرمت دانلود:** PDF تکی (۱٬۳۰۳ صفحه) + HTML تکی (یک فایل ۲ مگابایتی). دانلود انبوه به معنای «کل پیکره در یک فایل» ممکن است؛ ولی **API ندارد**، TEI/XML/JSON/CSV ندارد، و فایل نیازمند تجزیه (پارس) دستی است (ستون‌ها با `<tab>` جدا شده‌اند؛ در HTML با فاصله).
- **مجوز:** در صفحه، PDF و HTML **هیچ بیانیه مجوزی** نیست (جست‌وجوی متن کامل صفحه و فراداده PDF: بدون copyright/license). مجوز استفاده برای آموزش مدل **نامشخص** است و باید صراحتاً نامشخص گزارش شود. متن‌های باستانی فی‌نفسه مشمول حق نشر نیستند، ولی این ویرایشِ علمیِ نویسه‌گردانی، اثر پژوهشی Durkin-Meisterernst/BBAW است؛ بازنشر و استفاده آموزشی آن بدون اجازه BBAW قابل فرض نیست. **توصیه:** مکاتبه با Turfanforschung (yakup@bbaw.de / durkin-meisterernst@bbaw.de) پیش از ورود به دیتاست.
- **هم‌پوشانی:** با کتاب چاپی Dictionary III/1 هم‌پوشانی ۱۰۰٪ دارد (همان مبنای متنی — منبع جدا نیست). با DTA گروه M در سطح نسخه هم‌پوشانی دارد (همان قطعه‌ها: اینجا متن، آنجا تصویر). فایل نمونه `textempdeutsch.pdf` (‏۲۳ صفحه، M3 و Šābuhragān و…) زیرمجموعه همین فایل است — صفر توکن اضافه. هم‌پوشانی احتمالی با TITUS (متون مانوی MP) بررسی نشده و پیش از ادغام باید توسط بررسی‌کننده TITUS مشخص شود؛ تا آن زمان دوباره شمرده نشود.

### سطح کیفی: **A**

**دلیل:** متن با تصحیح علمی معتبر، شناسه نسخه مشخص برای هر سطر و منشأ قابل‌ردیابی (ویرایش‌های چاپی + فهرست Boyce) — این‌ها معیار S را تأمین می‌کند؛ اما سه کسر مهم آن را به A می‌رساند: (۱) قالب تخت PDF/HTML بدون TEI/XML و بدون حاشیه‌نویسی زبانی؛ (۲) مخلوط‌بودن MP با پارتی و سغدی در یک فایل و نیاز به جداسازی برچسبی؛ (۳) نبود بیانیه مجوز و به‌روز نبودن از ۲۰۱۴. حدود ۲۰٪ توکن‌های خام هم نشانگر جای خالی‌اند. سطح D نیست؛ ورود به زیرمجموعه مانوی با جداسازی زبانی و استعلام مجوز توصیه می‌شود.

---

## منبع ۲: Digital Turfan / DTA (Digitales Turfan-Archiv)

### شناسنامه

- **نام:** Digitales Turfan-Archiv (DTA) — Digital Turfan Archive
- **URL:** https://turfan.bbaw.de/dta/index.html
- **صفحه معرفی (DTA I):** https://turfan.bbaw.de/dta-i.html
- **نهاد:** BBAW (Turfanforschung) + Staatsbibliothek zu Berlin – Preußischer Kulturbesitz (متولی نگهداری، بر اساس قرارداد امانت ۱۹۹۶)؛ دیجیتالی‌سازی با حمایت **DFG** (۱۹۹۷–۲۰۰۵ برای بخش‌های ترکی/ایرانی/مغولی؛ سپس چینی/تبتی؛ ۲۰۰۸–۲۰۱۲ سُریانی/تخاری/سانسکریت).
- **وضعیت دسترسی (تأییدشده ۱ دسامبر ۲۰۲۶):** زنده، بدون لاگین. صفحه DTA I آخرین‌بار ۶ ژانویه ۲۰۲۲ تغییر کرده است.

### چه محتوایی دارد؟

- **آرشیو تصویر + فراداده حداقلی** از مجموعه تورفان برلین: حدود **۴۰٬۰۰۰ قطعه** نسخه خطی و چاپی از چهار هیئت باستان‌شناسی به آسیای مرکزی در آغاز قرن ۲۰، با **۶۹٬۸۹۰ دیجیتالی‌سازی** (ارقام از جدول رسمی صفحه DTA I؛ خود صفحه هشدار می‌دهد که عدد دقیق قطعه‌ها به‌علت روش نگهداری در صفحه‌های تجمیعی و قطعه‌های مفقودشده در جنگ، دشوار است).
- **جدول گروه‌های امضا (خلاصه از صفحه DTA I):**

| گروه امضا | زبان/محتوا | خط | قطعه (تقریبی) | دیجیتالی‌سازی |
|---|---|---|---|---|
| M | زبان‌های ایرانی میانه گوناگون، **عمدتاً MP و پارتی**؛ سغدی؛ ۱ باختری؛ ترکی باستان | مانوی؛ گاه سغدی | ≈ ۳٬۵۰۰ | ۳٬۶۰۶ |
| Ps | **فارسی میانه** (مزامیر پهلوی) | پهلوی | ۱۲ | ۲۲ |
| So / Ch-So | سغدی | سغدی/چینی | ≈ ۱٬۰۰۰ | ۱٬۴۸۶ |
| U | ترکی باستان | رونیک/مانوی/براهمی | ≈ ۶٬۰۰۰ | ۱۴٬۱۶۰ |
| Ch | چینی | چینی | ۴٬۳۰۶ | ۸٬۷۳۴ |
| SHT | سانسکریت/پراکریت | براهمی و… | ≈ ۱۴٬۰۰۰ | ۲۲٬۸۹۹ |
| THT | تخاری A/B | براهمی | ≈ ۶٬۸۰۰ | ۸٬۱۱۴ |
| و… (n، KS، TS، Mainz، bs، bi، h، np، MongHT، TibHT، SyrHT، Kha و…) | … | … | … | … |
| **جمع** | | | **≈ ۴۰٬۰۰۰** | **۶۹٬۸۹۰** |

- **رکورد واقعی بررسی‌شده:** فهرست گروه M (‏۵۴ صفحه، از M 0001 تا M 9598)، صفحه قطعه `dta_m0001.html` و تصویر `m0001_seite1.jpg` (‏JPEG ‏۱۳۶۱×۱۰۷۱، ۱۳۱ کیلوبایت، ۱۳۵۰ dpi — مطابق مستندات صفحه که نسخه وب را ۱۳۵۰ dpi می‌گوید؛ اصل TIFF ‏۲۰–۳۰ مگابایتی آنلاین نیست). هر قطعه یک بندانگشتی + لینک JPEG تمام‌اندازه + گاه لینک «Bemerkungen» (یادداشت) دارد.
- **صفحه Bemerkungen گروه M** (‏`dta_m_Bemerkungen.htm`) یادداشت‌های تک‌تک قطعه‌ها را می‌دهد (مثلاً M 0001 در Museum für Indische Kunst برلین است و با اسکن سیاه‌وسفید نمایش داده شده؛ M 0002/0003/0007/0009/0012 مفقود و فقط عکس دارند) و ترتیب قطعه‌ها را بر اساس فهرست **Boyce 1960** توضیح می‌دهد. **ولی هیچ برچسب زبانی برای هر قطعه ندارد** — تشخیص MP یا پارتی بودنِ هر قطعه از DTA ممکن نیست و نیازمند فهرست Boyce یا MIRTEXT است.

### شمارش تأییدشده

- **واژه MP تأییدشده: ۰.** DTA هیچ متن ماشین‌خوانی ندارد: نه نویسه‌گردانی، نه رونویسی، نه ترجمه، نه جست‌وجو بر اساس زبان یا محتوا. مرور فقط بر اساس امضاست.
- **سهم MP از گروه M قابل تعیین نیست.** گروه M «عمدتاً MP و پارتی» است ولی نسبت دقیق MP در DTA ثبت نشده؛ هر عددی در این باره حدس است و گزارش نمی‌شود. (راه غیرمستقیم: تقاطع MIRTEXT با DTA — متن‌های منتشرشده MIRTEXT همان قطعه‌های M هستند؛ ولی قطعه‌های منتشرنشده گروه M در MIRTEXT نیستند و متنشان فقط به‌صورت تصویر وجود دارد.)
- **گروه Ps (مزامیر پهلوی):** فقط ۱۲ قطعه MP به خط پهلوی. نمونه متن همراه با واژه‌نامه در `psaltermpsyrgrengversesglossarysept2012.pdf` (‏۳۸ صفحه، ۱۶٬۵۲۳ واژه کل فایل شامل متن سُریانی، یونانی، ترجمه انگلیسی King James و واژه‌نامه) موجود است — سهم MP آن جدا شمرده نشده و حجمش کوچک است؛ به‌عنوان مکملِ خط پهلوی ثبت شود، نه منبع مستقل بزرگ.

### دسترسی فنی و مجوز

- **فرمت:** JPEG تکی برای هر رویِ قطعه (+ بندانگشتی). **دانلود انبوه رسمی: ندارد.** **API: ندارد.** جست‌وجو: ندارد (فقط مرور فهرست امضا). URL تصویرها قابل پیش‌بینی و مستقیم‌اند (`dta/m/images/m0001_seite1.jpg`)، پس خزش فنیِ کل گروه M ممکن است، ولی مسیر رسمی نیست و باید با شرایط استفاده سنجیده شود.
- **شرایط استفاده (نقل از صفحه DTA I، بخش Nutzungsbedingungen und Copyright):** استفاده برای همه متخصصانِ علاقه‌مند به استفاده **علمی و غیرتجاری** آزاد است. در هر انتشار (ویرایش) یا بازتولید تصویریِ مواد دست‌نویس، کاربر باید **پیشاپیش کتباً به BBAW اطلاع دهد**. واگذاری میکروفیلم یا دیگر بازتولیدها به اشخاص دیگر **بدون موافقت BBAW مجاز نیست**. هر استفاده **تجاری نیازمند مجوز ویژه BBAW** است. استناد باید با امضای کامل و ذکر «Depositum der BBAW in der Staatsbibliothek zu Berlin» باشد.
- **مجوز آموزش مدل (AI training): نامشخص / داده نشده.** شرایط استفاده به آموزش مدل اشاره نمی‌کند؛ با توجه به ممنوعیت بازتولید بدون اطلاع و ممنوعیت واگذاری بدون موافقت، استفاده آموزشی بدون استعلام BBAW قابل فرض نیست. همچنین توجه: DTA فقط **تصویر** می‌دهد؛ متنِ حاصل از OCR کارِ استخراج‌کننده است، ولی خود تصویرها مشمول شرایط بالا هستند.
- **هم‌پوشانی:** همان نسخه‌های MIRTEXT در قالب تصویر (متن در MIRTEXT، تصویر در DTA)؛ DTA علاوه بر آن قطعه‌های منتشرنشده را هم دارد که متنشان هنوز در هیچ منبع متنی نیست — ارزش DTA دقیقاً همین‌جاست (پتانسیل OCR آینده + راستی‌آزمایی تصویری خوانش‌های MIRTEXT)، نه حجم توکن فعلی.

### سطح کیفی: **C** (به‌عنوان منبع متنی برای دیتاست)

**دلیل:** برای شمارش توکن، DTA در عمل **داده متنی ندارد**؛ هر توکنِ آینده نیازمند OCR خط مانوی/پهلوی + تطبیق دستی با فهرست Boyce و MIRTEXT + بازبینی خطای OCR است — دقیقاً تعریف سطح C در بند ۶ سند مأموریت. به‌عنوان **آرشیو تصویر نسخه‌ها**، اعتبار و اصالتش در سطح S است (دیجیتالی‌سازی DFG با ۲۷۰۰ dpi از اصل‌ها، متولی Staatsbibliothek) — ولی این رتبه مربوط به تصویر است، نه متن؛ پس در جدول موجودی، سطح C ثبت می‌شود با همین توضیح. ورود مستقیم به دیتاست متنی: **خیر**؛ استفاده به‌عنوان منبع تصویر برای OCR آینده و راستی‌آزمایی: **بله**.

---

## منابع مکملِ مرتبط (در همین دو منبع یافت شد — بدون شمارش اضافه)

| مورد | URL | توضیح | توکن اضافه |
|---|---|---|---|
| نمونه متن MP با ترجمه آلمانی (M3، Šābuhragān، M172، M389، M556) | https://turfan.bbaw.de/bilder/texte/textempdeutsch.pdf | ‏۲۳ صفحه، ۱۳٬۴۹۹ واژه کل فایل (آلمانی + نویسه‌گردانی مخلوط)؛ زیرمجموعه MIRTEXT | ۰ |
| نمونه متن پارتی با ترجمه آلمانی | https://turfan.bbaw.de/bilder/texte/textepadeutsch.pdf | ‏۷ صفحه؛ پارتی، نه MP | ۰ |
| مزامیر پهلوی با واژه‌نامه (نسخه مدرسه تابستانی ۲۰۱۲) | https://turfan.bbaw.de/bilder/texte/psaltermpsyrgrengversesglossarysept2012.pdf | ‏۳۸ صفحه، ۱۶٬۵۲۳ واژه کل فایل (MP + سُریانی + یونانی + انگلیسی + واژه‌نامه)؛ مربوط به گروه Ps | ۰ (جدا شمرده نشده) |
| نمونه مزامیر پهلوی 5v | https://turfan.bbaw.de/bilder/texte/psalterbeispiel5v.pdf | ‏۲ صفحه | ۰ |
| فهرست معکوس واژگان فرهنگ لغت (Word، ژانویه ۲۰۰۶) | https://turfan.bbaw.de/bilder/texte/wmirreverseindexjan2006.doc | فهرست معکوس فرهنگ لغت، نه متن پیوسته | ۰ |
| IDP Berlin (پرتال آلمانی پروژه بین‌المللی دون‌هوانگ) | http://idp.bbaw.de/idp.a4d | زنده (HTTP 200)؛ پایگاه‌داده جست‌وجوی نسخ جاده ابریشم شامل مجموعه آلمانی؛ انتقال تدریجی دیجیتالی‌سازی‌های DTA به IDP در صفحه DTA I وعده داده شده، ولی محتوای MP آن در این بررسی جداگانه راستی‌آزمایی **نشد** | ۰ (تأییدنشده) |
| صفحه «متون ایرانی در مجموعه تورفان» | https://turfan.bbaw.de/texte/iranische-texte-in-der-turfansammlung.html | نقطه ورود به همه موارد بالا + MIRTEXT؛ می‌گوید برخی متون ایرانی «به‌همراه ترجمه و پیوند به DTA» و با کدگذاری یونیکد ارائه شده‌اند | — |

---

## جدول موجودی (source_inventory.csv — دو ردیف)

> ستون‌ها دقیقاً مطابق بند ۹ سند مأموریت. مقادیر «تخمین» صراحتاً علامت‌گذاری شده‌اند.

### ردیف ۱ — MIRTEXT

| ستون | مقدار |
|---|---|
| source_id | mirtext |
| source_name | MIRTEXT — Manichaean Middle Persian and Parthian Texts (Database of Middle Persian and Parthian Manichaean Texts) |
| source_url | https://turfan.bbaw.de/texte/mirtext.html |
| institution | Berlin-Brandenburgische Akademie der Wissenschaften (BBAW), Akademienvorhaben Turfanforschung |
| language | Middle Persian (Manichaean); also Parthian and Sogdian in the same file (separated by tags) |
| language_variant | Manichaean Middle Persian — separate subcorpus, NOT Zoroastrian/Book Pahlavi |
| historical_period | Sasanian origins (3rd c.) to Central Asian Manichaean community; manuscripts 9th–10th c. copies |
| composition_period | 3rd–7th c. (originals); Šābuhragān 3rd c. |
| manuscript_or_document_date | 9th–10th c. (Turfan copies); some St. Petersburg (Salemann) and Otani fragments |
| script | Manichaean script, presented as Latin transliteration with diacritics (no original-script text in the file) |
| genre | Manichaean religious literature: hymns, psalms, sermons, cosmological and parable texts, letters, Šābuhragān, magical and omen texts |
| number_of_works | ≈ 667 MP text entries (siglum headers) + 35 fragment-level MP headers; ≈ 1,900 entries all languages |
| number_of_documents | ≈ 2,538 distinct M-shelfmark strings (rough, incl. references); published M-group texts + Salemann + Otani + scattered fragments |
| estimated_words | ≈ 37,000 MP (raw whitespace tokens, incl. lacuna markers) |
| verified_words | 29,720 MP (mean of two independent parses: PDF 29,756 / HTML 29,689) |
| verified_tokens | ≈ 36,000–45,000 (تخمین؛ 29,720 words × 1.2–1.5; no base tokenizer chosen yet) |
| token_count_method | Whitespace word count on extracted column-3 text after removing {...} annotations, ° and * markers, and tokens containing no letters (lacuna placeholders); two independent parses (PDF via pdftotext; HTML via tag-strip) agree within 0.2% for MP |
| translation_available | No (in the MIRTEXT file; translations exist only in printed editions, e.g. Berliner Turfantexte) |
| transliteration_available | Yes — the entire file IS Latin transliteration (diplomatic edition) |
| transcription_available | Partial — some transcription notes; file is primarily transliteration |
| annotation_available | Limited — manuscript reference per line, occasional {...} comments; no morphological annotation |
| download_format | PDF (mirtext-2.pdf, 1,303 pp., 2.0 MB) and single HTML file (wmirtext.html, ~2.0 MB) |
| bulk_download | Yes — whole corpus in a single file; no structured bulk/API |
| api_available | No |
| license | Not stated (no licence statement on page, PDF or HTML) |
| ai_training_permission | Unknown (not stated; BBAW permission presumably required for redistribution — contact required) |
| quality_tier | A |
| access_status | Open web access, no login (verified 2026-12-01, HTTP 200) |
| verification_status | Verified live — files downloaded and counted (PDF + HTML cross-check) |
| overlap_status | 100% overlap with printed Dictionary of Manichaean Texts III/1 (same textual basis, not a separate source); manuscript-level overlap with DTA group M (same fragments as images); sample PDF textempdeutsch.pdf is a subset (0 additional tokens); possible overlap with TITUS Manichaean texts — unverified, must be checked before merging |
| limitations | MP/Parthian/Sogdian mixed in one file (tag-based separation required); ~20% of raw tokens are lacuna/reconstruction markers; fragmentary; no translation; no TEI/XML; no explicit licence; content frozen since 2014 (PDF) / page 2022; promised text+catalogue+image database never delivered |
| evidence_url | https://turfan.bbaw.de/bilder/mirtext-2.pdf ; https://turfan.bbaw.de/dta/mirtext/wmirtext.html |

### ردیف ۲ — Digital Turfan / DTA

| ستون | مقدار |
|---|---|
| source_id | digital-turfan-dta |
| source_name | Digitales Turfan-Archiv (DTA) — Digital Turfan Archive |
| source_url | https://turfan.bbaw.de/dta/index.html |
| institution | BBAW Turfanforschung; Staatsbibliothek zu Berlin – Preußischer Kulturbesitz (depositum); digitisation funded by DFG |
| language | Multiple: Middle Persian, Parthian, Sogdian, Old Turkish, Chinese, Tibetan, Tocharian, Sanskrit, Syriac, Mongolian, etc. — MP is a minority |
| language_variant | Manichaean Middle Persian (group M) + Pahlavi-script Middle Persian (group Ps, Pahlavi Psalter) |
| historical_period | Turfan manuscripts, mostly 8th–10th c. (collection spans 3rd–13th c. across languages) |
| composition_period | Varies by fragment; not recorded per fragment in DTA |
| manuscript_or_document_date | Mostly 8th–10th c. (Turfan); not individually dated in DTA |
| script | Manichaean, Pahlavi, Brāhmī, Sogdian, Uyghur, Chinese, Tibetan, etc. |
| genre | Manuscript images (all genres; content not classified in DTA) |
| number_of_works | n/a (images, not works) |
| number_of_documents | ca. 40,000 fragments total / 69,890 digitisations (site table); group M ca. 3,500 fragments / 3,606 digitisations; group Ps 12 fragments / 22 digitisations |
| estimated_words | 0 (no text) |
| verified_words | 0 (images only; no machine-readable text) |
| verified_tokens | 0 |
| token_count_method | n/a — no text to count; MP share of group M not determinable from DTA (no per-fragment language metadata) |
| translation_available | No |
| transliteration_available | No (in DTA; transliterations exist in MIRTEXT/printed editions for the published subset) |
| transcription_available | No |
| annotation_available | Minimal — signature, recto/verso, brief per-fragment remarks (Bemerkungen) for some M fragments; no language/content tags |
| download_format | JPEG per fragment side (~1350 dpi web version, ~100–500 KB) + thumbnails |
| bulk_download | No (no zip/API; individual file URLs; crawlable in principle but no official bulk route) |
| api_available | No |
| license | No open licence; non-commercial scholarly use only; prior written notice to BBAW required for any publication/reproduction; no passing on reproductions without BBAW consent; commercial use needs special BBAW permission |
| ai_training_permission | Unknown / not granted (not addressed in terms; BBAW permission required) |
| quality_tier | C (as a text source for the dataset; S-tier as a manuscript-image provenance archive — see reason in text) |
| access_status | Open web access, no login (verified 2026-12-01, HTTP 200) |
| verification_status | Verified live — index, group-M index (54 pp.), fragment page dta_m0001.html, and JPEG m0001_seite1.jpg (1361×1071, 131 KB) downloaded and confirmed |
| overlap_status | Same manuscripts as MIRTEXT (images vs text); DTA additionally holds unpublished fragments whose text exists nowhere else as machine-readable text |
| limitations | No text, no per-fragment language metadata, browse-by-signature only, no search, no bulk download, lossy JPEG only online (TIFF masters not online), licence restricts redistribution/commercial use, AI training not addressed |
| evidence_url | https://turfan.bbaw.de/dta/m/dta_m_index.htm ; https://turfan.bbaw.de/dta/m/images/m0001_seite1.jpg ; https://turfan.bbaw.de/dta-i.html |

---

## جمع‌بندی برای هدف یک میلیون توکن

- **متن اصلی MP به خط اصلی (مانوی/پهلوی): ۰ توکن تأییدشده.** نه MIRTEXT خط اصلی دارد و نه DTA متن دارد.
- **نویسه‌گردانی MP (زیرمجموعه مانوی): ≈ ۲۹٬۷۲۰ واژه تأییدشده ≈ ۳۶٬۰۰۰–۴۵٬۰۰۰ توکن (تخمین)** — حدود **۴٪** از هدف یک میلیون توکن.
- **پارتی و سغدیِ داخل MIRTEXT** (به‌ترتیب ≈ ۳۶–۴۱ هزار و ≈ ۳–۴ هزار واژه) **به MP اضافه نمی‌شوند**؛ پارتی باید جداگانه نگهداری شود.
- **DTA به حجم توکن امروز صفر اضافه می‌کند**؛ ارزشش برای آینده است: (الف) راستی‌آزمایی تصویری خوانش‌های MIRTEXT، (ب) OCR آینده قطعه‌های منتشرنشده گروه M (با مجوز BBAW و بازبینی انسانی).
- **کسری تا هدف از محل این دو منبع: ≈ ۹۵۵٬۰۰۰+ توکن** — یعنی این دو منبع به‌تنهایی فاصله زیادی تا یک میلیون دارند و بار اصلی باید بر دوش MPCD، OpenAMPD، TITUS و منابع زرتشتی باشد.

## بلوکرهای اصلی

1. **مجوز نامشخص (هر دو منبع):** نه MIRTEXT بیانیه مجوز دارد و نه DTA آموزش مدل را مجاز دانسته است. پیش از ورود به دیتاست، استعلام کتبی از BBAW/Turfanforschung لازم است (تماس: yakup@bbaw.de؛ گردآورنده MIRTEXT: durkin-meisterernst@bbaw.de).
2. **جداسازی زبانی اجباری:** MIRTEXT یک فایل مخلوط است؛ بدون پارس برچسب `{MP.}` / `{Parth.}` / `{Sogd.}`، پارتی و سغدی قاطی MP می‌شوند. اسکریپت جداسازی باید پیش از مصرف نوشته و روی نمونه راستی‌آزمایی شود.
3. **بدون ترجمه در فایل:** MIRTEXT ترجمه ندارد؛ جفت موازی MP–آلمانی/انگلیسی فقط در ویرایش‌های چاپی (Berliner Turfantexte) است و جداگانه باید بررسی شود.
4. **DTA متن ندارد:** هیچ میان‌بری برای تبدیل DTA به توکن نیست؛ OCR خط مانوی پروژه‌ای جداگانه با بازبینی انسانی است، نه «دانلود و مصرف».
5. **محتوای منجمد:** MIRTEXT از ۲۰۱۴ به‌روز نشده و پایگاه‌داده وعده‌داده‌شده (متن + فهرست + تصویر) تحویل نشده است؛ نسخه‌های تازه‌ترِ برخی متن‌ها (مثلاً BTT 31، ‏۲۰۱۴ و BTT 40) در این فایل نیستند و جداگانه باید بررسی شوند.

## توصیه

- **MIRTEXT را وارد زیرمجموعه مانوی کن** (سطح A) — پس از: (الف) جداسازی برچسبی MP، (ب) استعلام مجوز از BBAW، (ج) ثبت روش شمارش توکن بالا در token_budget.csv. سهمش ≈ ۳۶–۴۵ هزار توکن تخمینی است.
- **DTA را به‌عنوان منبع تصویر/راستی‌آزمایی ثبت کن** (سطح C برای متن) — نه به‌عنوان منبع توکن. در roadmap در ردیف «نیازمند OCR و مکاتبه برای مجوز» بگذار.
- **دوباره نشمار:** Dictionary III/1 چاپی، فایل نمونه textempdeutsch.pdf و DTA-M همان محتوای MIRTEXT هستند؛ فقط یک‌بار حساب شوند.
- **هم‌پوشانی با TITUS** را پیش از ادغام مشخص کن (بررسی‌کننده TITUS).

---

## پیوندهای اصلی (برای هر ادعای کلیدی)

- صفحه MIRTEXT: https://turfan.bbaw.de/texte/mirtext.html
- فایل PDF متن کامل: https://turfan.bbaw.de/bilder/mirtext-2.pdf
- نسخه HTML پایگاه‌داده: https://turfan.bbaw.de/dta/mirtext/wmirtext.html
- صفحه اصلی Turfanforschung (BBAW): https://turfan.bbaw.de/
- صفحه DTA I (معرفی + جدول گروه‌ها + شرایط استفاده): https://turfan.bbaw.de/dta-i.html
- فهرست DTA: https://turfan.bbaw.de/dta/index.html
- فهرست گروه M: https://turfan.bbaw.de/dta/m/dta_m_index.htm
- نمونه رکورد قطعه: https://turfan.bbaw.de/dta/m/dta_m0001.html
- نمونه تصویر واقعی: https://turfan.bbaw.de/dta/m/images/m0001_seite1.jpg
- یادداشت‌های گروه M: https://turfan.bbaw.de/dta/m/dta_m_Bemerkungen.htm
- صفحه متون ایرانی (نمونه‌ها + فهرست معکوس): https://turfan.bbaw.de/texte/iranische-texte-in-der-turfansammlung.html
- نمونه MP با ترجمه آلمانی: https://turfan.bbaw.de/bilder/texte/textempdeutsch.pdf
- مزامیر پهلوی با واژه‌نامه: https://turfan.bbaw.de/bilder/texte/psaltermpsyrgrengversesglossarysept2012.pdf
- IDP Berlin: http://idp.bbaw.de/idp.a4d
- فرهنگ لغت چاپی (Brepols، مبنای MIRTEXT) — لینک از صفحه MIRTEXT: http://www.brepols.net/Pages/ShowProduct.aspx?prod_id=IS-9782503517766-1
