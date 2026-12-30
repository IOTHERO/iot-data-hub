# راهنمای محصول — TiTi Input-8 (۸ ورودی)

| فیلد | مقدار |
|------|-------|
| نسخه مستند | 1.0.0 |
| خط پایه نرم‌افزار | `efa88731331f60bf62ca605afbbe80c4acb7b641` (شاخه `platform`) |
| مخاطب | نصاب، مهندس ابزار دقیق |
| برچسب دسترسی | INSTALLER / ENGINEERING |
| وضعیت شواهد | SOURCE VERIFIED؛ مسائل H1/H2 باز — PHYSICAL VERIFICATION REQUIRED |
| تاریخ بازنگری | ۱۴۰۴/۰۹/۲۹ |

## محتوا

## ۱. شناسایی

**TiTi Input-8 (DEVICE 8DI)** — ۸ ورودی دیجیتال فقط‌خواندنی. فریم‌ور `firmware/TiTiInput8/`.

## ۲. کاربرد

کنتاکت درب/خطا، سنسور سه‌سیمی NPN/PNP، شمارنده پالس آهسته. **هیچ خروجی ندارد**؛ تنها فرمان پذیرفته‌شده `identify` است.

## ۳. نقشه ورودی (SOURCE VERIFIED)

i1..i8: GPIO 5, 18, 19, 21, 22, 23, 13, **26** (مثل K8؛ PCB قدیمی GPIO12/36 را بازکاری کنید).

## ۴. سخت‌افزار بحرانی

**H2:** ریل منطق ~2.2 V به‌دلیل LM2596S-3.3 — قبل از تولید باید اصلاح سخت‌افزار (۵ V) انجام شود. آزمون سخت‌افزار: **انجام نشده**.

## ۵. پروتکل

Telemetry: `input_1..8`, `count_1..8`, `uptime_s`. Modbus: discrete 0–7، شمارنده‌ها input register 10–25.

## ۶. پشت هاب

MQTT روی LAN هاب یا RS‑485 با `"kind": "input"` و FC2.

## ۷. ساخت

```powershell
cd firmware\TiTiInput8
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1 -Ca ..\..\deploy\ca\ca.crt
```

فقط پس از سیم‌کشی ورودی ۸ روی GPIO26 و RST روی GPIO14 (فقط LED RUN روی GPIO27) فلش کنید.

## ۸. کنترل

لایه control سرور برای این ماژول نوشتن نمی‌فرستد (سیاست امنیتی).

## ۹. چک‌لیست

debounce پیش‌فرض ۲۰ ms؛ دوره تلهمetry ۳۰ s؛ تغییر رمز پیش‌فرض پورتال.

### هم‌راستایی با خط پایه مخزن

## ارجاعات

- `docs/hardware/input8.md`
- `docs/hardware/input8/channel-map.md`
- `firmware/TiTiInput8/config.h`
