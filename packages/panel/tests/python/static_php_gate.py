#!/usr/bin/env python3
"""Статический гейт покрытия PHP-кода панели (§10.3 плана, D11).

Разбирает декларации классов и методов в packages/panel/server/src и требует,
чтобы каждый класс и каждый метод были упомянуты в php-тестах
(tests/php/**.php, включая списки covers(...) раннера).

Исполняется в любом окружении с Python 3.11+ — PHP не требуется.
Гейт line-coverage через phpdbg остаётся за машиной владельца (§10.3).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "server" / "src"
TESTS = ROOT / "tests" / "php"

CLASS_RE = re.compile(r"\bclass\s+(\w+)")
METHOD_RE = re.compile(
    r"(?:public|protected|private)\s+(?:static\s+|readonly\s+|final\s+)*function\s+(\w+)"
)


def strip_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"//[^\n]*", "", source)
    return source


def class_body(source: str, brace_open: int) -> str:
    depth = 0
    for index in range(brace_open, len(source)):
        char = source[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[brace_open:index]
    return source[brace_open:]


def parse_declarations(source: str) -> list[tuple[str, list[str]]]:
    declarations: list[tuple[str, list[str]]] = []
    for match in CLASS_RE.finditer(source):
        name = match.group(1)
        brace = source.find("{", match.end())
        if brace == -1:
            continue
        body = class_body(source, brace)
        methods = METHOD_RE.findall(body)
        declarations.append((name, methods))
    return declarations


def main() -> int:
    declarations: list[tuple[str, list[str]]] = []
    for php_file in sorted(SRC.rglob("*.php")):
        source = strip_comments(php_file.read_text(encoding="utf-8"))
        for name, methods in parse_declarations(source):
            declarations.append((name, methods))

    tests_text = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(TESTS.rglob("*.php"))
    )
    missing: list[str] = []
    for class_name, methods in declarations:
        if class_name not in tests_text:
            missing.append(class_name)
            continue
        for method in methods:
            if f"{class_name}::{method}" not in tests_text:
                missing.append(f"{class_name}::{method}")

    total = sum(1 + len(methods) for _, methods in declarations)
    print(
        f"PHP static gate: классов {len(declarations)}, "
        f"деклараций {total}, не покрыто {len(missing)}"
    )
    if missing:
        print("НЕ покрыто:")
        for item in missing:
            print(f"  - {item}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
