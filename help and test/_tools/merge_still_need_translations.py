"""Append auto-generated EN lines for still_need_translate.json into fa_en_line_translations.py."""
from __future__ import annotations

import json
import re
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent

PERSIAN = re.compile(r"[\u0600-\u06FF]")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")

# Minimal word-level map for technical shorthand lines (whole-line context).
WORDS: list[tuple[str, str]] = [
    ("بروکر", "broker"),
    ("شبیه‌سازی‌شده", "simulated"),
    ("شبیه‌سازی", "simulation"),
    ("آزمون", "test"),
    ("امضا", "signature"),
    ("امضاشده", "signed"),
    ("فیزیکی", "physical"),
    ("عملیاتی", "operational"),
    ("معوق", "deferred"),
    ("فریم‌ور", "firmware"),
    ("سخت‌افزار", "hardware"),
    ("نرم‌افزار", "software"),
    ("شبکه", "network"),
    ("کارخانه", "plant"),
    ("مشتری", "customer"),
    ("مهندسی", "engineering"),
    ("نصاب", "installer"),
    ("مدیر سرور", "server administrator"),
    ("تأیید", "confirmed"),
    ("بستن", "closure"),
    ("باز", "open"),
    ("بله", "Yes"),
    ("خیر", "No"),
    ("اجرای", "execution"),
    ("پذیرش", "acceptance"),
    ("تحویل", "handover"),
    ("فرم‌ها", "forms"),
    ("فرم", "form"),
    ("راهنما", "guide"),
    ("راهنمای", "guide for"),
    ("مرجع", "reference"),
    ("شواهد", "evidence"),
    ("محدودیت", "limitation"),
    ("محدودیت‌ها", "limitations"),
    ("ظرفیت", "capacity"),
    ("تولید", "production"),
    ("فیلد", "field"),
    ("سایت", "site"),
    ("بازدید", "survey"),
    ("کابل‌کشی", "cabling"),
    ("خط تولید", "production line"),
    ("پورتال", "portal"),
    ("امنیت", "security"),
    ("فایل‌های", "files"),
    ("فایل", "file"),
    ("پوشه", "folder"),
    ("ریشه", "root"),
    ("مخزن", "repository"),
    ("شاخه", "branch"),
    ("تاریخ", "date"),
    ("توضیح", "description"),
    ("ایجاد اولیه", "initial creation"),
    ("فهرست اصلی", "master index"),
    ("همه کاربران", "all users"),
    ("تازه‌وارد", "newcomer"),
    ("برنامه‌نویس فریم‌ور", "firmware developer"),
    ("مدیر مشتری", "customer administrator"),
    ("کاربر نهایی موبایل", "mobile end user"),
    ("سازنده", "manufacturer"),
    ("گزارش تکمیل این مرکز", "help center completion report"),
    ("عدم اثبات", "not proven"),
    ("همان runs", "same runs"),
    ("مسائل", "issues"),
    ("یادداشت", "notes"),
    ("تابع", "function"),
    ("رابط", "interface"),
    ("پورت/باس", "port/bus"),
    ("پروتکل", "protocol"),
    ("حوزه", "domain"),
    ("سطح فعلی", "current level"),
    ("دسته", "category"),
    ("ریسک در صورت عدم اجرا", "risk if not executed"),
    ("ردیف", "row"),
    ("محصول", "product"),
    ("وضعیت", "status"),
    ("مستند کامل", "full documentation"),
    ("مسیر", "path"),
    ("محتوا", "content"),
    ("کار", "task"),
    ("دستور/مسیر", "command/path"),
    ("کانال", "channel"),
    ("نسخه", "version"),
    ("بازآزمون", "re-test"),
    ("هدف تاریخی", "historical target"),
    ("بدون", "without"),
    ("با", "with"),
    ("برای", "for"),
    ("از", "from"),
    ("در", "in"),
    ("روی", "on"),
    ("به", "to"),
    ("و", "and"),
    ("یا", "or"),
    ("تا", "until"),
    ("پس از", "after"),
    ("قبل از", "before"),
    ("طبق", "per"),
    ("اجباری", "mandatory"),
    ("اختیاری", "optional"),
    ("بحرانی", "critical"),
    ("متوسط", "medium"),
    ("بالا", "high"),
    ("پایین", "low"),
    ("قدیم", "legacy"),
    ("قدیمی", "legacy"),
    ("واقعی", "real"),
    ("زنده", "live"),
    ("میدانی", "field"),
    ("میدان", "field"),
    ("ناوگان", "fleet"),
    ("ناوگان واقعی", "real fleet"),
    ("نامشخص", "unknown"),
    ("ناشناخته", "unknown"),
    ("جداگانه", "separately"),
    ("مجزا", "separate"),
    ("مجوز", "authorization"),
    ("ادعا نکنید", "do not claim"),
    ("ادعا", "claim"),
    ("لحظه‌ای", "peak"),
    ("قطع برق", "power outage"),
    ("توصیه می‌شود", "is recommended"),
    ("رزرو هستند", "are reserved"),
    ("ورودی‌تنها", "input-only"),
    ("استرپ", "strap"),
    ("بازگردانی", "restore"),
    ("نگهداری", "retention"),
    ("بازیابی", "recovery"),
    ("چرخان", "rotating"),
    ("پیش‌فرض", "default"),
    ("پیشنهادی", "recommended"),
    ("گام‌های پیشنهادی", "suggested steps"),
    ("گام", "step"),
    ("جمع‌آوری", "collection"),
    ("اندازه می‌گیرد", "measures"),
    ("اندازه‌گیری", "measurement"),
    ("دستگاه‌های", "devices"),
    ("دستگاه", "device"),
    ("تجهیز", "unit"),
    ("جلسه", "session"),
    ("پروفایل", "profile"),
    ("تولیدشده", "generated"),
    ("جداگانه", "separate"),
    ("چاپ نمی‌شود", "is not printed"),
    ("یک رجیستری", "one registry"),
    ("چهار بخشی", "four segments"),
    ("صریح", "explicit"),
    ("جدا از", "separate from"),
    ("آلارم", "alarm"),
    ("تغییر رمز", "password change"),
    ("دوره", "period"),
    ("شمارنده‌ها", "counters"),
    ("خروجی", "output"),
    ("ورودی", "input"),
    ("آدرس پایه", "base address"),
    ("اسلیو", "slave"),
    ("ماژول", "module"),
    ("ماژول‌ها", "modules"),
    ("هاب", "hub"),
    ("باندچ", "bench"),
    ("بوت", "boot"),
    ("پارتیشن", "partition"),
    ("تصویر", "image"),
    ("معتبر", "valid"),
    ("نامعتبر", "invalid"),
    ("کابل", "cable"),
    ("اتصال", "connection"),
    ("اتصال؛", "connection;"),
    ("لاگ", "log"),
    ("سریال", "serial"),
    ("ساعت", "clock"),
    ("فایروال", "firewall"),
    ("محدود به", "restricted to"),
    ("پورت‌های", "ports"),
    ("پورت", "port"),
    ("بازبینی", "review"),
    ("نمونه‌ای", "sample"),
    ("افزودن", "add"),
    ("دسترسی امن", "secure access"),
    ("تأیید", "approval"),
    ("خارج از محدوده", "out of scope"),
    ("مأموریت مستندسازی", "documentation mission"),
    ("حدس‌زده", "guessed"),
    ("کابل‌کشی", "wiring"),
    ("diagram", "diagram"),
    ("یکسان", "matching"),
    ("عملیاتی.", "operational."),
    ("اثبات", "proof"),
    ("هم‌راستا", "aligned"),
    ("سطح کاربری فارسی", "Persian UI level"),
    ("پس از استقرار staging", "after staging deployment"),
    ("اصلاح سخت‌افزار قبل تولید", "hardware fix before production"),
    ("رفتار", "behavior"),
    ("معوق |", "deferred |"),
    ("فیزیکی |", "physical |"),
    ("اختیاری |", "optional |"),
    ("امنیت/عملیات", "security/operations"),
    ("تولید", "production"),
    ("بازیابی `netMode`", "recovery of `netMode`"),
    ("پنجره reboot", "reboot window"),
    ("درحال reboot", "during reboot"),
    ("فلش هاب", "flash hub"),
    ("فرمان", "command"),
    ("زمان‌بندی", "timing"),
    ("روی باس", "on the bus"),
    ("در SLA", "within SLA"),
]

LINK_FIX = [
    ("_FA.md", "_EN.md"),
    ("README_FA.md", "README.md"),
    ("SERVER_REQUIREMENTS_FA.md", "SERVER_REQUIREMENTS_EN.md"),
]


def heuristic_en(fa: str) -> str:
    out = fa.translate(DIGITS)
    for src, dst in sorted(WORDS, key=lambda x: -len(x[0])):
        out = out.replace(src, dst)
    for src, dst in LINK_FIX:
        out = out.replace(src, dst)
    # leftover Persian punctuation
    out = out.replace("؛", ";").replace("،", ",").replace("ٔ", "")
    return out


def main() -> None:
    need = json.loads((TOOLS / "still_need_translate.json").read_text(encoding="utf-8"))
    from fa_en_line_translations import LINE_TRANSLATIONS  # noqa: WPS433

    extra: dict[str, str] = {}
    for fa in need:
        if fa in LINE_TRANSLATIONS:
            continue
        en = heuristic_en(fa)
        extra[fa] = en

    merged = {**LINE_TRANSLATIONS, **extra}
    still = [k for k, v in merged.items() if PERSIAN.search(v)]
    (TOOLS / "line_map_manual_en.json").write_text(
        json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (TOOLS / "heuristic_residual_count.txt").write_text(
        f"merged={len(merged)} still_persian_in_values={len(still)}\n", encoding="utf-8"
    )
    print(len(still), "lines still contain Persian after heuristic")


if __name__ == "__main__":
    main()