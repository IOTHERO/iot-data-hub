"""Generate line_map_en.json from persian_lines.json using rule-based translation."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "_tools"
sys.path.insert(0, str(TOOLS))
from build_english_docs import PHRASES, apply_phrases, persian_digits_to_western  # noqa: E402

try:
    from fa_en_line_translations import LINE_TRANSLATIONS  # noqa: E402
except ImportError:
    LINE_TRANSLATIONS = {}

PERSIAN = re.compile(r"[\u0600-\u06FF]")
MANUAL_PATH = TOOLS / "line_map_manual_en.json"

H1_CAT = {
    "آموزش": "Training",
    "امنیت": "Security",
    "شبکه": "Networking",
    "نصب سرور": "Server installation",
    "فریم‌ور": "Firmware",
    "پیکربندی": "Configuration",
    "کاربرد": "Applications",
    "عملکرد": "Performance",
    "عیب‌یابی": "Troubleshooting",
    "عملکرد": "Performance",
    "عیب‌یابی": "Troubleshooting",
    "فرم تحویل": "Handover form",
    "فریم‌ور": "Firmware",
    "نتایج آزمون": "Test results",
    "نصب سرور": "Server installation",
    "پیکربندی": "Configuration",
    "کاربرد": "Applications",
    "گردش‌کار": "Workflow",
    "شکاف": "Gap register",
    "مرجع": "Reference",
}

EXACT: dict[str, str] = {
    "# آزمون‌های فیزیکی معوق": "# Deferred physical tests",
    "# اجزای نرم‌افزاری": "# Software components",
    "# اکوسیستم محصول": "# Product ecosystem",
    "# برگه مرجع سریع": "# Quick reference sheet",
    "# تاریخچه آزمون بار (Load Test)": "# Historical load tests (load test)",
    "# توپولوژی سیستم": "# System topology",
    "# ثبت آزمون فیزیکی معوق": "# Deferred physical test register",
    "# ثبت شکاف مستندات": "# Documentation gap register",
    "# جریان داده": "# Data flow",
    "# راهنمای مبتنی بر نقش": "# Role-based guide",
    "# شاخص آزمون": "# Testing master index",
    "# شروع از اینجا — IOT HERO": "# Start here — IOT HERO",
    "# فهرست اصلی مستندات": "# Documentation Master Index",
    "# فهرست سخت‌افزار تأییدشده": "# Verified hardware inventory",
    "# فهرست محصولات سخت‌افزاری": "# Hardware product index",
    "# قواعد مشترکت نصب فیلد": "# Common field installation rules",
    "# ماتریس سازگاری نسخه": "# Version compatibility matrix",
    "# ماتریس شواهد": "# Evidence matrix",
    "# ماتریس پذیرش آزمون": "# Test acceptance matrix",
    "# مرکز راهنما و آزمون IOT HERO": "# IOT HERO Help and Test Center",
    "# معماری سیستم IOT HERO": "# IOT HERO system architecture",
    "# ناوبری مستندات": "# Documentation navigation",
    "# نمایه پین‌اوت": "# Pinout master index",
    "# پیشینه نسخه مستندات": "# Documentation version history",
    "# پیش‌نیازهای سرور": "# Server requirements",
    "# گزارش تکمیل مرکز راهنما و آزمون IOT HERO": "# Help and test center completion report",
    "# گزارش جامع عملکرد": "# Performance master report",
    "# راهنمای محصول — TiTi Hub (دروازه)": "# Product guide — TiTi Hub (gateway)",
    "# راهنمای محصول — TiTi Input-8 (۸ ورودی)": "# Product guide — TiTi Input-8 (8 DI)",
    "# راهنمای محصول — TiTi Relay-8 (۸ خروجی)": "# Product guide — TiTi Relay-8 (8 DO)",
    "## Docker/WSL (جایگزین ویندوز)": "## Docker/WSL (Windows alternative)",
    "## اجزای اکوسیستم (خلاصه)": "## Ecosystem components (summary)",
    "## ارجاعات": "## References",
    "## از کجا شروع کنم؟": "## Where do I start?",
    "## اصول": "## Principles",
    "## جدول EXEC (خلاصه)": "## EXEC table (summary)",
    "## جدول تفصیلی EXEC (فریم‌ور و فیلد — EXEC-01 تا EXEC-06)": "## Detailed EXEC table (firmware and field — EXEC-01 through EXEC-06)",
    "## خلاصه": "## Summary",
    "## دسته‌بندی ریسک (از ثبت نهایی)": "## Risk classification (from final register)",
    "## سیاست تغییر": "## Change policy",
    "## فهرست فایل‌ها": "## File index",
    "## قوانین سازگاری (الزام)": "## Compatibility rules (mandatory)",
    "## محتوا": "## Contents",
    "## مدیر سرور (ADMIN)": "## Server administrator (ADMIN)",
    "## مستندات تکمیلی در مخزن (انگلیسی فنی)": "## Additional repository documentation (technical English)",
    "## مسیر سریع بر اساس نقش": "## Quick path by role",
    "## مشتری (CUSTOMER)": "## Customer (CUSTOMER)",
    "## مهندس بهره‌برداری (ENGINEERING)": "## Operations engineer (ENGINEERING)",
    "## نصاب (INSTALLER)": "## Installer (INSTALLER)",
    "## هشدار": "## Warning",
    "## گام‌های پیشنهادی": "## Suggested steps",
    "## ۱. شناسایی": "## 1. Identification",
    "## ۱. شناسایی محصول": "## 1. Product identification",
    "## ۱. مخزن": "## 1. Repository",
    "## ۱۰. چک‌لیست تحویل": "## 10. Delivery checklist",
    "## ۱۰. چک‌لیست نصب": "## 10. Installation checklist",
    "## ۲. تحویل مستندات": "## 2. Documentation deliverable",
    "## ۲. کاربرد": "## 2. Use cases",
    "## ۳. رابط‌ها": "## 3. Interfaces",
    "## ۳. نقشه ورودی (SOURCE VERIFIED)": "## 3. Input map (SOURCE VERIFIED)",
    "## ۳. پوشش حوزه‌ها": "## 3. Domain coverage",
    "## ۳. پین رله و GPIO (SOURCE VERIFIED)": "## 3. Relay pins and GPIO (SOURCE VERIFIED)",
    "## ۴. تغذیه": "## 4. Power",
    "## ۴. جدول پین (منبع: `config.h` — SOURCE VERIFIED)": "## 4. Pin table (source: `config.h` — SOURCE VERIFIED)",
    "## ۴. سخت‌افزار بحرانی": "## 4. Critical hardware",
    "## ۴. شواهد آزمون تجمیع‌شده (نرم‌افزار)": "## 4. Aggregated test evidence (software)",
    "## ۵. Modbus RTU (اسلیو)": "## 5. Modbus RTU (slave)",
    "## ۵. آنچه عمداً تکمیل نشده": "## 5. Deliberately incomplete items",
    "## ۵. تغذیه": "## 5. Power",
    "## ۵. پروتکل": "## 5. Protocol",
    "## ۶. MQTT بومی": "## 6. Native MQTT",
    "## ۶. ساخت و فلش": "## 6. Build and flash",
    "## ۶. نقطه ورود": "## 6. Entry point",
    "## ۶. پشت هاب": "## 6. Behind the hub",
    "## ۷. اقدام پیشنهادی برای مالک پروژه": "## 7. Suggested actions for the project owner",
    "## ۷. ثبت و مالکیت": "## 7. Registration and ownership",
    "## ۷. ساخت": "## 7. Build",
    "## ۷. ساخت و provision": "## 7. Build and provision",
    "## ۸. آزمون عملکردی (بدون سخت‌افزار)": "## 8. Functional test (no hardware)",
    "## ۸. امنیت": "## 8. Security",
    "## ۸. کنترل": "## 8. Control",
    "## ۹. محدودیت و وضعیت": "## 9. Limits and status",
    "## ۹. محدودیت‌ها": "## 9. Limitations",
    "## ۹. چک‌لیست": "## 9. Checklist",
    "### آموزش تکمیلی": "### Supplementary training",
    "### ایمنی و انطباق": "### Safety and compliance",
    "### به‌روزرسانی مستند": "### Document updates",
    "### تعریف ابزار": "### Tool definition",
    "### جزئیات تکمیلی (1)": "### Supplementary details (1)",
    "### جزئیات تکمیلی (2)": "### Supplementary details (2)",
    "### جزئیات تکمیلی (3)": "### Supplementary details (3)",
    "### شواهد CI — Run 50011255058": "### CI evidence — Run 50011255058",
    "### شواهد و شکاف": "### Evidence and gaps",
    "### محدودیت‌های شناخته‌شده": "### Known limitations",
    "### مرز مسئولیت": "### Responsibility boundaries",
    "### هم‌راستایی با خط پایه مخزن": "### Alignment with repository baseline",
    "### پشتیبانی و لاگ": "### Support and logging",
    "| فیلد | مقدار |": "| Field | Value |",
    "|------|-------|": "|------|-------|",
    "| مخاطب | همه نقش‌ها |": "| Audience | All roles |",
    "| مخاطب | همه |": "| Audience | Everyone |",
    "| مخاطب | توسعه‌دهنده |": "| Audience | Developer |",
    "| مخاطب | مهندس شبکه |": "| Audience | Network engineer |",
    "| مخاطب | مدیر سرور |": "| Audience | Server administrator |",
    "| مخاطب | نصاب |": "| Audience | Installer |",
    "| مخاطب | مشتری |": "| Audience | Customer |",
    "| مخاطب | سازنده / خط تولید |": "| Audience | Manufacturer / production line |",
    "| مخاطب | مهندس بهره‌برداری |": "| Audience | Operations engineer |",
    "| مخاطب | مهندس نرم‌افزار |": "| Audience | Software engineer |",
    "| مخاطب | مهندس سیستم، معمار نرم‌افزار |": "| Audience | System engineer, software architect |",
    "`d/<id>/telemetry|cmd|…`؛ `h/<hub>/up|down`؛ QoS و LWT.": "`d/<id>/telemetry|cmd|…`; `h/<hub>/up|down`; QoS and LWT.",
}
EXACT.update(dict(PHRASES))
EXACT.update(LINE_TRANSLATIONS)
_manual = TOOLS / "line_map_manual_en.json"
if _manual.exists():
    EXACT.update(json.loads(_manual.read_text(encoding="utf-8")))

# Word-level replacements applied to any remaining Persian fragments
WORD_MAP = [
    ("فریم‌ور", "firmware"),
    ("شبیه‌سازی‌شده", "simulated"),
    ("شبیه‌سازی", "simulation"),
    ("بروکر", "broker"),
    ("کارخانه", "factory"),
    ("مشتری", "customer"),
    ("نصاب", "installer"),
    ("مدیر سرور", "server administrator"),
    ("سازنده", "manufacturer"),
    ("مهندس", "engineer"),
    ("بله", "Yes"),
    ("خیر", "No"),
    ("معوق", "deferred"),
    ("شواهد", "evidence"),
    ("آزمون", "test"),
    ("پذیرش", "acceptance"),
    ("نصب", "installation"),
    ("شبکه", "network"),
    ("امنیت", "security"),
    ("عملکرد", "performance"),
    ("پیکربندی", "configuration"),
    ("تحویل", "handover"),
    ("فرم", "form"),
    ("راهنما", "guide"),
    ("مرجع", "reference"),
    ("مستند کامل", "full documentation"),
    ("فیزیکی", "physical"),
    ("سخت‌افزار", "hardware"),
    ("نرم‌افزار", "software"),
    ("شاخه", "branch"),
    ("مخاطب", "Audience"),
    ("برچسب دسترسی", "Access label"),
    ("وضعیت شواهد", "Evidence status"),
    ("تاریخ بازنگری", "Revision date"),
    ("نسخه مستند", "Document version"),
    ("خط پایه نرم‌افزار", "Software baseline"),
    ("خط پایه مستندات", "Documentation baseline"),
]


def translate_h1(line: str) -> str | None:
    if line in EXACT:
        return EXACT[line]
    if line.startswith("# ") and " — " in line:
        body = line[2:]
        cat, rest = body.split(" — ", 1)
        en_cat = H1_CAT.get(cat.strip())
        if en_cat:
            return f"# {en_cat} — {rest}"
    return None


def translate_line(line: str, manual: dict[str, str]) -> str:
    if line in manual:
        return manual[line]
    if line in EXACT:
        return EXACT[line]
    h1 = translate_h1(line)
    if h1:
        return h1
    if not PERSIAN.search(line):
        return line
    out = apply_phrases(line)
    out = persian_digits_to_western(out)
    out = out.replace("_FA.md", "_EN.md").replace("README_FA.md", "README.md")
    return out


def main() -> None:
    lines = json.loads((ROOT / "_tools" / "persian_lines.json").read_text(encoding="utf-8"))
    manual: dict[str, str] = {}
    if MANUAL_PATH.exists():
        manual = json.loads(MANUAL_PATH.read_text(encoding="utf-8"))
    mapping: dict[str, str] = {}
    residual: list[str] = []
    for line in lines:
        en = translate_line(line, manual)
        mapping[line] = en
        if PERSIAN.search(en):
            residual.append(en)
    (ROOT / "_tools" / "line_map_en.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "_tools" / "line_map_residual.txt").write_text("\n".join(residual), encoding="utf-8")
    print(f"mapped {len(mapping)} lines; residual persian lines: {len(residual)}")


if __name__ == "__main__":
    main()