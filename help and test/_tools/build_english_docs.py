"""One-shot generator: Persian *_FA.md -> English *_EN.md under help and test/."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from pathlib import Path

from deep_translator import GoogleTranslator, MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
FA_SUFFIX = "_FA.md"
EN_SUFFIX = "_EN.md"
CACHE_FILE = ROOT / "_tools" / ".translation_cache.json"

PERSIAN_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")
FENCE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)

# Whole-line / phrase replacements (longest first applied in a loop)
PHRASES: list[tuple[str, str]] = [
    ("| فیلد | مقدار |", "| Field | Value |"),
    ("|------|-------|", "|------|-------|"),
    ("## محتوا", "## Contents"),
    ("## ارجاعات", "## References"),
    ("## فهرست فایل‌ها", "## File index"),
    ("| سند |", "| Document |"),
    ("نسخه مستند", "Document version"),
    ("خط پایه نرم‌افزار", "Software baseline"),
    ("خط پایه مستندات", "Documentation baseline"),
    ("شاخه `platform`", "branch `platform`"),
    ("(شاخه `platform`)", "(branch `platform`)"),
    ("مخاطب", "Audience"),
    ("برچسب دسترسی", "Access label"),
    ("وضعیت شواهد", "Evidence status"),
    ("تاریخ بازنگری", "Revision date"),
    ("شروع از اینجا — IOT HERO", "Start Here — IOT HERO"),
    ("فهرست اصلی مستندات", "Documentation Master Index"),
    ("مرجع واحد فارسی IOT HERO — پوشه `help and test/`.", "Single English reference for IOT HERO — folder `help and test/`."),
    ("### هم‌راستایی با خط پایه مخزن", "### Alignment with repository baseline"),
    (
        "تمام دستورها و نام سرویس‌ها برای commit `efa88731331f60bf62ca605afbbe80c4acb7b641` روی شاخه `platform` نوشته شده‌اند. پس از هر ارتقا، `DOCUMENTATION_VERSION_HISTORY_FA.md` و `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` را بازبینی کنید.",
        "All commands and service names are written for commit `efa88731331f60bf62ca605afbbe80c4acb7b641` on branch `platform`. After every upgrade, review `DOCUMENTATION_VERSION_HISTORY_EN.md` and `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.",
    ),
    ("### مرز مسئولیت", "### Responsibility boundaries"),
    (
        "مشتری: بهره‌برداری روزمره و گزارش خرابی. پیمانکار نصب: کابل‌کشی و SAT میدانی طبق EXEC. مدیر سرور: patch، backup و بازیابی. سازنده: provision و خط تولید.",
        "Customer: day-to-day operation and fault reporting. Installation contractor: cabling and field SAT per EXEC. Server administrator: patch, backup, and recovery. Manufacturer: provision and production line.",
    ),
    ("### ایمنی و انطباق", "### Safety and compliance"),
    (
        "قبل از اعمال فرمان روی بار واقعی، محدوده min/max تگ و interlock در `config/control.yaml` را تأیید کنید. API موفق به‌معنای اجرای فیزیکی نیست — ack دستگاه را در داشبورد ببینید.",
        "Before applying a command to a real load, confirm tag min/max ranges and interlocks in `config/control.yaml`. A successful API response does not mean physical execution — verify device ack on the dashboard.",
    ),
    ("### شواهد و شکاف", "### Evidence and gaps"),
    (
        "ادعاهای آزمون بار و CI در `09_LOAD_AND_PERFORMANCE/` و `08_TESTING_AND_RESULTS/` با شناسه run ثبت شده‌اند. کار فیزیکی باز در `16_GAPS_AND_DEFERRED/DEFERRED_PHYSICAL_TESTS_FA.md`.",
        "Load-test and CI claims in `09_LOAD_AND_PERFORMANCE/` and `08_TESTING_AND_RESULTS/` are recorded with run IDs. Open physical work is in `16_GAPS_AND_DEFERRED/DEFERRED_PHYSICAL_TESTS_EN.md`.",
    ),
    ("### پشتیبانی و لاگ", "### Support and logging"),
    (
        "برای عیب‌یابی سرور از health هر ۳۰ ثانیه، لاگ audit `hub.audit` و بخش ۱۱ این مرکز استفاده کنید. بدون export رمز یا `google-services.json` به تیکت.",
        "For server troubleshooting use 30-second health checks, the `hub.audit` audit log, and section 11 of this help center. Do not attach passwords or `google-services.json` to tickets.",
    ),
    ("### آموزش تکمیلی", "### Supplementary training"),
    (
        "پس از مطالعه این سند، مسیر نقش خود را در `00_START_HERE/ROLE_BASED_GUIDE_FA.md` دنبال کنید و فرم تحویل مربوطه در `14_HANDOVER_FORMS/` را پر کنید.",
        "After reading this document, follow your role path in `00_START_HERE/ROLE_BASED_GUIDE_EN.md` and complete the relevant handover form in `14_HANDOVER_FORMS/`.",
    ),
    ("### به‌روزرسانی مستند", "### Document updates"),
    (
        "اگر پیاده‌سازی در مخزن جلوتر از این متن رفت، ابتدا `docs/backend.md` (انگلیسی فنی) را ببینید، سپس یک ورودی در `DOCUMENTATION_GAP_REGISTER_FA.md` ثبت کنید.",
        "If the repository implementation has moved ahead of this text, read `docs/backend.md` (technical English) first, then log an entry in `DOCUMENTATION_GAP_REGISTER_EN.md`.",
    ),
    (
        "- این بخش برای کامل بودن راهنمای فارسی و ردیابی شواهد در خط پایه `efa88731331f60bf62ca605afbbe80c4acb7b641` اضافه شده است.",
        "- This section was added for documentation completeness and evidence traceability at baseline `efa88731331f60bf62ca605afbbe80c4acb7b641`.",
    ),
    (
        "- برای عمیق‌تر شدن موضوع، فایل‌های هم‌نام در `docs/fa/` و مرجع فنی `docs/backend.md` را ببینید.",
        "- For deeper coverage, see similarly named files under `docs/fa/` and the technical reference `docs/backend.md`.",
    ),
    (
        "- هر ادعای آزمون باید در `DOCUMENTATION_EVIDENCE_MATRIX_FA.md` قابل ردیابی باشد.",
        "- Every test claim must be traceable in `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.",
    ),
    ("رمز عبور در این فرم درج نشود — تحویل از مسیر امن سازمان.", "Do not enter passwords on this form — deliver credentials through your organization's secure channel."),
    ("همه نقش‌ها", "All roles"),
    ("همه", "Everyone"),
    ("پشتیبانی", "Support"),
    ("عیب‌یابی —", "Troubleshooting —"),
    ("فرم تحویل —", "Handover form —"),
    ("راهنمای محصول —", "Product guide —"),
    ("تاریخچه آزمون بار (Load Test)", "Historical load tests (load test)"),
    ("### تعریف ابزار", "### Tool definition"),
    ("### شواهد CI — Run 50011255058", "### CI evidence — Run 50011255058"),
    ("### محدودیت‌های شناخته‌شده", "### Known limitations"),
    ("### آستانه‌های PASS در ابزار (مرجع کد)", "### PASS thresholds in the tool (code reference)"),
    ("### آزمون محلی نمونه (Phase 8.8)", "### Sample local test (Phase 8.8)"),
    ("شناسه GitHub Actions", "GitHub Actions run ID"),
    ("Commit آزمون", "Test commit"),
    ("نتیجه Workflow", "Workflow result"),
    ("دستور (از `.github/workflows/ci.yml`)", "Command (from `.github/workflows/ci.yml`)"),
    ("محیط", "Environment"),
    ("| موضوع | وضعیت |", "| Topic | Status |"),
    ("|--------|--------|", "|--------|--------|"),
    ("| مورد | تعداد |", "| Item | Count |"),
    ("|------|------:|", "|------|------:|"),
    ("| مورد | مقدار |", "| Item | Value |"),
    ("|------|--------|", "|------|--------|"),
    ("| حوزه | پوشش |", "| Domain | Coverage |"),
    ("|------|--------|", "|------|--------|"),
    ("| منبع | نتیجه |", "| Source | Result |"),
    ("|------|--------|", "|------|--------|"),
    ("| مورد | تکمیل (✓) | یادداشت |", "| Item | Done (✓) | Notes |"),
    ("|------|----------|---------|", "|------|----------|---------|"),
    ("اطلاعات سایت", "Site information"),
    ("مسئول طرف مشتری", "Customer contact"),
    ("مسئول پیمانکار", "Contractor contact"),
    ("تاریخ", "Date"),
    ("امضا", "Signature"),
]

SECTION_TITLE_PREFIX = {
    "عیب‌یابی": "Troubleshooting",
    "فرم تحویل": "Handover form",
    "راهنمای محصول": "Product guide",
    "شروع از اینجا": "Start here",
    "تاریخچه آزمون بار": "Historical load tests",
    "گزارش تکمیل مرکز راهنما و آزمون": "Help and test center completion report",
}


def load_cache() -> dict[str, str]:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict[str, str]) -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")


def has_persian(text: str) -> bool:
    return bool(PERSIAN_RE.search(text))


def apply_phrases(text: str) -> str:
    for fa, en in sorted(PHRASES, key=lambda p: -len(p[0])):
        text = text.replace(fa, en)
    return text


def fix_links(text: str) -> str:
    text = text.replace("README_FA.md", "README.md")
    text = re.sub(r"_FA\.md", "_EN.md", text)
    text = re.sub(r"\(شاخه `platform`\)", "(branch `platform`)", text)
    text = text.replace("شاخه `platform`", "branch `platform`")
    return text


def persian_digits_to_western(s: str) -> str:
    trans = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    return s.translate(trans)


def protect_fences(text: str) -> tuple[str, dict[str, str]]:
    placeholders: dict[str, str] = {}

    def _repl(match: re.Match[str]) -> str:
        key = f"⟦F{len(placeholders)}⟧"
        placeholders[key] = match.group(0)
        return key

    return FENCE_RE.sub(_repl, text), placeholders


def restore_fences(text: str, placeholders: dict[str, str]) -> str:
    for key, value in placeholders.items():
        text = text.replace(key, value)
    return text


def safe_machine_translate(chunk: str, cache: dict[str, str]) -> str:
    if not has_persian(chunk):
        return chunk
    digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
    if digest in cache:
        return cache[digest]
    backends = (
        lambda: GoogleTranslator(source="fa", target="en"),
        lambda: MyMemoryTranslator(source="fa-IR", target="en-GB"),
    )
    for factory in backends:
        for attempt in range(8):
            try:
                en = factory().translate(chunk)
                cache[digest] = en
                time.sleep(0.25)
                return en
            except Exception as exc:
                msg = str(exc).lower()
                if "too many requests" in msg or "429" in msg:
                    time.sleep(min(90.0, 6.0 * (attempt + 1)))
                else:
                    time.sleep(2.0 * (attempt + 1))
    cache[digest] = chunk
    return chunk


def translate_remaining_persian(text: str, cache: dict[str, str]) -> str:
    protected, placeholders = protect_fences(text)
    if not has_persian(protected):
        return text
    translated = safe_machine_translate(protected, cache)
    return restore_fences(translated, placeholders)


def stem_to_title(stem: str) -> str:
    return stem.replace("_", " ").strip().title()


def translate_heading_h1(title_fa: str, path: Path, cache: dict[str, str]) -> str:
    title_fa = title_fa.lstrip("# ").strip()
    for fa_prefix, en_prefix in SECTION_TITLE_PREFIX.items():
        if title_fa.startswith(fa_prefix):
            rest = title_fa[len(fa_prefix) :].lstrip(" —-")
            if rest and not has_persian(rest):
                return f"# {en_prefix} — {rest}"
            break
    if not has_persian(title_fa):
        return f"# {title_fa}"
    stem = path.name.replace("_FA.md", "")
    fallback = stem_to_title(stem)
    return f"# {fallback}"


def convert_fa_file(path: Path, cache: dict[str, str]) -> str:
    raw = path.read_text(encoding="utf-8")
    text = apply_phrases(raw)
    text = fix_links(text)
    text = re.sub(r"### جزئیات تکمیلی \((\d+)\)", r"### Supplementary details (\1)", text)
    text = persian_digits_to_western(text)
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        lines[0] = translate_heading_h1(lines[0], path, cache)
    text = "\n".join(lines)
    text = translate_remaining_persian(text, cache)
    text = apply_phrases(text)
    text = fix_links(text)
    if raw.endswith("\n") and not text.endswith("\n"):
        text += "\n"
    return text


def manual_historical_load_tests_en() -> str:
    return """# Historical load tests (load test)

| Field | Value |
|------|-------|
| Document version | 1.0.1 |
| Documentation baseline | `efa88731331f60bf62ca605afbbe80c4acb7b641` |
| Audience | System engineer, software architect |
| Access label | ENGINEERING |
| Evidence status | TEST VERIFIED (CI) / ESTIMATE (production capacity) |
| Revision date | 1404/09/29 |

## Contents

### Tool definition

`hub-loadtest` (`simulators/loadtest.py`, entry point `hub-loadtest`) measures load with **simulated devices** (Modbus TCP, MQTT, OPC UA) against the **same real software hub** and PostgreSQL. This test is **not** a physical device or a real MQTT session with 200 field units; it is 200 **generated YAML profiles** with separate connections.

### CI evidence — Run 50011255058

| Field | Value |
|------|--------|
| GitHub Actions run ID | [50011255058](https://github.com/IOTHERO/iot-data-hub/actions/runs/50011255058) |
| Test commit | `dd3563b97d5b71ce8b4d4fefa9d9de0ba262ce63` |
| Workflow result | **success** (lint, test ubuntu/windows, **loadtest**, docker, package) |
| Command (from `.github/workflows/ci.yml`) | `python -m simulators.loadtest --devices 200 --tags 20 --seconds 120 --warmup 30 --json loadtest.json` |
| Environment | `windows-latest`, database `hub_loadtest` on the runner PostgreSQL service |

**Semantics:**

- **200** = number of **simulated** devices in the generated configuration (`--devices 200`)
- **20** = tags per device (`--tags 20`)
- **120 s** = measurement duration after warmup; **warmup 30 s**
- JSON output is stored as artifact `loadtest` (not in the local tree unless you download the artifact)

Acceptance report: `docs/mobile/PHASE_8_10_ACCEPTANCE_REPORT.md` — the phrase “200×20, 120 s, PASS” refers to this job.

### Known limitations

| Topic | Status |
|--------|--------|
| 1000-device load (GAP-B-07) | Historical target; **re-test** after optimization — SW-02 |
| Loadtest on GHA Windows with embedded pg | In Phase 8.8 sometimes `initdb Permission denied` — job table follows the Postgres service |
| Real factory capacity | **ESTIMATE** — do not claim capacity without benchmarking on the customer's target hardware |

### PASS thresholds in the tool (code reference)

`Limits` class in `simulators/loadtest.py`: online ratio ≥ 0.99, staleness, event-loop lag p99, DB write buffer, and history query p95. Numeric detail per run is authoritative only in that run's JSON file.

### Sample local test (Phase 8.8)

On a development workstation: `simulators.loadtest --devices 5 --tags 3 --seconds 8` with a separate pg path — **PASS** (not a substitute for CI 200×20).

## References

- `docs/mobile/PHASE_8_8_ACCEPTANCE_REPORT.md`
- `docs/mobile/PHASE_8_10_ACCEPTANCE_REPORT.md`
- `.github/workflows/ci.yml` job `loadtest`
- `09_LOAD_AND_PERFORMANCE/FUTURE_LOAD_TEST_PLAN_EN.md`
"""


def en_path_for(fa: Path) -> Path:
    if fa.name == "README_FA.md":
        return ROOT / "README.md"
    return Path(str(fa).replace(FA_SUFFIX, EN_SUFFIX))


def needs_regeneration(fa: Path, en: Path) -> bool:
    if not en.exists():
        return True
    try:
        return has_persian(en.read_text(encoding="utf-8"))
    except OSError:
        return True


def build_all() -> tuple[list[Path], list[tuple[Path, str]]]:
    cache = load_cache()
    fa_files = sorted(ROOT.rglob("*_FA.md"))
    missing: list[tuple[Path, str]] = []
    written: list[Path] = []

    special = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"

    readme_fa = ROOT / "README_FA.md"
    for fa in fa_files:
        en = en_path_for(fa)
        if not needs_regeneration(fa, en):
            continue
        try:
            if fa == special:
                content = manual_historical_load_tests_en()
            else:
                content = convert_fa_file(fa, cache)
                time.sleep(2.5)
            en.write_text(content, encoding="utf-8")
            written.append(en)
            persian_left = has_persian(content)
            print(f"{'WARN' if persian_left else 'OK'} {fa.relative_to(ROOT)}", flush=True)
            if persian_left:
                missing.append((fa, "residual Persian after translation"))
        except Exception as exc:  # noqa: BLE001
            missing.append((fa, str(exc)))
            print(f"FAIL {fa.relative_to(ROOT)}: {exc}", flush=True)

    # README.md from README_FA.md
    if readme_fa.exists() and needs_regeneration(readme_fa, ROOT / "README.md"):
        readme_content = convert_fa_file(readme_fa, cache)
        readme_content = readme_content.replace("# مرکز راهنما و آزمون IOT HERO", "# IOT HERO Help and Test Center")
        readme_content = re.sub(
            r"\*\*نسخه مستند:\*\*",
            "**Document version:**",
            readme_content,
        )
        readme_content = re.sub(
            r"\*\*خط پایه نرم‌افزار:\*\*",
            "**Software baseline:**",
            readme_content,
        )
        readme_content = re.sub(
            r"\*\*وضعیت پیاده‌سازی نرم‌افزار:\*\*",
            "**Software implementation status:**",
            readme_content,
        )
        (ROOT / "README.md").write_text(readme_content, encoding="utf-8")
        written.append(ROOT / "README.md")

    save_cache(cache)
    return written, missing


def topic_from_path(rel: str) -> str:
    name = Path(rel).stem.replace("_FA", "").replace("_EN", "")
    return name.replace("_", " ").title()


def build_master_index_en() -> None:
    fa_index = ROOT / "DOCUMENTATION_MASTER_INDEX_FA.md"
    cache = load_cache()
    body = convert_fa_file(fa_index, cache)
    body = body.replace("# Documentation Master Index", "# Documentation Master Index", 1)
    if not body.startswith("# Documentation Master Index"):
        body = "# Documentation Master Index\n" + body.split("\n", 1)[-1]
    save_cache(cache)
    (ROOT / "DOCUMENTATION_MASTER_INDEX_EN.md").write_text(body, encoding="utf-8")


def build_bilingual_index() -> None:
    fa_files = sorted(ROOT.rglob("*_FA.md"))
    rows: list[str] = [
        "# Bilingual documentation index",
        "",
        "| Section | Persian path | English path | Topic |",
        "|---------|--------------|--------------|-------|",
    ]
    for fa in fa_files:
        rel_fa = fa.relative_to(ROOT).as_posix()
        if fa.name == "README_FA.md":
            rel_en = "README.md"
        else:
            rel_en = rel_fa.replace("_FA.md", "_EN.md")
        section = rel_fa.split("/")[0] if "/" in rel_fa else "(root)"
        topic = topic_from_path(rel_fa)
        rows.append(f"| {section} | `{rel_fa}` | `{rel_en}` | {topic} |")
    (ROOT / "DOCUMENTATION_MASTER_INDEX_BILINGUAL.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def build_completion_report(fa_count: int, en_count: int, missing: list) -> None:
    lines = [
        "# Bilingual documentation completion report",
        "",
        f"**Generated:** 2026-12-20",
        f"**Root:** `help and test/`",
        "",
        "## Counts",
        "",
        "| Metric | Count |",
        "|--------|------:|",
        f"| Persian `*_FA.md` files | {fa_count} |",
        f"| English `*_EN.md` files (excl. README) | {en_count - (1 if (ROOT / 'README.md').exists() else 0)} |",
        f"| English `README.md` | {1 if (ROOT / 'README.md').exists() else 0} |",
        f"| Master indexes (EN + bilingual) | 2 |",
        "",
        "## Pairing status",
        "",
    ]
    if missing:
        lines.append(f"**Failures during generation:** {len(missing)}")
        for p, err in missing:
            lines.append(f"- `{p.relative_to(ROOT)}`: {err}")
    else:
        lines.append("All `*_FA.md` files have a sibling `*_EN.md` under the same folder.")
    gaps: list[str] = []
    for fa in sorted(ROOT.rglob("*_FA.md")):
        if fa.name == "README_FA.md":
            en = ROOT / "README.md"
        else:
            en = Path(str(fa).replace("_FA.md", "_EN.md"))
        if not en.exists():
            gaps.append(fa.relative_to(ROOT).as_posix())
    if gaps:
        lines.extend(["", "## Missing English siblings", ""])
        for g in gaps:
            lines.append(f"- `{g}` → missing `_EN` pair")
    else:
        lines.extend(["", "## Missing English siblings", "", "None identified.", ""])
    lines.extend(
        [
            "## Notes",
            "",
            "- Persian sources were not modified.",
            "- `HISTORICAL_LOAD_TESTS_EN.md` preserves CI run **50011255058** details manually.",
            "- Product guides: `TITI_HUB_GATEWAY_EN.md`, `TITI_RELAY8_8DO_EN.md`, `TITI_INPUT8_8DI_EN.md`.",
            "- Status tokens (VERIFIED, DEFERRED, etc.) remain in English in both languages.",
            "",
        ]
    )
    (ROOT / "BILINGUAL_DOCUMENTATION_COMPLETION_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    written, missing = build_all()
    build_master_index_en()
    build_bilingual_index()
    fa_count = len(list(ROOT.rglob("*_FA.md")))
    en_count = len(list(ROOT.rglob("*_EN.md")))
    build_completion_report(fa_count, en_count, missing)
    print(f"FA files: {fa_count}, EN files: {en_count}, failures: {len(missing)}")
    for p, err in missing:
        print(f"FAIL {p}: {err}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())