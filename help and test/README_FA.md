# مرکز راهنما و آزمون IOT HERO

**نسخه مستند:** 1.0.0  
**خط پایه نرم‌افزار:** `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`)  
**وضعیت پیاده‌سازی نرم‌افزار:** آماده برای اجرا — پذیرش فیزیکی و عملیاتی به‌صورت جداگانه برنامه‌ریزی می‌شود.

این پوشه **مرجع مرکزی فارسی** برای نصب، برنامه‌ریزی، پیکربندی، اتصال، آزمون، عیب‌یابی، آموزش و تحویل محصول IOT HERO است.

## از کجا شروع کنم؟

| نقش | مسیر |
|-----|------|
| همه کاربران | [فهرست اصلی](DOCUMENTATION_MASTER_INDEX_FA.md) |
| تازه‌وارد | [شروع از اینجا](00_START_HERE/START_HERE_FA.md) |
| مدیر سرور | [نصب سرور](02_SERVER_INSTALLATION/SERVER_REQUIREMENTS_FA.md) |
| نصاب سخت‌افزار | [محصولات سخت‌افزاری](03_HARDWARE_PRODUCTS/HARDWARE_PRODUCT_INDEX_FA.md) |
| برنامه‌نویس فریم‌ور | [راهنمای ساخت فریم‌ور](04_FIRMWARE_PROGRAMMING/BUILD_GUIDE_FA.md) |
| مهندس شبکه | [شبکه و پروتکل‌ها](05_NETWORK_AND_PROTOCOLS/NETWORK_ARCHITECTURE_FA.md) |
| مدیر مشتری | [راهنمای وب مشتری](06_APPLICATIONS/CUSTOMER_WEB_USER_GUIDE_FA.md) |
| کاربر نهایی موبایل | [راهنمای Flutter/Android](06_APPLICATIONS/FLUTTER_ANDROID_USER_GUIDE_FA.md) |
| مهندس بهره‌برداری | [رابط مهندسی](06_APPLICATIONS/ENGINEER_OPERATIONS_USER_GUIDE_FA.md) |
| سازنده / Maker | [راهنمای Maker](06_APPLICATIONS/MAKER_MANUFACTURER_PRODUCT_GUIDE_FA.md) |
| آزمون و پذیرش | [شاخص آزمون](08_TESTING_AND_RESULTS/TESTING_MASTER_INDEX_FA.md) |
| شکاف‌ها و کارهای معوق | [ثبت شکاف مستندات](DOCUMENTATION_GAP_REGISTER_FA.md) |
| گزارش تکمیل این مرکز | [HELP_CENTER_COMPLETION_REPORT_FA.md](HELP_CENTER_COMPLETION_REPORT_FA.md) |

## اجزای اکوسیستم (خلاصه)

- **سرور:** `hub-api`، پایگاه PostgreSQL (+ Timescale اختیاری)، کارگزار MQTT (مثلاً EMQX در `deploy/`)
- **مشتری:** وب `/app/`، موبایل `mobile/` (Flutter)
- **مهندسی:** `frontend/` در ریشه مخزن
- **سازنده:** `maker/`
- **فیلد:** هاب TiTi (`firmware/esp32-hub/`)، ماژول ۸ خروجی رله، ماژول ۸ ورودی دیجیتال

## قوانین سازگاری (الزام)

- TiTi: موضوعات `d/<id>/telemetry|cmd|ack|…`
- Hero: `v1/device/{deviceId}/attributes` و RPC روی MQTT (در صورت فعال‌سازی)؛ خواندن `getValues` فقط از RPC HTTP به کش سرور
- یک رجیستری دستگاه — بدون رجیستری دوم
- آلارم محیط کارخانه (مهندسی) جدا از آلارم تله‌متری پلتفرم (مشتری)

## مستندات تکمیلی در مخزن (انگلیسی فنی)

| مسیر | محتوا |
|------|--------|
| `docs/backend.md` | مرجع فنی بک‌اند |
| `docs/fa/` | راهنماهای فارسی عملیاتی قبلی (نصب، بهره‌بردار، مدیر) |
| `docs/hardware/` | مرجع سخت‌افزار ماژول‌های تأییدشده |
| `docs/release/` | گزارش‌های پذیرش فاز ۰–۱۶ و بستن مخزن |

## هشدار

- رمزها، کلیدها و `google-services.json` را در این پوشه قرار ندهید.
- عدد ظرفیت دستگاه یا «آماده تولید» فقط با شواهد آزمون بار معتبر است — بخش [بار و عملکرد](09_LOAD_AND_PERFORMANCE/PERFORMANCE_MASTER_REPORT_FA.md).

---
*پیشینه نسخه:* [DOCUMENTATION_VERSION_HISTORY_FA.md](DOCUMENTATION_VERSION_HISTORY_FA.md)