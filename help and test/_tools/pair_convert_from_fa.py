"""Convert each *_FA.md to English sibling line-by-line (phrases + rules + MT cache)."""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from build_english_docs import (  # noqa: WPS433
    PERSIAN_RE,
    apply_phrases,
    build_bilingual_index,
    build_completion_report,
    en_path_for,
    fix_links,
    has_persian,
    load_cache,
    manual_historical_load_tests_en,
    persian_digits_to_western,
    save_cache,
    translate_heading_h1,
)
from generate_line_map import translate_line  # noqa: WPS433

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "_tools" / "line_map_en.json"
SPECIAL = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"
README_FA = ROOT / "README_FA.md"
LINE_MT_MAX = 450


def indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def machine_line(line: str, cache: dict[str, str]) -> str:
    from build_english_docs import safe_machine_translate  # noqa: WPS433

    stripped = line.strip()
    if not stripped or not has_persian(stripped):
        return line
    if len(stripped) > LINE_MT_MAX:
        protected = stripped
        en = safe_machine_translate(protected, cache)
    else:
        en = safe_machine_translate(stripped, cache)
    if en == stripped:
        return line
    return indent_of(line) + en


def convert_line(
    line: str,
    cache: dict[str, str],
    mapping: dict[str, str],
    *,
    is_h1: bool,
    fa_path: Path,
) -> str:
    stripped = line.strip()
    if stripped in mapping and not has_persian(mapping[stripped]):
        mapped = mapping[stripped]
        return indent_of(line) + mapped if line.startswith(" ") else mapped
    raw = line
    line = apply_phrases(line)
    line = fix_links(line)
    line = translate_line(line)
    line = persian_digits_to_western(line)
    if is_h1 and line.startswith("# "):
        return translate_heading_h1(line, fa_path, cache)
    if has_persian(line):
        line = machine_line(line, cache)
    if line != raw and not line.endswith("\n"):
        return line
    return line


def convert_file(fa: Path, cache: dict[str, str], mapping: dict[str, str]) -> str:
    lines = fa.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    for i, ln in enumerate(lines):
        out.append(
            convert_line(
                ln,
                cache,
                mapping,
                is_h1=(i == 0 and ln.startswith("# ")),
                fa_path=fa,
            )
        )
        if has_persian(out[-1]):
            time.sleep(0.15)
    text = "\n".join(out)
    text = apply_phrases(text)
    text = fix_links(text)
    if fa.read_text(encoding="utf-8").endswith("\n"):
        text += "\n"
    return text


def build_master_index_en(cache: dict[str, str], mapping: dict[str, str]) -> None:
    fa_index = ROOT / "DOCUMENTATION_MASTER_INDEX_FA.md"
    body = convert_file(fa_index, cache, mapping)
    if not body.startswith("# Documentation Master Index"):
        body = "# Documentation Master Index\n\n" + body.split("\n", 1)[-1]
    (ROOT / "DOCUMENTATION_MASTER_INDEX_EN.md").write_text(body, encoding="utf-8")


def main() -> int:
    cache = load_cache()
    mapping = json.loads(MAP_PATH.read_text(encoding="utf-8")) if MAP_PATH.exists() else {}
    missing: list[tuple[Path, str]] = []
    for fa in sorted(ROOT.rglob("*_FA.md")):
        en = en_path_for(fa)
        try:
            if fa == SPECIAL:
                content = manual_historical_load_tests_en()
            else:
                content = convert_file(fa, cache, mapping)
            en.write_text(content, encoding="utf-8")
            if has_persian(content):
                missing.append((fa, "residual Persian"))
                print(f"WARN {fa.relative_to(ROOT)}", flush=True)
            else:
                print(f"OK {fa.relative_to(ROOT)}", flush=True)
        except Exception as exc:  # noqa: BLE001
            missing.append((fa, str(exc)))
            print(f"FAIL {fa.relative_to(ROOT)}: {exc}", flush=True)
        if len(cache) % 40 == 0:
            save_cache(cache)

    if README_FA.exists():
        readme = convert_file(README_FA, cache, mapping)
        readme = readme.replace(
            "# مرکز راهنما و آزمون IOT HERO",
            "# IOT HERO Help and Test Center",
        )
        readme = re.sub(r"\*\*نسخه مستند:\*\*", "**Document version:**", readme)
        readme = re.sub(r"\*\*خط پایه نرم‌افزار:\*\*", "**Software baseline:**", readme)
        readme = re.sub(
            r"\*\*وضعیت پیاده‌سازی نرم‌افزار:\*\*",
            "**Software implementation status:**",
            readme,
        )
        (ROOT / "README.md").write_text(readme, encoding="utf-8")
        if has_persian(readme):
            missing.append((README_FA, "residual Persian in README.md"))

    save_cache(cache)
    build_master_index_en(cache, mapping)
    build_bilingual_index()
    fa_count = len(list(ROOT.rglob("*_FA.md")))
    en_count = len(list(ROOT.rglob("*_EN.md")))
    build_completion_report(fa_count, en_count, missing)
    print(f"Done issues={len(missing)}", flush=True)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())