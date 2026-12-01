"""Derived skill index: a Markdown table of contents and an AGENTS.md block.

Both are pure renderings of the vault (``router`` order); nothing is written
here. The AGENTS.md block serves harnesses without native skills: it lists
top-level sections with descriptions and tells the agent to open a section
with ``tree --within`` and then ``read`` a skill. Skills themselves are listed
only while the vault is small (``LIST_LIMIT``); a larger vault stays a cascade.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Literal

from skill_manager.errors import SkillError
from skill_manager.model import SectionMeta, SkillInfo
from skill_manager.tree import match_skills, router

DERIVED = "<!-- derived: skill-manager render_index — не править руками -->"
BEGIN = "<!-- skill-manager:skills:begin -->"
END = "<!-- skill-manager:skills:end -->"
LIST_LIMIT = 30


def _item(row: Mapping[str, Any], indent: str = "") -> str:
    muted = " [muted]" if row["muted"] else ""
    return f"{indent}- `{row['name']}` — {row['description']} ({row['path']}){muted}"


def _subtree(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta], parent: str,
             show_all: bool) -> list[dict[str, Any]]:
    """Skill rows under ``parent`` in index order: own skills first, then each child section."""
    rows = router(skills, sections, parent, show_all=show_all)
    own = [r for r in rows if r["kind"] == "skill"]
    for row in rows:
        if row["kind"] == "section":
            own += _subtree(skills, sections, row["path"], show_all)
    return own


def _markdown(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta], show_all: bool) -> list[str]:
    lines = [DERIVED, "# Skills"]

    def emit(parent: str) -> None:
        rows = router(skills, sections, parent, show_all=show_all)
        items = [_item(r) for r in rows if r["kind"] == "skill"]
        if items:
            lines.extend(["", *items])
        for row in rows:
            if row["kind"] == "section":
                lines.extend(["", f"## {row['path']}" + (f" — {row['title']}" if row["title"] else "")])
                if row["description"]:
                    lines.extend(["", row["description"]])
                emit(row["path"])

    emit(".")
    return lines


def _section_line(row: Mapping[str, Any]) -> str:
    label = f"- `{row['path']}/`"
    if row["title"]:
        label += f" — {row['title']}" + (f": {row['description']}" if row["description"] else "")
    elif row["description"]:
        label += f" — {row['description']}"
    count = row["count"]
    return f"{label} ({count} skill{'' if count == 1 else 's'})"


def _agents_md(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta], show_all: bool,
               command: str) -> list[str]:
    listed = len(match_skills(skills, show_all=show_all)) <= LIST_LIMIT
    lines = [BEGIN, DERIVED, "## Skills", "",
             f"Skills are loaded on demand: open a section with `{command} tree --within <section>`, "
             f"then read a skill with `{command} read <path>`.", ""]
    rows = router(skills, sections, ".", show_all=show_all)
    if listed:
        lines.extend(_item(r) for r in rows if r["kind"] == "skill")
    for row in rows:
        if row["kind"] == "section":
            lines.append(_section_line(row))
            if listed:
                lines.extend(_item(r, "  ") for r in _subtree(skills, sections, row["path"], show_all))
    lines.append(END)
    return lines


def render_index(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta], *, show_all: bool = False,
                 fmt: Literal["markdown", "agents-md"] = "markdown", command: str = "skill-manager") -> str:
    """The index text; ``command`` prefixes the ``tree`` / ``read`` hints of the AGENTS.md block."""
    lines = _markdown(skills, sections, show_all) if fmt == "markdown" \
        else _agents_md(skills, sections, show_all, command)
    return "\n".join(lines) + "\n"


def splice_block(text: str, block: str) -> str:
    """Replace the marked block in ``text`` (markers included) or append it at the end.

    Text outside the markers never changes, so splicing twice is a no-op.
    """
    if not (BEGIN in block and END in block and block.index(BEGIN) < block.index(END)):
        raise SkillError("The block has no skill-manager markers.", "skills.index_markers", "validation")
    start, end = text.find(BEGIN), text.find(END)
    body = block.rstrip("\n")
    if start == -1 and end == -1:
        base = text.rstrip("\n")
        return (base + "\n\n" if base else "") + body + "\n"
    if start == -1 or end < start:
        raise SkillError(f"Broken skill-manager markers: expected {BEGIN} before {END}.",
                         "skills.index_markers", "validation")
    return text[:start] + body + text[end + len(END):]
