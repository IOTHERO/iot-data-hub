"""Translate Persian text inside markdown table cells in EN docs."""
from __future__ import annotations

import re
import time
from pathlib import Path

from deep_translator import MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")


def translate(tr: MyMemoryTranslator, text: str) -> str:
    text = text.strip()
    if not PERSIAN.search(text) or len(text) > 480:
        return text
    for attempt in range(5):
        try:
            return tr.translate(text)
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return text


def main() -> None:
    tr = MyMemoryTranslator(source="fa-IR", target="en-GB")
    paths = list(ROOT.rglob("*_EN.md")) + [ROOT / "README.md"]
    for path in paths:
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        changed = False
        for i, line in enumerate(lines):
            if "|" not in line or not PERSIAN.search(line):
                continue
            if set(line.strip()) <= set("|-: "):
                continue
            parts = line.split("|")
            new_parts = []
            for part in parts:
                if PERSIAN.search(part):
                    new_parts.append(f" {translate(tr, part.strip())} ")
                    changed = True
                    time.sleep(0.3)
                else:
                    new_parts.append(part)
            lines[i] = "|".join(new_parts)
        if changed:
            text = "\n".join(lines)
            if path.read_text(encoding="utf-8").endswith("\n"):
                text += "\n"
            path.write_text(text, encoding="utf-8")
            print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()