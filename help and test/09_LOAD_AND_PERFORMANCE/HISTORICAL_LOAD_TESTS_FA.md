# تاریخچه آزمون بار (Load Test)

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.1 |
| خط پایه مستندات | `efa88731331f60bf62ca605afbbe80c4acb7b641` |
| مخاطب | مهندس سیستم، معمار نرم‌افزار |
| برچسب دسترسی | ENGINEERING |
| وضعیت شواهد | TEST VERIFIED (CI) / ESTIMATE (ظرفیت تولید) |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

### تعریف ابزار

`hub-loadtest` (`simulators/loadtest.py`, ورودی `hub-loadtest`) بار را با **دستگاه‌های شبیه‌سازی‌شده** (Modbus TCP، MQTT، OPC UA) روی **همان هاب واقعی نرم‌افزار** و PostgreSQL اندازه می‌گیرد. این آزمون **دستگاه فیزیکی یا جلسه MQTT واقعی ۲۰۰ تجهیز** نیست؛ ۲۰۰ **پروفایل YAML تولیدشده** با اتصال جداگانه است.

### شواهد CI — Run 50011255058

| فیلد | مقدار |
|------|--------|
| شناسه GitHub Actions | [50011255058](https://github.com/IOTHERO/iot-data-hub/actions/runs/50011255058) |
| Commit آزمون | `dd3563b97d5b71ce8b4d4fefa9d9de0ba262ce63` |
| نتیجه Workflow | **success** (lint, test ubuntu/windows, **loadtest**, docker, package) |
| دستور (از `.github/workflows/ci.yml`) | `python -m simulators.loadtest --devices 200 --tags 20 --seconds 120 --warmup 30 --json loadtest.json` |
| محیط | `windows-latest`، پایگاه `hub_loadtest` روی سرویس PostgreSQL runner |

**Semantics:**

- **200** = تعداد دستگاه **شبیه‌سازی** در پیکربندی تولیدشده (`--devices 200`)
- **20** = برچسب (تگ) به‌ازای هر دستگاه (`--tags 20`)
- **120 s** = مدت اندازه‌گیری پس از warmup؛ **warmup 30 s**
- خروجی JSON به‌عنوان artifact `loadtest` ذخیره می‌شود (در مخزن محلی نیست مگر دانلود artifact)

گزارش پذیرش: `docs/mobile/PHASE_8_10_ACCEPTANCE_REPORT.md` — عبارت «200×20، 120 s، PASS» به همین job اشاره دارد.

### محدودیت‌های شناخته‌شده

| موضوع | وضعیت |
|--------|--------|
| بار ۱۰۰۰ دستگاه (GAP-B-07) | هدف تاریخی؛ **بازآزمون** پس از بهینه‌سازی — SW-02 |
| Loadtest روی GHA Windows با embedded pg | در Phase 8.8 گاهی `initdb Permission denied` — جدول job از سرویس Postgres پیروی می‌کند |
| ظرفیت واقعی کارخانه | **ESTIMATE** — بدون benchmark روی سخت‌افزار هدف مشتری ادعا نکنید |

### آستانه‌های PASS در ابزار (مرجع کد)

کلاس `Limits` در `simulators/loadtest.py`: نسبت آنلاین ≥ 0.99، staleness، lag حلقه رویداد p99، بافر نوشتن DB، و p95 پرس‌وجو تاریخچه. جزئیات عددی هر run فقط در فایل JSON همان run معتبر است.

### آزمون محلی نمونه (Phase 8.8)

روی ایستگاه توسعه: `simulators.loadtest --devices 5 --tags 3 --seconds 8` با مسیر pg جدا — **PASS** (نه جایگزین CI 200×20).

## ارجاعات

- `docs/mobile/PHASE_8_8_ACCEPTANCE_REPORT.md`
- `docs/mobile/PHASE_8_10_ACCEPTANCE_REPORT.md`
- `.github/workflows/ci.yml` job `loadtest`
- `09_LOAD_AND_PERFORMANCE/FUTURE_LOAD_TEST_PLAN_FA.md`