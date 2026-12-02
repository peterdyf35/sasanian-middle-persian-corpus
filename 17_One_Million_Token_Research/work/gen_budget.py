# -*- coding: utf-8 -*-
"""Generate token_budget.csv (10 Persian columns per mission doc section 9)."""
import csv, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'token_budget.csv')
COLS = ["دسته داده","منبع","تعداد آثار","تعداد واژه معتبر","تعداد توکن معتبر",
        "کیفیت","وضعیت دسترسی","وضعیت مجوز","میزان هم‌پوشانی","حجم قابل‌استفاده نهایی"]
rows = [
["فارسی میانهٔ زرتشتی (متن اصلی)","TITUS",17,259148,349850,"S","قابل‌دانلود (HTML)","TITUS — استفادهٔ علمی، تجاری ممنوع","snstr یک بار شمرده شد؛ آثار با MPCD مشترک‌اند (ویراست متفاوت)",349850],
["زند پهلوی (ترجمهٔ فارسی میانه از اوستا)","TITUS",6,98412,132856,"A","قابل‌دانلود (HTML)","TITUS — استفادهٔ علمی، تجاری ممنوع","واژگان اوستایی درون‌خطی (انکر iija) از شمارش حذف شد",132856],
["زبور فارسی میانه (ترجمهٔ مزامیر)","TITUS",1,2173,2934,"B","قابل‌دانلود (HTML)","TITUS — استفادهٔ علمی، تجاری ممنوع","—",2934],
["فارسی میانهٔ مانوی (جدا‌شدهٔ زبانی)","MIRTEXT",667,29720,40122,"A","قابل‌دانلود (PDF + HTML)","بدون بیانیه؛ تماس با BBAW لازم است","عمدتاً زیرمجموعهٔ TITUS مانوی؛ فقط یک بار شمرده شد",40122],
["فارسی میانهٔ مانوی مخلوط (تفکیک‌نشده)","TITUS mirma + manre",2,0,0,"A","قابل‌دانلود (HTML)","TITUS — استفادهٔ علمی، تجاری ممنوع","هم‌پوشانی کامل با MIRTEXT؛ سهم MP تخمین ~۳۳٬۴۰۰ واژه (~۴۵٬۱۰۰ توکن) که ۲۹٬۷۲۰ آن همان MIRTEXT است","~5000 (فقط افزودهٔ فراتر از MIRTEXT — تخمین)"],
["اسناد فارسی میانه (پساساسانی، سده ۷–۸ میلادی)","OpenAMPD",152,7713,10413,"A","قابل‌دانلود (TEI XML + API)","CC BY-NC-SA 4.0","—",10413],
["کتیبه‌های ساسانی","Sasanika",28,1221,1648,"A","قابل‌دانلود (HTML)","© UC Regents؛ اعلام‌نشده","متن ŠKZ اینجاست ولی فقط جزئی است (۱۹۸ واژه) — نسخهٔ کامل در SKZ؛ ۱۹۸ واژه در حجم نهایی کسر شد",1381],
["نویسه‌گردانی Dinkard IX (جلد ۱۷ سنجانا، OCR نویزی)","archive.org",1,10000,13500,"B","قابل‌دانلود (djvu.txt/xml)","مالکیت عمومی (۱۸۷۴–۱۹۲۲)","Dinkard IX در TITUS نیست؛ جلدهای کتاب‌های ۴–۷ با TITUS تکراری‌اند",13500],
["MPCD (رقم ادعاشده، غیرقابل‌دسترس)","mpcorpus.org",54,0,0,"S","مسدود (دیوار ضدبات 418/403)","نامشخص","همان آثار هستهٔ زرتشتی TITUS — افزوده نیست",0],
["تری‌بانک UD_Middle_Persian-MPCD","LINDAT / GitHub",47,0,0,"B","مخزن فقط سند است؛ باندل LINDAT تأیید نشده","CC BY-SA 4.0","۱۰۰٪ زیرمجموعهٔ متون MPCD — هرگز با MPCD جمع نشود",0],
["Pārsīg Database","parsigdatabase.com","",0,0,"B","فقط رابط وب؛ خروجی تأیید نشده","نامشخص","هم‌پوشانی با TITUS/MPCD/MIRTEXT",0],
["Invisible East Digital Corpus (IEDC)","Zenodo 20490171",158,0,0,"C","قابل‌دانلود (JSON فراداده، ۵٫۶MB)","CC BY 4.0","هم‌پوشانی بررسی نشده — UNVERIFIED",0],
["کتیبهٔ شاپور اول (ŠKZ)","GitHub (farnoosh-shamsian/SKZ)",1,1637,2210,"A","قابل‌دانلود (CSV)","CC BY-SA 4.0","همان کتیبه در Sasanika فقط ۱۹۸ واژهٔ جزئی دارد — SKZ نسخهٔ کامل است؛ پارتی/یونانی موازی جدا شدند",2210],
["ترجمه‌های انگلیسی (وست SBE + avesta.org) — لایهٔ موازی","archive.org / avesta.org","5+",0,0,"C","قابل‌دانلود","مالکیت عمومی / CC BY 4.0","فقط لایهٔ موازی انگلیسی؛ هرگز به‌حساب MP نیاید",0],
["منابع فقط‌تصویری (آزَرگُشنَسب، نیبرگ، Jamasp-Asa، بندهشن فاکسیمیله)","archive.org / azargoshnasp.net","",0,0,"C","قابل‌دانلود (تصویر)","نامشخص / محدود (© Brill 1975 و…)","تکراریِ TITUS/MPCD/MIRTEXT",0],
["واژه‌نامه‌ها و منابع دستوری (مکنزی، نیبرگ II، Pahlavazh، Wiktionary)","—","",0,0,"B/C","قابل‌دانلود","محدود / نامشخص","واژگانی، نه متن پیوسته — مکمل، نه هسته",0],
["حذف‌شده‌ها — سطح D (هرگز وارد هسته نشود)","CII / PahGen / Hugging Face / Zenodo / serms","",0,0,"D","—","—","—",0],
]
with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(COLS)
    w.writerows(rows)
print('wrote', OUT, 'rows:', len(rows))
CORE = [0,1,2,3,5,6,7,12]
print('verified words (core, gross):', sum(rows[i][3] for i in CORE))
print('verified tokens (core, gross):', sum(rows[i][4] for i in CORE))
print('NET usable tokens (final column, core rows):', sum(rows[i][9] for i in CORE))
print('NET usable words:', sum(rows[i][3] for i in CORE) - 198)
