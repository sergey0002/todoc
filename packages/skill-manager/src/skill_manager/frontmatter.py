"""Front matter parsers for ``SKILL.md``.

Both parsers take the full text of ``SKILL.md`` (the ``FrontMatterParser``
port) and return the mapping between the opening and closing ``---`` lines.
Text without an opening ``---`` line, or without a closing one, has no front
matter and yields ``{}``.

* :func:`parse_yaml_lite` copies the semantics of the host YAML-lite reader:
  one ``key: value`` per line, ``true``/``false``/``null``, double-quoted JSON
  strings, inline ``[a, b]`` lists and inline JSON objects. Lines without a
  colon are skipped, numbers stay strings, the last duplicate key wins.
  Parity tests run the scanner with this parser.
* :func:`parse_front_matter` is the standalone default. It understands the
  same scalars plus what Claude Code skills use: block scalars ``>`` and
  ``|`` with the chomping indicators ``-`` and ``+``, lists of scalars
  (``- item``) and nested maps one level deep (``metadata:``, ``hooks:``).
  Anchors, tags, flow collections spanning lines and multiple documents are
  not supported. Folded blocks join lines with a space and turn a blank line
  into a newline; more-indented lines are not treated specially.
"""

from __future__ import annotations

import json
from typing import Any

_FENCE = "---"


def _reject_json_constant(name: str) -> None:
    raise ValueError(f"Unsupported JSON constant: {name}")


def split_front_matter(text: str) -> tuple[list[str], str] | None:
    """Return ``(front matter lines, body)`` or ``None`` when there is no front matter."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines()
    if not lines or lines[0].strip() != _FENCE:
        return None
    for index in range(1, len(lines)):
        if lines[index].strip() == _FENCE:
            return lines[1:index], "\n".join(lines[index + 1:])
    return None


def body_of(text: str) -> str:
    """Body of ``SKILL.md``: the text after the front matter, or all of it."""
    split = split_front_matter(text)
    return text if split is None else split[1]


def parse_scalar(value: str) -> Any:
    """One YAML-lite scalar, with exactly the host semantics."""
    value = value.strip()
    quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'")
    if quoted and value.startswith('"'):
        try:
            return json.loads(value, parse_constant=_reject_json_constant)
        except ValueError:
            pass
    if quoted:
        return value[1:-1]
    if value in ("true", "false", "null"):
        return {"true": True, "false": False, "null": None}[value]
    if value.startswith("[") and value.endswith("]"):
        try:
            return json.loads(value, parse_constant=_reject_json_constant)
        except (ValueError, RecursionError):
            inner = value[1:-1].strip()
            return [v.strip().strip('"').strip("'") for v in inner.split(",") if v.strip()] if inner else []
    if value.startswith("{") and value.endswith("}"):
        try:
            return json.loads(value, parse_constant=_reject_json_constant)
        except (ValueError, RecursionError):
            return value
    return value


def parse_yaml_lite(text: str) -> dict[str, Any]:
    """Host YAML-lite semantics: flat ``key: value`` lines only."""
    split = split_front_matter(text)
    if split is None:
        return {}
    front: dict[str, Any] = {}
    for raw in split[0]:
        if ":" not in raw:
            continue
        key, _, value = raw.partition(":")
        front[key.strip()] = parse_scalar(value)
    return front


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _block_scalar(style: str, chomp: str, lines: list[str]) -> str:
    """Value of a ``>``/``|`` block from its indented lines (blank lines included)."""
    indents = [_indent(line) for line in lines if line.strip()]
    width = min(indents) if indents else 0
    rows = [line[width:] if line.strip() else "" for line in lines]
    trailing = 0
    while rows and rows[-1] == "":
        rows.pop()
        trailing += 1
    if style == "|":
        content = "\n".join(rows)
    else:
        parts: list[str] = []
        for row in rows:
            if row == "":
                parts.append("\n")
            elif parts and parts[-1] != "\n":
                parts.append(" " + row)
            else:
                parts.append(row)
        content = "".join(parts)
    if not rows or chomp == "-":
        return content
    return content + "\n" * (1 + trailing if chomp == "+" else 1)


def _nested(lines: list[str]) -> list[str] | dict[str, Any]:
    """A list of scalars (``- x``) or a one-level map from indented lines."""
    items = [line.strip() for line in lines if line.strip()]
    if items[0].startswith("-"):
        return [parse_scalar(item[1:]) for item in items if item.startswith("-")]
    nested: dict[str, Any] = {}
    for item in items:
        if ":" in item:
            key, _, value = item.partition(":")
            nested[key.strip()] = parse_scalar(value)
    return nested


def parse_front_matter(text: str) -> dict[str, Any]:
    """Standalone default parser: YAML-lite plus block scalars, lists and one-level maps."""
    split = split_front_matter(text)
    if split is None:
        return {}
    lines = split[0]
    front: dict[str, Any] = {}
    index = 0
    while index < len(lines):
        raw = lines[index]
        index += 1
        if ":" not in raw or _indent(raw) > 0:
            continue
        key, _, value = raw.partition(":")
        key, value = key.strip(), value.strip()
        start = index
        while index < len(lines) and (not lines[index].strip() or _indent(lines[index]) > 0):
            index += 1
        block = lines[start:index]
        if value[:1] in (">", "|") and value[1:] in ("", "-", "+"):
            front[key] = _block_scalar(value[0], value[1:], block)
        elif value == "" and any(line.strip() for line in block):
            front[key] = _nested(block)
        else:
            front[key] = parse_scalar(value)
    return front
