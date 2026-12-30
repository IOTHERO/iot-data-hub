# راهنمای محصول — TiTi Relay-8 (۸ خروجی)

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | نصاب، تکنسین اتوماسیون |
| برچسب دسترسی | INSTALLER / ENGINEERING |
| وضعیت شواهد | SOURCE VERIFIED؛ SAT فیزیکی معوق (EXEC-06) |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

## ۱. شناسایی

**DEVICE 8DO (TiTi Relay-8)** — ماژول ۸ کاناله رله ۲۴ VDC. PCB `14021011`. فریم‌ور: `firmware/TiTiRelay8/` — `FW_MODEL=TR8-CPU`, نسخه در `config.h`.

## ۲. کاربرد

روشنایی، پمپ، شیر برقی، پالس درب، موتور با جفت قفل‌شونده (interlock). مسیرها: مستقل MQTT/TLS، پشت هاب (MQTT 1883 یا RS‑485)، یا دستگاه کارخانه YAML Modbus/MQTT.

## ۳. پین رله و GPIO (SOURCE VERIFIED)

| کانال | GPIO |

|--------|------|

| K1–K7 | 5, 18, 19, 21, 22, 23, 13 |

| K8 | **26** (همان GPIO ورودی ۸؛ GPIO12 استفاده نشود) |

RS‑485: SE=4, RX=16, TX=17. LED RUN=27. ریست W5500=14. کلید config GPIO39.

## ۴. تغذیه

ورودی **24 VDC** روی VIN؛ حدود ۰٫۳ A با همه رله‌ها روشن. مقدار LM2596 در شماتیک ممکن است نیاز به اصلاح سخت‌افزار (H3) داشته باشد — بدون SAT روی برد واقعی ادعای آماده‌تولید نشود.

## ۵. Modbus RTU (اسلیو)

کویل ۰–۷ = relay_1..8؛ holding ۲–۹ پالس ۰٫۱ s؛ شناسایی: holding 1=2.

## ۶. MQTT بومی

موضوعات `d/<device_id>/telemetry|state|cmd|ack|…`. تلهمetry حداقل هر ۳۰ s و روی تغییر (فاصله ≥۲۵۰ ms).

## ۷. ساخت و provision

```powershell
cd firmware\TiTiRelay8
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
.venv\Scripts\hub-provision.exe --csv labels.csv --port COM5 --broker <host>:8883 --api https://<hub>/
```

## ۸. امنیت

همهٔ نوشتن‌های سرور از `backend/control.py`. Modbus روی باس بدون احراز هویت — دسترسی فیزیکی باس کنترل می‌شود.

## ۹. محدودیت و وضعیت

**نقشهٔ پین فیزیکی کانکتور به PCB:** در مخزن جزئیات کامل است؛ SAT روی هاب واقعی **انجام نشده**.

## ۱۰. چک‌لیست نصب

آدرس Modbus و baud با هاب یکسان (۹۶۰۰ 8N1، آدرس پایه ۰). تغییر رمز پورتال/AP. تست identify از هاب یا سرور.

## ارجاعات

- `docs/hardware/relay8.md`
- `firmware/TiTiRelay8/config.h`
- `docs/fa/platform/device-8do-titi-relay8.md`
