# ثبت آزمون فیزیکی معوق

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | مالک محصول، QA |
| برچسب دسترسی | ADMIN / ENGINEERING |
| وضعیت شواهد | PROCEDURE DOCUMENTED — اجرا معوق |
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

## جدول تفصیلی EXEC (فریم‌ور و فیلد — EXEC-01 تا EXEC-06)

| Exec ID | فعالیت | پیش‌نیاز | نتیجه مورد انتظار | شواهد |
|---------|--------|----------|-------------------|--------|
| EXEC-01 | فلش هاب + فرمان درحال reboot | ESP32، USB، بروکر bench | ack پس از پنجره reboot | لاگ سریال + MQTT |
| EXEC-02 | OTA تصویر معتبر | هاب bench، HTTPS artifact | بوت partition جدید تأییدشده | نسخه + boot log |
| EXEC-03 | OTA تصویر نامعتبر / rollback | تصویر تست مجاز | بوت partition قبلی | شمارنده boot |
| EXEC-04 | قطع/وصل Ethernet W5500 | کابل LAN | بازیابی `netMode` | لاگ شبکه |
| EXEC-05 | GSM زنده با SIM | SIM800L/MC، APN | اتصال MQTT | لاگ AT |
| EXEC-06 | زمان‌بندی RS-485 میدان | Relay8 روی باس | ack در SLA | trace scope/Modbus |

## سیاست تغییر

ردیف جدید نیاز به شناسه EXEC، مالک و پیوند در `FINAL_REMAINING_WORK_REGISTER.md` دارد. تکمیل بدون مسیر شواهد (گزارش، لاگ، artifact CI) مجاز نیست.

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

## ارجاعات

- `.github/workflows/ci.yml`
- `simulators/loadtest.py`
- `README_FA.md`
