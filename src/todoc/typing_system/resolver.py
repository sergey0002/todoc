"""Profile resolution: dir_type / doc_type assignment with explicit priorities.

Priority order (constitution §5.1, guide MD-KB §XIII.3):
  1. hard-exclude / boundaries (applied before classification, in scanner)
  2. explicit declaration (front matter / local config)
  3. nearest local config rules, then dataset rules
     (exact path -> exact basename -> glob; priority + literal-segments tie-break;
     equal result from different rules is an error)
  4. reserved-name defaults
  5. generic/unknown
"""

from __future__ import annotations

import re
from typing import Any

from todoc.domain.projects import PROJECTS_DIR, project_relative

# Reserved basenames (exact segment match at any depth).
RESERVED_DIR_TYPES: dict[str, str] = {
    ".research": "research",
    "architecture": "architecture",
    "constitution": "constitution",
    "harness": "harness",
    "glossary": "glossary",
    "plan": "plan",
    "state": "state",
    "archive": "archive",
    "ideas": "idea",
    "audits": "audit",
    "notes": "notes",
}

# Алиасов здесь намеренно нет: зарезервированное имя совпадает только буквально.
# Прежнее RESERVED_ALIASES = {"harnes": "harness"} не читалось никем, а по DoD алиас
# возможен только явной конфигурацией правила — захардкоженная таблица опечаток
# противоречила бы и этому, и собственному правилу «never fuzzy».


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Compile the v1 mask grammar to a regex.

    ``*`` and ``?`` do not cross ``/``; ``**`` as a separate segment means
    zero or more segments; leading ``/`` anchors to root; trailing ``/``
    means directory only (handled by caller).
    """
    pat = pattern
    if pat.startswith("/"):
        pat = pat[1:]
    out: list[str] = []
    i = 0
    n = len(pat)
    while i < n:
        if pat.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pat.startswith("**", i):
            out.append(".*")
            i += 2
        elif pat[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pat[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def glob_match(pattern: str, path: str) -> bool:
    return glob_to_regex(pattern).match(path) is not None


def literal_segments(pattern: str) -> int:
    """Number of literal (non-wildcard) segments; higher is more specific."""
    return sum(1 for seg in pattern.split("/") if seg and "*" not in seg and "?" not in seg)


class RuleMatch:
    def __init__(self, rule: dict[str, Any], specificity: int) -> None:
        self.rule = rule
        self.specificity = specificity

    @property
    def priority(self) -> int:
        return int(self.rule.get("priority", 0))

    @property
    def rule_id(self) -> str:
        return str(self.rule.get("id", ""))


def _glob_specificity(glob: str, path: str) -> int | None:
    """Match a mask against the full path, then against the project-relative path.

    Inside ``projects/<slug>/`` the corpus masks (``specs/**``, ``bugs/**``)
    apply as if the project were the root, so one rule file serves a flat and
    a projects layout alike. Masks anchored with a leading ``/`` and masks of
    the ``projects`` container itself stay root-only: otherwise a nested
    ``projects/a/projects/b`` would become a project.
    """
    if glob_match(glob, path):
        return literal_segments(glob)
    inner = project_relative(path)
    anchored = glob.startswith("/") or glob.split("/", 1)[0] == PROJECTS_DIR
    if inner is not None and not anchored and glob_match(glob, inner):
        return literal_segments(glob)
    return None


#: Specificity of ``match.main_doc_type``: above an exact basename (100), below front matter (200).
MAIN_DOC_TYPE_SPECIFICITY = 150


def _match_one(rule: dict[str, Any], path: str, basename: str, front_matter: dict[str, Any] | None,
               main_doc_type: str | None = None) -> int | None:
    """Return specificity if rule matches, else None."""
    match = rule.get("match") or {}
    kind = match.get("kind")
    if kind == "directory":
        if "main_doc_type" in match:
            wanted = match["main_doc_type"]
            if isinstance(wanted, str) and main_doc_type is not None and wanted == main_doc_type:
                return MAIN_DOC_TYPE_SPECIFICITY
            return None
        if "basename" in match:
            return 100 if basename == match["basename"] else None
        if "glob" in match:
            return _glob_specificity(str(match["glob"]), path)
        return None
    if kind == "file":
        if "glob" in match:
            return _glob_specificity(str(match["glob"]), path)
        if "front_matter" in match:
            if not front_matter:
                return None
            wanted = match["front_matter"]
            if not isinstance(wanted, dict):
                return None
            if all(front_matter.get(k) == v for k, v in wanted.items()):
                return 200
            return None
        return None
    return None


def resolve_type(
    rules: list[dict[str, Any]],
    path: str,
    basename: str,
    front_matter: dict[str, Any] | None,
    assign_key: str,
    reserved: dict[str, str],
    default: str = "unknown",
    *,
    main_doc_type: str | None = None,
) -> tuple[str, str, list[str]]:
    """Resolve a type for path. Returns (type_id, rule_source, conflicts).

    ``main_doc_type`` is the doc_type of a folder's same-named main file ``<folder>/<basename>.md``
    (``None`` when there is none); directory rules with ``match.main_doc_type`` compare against it.
    Document types never depend on folder types, so resolving documents first has no cycle.

    conflicts lists rule ids that tied on priority+specificity but assigned
    different types (ambiguous -> diagnostic, not silent winner).
    """
    # bug-fm-doc-type-unknown: явное объявление assign_key во front matter — высший приоритет
    # (конституция P1-14): значение берётся из объявления, если ни одно правило
    # не назначает то же значение.
    explicit = None
    if front_matter:
        value = front_matter.get(assign_key)
        if isinstance(value, str) and value.strip():
            explicit = value.strip()
    matches: list[RuleMatch] = []
    for rule in rules:
        spec = _match_one(rule, path, basename, front_matter, main_doc_type)
        if spec is not None:
            matches.append(RuleMatch(rule, spec))
    if explicit is not None and not any(
            (m.rule.get("assign") or {}).get(assign_key) == explicit for m in matches):
        return explicit, "front-matter", []
    if matches:
        best = max(matches, key=lambda m: (m.priority, m.specificity))
        tied = [m for m in matches if (m.priority, m.specificity) == (best.priority, best.specificity)]
        assigned = {(m.rule.get("assign") or {}).get(assign_key) for m in tied}
        if len(assigned) > 1:
            conflicts = sorted(m.rule_id for m in tied)
            return default, "ambiguous", conflicts
        return str((best.rule.get("assign") or {}).get(assign_key, default)), f"rule:{best.rule_id}", []
    if basename in reserved:
        return reserved[basename], "reserved", []
    return default, "default", []
