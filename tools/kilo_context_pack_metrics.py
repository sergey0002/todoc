#!/usr/bin/env python3
"""kilo_context_pack_metrics.py — замер сессий Kilo из ``kilo.db`` (read-only).

Сравнивает две сессии одной задачи в истории Kilo Code (с контекст-пакетом и без)
или печатает метрики одной сессии: токены, шаги, сообщения пользователя,
вызовы инструментов, чтения файлов сверх пакета и оценку объёма вывода
инструментов. База открывается только на чтение и не изменяется.

Пример::

    python3 tools/kilo_context_pack_metrics.py \\
        --with-pack ses_... --without-pack ses_... \\
        --pack-file demo/projects/todoc/contexts/stale-result-summary-only-task.md

По умолчанию база ищется в ``/host-kilo/kilo.db``, затем в
``~/.local/share/kilo/kilo.db``; путь можно задать ``--db`` или ``KILO_DB``.
Схема БД — в ``multicall/doc/kilo-code-logs.md``.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_CANDIDATES = (
    "/host-kilo/kilo.db",
    "~/.local/share/kilo/kilo.db",
)

READ_TOOL = "read"
QUESTION_TOOL_HINTS = ("question", "ask_user", "askuser")
IGNORED_PATH_PREFIXES = ("<", "http://", "https://")


def _default_db() -> str:
    env = os.environ.get("KILO_DB")
    if env:
        return env
    for candidate in DEFAULT_DB_CANDIDATES:
        path = Path(candidate).expanduser()
        if path.exists():
            return str(path)
    return str(Path(DEFAULT_DB_CANDIDATES[0]).expanduser())


def _connect(db: str) -> sqlite3.Connection:
    path = Path(db).expanduser()
    if not path.exists():
        raise SystemExit(
            f"kilo.db не найден: {path}\n"
            "Укажите путь через --db или KILO_DB (или смонтируйте базу в /host-kilo/kilo.db)."
        )
    con = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True, timeout=30)
    con.execute("PRAGMA query_only = ON")
    con.row_factory = sqlite3.Row
    return con


def _json_load(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _model_label(raw: Any) -> str:
    if isinstance(raw, dict):
        model_id = raw.get("id") or raw.get("modelID") or "?"
        provider = raw.get("providerID")
        return f"{provider}/{model_id}" if provider else str(model_id)
    if not raw:
        return "—"
    value = _json_load(raw)
    if value:
        model_id = value.get("id") or value.get("modelID") or "?"
        provider = value.get("providerID")
        return f"{provider}/{model_id}" if provider else str(model_id)
    return str(raw)


def _iso(ms: int | None) -> str | None:
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat(timespec="seconds")


def _normalize_path(path: str, base_dir: str | None = None) -> str:
    clean = (path or "").strip()
    if not clean or clean.startswith(IGNORED_PATH_PREFIXES):
        return clean
    if not os.path.isabs(clean) and base_dir:
        clean = os.path.join(base_dir, clean)
    try:
        return str(Path(clean).expanduser().resolve(strict=False))
    except OSError:
        return os.path.normpath(clean)


def _pack_paths(values: list[str]) -> set[str]:
    return {_normalize_path(value) for value in values if value.strip()}


def _collect_family(
    con: sqlite3.Connection, root_id: str, include_children: bool
) -> list[sqlite3.Row]:
    root = con.execute("SELECT * FROM session WHERE id = ?", (root_id,)).fetchone()
    if root is None:
        raise SystemExit(f"сессия не найдена: {root_id}")
    family: list[sqlite3.Row] = [root]
    if not include_children:
        return family
    seen = {root_id}
    stack = [root_id]
    while stack:
        parent = stack.pop()
        children = con.execute(
            "SELECT * FROM session WHERE parent_id = ? ORDER BY time_created", (parent,)
        ).fetchall()
        for child in children:
            if child["id"] in seen:
                continue
            seen.add(child["id"])
            family.append(child)
            stack.append(child["id"])
    return family


def _output_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(value)


def _tool_input_path(tool_input: dict[str, Any]) -> str:
    for key in ("filePath", "file_path", "path", "file"):
        value = tool_input.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def collect_metrics(
    con: sqlite3.Connection,
    session_id: str,
    *,
    pack_files: set[str],
    include_children: bool = True,
) -> dict[str, Any]:
    """Собрать метрики сессии и её дочерних сессий субагентов."""
    family = _collect_family(con, session_id, include_children)
    root = family[0]
    base_dir = root["directory"] or None

    tokens = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "cache_write": 0}
    cost = 0.0
    steps = 0
    compactions = 0
    tool_calls = 0
    tool_errors = 0
    tool_calls_by_name: dict[str, int] = {}
    read_calls_total = 0
    pack_read_calls = 0
    reads_beyond_pack = 0
    tool_output_chars = 0
    read_output_chars_beyond = 0
    read_paths: dict[str, int] = {}
    questions = 0
    user_messages_all = 0
    assistant_messages = 0
    root_user_messages = 0

    for row in family:
        tokens["input"] += int(row["tokens_input"] or 0)
        tokens["output"] += int(row["tokens_output"] or 0)
        tokens["reasoning"] += int(row["tokens_reasoning"] or 0)
        tokens["cache_read"] += int(row["tokens_cache_read"] or 0)
        tokens["cache_write"] += int(row["tokens_cache_write"] or 0)
        cost += float(row["cost"] or 0.0)

        for msg in con.execute(
            "SELECT data FROM message WHERE session_id = ?", (row["id"],)
        ):
            data = _json_load(msg["data"])
            role = data.get("role")
            if role == "user":
                user_messages_all += 1
                if row["id"] == root["id"]:
                    root_user_messages += 1
            elif role == "assistant":
                assistant_messages += 1

        for part in con.execute(
            "SELECT data FROM part WHERE session_id = ?", (row["id"],)
        ):
            data = _json_load(part["data"])
            kind = data.get("type")
            if kind == "step-finish":
                steps += 1
                continue
            if kind == "compaction":
                compactions += 1
                continue
            if kind != "tool":
                continue

            tool = str(data.get("tool") or "unknown")
            state = data.get("state") or {}
            if not isinstance(state, dict):
                state = {}
            status = state.get("status")
            tool_input = state.get("input") or {}
            if not isinstance(tool_input, dict):
                tool_input = {}

            tool_calls += 1
            tool_calls_by_name[tool] = tool_calls_by_name.get(tool, 0) + 1
            if status == "error":
                tool_errors += 1
            low_tool = tool.lower()
            if any(hint in low_tool for hint in QUESTION_TOOL_HINTS):
                questions += 1

            output = _output_text(state.get("output"))
            error = _output_text(state.get("error"))
            chars = len(output) + len(error)
            tool_output_chars += chars

            if low_tool == READ_TOOL:
                read_calls_total += 1
                path = _normalize_path(_tool_input_path(tool_input), base_dir)
                if path and path in pack_files:
                    pack_read_calls += 1
                else:
                    reads_beyond_pack += 1
                    read_output_chars_beyond += chars
                    key = path or "(путь не указан)"
                    read_paths[key] = read_paths.get(key, 0) + 1

    tokens["total"] = sum(tokens.values())
    duration_ms = int(root["time_updated"] or 0) - int(root["time_created"] or 0)
    return {
        "session_id": root["id"],
        "title": root["title"],
        "agent": root["agent"],
        "model": _model_label(root["model"]),
        "directory": root["directory"],
        "time_created": _iso(root["time_created"]),
        "time_updated": _iso(root["time_updated"]),
        "duration_sec": max(0, duration_ms // 1000),
        "sessions_count": len(family),
        "child_session_ids": [row["id"] for row in family[1:]],
        "steps": steps,
        "compactions": compactions,
        "user_messages_all": user_messages_all,
        "root_user_messages": root_user_messages,
        "followup_user_messages": max(0, root_user_messages - 1),
        "assistant_messages": assistant_messages,
        "question_tool_calls": questions,
        "tokens": tokens,
        "cost": cost,
        "tool_calls": tool_calls,
        "tool_errors": tool_errors,
        "tool_calls_by_name": dict(sorted(tool_calls_by_name.items())),
        "read_calls_total": read_calls_total,
        "pack_read_calls": pack_read_calls,
        "reads_beyond_pack": reads_beyond_pack,
        "read_paths_beyond_pack_count": len(read_paths),
        "read_paths_beyond_pack": [
            {"path": path, "count": count}
            for path, count in sorted(read_paths.items(), key=lambda item: (-item[1], item[0]))
        ],
        "tool_output_chars": tool_output_chars,
        "tool_output_tokens_est": tool_output_chars // 4,
        "reads_beyond_pack_output_chars": read_output_chars_beyond,
        "reads_beyond_pack_tokens_est": read_output_chars_beyond // 4,
    }


def _fmt(value: Any, *, delta: bool = False) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "да" if value else "нет"
    if isinstance(value, int):
        if delta:
            return f"{value:+,}".replace(",", " ")
        return f"{value:,}".replace(",", " ")
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _metric_rows() -> list[tuple[str, str]]:
    return [
        ("Модель", "model"),
        ("Агент", "agent"),
        ("Сессий (с субагентами)", "sessions_count"),
        ("Длительность, с", "duration_sec"),
        ("Шагов (step-finish)", "steps"),
        ("Сообщений пользователя (корень)", "root_user_messages"),
        ("Повторов пользователя (после первого)", "followup_user_messages"),
        ("Сообщений ассистента", "assistant_messages"),
        ("Вызовов question/ask", "question_tool_calls"),
        ("Токены: input", "tokens.input"),
        ("Токены: output", "tokens.output"),
        ("Токены: reasoning", "tokens.reasoning"),
        ("Токены: cache read", "tokens.cache_read"),
        ("Токены: cache write", "tokens.cache_write"),
        ("Токены: всего", "tokens.total"),
        ("Стоимость", "cost"),
        ("Вызовов инструментов", "tool_calls"),
        ("Ошибок инструментов", "tool_errors"),
        ("Чтений (read) всего", "read_calls_total"),
        ("Из них файл пакета", "pack_read_calls"),
        ("Дочитываний сверх пакета (read)", "reads_beyond_pack"),
        ("Разных путей сверх пакета", "read_paths_beyond_pack_count"),
        ("Оценка токенов вывода инструментов (chars//4)", "tool_output_tokens_est"),
        ("Оценка токенов дочитываний сверх пакета (chars//4)", "reads_beyond_pack_tokens_est"),
        ("Сжатий контекста (compaction)", "compactions"),
    ]


def _get_path(metrics: dict[str, Any], path: str) -> Any:
    value: Any = metrics
    for key in path.split("."):
        value = value[key]
    return value


def render_markdown(
    db: str,
    with_pack: dict[str, Any] | None,
    without_pack: dict[str, Any] | None,
    pack_files: list[str],
    *,
    detail: bool = False,
) -> str:
    lines = [
        "# Замер сессий Kilo",
        "",
        f"- База: `{db}` (только чтение)",
        f"- Файлы пакета: {', '.join(f'`{item}`' for item in pack_files) if pack_files else 'не указаны'}",
        "",
    ]
    columns: list[tuple[str, dict[str, Any]]] = []
    if with_pack is not None:
        columns.append(("С пакетом", with_pack))
    if without_pack is not None:
        columns.append(("Без пакета", without_pack))

    header = ["Метрика", *[f"{name} (`{m['session_id']}`)" for name, m in columns]]
    if len(columns) == 2:
        header.append("Δ (без − с)")
    lines.append("| " + " | ".join(header) + " |")
    sep = ["---"] + ["---:"] * len(columns) + (["---:"] if len(columns) == 2 else [])
    lines.append("| " + " | ".join(sep) + " |")

    for label, path in _metric_rows():
        values = [_get_path(m, path) for _, m in columns]
        cells = [_fmt(value) for value in values]
        if len(columns) == 2:
            left, right = values
            if isinstance(left, (int, float)) and not isinstance(left, bool) and isinstance(right, (int, float)) and not isinstance(right, bool):
                cells.append(_fmt(int(right - left) if isinstance(left, int) and isinstance(right, int) else right - left, delta=True))
            else:
                cells.append("—")
        lines.append("| " + " | ".join([label, *cells]) + " |")

    all_tools = sorted({name for _, m in columns for name in m["tool_calls_by_name"]})
    if all_tools:
        lines.extend(["", "## Вызовы инструментов", ""])
        tool_header = ["Инструмент", *[name for name, _ in columns]]
        if len(columns) == 2:
            tool_header.append("Δ (без − с)")
        lines.append("| " + " | ".join(tool_header) + " |")
        sep = ["---"] + ["---:"] * len(columns) + (["---:"] if len(columns) == 2 else [])
        lines.append("| " + " | ".join(sep) + " |")
        for tool in all_tools:
            values = [m["tool_calls_by_name"].get(tool, 0) for _, m in columns]
            cells = [_fmt(value) for value in values]
            if len(columns) == 2:
                cells.append(_fmt(values[1] - values[0], delta=True))
            lines.append("| " + " | ".join([tool, *cells]) + " |")

    if detail:
        for name, metrics in columns:
            paths = metrics["read_paths_beyond_pack"]
            if not paths:
                continue
            lines.extend(["", f"## Дочитывания сверх пакета — {name}", ""])
            for item in paths[:50]:
                lines.append(f"- `{item['path']}` × {item['count']}")
            if len(paths) > 50:
                lines.append(f"- … ещё {len(paths) - 50}")

    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Метрики одной или пары сессий Kilo из kilo.db (read-only)."
    )
    parser.add_argument("--with-pack", metavar="SESSION_ID", help="сессия с контекст-пакетом")
    parser.add_argument("--without-pack", metavar="SESSION_ID", help="контрольная сессия без пакета")
    parser.add_argument("--db", default=_default_db(), help="путь к kilo.db (по умолчанию /host-kilo/kilo.db или ~/.local/share/kilo/kilo.db)")
    parser.add_argument(
        "--pack-file",
        action="append",
        default=[],
        help="файл пакета (можно несколько); его чтение не считается дочитыванием сверх пакета",
    )
    parser.add_argument("--no-children", action="store_true", help="не включать дочерние сессии субагентов")
    parser.add_argument("--json", dest="json_out", metavar="FILE", help="записать метрики в JSON")
    parser.add_argument("--markdown", dest="md_out", metavar="FILE", help="записать markdown в файл")
    parser.add_argument("--detail", action="store_true", help="показать пути дочитываний сверх пакета")
    args = parser.parse_args(argv)
    if not args.with_pack and not args.without_pack:
        parser.error("нужно указать --with-pack и/или --without-pack")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    pack_files = _pack_paths(args.pack_file)
    con = _connect(args.db)
    try:
        with_metrics = (
            collect_metrics(
                con,
                args.with_pack,
                pack_files=pack_files,
                include_children=not args.no_children,
            )
            if args.with_pack
            else None
        )
        without_metrics = (
            collect_metrics(
                con,
                args.without_pack,
                pack_files=pack_files,
                include_children=not args.no_children,
            )
            if args.without_pack
            else None
        )
    finally:
        con.close()

    markdown = render_markdown(
        str(Path(args.db).expanduser()),
        with_metrics,
        without_metrics,
        args.pack_file,
        detail=args.detail,
    )
    if args.md_out:
        Path(args.md_out).write_text(markdown, encoding="utf-8")
    print(markdown, end="")

    if args.json_out:
        payload = {
            "schema_version": 1,
            "db": str(Path(args.db).expanduser()),
            "pack_files": args.pack_file,
            "generated_at": datetime.now(tz=timezone.utc).isoformat(timespec="seconds"),
            "with_pack": with_metrics,
            "without_pack": without_metrics,
        }
        Path(args.json_out).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
