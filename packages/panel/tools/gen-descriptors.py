#!/usr/bin/env python3
"""Генератор сид-дескрипторов команд CLI (T10/W9): по листовым командам
Click-дерева через `todoc <cmd> --help` — один JSON-файл на команду
(требование владельца, D12). Число команд не хардкодится.

Заголовок/описание — по-русски, кураторство вручную: генератор пишет
title = идентификатор команды, description = первая строка docstring.
Дескриптор: {id, argv[], title, description, kind: read|mutate, options[]}.

Запуск: python3 packages/panel/tools/gen-descriptors.py [--todoc tools/todoc]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PANEL = Path(__file__).resolve().parents[1]
OUT = PANEL / "descriptors" / "commands"

# Классификация kind=read|mutate: эмпирика аудита CLI (мутаторы меняют датасет).
MUTATION_MARKERS = (
    "edit", "create", "apply", "revert", "ack", "delete", "remove", "archive",
    "publish", "restore", "rename", "move", "import", "semantic-write", "write",
)
READ_ONLY_EXACT = {"tags set"}  # set выглядит как запись, но это мутатор тегов
IGNORED_GROUP_TOKENS = ("Commands:",)

CHOICES_RE = re.compile(r"\[([a-z0-9_.\-]+(?:\|[a-z0-9_.\-]+)+)\]")
DEFAULT_RE = re.compile(r"\[default:\s*([^\]]+)\]", re.IGNORECASE)
RANGE_RE = re.compile(r"\[x[<>=]=?\s*(\d+)\]")

# Динамические enum из /api/types (§4.1 choices_from).
CHOICES_FROM = {
    "--doc-type": "types.doc_type",
    "--entity-type": "types.entity_type",
    "--relation-type": "types.relation_type",
    "--kind-of": "types.dir_type",
}

# Опции, которые ставит сам мост/панель (§4.2): в форму пульта не попадают.
SKIP_OPTIONS = {
    "--root", "--output", "--no-input", "--help", "--project", "--projects",
    "--all-projects", "--no-core", "--log-level", "--log-file", "--log-stderr",
    "--session-id",
}


def run_help(todoc: str, argv: list[str]) -> str:
    result = subprocess.run(
        [todoc, *argv, "--help"],
        capture_output=True, text=True, encoding="utf-8", timeout=60, check=False,
    )
    return result.stdout or result.stderr or ""


def parse_subcommands(text: str) -> list[str]:
    """Имена подкоманд из секции «Commands:» help-текста Click."""
    commands: list[str] = []
    in_section = False
    for line in text.splitlines():
        if line.strip().startswith("Commands:"):
            in_section = True
            continue
        if in_section:
            if not line.strip() or not line.startswith("  "):
                break
            token = line.strip().split(" ")[0]
            if token and not token.startswith("-") and " " not in token:
                commands.append(token)
    return commands


OPTION_START_RE = re.compile(r"^  -{1,2}\S")
INTEGER_RANGE_RE = re.compile(r"\bINTEGER\b|(?:\d|\[)\s*<=?\s*x|x\s*[<>]=?\s*\d")


def parse_positionals(text: str) -> list[dict]:
    """Позиционные аргументы из строки Usage: [PATHS]..., SLUGS..., TYPE_ID."""
    usage = next((line for line in text.splitlines() if line.startswith("Usage:")), "")
    tail = usage.split("[OPTIONS]", 1)[1].strip() if "[OPTIONS]" in usage else ""
    positionals: list[dict] = []
    for raw in tail.split():
        if raw == "[OPTIONS]":
            continue
        token = raw
        multiple = token.endswith("...")
        if multiple:
            token = token[:-3]
        required = True
        if token.startswith("[") and token.endswith("]"):
            required = False
            token = token[1:-1]
        token = token.strip("[]")
        if not token:
            continue
        positionals.append({
            "name": token,
            "label": token,
            "type": "text",
            "required": required,
            "multiple": multiple,
        })
    return positionals


def parse_options(text: str) -> tuple[list[dict], str]:
    """Опции из секции «Options:» + первая строка описания.

    Строка опции Click начинается ровно с двух пробелов и дефиса; продолжения
    описания имеют больший отступ и могут начинаться с «--» (например,
    «--apply).» или «--if-hash.»), поэтому их нельзя считать новой опцией.
    """
    options: list[dict] = []
    description = ""
    in_options = False
    current: dict | None = None
    for line in text.splitlines():
        if line.strip().startswith("Options:"):
            in_options = True
            continue
        if not in_options:
            if line.strip() and not line.startswith(("Usage:",)) and description == "":
                description = line.strip()
            continue
        stripped = line.strip()
        if not stripped:
            continue
        if OPTION_START_RE.match(line):
            if current is not None:
                options.append(current)
            spec = re.split(r"\s{2,}", line[2:], maxsplit=1)[0].strip()
            parts = spec.split()
            names = [tok.rstrip(",") for tok in parts if tok.startswith("-")]
            if not names:
                current = None
                continue
            name = next((tok for tok in names if tok.startswith("--")), names[-1])
            metavar = " ".join(parts[len(names):])
            current = {
                "name": name,
                "label": name.lstrip("-"),
                "type": "flag" if metavar == "" else "text",
                "required": "[required]" in line,
                "default": None,
                "choices": None,
                "choices_from": CHOICES_FROM.get(name),
                "_metavar": metavar,
                "_full": stripped,
            }
        elif current is not None:
            current["_full"] = current["_full"] + " " + stripped
            if "[required]" in stripped:
                current["required"] = True
    if current is not None:
        options.append(current)
    finalized: list[dict] = []
    seen: set[str] = set()
    for option in options:
        full = option.pop("_full")
        metavar = option.pop("_metavar")
        if option["type"] != "flag" and "FLOAT" in metavar:
            option["type"] = "float"
        elif option["type"] != "flag" and (INTEGER_RANGE_RE.search(metavar) or INTEGER_RANGE_RE.search(full)):
            option["type"] = "integer"
        match = CHOICES_RE.search(metavar) or CHOICES_RE.search(full)
        if match:
            option["choices"] = match.group(1).split("|")
        default = DEFAULT_RE.search(full)
        if default:
            raw_default = default.group(1).strip()
            # Click печатает «[default: 50; 1<=x<=1000]» — значение до ';'.
            option["default"] = raw_default.split(";", 1)[0].strip()
        if option["name"] in seen:
            continue
        seen.add(option["name"])
        finalized.append(option)
    return finalized, description


def classify(argv: list[str], options: list[dict]) -> str:
    full = " ".join(argv)
    if full in READ_ONLY_EXACT:
        return "mutate"
    # Рендер флоу и сбор контекста по умолчанию read-only; мутирующие флаги
    # (--write/--apply) отсекает guard /api/exec, поэтому пульт может
    # исполнить безопасный вызов без них.
    if full in {"context", "docs flow render"}:
        return "read"
    leaf = argv[-1]
    if any(marker in leaf for marker in MUTATION_MARKERS):
        return "mutate"
    if any(opt.get("name") in ("--apply", "--ack", "--write") for opt in options):
        return "mutate"
    return "read"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--todoc", default=str(PANEL.parent.parent / "tools" / "todoc"))
    parser.add_argument("--force", action="store_true", help="перезаписать существующие сиды")
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    created = 0
    kept = 0

    def walk(argv: list[str]) -> None:
        nonlocal created, kept
        help_text = run_help(args.todoc, argv)
        subcommands = parse_subcommands(help_text)
        if subcommands:
            for sub in subcommands:
                walk([*argv, sub])
            return
        # Лист: пишем дескриптор
        command_id = " ".join(argv)
        slug = "-".join(argv)
        target = OUT / f"{slug}.json"
        if target.is_file() and not args.force:
            kept += 1
            return
        all_options, description = parse_options(help_text)
        positionals = parse_positionals(help_text)
        # Окно per-command (bug-scope-flags-inconsistent): команда принимает --project? Детект по help
        # до фильтрации мостовых опций (их ставит мост, в форму не отдаём).
        window = any(opt.get("name") == "--project" for opt in all_options)
        options = [opt for opt in all_options if opt.get("name") not in SKIP_OPTIONS]
        descriptor = {
            "id": command_id,
            "argv": argv,
            "title": command_id,
            "description": description or "Описание будет куратором (T10).",
            "kind": classify(argv, options),
            "window": window,
            "positionals": positionals,
            "options": options,
        }
        target.write_text(json.dumps(descriptor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        created += 1

    walk([])
    total = len(list(OUT.glob("*.json")))
    print(f"дескрипторов: создано {created}, сохранено {kept}, всего {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
