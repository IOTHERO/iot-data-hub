# آزمون‌های فیزیکی معوق

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | مالک محصول |
| برچسب دسترسی | ADMIN |
| وضعیت شواهد | PROCEDURE DOCUMENTED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

این سند از `docs/release/FINAL_DEFERRED_EXECUTION_REGISTER.md` و `PHASE_16_DEFERRED_EXECUTION_REGISTER.md` اقتباس شده است.

## خلاصه

بستن نرم‌افزار **آماده اجرا** است؛ ردیف‌های EXEC برای پذیرش نهایی محصول **باز** می‌مانند تا اپراتور مجاز شواهد ضمیمه کند.

## جدول EXEC (خلاصه)

| ID | موضوع | مرحله |

|----|--------|--------|

| EXEC-01–06 | HIL هاب/OTA/شبکه/RS‑485 | فیزیکی |

| EXEC-07–11 | Android/FCM/APK امضاشده | عملیاتی |

| EXEC-12–15 | pentest، SAT تولید، DR، deploy | امنیت/عملیات |

| EXEC-16–18 | بار ۱۰۰۰ دستگاه، iOS، eFuse | اختیاری |

هر ردیف نیاز به **مجوز صریح اپراتور** دارد. بدون evidence path کامل نشود.

جزئیات PROCEDURE هر EXEC در `docs/release/PHASE_16_DEFERRED_EXECUTION_REGISTER.md`.

## دسته‌بندی ریسک (از ثبت نهایی)

| دسته | EXEC | ریسک در صورت عدم اجرا |
|------|------|------------------------|
| Firmware HIL / OTA | 01–06 | رفتار cmd/OTA ناشناخته روی ناوگان واقعی |
| Android / FCM | 07–11 | عدم اثبات push و امضای release |
| امنیت / عملیات | 12–15 | بدون pentest مستقل یا SAT کنترل تولید |
| اختیاری / محصول | 16–18 | ظرفیت، iOS، eFuse ساخت |

**تفکیت مهم:** تکمیل فاز ۱۶ نرم‌افزار **آمادگی پیاده‌سازی** است؛ بستن EXEC برای **پذیرش نهایی محصول** (معیارهای فاز ۱۵) جداگانه و با مجوز مالک محصول انجام می‌شود.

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

## ارجاعات

- `docs/release/PHASE_16_DEFERRED_EXECUTION_REGISTER.md`
- `README_FA.md`
