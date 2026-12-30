# Help and test center completion report

**Date:** 1404/09/29 (2026-12-20)
**Repository baseline:** branch `platform`, commit `efa88731331f60bf62ca605afbbe80c4acb7b641`
**Path:** `help and test/` (main repository root)

---

## 1. Repository

| Item | Value |
|------|--------|
| شاخه | `platform` |
| HEAD تأییدشده | `efa8873…` |
| وضعیت git پس از ایجاد مرکز | پوشه `help and test/` **untracked** (commit جداگانه نیاز به تأیید دارد) |

## 2. Documentation deliverable

| Item | Count |
|------|------:|
| فایل‌های Markdown در `help and test/` | **148** |
| راهنمای کامل محصول سخت‌افزار | **3** (Hub، Relay-8، Input-8) |
| محصولات کشف‌شده بدون فریم‌ور در مخزن | طراحی‌های خارج مخزن + SKUهای لیست‌شده در `docs/hardware/README.md` — **NOT IMPLEMENTED** |
| GPIO/table پین SOURCE VERIFIED | **3** مجموعه (hub، relay8، input8 از `config.h` / `docs/hardware`) |
| نگاشت نیازمند تأیید فیزیکی PCB | Input-8 GPIO12/H2 در `input8.md` — در GAP ثبت شده |

## 3. Domain coverage

| Domain | Coverage |
|------|--------|
| نصب سرور | بله — از `docs/fa/install.md` و `deploy/` |
| فریم‌ور | بله — PIO hub؛ Arduino 8DO/8DI |
| شبکه و پروتکل | بله — TiTi/Hero/MQTT/Modbus |
| Flutter / Web / Eng / Maker | بله — سطح کاربری فارسی + ارجاع به `app/` و `mobile/` |
| آزمون و CI | بله — closure CI + loadtest 50011255058 |
| بار و ظرفیت | Dateی + برنامه آینده؛ **بدون وعده عدد نهایی دستگاه** |
| امنیت و پشتیبان | رویه + محدودیت‌های S1-018 و pentest معوق |
| آموزش و تحویل | فرم‌ها و چک‌لیست در `14_HANDOVER_FORMS/` |
| شکاف و معوق فیزیکی | `16_GAPS_AND_DEFERRED/` + `DOCUMENTATION_GAP_REGISTER_EN.md` |

## 4. Aggregated test evidence (software)

| Source | Result |
|------|--------|
| `check.py --quick --offline` @ بستن | 872 passed, 2 skipped |
| CI ubuntu @ 06c4eb6 / efa8873 | 1320 passed, 5 skipped — run 50594608631 / 50598316083 |
| CI windows | 1323 passed — همان runs |
| Flutter test | 49 passed |
| Firmware hub.bin | SHA-256 `8e781ed2…` |
| Loadtest CI 50011255058 @ dd3563b | 200 sim devices, 20 tags, 120s — workflow **success** |

## 5. Deliberately incomplete items

- Physical acceptance (EXEC-01–18) — `FINAL_DEFERRED_EXECUTION_REGISTER.md`
- Independent pentest, production SAT PS-01–16
- Live UI screenshots in `assets/screenshots/` (GAP-DOC)
- Guide for SKU without firmware in tree

## 6. Entry point

1. [`README.md`](README.md)
2. [`DOCUMENTATION_MASTER_INDEX_EN.md`](DOCUMENTATION_MASTER_INDEX_EN.md)

## 7. Suggested actions for the project owner

1. بازبینی فارسی نمونه‌ای (`03_HARDWARE_PRODUCTS/products/` + `02_SERVER_INSTALLATION/`)
2. افزودن screenshot پس از دسترسی امن به staging
3. **git add** `help and test/` و commit مجزا پس از تأیید — خارج از محدوده این مأموریت مستندسازی