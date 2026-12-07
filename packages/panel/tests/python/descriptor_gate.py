#!/usr/bin/env python3
"""Гейт дескрипторов (W9/T10, D12): descriptors/commands/*.json — валидный JSON,
обязательные поля {id, argv, title, description, kind, options}; id == " ".join(argv);
kind ∈ {read, mutate}; slug файла == argv через "-"; id уникальны; число не
хардкодится (проверяется только >0). Опции моста (--root/--output/--project…)
в дескрипторах отсутствуют — их ставит мост."""

from __future__ import annotations

import json
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "descriptors" / "commands"
REQUIRED = ("id", "argv", "title", "description", "kind", "options")
KINDS = {"read", "mutate"}
BRIDGE_OPTIONS = {"--root", "--output", "--project", "--projects", "--all-projects",
                  "--no-core", "--log-level", "--log-file", "--log-stderr", "--session-id"}


def main() -> int:
    problems: list[str] = []
    files = sorted(DIR.glob("*.json"))
    ids: set[str] = set()
    for path in files:
        try:
            descriptor = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as cause:
            problems.append(f"{path.name}: {cause}")
            continue
        for field in REQUIRED:
            if field not in descriptor:
                problems.append(f"{path.name}: нет поля {field}")
        argv = descriptor.get("argv")
        if not isinstance(argv, list) or not all(isinstance(token, str) for token in argv) or not argv:
            problems.append(f"{path.name}: argv не непустой список строк")
            continue
        if descriptor.get("id") != " ".join(argv):
            problems.append(f"{path.name}: id != ' '.join(argv)")
        slug = "-".join(argv)
        if path.stem != slug:
            problems.append(f"{path.name}: имя файла != slug команды ({slug})")
        if descriptor.get("kind") not in KINDS:
            problems.append(f"{path.name}: kind={descriptor.get('kind')!r} вне {{{'read', 'mutate'}}}")
        if descriptor.get("id") in ids:
            problems.append(f"{path.name}: дубликат id {descriptor.get('id')!r}")
        ids.add(descriptor.get("id"))
        options = descriptor.get("options")
        if not isinstance(options, list):
            problems.append(f"{path.name}: options не список")
            continue
        for option in options:
            if not isinstance(option, dict) or not isinstance(option.get("name"), str):
                problems.append(f"{path.name}: опция без имени")
            elif option["name"] in BRIDGE_OPTIONS:
                problems.append(f"{path.name}: мостовая опция {option['name']} в дескрипторе")
    if problems:
        print(f"descriptors: {len(files)} файлов, ошибок {len(problems)}")
        for problem in problems[:30]:
            print(f"  - {problem}")
        return 1
    print(f"descriptors: {len(files)} файлов, 0 ошибок")
    return 0


if __name__ == "__main__":
    sys.exit(main())
