#!/usr/bin/env python3
"""Гейт оболочки панели: CSS-грид слотов и контракт index.html ↔ boot.js.

Родился из реального дефекта (2026-12-07): строка grid-template-areas
". bottom ." имела 3 токена при 4 колонках — весь grid-template становился
невалидным, браузер выбрасывал его целиком, IDE-раскладка (D1/D2) разваливалась;
jsdom раскладку не считает и ловить это не умеет. Гейт проверяет статически:

1. во всех grid-template-объявлениях panel.css каждая строка областей имеет
   одинаковое число токенов (= число колонок), имена областей используются
   из допустимого набора слотов top/left/center/right/bottom;
2. assets/index.html содержит ровно слоты top/left/center/right/bottom,
   а layout/boot.js монтирует те же слоты (SLOT_LAYOUT).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSS = ROOT / "assets" / "css" / "panel.css"
INDEX = ROOT / "assets" / "index.html"
BOOT = ROOT / "assets" / "js" / "layout" / "boot.js"

ALLOWED_AREAS = {"top", "left", "center", "right", "bottom", "."}


def fail(messages: list[str], text: str) -> None:
    messages.append(text)


def check_grid_templates(messages: list[str]) -> None:
    source = CSS.read_text(encoding="utf-8")
    # grid-template: 'name ...' rows ... / tracks — ищем блок до точки с запятой.
    for match in re.finditer(r"grid-template\s*:\s*([^;]+);", source):
        block = match.group(1)
        rows = re.findall(r'"([^"]+)"', block)
        if not rows:
            continue
        widths = {len(row.split()) for row in rows}
        if len(widths) != 1:
            line = source[: match.start()].count("\n") + 1
            fail(messages,
                 f"panel.css:{line}: строки grid-template-areas разной длины "
                 f"{sorted(widths)} — объявление невалидно целиком: {rows}")
            continue
        for row in rows:
            for token in row.split():
                if token not in ALLOWED_AREAS:
                    fail(messages, f"panel.css: неизвестная область {token!r} (строка {rows})")


def check_slots(messages: list[str]) -> None:
    index = INDEX.read_text(encoding="utf-8")
    html_slots = sorted(re.findall(r'data-slot="([a-z]+)"', index))
    if html_slots != ["bottom", "center", "left", "right", "top"]:
        fail(messages, f"index.html: слоты {html_slots}, ожидается 5 top/left/center/right/bottom")
    boot = BOOT.read_text(encoding="utf-8")
    boot_slots = re.findall(r"\['([a-z]+)', '[a-z-]+'\]", boot)
    if not boot_slots:
        boot_slots = re.findall(r"\(['\"]([a-z]+)['\"],", boot)
    if sorted(set(boot_slots)) != html_slots:
        fail(messages, f"boot.js SLOT_LAYOUT {boot_slots} не совпадает со слотами index.html {html_slots}")


def main() -> int:
    messages: list[str] = []
    check_grid_templates(messages)
    check_slots(messages)
    if messages:
        print("css_gate: ОШИБКИ")
        for message in messages:
            print(f"  - {message}")
        return 1
    print("css_gate: grid-template-areas валидны; index.html ↔ boot.js слоты совпадают")
    return 0


if __name__ == "__main__":
    sys.exit(main())
