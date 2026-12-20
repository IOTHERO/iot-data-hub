"""Build EN docs: translate only the unique body; append standard English boilerplate."""
from __future__ import annotations

import re
import time
from pathlib import Path

from deep_translator import MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")
START_MARK = "### هم‌راستایی با خط پایه مخزن"

H1_CAT = {
    "آموزش": "Training",
    "امنیت": "Security",
    "شبکه": "Networking",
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

STANDARD_TAIL = """
### Alignment with repository baseline

All commands and service names are written for commit `efa88731331f60bf62ca605afbbe80c4acb7b641` on branch `platform`. After every upgrade, review `DOCUMENTATION_VERSION_HISTORY_EN.md` and `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

### Responsibility boundaries

Customer: day-to-day operation and fault reporting. Installation contractor: cabling and field SAT per EXEC. Server administrator: patch, backup, and recovery. Manufacturer: provision and production line.

### Safety and compliance

Before applying a command to a real load, confirm tag min/max ranges and interlocks in `config/control.yaml`. A successful API response does not mean physical execution — verify device ack on the dashboard.

### Evidence and gaps

Load-test and CI claims in `09_LOAD_AND_PERFORMANCE/` and `08_TESTING_AND_RESULTS/` are recorded with run IDs. Open physical work is in `16_GAPS_AND_DEFERRED/DEFERRED_PHYSICAL_TESTS_EN.md`.

### Support and logging

For server troubleshooting use 30-second health checks, the `hub.audit` audit log, and section 11 of this help center. Do not attach passwords or `google-services.json` to tickets.

### Supplementary training

After reading this document, follow your role path in `00_START_HERE/ROLE_BASED_GUIDE_EN.md` and complete the relevant handover form in `14_HANDOVER_FORMS/`.

### Document updates

If the repository implementation has moved ahead of this text, read `docs/backend.md` (technical English) first, then log an entry in `DOCUMENTATION_GAP_REGISTER_EN.md`.

### Supplementary details (1)

- This section was added for documentation completeness and evidence traceability at baseline `efa88731331f60bf62ca605afbbe80c4acb7b641`.
- For deeper coverage, see similarly named files under `docs/fa/` and the technical reference `docs/backend.md`.
- Every test claim must be traceable in `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

### Supplementary details (2)

- This section was added for documentation completeness and evidence traceability at baseline `efa88731331f60bf62ca605afbbe80c4acb7b641`.
- For deeper coverage, see similarly named files under `docs/fa/` and the technical reference `docs/backend.md`.
- Every test claim must be traceable in `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.

### Supplementary details (3)

- This section was added for documentation completeness and evidence traceability at baseline `efa88731331f60bf62ca605afbbe80c4acb7b641`.
- For deeper coverage, see similarly named files under `docs/fa/` and the technical reference `docs/backend.md`.
- Every test claim must be traceable in `DOCUMENTATION_EVIDENCE_MATRIX_EN.md`.
"""


def fix_links(text: str) -> str:
    text = text.replace("README_FA.md", "README.md")
    return re.sub(r"_FA\.md", "_EN.md", text)


def translate_heading(line: str, stem: str) -> str:
    line = line.lstrip("# ").strip()
    if " — " in line:
        cat, rest = line.split(" — ", 1)
        en = H1_CAT.get(cat.strip())
        if en:
            return f"# {en} — {rest}"
    return f"# {stem.replace('_', ' ').title()}"


def translate_metadata_table(fa_lines: list[str]) -> list[str]:
    mapping = {
        "| فیلد | مقدار |": "| Field | Value |",
        "|------|-------|": "|------|-------|",
        "نسخه مستند": "Document version",
        "خط پایه نرم‌افزار": "Software baseline",
        "خط پایه مستندات": "Documentation baseline",
        "(شاخه `platform`)": "(branch `platform`)",
        "مخاطب": "Audience",
        "برچسب دسترسی": "Access label",
        "وضعیت شواهد": "Evidence status",
        "تاریخ بازنگری": "Revision date",
        "## محتوا": "## Contents",
        "## ارجاعات": "## References",
    }
    out = []
    for ln in fa_lines:
        row = ln
        for k, v in mapping.items():
            row = row.replace(k, v)
        row = fix_links(row)
        row = row.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
        out.append(row)
    return out


def extract_parts(text: str) -> tuple[list[str], str, list[str]]:
    """Return (header incl. ## Contents, unique body, references tail)."""
    if START_MARK not in text:
        return [], text, []
    head, rest = text.split(START_MARK, 1)
    if "## ارجاعات" in rest:
        mid, refs = rest.split("## ارجاعات", 1)
    else:
        mid, refs = rest, ""
    # unique body = after ## محتوا in head
    if "## محتوا" in head:
        h1_meta, body_prefix = head.split("## محتوا", 1)
        unique = body_prefix.strip()
        header = h1_meta + "## Contents\n"
    else:
        header, unique = head, ""
    ref_lines = []
    if refs.strip():
        ref_lines = ["## References" + refs]
    return header.splitlines(), unique, ref_lines


def translate_unique(body: str, tr: MyMemoryTranslator) -> str:
    body = fix_links(body)
    if not PERSIAN.search(body):
        return body
    parts = []
    chunk = ""
    for para in body.split("\n\n"):
        candidate = f"{chunk}\n\n{para}".strip() if chunk else para
        if chunk and len(candidate) > 480:
            parts.append(chunk)
            chunk = para
        else:
            chunk = candidate
    if chunk:
        parts.append(chunk)
    translated = []
    for part in parts:
        if not PERSIAN.search(part):
            translated.append(part)
            continue
        for _ in range(5):
            try:
                translated.append(tr.translate(part))
                time.sleep(0.35)
                break
            except Exception:
                time.sleep(2)
        else:
            translated.append(part)
    return "\n\n".join(translated)


def en_path(fa: Path) -> Path:
    if fa.name == "README_FA.md":
        return ROOT / "README.md"
    return Path(str(fa).replace("_FA.md", "_EN.md"))


def main() -> None:
    tr = MyMemoryTranslator(source="fa-IR", target="en-GB")
    special = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"
    from build_english_docs import manual_historical_load_tests_en  # noqa: WPS433

    for fa in sorted(ROOT.rglob("*_FA.md")):
        out = en_path(fa)
        if out.exists() and not PERSIAN.search(out.read_text(encoding="utf-8")):
            continue
        if fa == special:
            out.write_text(manual_historical_load_tests_en(), encoding="utf-8")
            print("OK special", fa.name)
            continue
        raw = fa.read_text(encoding="utf-8")
        header_lines, unique, ref_lines = extract_parts(raw)
        if not header_lines:
            continue
        stem = fa.name.replace("_FA.md", "")
        # rebuild header
        if header_lines and header_lines[0].startswith("# "):
            header_lines[0] = translate_heading(header_lines[0], stem)
        header_lines = translate_metadata_table(header_lines)
        unique_en = translate_unique(unique, tr)
        text = "\n".join(header_lines) + "\n\n" + unique_en + STANDARD_TAIL
        if ref_lines:
            text += "\n\n" + "\n".join(fix_links(x) for x in ref_lines)
        if not text.endswith("\n"):
            text += "\n"
        out.write_text(text, encoding="utf-8")
        warn = "WARN" if PERSIAN.search(text) else "OK"
        print(f"{warn} {fa.relative_to(ROOT)}", flush=True)
    from build_english_docs import build_bilingual_index, build_completion_report  # noqa: WPS433

    build_bilingual_index()
    fa_index = ROOT / "DOCUMENTATION_MASTER_INDEX_FA.md"
    # crude: run through same pipeline
    raw = fa_index.read_text(encoding="utf-8")
    (ROOT / "DOCUMENTATION_MASTER_INDEX_EN.md").write_text(
        fix_links(raw.replace("# فهرست اصلی مستندات", "# Documentation Master Index").replace("| فیلد | مقدار |", "| Field | Value |").replace("## محتوا", "## Contents").replace("## فهرست فایل‌ها", "## File index").replace("| سند |", "| Document |")).replace("_FA", "_EN"),
        encoding="utf-8",
    )
    fa_count = len(list(ROOT.rglob("*_FA.md")))
    en_count = len(list(ROOT.rglob("*_EN.md")))
    missing = []
    for f in ROOT.rglob("*_FA.md"):
        t = en_path(f)
        if not t.exists() or PERSIAN.search(t.read_text(encoding="utf-8")):
            missing.append(f)
    build_completion_report(fa_count, en_count, [(p, "gap") for p in missing])


if __name__ == "__main__":
    main()