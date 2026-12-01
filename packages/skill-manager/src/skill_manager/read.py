"""Bounded, verified read of one skill (progressive disclosure).

The tree and the router show descriptions only; the body of ``SKILL.md`` is
read one skill at a time, under a character budget or a line range. The read
is verified: the file hash is taken first, the bytes must still match it, and
the front matter must still carry the scanned ``name`` and ``description``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from skill_manager import fsio
from skill_manager.errors import SkillError
from skill_manager.frontmatter import parse_front_matter as _default_parser
from skill_manager.hashing import file_hash
from skill_manager.model import Diagnostic, FrontMatterParser, SkillInfo
from skill_manager.paths import within

DEFAULT_BUDGET = 4000


@dataclass(frozen=True)
class SkillContent:
    skill: SkillInfo
    name: str
    description: str
    content: str
    hash: str
    truncated: bool
    source_len: int


def parse_line_range(line_range: str) -> tuple[int, int]:
    """Parse ``N`` or ``N-M`` into a 1-based inclusive range (``usage.invalid_line_range``)."""
    start_s, sep, end_s = line_range.partition("-")
    try:
        start = int(start_s)
        end = int(end_s) if sep and end_s else start
    except ValueError as exc:
        raise SkillError(f"Invalid --line-range: {line_range!r} (expected N or N-M)",
                         "usage.invalid_line_range", "validation") from exc
    if start < 1 or end < start:
        raise SkillError(f"Invalid --line-range: {line_range!r} (expected N or N-M, N >= 1, M >= N)",
                         "usage.invalid_line_range", "validation")
    return start, end


def _unmuted(path: str) -> str:
    return "/".join(part.lstrip("!") for part in path.split("/"))


def resolve_skill(skills: Sequence[SkillInfo], findings: Sequence[Diagnostic], scope: str) -> SkillInfo:
    """Skill at ``scope`` (vault-relative; a trailing ``SKILL.md`` and the mute mark are optional).

    The mute mark may sit on any segment: ``coding/legacy`` finds ``coding/!legacy`` and
    ``!coding/legacy``; an exact path wins over a muted one.

    A scanner finding for that ``SKILL.md`` turns into its own code (incomplete);
    otherwise a missing skill is ``skills.not_found``.
    """
    wanted = PurePosixPath(scope)
    if wanted.name == "SKILL.md":
        wanted = wanted.parent
    path = wanted.as_posix()
    bare = _unmuted(path)
    skill = next((item for item in skills if item.path == path), None) or next(
        (item for item in skills if _unmuted(item.path) == bare), None)
    if skill is not None:
        return skill
    issue = next((item for item in findings
                  if item["path"] in (f"{path}/SKILL.md", "SKILL.md" if path == "." else "")), None)
    if issue is not None:
        raise SkillError(str(issue["message"]), str(issue["code"]), "incomplete")
    raise SkillError(f"Skill not found: {scope}", "skills.not_found")


def read_skill(vault_root: Path, skill: SkillInfo, *, line_range: tuple[int, int] | str | None = None,
               budget: int = DEFAULT_BUDGET,
               parse_front_matter: FrontMatterParser | None = None) -> SkillContent:
    """Read ``SKILL.md`` of ``skill`` verified, then cut by ``line_range`` and ``budget`` characters."""
    parser = parse_front_matter or _default_parser
    target = vault_root / skill.skill_md
    if not within(vault_root, target):
        raise SkillError("Skill source is outside its vault.", "access.outside_data_root", "access")
    try:
        expected = file_hash(target)
    except OSError as exc:
        raise SkillError(f"Could not read skill file: {skill.path}", "file.unreadable", "incomplete") from exc
    source = fsio.read_verified(vault_root, skill.skill_md, expected)
    front = parser(source)
    name = str(front.get("name") or "")
    description = str(front.get("description") or "")
    if (name, description) != (skill.name, skill.description):
        raise SkillError(f"Skill metadata changed while reading: {skill.path}", "read.changed", "incomplete")
    if line_range is not None:
        text = line_range if isinstance(line_range, str) else (
            f"{line_range[0]}" if line_range[0] == line_range[1] else f"{line_range[0]}-{line_range[1]}")
        start, end = parse_line_range(text)
        lines = source.splitlines(keepends=True)
        if start > len(lines):
            raise SkillError(f"Invalid --line-range: {text!r} starts after the file end ({len(lines)} lines).",
                             "usage.invalid_line_range", "validation")
        source = "".join(lines[start - 1:end])
    content = source[:budget]
    return SkillContent(skill=skill, name=name, description=description, content=content, hash=expected,
                        truncated=len(content) < len(source), source_len=len(source))
