"""``todoc context --for <id>``: a deterministic draft of a context package (wave 19, spec §4.20 item 4, AD-27).

A cheap model prepares context for an expensive one. Gathering is not left to the model (P5): this
module walks the subject's neighbours in the index graph, picks the subject's own sections by their
headings and lays every found line into the eleven sections of template v2 (``task_context`` 0.2),
most important first. Each line is a reference — an id or a section — never a retelling; the hashed
anchor of every source goes to ``derived_from``, so ``stale`` marks the package once a source changes.

The draft is cut to the budget from the tail: lines are taken in section order, the first that does
not fit stops its section and every later one, and the count of dropped lines goes to «Не включено»
with the command that shows them. A section with nothing found keeps the template hint
(``<!-- ЗАПОЛНИ … -->``): ``context.placeholder`` then reminds the model to finish it.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.related_search import build_graph, traverse
from todoc.application.staleness import format_anchor, fragment_hash
from todoc.application.write import slugify
from todoc.typing_system.descriptors import TEMPLATE_PLACEHOLDERS

PURPOSES = ("task", "review", "research", "onboarding", "handoff")
#: Recipient role by purpose when the subject names none (a task record names its ``agent``).
RECIPIENT_BY_PURPOSE = {"task": "coder", "review": "reviewer", "research": "researcher",
                        "onboarding": "orchestrator", "handoff": "orchestrator"}
PREPARED_BY = {"role": "context-manager", "model_class": "cheap"}

GOAL, STATEMENT, LIMITS, DECISIONS, FACTS = ("Цель и критерий готовности", "Постановка", "Ограничения",
                                             "Принятые решения", "Факты и ссылки")
WHERE, VERIFY, TERMS, AVOID, OMITTED, QUESTIONS = ("Где смотреть", "Как проверить", "Термины",
                                                   "Что пробовали и чего не делать", "Не включено",
                                                   "Открытые вопросы")
SECTIONS = (GOAL, STATEMENT, LIMITS, DECISIONS, FACTS, WHERE, VERIFY, TERMS, AVOID, OMITTED, QUESTIONS)

#: Subject headings -> package section, first match wins (substring of the casefolded heading).
HEADING_SECTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (GOAL, ("цель", "критери", "definition of done", "ожидаемое поведение", "goal")),
    (STATEMENT, ("постановка", "сводка", "суть", "summary", "проблема")),
    (LIMITS, ("ограничен", "вне скоупа", "scope")),
    (DECISIONS, ("решени", "decision")),
    (WHERE, ("архитектур", "файлов", "где смотреть")),
    (VERIFY, ("проверк", "воспроизвед", "verify")),
    (FACTS, ("фактическ", "доказательств", "факты")),
    (AVOID, ("чего не делать", "риск", "пробовали")),
    (QUESTIONS, ("вопрос", "предложени")),
)
#: Neighbour type -> package section; any other type is a fact.
TYPE_SECTIONS = {
    "requirement": LIMITS, "constitution": LIMITS, "rule": LIMITS,
    "adr": DECISIONS, "architecture_doc": DECISIONS,
    "code_module": WHERE, "test_suite": WHERE, "task": WHERE, "cli_command": WHERE, "config_option": WHERE,
    "diagnostic_code": WHERE,
    "term": TERMS, "glossary_entry": TERMS,
}
#: Facts first by kind of knowledge, then the rest by type name.
FACT_ORDER = ("task_context", "research_report", "research_note", "state_doc", "spec_doc", "plan", "bug_report",
              "audit_report", "note")
#: Hubs mention everything: as a neighbour a map of content is not a fact, and its anchor would mark the package
#: stale on every regeneration of the map (pilot, audits/context-pack-pilot.md).
HUB_TYPES = frozenset({"moc"})
#: Generated records change on every regeneration: their anchor is the identity, not the file.
GENERATED_TYPES = frozenset({"code_module", "test_suite", "diagnostic_code", "config_option", "cli_command"})
QUOTE_MAX = 700
SKIP_LABELS = ("**Файлы", "**Files", "**Исполнителю")
GOAL_LABELS = ("**Цель:**", "**Goal:**")
GENERIC_HINT = "<!-- ЗАПОЛНИ: раздел не собран автоматически — заполните по источникам или напишите «нет». -->"
_OMITTED_RESERVE = 240


def template_hints(template_text: str | None) -> dict[str, str]:
    """``## Раздел`` -> its ``<!-- ЗАПОЛНИ … -->`` line in the type template (one source of the hints)."""
    hints: dict[str, str] = {}
    current = None
    for line in (template_text or "").splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
        elif current and line.strip().startswith("<!--") and current not in hints:
            hints[current] = line.strip()
    return hints


def _section_body(lines: Sequence[str], start: int, level: int) -> list[str]:
    """Lines after the heading at 1-based ``start`` up to the next heading of ``level`` or higher."""
    out: list[str] = []
    for line in lines[start:]:
        match = re.match(r"^(#{1,6})\s", line)
        if match and len(match.group(1)) <= level:
            break
        out.append(line)
    return out


def first_paragraph(lines: Sequence[str]) -> str:
    """The first paragraph that states something, cut to :data:`QUOTE_MAX`.

    Skipped: headings, comments, table rows, callouts (``>``) and paragraphs opening with a label of
    :data:`SKIP_LABELS` (a plan's file list is «Где смотреть», not the statement). A ``**Цель:**`` line
    of a plan header is the statement by itself.
    """
    paragraphs: list[list[str]] = [[]]
    for line in lines:
        text = line.strip()
        if not text or text.startswith(("#", "<!--", "|", ">")):
            paragraphs.append([])
            continue
        if text.startswith(GOAL_LABELS):
            return _cut(text)
        paragraphs[-1].append(text)
    chosen = next((p for p in paragraphs if p and not p[0].startswith(SKIP_LABELS)), [])
    return _cut(" ".join(chosen))


def _cut(text: str) -> str:
    return text if len(text) <= QUOTE_MAX else text[:QUOTE_MAX - 1].rstrip() + "…"


def section_of_heading(title: str) -> str | None:
    folded = title.casefold()
    for section, words in HEADING_SECTIONS:
        if any(word in folded for word in words):
            return section
    return None


class Draft:
    """Lines per section plus the anchors of their sources, in the order they were found."""

    def __init__(self) -> None:
        self.lines: dict[str, list[tuple[str, str | None]]] = {name: [] for name in SECTIONS}

    def add(self, section: str, line: str, anchor: str | None = None) -> None:
        if all(line != existing for existing, _ in self.lines[section]):
            self.lines[section].append((line, anchor))


def _anchor(root: Path, path: str, **fragment: str) -> str | None:
    dep = {"path": path, **fragment}
    digest, status = fragment_hash(root, dep)
    return format_anchor({**dep, "hash": digest}) if status == "ok" else None


def _document_lines(root: Path, draft: Draft, node: dict[str, Any]) -> None:
    """The subject document's own sections: a reference per matched heading, a quote for the statement."""
    path = str(node["path"])
    text = (root / path).read_text(encoding="utf-8")
    lines = text.replace("\r\n", "\n").split("\n")
    doc = parse_markdown(text)
    stated = False
    for heading in doc.headings:
        if heading.level < 2:
            continue
        section = section_of_heading(heading.title)
        if section is None:
            continue
        anchor = _anchor(root, path, section=heading.title)
        if section == STATEMENT and not stated:
            quote = first_paragraph(_section_body(lines, heading.line, heading.level))
            if quote:
                draft.add(STATEMENT, f"> {quote}\n\n— `{path}`, «{heading.title}».", anchor)
                stated = True
                continue
        draft.add(section, f"- «{heading.title}» — `{path}#{heading.title}`.", anchor)
    if not stated:
        # No statement heading: the intro under the title (or the first paragraph of a file without headings).
        quote = first_paragraph(_section_body(lines, doc.headings[0].line, 1) if doc.headings else lines)
        if quote:
            draft.add(STATEMENT, f"> {quote}\n\n— `{path}`.", _anchor(root, path))


def _record_lines(root: Path, draft: Draft, node: dict[str, Any], data: Mapping[str, Any],
                  docs: Mapping[str, dict[str, Any]]) -> None:
    """A subject record: title and statement fields, plan section of a task, its files and steps."""
    path = str(node["path"])
    title = data.get("title")
    if isinstance(title, str) and title.strip():
        draft.add(GOAL, f"- {title.strip()} — `{node['id']}`.", _anchor(root, path, pointer="/title"))
    for field in ("goal", "description", "summary", "statement"):
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            draft.add(STATEMENT, f"> {first_paragraph(value.splitlines())}\n\n— `{node['id']}`, поле `{field}`.",
                      _anchor(root, path, pointer=f"/{field}"))
    plan = docs.get(str(data.get("plan") or ""))
    section = data.get("plan_section")
    if plan is not None and isinstance(section, str):
        title_wanted = section.strip().lstrip("#").strip()
        heading = next((h for h in plan.get("headings") or [] if str(h.get("title", "")).strip() == title_wanted),
                       None)
        if heading is not None:
            plan_lines = (root / plan["path"]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
            quote = first_paragraph(_section_body(plan_lines, int(heading["line"]), int(heading["level"])))
            anchor = _anchor(root, str(plan["path"]), section=title_wanted)
            draft.add(STATEMENT, f"> {quote or title_wanted}\n\n— `{plan['path']}`, «{title_wanted}».", anchor)
    for field in ("plan", "context"):
        target = docs.get(str(data.get(field) or ""))
        if target is not None:
            label = "план" if field == "plan" else "контекст плана"
            draft.add(FACTS, f"- {label}: {target.get('title') or target['path']} — `{target['document_id']}`.",
                      _anchor(root, str(target["path"])))
    files = data.get("files")
    if isinstance(files, dict):
        for kind in sorted(files):
            for file in files[kind] if isinstance(files[kind], list) else []:
                draft.add(WHERE, f"- `{file}` ({kind}).")
    for step in data.get("steps") if isinstance(data.get("steps"), list) else []:
        if isinstance(step, dict) and isinstance(step.get("verify"), str):
            expected = f" → {step['expected']}" if isinstance(step.get("expected"), str) else ""
            draft.add(VERIFY, f"- `{step['verify']}`{expected}.")


def _fact_key(node: dict[str, Any]) -> tuple[bool, int, str, str]:
    """Live before archived, then by :data:`FACT_ORDER`, type and path."""
    kind = str(node.get("type") or "")
    rank = FACT_ORDER.index(kind) if kind in FACT_ORDER else len(FACT_ORDER)
    return bool(node.get("archived")), rank, kind, str(node.get("path") or "")


def _neighbour_lines(root: Path, draft: Draft, nodes: Sequence[dict[str, Any]],
                     record_data: Mapping[str, Mapping[str, Any]]) -> None:
    for node in sorted(nodes, key=_fact_key):
        kind = str(node.get("type") or "")
        section = TYPE_SECTIONS.get(kind, FACTS)
        status = f", {node['status']}" if node.get("status") else ""
        line = f"- {node.get('title') or node['id']} — `{node['id']}` ({kind}{status})."
        path = str(node["path"])
        anchor = _anchor(root, path, pointer="/record_id") if kind in GENERATED_TYPES else _anchor(root, path)
        draft.add(section, line, anchor)
        facts = (record_data.get(node["id"]) or {}).get("facts")
        file = facts.get("path") if isinstance(facts, dict) else None
        if kind == "test_suite" and isinstance(file, str):
            draft.add(VERIFY, f"- `pytest {file} -q` → passed.")


def inert(text: str) -> str:
    """Quoted text goes through the document template: a literal ``{title}`` there must stay literal."""
    for name in TEMPLATE_PLACEHOLDERS:
        text = text.replace("{" + name + "}", "{\u2060" + name + "}")
    return text


def render(title: str, intro: str, lines: Mapping[str, Sequence[str]], hints: Mapping[str, str]) -> str:
    parts = [f"# {inert(title)}", "", inert(intro), ""]
    for name in SECTIONS:
        parts += [f"## {name}", ""]
        parts += [inert(line) for line in lines.get(name, ())] or [hints.get(name, GENERIC_HINT)]
        parts.append("")
    return "\n".join(parts)


def fit(title: str, intro: str, draft: Draft, hints: Mapping[str, str], budget: int,
        measure: Callable[[str], int] = lambda text: len(text.strip())) -> dict[str, Any]:
    """Take lines in section order while the body fits ``budget``; the tail is cut, the cut is named."""
    taken: dict[str, list[str]] = {name: [] for name in SECTIONS}
    anchors: list[str] = []
    omitted = 0
    limit = budget - _OMITTED_RESERVE
    for name in SECTIONS:
        for line, anchor in draft.lines[name]:
            if omitted:
                omitted += 1
                continue
            taken[name].append(line)
            if measure(render(title, intro, taken, hints)) > limit:
                taken[name].pop()
                omitted += 1
                continue
            if anchor and anchor not in anchors:
                anchors.append(anchor)
    return {"lines": taken, "derived_from": anchors, "omitted": omitted}


def subject_slug(node: dict[str, Any]) -> str:
    """File slug of a subject: a record by its id, a document by its file stem (``HOME``/``README`` by folder)."""
    if node["kind"] == "record":
        return slugify(str(node["id"]).split(":", 1)[-1])
    path = PurePosixPath(str(node["path"]))
    stem = path.stem if path.stem.casefold() not in ("home", "readme", "index") else path.parent.name
    return slugify(stem)


def target_path(node: dict[str, Any], purpose: str) -> tuple[str, bool]:
    """Where the package goes and whether it is the plan folder's ``context.md`` (§4.20 item 3)."""
    path = PurePosixPath(str(node["path"]))
    if node.get("doc_type") == "plan" and path.parent.name == path.stem:
        return (path.parent / "context.md").as_posix(), True
    parts = path.parts
    base = PurePosixPath(*parts[:2], "contexts") if len(parts) > 2 and parts[0] == "projects" else PurePosixPath("contexts")
    return (base / f"{subject_slug(node)}-{purpose}.md").as_posix(), False


def build_pack(root: Path, payload: Mapping[str, Any], subject: str, *, purpose: str = "task", budget: int = 8000,
               as_of: str | None = None, hints: Mapping[str, str] | None = None,
               recipient: str | None = None) -> dict[str, Any]:
    """The draft of a package for ``subject`` (document id, path or record id). ``None`` id → ``error``."""
    graph = build_graph(payload["documents"], payload["records"], payload["relations"],
                        payload.get("mentions") or [])
    node_id = graph.canonical(subject)
    node = graph.nodes.get(node_id)
    if node is None or node["kind"] == "missing":
        return {"error": "context.subject_unresolved", "subject": subject}
    record_data = {str(r["record_id"]): r.get("data") or {} for r in payload["records"]}
    docs = {str(d["document_id"]): d for d in payload["documents"]}
    draft = Draft()
    data = record_data.get(node_id, {})
    if node["kind"] == "record":
        _record_lines(root, draft, node, data, docs)
    elif node.get("format") == "markdown":
        _document_lines(root, draft, node)
    walk = traverse(graph, [node_id], depth=1)
    neighbours = [graph.nodes[other] for other in walk.reached[1:]
                  if graph.nodes[other]["kind"] != "missing" and graph.nodes[other].get("type") not in HUB_TYPES]
    _neighbour_lines(root, draft, neighbours, record_data)
    role = recipient or (data.get("agent") if isinstance(data.get("agent"), str) else None) \
        or RECIPIENT_BY_PURPOSE[purpose]
    title = f"{node.get('title') or node_id}: контекст ({purpose})"
    intro = (f"Контекст-пакет к `{node_id}` для роли {role} ({purpose}). Черновик собран `todoc context --for` "
             f"детерминированно: строки — ссылки, подробности — по id; сожмите и проверьте до передачи.")
    fitted = fit(title, intro, draft, hints or {}, budget)
    if fitted["omitted"]:
        fitted["lines"][OMITTED].append(
            f"- Не вошло в бюджет {budget}: {fitted['omitted']} строк — `todoc context --for {node_id} --budget "
            f"{budget * 2}` или `todoc relations search --from {node_id}`.")
    body = render(title, intro, fitted["lines"], hints or {})
    path, in_plan_folder = target_path(node, purpose)
    attributes: dict[str, Any] = {"subject": [node_id], "purpose": purpose, "prepared_by": dict(PREPARED_BY),
                                  "prepared_for": {"role": role, "model_class": "smart"}, "budget": budget}
    if in_plan_folder:
        attributes["plan"] = node_id
    if as_of:
        attributes["as_of"] = as_of
    attributes["derived_from"] = fitted["derived_from"]
    return {"subject": {"id": node_id, "kind": node["kind"], "type": node.get("type"), "title": node.get("title"),
                        "path": node["path"]},
            "purpose": purpose, "budget": budget, "chars": len(body.strip()), "omitted": fitted["omitted"],
            "truncated": fitted["omitted"] > 0, "path": path, "title": title, "attributes": attributes,
            "sections": {name: fitted["lines"][name] for name in SECTIONS}, "markdown": body}
