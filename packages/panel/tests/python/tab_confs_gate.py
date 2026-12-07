#!/usr/bin/env python3
"""Гейт вкладок-плагинов (W3, §4.1): каждый каталог tabs/<слот>/tab.* обязан
содержать conf.json, валидный JSON-объект с обязательными полями id/title/kind;
слот каталога — один из SLOTS; conf.slot, если указан, обязан совпадать.

Запускается всегда (в песочнице PHP нет — §10.3), поэтому дублирует правила
TabManifest::validateConf на Python: PHP-версия проверяется Reflection-гейтом
на машине владельца, здесь — файловая часть контракта.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PANEL = Path(__file__).resolve().parents[2]
TABS_DIR = PANEL / "tabs"

SLOTS = ("top", "left", "center", "right", "bottom")
REQUIRED = ("id", "title", "kind")


def check_conf(path: Path, slot: str) -> list[str]:
    problems: list[str] = []
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as cause:
        return [f"{path}: не читается ({cause})"]
    try:
        conf = json.loads(raw)
    except ValueError as cause:
        return [f"{path}: невалидный JSON ({cause})"]
    if not isinstance(conf, dict):
        return [f"{path}: JSON не объект"]
    for field in REQUIRED:
        value = conf.get(field)
        if not isinstance(value, str) or not value:
            problems.append(f"{path}: поле {field} отсутствует или не строка")
    declared_slot = conf.get("slot")
    if isinstance(declared_slot, str) and declared_slot != slot:
        problems.append(f"{path}: conf.slot={declared_slot} не совпадает со слотом {slot}")
    ops = conf.get("ops")
    if ops is not None and not isinstance(ops, list):
        problems.append(f"{path}: ops должен быть списком")
    return problems


def main() -> int:
    problems: list[str] = []
    total = 0
    for slot in SLOTS:
        slot_dir = TABS_DIR / slot
        if not slot_dir.is_dir():
            continue
        for tab_dir in sorted(slot_dir.glob("tab.*")):
            if not tab_dir.is_dir():
                continue
            total += 1
            problems.extend(check_conf(tab_dir / "conf.json", slot))
            for child_dir in sorted(tab_dir.glob("tab.*")):
                if child_dir.is_dir():
                    total += 1
                    problems.extend(check_conf(child_dir / "conf.json", slot))
    unknown = sorted(p for p in TABS_DIR.glob("*") if p.is_dir() and p.name not in SLOTS)
    for path in unknown:
        problems.append(f"{path}: неизвестный слот (ожидались {', '.join(SLOTS)})")
    if problems:
        print(f"tab confs: {total} вкладок, ошибок {len(problems)}")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"tab confs: {total} вкладок, 0 ошибок")
    return 0


if __name__ == "__main__":
    sys.exit(main())
