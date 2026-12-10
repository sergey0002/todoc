#!/usr/bin/env python3
"""Numbered ids → slug ids in one pass (plan slug-ids-instead-of-numbers, задачи 5–6; ADR adr-slug-identity).

Bug reports ``BUG-NNN``/``DESIGN-Qnn`` and ADRs ``ADR-NNNN`` lose their ordinal number: the id becomes
the file name — ``bug-<slug>``, ``design-q-<slug>``, ``adr-<slug>``. The script

1. builds the table ``legacy id → new id`` from the files (``attachments/id-migration.csv``);
2. rewrites every tracked text file in ONE regex pass per line (no chained replacements: a table
   ``128→132, 132→136`` must never glue two reports together):
   - old file stems (paths, wikilinks, record ids) → new stems;
   - ``BUG-NNN`` in Markdown prose → ``[[bug-<slug>]]``; in code, headings, link texts, front
     matter and non-Markdown files → the bare id; compact groups (``BUG-028/058``,
     ``BUG-020, 027``, ``BUG-075…079``) expand to the list of ids;
   - in the report itself: ``bug_id`` → ``legacy_id``, the ``BUG-NNN:`` prefix leaves title and H1;
3. renames the files with ``git mv``.

Lines that cite an older numbering (renumbering tables, "merged from master as BUG-100") stay as
they are: their numbers belong to a numbering that no longer exists, a slug would point at the
wrong report. Files about the numbering itself (``KEEP_NUMBERS``) keep their numbers too.

Usage::

    python3 tools/migrate_numbered_ids.py                 # preview: counts, unknown, kept, guessed
    python3 tools/migrate_numbered_ids.py --apply         # write, git mv, write the mapping CSV
    python3 tools/migrate_numbered_ids.py --catch-up --mapping demo/projects/todoc/attachments/id-migration.csv --apply

``--catch-up`` is for a branch that forked before the migration — run it BEFORE ``git merge
origin/master``: reports from the table get the table's ids (both sides rename the same way, the merge
sees no rename conflict); the branch's own new numbered reports drop their number the same way (the
number stays in ``legacy_id``). The table itself is not written on the branch: master's copy arrives
with the merge. Take it with ``git show origin/master:demo/projects/todoc/attachments/id-migration.csv``.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[1]
DATA = "demo"
MAPPING = f"{DATA}/projects/todoc/attachments/id-migration.csv"
MAPPING_FIELDS = ("legacy_id", "new_id", "path", "project", "status", "legacy_path")

#: Never rewritten: read-only snapshots, external audits, benchmark history, runtime state, the table.
SKIP_PREFIXES = ("docs/", ".doc/", "bench/", f"{DATA}/.todoc/index/", f"{DATA}/.todoc/cache/",
                 f"{DATA}/.todoc/history/", MAPPING,
                 # the migration itself: its tables and tests name the old numbers on purpose
                 "tools/migrate_numbered_ids.py", "tests/unit/test_migrate_numbered_ids.py",
                 "tests/unit/test_no_numbered_ids.py")
#: Inside the skipped prefixes but live: only the paths of renamed files change, numbers stay.
STEMS_ONLY = ("docs/README.md",)
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".csv", ".yaml", ".yml", ".toml", ".sh", ".ps1", ".bat",
                 ".jsonl", ".cfg", ".ini", ".html", ".js", ".mjs", ".ts", ".tsx", ".css", ".php", ".pyi", ""}

#: Slugs the number-strip cannot give: Cyrillic or transliterated names, slugs over 60 chars, ``bug-bug-``.
MANUAL_IDS = {
    "BUG-001": "bug-fm-doc-type-unknown",
    "BUG-002": "bug-change-open-note-unknown",
    "BUG-003": "bug-readme-counters-stale",
    "BUG-004": "bug-docs-edit-line-ops",
    "BUG-005": "bug-section-ignores-budget",
    "BUG-006": "bug-cyrillic-slug-docs-new",
    "BUG-007": "bug-linkcheck-command-missing",
    "BUG-008": "bug-skills-tree-section-count-own-only",
    "BUG-009": "bug-suggest-score-normalized-to-max",
    "BUG-010": "bug-config-location-unicode-escape",
    "BUG-011": "bug-derived-from-drift-reanchoring",
    "BUG-012": "bug-history-journal-git-pollution",
    "BUG-013": "bug-id-resolve-output-contracts",
    "BUG-014": "bug-edit-preview-no-line-numbers",
    "BUG-015": "bug-yaml-lite-quote-escape",
    "BUG-016": "bug-query-filters-undocumented",
    "BUG-089": "bug-template-h1-placeholder",
    "BUG-104": "bug-show-diff-wrong-version-for-sync-revisions",
    "DESIGN-Q01": "design-q-terminal-status-guard",
    "DESIGN-Q02": "design-q-review-first-cost",
}

#: One old number, two reports: the key is ``<legacy>-<variant>`` (the probe keys used the same form).
VARIANTS = {
    "bug-034-history-tests-windows-chmod-line-endings": "BUG-034-windows",
    "bug-034-change-apply-target-outside-root": "BUG-034-change",
    "bug-035-history-path-outside-root": "BUG-035-history",
    "bug-035-skills-tree-crash-root-skill-md": "BUG-035-skills",
}

#: Other numbered names that follow the reports (plan folder, task contexts).
EXTRA_STEMS = {
    "bug-127-wikilink-twin": "wikilink-record-twin",
    "todoc-bug-127-01-markdown-over-twin": "todoc-wikilink-record-twin-01-markdown-over-twin",
    "todoc-bug-127-01-markdown-over-twin-task": "todoc-wikilink-record-twin-01-markdown-over-twin-task",
    "bug-124-stale-result-summary-only-task": "stale-result-summary-only-task",
}

# ----------------------------------------------------------------------------- hand decisions

_T = f"{DATA}/projects/todoc/"
_W, _C, _H, _S = "BUG-034-windows", "BUG-034-change", "BUG-035-history", "BUG-035-skills"

#: Lines that name a doubled number without a telling word: variant keys of its bare numbers, in order.
RESOLVE: dict[tuple[str, int], list[str]] = {
    (_T + "archive/plan/open-bug-backlog-closure.md", 78): [_W, _C, _H],
    (_T + "archive/plan/open-bug-backlog-closure.md", 88): [_S],
    (_T + "archive/plan/open-bug-backlog-closure.md", 283): [_C],
    (_T + "archive/plan/open-bug-backlog-closure.md", 371): [_W, _C],
    (_T + "bugs/archive/bug-034-change-apply-target-outside-root.md", 137): [_H],
    (_T + "bugs/archive/bug-035-history-path-outside-root.md", 110): [_C],
    (_T + "bugs/archive/bug-065-change-id-grammar.md", 79): [_C],
    (_T + "bugs/archive/bug-066-derived-from-outside-root.md", 73): [_C],
    (_T + "bugs/archive/bug-083-skills-tree-depth-hides-sections.md", 124): [_S],
    (_T + "bugs/archive/bug-113-change-open-archive-schema-violating-files.md", 93): [_C],
    (_T + "bugs/bug-033-history-revert-line-endings-windows.md", 101): [_W],
    (_T + "bugs/bug-114-change-revert-empty-change-revision-unknown.md", 87): [_C],
}

#: Files where a doubled number always means one report.
FILE_DEFAULTS: dict[str, dict[str, str]] = {
    _T + "plan/cross-platform-remaining-bugs-fix.md": {"BUG-034": _W},
    "tests/unit/test_cross_platform_guards.py": {"BUG-034": _W},
    "tests/unit/test_journal_newline.py": {"BUG-034": _W},
}

#: Files written against an older numbering: their number → the key it has in the table now.
ALIASES: dict[str, dict[str, str]] = {
    # the panel cites the CLI audit as numbered in master before the merge (086 → 108, see bug-125)
    "packages/panel/server/src/Api/CliBridge.php": {"BUG-086": "BUG-108"},
}

#: Lines that cite an older numbering (renumbering, merges): left as they are.
HISTORICAL: tuple[str, ...] = (r"перенумер", r"renumber", r"merged from master as", r"под номер",
                               r"таблица соответствий", r"заняла параллельная", r"уже занятыми")

#: Files about the numbering itself: their numbers are the subject, only paths change.
KEEP_NUMBERS: tuple[str, ...] = (
    _T + "plan/slug-ids-instead-of-numbers.md", _T + "archive/plan/slug-ids-instead-of-numbers.md",
    _T + "adr/adr-slug-identity.md",
    _T + "bugs/bug-125-parallel-branches-collide-bug-numbers.md",
    _T + "bugs/bug-parallel-branches-collide-bug-numbers.md",  # the same report after the rename
    _T + "bugs/archive/bug-parallel-branches-collide-bug-numbers.md")  # … and after closing (задача 15)

#: Words that tell the two reports of a doubled number apart on one line.
HINTS = {
    "BUG-034": (("windows", "chmod", "crlf", "line ending", "line-ending", "перевод", "окончан"), _W,
                ("change apply", "change-apply", "outside", "вне корня", "target"), _C),
    "BUG-035": (("skills tree", "skills-tree", "skill.md", "skill_md", "skills"), _S,
                ("history", "истори"), _H),
}

# ----------------------------------------------------------------------------- patterns

_VARIANT = r"-(?:windows|change|history|skills)"
_KIND = r"(?:BUG-|ADR-|DESIGN-Q)"
_DIGITS = {"BUG-": 3, "ADR-": 4, "DESIGN-Q": 2}
#: One number or a compact group of them: ``BUG-028/058``, ``BUG-020, 027``, ``BUG-075…079``, ``DESIGN-Q01/Q02``.
LEGACY_TOKEN = re.compile(
    rf"(?<![A-Za-z0-9_/-])(?P<kind>{_KIND})(?P<num>\d+)(?P<var>{_VARIANT})?"
    rf"(?P<tail>(?:\s*(?:/|,\s*|…|\.\.\.|–)\s*(?P=kind)?Q?\d+(?:{_VARIANT})?)*)(?![0-9A-Za-z_])")
_ELEMENT = re.compile(rf"\s*(?P<sep>/|,\s*|…|\.\.\.|–)\s*(?P<kind>{_KIND})?(?P<q>Q)?(?P<num>\d+)(?P<var>{_VARIANT})?")
LEGACY_ONE = re.compile(r"(?<![A-Za-z0-9_/-])(?:BUG-\d{3}|ADR-\d{4}|DESIGN-Q\d{2})(?![0-9A-Za-z_])")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s")
WIKILINK_RE = re.compile(r"\[\[[^\]]*\]\]")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
TITLE_PREFIX = re.compile(r"^(\s*(?:title:\s*\"?|#\s+))(?:BUG-\d{3}|ADR-\d{4}|DESIGN-Q\d{2})\s*[:—–-]\s*")
DUPLICATE_OF_RE = re.compile(r"DUPLICATE of (BUG-\d{3}(?:-[a-z]+)?|DESIGN-Q\d{2})")
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
NUMBERED_REPORT = re.compile(r"(bug|design-q)-?(\d+)-+(.*)$")
NUMBERED_ADR = re.compile(r"(\d{4})-(.+)$")


@dataclass(frozen=True)
class Entry:
    legacy: str          # BUG-034, as the file says
    key: str             # BUG-034-windows for a doubled number, else = legacy
    new_id: str          # bug-history-tests-windows-chmod-line-endings
    old_path: str        # repo-relative
    new_path: str
    project: str
    status: str


def front_matter(text: str) -> dict[str, str]:
    """Top-level scalar fields of a YAML front matter (enough for ids and statuses)."""
    if not text.startswith("---\n"):
        return {}
    values = {}
    for line in text[4:text.find("\n---", 4)].splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip() and not line.startswith((" ", "-")):
            values[key.strip()] = value.strip().strip('"')
    return values


def tracked(repo: Path) -> list[str]:
    out = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files"], cwd=repo, check=True,
                         capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line]


def read_mapping(path: Path) -> dict[str, str]:
    """``legacy_path → new_id`` of an earlier migration (catch-up mode)."""
    with path.open(encoding="utf-8", newline="") as handle:
        return {f"{DATA}/{row['legacy_path']}": row["new_id"] for row in csv.DictReader(handle)}


def valid_new_id(new_id: str) -> bool:
    slug = new_id.removeprefix("design-q-") if new_id.startswith("design-q-") else new_id.split("-", 1)[-1]
    return bool(SLUG_RE.fullmatch(slug)) and len(slug) <= 60


def collect(repo: Path, files: list[str], table: dict[str, str] | None = None) -> list[Entry]:
    """Every numbered bug report and ADR of the dataset with its new id (``table`` wins in catch-up)."""
    entries: list[Entry] = []
    for rel in files:
        path = PurePosixPath(rel)
        parts = path.parts
        if path.suffix != ".md" or len(parts) < 5 or parts[:2] != (DATA, "projects") or not (repo / rel).exists():
            continue
        project, stem = parts[2], path.stem
        if parts[3] == "bugs" and (match := NUMBERED_REPORT.match(stem)):
            meta = front_matter((repo / rel).read_text(encoding="utf-8"))
            kind, number, rest = match.groups()
            legacy = meta.get("bug_id") or (f"BUG-{number}" if kind == "bug" else f"DESIGN-Q{number}")
            prefix = "bug-" if kind == "bug" else "design-q-"
            key = VARIANTS.get(stem, legacy)
            new_id = (MANUAL_IDS.get(legacy) if key == legacy else None) or prefix + rest
        elif parts[3] == "adr" and (match := NUMBERED_ADR.match(stem)):
            meta = front_matter((repo / rel).read_text(encoding="utf-8"))
            legacy = key = f"ADR-{match.group(1)}"
            new_id = f"adr-{match.group(2)}"
        else:
            continue
        new_id = (table or {}).get(rel, new_id)
        if not valid_new_id(new_id):
            raise SystemExit(f"{rel}: new id {new_id!r} is not a valid slug — add it to MANUAL_IDS")
        entries.append(Entry(legacy, key, new_id, rel, str(path.with_name(new_id + ".md")), project,
                             meta.get("status", "")))
    for label, values in (("legacy key", [e.key for e in entries]), ("new id", [e.new_id for e in entries])):
        doubled = sorted({v for v in values if values.count(v) > 1})
        if doubled:
            raise SystemExit(f"ambiguous {label}s in the table: {doubled}")
    return sorted(entries, key=lambda e: e.key)


def stem_table(entries: list[Entry], files: list[str]) -> dict[str, str]:
    """old stem → new stem: reports, ADRs, record twins ``records/documents/bug-0NN-…``, extras."""
    stems = {PurePosixPath(e.old_path).stem: e.new_id for e in entries}
    by_number = {e.legacy: e.new_id for e in entries if e.key == e.legacy}
    for rel in files:
        path = PurePosixPath(rel)
        if path.parent.name == "documents" and path.suffix == ".json" and (
                match := re.match(r"(bug|design-q)-?(\d+)-", path.stem)):
            legacy = f"BUG-{match.group(2)}" if match.group(1) == "bug" else f"DESIGN-Q{match.group(2)}"
            if legacy in by_number:
                stems[path.stem] = by_number[legacy]
    stems.update(EXTRA_STEMS)
    return stems


def moves_for(files: list[str], stems: dict[str, str]) -> dict[str, str]:
    """old path → new path for every tracked dataset file whose path has a renamed part."""
    moves = {}
    for rel in files:
        if rel.startswith(SKIP_PREFIXES) or not rel.startswith(f"{DATA}/projects/"):
            continue
        parts = rel.split("/")
        renamed = []
        for part in parts:
            stem, dot, suffix = part.partition(".")
            renamed.append(stems[stem] + dot + suffix if stem in stems else part)
        if renamed != parts:
            moves[rel] = "/".join(renamed)
    return moves


# ----------------------------------------------------------------------------- rewriting

@dataclass
class Rewriter:
    """One-pass line rewriter: old stems → new stems, legacy numbers → slug ids."""

    stems: dict[str, str]
    ids: dict[str, str]                                  # legacy key → new id
    own: dict[str, str]                                  # report path → its legacy key
    own_legacy: dict[str, str] = field(default_factory=dict)  # report path → its number as the file says
    resolve: dict[tuple[str, int], list[str]] = field(default_factory=dict)
    aliases: dict[str, dict[str, str]] = field(default_factory=dict)
    file_defaults: dict[str, dict[str, str]] = field(default_factory=dict)
    historical: tuple[str, ...] = ()
    keep_numbers: frozenset[str] = frozenset()
    unknown: list[tuple[str, int, str]] = field(default_factory=list)
    unresolved: list[tuple[str, int, str, str]] = field(default_factory=list)
    kept: list[tuple[str, int, str]] = field(default_factory=list)
    guessed: list[tuple[str, int, str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        alternation = "|".join(re.escape(s) for s in sorted(self.stems, key=len, reverse=True)) or "(?!)"
        self.pattern = re.compile(rf"(?P<stem>(?<![A-Za-z0-9_])(?:{alternation})(?![A-Za-z0-9_]))"
                                  rf"|(?P<legacy>{LEGACY_TOKEN.pattern})")
        self.ambiguous: dict[str, list[str]] = {}
        for key in self.ids:
            if (doubled := re.fullmatch(rf"(BUG-\d{{3}})({_VARIANT})", key)) is not None:
                self.ambiguous.setdefault(doubled.group(1), []).append(key)
        self.resolve = {k: list(v) for k, v in self.resolve.items()}
        self.historical_re = [re.compile(p) for p in self.historical]

    # -- one number -------------------------------------------------------------------------
    def _one(self, rel: str, lineno: int, legacy: str, variant: str | None, line: str) -> str | None:
        legacy = self.aliases.get(rel, {}).get(legacy, legacy)
        if legacy in self.ambiguous:
            if variant:
                return self.ids[f"{legacy}{variant}"]
            queue = self.resolve.get((rel, lineno))
            own = self.own.get(rel, "")
            if queue:
                key: str | None = queue.pop(0)
            elif legacy in self.file_defaults.get(rel, {}):
                key = self.file_defaults[rel][legacy]
            elif own.startswith(legacy + "-"):
                key = own
            else:
                key = guess(legacy, line)
                if key is not None:
                    self.guessed.append((rel, lineno, key, line.strip()))
            if key is None:
                self.unresolved.append((rel, lineno, legacy, line.strip()))
                return None
            return self.ids[key]
        if legacy not in self.ids:
            self.unknown.append((rel, lineno, legacy))
            return None
        return self.ids[legacy]

    def expand(self, rel: str, lineno: int, match: re.Match[str], line: str) -> tuple[list[str] | None, int]:
        """Ids of a number group and how many chars of the match it covers (the rest stays text)."""
        kind = match.group("kind")
        digits = _DIGITS[kind]
        if len(match.group("num")) != digits:
            return None, 0
        elements = [(None, match.group("num"), match.group("var"))]
        head_end = match.end("var") if match.group("var") else match.end("num")
        tail, pos = match.group("tail") or "", 0
        while pos < len(tail):
            element = _ELEMENT.match(tail, pos)
            if (element is None or len(element.group("num")) != digits
                    or element.group("kind") not in (None, kind)
                    or (element.group("kind") is None and bool(element.group("q")) != (kind == "DESIGN-Q"))):
                break
            elements.append((element.group("sep").strip(), element.group("num"), element.group("var")))
            pos = element.end()
        ids: list[str] = []
        previous: int | None = None
        for sep, num, var in elements:
            if sep in ("…", "...", "–") and previous is not None and not var:
                for n in range(previous + 1, int(num) + 1):
                    legacy = f"{kind}{n:0{digits}d}"
                    if legacy in self.ambiguous:
                        key = guess(legacy, line)
                        ids.extend([self.ids[key]] if key else [self.ids[k] for k in sorted(self.ambiguous[legacy])])
                    elif legacy in self.ids:
                        ids.append(self.ids[legacy])
            else:
                new_id = self._one(rel, lineno, f"{kind}{num}", var, line)
                if new_id is None:
                    return None, 0
                ids.append(new_id)
            previous = int(num)
        return ids, head_end + pos - match.start()

    # -- a file --------------------------------------------------------------------------------
    def rewrite(self, rel: str, text: str, *, stems_only: bool = False) -> str:
        markdown = rel.endswith(".md")
        own_id = self.ids.get(self.own.get(rel, ""))
        in_front = markdown and text.startswith("---\n")
        meta = front_matter(text) if own_id is not None else {}
        fence: str | None = None
        out = []
        for index, line in enumerate(text.split("\n")):
            context = "plain"
            if markdown:
                if in_front:
                    in_front = not (index > 0 and line.strip() == "---")
                    context = "front"
                    if not in_front and own_id is not None:
                        out.extend(self._added_fields(rel, meta))
                elif fence is not None:
                    fence = None if line.strip().startswith(fence) else fence
                    context = "code"
                elif (opened := FENCE_RE.match(line)) is not None:
                    fence, context = opened.group(1)[0] * 3, "code"
                else:
                    context = "heading" if HEADING_RE.match(line) else "prose"
            if own_id is not None and context in ("front", "heading"):
                if line.startswith("bug_id:"):
                    out.append("legacy_id:" + line[len("bug_id:"):])
                    continue
                line = TITLE_PREFIX.sub(lambda m: m.group(1), line, count=1)
            if own_id is not None and re.match(r"\s*\|\s*Bug ID\s*\|", line):
                own_legacy = self.own[rel][:7] if self.own[rel].startswith("BUG-") else self.own[rel]
                out.append(self._stems_only(line.replace(own_legacy, own_id)))
                continue
            if stems_only or rel in self.keep_numbers or line.startswith("legacy_id:") or self._historical(rel, index + 1, line):
                out.append(self._stems_only(line))
                continue
            out.append(self._line(rel, index + 1, line, context, own_id))
        return "\n".join(out)

    def _added_fields(self, rel: str, meta: dict[str, str]) -> list[str]:
        """Front-matter fields a migrated report gains: ``legacy_id`` (ADRs had none), ``duplicate_of``."""
        added = []
        if "bug_id" not in meta and "legacy_id" not in meta:
            added.append(f'legacy_id: "{self.own_legacy.get(rel, self.own[rel])}"')
        target = DUPLICATE_OF_RE.search(meta.get("title", ""))
        if meta.get("status") == "duplicate" and "duplicate_of" not in meta and target:
            key = target.group(1)
            new_id = self.ids.get(key) or self.ids.get(self.aliases.get(rel, {}).get(key, key))
            if new_id:
                added.append(f'duplicate_of: "{new_id}"')
        return added

    def _historical(self, rel: str, lineno: int, line: str) -> bool:
        if LEGACY_ONE.search(line) and any(p.search(line) for p in self.historical_re):
            self.kept.append((rel, lineno, line.strip()))
            return True
        return False

    def _stem(self, match: re.Match[str], line: str) -> str:
        """New name of an old stem; kept when its line already names the new one (a rename record "old → new").

        Makes a catch-up on an already migrated tree a no-op: the §8 log of a migration lists old paths
        next to their new names on purpose.
        """
        old = match.group("stem")
        new = self.stems[old]
        return old if new != old and new in line.replace(old, "") else new

    def _stems_only(self, line: str) -> str:
        return self.pattern.sub(lambda m: self._stem(m, line) if m.group("stem") else m.group(0), line)

    def _line(self, rel: str, lineno: int, line: str, context: str, own_id: str | None) -> str:
        bare_spans: list[tuple[int, int]] = []
        if context == "prose":
            bare_spans = [*code_spans(line), *((m.start(), m.end()) for m in WIKILINK_RE.finditer(line)),
                          *((m.start(), m.end()) for m in LINK_RE.finditer(line))]

        def replace(match: re.Match[str]) -> str:
            if match.group("stem"):
                return self._stem(match, line)
            ids, consumed = self.expand(rel, lineno, match, line)
            if ids is None:
                return match.group(0)
            bare = context != "prose" or any(start <= match.start() < end for start, end in bare_spans)
            text = ", ".join(i if bare or i == own_id else f"[[{i}]]" for i in ids)
            return text + match.group(0)[consumed:]

        return self.pattern.sub(replace, line)


def code_spans(line: str) -> list[tuple[int, int]]:
    """``[start, end)`` of backtick code spans on one line."""
    spans, i, n = [], 0, len(line)
    while i < n:
        if line[i] != "`":
            i += 1
            continue
        j = i
        while j < n and line[j] == "`":
            j += 1
        close = line.find("`" * (j - i), j)
        if close == -1:
            break
        spans.append((i, close + (j - i)))
        i = close + (j - i)
    return spans


def guess(legacy: str, line: str) -> str | None:
    """Variant of a doubled number by the words of its line; ``None`` when the words do not decide."""
    words_a, key_a, words_b, key_b = HINTS[legacy]
    low = line.lower()
    a, b = any(w in low for w in words_a), any(w in low for w in words_b)
    return (key_a if a else key_b) if a != b else None


# ----------------------------------------------------------------------------- driver

@dataclass
class Migration:
    entries: list[Entry]
    moves: dict[str, str]
    changed: dict[str, str]
    rewriter: Rewriter


def plan(repo: Path, *, table: dict[str, str] | None = None, catch_up: bool = False) -> Migration:
    """The whole migration in memory: table, renames, rewritten texts. Nothing is written."""
    files = tracked(repo)
    entries = collect(repo, files, table)
    stems = stem_table(entries, files)
    rewriter = Rewriter(stems, {e.key: e.new_id for e in entries}, {e.old_path: e.key for e in entries},
                        own_legacy={e.old_path: e.legacy for e in entries},
                        resolve={} if catch_up else RESOLVE, aliases=ALIASES, file_defaults=FILE_DEFAULTS,
                        historical=HISTORICAL, keep_numbers=frozenset(KEEP_NUMBERS))
    changed = {}
    for rel in files:
        stems_only = rel in STEMS_ONLY
        if (rel.startswith(SKIP_PREFIXES) and not stems_only) or PurePosixPath(rel).suffix not in TEXT_SUFFIXES:
            continue
        try:
            text = (repo / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        if rel.endswith(".md") and front_matter(text).get("generated") == "true":
            continue  # a generated view: its generator re-renders it from the rewritten sources
        new = rewriter.rewrite(rel, text, stems_only=stems_only)
        if new != text:
            changed[rel] = new
    return Migration(entries, moves_for(files, stems), changed, rewriter)


def mapping_csv(entries: list[Entry]) -> str:
    """The table ``legacy id → new id`` of one migration."""
    rows = {}
    for e in entries:
        rows.setdefault(e.key, {"legacy_id": e.key, "new_id": e.new_id, "path": e.new_path.removeprefix(f"{DATA}/"),
                                "project": e.project, "status": e.status,
                                "legacy_path": e.old_path.removeprefix(f"{DATA}/")})
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=MAPPING_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows.values(), key=lambda row: row["legacy_id"]))
    return buffer.getvalue()


def apply(repo: Path, migration: Migration, *, write_table: bool = True) -> None:
    """Write the rewritten texts, ``git mv`` the renamed paths, write the table (not in catch-up).

    In catch-up the table is master's: it arrives with the merge, and a second copy written on the
    branch would be an add/add conflict. The branch's own new reports keep their number in ``legacy_id``.
    """
    for rel, text in migration.changed.items():
        (repo / rel).write_text(text, encoding="utf-8")
    for old, new in sorted(migration.moves.items()):
        (repo / new).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "mv", old, new], cwd=repo, check=True)
    if write_table:
        target = repo / MAPPING
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(mapping_csv(migration.entries), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true", help="write files, git mv, write the mapping CSV")
    parser.add_argument("--catch-up", action="store_true", help="branch forked before the migration")
    parser.add_argument("--mapping", type=Path, help="mapping CSV of the earlier migration (with --catch-up)")
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--verbose", action="store_true", help="also print kept and guessed lines")
    args = parser.parse_args(argv)
    if args.catch_up and args.mapping is None:
        parser.error("--catch-up needs --mapping")
    repo = args.repo.resolve()
    mapping = args.mapping if args.mapping is None or args.mapping.is_absolute() else repo / args.mapping
    table = read_mapping(mapping) if args.catch_up else None
    migration = plan(repo, table=table, catch_up=args.catch_up)
    rw = migration.rewriter
    print(f"entries={len(migration.entries)} moves={len(migration.moves)} changed_files={len(migration.changed)} "
          f"unknown={len(rw.unknown)} unresolved={len(rw.unresolved)} kept={len(rw.kept)} guessed={len(rw.guessed)}")
    for item in rw.unknown:
        print("UNKNOWN", *item)
    for item in rw.unresolved:
        print("UNRESOLVED", *item)
    if args.verbose:
        for item in rw.kept:
            print("KEPT", *item)
        for item in rw.guessed:
            print("GUESSED", *item)
    if rw.unresolved and args.apply:
        print("refusing to apply: resolve the doubled numbers first (RESOLVE / FILE_DEFAULTS)", file=sys.stderr)
        return 1
    if args.apply:
        apply(repo, migration, write_table=not args.catch_up)
    return 0


if __name__ == "__main__":
    sys.exit(main())
