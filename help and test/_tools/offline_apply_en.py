"""Apply line_map_en.json to all *_FA.md -> *_EN.md without external APIs."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "_tools" / "line_map_en.json"
PERSIAN = re.compile(r"[\u0600-\u06FF]")


def fix_links(text: str) -> str:
    text = text.replace("README_FA.md", "README.md")
    return re.sub(r"_FA\.md", "_EN.md", text)


def apply_map_line(line: str, mapping: dict[str, str]) -> str:
    stripped = line.strip()
    if stripped in mapping:
        mapped = mapping[stripped]
        if line.startswith(" ") and not mapped.startswith(" "):
            return line[: len(line) - len(line.lstrip())] + mapped
        return mapped
    return fix_links(line)


def convert_file(fa: Path, mapping: dict[str, str]) -> str:
    lines = fa.read_text(encoding="utf-8").splitlines()
    out = [apply_map_line(ln, mapping) for ln in lines]
    text = "\n".join(out)
    text = fix_links(text)
    if fa.read_text(encoding="utf-8").endswith("\n"):
        text += "\n"
    return text


def en_target(fa: Path) -> Path:
    if fa.name == "README_FA.md":
        return ROOT / "README.md"
    return Path(str(fa).replace("_FA.md", "_EN.md"))


def main() -> None:
    mapping = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    manual = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"
    from build_english_docs import manual_historical_load_tests_en  # noqa: WPS433

    for fa in sorted(ROOT.rglob("*_FA.md")):
        en = en_target(fa)
        if fa == manual:
            en.write_text(manual_historical_load_tests_en(), encoding="utf-8")
            continue
        en.write_text(convert_file(fa, mapping), encoding="utf-8")
    # master index + reports via build_english_docs helpers
    from build_english_docs import (  # noqa: WPS433
        build_bilingual_index,
        build_completion_report,
    )

    build_bilingual_index()
    fa_count = len(list(ROOT.rglob("*_FA.md")))
    en_count = len(list(ROOT.rglob("*_EN.md")))
    missing = []
    for fa in ROOT.rglob("*_FA.md"):
        t = en_target(fa)
        if not t.exists() or PERSIAN.search(t.read_text(encoding="utf-8")):
            missing.append(fa)
    build_completion_report(fa_count, en_count, [(p, "residual Persian") for p in missing])
    # EN master index from FA
    fa_index = ROOT / "DOCUMENTATION_MASTER_INDEX_FA.md"
    (ROOT / "DOCUMENTATION_MASTER_INDEX_EN.md").write_text(
        convert_file(fa_index, mapping), encoding="utf-8"
    )
    print("FA", fa_count, "EN", en_count, "issues", len(missing))


if __name__ == "__main__":
    main()