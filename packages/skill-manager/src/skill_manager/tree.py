"""Slice, cascade and text tree of a vault.

The slice (``within``, mute, ``query``) is separate from the depth: depth only
limits which skill rows are printed, and sections deeper than the depth are
folded with a cascading count. :func:`router` (API) and :func:`fold_sections`
(CLI tree) are the same cascade in two shapes: for one node they yield the
same child sections with the same counts.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from skill_manager.model import SectionMeta, SkillInfo

_NO_ORDER = 10**9


def within_depth(path: str, within: str, max_depth: int) -> bool:
    """``path`` lies under ``within`` and has at most ``max_depth`` parts relative to it."""
    relative = PurePosixPath(path)
    base = PurePosixPath(within)
    return relative.is_relative_to(base) and len(relative.relative_to(base).parts) <= max_depth


def _search_text(meta: SectionMeta) -> str:
    return " ".join([meta.title, meta.description, "|".join(meta.aliases), " ".join(meta.tags)]).lower()


def match_skills(skills: Sequence[SkillInfo], *, within: str = ".", show_all: bool = False,
                 query: str | None = None,
                 sections: Mapping[str, SectionMeta] | None = None) -> list[SkillInfo]:
    """The slice without the depth limit: ``within``, mute and ``query``.

    ``query`` is a lowercase substring of the skill ``name``, ``description`` or
    ``path``, or the skill lies in a section (or a subsection of it) whose
    title, description, aliases or tags contain it.
    """
    base = PurePosixPath(within)
    matched = [s for s in skills if (show_all or not s.muted) and PurePosixPath(s.path).is_relative_to(base)]
    if query:
        q = query.lower()
        hit = {path for path, meta in (sections or {}).items() if q in _search_text(meta)}
        matched = [s for s in matched
                   if q in s.name.lower() or q in s.description.lower() or q in s.path.lower()
                   or any(s.section == ms or s.section.startswith(ms + "/") for ms in hit)]
    return matched


def filter_skills(skills: Sequence[SkillInfo], *, within: str = ".", max_depth: int = 6,
                  show_all: bool = False, query: str | None = None,
                  sections: Mapping[str, SectionMeta] | None = None) -> list[SkillInfo]:
    """Printed skill rows: the slice of :func:`match_skills` limited by ``max_depth``."""
    return [s for s in match_skills(skills, within=within, show_all=show_all, query=query, sections=sections)
            if within_depth(s.path, within, max_depth)]


def vault_counts(skills: Sequence[SkillInfo]) -> dict[str, int]:
    """Whole-vault counters: skills, top-level sections and muted skills."""
    return {"skills": len(skills),
            "sections": len({s.section.split("/")[0] for s in skills if s.section}),
            "muted": sum(1 for s in skills if s.muted)}


def skills_fold(within: str, max_depth: int, paths: Sequence[str]) -> tuple[dict[str, int], set[str]]:
    """Cascading folder counts and folded sections of a slice.

    ``cascade[folder]`` is the number of sliced skills strictly inside the
    folder, at any depth (``within`` itself included). A section is folded
    when it sits exactly at the depth boundary and has a skill deeper than
    the boundary.
    """
    base = PurePosixPath(within)
    cascade: dict[str, int] = {}
    collapsed: set[str] = set()
    for path in paths:
        parts = PurePosixPath(path).relative_to(base).parts
        for depth in range(len(parts)):
            folder = (base / "/".join(parts[:depth])).as_posix() if depth else within
            cascade[folder] = cascade.get(folder, 0) + 1
        if len(parts) > max_depth:
            collapsed.add((base / "/".join(parts[:max_depth])).as_posix() if max_depth else within)
    return cascade, collapsed


def fold_sections(matched: Sequence[SkillInfo], within: str, max_depth: int,
                  sections: Mapping[str, SectionMeta]) -> list[dict[str, Any]]:
    """Folder nodes of the slice sorted by path: ``path, title, description, count, collapsed``."""
    cascade, collapsed = skills_fold(within, max_depth, [s.path for s in matched])
    empty = SectionMeta("")
    return [{"path": path, "title": sections.get(path, empty).title,
             "description": sections.get(path, empty).description,
             "count": count, "collapsed": path in collapsed}
            for path, count in sorted(cascade.items())]


def section_dicts(sections: Mapping[str, SectionMeta]) -> dict[str, dict[str, Any]]:
    """Plain ``{path: {title, description, order}}`` view used by the text tree."""
    return {path: {"title": meta.title, "description": meta.description, "order": meta.order}
            for path, meta in sections.items()}


def section_sort_key(section: str, sections: Mapping[str, Mapping[str, Any]]) -> tuple[int, str]:
    order = (sections.get(section) or {}).get("order")
    return (order if isinstance(order, int) else _NO_ORDER, section)


def _unmuted(path: str) -> str:
    return "/".join(part.lstrip("!") for part in path.split("/"))


def router(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta], parent: str = ".",
           *, show_all: bool = False) -> list[dict[str, Any]]:
    """Direct children of ``parent``: sections first, then skills; descriptions only, never bodies."""
    parent = PurePosixPath(parent).as_posix()
    visible = match_skills(skills, within=parent, show_all=show_all)
    own = "" if parent == "." else parent
    child_sections = [f for f in fold_sections(visible, parent, 1, sections)
                      if f["path"] != parent and PurePosixPath(f["path"]).parent.as_posix() == parent]
    plain = section_dicts(sections)
    child_sections.sort(key=lambda f: section_sort_key(f["path"], plain))
    rows: list[dict[str, Any]] = [{"kind": "section", "path": f["path"], "title": f["title"],
                                   "description": f["description"], "count": f["count"]}
                                  for f in child_sections]
    rows.extend({"kind": "skill", "path": s.path, "name": s.name, "description": s.description, "muted": s.muted}
                for s in sorted((s for s in visible if s.section == own), key=lambda s: _unmuted(s.path)))
    return rows


def render_tree_text(rows: Sequence[Mapping[str, Any]], counts: Mapping[str, int], truncated: bool,
                     sections: Mapping[str, Mapping[str, Any]], fields: tuple[str, ...], *,
                     cascade: Mapping[str, int], collapsed: set[str], root_label: str = "skills") -> str:
    """ASCII tree: descriptions on stdout, ``[!]`` for muted skills, ``▸`` for folded sections.

    A section count is cascading over the whole slice; a section on the depth
    boundary with hidden skills prints as ``name/ — title (N) ▸``.
    """
    lines = [f"{root_label}/  ({counts['skills']} skills, {counts['sections']} sections, "
             f"{counts['muted']} muted){' [truncated]' if truncated else ''}"]
    by_section: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        by_section.setdefault(row["section"], []).append(row)
    children: dict[str, set[str]] = {}
    for section in (by_section.keys() | {c for c in collapsed if c != "."}) - {""}:
        parts = section.split("/")
        for i in range(len(parts)):
            children.setdefault("/".join(parts[:i]), set()).add("/".join(parts[: i + 1]))

    def _render(node: str, depth: int) -> None:
        own = sorted(by_section.get(node, []), key=lambda x: str(x["path"]).lstrip("!"))
        meta = sections.get(node) or {}
        if node:
            label = f"{node.split('/')[-1]}/"
            if meta.get("title"):
                label += f" — {meta['title']}" + (f": {meta['description']}" if meta.get("description") else "")
            fold = " ▸" if node in collapsed else ""
            lines.append("  " * depth + f"{label} ({cascade.get(node, 0)}){fold}")
        for row in own:
            details = {name: row[name] for name in fields if name in row}
            label = details.get("name", details["path"])
            if details.get("muted"):
                label = f"[!] {label}"
            lines.append("  " * (depth + 1) + f"{label}  {details.get('description', '')}")
        for child in sorted(children.get(node, set()), key=lambda c: section_sort_key(c, sections)):
            _render(child, depth + 1)

    _render("", 0)
    return "\n".join(lines)
