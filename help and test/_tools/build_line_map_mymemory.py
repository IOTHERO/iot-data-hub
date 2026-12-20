"""Build complete line_map_en.json via MyMemory (slow, offline from Google)."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from deep_translator import MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")
OUT = ROOT / "_tools" / "line_map_en.json"
CACHE = ROOT / "_tools" / "line_map_en.partial.json"


def main() -> None:
    lines = json.loads((ROOT / "_tools" / "persian_lines.json").read_text(encoding="utf-8"))
    mapping: dict[str, str] = {}
    if CACHE.exists():
        mapping = json.loads(CACHE.read_text(encoding="utf-8"))
    tr = MyMemoryTranslator(source="fa-IR", target="en-GB")
    for i, line in enumerate(lines):
        if line in mapping and not PERSIAN.search(mapping[line]):
            continue
        for attempt in range(6):
            try:
                en = tr.translate(line)
                mapping[line] = en
                break
            except Exception:
                time.sleep(2.0 * (attempt + 1))
        else:
            mapping[line] = mapping.get(line, line)
        if i % 10 == 0:
            CACHE.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"{i+1}/{len(lines)}", flush=True)
        time.sleep(1.1)
    OUT.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    residual = sum(1 for v in mapping.values() if PERSIAN.search(v))
    print("done", len(mapping), "residual", residual)


if __name__ == "__main__":
    main()