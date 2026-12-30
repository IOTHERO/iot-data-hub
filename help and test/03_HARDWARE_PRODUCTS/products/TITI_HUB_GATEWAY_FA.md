# راهنمای محصول — TiTi Hub (دروازه)

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | نصاب سخت‌افزار، مهندس برق، مدیر فنی |
| برچسب دسترسی | INSTALLER / ENGINEERING |
| وضعیت شواهد | SOURCE VERIFIED (فریم‌ور + `docs/hardware/hub.md`)؛ PHYSICAL VERIFICATION REQUIRED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

## ۱. شناسایی محصول

نام تجاری: **TiTi Hub** (ماژول ۱ — دروازه مرکزی ساختمان). مدل MCU: ESP32-WROOM-32، ۴ مگابایت فلش. نسخهٔ فریم‌ور در `firmware/esp32-hub/config.h` (کلید `FW_VERSION`).

**وضعیت:** فریم‌ور و یکپارچه‌سازی سرور در مخزن پیاده شده؛ **آزمون روی سخت‌افزار واقعی انجام نشده** (PHYSICAL VERIFICATION REQUIRED).

## ۲. کاربرد

هاب شبکهٔ ماژول‌های TiTi (۸ خروجی رله، ۸ ورودی دیجیتال و …) را روی LAN/Wi‑Fi و RS‑485 مدیریت می‌کند؛ به‌سمت سرور پلتفرم یک دستگاه با پیشوند `h/<hub_id>/…` است. در قطع اینترنت، صحنه‌ها (scenes)، API محلی امضاشده و فرمان SMS (در صورت پیکربندی) ادامه می‌یابد.

## ۳. رابط‌ها

| رابط | پورت/باس | پروتکل |

|------|----------|--------|

| MQTT ماژول‌ها → هاب | TCP 1883 (پیش‌فرض) | MQTT 3.1.1، `d/<id>/…` |

| هاب → بروکر ابری | 1883 یا 8883 | `h/<hub_id>/…`، TLS اختیاری |

| پورتال نصاب | TCP 80 | HTTP `/api/*` |

| API محلی تلفن | TCP 8080 | HMAC-SHA256، nonce یک‌بارمصرف |

| RS‑485 | UART1 9600 8N1 | Modbus RTU master |

| GSM (SIM800L) | UART2 9600 | AT و SMS امضاشده |

## ۴. جدول پین (منبع: `config.h` — SOURCE VERIFIED)

| تابع | GPIO | یادداشت |

|------|------|---------|

| W5500 CS/SCK/MISO/MOSI/INT/RST | 5/18/19/23/4/13 | Ethernet SPI |

| GSM RX/TX/RST | 16/17/26 | PWRKEY غیرسیم‌کشی (-1) |

| I2C DS3231 SDA/SCL/SQW | 21/22/34 | ساعت باتری‌دار |

| LED RUN/CONNECT/ALARM | 27/14/33 | active HIGH |

| کلید تنظیمات | 32 | به GND، pull-up داخلی |

| RS‑485 TX/RX/DE | 15/35/2 | DE بالا = ارسال |

GPIOهای ۰، ۱۲ (استرپ)، ۳۶ و ۳۹ (ورودی‌تنها) رزرو هستند.

## ۵. تغذیه

SIM800L: ۳٫۴–۴٫۴ V با جریان لحظه‌ای تا ۲ A — **نه** از پین ۳٫۳ V ESP32. DS3231 با CR2032. برای قطع برق، UPS باتری/سوپرکپ برای کل هاب توصیه می‌شود.

## ۶. ساخت و فلش

```powershell
cd firmware\esp32-hub
platformio run
platformio run -t buildfs
```

پارتیشن‌ها در `partitions.csv`: دو اسلات OTA ۱٫۷ MB، NVS برای رجیستری و صحنه‌ها.

## ۷. ثبت و مالکیت

هاب به‌عنوان دستگاه پلتفرم claim می‌شود؛ ماژول‌ها credential جدا دارند. سرور رجیستری با **هش SHA‑256** رمز ارسال می‌کند، نه رمز خام.

## ۸. آزمون عملکردی (بدون سخت‌افزار)

```powershell
.venv\Scripts\python.exe -m pytest -q tests/platform/test_hub_hardware.py tests/api/test_hub_relay.py
```

## ۹. محدودیت‌ها

حداکثر ۳۲ ماژول در رجیستری (`MAX_MODULES`). انقضای فرمان ۳۰ ثانیه. MQTT ماژول روی LAN بدون TLS — فقط شبکهٔ ساختمان.

## ۱۰. چک‌لیست تحویل

1. تغییر رمز admin و AP از پیش‌فرض (`admin` / `titi1234`). 2. ثبت آنلاین در داشبورد. 3. آزمون فرمان سرور→ماژول و ack. 4. آزمون قطع لینک ابری و اجرای صحنه (EXEC-01 پس از مجوز).

## ارجاعات

- `docs/hardware/hub.md`
- `firmware/esp32-hub/config.h`
- `docs/fa/platform/esp32-hub-for-opc-server.md`
