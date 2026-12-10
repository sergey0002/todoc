"""Duplicate candidates among reports of one type (plan slug-ids-instead-of-numbers, задача 14).

Read-only and deterministic. A report's fingerprint is a few sets of features:

* ``commands`` — ``todoc <group> <command>`` from the reproduction steps;
* ``flags``    — option names of those steps, minus flags every command has (``--root``, ``--apply`` …);
* ``codes``    — dotted diagnostic codes (``write.hash_mismatch``) from steps, actual behaviour and evidence;
* ``component`` — the ``component`` attribute or the «Компонент» row of the header table;
* ``tokens``   — words of the slug and the title, folded to a short stem.

Two fingerprints score as a weighted mean of per-feature Jaccard similarities over the features at
least one side has. Pairs already joined by ``duplicate_of`` are not candidates.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from todoc.adapters.formats.markdown import parse_markdown, section_bounds

#: Weight of each feature in the score: what a report reproduces outweighs how it is worded.
WEIGHTS: dict[str, float] = {"commands": 3.0, "codes": 3.0, "flags": 1.0, "tokens": 2.0, "component": 0.5}
DEFAULT_MIN_SCORE = 0.3
DEFAULT_LIMIT = 10

STEPS_SECTIONS = ("шаги воспроизведения", "steps to reproduce")
EVIDENCE_SECTIONS = ("шаги воспроизведения", "steps to reproduce", "фактическое поведение", "actual behavior",
                     "доказательства", "evidence")
COMPONENT_ROW = re.compile(r"^\|\s*(?:Компонент|Component)\s*\|\s*([^|]+?)\s*\|", re.M | re.I)

_COMMAND = re.compile(r"\btodoc\s+([a-z][a-z-]*)(?:\s+([a-z][a-z-]*))?")
_FLAG = re.compile(r"(?<![\w-])--([a-z][a-z0-9-]*)")
_CODE = re.compile(r"(?<![\w./-])([a-z][a-z_]*(?:\.[a-z][a-z_]*)+)(?![\w/-])")
_WORD = re.compile(r"[^\W\d_]+", re.U)
_DUPLICATE_PREFIX = re.compile(r"^\s*DUPLICATE\s+of\s+\S+\s*:\s*", re.I)
#: Flags of (almost) every command: shared by unrelated reports, so no evidence of a duplicate.
COMMON_FLAGS = frozenset({"root", "project", "projects", "output", "apply", "preview", "limit", "no-input",
                          "all-projects", "verbose", "fields", "help"})
_FILE_SUFFIXES = frozenset({"md", "py", "json", "csv", "txt", "yaml", "yml", "toml", "sh", "jsonl", "lock"})
#: First segments of dotted Python paths (``todoc.application.history``, ``inspect.signature``), not codes.
_MODULE_HEADS = frozenset({"todoc", "src", "tests", "tools", "os", "sys", "json", "re", "inspect", "pathlib",
                           "click", "subprocess", "typing", "importlib", "functools", "collections"})
_STOP_WORDS = frozenset({
    "the", "and", "for", "not", "with", "from", "when", "into", "bug", "todoc", "duplicate",
    "при", "для", "без", "или", "как", "что", "это", "нет", "его", "она", "они", "все", "всё", "уже",
    "под", "над", "над", "после", "перед", "через", "только", "даже", "если", "чем", "так", "там",
})
_STEM = 5


@dataclass(frozen=True)
class Fingerprint:
    """Feature sets of one report."""

    doc_id: str
    path: str
    title: str
    features: dict[str, frozenset[str]] = field(default_factory=dict)
    duplicate_of: str | None = None
    identifier: str = ""


def _stem(word: str) -> str:
    return word[:_STEM] if len(word) > _STEM else word


def words(text: str) -> set[str]:
    """Stemmed content words of ``text`` (three letters and longer, no stop words)."""
    out = set()
    for raw in _WORD.findall(text.lower()):
        if len(raw) >= 3 and raw not in _STOP_WORDS:
            out.add(_stem(raw))
    return out


def _sections(text: str, wanted: Iterable[str]) -> str:
    """Joined bodies of the sections whose heading starts with one of ``wanted`` (case-insensitive)."""
    lines = text.splitlines()
    doc = parse_markdown(text)
    names = tuple(wanted)
    headings = doc.headings
    chunks = []
    for index, heading in enumerate(headings):
        if not heading.title.strip().lower().startswith(names):
            continue
        end = len(lines)
        for later in headings[index + 1:]:
            if later.level <= heading.level:
                end = later.line - 1
                break
        chunks.append("\n".join(lines[heading.line:end]))
    return "\n".join(chunks)


def commands_of(text: str) -> tuple[set[str], set[str]]:
    """``(commands, flags)`` named in ``text``."""
    commands = set()
    for match in _COMMAND.finditer(text):
        group, command = match.group(1), match.group(2)
        commands.add(f"{group} {command}" if command else group)
    flags = {flag for flag in _FLAG.findall(text) if flag not in COMMON_FLAGS}
    return commands, flags


def codes_of(text: str) -> set[str]:
    """Dotted diagnostic codes in ``text`` (file names and dotted paths are not codes)."""
    return {code for code in _CODE.findall(text)
            if code.rsplit(".", 1)[1] not in _FILE_SUFFIXES and code.split(".", 1)[0] not in _MODULE_HEADS}


def fingerprint(doc_id: str, path: str, text: str, attributes: Mapping[str, Any], *, identifier: str = "",
                duplicate_of: str | None = None) -> Fingerprint:
    """Fingerprint of one report from its text and front matter."""
    title = _DUPLICATE_PREFIX.sub("", str(attributes.get("title") or ""))
    steps = _sections(text, STEPS_SECTIONS)
    evidence = _sections(text, EVIDENCE_SECTIONS)
    commands, flags = commands_of(steps)
    component = str(attributes.get("component") or "").strip().lower()
    if not component:
        row = COMPONENT_ROW.search(text)
        component = row.group(1).strip().lower() if row else ""
    stem = path.rsplit("/", 1)[-1].removesuffix(".md")
    features = {
        "commands": frozenset(commands),
        "flags": frozenset(flags),
        "codes": frozenset(codes_of(evidence)),
        "component": frozenset({component} if component else ()),
        "tokens": frozenset(words(stem.replace("-", " ") + " " + title)),
    }
    return Fingerprint(doc_id, path, title, features, duplicate_of, identifier or stem)


def score(a: Fingerprint, b: Fingerprint) -> tuple[float, dict[str, list[str]]]:
    """Weighted mean of per-feature Jaccard similarities and the shared features."""
    total = weight = 0.0
    shared: dict[str, list[str]] = {}
    for name, w in WEIGHTS.items():
        left, right = a.features.get(name, frozenset()), b.features.get(name, frozenset())
        union = left | right
        if not union:
            continue
        common = left & right
        weight += w
        total += w * len(common) / len(union)
        if common:
            shared[name] = sorted(common)
    return (round(total / weight, 4) if weight else 0.0), shared


def _joined(a: Fingerprint, b: Fingerprint) -> bool:
    return a.duplicate_of in (b.identifier, b.doc_id) or b.duplicate_of in (a.identifier, a.doc_id)


def candidates(prints: list[Fingerprint], *, focus: str | None = None,
               min_score: float = DEFAULT_MIN_SCORE) -> list[dict[str, Any]]:
    """Pairs scoring at least ``min_score``, best first; with ``focus`` only pairs with that document."""
    ordered = sorted(prints, key=lambda p: p.path)
    out = []
    for i, a in enumerate(ordered):
        for b in ordered[i + 1:]:
            if focus is not None and focus not in (a.doc_id, b.doc_id):
                continue
            if _joined(a, b):
                continue
            value, shared = score(a, b)
            if value >= min_score:
                out.append({"score": value, "a": a.doc_id, "b": b.doc_id, "a_path": a.path, "b_path": b.path,
                            "a_title": a.title, "b_title": b.title, "shared": shared})
    out.sort(key=lambda row: (-row["score"], row["a_path"], row["b_path"]))
    return out


#: Sections of a duplicate whose new material moves into the kept report (задача 15).
CARRY_SECTIONS = ("Шаги воспроизведения", "Доказательства")
NOTES_HEADING = "## Заметки"


def blocks(body: str) -> list[str]:
    """Blank-line separated blocks of a section body; a fenced code block stays one block."""
    out: list[str] = []
    current: list[str] = []
    fence: str | None = None
    for line in body.splitlines():
        stripped = line.lstrip()
        if fence is not None:
            current.append(line)
            if stripped.startswith(fence):
                fence = None
            continue
        if stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            current.append(line)
            continue
        if not line.strip():
            if current:
                out.append("\n".join(current))
                current = []
            continue
        current.append(line)
    if current:
        out.append("\n".join(current))
    return out


def _norm(text: str) -> str:
    return " ".join(text.split())


def _section_body(text: str, name: str) -> str:
    lines = text.splitlines()
    bounds = section_bounds(text, f"## {name}")
    return "\n".join(lines[bounds[0]:bounds[1]]) if bounds else ""


def merge_note(keep_text: str, duplicate_text: str, duplicate_ref: str, today: str) -> tuple[str, dict[str, int]]:
    """``keep_text`` with a «Заметки» note on the merged duplicate and its new steps and evidence.

    A block of the duplicate's «Шаги воспроизведения» / «Доказательства» moves when its text
    (whitespace folded) is not already in the kept report; headings inside sections stay behind.
    Returns the new text and the number of carried blocks per section.
    """
    have = _norm(keep_text)
    parts = [f"**Дубль [[{duplicate_ref}]]** склеен сюда {today} (`docs merge-duplicate`)."]
    carried: dict[str, int] = {}
    for name in CARRY_SECTIONS:
        new = [block for block in blocks(_section_body(duplicate_text, name))
               if not block.lstrip().startswith("#") and _norm(block) not in have]
        carried[name] = len(new)
        if new:
            parts.append(f"Из его «{name}» — того, чего здесь не было:")
            parts.extend(new)
    note = "\n\n".join(parts)
    lines = keep_text.splitlines()
    bounds = section_bounds(keep_text, NOTES_HEADING)
    if bounds is None:
        return keep_text.rstrip("\n") + f"\n\n{NOTES_HEADING}\n\n{note}\n", carried
    start, end = bounds
    last = end
    while last > start and not lines[last - 1].strip():
        last -= 1
    tail = ["", *lines[end:]] if end < len(lines) else []
    return "\n".join([*lines[:last], "", note, *tail]) + "\n", carried
