"""Cross-type status overview of plans and ideas (``todoc plan portfolio``, bug-no-plans-ideas-implementation-overview).

One read answers "what is open, deferred, done or dropped" across document types
whose status words differ: each type maps its statuses onto shared phases through
``status_phases`` (see :func:`todoc.typing_system.descriptors.status_phase`).
The coverage section lists disagreements between plans and the ideas they cover;
it only reports them — status transitions stay with the ``todoc-transitions`` skill.

Pure functions: no I/O, no writes (wave checks get document texts from the CLI). Filtering by phase, projection and paging belong
to the CLI handler.
"""

from __future__ import annotations

import re
from typing import Any

from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.documents import document_origin
from todoc.domain.projects import project_of
from todoc.typing_system.descriptors import PHASES, UNKNOWN_PHASE, status_phase

#: Types reported when ``--doc-type`` is not given.
DEFAULT_TYPES: tuple[str, ...] = ("plan", "idea", "after_plan")


def _type_key(type_id: str) -> str:
    """Legacy kebab spelling (``after-plan``) matches its snake_case form (``after_plan``)."""
    return type_id.replace("-", "_")

#: Every phase an item can carry, in reporting order.
ALL_PHASES: tuple[str, ...] = (*PHASES, UNKNOWN_PHASE)

#: Item fields, in output order (``covers`` / ``covered_by`` only when non-empty).
FIELDS: tuple[str, ...] = ("id", "path", "title", "doc_type", "status", "phase", "covers", "covered_by")

#: Example ids carried by one ``portfolio.unmapped_status`` warning.
_EXAMPLES = 5


def _covers(doc: dict[str, Any]) -> list[str]:
    value = doc.get("attributes", {}).get("covers")
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(item.strip() for item in value if isinstance(item, str) and item.strip()))


def _entry(doc: dict[str, Any], descriptors: dict[str, dict[str, Any]]) -> dict[str, Any]:
    status = doc.get("lifecycle_status")
    entry: dict[str, Any] = {"id": doc["document_id"], "path": doc["path"], "title": doc["title"],
                             "doc_type": doc["doc_type"], "status": status,
                             "phase": status_phase(descriptors.get(doc["doc_type"], {}), status)}
    if covers := _covers(doc):
        entry["covers"] = covers
    return entry


def _coverage(entries: list[dict[str, Any]], known_ids: set[str]) -> dict[str, list[Any]]:
    by_id = {entry["id"]: entry for entry in entries}
    dangling: list[dict[str, str]] = []
    for entry in entries:
        for target in entry.get("covers", []):
            if target not in known_ids:
                dangling.append({"plan": entry["id"], "target": target})

    def owners_in(idea_id: str, phases: tuple[str, ...]) -> list[str]:
        return [owner for owner in by_id[idea_id].get("covered_by", []) if by_id[owner]["phase"] in phases]

    ideas = [entry for entry in entries if entry["doc_type"] == "idea"]
    live = ("open", "deferred", "done", UNKNOWN_PHASE)
    return {
        "orphan_ideas": [idea["id"] for idea in ideas
                         if idea["phase"] == "open" and not owners_in(idea["id"], live)],
        "planned_without_plan": [idea["id"] for idea in ideas
                                 if idea["status"] == "planned" and not owners_in(idea["id"], ("open",))],
        "done_plan_open_ideas": [
            {"plan": entry["id"], "ideas": open_ideas}
            for entry in entries if entry["phase"] == "done"
            if (open_ideas := [target for target in entry.get("covers", [])
                               if target in by_id and by_id[target]["doc_type"] == "idea"
                               and by_id[target]["phase"] == "open"])
        ],
        "duplicate_assignments": [
            {"idea": idea["id"], "plans": owners}
            for idea in ideas if len(owners := owners_in(idea["id"], ("open",))) > 1
        ],
        "dangling_covers": dangling,
    }


def build_portfolio(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]], *,
                    types: tuple[str, ...] = DEFAULT_TYPES) -> dict[str, Any]:
    """Items with comparable phases, phase counts, coverage findings and warnings.

    ``documents`` are index entries (``docs list`` source). JSON mirrors under
    ``records/`` repeat their markdown source and are left out. ``types`` selects
    the items; coverage is computed over every authored document, so narrowing
    ``--doc-type`` never turns a covered idea into an orphan. A ``covers`` target is
    matched against every indexed document id: ``dangling_covers`` means the target
    does not exist at all.
    """
    known_ids = {doc["document_id"] for doc in documents}
    entries = [_entry(doc, descriptors)
               for doc in sorted((doc for doc in documents if document_origin(doc) == "document"),
                                 key=lambda doc: (doc["path"], doc["document_id"]))]
    by_id = {entry["id"]: entry for entry in entries}
    for entry in entries:
        for target in entry.get("covers", []):
            if target in by_id:
                by_id[target].setdefault("covered_by", []).append(entry["id"])
    wanted = {_type_key(type_id) for type_id in types}
    items = [entry for entry in entries if _type_key(entry["doc_type"]) in wanted]
    unmapped: dict[tuple[str, str | None], list[str]] = {}
    by_phase = dict.fromkeys(ALL_PHASES, 0)
    for item in items:
        by_phase[item["phase"]] += 1
        if item["phase"] == UNKNOWN_PHASE:
            unmapped.setdefault((item["doc_type"], item["status"]), []).append(item["id"])
    warnings = [
        {"code": "portfolio.unmapped_status", "severity": "warning", "path": "",
         "message": (f"{len(ids)} {doc_type} document(s) with status {status!r} have no phase: "
                     f"the type does not map this status in status_phases."),
         "evidence": ", ".join(ids[:_EXAMPLES]) + (" …" if len(ids) > _EXAMPLES else "")}
        for (doc_type, status), ids in sorted(unmapped.items(), key=lambda pair: (pair[0][0], str(pair[0][1])))
    ]
    return {
        "types": list(types),
        "counts": {"total": len(items), "by_phase": by_phase},
        "items": items,
        "coverage": _coverage(entries, known_ids),
        "warnings": warnings,
    }


def coverage_is_empty(coverage: dict[str, list[Any]]) -> bool:
    return not any(coverage.values())


# --- отчёт по планам и идеям (план plan-report-command, задача 1) -------------

#: Phases shown by ``plan report`` when ``--phase`` is not given.
REPORT_PHASES: tuple[str, ...] = ("open", "deferred", "unknown")

_CHECKBOX_RE = re.compile(r"^\s*[-*+]\s*\[([ xX])\](?:\s+(.*))?$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")


def progress_of(text: str) -> dict[str, Any]:
    """Checkbox progress of one Markdown document, ignoring fenced code blocks.

    Returns flat fields for ``plan report`` items: counts, rounded percent and
    the first unchecked checkbox with the nearest preceding heading. With no
    checkboxes the counts are zero and ``progress_percent``/``next_step`` are
    ``None``.
    """
    headings = [(heading.line, heading.title) for heading in parse_markdown(text).headings]
    done = total = 0
    next_step: str | None = None
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _CHECKBOX_RE.match(line)
        if match is None:
            continue
        total += 1
        if match.group(1).lower() == "x":
            done += 1
            continue
        if next_step is None:
            label = (match.group(2) or "").strip()
            section = next((title for heading_line, title in reversed(headings) if heading_line <= lineno), None)
            next_step = f"{section}: {label}" if section else label
    return {
        "steps_done": done,
        "steps_total": total,
        "progress_percent": round(done * 100 / total) if total else None,
        "next_step": next_step,
    }


def plan_report_candidates(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]], *,
                           types: tuple[str, ...] = DEFAULT_TYPES, phases: tuple[str, ...] = REPORT_PHASES,
                           projects: set[str] | frozenset[str] | None = None) -> list[dict[str, Any]]:
    """Authored markdown documents of the selected types/phases/projects — texts to read for the report."""
    wanted_types = {_type_key(type_id) for type_id in types}
    wanted_phases = set(phases)
    allowed = None if projects is None else set(projects)
    result: list[dict[str, Any]] = []
    for doc in sorted(documents, key=lambda item: item["path"]):
        if (document_origin(doc) != "document" or doc.get("format") != "markdown"
                or _type_key(doc["doc_type"]) not in wanted_types):
            continue
        phase = status_phase(descriptors.get(doc["doc_type"], {}), doc.get("lifecycle_status"))
        if phase not in wanted_phases:
            continue
        if allowed is not None and project_of(doc["path"]) not in allowed:
            continue
        result.append(doc)
    return result


def build_plan_report(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]],
                      texts: dict[str, str], *, types: tuple[str, ...] = DEFAULT_TYPES,
                      phases: tuple[str, ...] = REPORT_PHASES,
                      projects: set[str] | frozenset[str] | None = None) -> dict[str, Any]:
    """Flat report items with project, updated date, checkbox progress and next step.

    Reuses :func:`build_portfolio` for phases/type mapping/warnings, filters by
    phases and projects, attaches progress from ``texts``, and drops coverage and
    idea-link fields (they stay with ``plan portfolio``).
    """
    portfolio = build_portfolio(documents, descriptors, types=types)
    wanted_phases = set(phases)
    allowed = None if projects is None else set(projects)
    docs_by_path = {doc["path"]: doc for doc in documents if document_origin(doc) == "document"}
    items: list[dict[str, Any]] = []
    by_phase = dict.fromkeys(ALL_PHASES, 0)
    for entry in portfolio["items"]:
        if entry["phase"] not in wanted_phases:
            continue
        project = project_of(entry["path"])
        if allowed is not None and project not in allowed:
            continue
        item = {**entry, "project": project, "updated": docs_by_path[entry["path"]].get("updated")}
        progress = progress_of(texts[entry["path"]]) if entry["path"] in texts else None
        if progress is not None and progress["steps_total"]:
            item.update(progress)
        else:
            item.update({"steps_done": None, "steps_total": None,
                         "progress_percent": None, "next_step": None})
        item.pop("covers", None)
        item.pop("covered_by", None)
        items.append(item)
        by_phase[entry["phase"]] += 1
    items.sort(key=lambda item: (item["project"] or "", item["path"], item["id"]))
    return {
        "types": portfolio["types"],
        "phases": list(phases),
        "counts": {"total": len(items), "by_phase": by_phase},
        "items": items,
        "warnings": portfolio["warnings"],
    }


# --- волновые ключи (план bmad-wave-planning-skills, задача 3) -----------------

#: The four plain-language theses every wave card carries (plan bmad §4.3).
WAVE_THESES: tuple[str, ...] = ("Суть простыми словами", "Зачем делаем сейчас", "Что получим на выходе",
                                "Чего в этой волне ТОЧНО НЕ делаем")
#: Plan types whose open documents take part in wave checks and file collisions.
WAVE_TYPES: tuple[str, ...] = ("plan", "roadmap")
_WAVE_HEADING = re.compile(r"^Волна\s+(\S+?)\s*:\s*(.*)$")
_PASSPORT = "Технический паспорт"
_SUMMARY = "Резюме волны"
#: Raw identifiers a busy reader must not meet in the human layer of a card.
_JARGON = re.compile(r"[\w./-]+\.py\b|\bdoc:[^\s`)\]]*|sha256:[0-9a-f]*")
_TOUCH_LINE = re.compile(r"^\s*[-*]\s*(?:\*\*)?(?:Create|Modify|Delete|Test)(?::\*\*|\*\*:|:)\s*`([^`\s]+)`")


def wave_candidates(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]],
                    *, phases: tuple[str, ...] = ("open",)) -> list[dict[str, Any]]:
    """Authored ``plan`` / ``roadmap`` documents in the selected phases — the texts the CLI must read."""
    return [doc for doc in sorted(documents, key=lambda doc: doc["path"])
            if document_origin(doc) == "document" and doc.get("format") == "markdown"
            and _type_key(doc["doc_type"]) in WAVE_TYPES
            and status_phase(descriptors.get(doc["doc_type"], {}), doc.get("lifecycle_status")) in phases]


def _theses(lines: list[str]) -> tuple[list[str], list[str]]:
    """Missing theses and raw identifiers found inside the theses of one card."""
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        label = next((name for name in WAVE_THESES if name in line), None)
        if label is not None:
            current = label
            found.setdefault(label, []).append(line)
        elif current is not None and line.strip() and not line.lstrip().startswith("#") and _PASSPORT not in line:
            found[current].append(line)
        else:
            current = None
    jargon = sorted({match.group(0) for text in found.values() for line in text for match in _JARGON.finditer(line)})
    return [name for name in WAVE_THESES if name not in found], jargon


def _card(doc: dict[str, Any], wave: str | None, title: str, lines: list[str], *,
          heading_ok: bool) -> dict[str, Any]:
    missing, jargon = _theses(lines)
    if not heading_ok:
        missing.insert(0, "heading")
    return {"id": doc["document_id"], "path": doc["path"], "wave": wave, "title": title,
            "missing": missing, "jargon": jargon}


def _roadmap_cards(doc: dict[str, Any], text: str) -> list[dict[str, Any]]:
    parsed = parse_markdown(text)
    lines = text.splitlines()
    waves = [(index, heading) for index, heading in enumerate(parsed.headings)
             if heading.level == 3 and heading.title.startswith("Волна")]
    if not waves:
        return [{"id": doc["document_id"], "path": doc["path"], "wave": None, "title": "",
                 "missing": ["waves"], "jargon": []}]
    cards = []
    for index, heading in waves:
        end = next((later.line - 1 for later in parsed.headings[index + 1:] if later.level <= 3), len(lines))
        match = _WAVE_HEADING.match(heading.title)
        title = match.group(2).strip() if match else ""
        wave = f"Волна {match.group(1)}" if match else heading.title
        cards.append(_card(doc, wave, title, lines[heading.line:end], heading_ok=bool(title)))
    return cards


def _plan_card(doc: dict[str, Any], text: str) -> dict[str, Any]:
    parsed = parse_markdown(text)
    lines = text.splitlines()
    top = next((heading for heading in parsed.headings if heading.level == 1), None)
    match = _WAVE_HEADING.match(top.title) if top is not None else None
    title = match.group(2).strip() if match else ""
    summary = any(_SUMMARY in line for line in lines)
    wave = f"Волна {match.group(1)}" if match else f"Волна {doc['attributes']['wave']}"
    start = top.line if top is not None else 0
    end = next((heading.line - 1 for heading in parsed.headings if heading.level == 2 and heading.line > start),
               len(lines))
    return _card(doc, wave, title, lines[start:end], heading_ok=bool(title) or summary)


def _touched(doc: dict[str, Any], text: str) -> list[str]:
    value = doc.get("attributes", {}).get("files_touched")
    declared = [value] if isinstance(value, str) else value if isinstance(value, list) else []
    found = [str(item).strip() for item in declared if str(item).strip()]
    found += [match.group(1) for line in text.splitlines() if (match := _TOUCH_LINE.match(line))]
    return list(dict.fromkeys(found))


def touched_files(doc: dict[str, Any], text: str) -> list[str]:
    """Files a plan declares in ``files_touched`` or ``- Create:/Modify:`` lines."""
    return _touched(doc, text)


def _depends(doc: dict[str, Any]) -> list[str]:
    value = doc.get("attributes", {}).get("depends_on_waves")
    items = [value] if isinstance(value, (str, int)) else value if isinstance(value, list) else []
    return [str(item).strip() for item in items if str(item).strip()]


def _resolve_wave(dep: str, doc: dict[str, Any], plans: list[dict[str, Any]]) -> dict[str, Any] | None:
    """A dependency is a document id/path, or a wave number within the same roadmap."""
    for other in plans:
        if dep in (other["document_id"], other["path"]):
            return other
    number = dep.removeprefix("Волна").strip()
    roadmap = doc.get("attributes", {}).get("roadmap")
    return next((other for other in plans if other is not doc
                 and str(other.get("attributes", {}).get("wave", "")).strip() == number
                 and other.get("attributes", {}).get("roadmap") == roadmap), None)


def wave_report(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]],
                texts: dict[str, str]) -> dict[str, Any]:
    """``file_collisions``, ``wave_cards_lint``, ``ready_waves`` and dependency warnings.

    ``texts`` maps the paths of :func:`wave_candidates` to their text (read by the CLI,
    so this stays pure). Cards are checked in open ``roadmap`` documents (every
    ``### Волна N: …`` section) and open plans with a ``wave`` field (the ``# Волна N: …``
    title or a ``Резюме волны`` block, plus the theses above the first ``##``). Collisions
    compare ``files_touched`` and the first path of ``- Create:/Modify:/Delete:/Test:``
    lines between open plans. A wave plan is ready when every ``depends_on_waves`` entry
    resolves to a plan in the ``done`` phase.
    """
    open_docs = [doc for doc in wave_candidates(documents, descriptors) if doc["path"] in texts]
    done_docs = [doc for doc in wave_candidates(documents, descriptors, phases=("done",))
                 if doc["path"] in texts]

    def owners_of(docs: list[dict[str, Any]]) -> dict[str, list[str]]:
        result: dict[str, list[str]] = {}
        for doc in docs:
            for path in touched_files(doc, texts[doc["path"]]):
                result.setdefault(path, []).append(doc["document_id"])
        return result

    owners = owners_of(open_docs)
    done_owners = owners_of(done_docs)
    cards: list[dict[str, Any]] = []
    for doc in open_docs:
        text = texts[doc["path"]]
        if _type_key(doc["doc_type"]) == "roadmap":
            cards += _roadmap_cards(doc, text)
        elif str(doc.get("attributes", {}).get("wave", "")).strip():
            cards.append(_plan_card(doc, text))
    plans = [doc for doc in sorted(documents, key=lambda doc: doc["path"])
             if document_origin(doc) == "document" and _type_key(doc["doc_type"]) in WAVE_TYPES]
    ready: list[str] = []
    warnings: list[dict[str, Any]] = []
    for doc in open_docs:
        if not str(doc.get("attributes", {}).get("wave", "")).strip() and not _depends(doc):
            continue
        closed = True
        for dep in _depends(doc):
            target = _resolve_wave(dep, doc, plans)
            if target is None:
                warnings.append({"code": "portfolio.unknown_wave_dependency", "severity": "warning",
                                 "path": doc["path"], "evidence": dep,
                                 "message": f"depends_on_waves: {dep!r} does not resolve to a plan."})
                closed = False
            elif status_phase(descriptors.get(target["doc_type"], {}), target.get("lifecycle_status")) != "done":
                closed = False
        if closed:
            ready.append(doc["document_id"])
    return {
        "file_collisions": [{"file": path, "plans": ids} for path, ids in sorted(owners.items()) if len(ids) > 1],
        "done_collisions": [
            {"file": path, "open": owners[path], "done": done_owners[path]}
            for path in sorted(set(owners) & set(done_owners))
        ],
        "wave_cards_lint": cards,
        "ready_waves": ready,
        "warnings": warnings,
    }


def wave_cards_failing(cards: list[dict[str, Any]]) -> bool:
    return any(card["missing"] or card["jargon"] for card in cards)
