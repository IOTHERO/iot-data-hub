"""Rebuild all EN docs using generate_line_map + manual translations (no network)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from build_english_docs import (  # noqa: WPS433
    apply_phrases,
    build_bilingual_index,
    build_completion_report,
    en_path_for,
    has_persian,
    manual_historical_load_tests_en,
    persian_digits_to_western,
    translate_heading_h1,
)
from generate_line_map import translate_line  # noqa: WPS433

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "_tools"
SPECIAL = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"
README_FA = ROOT / "README_FA.md"
SKIP_REL = {
    "03_HARDWARE_PRODUCTS/products/TITI_HUB_GATEWAY_FA.md",
    "03_HARDWARE_PRODUCTS/products/TITI_RELAY8_8DO_FA.md",
    "03_HARDWARE_PRODUCTS/products/TITI_INPUT8_8DI_FA.md",
    "00_START_HERE/START_HERE_FA.md",
    "08_TESTING_AND_RESULTS/PHYSICAL_TEST_DEFERRED_REGISTER_FA.md",
    "09_LOAD_AND_PERFORMANCE/HISTORICAL_LOAD_TESTS_FA.md",
    "README_FA.md",
}


def load_manual() -> dict[str, str]:
    p = TOOLS / "line_map_manual_en.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def fix_links(text: str) -> str:
    text = text.replace("README_FA.md", "README.md")
    return re.sub(r"_FA\.md", "_EN.md", text)


def convert_file(fa: Path, manual: dict[str, str]) -> str:
    """Translate each FA line with phrase rules + line map (FA keys)."""
    raw = fa.read_text(encoding="utf-8")
    out_lines: list[str] = []
    for i, ln in enumerate(raw.splitlines()):
        stripped = ln.strip()
        if not stripped:
            out_lines.append(ln)
            continue
        mapped = translate_line(stripped, manual)
        mapped = apply_phrases(mapped)
        mapped = persian_digits_to_western(mapped)
        if i == 0 and mapped.startswith("# "):
            mapped = translate_heading_h1(mapped, fa, {})
        indent = ln[: len(ln) - len(ln.lstrip())]
        out_lines.append(indent + mapped if indent else mapped)
    text = fix_links("\n".join(out_lines))
    if raw.endswith("\n"):
        text += "\n"
    return text


def main() -> int:
    manual = load_manual()
    missing: list[tuple[Path, str]] = []
    for fa in sorted(ROOT.rglob("*_FA.md")):
        if fa.relative_to(ROOT).as_posix() in SKIP_REL:
            print(f"SKIP {fa.relative_to(ROOT)}")
            continue
        en = en_path_for(fa)
        try:
            if fa == SPECIAL:
                content = manual_historical_load_tests_en()
            else:
                content = convert_file(fa, manual)
            en.write_text(content, encoding="utf-8")
            if has_persian(content):
                missing.append((fa, "residual Persian"))
            print(f"{'WARN' if has_persian(content) else 'OK'} {fa.relative_to(ROOT)}")
        except Exception as exc:  # noqa: BLE001
            missing.append((fa, str(exc)))
            print(f"FAIL {fa.relative_to(ROOT)}: {exc}")

    build_bilingual_index()
    fa_count = len(list(ROOT.rglob("*_FA.md")))
    en_count = len(list(ROOT.rglob("*_EN.md")))
    build_completion_report(fa_count, en_count, missing)
    print(f"issues={len(missing)}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())