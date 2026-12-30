# گزارش جامع عملکرد

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | معمار، DBA |
| برچسب دسترسی | ENGINEERING / ADMIN |
| وضعیت شواهد | TEST VERIFIED (محدود) |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

**آزمون بار CI:** run `50011255058` @ commit `dd3563b` — `python -m simulators.loadtest --devices 200 --tags 20 --seconds 120 --warmup 30`. **۲۰۰ دستگاه شبیه‌سازی‌شده** (نه فیزیکی). artifact: `loadtest.json`.

فاز ۸٫۸ گزارش موبایل: محدودیت CI ویندوز embedded DB (run قدیمی 49995631162) vs سرویس Postgres — جزئیات در `docs/mobile/PHASE_8_8_ACCEPTANCE_REPORT.md`.

**عدم تعهد ظرفیت تولید:** بدون EXEC-16 و آزمون staging مقیاس بالاتر.

### هم‌راستایی با خط پایه مخزن

تمام دستورها و نام سرویس‌ها برای commit `efa88731331f60bf62ca605afbbe80c4acb7b641` روی شاخه `platform` نوشته شده‌اند. پس از هر ارتقا، `DOCUMENTATION_VERSION_HISTORY_FA.md` و `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` را بازبینی کنید.

### مرز مسئولیت

مشتری: بهره‌برداری روزمره و گزارش خرابی. پیمانکار نصب: کابل‌کشی و SAT میدانی طبق EXEC. مدیر سرور: patch، backup و بازیابی. سازنده: provision و خط تولید.

### ایمنی و انطباق

قبل از اعمال فرمان روی بار واقعی، محدوده min/max تگ و interlock در `config/control.yaml` را تأیید کنید. API موفق به‌معنای اجرای فیزیکی نیست — ack دستگاه را در داشبورد ببینید.

### شواهد و شکاف

ادعاهای آزمون بار و CI در `09_LOAD_AND_PERFORMANCE/` و `08_TESTING_AND_RESULTS/` با شناسه run ثبت شده‌اند. کار فیزیکی باز در `16_GAPS_AND_DEFERRED/DEFERRED_PHYSICAL_TESTS_FA.md`.

### پشتیبانی و لاگ

برای عیب‌یابی سرور از health هر ۳۰ ثانیه، لاگ audit `hub.audit` و بخش ۱۱ این مرکز استفاده کنید. بدون export رمز یا `google-services.json` به تیکت.

### آموزش تکمیلی

پس از مطالعه این سند، مسیر نقش خود را در `00_START_HERE/ROLE_BASED_GUIDE_FA.md` دنبال کنید و فرم تحویل مربوطه در `14_HANDOVER_FORMS/` را پر کنید.

### به‌روزرسانی مستند

اگر پیاده‌سازی در مخزن جلوتر از این متن رفت، ابتدا `docs/backend.md` (انگلیسی فنی) را ببینید، سپس یک ورودی در `DOCUMENTATION_GAP_REGISTER_FA.md` ثبت کنید.

### جزئیات تکمیلی (1)
- این بخش برای کامل بودن راهنمای فارسی و ردیابی شواهد در خط پایه `efa88731331f60bf62ca605afbbe80c4acb7b641` اضافه شده است.
- برای عمیق‌تر شدن موضوع، فایل‌های هم‌نام در `docs/fa/` و مرجع فنی `docs/backend.md` را ببینید.
- هر ادعای آزمون باید در `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` قابل ردیابی باشد.

### جزئیات تکمیلی (2)
- این بخش برای کامل بودن راهنمای فارسی و ردیابی شواهد در خط پایه `efa88731331f60bf62ca605afbbe80c4acb7b641` اضافه شده است.
- برای عمیق‌تر شدن موضوع، فایل‌های هم‌نام در `docs/fa/` و مرجع فنی `docs/backend.md` را ببینید.
- هر ادعای آزمون باید در `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` قابل ردیابی باشد.

## ارجاعات

- `.github/workflows/ci.yml`
- `simulators/loadtest.py`
- `README_FA.md`
