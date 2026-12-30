"""Overwrite every English sibling from *_FA.md (no skip on clean EN)."""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

from build_english_docs import (  # noqa: WPS433
    PERSIAN_RE,
    build_bilingual_index,
    build_completion_report,
    build_master_index_en,
    convert_fa_file,
    en_path_for,
    load_cache,
    manual_historical_load_tests_en,
    save_cache,
)

ROOT = Path(__file__).resolve().parents[1]
SPECIAL = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"
README_FA = ROOT / "README_FA.md"


def main() -> int:
    cache = load_cache()
    missing: list[tuple[Path, str]] = []
    fa_files = sorted(ROOT.rglob("*_FA.md"))

    for fa in fa_files:
        en = en_path_for(fa)
        try:
            if fa == SPECIAL:
                content = manual_historical_load_tests_en()
            else:
                content = convert_fa_file(fa, cache)
                time.sleep(1.2)
            en.parent.mkdir(parents=True, exist_ok=True)
            en.write_text(content, encoding="utf-8")
            if PERSIAN_RE.search(content):
                missing.append((fa, "residual Persian after translation"))
                print(f"WARN {fa.relative_to(ROOT)}", flush=True)
            else:
                print(f"OK {fa.relative_to(ROOT)}", flush=True)
        except Exception as exc:  # noqa: BLE001
            missing.append((fa, str(exc)))
            print(f"FAIL {fa.relative_to(ROOT)}: {exc}", flush=True)

    if README_FA.exists():
        readme_content = convert_fa_file(README_FA, cache)
        readme_content = readme_content.replace(
            "# مرکز راهنما و آزمون IOT HERO",
            "# IOT HERO Help and Test Center",
        )
        readme_content = re.sub(r"\*\*نسخه مستند:\*\*", "**Document version:**", readme_content)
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
        if PERSIAN_RE.search(readme_content):
            missing.append((README_FA, "residual Persian in README.md"))

    save_cache(cache)
    build_master_index_en()
    build_bilingual_index()
    fa_count = len(fa_files)
    en_count = len(list(ROOT.rglob("*_EN.md")))
    build_completion_report(fa_count, en_count, missing)
    print(f"Done FA={fa_count} EN={en_count} issues={len(missing)}", flush=True)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())