# ماتریس شواهد

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | QA، ممیزی |
| برچسب دسترسی | ADMIN / ENGINEERING |
| وضعیت شواهد | TEST VERIFIED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

| ادعا | وضعیت | منبع |

|------|--------|------|

| CI pytest ubuntu+windows @ closure | TEST VERIFIED | runs 50594608631, 50596528211, 50598316083 |

| quick gate 872 passed | TEST VERIFIED | scripts/check.py --quick --offline |

| Flutter 49 passed | TEST VERIFIED | closure report |

| Hub firmware build SHA 8e781ed2… | TEST VERIFIED | CI artifact |

| Load 200 devices × 20 tags × 120s sim | TEST VERIFIED | CI 50011255058 @ dd3563b |

| SAT هاب/ماژول میدانی | PHYSICAL VERIFICATION REQUIRED | EXEC-01–06 |

| FCM delivery | PHYSICAL VERIFICATION REQUIRED | EXEC-07–10 |

| SKU انرژی/IR/… | NOT IMPLEMENTED | device_catalog planning |

| ظرفیت تولید N دستگاه | ESTIMATE / BLOCKED | بدون EXEC-16 |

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

- `docs/release/`
- `.github/workflows/ci.yml`
