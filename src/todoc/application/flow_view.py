"""flow_view: витрина и навигатор дерева решений флоу (план entity-catalog З8, T1/T2).

Чистая сборка markdown из записи flow: state machine, таблица решений с колонкой
«Режим», mermaid, lineage, термины по ``uses_term``. Для ``agent_flow`` (план
agent-flows) — ещё раздел «Шаги» (тип, режим, скил, проверка, вложенный флоу) и
таблица всех развилок-вопросов с рекомендуемым вариантом; витрина такого флоу —
``doc_type: agentflow_doc``. Никакого I/O — детерминизм
проверяется тестом на равенство двух сборок. ``--write`` материализует витрину
с fm ``derived_from`` (дрейф ловит существующий ``todoc stale``).
"""
from __future__ import annotations

from typing import Any

MODES = {"auto", "ask-user"}
NODE_TYPES = {"question", "action", "terminal", "subflow"}

AGENT_FLOW = "agent_flow"
RECOMMENDED = "[Рекомендуется]"

_AGENT_TABLE_HEADER = [
    "| # | Развилка | Вариант (when) | Переход | Режим | Подсказка |",
    "|---|----------|----------------|---------|-------|-----------|",
]
_STEPS_HEADER = [
    "| Шаг | Тип | Режим | Что делать | Скил | Проверка / вложенный флоу |",
    "|-----|-----|-------|------------|------|---------------------------|",
]

_TABLE_HEADER = [
    "| # | Условие (when) | Действие / исход | Правило | Режим |",
    "|---|----------------|------------------|---------|-------|",
]


def _mode(props: dict[str, Any] | None) -> str:
    props = props or {}
    mode = props.get("mode")
    return mode if mode in MODES else "auto"


def _cell(value: Any) -> str:
    """Значение для ячейки markdown-таблицы: без переводов строк и вертикальных черт."""
    return " ".join(str(value).split()).replace("|", "\\|") if value not in (None, "") else "—"


def _label(value: Any) -> str:
    """Подпись mermaid в кавычках: скобки и знаки внутри не ломают разбор."""
    text = " ".join(str(value).split())
    for char, code in (("#", "#35;"), ('"', "#quot;"), ("<", "#lt;"), (">", "#gt;")):
        text = text.replace(char, code)
    return '"' + text + '"'


def _mid(node_id: Any) -> str:
    """Id узла mermaid: зарезервированное ``end`` ломает разбор flowchart."""
    text = str(node_id)
    return text + "_" if text.lower() == "end" else text


def _is_agent(record: dict[str, Any]) -> bool:
    return record.get("entity_type") == AGENT_FLOW or str(record.get("record_id", "")).startswith(AGENT_FLOW + ":")


def _recommended(node: dict[str, Any], leaving: list[dict[str, Any]]) -> str | None:
    branch = (node.get("props") or {}).get("default_branch")
    targets = [edge.get("to") for edge in leaving]
    return branch if branch in targets else (targets[0] if targets else None)


def _sorted_edges(edges: list[dict[str, Any]], node_id: str) -> list[dict[str, Any]]:
    return sorted((e for e in edges if e.get("from") == node_id),
                  key=lambda e: (e.get("priority") or 0, e.get("to", "")))


def _steps_section(record: dict[str, Any]) -> str:
    nodes = (record.get("tree") or {}).get("nodes") or []
    if not _is_agent(record) or not nodes:
        return ""
    rows = []
    for node in nodes:
        props = node.get("props") or {}
        tail = props.get("flow_id") if node.get("type") == "subflow" else props.get("check")
        rows.append("| " + " | ".join([f"`{node['id']}`", _cell(node.get("type")), _mode(props),
                                        _cell(node.get("prompt")), _cell(props.get("skill") and f"`{props['skill']}`"),
                                        _cell(tail and f"`{tail}`")]) + " |")
    return "\n".join(["## Шаги", "", *_STEPS_HEADER, *rows])


def _agent_table_section(record: dict[str, Any]) -> str:
    tree = record.get("tree") or {}
    edges = tree.get("edges") or []
    rows = []
    for node in tree.get("nodes") or []:
        if node.get("type") != "question":
            continue
        leaving = _sorted_edges(edges, node["id"])
        recommended = _recommended(node, leaving)
        for edge in leaving:
            when = _cell(edge.get("when"))
            if edge.get("to") == recommended and _mode(node.get("props")) == "ask-user":
                when = f"{when} {RECOMMENDED}"
            rows.append([_cell(node.get("prompt")), when, f"`{edge.get('to')}`",
                         _mode(node.get("props")), _cell(edge.get("hint"))])
    if not rows:
        return ""
    lines = ["## Таблица решений", ""] + _AGENT_TABLE_HEADER
    lines += ["| " + " | ".join([str(index), *row]) + " |" for index, row in enumerate(rows, 1)]
    return "\n".join(lines)


def _flow_rules(record: dict[str, Any], rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Правила флоу: ребро belongs_to от правила к этому флоу."""
    flow_id = record["record_id"]
    return [rule for rule in rules
            if any(r.get("type_id") == "belongs_to" and (r.get("target") or {}).get("id") == flow_id
                   for r in (rule.get("relations") or []))]


def _status_note(rule: dict[str, Any]) -> str:
    """Пометка неактивной версии правила (``superseded``/``rejected``) для витрины."""
    status = rule.get("status")
    return f" ({status})" if status not in (None, "", "active") else ""


def _rule_condition(rule: dict[str, Any]) -> str:
    examples = rule.get("examples") or []
    if examples:
        ex = examples[0]
        given = str(ex.get("given", "")).strip()
        when = str(ex.get("when", "")).strip()
        return f"{given}; {when}" if given and when else given or when or "—"
    return str(rule.get("statement", "")).strip() or "—"


def _rule_then(rule: dict[str, Any]) -> str:
    examples = rule.get("examples") or []
    if examples:
        return str(examples[0].get("then", "")).strip() or "—"
    return "—"


def _state_section(record: dict[str, Any]) -> str:
    states = record.get("states") or []
    outcomes = record.get("outcomes") or []
    if not states and _is_agent(record):
        return ""
    lines = ["## Жизненный цикл", "", "```mermaid", "stateDiagram-v2", "[*] --> " + _sid(states[0] if states else "start")]
    for state in states:
        nxt = states[states.index(state) + 1 : 2 + states.index(state)]
        for target in nxt:
            lines.append(f"{_sid(state)} --> {_sid(target)}")
    lines.append(f"{_sid(states[-1]) if states else 'start'} --> [*]")
    lines.append("```")
    if outcomes:
        lines += ["", "Исходы: " + ", ".join(f"`{o}`" for o in outcomes)]
    return "\n".join(lines)


def _sid(state: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in state)


def _table_section(record: dict[str, Any], rules: list[dict[str, Any]]) -> str:
    tree = record.get("tree") or {}
    by_id = {n["id"]: n for n in tree.get("nodes", [])}
    rows: list[list[str]] = []
    number = 0
    for edge in tree.get("edges", []):
        target = by_id.get(edge.get("to", ""))
        if not target or target.get("type") != "terminal":
            continue
        number += 1
        source = by_id.get(edge.get("from", ""), {})
        condition = edge.get("when") or source.get("prompt") or edge.get("from", "")
        outcome = str((target.get("props") or {}).get("error_code") or target.get("prompt") or target["id"])
        rule_id = "—"
        for rule in sorted(rules, key=lambda r: _status_note(r) != ""):  # активные версии — первыми
            codes = {str(ex.get("then", "")).strip() for ex in rule.get("examples") or []}
            if outcome in codes:
                rule_id = f"`{rule['record_id']}`"
                break
        rows.append([str(number), condition, outcome, rule_id, _mode(target.get("props"))])
    if not rows:
        return ""
    lines = ["## Таблица решений", ""] + _TABLE_HEADER
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def _mermaid_section(record: dict[str, Any]) -> str:
    tree = record.get("tree") or {}
    if not tree.get("nodes"):
        return ""
    lines = ["## Диаграмма исходов", "", "```mermaid", "flowchart TD"]
    for node in tree["nodes"]:
        label = _label(node.get("prompt") or node["id"])
        kind = node.get("type")
        shape = ("{{" + label + "}}" if kind == "question" else
                 "[[" + label + "]]" if kind == "subflow" else
                 "([" + label + "])" if kind == "terminal" and _is_agent(record) else "[" + label + "]")
        lines.append(f'    {_mid(node["id"])}{shape}')
    for edge in sorted(tree.get("edges", []), key=lambda e: (e.get("from", ""), e.get("priority") or 0)):
        label = str(edge.get("when") or "").strip()
        lines.append(f'    {_mid(edge["from"])} -->|{_label(label)}| {_mid(edge["to"])}' if label else
                     f'    {_mid(edge["from"])} --> {_mid(edge["to"])}')
    lines.append("```")
    return "\n".join(lines)


def _lineage_section(record: dict[str, Any], rules: list[dict[str, Any]]) -> str:
    deps = [r["target"]["id"] for r in record.get("relations") or []
            if r.get("type_id") == "depends_on" and (r.get("target") or {}).get("id")]
    flow_rules = _flow_rules(record, rules)
    subflows = list(dict.fromkeys(
        str((node.get("props") or {}).get("flow_id")) for node in (record.get("tree") or {}).get("nodes") or []
        if node.get("type") == "subflow" and (node.get("props") or {}).get("flow_id")))
    if not deps and not flow_rules and not subflows:
        return ""
    lines = ["## Lineage"]
    if subflows:
        lines += ["", "Вложенные флоу:", *[f"- `{s}`" for s in subflows]]
    if deps:
        lines += ["", "Зависимости:", *[f"- `{d}`" for d in deps]]
    if flow_rules:
        lines += ["", "Правила флоу:", *[f"- `{r['record_id']}`" + _status_note(r) for r in flow_rules]]
    return "\n".join(lines)


def _terms_section(record: dict[str, Any], terms: list[dict[str, Any]]) -> str:
    used = [r["target"]["id"] for r in record.get("relations") or []
            if r.get("type_id") == "uses_term" and (r.get("target") or {}).get("id")]
    if not used:
        return ""
    lines = ["## Термины"]
    for term_id in used:
        term = next((t for t in terms if t.get("record_id") == term_id), None)
        title = term.get("title", term_id) if term else term_id
        lines.append(f"- `{term_id}` — {title}" + (f": {term['definition']}" if term and term.get("definition") else ""))
    return "\n".join(lines)


def _bfs(edges: list[dict[str, Any]], by_id: dict[str, dict[str, Any]], start: str) -> list[dict[str, Any]]:
    """Путь по минимальному приоритету из start до terminal; защита от циклов."""
    seen: set[str] = set()
    current = start
    steps: list[dict[str, Any]] = []
    while current and current not in seen:
        seen.add(current)
        node = by_id.get(current)
        if node is None:
            break
        steps.append({"node_id": current, "type": node.get("type"),
                      "prompt": node.get("prompt"), "mode": _mode(node.get("props"))})
        if node.get("type") == "terminal":
            break
        outgoing = sorted((e for e in edges if e.get("from") == current),
                          key=lambda e: (e.get("priority") or 0, e.get("to", "")))
        current = outgoing[0]["to"] if outgoing else None
    return steps


def _all_paths(edges: list[dict[str, Any]], by_id: dict[str, dict[str, Any]], start: str) -> list[dict[str, Any]]:
    """Все ациклические пути из start до терминалов (DFS по отсортированным рёбрам)."""
    paths: list[list[dict[str, Any]]] = []
    stack: list[tuple[str, list[str], set[str]]] = [(start, [], {start})]
    while stack:
        node_id, trail, seen = stack.pop()
        node = by_id.get(node_id)
        if node is None:
            continue
        steps = trail + [{"node_id": node_id, "type": node.get("type"),
                          "prompt": node.get("prompt"), "mode": _mode(node.get("props"))}]
        if node.get("type") == "terminal":
            paths.append({"steps": steps})
            continue
        outgoing = sorted((e for e in edges if e.get("from") == node_id),
                          key=lambda e: (e.get("priority") or 0, e.get("to", "")))
        for edge in reversed(outgoing):
            nxt = edge["to"]
            if nxt in seen:
                continue
            stack.append((nxt, steps, seen | {nxt}))
    return paths


_MISSING = {
    "table": ("## Таблица решений", "нет: у записи `{id}` нет дерева решений `tree` (узлы и рёбра) — "
              "добавь его в запись и перерисуй витрину."),
    "mermaid": ("## Диаграмма исходов", "нет: диаграмма строится из дерева решений `tree` записи `{id}`."),
    "lineage": ("## Lineage", "нет: ни одно правило не ссылается на `{id}` ребром `belongs_to`, "
                "зависимостей `depends_on` нет."),
}


def _missing_sections(record_id: str, sections: dict[str, str]) -> dict[str, str]:
    """Обязательные секции ``flow_doc`` без данных — с пометкой «нет» (аудит process-skills-limits, находка 4).

    Витрина бизнес-флоу без ``tree`` иначе теряет «Таблицу решений» и «Диаграмму
    исходов», и ``--write`` пишет документ, который тут же ломает ``validate``.
    Ключи ``sections`` остаются пустыми: пометка — только в полном markdown.
    """
    return {key: f"{heading}\n\n{text.format(id=record_id)}"
            for key, (heading, text) in _MISSING.items() if not sections[key]}


def build_flow_view(record: dict[str, Any], rules: list[dict[str, Any]] | None = None,
                    terms: list[dict[str, Any]] | None = None,
                    at: str | None = None) -> dict[str, Any]:
    """Собрать витрину флоу. ``at`` — старт обхода с узла (walk --at).

    Возвращает {id, title, actor, sections{state,steps,table,mermaid,lineage,terms},
    markdown, walk, walk_all}. Каждый ключ sections — markdown-текст секции
    (пустая строка, если данных нет).
    """
    rules = list(rules or [])
    terms = list(terms or [])
    record_id = str(record.get("record_id", ""))
    title = str(record.get("title", record_id))
    actor = str(record.get("actor", ""))
    sections = {
        "state": _state_section(record),
        "steps": _steps_section(record),
        "table": _agent_table_section(record) if _is_agent(record) else _table_section(record, rules),
        "mermaid": _mermaid_section(record),
        "lineage": _lineage_section(record, rules),
        "terms": _terms_section(record, terms),
    }
    shown = sections if _is_agent(record) else {**sections, **_missing_sections(record_id, sections)}
    present = [k for k in ("state", "steps", "table", "mermaid", "lineage", "terms") if shown[k]]
    body = "\n\n".join(shown[k] for k in present)
    markdown = f"# {title}\n\n**Запись:** `{record_id}`" + (f" · **Актор:** {actor}" if actor else "") + "\n\n" + body
    tree = record.get("tree") or {}
    by_id = {n["id"]: n for n in tree.get("nodes", [])}
    edges = tree.get("edges") or []
    start = at or (tree.get("nodes") or [{}])[0].get("id")
    walk_steps: list[dict[str, Any]] = []
    walk_all: dict[str, Any] = {"paths": []}
    if start:
        walk_steps = _bfs(edges, by_id, start)
        walk_all = {"paths": _all_paths(edges, by_id, start)}
    return {"id": record_id, "title": title, "actor": actor, "sections": sections,
            "markdown": markdown, "walk": {"steps": walk_steps}, "walk_all": walk_all}
