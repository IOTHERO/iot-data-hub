# گزارش تکمیل مرکز راهنما و آزمون IOT HERO

**تاریخ:** ۱۴۰۴/۰۹/۲۹ (2026-12-20)  
**خط پایه مخزن:** شاخه `platform`، commit `efa88731331f60bf62ca605afbbe80c4acb7b641`  
**مسیر:** `help and test/` (ریشه مخزن اصلی)

---

## ۱. مخزن

| مورد | مقدار |
|------|--------|
| شاخه | `platform` |
| HEAD تأییدشده | `efa8873…` |
| وضعیت git پس از ایجاد مرکز | پوشه `help and test/` **untracked** (commit جداگانه نیاز به تأیید دارد) |

## ۲. تحویل مستندات

| مورد | تعداد |
|------|------:|
| فایل‌های Markdown در `help and test/` | **148** |
| راهنمای کامل محصول سخت‌افزار | **3** (Hub، Relay-8، Input-8) |
| محصولات کشف‌شده بدون فریم‌ور در مخزن | طراحی‌های خارج مخزن + SKUهای لیست‌شده در `docs/hardware/README.md` — **NOT IMPLEMENTED** |
| GPIO/table پین SOURCE VERIFIED | **3** مجموعه (hub، relay8، input8 از `config.h` / `docs/hardware`) |
| نگاشت نیازمند تأیید فیزیکی PCB | Input-8 GPIO12/H2 در `input8.md` — در GAP ثبت شده |

## ۳. پوشش حوزه‌ها

| حوزه | پوشش |
|------|--------|
| نصب سرور | بله — از `docs/fa/install.md` و `deploy/` |
| فریم‌ور | بله — PIO hub؛ Arduino 8DO/8DI |
| شبکه و پروتکل | بله — TiTi/Hero/MQTT/Modbus |
| Flutter / Web / Eng / Maker | بله — سطح کاربری فارسی + ارجاع به `app/` و `mobile/` |
| آزمون و CI | بله — closure CI + loadtest 50011255058 |
| بار و ظرفیت | تاریخی + برنامه آینده؛ **بدون وعده عدد نهایی دستگاه** |
| امنیت و پشتیبان | رویه + محدودیت‌های S1-018 و pentest معوق |
| آموزش و تحویل | فرم‌ها و چک‌لیست در `14_HANDOVER_FORMS/` |
| شکاف و معوق فیزیکی | `16_GAPS_AND_DEFERRED/` + `DOCUMENTATION_GAP_REGISTER_FA.md` |

## ۴. شواهد آزمون تجمیع‌شده (نرم‌افزار)

| منبع | نتیجه |
|------|--------|
| `check.py --quick --offline` @ بستن | 872 passed, 2 skipped |
| CI ubuntu @ 06c4eb6 / efa8873 | 1320 passed, 5 skipped — run 50594608631 / 50598316083 |
| CI windows | 1323 passed — همان runs |
| Flutter test | 49 passed |
| Firmware hub.bin | SHA-256 `8e781ed2…` |
| Loadtest CI 50011255058 @ dd3563b | 200 sim devices, 20 tags, 120s — workflow **success** |

## ۵. آنچه عمداً تکمیل نشده

- پذیرش فیزیکی (EXEC-01–18) — `FINAL_DEFERRED_EXECUTION_REGISTER.md`
- pentest مستقل، SAT تولید PS-01–16
- Screenshot زنده UI در `assets/screenshots/` (GAP-DOC)
- راهنمای SKU بدون فریم‌ور در tree

## ۶. نقطه ورود

1. [`README_FA.md`](README_FA.md)  
2. [`DOCUMENTATION_MASTER_INDEX_FA.md`](DOCUMENTATION_MASTER_INDEX_FA.md)

## ۷. اقدام پیشنهادی برای مالک پروژه

1. بازبینی فارسی نمونه‌ای (`03_HARDWARE_PRODUCTS/products/` + `02_SERVER_INSTALLATION/`)  
2. افزودن screenshot پس از دسترسی امن به staging  
3. **git add** `help and test/` و commit مجزا پس از تأیید — خارج از محدوده این مأموریت مستندسازی