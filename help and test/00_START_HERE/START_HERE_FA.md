# شروع از اینجا — IOT HERO

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | همه نقش‌ها |
| برچسب دسترسی | CUSTOMER / INSTALLER / ENGINEERING / ADMIN |
| وضعیت شواهد | PROCEDURE DOCUMENTED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

این مرکز مستندات فارسی، نقطهٔ ورود یکپارچه برای نصب سرور، فیلد، آزمون و تحویل مشتری است.

**خط پایه نرم‌افزار:** commit `efa8873…` روی شاخه `platform`. نرم‌افزار برای اجرا و آزمون شبیه‌ساز آماده است؛ **پذیرش فیزیکی و عملیاتی** طبق ثبت معوق (بخش ۱۶) جداگانه برنامه‌ریزی می‌شود.

## مسیر سریع بر اساس نقش

| نقش | اولین فایل |

|-----|------------|

| مدیر سرور | `02_SERVER_INSTALLATION/SERVER_REQUIREMENTS_FA.md` |

| نصاب | `03_HARDWARE_PRODUCTS/HARDWARE_PRODUCT_INDEX_FA.md` |

| فریم‌ور | `04_FIRMWARE_PROGRAMMING/BUILD_GUIDE_FA.md` |

| شبکه | `05_NETWORK_AND_PROTOCOLS/NETWORK_ARCHITECTURE_FA.md` |

| مشتری | `06_APPLICATIONS/CUSTOMER_WEB_USER_GUIDE_FA.md` |

| آزمون | `08_TESTING_AND_RESULTS/TESTING_MASTER_INDEX_FA.md` |

## اصول

۱. بدون شواهد، ظرفیت دستگاه یا «آماده تولید» ادعا نمی‌شود. ۲. رمزها در مستندات عمومی نیست. ۳. TiTi: `d/<id>/…`؛ Hero: `v1/device/{id}/attributes` و RPC HTTP.

### هم‌راستایی با خط پایه مخزن

تمام دستورها و نام سرویس‌ها برای commit `efa88731331f60bf62ca605afbbe80c4acb7b641` روی شاخه `platform` نوشته شده‌اند. پس از هر ارتقا، `DOCUMENTATION_VERSION_HISTORY_FA.md` و `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` را بازبینی کنید.

### مرز مسئولیت

مشتری: بهره‌برداری روزمره و گزارش خرابی. پیمانکار نصب: کابل‌کشی و SAT میدانی طبق EXEC. مدیر سرور: patch، backup و بازیابی. سازنده: provision و خط تولید.

### ایمنی و انطباق

قبل از اعمال فرمان روی بار واقعی، محدوده min/max تگ و interlock در `config/control.yaml` را تأیید کنید. API موفق به‌معنای اجرای فیزیکی نیست — ack دستگاه را در داشبورد ببینید.

### شواهد و شکاف

ادعاهای آزمون بار و CI در `09_LOAD_AND_PERFORMANCE/` و `08_TESTING_AND_RESULTS/` با شناسه run ثبت شده‌اند. کار فیزیکی باز در `16_GAPS_AND_DEFERRED/DEFERRED_PHYSICAL_TESTS_FA.md`.

### پشتیبانی و لاگ

## ارجاعات

- `README_FA.md`
- `00_START_HERE/START_HERE_FA.md`
