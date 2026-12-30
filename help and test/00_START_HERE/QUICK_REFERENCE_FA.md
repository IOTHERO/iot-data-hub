# برگه مرجع سریع

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | تکنسین میدانی |
| برچسب دسترسی | INSTALLER |
| وضعیت شواهد | PROCEDURE DOCUMENTED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

| کار | دستور/مسیر |

|-----|------------|

| اعتبارسنجی پیکربندی | `.venv\Scripts\python.exe -m hub.validate_config` |

| شبیه‌ساز محلی | `.venv\Scripts\hub-sim.exe --config-dir config --out .sim` |

| API توسعه | `.venv\Scripts\hub-api.exe --config-dir .sim/config --env-file .sim/sim.env --dev` |

| آزمون سریع CI محلی | `.venv\Scripts\python.exe scripts\check.py --quick --offline` |

| پیش‌فرض Modbus هاب | 9600 8N1، آدرس پایه ۰ |

| پورت MQTT ماژول روی هاب | 1883 (LAN) |

هشدار: نوشتن به دستگاه واقعی فقط از API کنترل با مجوز RBAC.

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

## ارجاعات

- `README_FA.md`
- `00_START_HERE/QUICK_REFERENCE_FA.md`
