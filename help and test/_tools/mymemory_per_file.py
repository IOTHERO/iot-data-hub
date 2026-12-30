"""Translate each *_FA.md in one MyMemory request (after phrase + link pass)."""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

from deep_translator import MyMemoryTranslator

ROOT = Path(__file__).resolve().parents[1]
PERSIAN = re.compile(r"[\u0600-\u06FF]")
FENCE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)

# Import phrase helpers from build_english_docs
sys.path.insert(0, str(ROOT / "_tools"))
from build_english_docs import (  # noqa: E402
    apply_phrases,
    fix_links,
    manual_historical_load_tests_en,
    build_bilingual_index,
    build_completion_report,
    en_path_for,
    needs_regeneration,
    persian_digits_to_western,
    translate_heading_h1,
    load_cache,
    save_cache,
)


def protect_fences(text: str) -> tuple[str, dict[str, str]]:
    placeholders: dict[str, str] = {}

    def _repl(m: re.Match[str]) -> str:
        key = f"⟦F{len(placeholders)}⟧"
        placeholders[key] = m.group(0)
        return key

    return FENCE_RE.sub(_repl, text), placeholders


def restore_fences(text: str, placeholders: dict[str, str]) -> str:
    for key, value in placeholders.items():
        text = text.replace(key, value)
    return text


def chunk_text(text: str, max_len: int = 480) -> list[str]:
    parts: list[str] = []
    chunk = ""
    for para in text.split("\n\n"):
        candidate = f"{chunk}\n\n{para}".strip() if chunk else para
        if chunk and len(candidate) > max_len:
            parts.append(chunk)
            chunk = para
        else:
            chunk = candidate
    if chunk:
        parts.append(chunk)
    # hard-split any oversized paragraph
    out: list[str] = []
    for part in parts:
        while len(part) > max_len:
            out.append(part[:max_len])
            part = part[max_len:]
        if part:
            out.append(part)
    return out


def translate_file_body(text: str, tr: MyMemoryTranslator) -> str:
    protected, ph = protect_fences(text)
    if not PERSIAN.search(protected):
        return text
    chunks = chunk_text(protected, 480)
    translated_parts: list[str] = []
    for part in chunks:
        if not PERSIAN.search(part):
            translated_parts.append(part)
            continue
        for attempt in range(6):
            try:
                translated_parts.append(tr.translate(part))
                time.sleep(0.35)
                break
            except Exception:
                time.sleep(2.0 * (attempt + 1))
        else:
            translated_parts.append(part)
    merged = "\n\n".join(translated_parts)
    return restore_fences(merged, ph)


def convert(fa: Path, tr: MyMemoryTranslator, cache: dict) -> str:
    raw = fa.read_text(encoding="utf-8")
    text = apply_phrases(raw)
    text = fix_links(text)
    text = re.sub(r"### جزئیات تکمیلی \((\d+)\)", r"### Supplementary details (\1)", text)
    text = persian_digits_to_western(text)
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        lines[0] = translate_heading_h1(lines[0], fa, cache)
    text = "\n".join(lines)
    text = translate_file_body(text, tr)
    text = apply_phrases(text)
    text = fix_links(text)
    if raw.endswith("\n") and not text.endswith("\n"):
        text += "\n"
    return text


def main() -> int:
    tr = MyMemoryTranslator(source="fa-IR", target="en-GB")
    cache = load_cache()
    special = ROOT / "09_LOAD_AND_PERFORMANCE" / "HISTORICAL_LOAD_TESTS_FA.md"
    missing: list[tuple[Path, str]] = []
    for fa in sorted(ROOT.rglob("*_FA.md")):
        en = en_path_for(fa)
        if en.exists() and not needs_regeneration(fa, en):
            continue
        try:
            if fa == special:
                content = manual_historical_load_tests_en()
            else:
                content = convert(fa, tr, cache)
            en.write_text(content, encoding="utf-8")
            flag = "WARN" if PERSIAN.search(content) else "OK"
            print(f"{flag} {fa.relative_to(ROOT)}", flush=True)
            if PERSIAN.search(content):
                missing.append((fa, "residual Persian"))
            time.sleep(2.0)
        except Exception as exc:  # noqa: BLE001
            missing.append((fa, str(exc)))
            print(f"FAIL {fa.relative_to(ROOT)}: {exc}", flush=True)
    save_cache(cache)
    build_bilingual_index()
    fa_index = ROOT / "DOCUMENTATION_MASTER_INDEX_FA.md"
    if needs_regeneration(fa_index, ROOT / "DOCUMENTATION_MASTER_INDEX_EN.md"):
        (ROOT / "DOCUMENTATION_MASTER_INDEX_EN.md").write_text(
            convert(fa_index, tr, cache), encoding="utf-8"
        )
    fa_count = len(list(ROOT.rglob("*_FA.md")))
    en_count = len(list(ROOT.rglob("*_EN.md")))
    build_completion_report(fa_count, en_count, missing)
    print(f"FA={fa_count} EN={en_count} issues={len(missing)}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())