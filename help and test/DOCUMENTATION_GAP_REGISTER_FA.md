# ثبت شکاف مستندات

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | PM |
| برچسب دسترسی | ENGINEERING |
| وضعیت شواهد | VERIFIED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

| ID | شکاف | اولویت | اقدام |

|----|------|--------|-------|

| G-DOC-01 | screenshot واقعی UI در assets/screenshots | متوسط | پس از استقرار staging |

| G-DOC-02 | راهنمای SKUهای غیر TiTi | پایین | NOT IMPLEMENTED تا فریم‌ور |

| G-HW-01 | Input-8 H2 ریل منطق | بحرانی | اصلاح سخت‌افزار قبل تولید |

| G-HW-02 | SAT فیزیکی هاب/relay | بالا | EXEC-01–06 |

| G-OPS-01 | pentest مستقل | بالا | EXEC-12 |

| G-OPS-02 | deploy production | بالا | EXEC-15 + runbook |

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

## ارجاعات

- `16_GAPS_AND_DEFERRED/`
