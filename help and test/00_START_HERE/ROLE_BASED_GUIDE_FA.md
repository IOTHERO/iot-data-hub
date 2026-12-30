# راهنمای مبتنی بر نقش

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | مدیران پروژه و نقش‌های عملیاتی |
| برچسب دسترسی | ADMIN / INSTALLER / CUSTOMER |
| وضعیت شواهد | PROCEDURE DOCUMENTED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

## مدیر سرور (ADMIN)

نصب OS و DB → MQTT → `hub-api` → TLS و فایروال → پشتیبان. مراجع: بخش ۰۲ و ۱۰.

## نصاب (INSTALLER)

بازدید سایت → کابل‌کشی RS‑485 → هاب و ماژول → provision → ثبت claim → SAT نرم‌افزاری. آزمون فیزیکی EXEC-01–06.

## مهندس بهره‌برداری (ENGINEERING)

فرانت `frontend/`، آلارم کارخانه، YAML دستگاه، RBAC. بخش ۰۶ و ۰۷.

## مشتری (CUSTOMER)

وب `/app/` یا Flutter؛ داشبورد، آلارم تله‌متری، فرمان مجاز. بخش ۰۶ و ۱۳.

## Maker

پنل ساخت، batch، `hub-provision`. راهنمای `MAKER_MANUFACTURER_PRODUCT_GUIDE_FA.md`.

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

## ارجاعات

- `README_FA.md`
- `00_START_HERE/ROLE_BASED_GUIDE_FA.md`
