"""Apply phrase dictionary + line_map cache to all EN markdown files."""
from __future__ import annotations

import json
import re
from pathlib import Path

from build_english_docs import PHRASES, fix_links, apply_phrases  # noqa: WPS433

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")
MAP = ROOT / "_tools" / "line_map_en.partial.json"


def main() -> None:
    line_map: dict[str, str] = {}
    if MAP.exists():
        line_map = json.loads(MAP.read_text(encoding="utf-8"))
    targets = list(ROOT.rglob("*_EN.md")) + [ROOT / "README.md"]
    for path in targets:
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        new_lines = []
        for line in lines:
            s = line.strip()
            if s in line_map and not PERSIAN.search(line_map[s]):
                new_lines.append(line_map[s])
            else:
                new_lines.append(apply_phrases(fix_links(line)))
        text = "\n".join(new_lines)
        text = apply_phrases(fix_links(text))
        if path.read_text(encoding="utf-8").endswith("\n"):
            text += "\n"
        path.write_text(text, encoding="utf-8")
    pers = sum(
        1
        for p in targets
        if p.exists() and PERSIAN.search(p.read_text(encoding="utf-8"))
    )
    print("files_with_persian", pers)


if __name__ == "__main__":
    main()