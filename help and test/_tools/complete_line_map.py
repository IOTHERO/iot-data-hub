"""Re-translate line_map entries that still contain Persian."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from deep_translator import MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")
MAP = ROOT / "_tools" / "line_map_en.json"


def chunk(s: str, n: int = 480) -> list[str]:
    if len(s) <= n:
        return [s]
    return [s[i : i + n] for i in range(0, len(s), n)]


def translate(tr: MyMemoryTranslator, text: str) -> str:
    parts = []
    for c in chunk(text):
        if not PERSIAN.search(c):
            parts.append(c)
            continue
        for attempt in range(6):
            try:
                parts.append(tr.translate(c))
                time.sleep(0.4)
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        else:
            parts.append(c)
    return "".join(parts)


def main() -> None:
    data = json.loads(MAP.read_text(encoding="utf-8"))
    tr = MyMemoryTranslator(source="fa-IR", target="en-GB")
    updated = 0
    for i, (key, val) in enumerate(list(data.items())):
        if not PERSIAN.search(key) and not PERSIAN.search(val):
            continue
        source = key if PERSIAN.search(key) else val
        en = translate(tr, source)
        data[key] = en
        updated += 1
        if updated % 20 == 0:
            MAP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(updated, flush=True)
    MAP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    residual = sum(1 for v in data.values() if PERSIAN.search(v))
    print("updated", updated, "residual", residual)


if __name__ == "__main__":
    main()