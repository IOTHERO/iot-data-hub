"""Translate remaining Persian lines inside *_EN.md / README.md."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from deep_translator import MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")
CACHE = ROOT / "_tools" / "line_map_en.partial.json"


def main() -> None:
    tr = MyMemoryTranslator(source="fa-IR", target="en-GB")
    cache: dict[str, str] = {}
    if CACHE.exists():
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    targets = list(ROOT.rglob("*_EN.md")) + [ROOT / "README.md"]
    for path in targets:
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        changed = False
        for i, line in enumerate(lines):
            if not PERSIAN.search(line):
                continue
            key = line.strip()
            if key in cache and not PERSIAN.search(cache[key]):
                lines[i] = cache[key]
                changed = True
                continue
            for attempt in range(6):
                try:
                    en = tr.translate(key)
                    cache[key] = en
                    lines[i] = en
                    changed = True
                    time.sleep(0.8)
                    break
                except Exception:
                    time.sleep(2.0 * (attempt + 1))
        if changed:
            text = "\n".join(lines)
            if path.read_text(encoding="utf-8").endswith("\n"):
                text += "\n"
            path.write_text(text, encoding="utf-8")
            print(f"fixed {path.relative_to(ROOT)}", flush=True)
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()