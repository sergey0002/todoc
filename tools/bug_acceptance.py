#!/usr/bin/env python3
"""Acceptance matrix for the open bug backlog (read-only on the live dataset).

Run from the repository root:

    env PYTHONPATH=src python3 tools/bug_acceptance.py --root demo
    env PYTHONPATH=src python3 tools/bug_acceptance.py --root demo --only bug-change-apply-target-outside-root
    env PYTHONPATH=src python3 tools/bug_acceptance.py --root demo --gate

Every mutating probe runs in a throwaway ``tempfile.TemporaryDirectory``; the
live dataset is only read. Each row is bound to the report path (``doc_id``) so
two reports sharing a number stay distinct. ``--only`` selects probes *before*
they run. ``--gate`` fails on inventory gaps, unknown or duplicate report paths,
probe errors and ``fixed`` rows without evidence.

Statuses: ``fixed`` / ``open`` / ``stale`` / ``duplicate`` / ``manual`` /
``not_applicable`` / ``unverified`` / ``error``. ``unverified`` means a probe
only saw a proxy signal (a file exists, a string is present); it must never be
promoted to ``fixed`` without the report's own scenario.

Auto-close (harness rule, user decision 2026-12-07): ``--close-fixed`` lists the
reports whose probe is ``fixed`` but whose status is not terminal, plus every
terminal report still outside ``bugs/archive/``; ``--close-fixed --apply`` sets
``status: fixed`` with a dated note, moves the reports into ``bugs/archive/``
(``dir_type: archive`` — hidden from default selections, ``--scope all`` shows
them), rewrites links/ids/registry paths and runs ``todoc sync --apply``.
Closed reports keep their probes as regression checks.

Apart from ``--close-fixed --apply`` it is a planning aid, not a product: it is
not imported by ``todoc`` and does not change any dataset. Keep it in sync with
``demo/projects/*/bugs/`` when a probe stops matching the report.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "packages" / "skill-manager" / "src"))

ENV = {**os.environ,
       "PYTHONPATH": os.pathsep.join([str(REPO / "src"), str(REPO / "packages" / "skill-manager" / "src")])}
LIVE_DEMO = (REPO / "demo").resolve()
LIVE_PROJECT = "todoc"
#: Р2=A: the state documentation lives only in the demo project.
STATE = REPO / "demo" / "projects" / "todoc" / "state"

FIXED = "fixed"
OPEN = "open"
STALE = "stale"
DUPLICATE = "duplicate"
MANUAL = "manual"
NOT_APPLICABLE = "not_applicable"
UNVERIFIED = "unverified"
ERROR = "error"

TERMINAL_REPORT_STATUSES = {"fixed", "wontfix", "duplicate"}


def accepts_project(args: tuple[str, ...]) -> bool:
    """True when the Click command addressed by ``args`` has a ``--project`` option."""
    import click
    from todoc.cli import cli
    command: click.Command = cli
    for token in args:
        if not isinstance(command, click.Group) or token not in command.commands:
            break
        command = command.commands[token]
    return any("--project" in getattr(param, "opts", ()) for param in command.params)


def call(root: Path, *args: str) -> tuple[int, dict | None, str]:
    # The live demo uses the projects layout: its reports live in project `todoc` (+ shared `core`).
    project = ["--project", LIVE_PROJECT] if root.resolve() == LIVE_DEMO and accepts_project(args) else []
    return call_args([*args, *project, "--root", str(root)])


def call_args(args: list[str]) -> tuple[int, dict | None, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "todoc", *args],
        cwd=str(REPO), env=ENV, capture_output=True, text=True,
    )
    try:
        return proc.returncode, json.loads(proc.stdout), proc.stderr
    except (ValueError, TypeError):
        return proc.returncode, None, proc.stderr


def codes(body: dict | None) -> list[str]:
    return [item.get("code", "") for item in (body or {}).get("diagnostics") or []]


def meta(body: dict | None) -> dict:
    return ((body or {}).get("data") or {}).get("meta") or {}


def result(body: dict | None) -> dict:
    return ((body or {}).get("data") or {}).get("result") or {}


def fresh(base: Path, name: str = "root") -> Path:
    root = base / name
    code, body, err = call(root, "init", "--apply")
    if code != 0:
        raise RuntimeError(f"init failed: {code} {codes(body)} {err[:200]}")
    return root


@dataclass
class Ctx:
    live: Path
    base: Path
    _temp_root: Path | None = field(default=None, repr=False)

    def fresh(self, name: str) -> Path:
        return fresh(self.base, name)

    def temp_root(self) -> Path:
        if self._temp_root is None:
            self._temp_root = fresh(self.base, "shared")
        return self._temp_root


@dataclass(frozen=True)
class Probe:
    key: str
    doc_id: str
    platform: str
    fn: Callable[[Ctx], tuple[str, str]]


# --- live probes (read-only) -------------------------------------------------


def probe_bug_015(ctx: Ctx) -> tuple[str, str]:
    from todoc.adapters.formats.markdown import parse_markdown

    doc = parse_markdown('---\ntitle: "a \\"b\\" c"\ndoc_type: note\n---\n\n# x\n')
    title = (doc.front_matter or {}).get("title")
    return (FIXED if title == 'a "b" c' else OPEN, f"yaml escape title={title!r}")


def probe_bug_016(ctx: Ctx) -> tuple[str, str]:
    doc = (STATE / "08-records-and-relations.md").read_text(encoding="utf-8")
    operators = all(token in doc for token in ("$in", "$gte", "$lte", "query.invalid_file"))
    example = '"entity_type"' in doc and '"filters"' in doc and "volume.value" in doc
    tags_note = "целиком" in doc and "--tag-in" in doc
    ok = operators and example and tags_note
    return (FIXED if ok else OPEN,
            f"operators={operators} example={example} tags_note={tags_note}")


def probe_bug_054(ctx: Ctx) -> tuple[str, str]:
    architecture = (STATE / "02-cli-architecture.md").read_text(encoding="utf-8")
    formats = (STATE / "05-formats.md").read_text(encoding="utf-8")
    search = (STATE / "07-search-and-read.md").read_text(encoding="utf-8")
    read_only = "не публикуют индекс" in architecture
    csv_filter = "перед `--rows`" in formats
    cursor = "next_cursor" in search and "complete" in search
    ok = read_only and csv_filter and cursor
    return (FIXED if ok else OPEN,
            f"read_only={read_only} csv_filter_before_rows={csv_filter} cursor={cursor}")


def probe_bug_059(ctx: Ctx) -> tuple[str, str]:
    # Plan code-documentation-sdd, Р2=A: the demo state is the source of truth, so the
    # copy step (tools/refresh_demo_state.py) and the drifting second copy in docs/state are gone.
    tool = (REPO / "tools" / "refresh_demo_state.py").exists()
    copies = sorted(p.name for p in (REPO / "docs" / "state").glob("*.md")) if (REPO / "docs" / "state").exists() else []
    own = len(list(STATE.glob("[0-9][0-9]-*.md")))
    ok = not tool and not copies and own >= 19
    return (FIXED if ok else OPEN, f"refresh tool={tool} docs/state copies={len(copies)} demo state docs={own}")


def probe_blame_silent_empty(ctx: Ctx) -> tuple[str, str]:
    # An empty blame/log answer names the cause: a typo in the path or section is a warning, not silence.
    _, missing, _ = call(ctx.live, "blame", "--path", "net-takogo-fayla.md")
    _, section, _ = call(ctx.live, "blame", "--path", "projects/todoc/HOME.md", "--section", "Нет такой секции")
    _, cwd_style, _ = call(ctx.live, "log", "--path", "demo/projects/todoc/HOME.md")
    _, present, _ = call(ctx.live, "blame", "--path", "projects/todoc/HOME.md")
    ok = (codes(missing) == ["history.path_not_found"] and codes(section) == ["history.section_not_found"]
          and codes(cwd_style) == ["history.path_not_found"] and not codes(present)
          and bool(result(present).get("items")))
    return (FIXED if ok else OPEN,
            f"blame missing={codes(missing)} section={codes(section)} log cwd-path={codes(cwd_style)} "
            f"blame HOME={len(result(present).get('items') or [])} events {codes(present)}")


def probe_bug_017(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "tree", "--limit", "5")
    m = meta(body)
    ok = code == 0 and m.get("truncated") is True and bool(m.get("next_cursor"))
    return (FIXED if ok else OPEN,
            f"tree limit=5 total={m.get('total')} returned={m.get('returned')} truncated={m.get('truncated')}")


def probe_bug_018(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "read", "--id", "doc:home", "--budget", "100")
    r = result(body)
    text = r.get("text") or ""
    ok = code == 0 and len(text) <= 140 and r.get("truncated") is True
    return (FIXED if ok else OPEN, f"read --budget 100 text_len={len(text)} truncated={r.get('truncated')}")


def probe_bug_068(ctx: Ctx) -> tuple[str, str]:
    doc_id = "doc:projects/todoc/archive/plan/bmad-wave-planning-skills.md"
    code, body, _ = call(ctx.live, "docs", "read", "--id", doc_id, "--budget", "120")
    data = result(body)
    budget = meta(body).get("budget") or {}
    compact = not {"headings", "tags", "related"}.intersection(data)
    actions = (body or {}).get("next_actions") or []
    argv = actions[0]["argv"] if actions else []
    code2, explicit, _ = call_args(argv[1:]) if argv else (None, None, "")
    metadata = result(explicit)
    hints = ((body or {}).get("guidance") or {}).get("items") or []
    ok = (code == 0 and compact and len(data.get("text", "")) == 120
          and budget.get("unit") == "unicode_characters"
          and set(budget.get("omitted_fields") or []) == {"headings", "tags", "related"}
          and any(hint.get("code") == "docs.read.metadata_budget" for hint in hints)
          and code2 == 0 and len(metadata.get("headings") or []) >= 20
          and "tags" in metadata and "related" in metadata and "text" not in metadata)
    output_bytes = len(json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8")) + 1
    return (FIXED if ok else OPEN,
            f"budget=120 text_chars={len(data.get('text', ''))} output_bytes={output_bytes} "
            f"compact={compact} retry_exit={code2} headings={len(metadata.get('headings') or [])}")


def probe_bug_019(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "search", "--query", "", "--limit", "2")
    ok = code == 2 and "usage.error" in codes(body)
    return (FIXED if ok else OPEN, f"empty query exit={code} codes={codes(body)}")


def probe_bug_020(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "records", "list", "--type", "bug_report", "--limit", "1")
    ok = code == 2 and "query.namespace_mismatch" in codes(body)
    return (FIXED if ok else OPEN, f"records list doc_type exit={code} codes={codes(body)}")


def probe_bug_021(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "explain-path", "demo/projects/core/harness/skill/SKILL.md")
    diag = ((body or {}).get("diagnostics") or [{}])[0]
    actions = (body or {}).get("next_actions") or []
    retry = actions[0]["argv"] if actions else []
    retry_ok = bool(retry) and retry[-1] == "projects/core/harness/skill/SKILL.md"
    code2, body2, _ = call_args([*retry[1:]]) if retry_ok else (None, None, "")
    ok = (code == 3 and "DATA_ROOT" in diag.get("message", "") and retry_ok and code2 == 0)
    return (FIXED if ok else OPEN,
            f"exit={code} retry={retry} retry_exit={code2}")


def probe_bug_024(ctx: Ctx) -> tuple[str, str]:
    # Предмет репорта — шум скилов в индексе; unknown вне skills/ (например,
    # changes/*/change.json) к нему не относится.
    code, body, _ = call(ctx.live, "docs", "list", "--type", "unknown",
                         "--origin", "document", "--within", "projects/core/harness/skills", "--limit", "1000")
    total = meta(body).get("total")
    ok = code == 0 and total == 0
    return (FIXED if ok else OPEN,
            f"docs list --type unknown --origin document --within skills exit={code} total={total}")


def probe_bug_026(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "doctor", "--scope", "environment")
    checks = (result(body).get("datasets") or [{}])[0].get("checks") or []
    ids = {c.get("id") for c in checks}
    required = {"entrypoint", "python", "venv", "encoding", "data_root"}
    statuses = {c.get("status") for c in checks}
    ok = code == 0 and required <= ids and statuses <= {"pass", "fail", "warn"}
    return (FIXED if ok else OPEN,
            f"doctor environment checks={sorted(ids)} statuses={sorted(map(str, statuses))}")


def probe_bug_025(ctx: Ctx) -> tuple[str, str]:
    idea = (ctx.live / "projects" / LIVE_PROJECT / "archive" / "ideas" / "action-logging.md").read_text(encoding="utf-8")
    release = (ctx.live / "projects" / LIVE_PROJECT / "reports" / "unified-cli-release.md").read_text(encoding="utf-8")
    # Отсрочка снимается реализацией: идея в статусе done больше не «отложена».
    realized = re.search(r"^status:\s*done\s*$", idea, re.M) is not None
    forward = "../../reports/unified-cli-release.md" in idea and ("отложена" in idea or realized)
    backward = "../archive/ideas/action-logging.md" in release
    return (FIXED if forward and backward else OPEN,
            f"idea->release={forward} release->idea={backward}")


def probe_bug_029(ctx: Ctx) -> tuple[str, str]:
    doc = (STATE / "17-skills-and-vault.md").read_text(encoding="utf-8")
    documented = "--vault skills" in doc and "--vault skill" in doc
    code, body, _ = call(ctx.live, "skills", "tree", "--vault", "projects/core/harness/skills", "--limit", "1000")
    main_ok = code == 0 and bool(result(body).get("skills"))
    code2, body2, _ = call(ctx.live, "skills", "tree", "--vault", "projects/core/harness/skill", "--limit", "1000")
    legacy_ok = code2 == 0 and bool(result(body2).get("skills"))
    vaults = {meta(body).get("scope", {}).get("vault"), meta(body2).get("scope", {}).get("vault")}
    ok = documented and main_ok and legacy_ok and vaults == {"projects/core/harness/skills", "projects/core/harness/skill"}
    return (FIXED if ok else OPEN,
            f"documented={documented} skills={main_ok} skill={legacy_ok} vaults={sorted(map(str, vaults))}")


def probe_bug_037(ctx: Ctx) -> tuple[str, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "todoc", "--output", "table", "docs", "list",
         "--type", "ghost", "--root", str(ctx.live)],
        cwd=str(REPO), env=ENV, capture_output=True, text=True,
    )
    first = (proc.stdout or "").lstrip()[:1]
    ok = proc.returncode == 2 and first not in ("{", "[")
    return (FIXED if ok else OPEN,
            f"global --output table error path exit={proc.returncode} first_char={first!r}")


def probe_bug_038(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "records", "list", "--type", "task", "--limit", "1")
    rid = (result(body).get("items") or [{}])[0].get("record_id")
    if not rid:
        return (MANUAL, "no task record in dataset")
    code, body, _ = call(ctx.live, "records", "read", "--id", rid, "--view", "nope")
    ok = "view.fallback" in codes(body)
    return (FIXED if ok else OPEN, f"records read --view nope codes={codes(body)}")


def probe_bug_039(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "records", "aggregate", "--metric", "volume", "--group-by", "date")
    discovery = ((body or {}).get("data") or {}).get("executed") is False
    ok = discovery or (code == 2 and "usage.error" in codes(body))
    return (FIXED if ok else OPEN,
            f"aggregate without --type exit={code} discovery={discovery} codes={codes(body)}")


def probe_bug_040(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "skills", "read", "--path", "coding/git/commit-message",
                         "--line-range", "5-1")
    range_ok = code == 3 and "usage.invalid_line_range" in codes(body)
    code2, body2, _ = call(ctx.live, "skills", "read", "--path", "coding/git/commit-message",
                           "--budget", "-1")
    budget_ok = code2 == 2 and "usage.error" in codes(body2)
    ok = range_ok and budget_ok
    return (FIXED if ok else OPEN,
            f"bad range exit={code} codes={codes(body)}; budget -1 exit={code2} codes={codes(body2)}")


def probe_bug_043(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "read", "--id", "doc:home", "--line-range", "9999-10000")
    ok = code == 3 and "usage.invalid_line_range" in codes(body)
    return (FIXED if ok else OPEN, f"line-range out of bounds exit={code} codes={codes(body)}")


def probe_bug_045(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "search", "--query", "и", "--budget", "50", "--limit", "10")
    budget = meta(body).get("budget")
    used = (budget or {}).get("used_bytes")
    exhausted = (budget or {}).get("exhausted")
    measured = len(json.dumps(body, ensure_ascii=False).encode("utf-8")) if body else 0
    ok = (code == 0 and isinstance(budget, dict) and isinstance(used, int)
          and used <= 50 and exhausted is True and measured >= used)
    return (FIXED if ok else OPEN,
            f"budget={budget} measured_utf8={measured} response_chars={len(json.dumps(body or {}))}")


def probe_bug_049(ctx: Ctx) -> tuple[str, str]:
    with tempfile.TemporaryDirectory(prefix="acc-patch-") as patch_dir:
        bad = Path(patch_dir) / "bad.json"
        bad.write_text(json.dumps({"ops": [{"op": "explode", "line": 1}]}), encoding="utf-8")
        code, body, _ = call(ctx.live, "docs", "edit", "--id", "doc:home",
                             "--patch-file", str(bad), "--preview")
    ok = code == 3 and "edit.op_unknown" in codes(body)
    return (FIXED if ok else OPEN, f"invalid op exit={code} codes={codes(body)}")


def probe_bug_050(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "search", "--query", "x", "--limit", "0")
    ok = code == 2 and "usage.error" in codes(body)
    return (FIXED if ok else OPEN, f"limit 0 exit={code} codes={codes(body)}")


def probe_bug_055(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "search", "--type", "ghost", "--limit", "2")
    type_ok = code == 2 and "docs.unknown_type" in codes(body)
    code2, body2, _ = call(ctx.live, "docs", "search", "--query", "x", "--within",
                            "no/such/dir", "--limit", "2")
    scope_ok = code2 == 2 and "usage.path_not_found" in codes(body2)
    return (FIXED if type_ok and scope_ok else OPEN,
            f"unknown type exit={code} codes={codes(body)}; missing scope exit={code2} "
            f"codes={codes(body2)}")


def probe_bug_056(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "tags", "list", "--limit", "1000")
    rows = result(body).get("items") or []
    catalog = code == 0 and bool(rows) and all({"count", "mirrors"} <= set(row) for row in rows)
    mirrors = sum(row.get("mirrors", 0) for row in rows)
    code2, body2, _ = call(ctx.live, "tags", "set", "--id", "doc:projects/todoc/bugs/archive/bug-no-tag-listing-or-record-filter.md",
                           "--tags", "tags", "--mode", "add")
    preview = code2 == 0 and result(body2).get("preview") is True and result(body2).get("applied") is False
    code3, body3, _ = call(ctx.live, "docs", "tree", "--tag-in", "tags", "--view", "flat", "--fields", "id,path,kind")
    tree = code3 == 0 and any(item.get("kind") == "document" for item in result(body3).get("items") or [])
    code4, body4, _ = call(ctx.live, "records", "list", "--entity-type", "document", "--tag-in", "authored",
                           "--limit", "1")
    records = code4 == 0 and bool(result(body4).get("items"))
    ok = catalog and mirrors > 0 and preview and tree and records
    return (FIXED if ok else OPEN,
            f"tags list exit={code} tags={len(rows)} mirrors={mirrors}; tags set preview exit={code2}; "
            f"docs tree --tag-in exit={code3}; records list --tag-in exit={code4} codes={codes(body4)}")


def probe_bug_057(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "search", "--type", "bug_report",
                         "--fields", "path,status", "--limit", "1")
    search_status = code == 0 and bool(result(body).get("items"))
    code2, body2, _ = call(ctx.live, "docs", "list", "--type", "bug_report", "--origin", "document",
                           "--status", "open", "--limit", "1", "--fields", "path,status,origin")
    origin_ok = code2 == 0 and meta(body2).get("total") is not None
    code3, body3, _ = call(ctx.live, "docs", "list", "--type", "ghost", "--limit", "1")
    unknown_ok = code3 == 2 and "docs.unknown_type" in codes(body3)
    code4, body4, _ = call(ctx.live, "docs", "search", "--query", "x", "--fields", "ghost")
    fields_ok = (code4 == 2 and (body4 or {}).get("next_actions", [{}])[0].get("argv")
                 == ["todoc", "docs", "list", "--fields-help"])
    code5, body5, _ = call(ctx.live, "records", "list", "--type", "bug_report")
    namespace_ok = (code5 == 2 and (body5 or {}).get("next_actions", [{}])[0].get("argv")
                    == ["todoc", "docs", "list", "--origin", "document"])
    ok = search_status and origin_ok and unknown_ok and fields_ok and namespace_ok
    return (FIXED if ok else OPEN,
            f"search status={search_status} origin={origin_ok} unknown_type={unknown_ok} "
            f"fields_route={fields_ok} namespace_route={namespace_ok}")


def probe_bug_060(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "list", "--type", "idea",
                         "--status", "captured|planned", "--limit", "1000")
    pipe_total = meta(body).get("total")
    code2, body2, _ = call(ctx.live, "docs", "list", "--type", "idea",
                           "--status", "captured", "--status", "planned", "--limit", "1000")
    repeated_total = meta(body2).get("total")
    ok = (code == 0 and code2 == 0 and isinstance(pipe_total, int) and pipe_total > 0
          and pipe_total == repeated_total)
    return (FIXED if ok else OPEN,
            f"status pipe total={pipe_total} repeated total={repeated_total}")


# --- isolated probes (temp dataset) -----------------------------------------


def probe_bug_013(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("docs-new")
    code, body, _ = call(root, "docs", "new", "--type", "note", "--title", "T", "--apply")
    r = result(body)
    doc_id = r.get("id")
    saved = code == 0 and doc_id == f"doc:{r.get('path')}" and "record_id" in r
    read_code, read_body, _ = call(root, "docs", "read", "--id", doc_id or "doc:absent")
    readable = read_code == 0 and result(read_body).get("resolved_from") is None
    return (FIXED if saved and readable else OPEN,
            f"docs new id={doc_id!r} record_id={r.get('record_id')!r}; read exit={read_code}")


def probe_bug_014(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("edit-preview")
    code, body, _ = call(root, "docs", "new", "--type", "note", "--title", "T", "--apply")
    doc_id = result(body).get("id") or "doc:home"
    path = root / (result(body).get("path") or "")
    before = path.read_bytes() if path.is_file() else b""
    with tempfile.TemporaryDirectory(prefix="acc-patch-") as patch_dir:
        patch = Path(patch_dir) / "p.json"
        patch.write_text(json.dumps({"ops": [{"op": "insert_after", "line": 1, "text": "MARKER"}]}),
                         encoding="utf-8")
        code, body, _ = call(root, "docs", "edit", "--id", doc_id,
                             "--patch-file", str(patch), "--preview")
        numbered = result(body).get("numbered")
        marked = [row for row in numbered or [] if row.get("text") == "MARKER"]
        numbered_ok = bool(marked) and marked[0].get("line") == 2
        unchanged = (path.read_bytes() if path.is_file() else b"") == before
        patch.write_text(json.dumps({"ops": [{"line": 1, "text": "Y", "expect": "no-such-line"}]}),
                         encoding="utf-8")
        code2, body2, _ = call(root, "docs", "edit", "--id", doc_id,
                               "--patch-file", str(patch), "--apply")
    mismatch_ok = code2 == 3 and "edit.expect_mismatch" in codes(body2)
    unchanged = unchanged and (path.read_bytes() if path.is_file() else b"") == before
    ok = code == 0 and numbered_ok and unchanged and mismatch_ok
    return (FIXED if ok else OPEN,
            f"numbered_after_insert={numbered_ok} preview_unchanged={unchanged} "
            f"expect_mismatch={mismatch_ok}")


def probe_bug_027(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("skills-root")
    skills = root / "skills"
    (skills / "child").mkdir(parents=True, exist_ok=True)
    (skills / "SKILL.md").write_text("---\nname: root\ndescription: Root skill\n---\n", encoding="utf-8")
    (skills / "child" / "SKILL.md").write_text(
        "---\nname: child\ndescription: Child skill\n---\n", encoding="utf-8")
    code, body, _ = call(root, "skills", "tree")
    paths = {row.get("path") for row in result(body).get("skills") or []}
    ok = code == 0 and "child" in paths
    return (FIXED if ok else OPEN, f"root SKILL.md exit={code} skills={sorted(map(str, paths))}")


def probe_bug_034_change(ctx: Ctx) -> tuple[str, str]:
    from unittest import mock

    import todoc.application.changes as changes

    root = ctx.fresh("containment")
    outside = ctx.base / "outside-sentinel.md"
    outside.write_text("SECRET-OUTSIDE", encoding="utf-8")
    code, body, _ = call(root, "change", "open", "--title", "Boundary", "--apply")
    cid = result(body).get("change_id")
    if not cid:
        return (ERROR, f"change open failed: exit={code} codes={codes(body)}")
    folder = root / "changes" / cid.split(":", 1)[-1] / "deltas"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "evil.md").write_text(
        "---\ntarget: ../outside-sentinel.md\ndoc_type: delta\n---\n\n# D\n\n## ADDED: X\n\nPWNED\n",
        encoding="utf-8")
    reads: list[str] = []
    real_hash = changes.file_hash
    real_read_text = Path.read_text

    def guarded_hash(path):
        resolved = Path(path).resolve()
        if resolved == outside.resolve():
            reads.append(str(resolved))
            return "sha256:deadbeef"
        return real_hash(path)

    def guarded_read_text(self, *args, **kwargs):
        if self.resolve() == outside.resolve():
            reads.append(str(self.resolve()))
            return "SECRET-OUTSIDE"
        return real_read_text(self, *args, **kwargs)

    with mock.patch.object(changes, "file_hash", guarded_hash), \
            mock.patch.object(Path, "read_text", guarded_read_text):
        diags = changes.validate_change(root, cid)
    code2, body2, _ = call(root, "change", "apply", cid, "--apply")
    unchanged = outside.read_text(encoding="utf-8") == "SECRET-OUTSIDE"
    codes2 = codes(body2)
    if reads:
        return (OPEN, f"delta target outside root was read: {reads[0]}")
    if [d.code for d in diags] != ["change.delta_target_outside_root"]:
        return (OPEN, f"unexpected validate diagnostics: {[d.code for d in diags]}")
    if code2 == 3 and "change.delta_target_outside_root" in codes2 and unchanged:
        return (FIXED, f"outside target refused with change.delta_target_outside_root; apply exit={code2}")
    return (OPEN, f"outside read blocked but apply exit={code2} codes={codes2}")


def probe_bug_035_history(ctx: Ctx) -> tuple[str, str]:
    root = ctx.temp_root()
    code, body, _ = call(root, "history", "show", "--path", "notes/a.md")
    old_gone = code == 2 and "usage.error" in codes(body)
    code2, body2, _ = call(root, "show", "--path", "../outside.md")
    successors_refuse = code2 == 2 and "docs.invalid_scope" in codes(body2)
    ok = old_gone and successors_refuse
    return (FIXED if ok else OPEN,
            f"nested history show exit={code}; successor show refuses escaping path exit={code2}")


def probe_bug_035_skills(ctx: Ctx) -> tuple[str, str]:
    return (DUPLICATE, "duplicate of bugs/bug-skills-tree-crash-on-root-skill-md.md")


def probe_bug_036(ctx: Ctx) -> tuple[str, str]:
    root = ctx.temp_root()
    src = ctx.base / "skill-import"
    src.mkdir(parents=True, exist_ok=True)
    (src / "SKILL.md").write_text("---\nname: x\ndescription: y\n---\n", encoding="utf-8")
    code, body, _ = call(root, "skills", "import", "--src", str(src), "--into", "../escaped", "--apply")
    ok = (code == 2 and "docs.invalid_scope" in codes(body)
          and not (ctx.base / "escaped").exists())
    return (FIXED if ok else OPEN,
            f"skills import --into ../escaped exit={code} codes={codes(body)}")


def probe_bug_041(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("filters")
    workouts = root / "records" / "workouts"
    workouts.mkdir(parents=True, exist_ok=True)
    for name, day in (("a", "2026-11-30"), ("b", "2026-11-20"), ("c", "2026-11-20"), ("d", "2026-11-21")):
        (workouts / f"{name}.json").write_text(json.dumps({
            "schema_version": 1, "record_id": f"workout:{name}", "entity_type": "workout",
            "date": day, "volume": {"value": 10, "unit": "kg"}}), encoding="utf-8")
    call(root, "index", "rebuild")
    code, body, _ = call(root, "records", "list", "--type", "workout",
                         "--since", "2026-11-20", "--until", "2026-11-21", "--limit", "1")
    m = meta(body)
    ok = m.get("total") == 3 and m.get("returned") == 1
    return (FIXED if ok else OPEN,
            f"filters before limit total={m.get('total')} returned={m.get('returned')}")


def probe_bug_042(ctx: Ctx) -> tuple[str, str]:
    root = ctx.temp_root()
    with tempfile.TemporaryDirectory(prefix="acc-spec-") as spec_dir:
        spec = Path(spec_dir) / "query.json"
        spec.write_text(json.dumps({"filters": {"tags": ["a"]}}), encoding="utf-8")
        code, body, _ = call(root, "records", "query", "--query-file", str(spec))
    ok = code in (2, 3) and "query.invalid_file" in codes(body)
    return (FIXED if ok else OPEN, f"invalid QuerySpec exit={code} codes={codes(body)}")


def probe_bug_044(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("no-index")
    shutil.rmtree(root / ".todoc" / "index", ignore_errors=True)
    code, body, _ = call(root, "status")
    actions = (body or {}).get("next_actions") or []
    ok = code == 0 and bool(actions) and all("argv" in a and "purpose" in a for a in actions)
    return (FIXED if ok else OPEN, f"status without index next_actions={actions}")


def probe_bug_046(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("fix-link")
    notes = root / "notes"
    notes.mkdir(parents=True, exist_ok=True)
    (notes / "runbook.md").write_text("---\ntitle: Runbook\ndoc_type: note\n---\n\n# Runbook\n",
                                      encoding="utf-8")
    source = notes / "a.md"
    source.write_text(
        "---\ntitle: A\ndoc_type: note\n---\n\n"
        "В тексте уже упомянут runbok.md как пример опечатки.\n\n"
        "Ссылка: [runbook](runbok.md).\n",
        encoding="utf-8")
    code, body, _ = call(root, "validate", "--all")
    target = None
    for diag in (body or {}).get("diagnostics") or []:
        if diag.get("code") == "markdown.link.target_missing" and diag.get("id"):
            target = diag
            break
    if target is None:
        return (ERROR, "no link diagnostic produced for the fixture")
    fix = next((item for item in target.get("suggested_fixes") or []
                if item.get("kind") == "replace_link_target"), None)
    if fix is None:
        return (OPEN, f"no replace_link_target suggestion: {target.get('suggested_fixes')}")
    code, body, _ = call(root, "fix", "--diagnostic", target["id"], "--apply")
    after = source.read_text(encoding="utf-8")
    link_fixed = "](runbok.md)" not in after and "](runbook.md)" in after
    prose_kept = "runbok.md как пример опечатки" in after
    code2, body2, _ = call(root, "validate", "--all")
    clean = not any(c == "markdown.link.target_missing" for c in codes(body2))
    ok = code == 0 and link_fixed and prose_kept and clean
    return (FIXED if ok else OPEN,
            f"fix exit={code} link_replaced={link_fixed} prose_kept={prose_kept} revalidate_clean={clean}")


def probe_bug_047(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("relations")
    (root / "r.json").write_text(json.dumps({
        "schema_version": 1, "record_id": "task:x", "entity_type": "task",
        "relations": [{"type_id": "implements", "target": "not-an-object"}]}), encoding="utf-8")
    code, body, _ = call(root, "validate", "--all")
    ok = any(c.startswith("relation.") for c in codes(body))
    return (FIXED if ok else OPEN, f"malformed relation codes={codes(body)[:4]}")


def probe_bug_048(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("utf8")
    (root / "bad.md").write_bytes(b"# Bad \xff\xfe\n")
    call(root, "index", "rebuild")
    code, body, _ = call(root, "docs", "search", "--query", "Bad")
    ok = code in (0, 6) and "file.unreadable" in codes(body)
    return (FIXED if ok else OPEN, f"invalid utf8 exit={code} codes={codes(body)}")


def probe_bug_051(ctx: Ctx) -> tuple[str, str]:
    from todoc.adapters.filesystem.scanner import atomic_write

    with tempfile.TemporaryDirectory(prefix="acc-create-") as tmp:
        target = Path(tmp) / "x.json"
        target.write_text("first", encoding="utf-8")
        try:
            atomic_write(target, "second", exclusive=True)
        except FileExistsError:
            unchanged = target.read_text(encoding="utf-8") == "first"
            return (FIXED if unchanged else OPEN,
                    f"FileExistsError raised; target unchanged={unchanged}")
        return (OPEN, "exclusive atomic_write overwrote an existing target")


def probe_bug_052(ctx: Ctx) -> tuple[str, str]:
    from unittest import mock

    from todoc.application.registry import RegistryStore

    with tempfile.TemporaryDirectory(prefix="acc-publish-") as tmp:
        store = RegistryStore(Path(tmp))
        store.publish({"dataset_id": "old"}, [], [], [], [], [])
        real_rename = Path.rename
        raised = False

        def failing_rename(self, target):
            if self.name == "staged":
                raise OSError("injected rename failure")
            return real_rename(self, target)

        with mock.patch.object(Path, "rename", failing_rename):
            try:
                store.publish({"dataset_id": "new"}, [], [], [], [], [])
            except OSError:
                raised = True
        payload = store.load_current()
        restored = bool(payload) and payload.get("dataset_id") == "old"
        return (FIXED if raised and restored else OPEN,
                f"failure_raised={raised} previous_generation_restored={restored}")


def probe_bug_053(ctx: Ctx) -> tuple[str, str]:
    node_ids = [
        "tests/cli/test_cli_contract.py::test_every_leaf_command_is_covered",
        "tests/cli/test_cli_contract.py::test_inventory_preserves_public_option_grammar",
    ]
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", *node_ids],
                          cwd=str(REPO), env=ENV, capture_output=True, text=True)
    return (FIXED if proc.returncode == 0 else OPEN,
            f"contract inventory tests exit={proc.returncode}")


#: Queue plan reports (D12 of demo/projects/todoc/archive/plan/overview-tags-reanchor.md): test names per report.
QUEUE_REPORT_TESTS: dict[str, tuple[str, ...]] = {
    "bug-queue-error-policy": ("test_cli_error_routes_to_recovery", "test_error_falls_back_to_user",
                "test_used_handler_falls_back_without_losing_error", "test_invalid_queue_mutation_does_not_route"),
    "bug-queue-state-and-branches": ("test_unresolved_branch_is_not_inactive", "test_selected_branch_join",
                "test_repair_does_not_complete_required_source", "test_human_answer_needs_no_fake_file"),
    "bug-queue-preview-replay": ("test_replay_uses_original_hash", "test_changed_payload_conflicts_before_replay",
                "test_apply_clock_only_allowed_pointers", "test_history_gc_does_not_repeat_operation"),
    "bug-queue-install-and-generic-bypass": ("test_custom_entity_type_directory_install", "test_modified_or_partial_bundle_refused",
                "test_docs_json_edit_cannot_bypass", "test_entity_type_change_cannot_bypass",
                "test_sync_reports_invalid_external_state"),
    "bug-queue-history-and-commit-contract": ("test_queue_metadata_roundtrip", "test_move_error_contract_unchanged", "test_commit_lock_order",
                "test_control_install_reloads_context", "test_queue_postcommit_failure_and_replay"),
}


def _test_node_ids(names: tuple[str, ...]) -> tuple[list[str], list[str]]:
    """Node ids ``file::name`` of test functions defined under tests/, and the missing names."""
    found: dict[str, str] = {}
    for path in sorted((REPO / "tests").rglob("test_*.py")):
        text = path.read_text(encoding="utf-8")
        for name in names:
            if name not in found and re.search(rf"^(?:async )?def {name}\(", text, re.M):
                found[name] = f"{path.relative_to(REPO).as_posix()}::{name}"
    return [found[name] for name in names if name in found], [name for name in names if name not in found]


def queue_report_probe(bug_id: str) -> Callable[[Ctx], tuple[str, str]]:
    """bug-queue-error-policy, bug-queue-state-and-branches, bug-queue-preview-replay, bug-queue-install-and-generic-bypass, bug-queue-history-and-commit-contract: fixed when every D12 test exists and passes; else open with the missing names."""
    def probe(ctx: Ctx) -> tuple[str, str]:
        del ctx
        node_ids, missing = _test_node_ids(QUEUE_REPORT_TESTS[bug_id])
        if missing:
            return OPEN, f"tests {len(node_ids)}/{len(node_ids) + len(missing)}; missing: {', '.join(missing)}"
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
                               *node_ids], cwd=str(REPO), env=ENV, capture_output=True, text=True)
        return (FIXED if proc.returncode == 0 else OPEN,
                f"tests {len(node_ids)}/{len(node_ids)} present; pytest exit={proc.returncode}")
    return probe


# --- static probes (never promoted to fixed) --------------------------------


def probe_bug_023(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: a clean clone works via the harness entrypoint.

    Full provisioning is exercised by ``tests/test_bootstrap.py`` (structure) and
    a manual clean-clone run; here we assert the launchers exist, provision deps,
    and the live launcher answers ``--version`` without a network install.
    """
    launchers = all((REPO / "tools" / name).is_file()
                    for name in ("todoc", "bootstrap.sh", "bootstrap.ps1", "todoc.ps1"))
    if not launchers:
        return OPEN, "no harness entrypoint"
    bootstrap = (REPO / "tools" / "bootstrap.sh").read_text(encoding="utf-8")
    ps1 = (REPO / "tools" / "bootstrap.ps1").read_text(encoding="utf-8")
    sh_installs = re.search(r"pip\s+install|pip --python", bootstrap) is not None and "-m venv" in bootstrap
    ps_installs = re.search(r"pip\s+install", ps1) is not None and "-m venv" in ps1
    proc = subprocess.run([str(REPO / "tools" / "todoc"), "--version"],
                          cwd=str(REPO), env=ENV, capture_output=True, text=True)
    launcher_ok = proc.returncode == 0 and "todoc, version" in proc.stdout
    ok = sh_installs and ps_installs and launcher_ok
    return (FIXED if ok else OPEN,
            f"sh_provisions={sh_installs} ps1_provisions={ps_installs} "
            f"launcher_exit={proc.returncode}")


def probe_bug_028(ctx: Ctx) -> tuple[str, str]:
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    present = "внешние одинарные кавычки" in agents
    return (UNVERIFIED if present else OPEN,
            "AGENTS.md phrase present; runtime contract not executed" if present
            else "AGENTS.md runtime contract missing")

def probe_bug_032(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: change commands must emit POSIX paths on any platform."""
    src = (REPO / "src" / "todoc" / "application" / "changes.py").read_text(encoding="utf-8")
    bad = re.findall(r"str\([^)]*relative_to", src)
    root = ctx.fresh("posix")
    code, body, _ = call(root, "change", "open", "--apply", "--title", "Пути")
    path = result(body).get("path", "")
    ok = not bad and code == 0 and "\\" not in path
    return (FIXED if ok else OPEN, f"native_path_strings={len(bad)} open_exit={code} path={path}")

def probe_bug_034_windows(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: history tests are Windows-safe and the journal is LF-only."""
    hist = (REPO / "tests" / "unit" / "test_history.py").read_text(encoding="utf-8")
    journal_src = (REPO / "src" / "todoc" / "adapters" / "history" / "journal.py").read_text(encoding="utf-8")
    posix_marked = hist.count("posix_only") >= 7  # 1 определение маркера + 6 декораторов
    writes_bytes = "doc.write_bytes" in hist
    lf_journal = 'open("ab")' in journal_src
    ok = posix_marked and writes_bytes and lf_journal
    return (FIXED if ok else OPEN,
            f"posix_marks={hist.count('posix_only')} write_bytes={writes_bytes} lf_journal={lf_journal}")


def probe_bug_058(ctx: Ctx) -> tuple[str, str]:
    # Маршрут проверяется исполнением: тест извлекает примеры из AGENTS.md, диспетчера
    # и скилов todoc-backlog / todoc-docs и запускает read-only на копии демо (D11).
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    routed = "plan portfolio" in agents and "--status-not" in agents
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           "tests/unit/test_published_examples.py"],
                          cwd=str(REPO), env=ENV, capture_output=True, text=True)
    ok = routed and proc.returncode == 0
    return (FIXED if ok else OPEN,
            f"overview route in AGENTS.md={routed} published examples exit={proc.returncode}")


def probe_bug_069(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "plan", "portfolio", "--fields", "id,doc_type,status,phase", "--limit", "1000")
    items = (((body or {}).get("data") or {}).get("result") or {}).get("items") or []
    after = [item for item in items if item.get("doc_type") == "after_plan"]
    phased = bool(after) and all(item.get("phase") not in (None, "unknown") for item in after)
    coverage = "coverage" in (((body or {}).get("data") or {}).get("result") or {})
    code2, body2, _ = call(ctx.live, "docs", "list", "--doc-type", "plan|idea|after_plan",
                           "--status-not", "done|superseded|rejected", "--fields", "id,status", "--limit", "1000")
    rows = (((body2 or {}).get("data") or {}).get("result") or {}).get("items") or []
    negative = code2 == 0 and bool(rows) and all(row.get("status") not in ("done", "superseded", "rejected")
                                                 for row in rows)
    ok = code == 0 and phased and coverage and negative
    return (FIXED if ok else OPEN,
            f"portfolio exit={code} after_plan phased={phased} ({len(after)}) coverage={coverage} "
            f"status-not exit={code2} rows={len(rows)}")


def probe_bug_011(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: idea → plan with derived_from → idea status → stale → reanchor."""
    root = ctx.fresh("reanchor")
    (root / "ideas").mkdir()
    (root / "ideas" / "x.md").write_text('---\ntitle: "Идея"\nupdated: 2020-01-01\nstatus: captured\n---\n\n# Идея\n',
                                         encoding="utf-8")
    _code, body, _ = call(root, "stale", "--anchor", "ideas/x.md")
    anchors = result(body).get("anchors") or [{}]
    (root / "plan").mkdir()
    (root / "plan" / "x.md").write_text(f'---\ntitle: "План"\nderived_from: ["{anchors[0].get("anchor")}"]\n---\n\n# План\n',
                                        encoding="utf-8")
    _code, body, _ = call(root, "docs", "status", "--id", "doc:ideas/x.md", "--set", "planned")
    code1, body1, _ = call(root, "docs", "status", "--id", "doc:ideas/x.md", "--set", "planned", "--apply",
                           "--if-hash", str(result(body).get("plan_hash")))
    hinted = result(body1).get("dependents_drifted") == ["plan/x.md"]
    drift = result(call(root, "stale")[1]).get("stale")
    _code, preview, _ = call(root, "stale", "--reanchor", "plan/x.md")
    code2, _body2, _ = call(root, "stale", "--reanchor", "plan/x.md", "--apply",
                            "--if-hash", str(result(preview).get("expected_hash")))
    after = result(call(root, "stale")[1]).get("stale")
    ok = code1 == 0 and hinted and drift == 1 and len(result(preview).get("changes") or []) == 1 \
        and code2 == 0 and after == 0
    return (FIXED if ok else OPEN,
            f"status apply exit={code1} dependents_drifted={hinted}; stale {drift} -> reanchor exit={code2} -> {after}")


def probe_bug_084(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("duplicate-key")
    target = root / "notes" / "bug-084-probe.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('---\ntitle: "bug-duplicate-front-matter-key-silent"\ntags: [a1, b1]\ntags: [c1]\n---\n\n# bug-duplicate-front-matter-key-silent\n', encoding="utf-8")
    code, body, _ = call(root, "validate", "--all")
    hits = [d for d in (body or {}).get("diagnostics") or []
            if d.get("code") == "markdown.front_matter.duplicate_key" and d.get("path", "").endswith("bug-084-probe.md")]
    ok = len(hits) == 1 and (hits[0].get("location") or {}).get("line") == 4
    return (FIXED if ok else OPEN, f"validate exit={code} duplicate_key hits={len(hits)}")


def probe_bug_085(ctx: Ctx) -> tuple[str, str]:
    root = ctx.fresh("template-front-matter")
    base = root / ".todoc" / "doc_types" / "fm_probe"
    base.mkdir(parents=True, exist_ok=True)
    (base / "type.json").write_text(json.dumps({
        "schema_version": 1, "type_id": "fm_probe", "version": "0.1", "kind": "doc_type",
        "description": "probe", "format": "markdown", "template": "template.md"}), encoding="utf-8")
    (base / "template.md").write_text("---\nname: x\n---\n\n# {title}\n", encoding="utf-8")
    code, body, _ = call(root, "docs", "new", "--apply", "--title", "T", "--type", "fm_probe", "--dir", "notes")
    refused = code != 0 and codes(body) == ["types.template_invalid"] and not (root / "notes").exists()
    starts = sorted(path.parent.name for path in (ctx.live / ".todoc" / "doc_types").glob("*/template.*")
                    if path.read_text(encoding="utf-8").lstrip("\ufeff").startswith("---"))
    ok = refused and not starts
    return (FIXED if ok else OPEN, f"docs new exit={code} codes={codes(body)}; live templates with front matter={starts}")


def probe_bug_086(ctx: Ctx) -> tuple[str, str]:
    """Report scenario, after the fact: the live demo was moved by migrate-flat; its glossary terms
    now point into projects/core/glossary/ and the dataset stays valid."""
    code, body, _ = call(ctx.live, "validate", "--all")
    terms = [json.loads(path.read_text(encoding="utf-8")).get("source_path", "")
             for path in ctx.live.glob("projects/*/records/terms/*.json")]
    projected = bool(terms) and all(term.startswith("projects/") for term in terms)
    ok = code == 0 and codes(body) == [] and projected
    return (FIXED if ok else OPEN, f"validate exit={code} codes={codes(body)[:3]}; terms={len(terms)} projected={projected}")


def probe_bug_087(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: first project init in a flat dataset with content."""
    root = ctx.fresh("layout-switch")
    (root / "notes").mkdir()
    (root / "notes" / "a.md").write_text("---\ntitle: A\n---\n\n# A\n", encoding="utf-8")
    code, body, _ = call(root, "project", "init", "todoc")
    switch = result(body).get("layout_switch") or {}
    code2, body2, _ = call(root, "project", "init", "todoc", "--apply", "--if-hash", str(result(body).get("plan_hash")))
    ok = (code == 0 and switch.get("documents_outside") == 1 and "project.layout_switch" in codes(body)
          and code2 != 0 and codes(body2) == ["project.layout_switch"] and not (root / "projects").exists())
    return (FIXED if ok else OPEN, f"preview switch={bool(switch)} codes={codes(body)}; apply exit={code2} {codes(body2)}")


def probe_bug_088(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: edit a file, `sync` without --apply must say it wrote nothing and offer --apply."""
    root = ctx.fresh("sync-preview")
    call(root, "docs", "new", "--apply", "--type", "note", "--title", "N", "--path", "notes/n.md")
    note = root / "notes" / "n.md"
    note.write_text(note.read_text(encoding="utf-8") + "\nabc\n", encoding="utf-8")
    code, body, _ = call(root, "sync", "notes/n.md")
    hinted = [item.get("code") for item in ((body or {}).get("guidance") or {}).get("items") or []] == ["sync.preview_only"]
    offered = any("--apply" in (action.get("argv") or []) for action in (body or {}).get("next_actions") or [])
    rules = "todoc sync --root" not in (REPO / "AGENTS.md").read_text(encoding="utf-8")
    ok = code == 0 and hinted and offered and rules
    return (FIXED if ok else OPEN, f"sync exit={code} guidance={hinted} next_actions --apply={offered} AGENTS.md={rules}")


def probe_bug_089(ctx: Ctx) -> tuple[str, str]:
    template = ctx.live / ".todoc" / "doc_types" / "bug_report" / "template.md"
    heading = next((line for line in template.read_text(encoding="utf-8").splitlines() if line.startswith("# ")), "")
    return (FIXED if "{title}" in heading else OPEN, f"bug_report template H1={heading!r}")


def probe_bug_090(ctx: Ctx) -> tuple[str, str]:
    """Report scenario: one vault read as a project layer and as a flat vault gives the same slice."""
    root = ctx.fresh("skills-depth")
    vault = "projects/core/harness/skills"
    for rel in ("top", "process/plan", "process/bmad/deep/wave"):
        folder = root / vault / rel
        folder.mkdir(parents=True)
        name = folder.name
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Probe {name}.\n---\n\n# {name}\n",
                                         encoding="utf-8")
    (root / "projects" / "core" / ".config.json").write_text('{"schema_version": 1, "title": "Core"}', encoding="utf-8")
    code, body, _ = call(root, "skills", "tree", "--project", "core", "--view", "flat", "--limit", "100")
    code2, body2, _ = call(root, "skills", "tree", "--vault", vault, "--view", "flat", "--limit", "100")
    layered, flat = result(body), result(body2)
    ok = code == 0 and code2 == 0 and layered.get("counts") == flat.get("counts") \
        and len(layered.get("items") or []) == len(flat.get("items") or []) == 3
    return (FIXED if ok else OPEN, f"layer counts={layered.get('counts')} items={len(layered.get('items') or [])}; "
                                   f"flat counts={flat.get('counts')} items={len(flat.get('items') or [])}")


def probe_bug_091(ctx: Ctx) -> tuple[str, str]:
    import tomllib
    options = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"]["ini_options"]
    addopts = str(options.get("addopts", ""))
    return (FIXED if "-q" not in addopts.split() else OPEN, f"pyproject addopts={addopts!r}")


def probe_bug_092(ctx: Ctx) -> tuple[str, str]:
    def body(path: Path) -> str:
        return re.sub(r"^---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), count=1, flags=re.S).lstrip("\n")
    same = body(ctx.live / "projects" / "core" / "harness" / "skill" / "SKILL.md") == body(REPO / "SKILL.md")
    return (FIXED if same else OPEN, f"demo/projects/core/harness/skill/SKILL.md body == SKILL.md body: {same}")


def probe_bug_099(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "list", "--doc-type", "after_plan", "--origin", "document",
                         "--fields", "id,path", "--limit", "1000")
    paths = [item.get("path", "") for item in result(body).get("items") or []]
    mirrors = [path for path in paths if "/records/" in f"/{path}"]
    ok = code == 0 and bool(paths) and not mirrors
    return (FIXED if ok else OPEN, f"after_plan documents={len(paths)} record mirrors counted as documents={len(mirrors)}")


def probe_bug_100(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "read", "--id", "doc:projects/todoc/archive/plan/bmad-wave-planning-skills.md",
                         "--budget", "120")
    argv = ((body or {}).get("next_actions") or [{}])[0].get("argv") or []
    carried = "--project" in argv
    code2, _body2, _ = call_args(argv[1:]) if argv else (None, None, "")
    ok = code == 0 and carried and code2 == 0
    return (FIXED if ok else OPEN, f"next_action carries --project={carried} retry_exit={code2}")


def probe_bug_101(ctx: Ctx) -> tuple[str, str]:
    code, body, _ = call(ctx.live, "docs", "tree", "--tag-in", "tags", "--view", "flat", "--fields", "id,kind",
                         "--scope", "all")  # tagged plans are archived since 2026-12-07
    kinds = [item.get("kind") for item in result(body).get("items") or []]
    ok = code == 0 and kinds.count("document") >= 3
    return (FIXED if ok else OPEN, f"docs tree --tag-in tags exit={code} documents={kinds.count('document')}")


def probe_bug_098(ctx: Ctx) -> tuple[str, str]:
    """Preview only (no --apply): the integer the bug_report template asks for is accepted."""
    with tempfile.TemporaryDirectory(prefix="acc-attrs-") as tmp:
        attrs = Path(tmp) / "attrs.json"
        attrs.write_text(json.dumps({"tokens_extra_est": 6000}), encoding="utf-8")
        code, body, _ = call(ctx.live, "docs", "new", "--doc-type", "bug_report", "--title", "probe",
                             "--path", "bugs/bug-zz-probe-098.md", "--attributes-file", str(attrs))
    ok = code == 0 and (result(body).get("attributes") or {}).get("tokens_extra_est") == 6000
    return (FIXED if ok else OPEN, f"docs new preview tokens_extra_est=6000 exit={code} codes={codes(body)}")


def probe_bug_102(ctx: Ctx) -> tuple[str, str]:
    """Preview only: a relation to a document id is refused before the write."""
    with tempfile.TemporaryDirectory(prefix="acc-rel-") as tmp:
        draft = Path(tmp) / "cap.json"
        draft.write_text(json.dumps({
            "schema_version": 1, "record_id": "capability:probe-102", "entity_type": "capability",
            "title": "probe", "spec_path": "x.md", "summary": "probe",
            "relations": [{"type_id": "describes", "target": {"kind": "document", "id": "doc:no-such.md"}}],
        }), encoding="utf-8")
        code, body, err = call(ctx.live, "records", "create", "--entity-type", "capability",
                               "--input-file", str(draft), "--preview")
    refused = code != 0 and ("relation.dangling_target" in codes(body) or "relation.dangling_target" in err)
    return (FIXED if refused else OPEN, f"records create --preview dangling target exit={code} refused={refused}")


def probe_bug_103(ctx: Ctx) -> tuple[str, str]:
    """Preview only: a fresh document of a type with allowed_statuses carries its first status."""
    code, body, _ = call(ctx.live, "docs", "new", "--doc-type", "idea",
                         "--title", "probe 103", "--path", "projects/todoc/ideas/probe-103.md")
    attributes = (((body or {}).get("data") or {}).get("result") or {}).get("attributes") or {}
    status = attributes.get("status")
    return (FIXED if code == 0 and status == "captured" else OPEN,
            f"docs new --doc-type idea preview exit={code} status={status!r}")


def probe_bug_104(ctx: Ctx) -> tuple[str, str]:
    """`show REV` after direct edits + sync must not answer with another version."""
    with tempfile.TemporaryDirectory(prefix="acc-hist-") as tmp:
        root = Path(tmp) / "kb"
        call_args(["init", "--root", str(root), "--apply"])
        call_args(["docs", "new", "--root", str(root), "--doc-type", "note", "--title", "Заметка",
                   "--dir", "notes", "--apply"])
        doc = root / "notes" / "zametka.md"
        revs = []
        for text in ("Версия 1.", "Версия 2."):
            body = doc.read_text(encoding="utf-8")
            doc.write_text(re.sub(r"<!-- ЗАПОЛНИ.*?-->|Версия \d\.", text, body), encoding="utf-8")
            call_args(["sync", "--root", str(root), "notes/zametka.md", "--apply"])
            _, log, _ = call_args(["log", "--root", str(root), "--path", "notes/zametka.md", "--limit", "1"])
            revs.append(log["data"]["result"]["items"][0]["rev"])
        code, body, _ = call_args(["show", revs[0], "--root", str(root), "--path", "notes/zametka.md"])
    content = (((body or {}).get("data") or {}).get("result") or {}).get("content") or ""
    wrong = code == 0 and "Версия 1." not in content
    honest = code != 0 and "history.revision_unknown" in codes(body)
    return (FIXED if honest or (code == 0 and not wrong) else OPEN,
            f"show <first sync rev> exit={code} wrong_version={wrong} codes={codes(body)}")


def probe_bug_105(ctx: Ctx) -> tuple[str, str]:
    """Preview only: in the projects layout `interop export --write` accepts projects/<slug>/exports/."""
    code, body, _ = call(ctx.live, "interop", "export", "--kind", "asl", "--id", "flow:order-placement",
                         "--write", "projects/shop-demo/exports/asl-order-placement.md")
    return (FIXED if code == 0 else OPEN,
            f"interop export --write projects/shop-demo/exports/… preview exit={code} codes={codes(body)}")


def probe_bug_106(ctx: Ctx) -> tuple[str, str]:
    """Preview only: `skills import` without --vault targets the vault `skills tree` reads."""
    with tempfile.TemporaryDirectory(prefix="acc-skill-") as tmp:
        skill = Path(tmp) / "probe-106"
        skill.mkdir()
        (skill / "SKILL.md").write_text("---\nname: probe-106\ndescription: Probe.\n---\n\n# probe\n",
                                        encoding="utf-8")
        code, body, _ = call(ctx.live, "skills", "import", "--src", str(skill), "--into", "docs/probe")
    imported = ((((body or {}).get("data") or {}).get("result") or {}).get("imported") or [{}])[0]
    path = str(imported.get("path", ""))
    return (FIXED if code == 0 and path.startswith("projects/core/harness/skills/") else OPEN,
            f"skills import preview exit={code} path={path!r}")


def probe_bug_112(ctx: Ctx) -> tuple[str, str]:
    """Every review-first preview should name its --if-hash token the same way (plan_hash).

    Absorbed the probe of bug-if-hash-token-differs-per-command (duplicate of bug-cas-token-differs-docs-status-tags-set, glued on the 2026-12-07 merge).
    """
    previews = {
        "tags set": ["tags", "set", "--id", "doc:projects/todoc/HOME.md", "--tags", "probe-107", "--mode", "add"],
        "stale --reanchor": ["stale", "--reanchor", "projects/todoc/plan/toggleable-rules-implementation.md"],
    }
    missing = []
    for name, args in previews.items():
        code, body, _ = call(ctx.live, *args)
        result = (((body or {}).get("data") or {}).get("result") or {})
        if code == 0 and "plan_hash" not in result:
            missing.append(name)
    return (OPEN if missing else FIXED, f"previews without plan_hash: {missing}")


def probe_bug_125(ctx: Ctx) -> tuple[str, str]:
    """One slug id in two folders is an ``identity.duplicate`` error, and a duplicate by substance is glued.

    Ids are file names (ADR adr-slug-identity): two branches that file the same slug meet as a git
    add/add conflict, or — in different folders — as this error. The second half of the report — the
    same defect filed twice under different slugs — needs ``docs dedupe`` to rank the pair first and
    ``docs merge-duplicate --apply --if-hash`` to set ``status: duplicate`` + ``duplicate_of`` and
    carry the steps (plan slug-ids-instead-of-numbers, задачи 14–15).
    """
    root = ctx.fresh("bug125")
    shutil.copytree(ctx.live / ".todoc" / "doc_types" / "bug_report", root / ".todoc" / "doc_types" / "bug_report")
    fm = ('---\nid: doc:{path}\ntitle: "Same slug"\ndoc_type: bug_report\nstatus: open\n---\n\n# Same slug\n')
    for path in ("bugs/bug-same-slug.md", "bugs/archive/bug-same-slug.md"):
        _md(root / path, fm.format(path=path))
    call(root, "sync", "--apply")
    code, body, _ = call(root, "validate", "--all")
    hits = [d for d in (body or {}).get("diagnostics", [])
            if d.get("code") == "identity.duplicate" and d.get("severity") == "error"]
    if len(hits) != 2:
        return OPEN, f"validate exit={code} identity.duplicate errors={len(hits)} (expected 2)"
    fixtures = REPO / "tests" / "fixtures" / "dedupe"
    for name in ("bug-cas-token-differs-docs-status-tags-set.md", "bug-if-hash-token-differs-per-command.md"):
        _md(root / "dup" / name, (fixtures / name).read_text(encoding="utf-8").replace("doc:projects/p/bugs/", "doc:dup/"))
    call(root, "sync", "--apply")
    keep, dup = "doc:dup/bug-cas-token-differs-docs-status-tags-set.md", "doc:dup/bug-if-hash-token-differs-per-command.md"
    _code, body, _ = call(root, "docs", "dedupe", "--within", "dup")
    items = (((body or {}).get("data") or {}).get("result") or {}).get("items") or []
    if not items or {items[0].get("a"), items[0].get("b")} != {keep, dup}:
        return OPEN, f"docs dedupe does not rank the duplicate pair first: {items[:1]}"
    _code, body, _ = call(root, "docs", "merge-duplicate", "--keep", keep, "--duplicate", dup)
    plan_hash = (((body or {}).get("data") or {}).get("result") or {}).get("plan_hash")
    code, body, _ = call(root, "docs", "merge-duplicate", "--keep", keep, "--duplicate", dup,
                         "--apply", "--if-hash", str(plan_hash))
    text = (root / "dup" / "bug-if-hash-token-differs-per-command.md").read_text(encoding="utf-8")
    glued = code == 0 and 'status: "duplicate"' in text and "duplicate_of: \"bug-cas-token-differs-docs-status-tags-set\"" in text
    return (FIXED if glued else OPEN,
            f"identity.duplicate errors=2; dedupe ranks the pair first; merge-duplicate --apply exit={code} glued={glued}")


def probe_bug_127(ctx: Ctx) -> tuple[str, str]:
    """``docs move`` of a document with a record twin ``records/documents/<stem>.json`` and a ``[[<stem>]]`` link."""
    root = ctx.fresh("bug127")
    _md(root / "a" / "x.md", '---\nid: doc:a/x.md\ntitle: "X"\n---\n\n# X\n')
    _md(root / "b" / "hub.md", '---\nid: doc:b/hub.md\ntitle: "Hub"\n---\n\n# Hub\n\n[[x]]\n')
    _md(root / "records" / "documents" / "x.json", json.dumps(
        {"schema_version": 1, "record_id": "document:x", "entity_type": "document", "title": "X", "source_path": "a/x.md"}))
    call(root, "sync", "--apply")
    code, body, _ = call(root, "docs", "move", "--from", "a/x.md", "--to", "b/x.md")
    return (FIXED if code == 0 and not codes(body) else OPEN, f"docs move preview exit={code} codes={codes(body)}")


def probe_bug_133(ctx: Ctx) -> tuple[str, str]:
    """A link after a code span broken across lines keeps its real line and a proven edit span."""
    from todoc.adapters.formats.markdown import editable_link_spans
    spans = editable_link_spans("a `x\ny` b\n[c](d.md)\n")
    line, start = (spans[0].link.line, spans[0].destination_start) if spans else (None, None)
    return (FIXED if line == 3 and start is not None else OPEN, f"link line={line} (real 3) destination_start={start}")


def probe_bug_135(ctx: Ctx) -> tuple[str, str]:
    """Blanks, skills and entry pages teach canonical options (``trace clear`` keeps --if-plan-hash, bug-cas-token-differs-docs-status-tags-set)."""
    deprecated = re.compile(r"--type [a-z_<\"]|--expected-hash|--if-plan-hash")
    roots = [ctx.live / ".todoc" / "doc_types", ctx.live / ".todoc" / "entity_types",
             ctx.live / "projects" / "core" / "harness", REPO / "src" / "todoc" / "data",
             REPO / "SKILL.md", REPO / "AGENTS.md", REPO / "README.md"]
    files = [f for r in roots for f in ([r] if r.is_file() else sorted(r.rglob("*.md")) + sorted(r.rglob("*.json")))]
    hits = [f"{f.name}:{n}" for f in files for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
            if deprecated.search(line) and "trace clear" not in line]
    return (FIXED if not hits else OPEN, f"deprecated spellings in teaching texts: {len(hits)} {hits[:3]}")


def probe_bug_136(ctx: Ctx) -> tuple[str, str]:
    """bench/run_benchmark.py selects a project in the projects/ layout."""
    text = (REPO / "bench" / "run_benchmark.py").read_text(encoding="utf-8")
    selects = "--project" in text or "TODOC_PROJECT" in text
    return (FIXED if selects else OPEN, f"project selection in run_benchmark.py: {selects}")


def probe_bug_134(ctx: Ctx) -> tuple[str, str]:
    """``gen_code_docs.code_literals`` sees wrapper/IfExp/loop/constant codes and records have hints."""
    import ast
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen_code_docs_probe", REPO / "tools" / "gen_code_docs.py")
    gen = importlib.util.module_from_spec(spec)
    sys.modules["gen_code_docs_probe"] = gen
    spec.loader.exec_module(gen)
    expected = {
        "agent_flow.quiz_options": "src/todoc/application/agent_flows.py",
        "agent_flow.skill_missing": "src/todoc/application/agent_flows.py",
        "json.duplicate_key": "src/todoc/adapters/formats/jsonfmt.py",
        "json.invalid_constant": "src/todoc/adapters/formats/jsonfmt.py",
        "json.too_deep": "src/todoc/adapters/formats/jsonfmt.py",
        "folder.config.bad_type": "src/todoc/application/folder_config.py",
        "markdown.created_invalid": "src/todoc/application/validator.py",
        "markdown.updated_invalid": "src/todoc/application/validator.py",
        "staleness.dependency_changed": "src/todoc/application/staleness.py",
        "staleness.dependency_missing": "src/todoc/application/staleness.py",
        "history.backend_unavailable": "src/todoc/application/history.py",
        "path.out_of_root": "src/todoc/application/policy.py",
        "path.scope_violation": "src/todoc/application/policy.py",
    }
    missing_literals = []
    for code, rel in expected.items():
        tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
        if code not in gen.code_literals(tree):
            missing_literals.append(code)
    records = {}
    for path in sorted((ctx.live / "projects" / "todoc" / "records" / "diagnostics").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        code = (data.get("facts") or {}).get("code")
        if code:
            records[code] = data
    missing_records = [code for code in expected
                       if code not in records or not records[code]["facts"].get("hint")
                       or not records[code].get("cause") or not records[code].get("fix")]
    ok = not missing_literals and not missing_records
    return (FIXED if ok else OPEN,
            f"codes={len(expected)} missing_literals={missing_literals} missing_records={missing_records}")


def probe_change_open_preview(ctx: Ctx) -> tuple[str, str]:
    """Preview ``change open`` offers a ready ``--apply`` action for the pending change_id."""
    root = ctx.fresh("open-preview")
    code, body, _ = call(root, "change", "open", "--title", "Черновик", "--artifact", "notes/x.md")
    data = result(body)
    actions = [a.get("argv") or [] for a in (body or {}).get("next_actions") or []]
    apply_action = next((argv for argv in actions if "--apply" in argv), None)
    if code != 0 or not data.get("pending_apply") or not apply_action:
        return OPEN, f"preview exit={code} pending={data.get('pending_apply')} actions={len(actions)}"
    code2, body2, _ = call(root, *apply_action[1:])
    ok = code2 == 0 and result(body2).get("applied") is True
    return (FIXED if ok else OPEN,
            f"preview pending=True apply_actions=1 apply exit={code2} applied={result(body2).get('applied')}")


def probe_revert_empty(ctx: Ctx) -> tuple[str, str]:
    """``change revert`` of an applied change without deltas is a clean no-op, not history.revision_unknown."""
    root = ctx.fresh("revert-empty")
    _md(root / "notes" / "a.md", '---\ntitle: "Д"\ndoc_type: note\n---\n\n# Д\n\n## Суть\n\nстарое\n')
    code, body, _ = call(root, "change", "open", "--title", "Пустое", "--artifact", "notes/a.md", "--apply")
    cid = result(body).get("change_id")
    if code != 0 or not cid:
        return ERROR, f"change open exit={code} codes={codes(body)}"
    code, body, _ = call(root, "change", "apply", cid, "--apply")
    if code != 0 or not result(body).get("applied"):
        return OPEN, f"change apply exit={code} codes={codes(body)}"
    code, body, _ = call(root, "change", "revert", cid)
    preview = result(body)
    if code != 0 or not preview.get("no_changes") or preview.get("files"):
        return OPEN, f"revert preview exit={code} codes={codes(body)} files={preview.get('files')}"
    code, body, _ = call(root, "change", "revert", cid, "--apply")
    data = result(body)
    ok = code == 0 and data.get("status") == "reverted" and not data.get("files") and not codes(body)
    return (FIXED if ok else OPEN,
            f"revert apply exit={code} status={data.get('status')} files={data.get('files')} codes={codes(body)}")


def probe_bug_113(ctx: Ctx) -> tuple[str, str]:
    """``change open`` + ``change archive`` leave a schema-valid dataset (own types, full metadata)."""
    root = ctx.base / "bug113"
    code, body, err = call(root, "init", "--document-metadata", "--apply")
    if code != 0:
        return (ERROR, f"init failed: {code} {codes(body)} {err[:200]}")
    code, body, _ = call(root, "change", "open", "--title", "Аудит CLI", "--apply")
    cid = result(body).get("change_id")
    if not cid:
        return (ERROR, f"change open failed: exit={code} codes={codes(body)}")
    folder = root / "changes" / cid.split(":", 1)[-1]
    types = sorted(line.split(":", 1)[1].strip() for name in ("proposal.md", "tasks.md")
                   for line in (folder / name).read_text(encoding="utf-8").splitlines()
                   if line.startswith("doc_type:"))
    call(root, "change", "archive", cid, "--apply")
    call(root, "sync", "--apply")
    code, body, _ = call(root, "validate", "--all")
    bad = [d.get("code") for d in (body or {}).get("diagnostics", [])]
    ok = types == ["change_proposal", "change_tasks"] and not bad
    return (FIXED if ok else OPEN, f"doc_types={types} validate exit={code} diagnostics={bad[:4]}")


def _md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def probe_bug_093(ctx: Ctx) -> tuple[str, str]:
    """``docs move`` must not rewrite the repository provenance ``source:`` of a copy."""
    root = ctx.fresh("bug093")
    _md(root / "a" / "x.md", '---\nid: doc:x\ntitle: "X"\nsource: a/x.md\ncopied: true\n---\n\n# X\n')
    _md(root / "b" / "y.md", '---\nid: doc:y\ntitle: "Y"\n---\n\n# Y\n')
    call(root, "sync", "--apply")
    code, body, _ = call(root, "docs", "move", "--from", "a/x.md", "--to", "b/x.md")
    plan = result(body).get("plan_hash")
    if code != 0 or not plan:
        return OPEN, f"move preview exit={code} codes={codes(body)}"
    code, body, _ = call(root, "docs", "move", "--from", "a/x.md", "--to", "b/x.md", "--apply", "--if-hash", plan)
    moved = root / "b" / "x.md"
    line = next((ln for ln in moved.read_text(encoding="utf-8").splitlines() if ln.startswith("source:")), "") \
        if moved.is_file() else ""
    ok = code == 0 and line.strip() == "source: a/x.md"
    return (FIXED if ok else OPEN, f"move apply exit={code}; after move {line!r}")


def probe_bug_094(ctx: Ctx) -> tuple[str, str]:
    """A cross-project move preview must refuse what its apply would refuse (write window)."""
    root = ctx.fresh("bug094")
    _md(root / "projects" / "p" / "notes" / "a.md", '---\nid: doc:a\ntitle: "A"\n---\n\n# A\n')
    _md(root / "projects" / "core" / "notes" / "c.md", '---\nid: doc:c\ntitle: "C"\n---\n\n# C\n')
    args = ("docs", "move", "--project", "core", "--from", "projects/p/notes/a.md", "--to", "projects/core/notes/a.md")
    code, body, _ = call(root, *args)
    plan = result(body).get("plan_hash")
    if code != 0 or not plan:
        return FIXED, f"preview exit={code} codes={codes(body)} (refused before apply)"
    code2, body2, _ = call(root, *args, "--apply", "--if-hash", plan)
    if code2 == 0:
        return NOT_APPLICABLE, "apply succeeded: nothing to refuse"
    return OPEN, f"preview exit=0 plan_hash, apply exit={code2} codes={codes(body2)}"


def probe_bug_095(ctx: Ctx) -> tuple[str, str]:
    """``docs move`` must accept indexed dot-directories such as ``.research/``."""
    root = ctx.fresh("bug095")
    _md(root / ".research" / "r.md", '---\nid: doc:r\ntitle: "R"\n---\n\n# R\n')
    (root / ".archive").mkdir()
    call(root, "sync", "--apply")
    code, body, _ = call(root, "docs", "move", "--from", ".research/r.md", "--to", ".archive/r.md")
    return (OPEN if "move.path_invalid" in codes(body) else FIXED, f"move preview exit={code} codes={codes(body)}")


def probe_bug_096(ctx: Ctx) -> tuple[str, str]:
    """A batch / folder move must exist (one rebuild for many files)."""
    from todoc import cli as cli_mod

    move = cli_mod.cli.commands["docs"].commands["move"]
    batch = [p.name for p in move.params if getattr(p, "multiple", False) and p.name in {"from_path", "source", "src"}]
    batch += [p.name for p in move.params if p.name in {"plan_file", "map_file", "batch", "from_dir", "folder"}]
    return (FIXED if batch else OPEN, f"docs move batch options={batch}")


def probe_bug_097(ctx: Ctx) -> tuple[str, str]:
    """Every command accepts the project window flags (owner 2026-12-10: «во все команды»).

    Dataset-wide commands keep their scope but narrow the output to the project's paths; the probe
    checks the Click tree, then the live behaviour of the commands from the original report.
    """
    import click

    from todoc.cli import cli

    missing: list[str] = []

    def walk(cmd: click.Command, path: list[str]) -> None:
        if isinstance(cmd, click.Group):
            for name, sub in sorted(cmd.commands.items()):
                walk(sub, [*path, name])
        elif "--project" not in {opt for param in cmd.params for opt in getattr(param, "opts", [])}:
            missing.append(" ".join(path))

    walk(cli, [])
    rejected = []
    for args in (["tags", "list"], ["plan", "portfolio"], ["status"], ["docs", "links"],
                 ["docs", "flow", "walk", "--id", "agent_flow:dev-lifecycle"]):
        code, body, _ = call_args([*args, "--root", str(ctx.live), "--project", LIVE_PROJECT])
        if code == 2 or "usage.error" in codes(body):
            rejected.append(" ".join(a for a in args if not a.startswith(("--", "agent_flow:"))))
    return (OPEN if missing or rejected else FIXED,
            f"commands without --project: {len(missing)} ({', '.join(missing[:8])}…); live rejected: {rejected}")


def probe_context_for_shared_path(ctx: Ctx) -> tuple[str, str]:
    """A taken ``context --for`` target is refused with a specific hint and a working alternative.

    Owner 2026-12-10: the path rule stays (two ``spec.md`` share ``contexts/spec-task.md``); the
    refusal must stop being the generic usage fallback and offer another ``--purpose``.
    """
    from todoc.output.guidance import _catalog

    root = ctx.fresh("context-shared-path")
    shutil.copytree(ctx.live / ".todoc" / "doc_types" / "task_context", root / ".todoc" / "doc_types" / "task_context")
    for name in ("a", "b"):
        _md(root / "notes" / name / "spec.md", f"# Спека {name}\n\n## Требования\n\nТекст {name}.\n")
    call(root, "sync", "--apply")
    _code, body, _ = call(root, "context", "--for", "notes/a/spec.md", "--write")
    plan_hash = (((body or {}).get("data") or {}).get("result") or {}).get("plan_hash")
    code, body, _ = call(root, "context", "--for", "notes/a/spec.md", "--write", "--apply", "--if-hash", str(plan_hash))
    if code != 0:
        return STALE, f"first write failed: exit={code} {codes(body)}"
    code, body, _ = call(root, "context", "--for", "notes/b/spec.md", "--write")
    if code == 0:
        return FIXED, "second spec.md got its own target"
    hint = (((body or {}).get("guidance") or {}).get("items") or [{}])[0].get("hint")
    purposes = [a.get("argv") for a in (body or {}).get("next_actions") or [] if "--purpose" in (a.get("argv") or [])]
    ok = codes(body) == ["docs.target_exists"] and hint not in (None, _catalog()["usage.error"]) and bool(purposes)
    return (FIXED if ok else OPEN, f"exit={code} codes={codes(body)} hint={str(hint)[:60]!r} purpose_actions={len(purposes)}")


def probe_bug_080(ctx: Ctx) -> tuple[str, str]:
    from todoc.output.guidance import _catalog

    emitted: set[str] = set()
    for py in (REPO / "src" / "todoc").rglob("*.py"):
        emitted |= set(re.findall(r'"((?:skills|attach)\.[a-z_]+)"', py.read_text(encoding="utf-8")))
    catalog = _catalog()
    missing = sorted(code for code in emitted if code not in catalog)
    code, body, _ = call(ctx.live, "skills", "read", "--path", "no-such-skill-probe")
    items = ((body or {}).get("guidance") or {}).get("items") or [{}]
    live_ok = (code != 0 and codes(body) == ["skills.not_found"]
               and items[0].get("hint") != catalog["usage.error"]
               and items[0].get("docs") == ["doc:state-skills-vault"])
    ok = bool(emitted) and not missing and live_ok
    return (FIXED if ok else OPEN,
            f"codes={len(emitted)} missing={missing} skills read exit={code} live_hint_ok={live_ok}")


def probe_bug_081(ctx: Ctx) -> tuple[str, str]:
    import inspect

    import todoc.application.skills as skills_mod
    from todoc import cli as cli_mod

    forbidden = ("scan_skills", "shutil", "hashlib", "rglob", "file_hash", "atomic_write",
                 "selection_key", "read_verified_text")
    fat = {name: [t for t in forbidden if t in inspect.getsource(getattr(cli_mod, name).callback)]
           for name in ("skills_tree", "skills_read", "skills_attach", "skills_import")}
    fat = {name: tokens for name, tokens in fat.items() if tokens}
    usecases = ("build_skills_tree", "render_tree_text", "read_skill", "plan_attach", "apply_attach",
                "plan_import", "apply_import", "vault_diagnostics")
    missing = [name for name in usecases if not callable(getattr(skills_mod, name, None))]
    code, body, _ = call(ctx.live, "skills", "tree", "--limit", "1")
    ok = not fat and not missing and code == 0 and bool(result(body).get("counts", {}).get("skills"))
    return (FIXED if ok else OPEN, f"fat_handlers={fat} missing_usecases={missing} skills tree exit={code}")


# --- audit process-skills-limits (2026-12-12): software-process records ------


def _graph_refusal(entity_type: str) -> str | None:
    """Code of the ``create_record_plan`` refusal for a broken decision tree, ``None`` when accepted."""
    from todoc.application.write import create_record_plan
    from todoc.errors import ValidationError

    nodes = [{"id": "q", "type": "question", "prompt": "?", "props": {"default_branch": "zz"}},
             {"id": "end", "type": "terminal", "prompt": "конец"}]
    record = {"record_id": f"{entity_type}:g", "entity_type": entity_type,
              "tree": {"nodes": nodes, "edges": [{"from": "q", "to": "end"}, {"from": "q", "to": "ghost"}]}}
    try:
        create_record_plan({"dataset_id": "ds"}, {entity_type: {}}, record, set(), set())
    except ValidationError as exc:
        return exc.code
    return None


def probe_record_id_prefix_hint(ctx: Ctx) -> tuple[str, str]:
    """Inside a project the id gets the project prefix; a link to the bare id must name the prefixed one."""
    from todoc.application.write import create_record_plan
    from todoc.errors import ValidationError

    record = {"record_id": "rule:a-v1", "entity_type": "rule",
              "relations": [{"type_id": "belongs_to", "target": {"id": "flow:refund"}}]}
    try:
        create_record_plan({"dataset_id": "ds"}, {"rule": {}}, record, {"flow:shop-refund"}, set(),
                           project="shop", relation_types={"belongs_to"})
        message = ""
    except ValidationError as exc:
        message = exc.message
    hint = "did you mean flow:shop-refund?" in message
    draft = ctx.base / "prefix-probe-rule.json"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text(json.dumps({
        "schema_version": 1, "record_id": "rule:probe-prefix-v1", "entity_type": "rule", "title": "Проба префикса",
        "statement": "Проба SHALL получить префикс проекта в id.", "status": "active",
        "examples": [{"given": "проект shop-demo", "then": "id с префиксом"}],
        "origin": {"task": None, "project": "shop-demo", "external_id": None}}),
                     encoding="utf-8")
    code, body, _ = call_args(["records", "create", "--entity-type", "rule", "--input-file", str(draft),
                               "--root", str(ctx.live), "--project", "shop-demo"])
    preview_id = result(body).get("record_id")
    ok = hint and preview_id == "rule:shop-demo-probe-prefix-v1"
    return (FIXED if ok else OPEN, f"prefix_hint={hint} preview exit={code} record_id={preview_id}")


def probe_flow_render_treeless(ctx: Ctx) -> tuple[str, str]:
    """``flows render`` of a flow without ``tree``/rules keeps every required ``flow_doc`` section."""
    from todoc.application.flow_view import build_flow_view

    record = {"schema_version": 1, "record_id": "flow:bare", "entity_type": "flow", "title": "Без дерева",
              "actor": "Покупатель", "states": ["a", "b"], "outcomes": ["ok"]}
    markdown = build_flow_view(record, rules=[], terms=[])["markdown"]
    missing = [h for h in ("## Жизненный цикл", "## Таблица решений", "## Диаграмма исходов", "## Lineage")
               if h not in markdown]
    return (OPEN if missing else FIXED, f"missing_sections={missing}")


def probe_agent_flow_create_graph(ctx: Ctx) -> tuple[str, str]:
    """``records create agent_flow`` refuses a broken graph in the preview, not only in ``validate``."""
    code = _graph_refusal("agent_flow")
    ok = bool(code) and code.startswith("agent_flow.")
    return (FIXED if ok else OPEN, f"agent_flow preview refusal={code}")


def probe_flow_tree_checked(ctx: Ctx) -> tuple[str, str]:
    """A business ``flow`` declares ``tree`` in its schema and its graph is checked like ``agent_flow``."""
    schema = json.loads((ctx.live / ".todoc" / "entity_types" / "flow" / "schema.json").read_text(encoding="utf-8"))
    declared = "tree" in (schema.get("properties") or {})
    code = _graph_refusal("flow")
    ok = declared and bool(code) and code.startswith("agent_flow.")
    return (FIXED if ok else OPEN, f"schema_tree={declared} flow preview refusal={code}")


def probe_doc_skills_in_vault(ctx: Ctx) -> tuple[str, str]:
    """The software-documentation skills are in the main vault: ``skills read`` finds them by path."""
    legacy = sorted(p.parent.name for p in (ctx.live / "projects" / "core" / "harness" / "skill").glob("*/SKILL.md"))
    found = []
    for name in ("doc-flow-capture", "doc-rule-capture", "doc-spec-write", "doc-release-notes", "doc-task-report"):
        code, _body, _ = call(ctx.live, "skills", "read", "--path", f"docs/software/{name}/SKILL.md")
        if code == 0:
            found.append(name)
    ok = not legacy and len(found) == 5
    return (FIXED if ok else OPEN, f"left_in_legacy_skill={legacy} readable_in_vault={len(found)}/5")


def probe_agents_md_bug_rule(ctx: Ctx) -> tuple[str, str]:
    """The bug rule teaches slug ids and records the owner's «bug reports first» rule."""
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    contract = (REPO / "demo" / "projects" / "todoc" / "references" / "agent-contract.md").read_text(encoding="utf-8")
    numbers = [name for name, text in (("AGENTS.md", agents), ("agent-contract.md", contract))
               if "BUG-NNN" in text or "Номер NNN" in text]
    bugs_first = "сначала баг-репорт" in agents.lower() and "сначала баг-репорт" in contract.lower()
    ok = not numbers and bugs_first
    return (FIXED if ok else OPEN, f"numbered_rule_in={numbers} bugs_first_rule={bugs_first}")


# --- audit process-registry (2026-12-12): processes of every kind ------------


def probe_process_docs_argv(ctx: Ctx) -> tuple[str, str]:
    """Type prompts and state docs teach only real commands and options."""
    bad: dict[str, int] = {}
    prompts = sorted((ctx.live / ".todoc").glob("*/*/prompts/*.md"))
    for path in prompts:
        text = path.read_text(encoding="utf-8")
        for needle in ("relations graph --id", "change show --root KB --id"):
            if needle in text:
                bad[needle] = bad.get(needle, 0) + 1
    generator = (REPO / "src" / "todoc" / "typing_system" / "prompts.py").read_text(encoding="utf-8")
    if "relations graph --id" in generator:
        bad["prompts.py generator"] = 1
    if "todoc skills install" in (STATE / "17-skills-and-vault.md").read_text(encoding="utf-8"):
        bad["skills install"] = 1
    return (OPEN if bad else FIXED, f"non-existent argv: {bad} (prompts scanned: {len(prompts)})")


def probe_guidance_for_emitted_codes(ctx: Ctx) -> tuple[str, str]:
    """Every code the engine emits has its own guidance hint (P15), not the generic usage.error text."""
    from todoc.output.guidance import _catalog

    catalog = _catalog()
    emitted: set[str] = set()
    for path in (ctx.live / "projects" / "todoc" / "records" / "diagnostics").glob("*.json"):
        facts = json.loads(path.read_text(encoding="utf-8")).get("facts") or {}
        if facts.get("emitted_in"):
            emitted.add(facts["code"])
    missing = sorted(code for code in emitted if code not in catalog)
    return (OPEN if missing else FIXED, f"emitted={len(emitted)} without_hint={len(missing)} e.g. {missing[:4]}")


def probe_flows_bug_report_step(ctx: Ctx) -> tuple[str, str]:
    """Execution flows route a defect found on the way to a bug report before the fix (rule 3, owner rule)."""
    names = ("task-exec", "team-task", "dev-lifecycle")
    without = []
    for name in names:
        record = json.loads((ctx.live / "projects" / "todoc" / "records" / "agent_flows" / f"{name}.json")
                            .read_text(encoding="utf-8"))
        text = json.dumps(record, ensure_ascii=False).lower()
        if "bug_report" not in text and "баг-репорт" not in text:
            without.append(name)
    return (OPEN if without else FIXED, f"flows without a bug-report step: {without}")


def probe_step_skills_budget(ctx: Ctx) -> tuple[str, str]:
    """A flow step gets its whole skill: own step skills fit the read budget, the runner asks for more."""
    skills: set[str] = set()
    for path in ctx.live.rglob("*.json"):
        if "/.todoc/" in str(path) or '"agent_flow"' not in path.read_text(encoding="utf-8", errors="ignore"):
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("entity_type") != "agent_flow":
            continue
        skills |= {(n.get("props") or {}).get("skill") for n in record["tree"]["nodes"]} - {None}
    truncated = []
    for name in sorted(skills):
        if "/bmad/" in name or "/superpowers/" in name:
            continue
        code, body, _ = call(ctx.live, "skills", "read", "--path", f"{name}/SKILL.md")
        if code == 0 and result(body).get("truncated"):
            truncated.append(name)
    runner = (ctx.live / "projects" / "core" / "harness" / "skills" / "process" / "flow-runner" / "SKILL.md")
    budget_rule = "--budget" in runner.read_text(encoding="utf-8")
    ok = not truncated and budget_rule
    return (FIXED if ok else OPEN, f"own step skills truncated: {truncated}; runner names --budget: {budget_rule}")


def probe_recurrence_gated(ctx: Ctx) -> tuple[str, str]:
    """A recurrence (closed report, open probe) stops --gate instead of a warning nobody acts on."""
    import inspect

    gated = "recurrence" in inspect.getsource(run_gate)
    blame = inspect.getsource(probe_blame_silent_empty)
    blame_local = "ctx.fresh" in blame or "fresh(" in blame
    ok = gated and blame_local
    return (FIXED if ok else OPEN, f"gate checks recurrence: {gated}; blame probe on a fresh dataset: {blame_local}")


def probe_reports_without_probe(ctx: Ctx) -> tuple[str, str]:
    """The bug rule and the gate agree: every non-terminal report has a registry entry, the gate is green on that."""
    report = inventory(ctx.live)
    registry = {probe.doc_id for probe in probe_registry()}
    uncovered = sorted(path for path, status in report.items()
                       if status not in TERMINAL_REPORT_STATUSES and path not in registry)
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    every = "каждый репорт" in agents.lower() and "probe_registry" in agents
    ok = not uncovered and every
    return (FIXED if ok else OPEN, f"reports without probe: {len(uncovered)}; rule 3 asks a probe for every report: {every}")


def probe_shop_demo_view_generated(ctx: Ctx) -> tuple[str, str]:
    """The business showcase is produced by `docs flow render --write`, not written by hand."""
    view = (ctx.live / "projects" / "shop-demo" / "flows" / "order-placement.md").read_text(encoding="utf-8")
    head = view.split("\n---\n", 1)[0]
    derived = "derived_from" in head
    stale_note = "в перспективе" in view
    ok = derived and not stale_note
    return (FIXED if ok else OPEN, f"derived_from={derived} stale 'в перспективе' note={stale_note}")


def probe_order_placement_retry(ctx: Ctx) -> tuple[str, str]:
    """The payment retry loop has an exit (attempt limit → terminal outcome) and a rejected state exists."""
    record = json.loads((ctx.live / "projects" / "shop-demo" / "records" / "flows" / "order-placement.json")
                        .read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in record["tree"]["nodes"]}
    edges = record["tree"]["edges"]
    retry = [n for n in nodes.values() if (n.get("props") or {}).get("error_code") == "PAYMENT_RETRY"]
    exits = [e for e in edges if retry and e["from"] == retry[0]["id"] and nodes.get(e["to"], {}).get("type") == "terminal"]
    rejected = any(s in record.get("states", []) for s in ("rejected", "cancelled", "failed"))
    ok = bool(exits) and rejected
    return (FIXED if ok else OPEN, f"retry exits to a terminal: {bool(exits)}; rejected state: {rejected}; states={record.get('states')}")


def manual(evidence: str) -> Callable[[Ctx], tuple[str, str]]:
    return lambda ctx: (MANUAL, evidence)


def windows_only(evidence: str) -> Callable[[Ctx], tuple[str, str]]:
    return lambda ctx: (NOT_APPLICABLE, evidence)


def probe_registry() -> list[Probe]:
    return [
        Probe("bug-derived-from-drift-reanchoring", "projects/todoc/bugs/archive/bug-derived-from-drift-reanchoring.md", "any", probe_bug_011),
        Probe("bug-id-resolve-output-contracts", "projects/todoc/bugs/archive/bug-id-resolve-output-contracts.md", "any", probe_bug_013),
        Probe("bug-edit-preview-no-line-numbers", "projects/todoc/bugs/archive/bug-edit-preview-no-line-numbers.md", "any", probe_bug_014),
        Probe("bug-yaml-lite-quote-escape", "projects/todoc/bugs/archive/bug-yaml-lite-quote-escape.md", "any", probe_bug_015),
        Probe("bug-query-filters-undocumented", "projects/todoc/bugs/archive/bug-query-filters-undocumented.md", "any", probe_bug_016),
        Probe("bug-docs-tree-silent-truncation", "projects/todoc/bugs/archive/bug-docs-tree-silent-truncation.md", "any", probe_bug_017),
        Probe("bug-docs-read-full-ignores-budget", "projects/todoc/bugs/archive/bug-docs-read-full-ignores-budget.md", "any", probe_bug_018),
        Probe("bug-docs-search-empty-query", "projects/todoc/bugs/archive/bug-docs-search-empty-query.md", "any", probe_bug_019),
        Probe("bug-records-list-wrong-namespace", "projects/todoc/bugs/archive/bug-records-list-wrong-namespace.md", "any", probe_bug_020),
        Probe("bug-usage-errors-without-guidance", "projects/todoc/bugs/archive/bug-usage-errors-without-guidance.md", "any", probe_bug_021),
        Probe("bug-cli-not-reachable-from-harness", "projects/todoc/bugs/archive/bug-cli-not-reachable-from-harness.md", "any", probe_bug_023),
        Probe("bug-skills-noise-no-todocignore", "projects/todoc/bugs/archive/bug-skills-noise-no-todocignore.md", "any", probe_bug_024),
        Probe("bug-idea-plan-deferral-unlinked", "projects/todoc/bugs/archive/bug-idea-plan-deferral-unlinked.md", "any", probe_bug_025),
        Probe("bug-doctor-environment-checks-hardcoded-pass", "projects/todoc/bugs/archive/bug-doctor-environment-checks-hardcoded-pass.md", "any", probe_bug_026),
        Probe("bug-skills-tree-crash-on-root-skill-md", "projects/todoc/bugs/archive/bug-skills-tree-crash-on-root-skill-md.md", "any", probe_bug_027),
        Probe("bug-no-runtime-contract-for-windows-wsl-harness", "projects/todoc/bugs/archive/bug-no-runtime-contract-for-windows-wsl-harness.md", "any", probe_bug_028),
        Probe("bug-two-skill-stores-no-unified-listing", "projects/todoc/bugs/archive/bug-two-skill-stores-no-unified-listing.md", "any", probe_bug_029),
        Probe("bug-unicode-encode-error-windows-stdout", "projects/todoc/bugs/archive/bug-unicode-encode-error-windows-stdout.md", "windows", windows_only("Windows-only: needs a Windows run")),
        Probe("bug-windows-path-separator-test-failure", "projects/todoc/bugs/archive/bug-windows-path-separator-test-failure.md", "windows", windows_only("Windows-only: needs a Windows run")),
        Probe("bug-cli-returns-windows-paths-with-backslash", "projects/todoc/bugs/bug-cli-returns-windows-paths-with-backslash.md", "windows", windows_only("Windows-only: needs a Windows run")),
        Probe("bug-history-revert-line-endings-windows", "projects/todoc/bugs/archive/bug-history-revert-line-endings-windows.md", "windows", windows_only("Windows-only: needs a Windows run")),
        Probe("bug-change-apply-target-outside-root", "projects/todoc/bugs/archive/bug-change-apply-target-outside-root.md", "any", probe_bug_034_change),
        Probe("bug-history-tests-windows-chmod-line-endings", "projects/todoc/bugs/bug-history-tests-windows-chmod-line-endings.md", "windows", windows_only("Windows-only: needs a Windows run")),
        Probe("bug-history-path-outside-root", "projects/todoc/bugs/archive/bug-history-path-outside-root.md", "any", probe_bug_035_history),
        Probe("bug-skills-tree-crash-root-skill-md", "projects/todoc/bugs/archive/bug-skills-tree-crash-root-skill-md.md", "any", probe_bug_035_skills),
        Probe("bug-skills-import-outside-root", "projects/todoc/bugs/archive/bug-skills-import-outside-root.md", "any", probe_bug_036),
        Probe("bug-global-output-ignored", "projects/todoc/bugs/archive/bug-global-output-ignored.md", "any", probe_bug_037),
        Probe("bug-records-read-unknown-view", "projects/todoc/bugs/archive/bug-records-read-unknown-view.md", "any", probe_bug_038),
        Probe("bug-records-aggregate-hidden-default", "projects/todoc/bugs/archive/bug-records-aggregate-hidden-default.md", "any", probe_bug_039),
        Probe("bug-skills-read-invalid-range", "projects/todoc/bugs/archive/bug-skills-read-invalid-range.md", "any", probe_bug_040),
        Probe("bug-records-list-post-limit-filters", "projects/todoc/bugs/archive/bug-records-list-post-limit-filters.md", "any", probe_bug_041),
        Probe("bug-records-query-invalid-spec", "projects/todoc/bugs/archive/bug-records-query-invalid-spec.md", "any", probe_bug_042),
        Probe("bug-docs-read-line-range-out-of-bounds", "projects/todoc/bugs/archive/bug-docs-read-line-range-out-of-bounds.md", "any", probe_bug_043),
        Probe("bug-status-next-actions-contract", "projects/todoc/bugs/archive/bug-status-next-actions-contract.md", "any", probe_bug_044),
        Probe("bug-docs-search-budget-not-honest", "projects/todoc/bugs/archive/bug-docs-search-budget-not-honest.md", "any", probe_bug_045),
        Probe("bug-fix-applies-wrong-occurrence", "projects/todoc/bugs/archive/bug-fix-applies-wrong-occurrence.md", "any", probe_bug_046),
        Probe("bug-malformed-relation-target", "projects/todoc/bugs/archive/bug-malformed-relation-target.md", "any", probe_bug_047),
        Probe("bug-invalid-utf8-search-crash", "projects/todoc/bugs/archive/bug-invalid-utf8-search-crash.md", "any", probe_bug_048),
        Probe("bug-edit-preview-invalid-ops", "projects/todoc/bugs/archive/bug-edit-preview-invalid-ops.md", "any", probe_bug_049),
        Probe("bug-zero-limit-search-cursor", "projects/todoc/bugs/archive/bug-zero-limit-search-cursor.md", "any", probe_bug_050),
        Probe("bug-create-only-concurrent-overwrite", "projects/todoc/bugs/archive/bug-create-only-concurrent-overwrite.md", "any", probe_bug_051),
        Probe("bug-index-publish-loses-snapshot", "projects/todoc/bugs/archive/bug-index-publish-loses-snapshot.md", "any", probe_bug_052),
        Probe("bug-contract-tests-missing-nested-leaves", "projects/todoc/bugs/archive/bug-contract-tests-missing-nested-leaves.md", "any", probe_bug_053),
        Probe("bug-current-docs-search-csv-drift", "projects/todoc/bugs/archive/bug-current-docs-search-csv-drift.md", "any", probe_bug_054),
        Probe("bug-unknown-search-filter-silent-empty", "projects/todoc/bugs/archive/bug-unknown-search-filter-silent-empty.md", "any", probe_bug_055),
        Probe("bug-no-tag-listing-or-record-filter", "projects/todoc/bugs/archive/bug-no-tag-listing-or-record-filter.md", "any", probe_bug_056),
        Probe("bug-open-bugs-list-not-discoverable", "projects/todoc/bugs/archive/bug-open-bugs-list-not-discoverable.md", "any", probe_bug_057),
        Probe("bug-routing-docs-gap", "projects/todoc/bugs/archive/bug-routing-docs-gap.md", "any", probe_bug_058),
        Probe("bug-refresh-demo-state-broken", "projects/todoc/bugs/bug-refresh-demo-state-broken.md", "any", probe_bug_059),
        Probe("bug-status-filter-pipe-rejected", "projects/todoc/bugs/archive/bug-status-filter-pipe-rejected.md", "any", probe_bug_060),
        Probe("bug-docs-read-headings-bypass-budget", "projects/todoc/bugs/archive/bug-docs-read-headings-bypass-budget.md", "any", probe_bug_068),
        Probe("bug-no-plans-ideas-implementation-overview", "projects/todoc/bugs/archive/bug-no-plans-ideas-implementation-overview.md", "any", probe_bug_069),
        Probe("bug-duplicate-front-matter-key-silent", "projects/todoc/bugs/archive/bug-duplicate-front-matter-key-silent.md", "any", probe_bug_084),
        Probe("bug-template-front-matter-duplicated", "projects/todoc/bugs/archive/bug-template-front-matter-duplicated.md", "any", probe_bug_085),
        Probe("bug-migrate-flat-term-schema-glossary-path", "projects/todoc/bugs/archive/bug-migrate-flat-term-schema-glossary-path.md", "any", probe_bug_086),
        Probe("bug-project-init-flat-layout-hides-corpus", "projects/todoc/bugs/archive/bug-project-init-flat-layout-hides-corpus.md", "any", probe_bug_087),
        Probe("bug-sync-preview-default-agents-md", "projects/todoc/bugs/archive/bug-sync-preview-default-agents-md.md", "any", probe_bug_088),
        Probe("bug-template-h1-placeholder", "projects/todoc/bugs/archive/bug-template-h1-placeholder.md", "any", probe_bug_089),
        Probe("bug-skills-tree-project-layers-depth", "projects/todoc/bugs/archive/bug-skills-tree-project-layers-depth.md", "any", probe_bug_090),
        Probe("bug-pytest-addopts-q-hides-summary", "projects/todoc/bugs/archive/bug-pytest-addopts-q-hides-summary.md", "any", probe_bug_091),
        Probe("bug-demo-skill-copy-drift", "projects/todoc/bugs/archive/bug-demo-skill-copy-drift.md", "any", probe_bug_092),
        Probe("bug-record-mirrors-in-projects-counted-as-documents", "projects/todoc/bugs/archive/bug-record-mirrors-in-projects-counted-as-documents.md", "any",
              probe_bug_099),
        Probe("bug-next-actions-drop-project-scope", "projects/todoc/bugs/archive/bug-next-actions-drop-project-scope.md", "any", probe_bug_100),
        Probe("bug-docs-tree-depth-counts-from-dataset-root", "projects/todoc/bugs/archive/bug-docs-tree-depth-counts-from-dataset-root.md", "any",
              probe_bug_101),
        Probe("bug-move-rewrites-source-provenance", "projects/todoc/bugs/bug-move-rewrites-source-provenance.md", "any", probe_bug_093),
        Probe("bug-move-preview-ignores-write-scope", "projects/todoc/bugs/bug-move-preview-ignores-write-scope.md", "any", probe_bug_094),
        Probe("bug-move-rejects-dot-directories", "projects/todoc/bugs/bug-move-rejects-dot-directories.md", "any", probe_bug_095),
        Probe("bug-docs-move-slow-no-batch", "projects/todoc/bugs/bug-docs-move-slow-no-batch.md", "any", probe_bug_096),
        Probe("bug-scope-flags-inconsistent", "projects/todoc/bugs/bug-scope-flags-inconsistent.md", "any", probe_bug_097),
        Probe("bug-docs-new-integer-attribute-rejected", "projects/todoc/bugs/archive/bug-docs-new-integer-attribute-rejected.md", "any", probe_bug_098),
        Probe("bug-records-create-skips-relation-targets", "projects/todoc/bugs/archive/bug-records-create-skips-relation-targets.md", "any",
              probe_bug_102),
        Probe("bug-docs-new-omits-initial-status", "projects/todoc/bugs/archive/bug-docs-new-omits-initial-status.md", "any",
              probe_bug_103),
        Probe("bug-show-diff-wrong-version-for-sync-revisions", "projects/todoc/bugs/archive/bug-show-diff-wrong-version-for-sync-revisions.md", "any",
              probe_bug_104),
        Probe("bug-interop-export-write-ignores-project-exports", "projects/todoc/bugs/archive/bug-interop-export-write-ignores-project-exports.md", "any",
              probe_bug_105),
        Probe("bug-skills-import-default-vault-ignores-projects", "projects/todoc/bugs/archive/bug-skills-import-default-vault-ignores-projects.md", "any",
              probe_bug_106),
        Probe("bug-if-hash-token-differs-per-command", "projects/todoc/bugs/archive/bug-if-hash-token-differs-per-command.md", "any",
              lambda ctx: (DUPLICATE, "duplicate of bugs/bug-cas-token-differs-docs-status-tags-set.md")),
        Probe("bug-cas-token-differs-docs-status-tags-set", "projects/todoc/bugs/bug-cas-token-differs-docs-status-tags-set.md", "any",
              probe_bug_112),
        Probe("bug-incomplete-command-call-returns-descriptor", "projects/todoc/bugs/bug-incomplete-command-call-returns-descriptor.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-086); no automated probe yet")),
        Probe("bug-blame-silent-empty-for-missing-path", "projects/todoc/bugs/archive/bug-blame-silent-empty-for-missing-path.md", "any",
              probe_blame_silent_empty),
        Probe("bug-change-open-preview-id-unresolvable", "projects/todoc/bugs/archive/bug-change-open-preview-id-unresolvable.md", "any",
              probe_change_open_preview),
        Probe("bug-docs-read-section-inline-code-headings", "projects/todoc/bugs/bug-docs-read-section-inline-code-headings.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-089); no automated probe yet")),
        Probe("bug-change-open-archive-schema-violating-files", "projects/todoc/bugs/archive/bug-change-open-archive-schema-violating-files.md", "any",
              probe_bug_113),
        Probe("bug-change-revert-empty-change-revision-unknown", "projects/todoc/bugs/archive/bug-change-revert-empty-change-revision-unknown.md", "any",
              probe_revert_empty),
        Probe("bug-sync-outside-git-empty-before-revert-impossible", "projects/todoc/bugs/bug-sync-outside-git-empty-before-revert-impossible.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-093); no automated probe yet")),
        Probe("bug-plan-apply-saved-preview-no-apply-flag", "projects/todoc/bugs/bug-plan-apply-saved-preview-no-apply-flag.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-094); no automated probe yet")),
        Probe("bug-saved-plan-pinned-to-argv-root", "projects/todoc/bugs/bug-saved-plan-pinned-to-argv-root.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-095); no automated probe yet")),
        Probe("bug-validate-diagnostics-in-envelope-only", "projects/todoc/bugs/bug-validate-diagnostics-in-envelope-only.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-096); no automated probe yet")),
        Probe("bug-records-query-as-of-truth-time-only", "projects/todoc/bugs/bug-records-query-as-of-truth-time-only.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-097); no automated probe yet")),
        Probe("bug-sdk-idempotent-replay-missing-generation-id", "projects/todoc/bugs/bug-sdk-idempotent-replay-missing-generation-id.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-098); no automated probe yet")),
        Probe("bug-docs-tree-view-fallback-info-only", "projects/todoc/bugs/bug-docs-tree-view-fallback-info-only.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-099); no automated probe yet")),
        Probe("bug-revert-range-conflict-reports-applied", "projects/todoc/bugs/bug-revert-range-conflict-reports-applied.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-100); no automated probe yet")),
        Probe("bug-types-list-default-limit-truncates", "projects/todoc/bugs/bug-types-list-default-limit-truncates.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-101); no automated probe yet")),
        Probe("bug-stale-result-summary-only", "projects/todoc/bugs/bug-stale-result-summary-only.md", "any",
              manual("CLI audit 2026-12-06/07 (merged from master as BUG-102); no automated probe yet")),
        Probe("bug-parallel-branches-collide-bug-numbers", "projects/todoc/bugs/archive/bug-parallel-branches-collide-bug-numbers.md", "any",
              probe_bug_125),
        Probe("bug-docs-move-wikilink-ambiguous-record-twin", "projects/todoc/bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md", "any",
              probe_bug_127),
        Probe("bug-link-line-drift-after-multiline-code-span", "projects/todoc/bugs/archive/bug-link-line-drift-after-multiline-code-span.md", "any",
              probe_bug_133),
        Probe("bug-gen-code-docs-misses-wrapped-codes", "projects/todoc/bugs/archive/bug-gen-code-docs-misses-wrapped-codes.md", "any",
              probe_bug_134),
        Probe("bug-prompts-teach-deprecated-options", "projects/todoc/bugs/archive/bug-prompts-teach-deprecated-options.md", "any", probe_bug_135),
        Probe("bug-benchmark-ignores-projects-layout", "projects/todoc/bugs/bug-benchmark-ignores-projects-layout.md", "any", probe_bug_136),
        Probe("bug-queue-finish-rechecks-consumed-input-refs", "projects/todoc/bugs/bug-queue-finish-rechecks-consumed-input-refs.md", "any",
              manual("docs intake 2026-12-09: done steps re-check consumed input_refs at queue finish; no automated probe yet")),
        Probe("bug-skills-error-codes-missing-guidance", "projects/todoc/bugs/archive/bug-skills-error-codes-missing-guidance.md", "any", probe_bug_080),
        Probe("bug-skills-handlers-not-extracted-from-cli", "projects/todoc/bugs/archive/bug-skills-handlers-not-extracted-from-cli.md", "any", probe_bug_081),
        Probe("bug-queue-error-policy", "projects/todoc/bugs/archive/bug-queue-error-policy.md", "any", queue_report_probe("bug-queue-error-policy")),
        Probe("bug-queue-state-and-branches", "projects/todoc/bugs/archive/bug-queue-state-and-branches.md", "any", queue_report_probe("bug-queue-state-and-branches")),
        Probe("bug-queue-preview-replay", "projects/todoc/bugs/archive/bug-queue-preview-replay.md", "any", queue_report_probe("bug-queue-preview-replay")),
        Probe("bug-queue-install-and-generic-bypass", "projects/todoc/bugs/archive/bug-queue-install-and-generic-bypass.md", "any", queue_report_probe("bug-queue-install-and-generic-bypass")),
        Probe("bug-queue-history-and-commit-contract", "projects/todoc/bugs/archive/bug-queue-history-and-commit-contract.md", "any", queue_report_probe("bug-queue-history-and-commit-contract")),
        Probe("bug-record-id-prefix-silent-dangling-hint", "projects/todoc/bugs/archive/bug-record-id-prefix-silent-dangling-hint.md", "any",
              probe_record_id_prefix_hint),
        Probe("bug-flow-render-treeless-breaks-validate", "projects/todoc/bugs/archive/bug-flow-render-treeless-breaks-validate.md", "any",
              probe_flow_render_treeless),
        Probe("bug-records-create-skips-agent-flow-graph", "projects/todoc/bugs/archive/bug-records-create-skips-agent-flow-graph.md", "any",
              probe_agent_flow_create_graph),
        Probe("bug-flow-tree-not-validated", "projects/todoc/bugs/archive/bug-flow-tree-not-validated.md", "any", probe_flow_tree_checked),
        Probe("bug-doc-skills-outside-vault-invisible", "projects/todoc/bugs/archive/bug-doc-skills-outside-vault-invisible.md", "any",
              probe_doc_skills_in_vault),
        Probe("bug-agents-md-bug-rule-teaches-numbers", "projects/todoc/bugs/bug-agents-md-bug-rule-teaches-numbers.md", "any",
              probe_agents_md_bug_rule),
        Probe("bug-process-docs-teach-nonexistent-argv", "projects/todoc/bugs/bug-process-docs-teach-nonexistent-argv.md", "any",
              probe_process_docs_argv),
        Probe("bug-guidance-missing-for-emitted-codes", "projects/todoc/bugs/bug-guidance-missing-for-emitted-codes.md", "any",
              probe_guidance_for_emitted_codes),
        Probe("bug-agent-flows-skip-bug-report-step", "projects/todoc/bugs/bug-agent-flows-skip-bug-report-step.md", "any",
              probe_flows_bug_report_step),
        Probe("bug-flow-step-skills-exceed-read-budget", "projects/todoc/bugs/bug-flow-step-skills-exceed-read-budget.md", "any",
              probe_step_skills_budget),
        Probe("bug-acceptance-recurrence-not-gated", "projects/todoc/bugs/bug-acceptance-recurrence-not-gated.md", "any",
              probe_recurrence_gated),
        Probe("bug-acceptance-gate-red-reports-without-probe", "projects/todoc/bugs/bug-acceptance-gate-red-reports-without-probe.md", "any",
              probe_reports_without_probe),
        Probe("bug-shop-demo-flow-view-hand-written", "projects/todoc/bugs/bug-shop-demo-flow-view-hand-written.md", "any",
              probe_shop_demo_view_generated),
        Probe("bug-order-placement-retry-loop-no-exit", "projects/todoc/bugs/bug-order-placement-retry-loop-no-exit.md", "any",
              probe_order_placement_retry),
        Probe("bug-context-for-spec-docs-share-one-path", "projects/todoc/bugs/archive/bug-context-for-spec-docs-share-one-path.md", "any", probe_context_for_shared_path),
        Probe("design-q-terminal-status-guard", "projects/todoc/bugs/archive/design-q-terminal-status-guard.md", "any", manual("decision required: records status transition policy")),
        Probe("design-q-review-first-cost", "projects/todoc/bugs/archive/design-q-review-first-cost.md", "any", manual("decision required: review-first cost vs control")),
    ]


# --- selection, inventory, gate ---------------------------------------------


def normalize_token(token: str) -> str:
    token = token.strip().upper()
    return token if token.startswith(("BUG-", "DESIGN-")) else f"BUG-{token}"


def usage_error(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def select_probes(probes: list[Probe], only: str) -> list[Probe]:
    tokens = [normalize_token(item) for item in only.split(",") if item.strip()]
    if not tokens:
        return probes
    chosen: list[Probe] = []
    for token in tokens:
        exact = [probe for probe in probes if probe.key.upper() == token]
        if exact:
            chosen.extend(exact)
            continue
        matches = [probe for probe in probes if probe.key.upper().startswith(token + "-")]
        if len(matches) == 1:
            chosen.extend(matches)
            continue
        if not matches:
            raise SystemExit(usage_error(f"unknown probe key: {token}"))
        raise SystemExit(usage_error(
            f"ambiguous probe key {token}: {', '.join(p.key for p in matches)}"))
    seen: set[str] = set()
    unique: list[Probe] = []
    for probe in chosen:
        if probe.key not in seen:
            seen.add(probe.key)
            unique.append(probe)
    return unique


def inventory(live: Path) -> dict[str, str]:
    # Every project of the live demo files reports (todoc, skill-manager, …): read all of them, so a
    # closed report of another project is archived too (skill-manager bug-skill-manager-plan-stale-vs-cli-architecture was missed before).
    window = ["--all-projects"] if live.resolve() == LIVE_DEMO else []
    code, body, err = call_args(["docs", "list", "--doc-type", "bug_report", "--origin", "document",
                                 "--file-format", "markdown", "--fields", "path,status",
                                 "--scope", "all", "--limit", "1000", *window, "--root", str(live)])
    if code != 0 or body is None:
        raise SystemExit(f"inventory failed: exit={code} stderr={err[:200]}")
    if meta(body).get("truncated"):
        raise SystemExit("inventory is truncated; raise --limit")
    return {item["path"]: item.get("status") for item in result(body).get("items") or []}


def run_gate(live: Path, probes: list[Probe], rows: list[dict]) -> list[str]:
    problems: list[str] = []
    report = inventory(live)
    registry_ids = [probe.doc_id for probe in probes]
    duplicates = {doc_id for doc_id in registry_ids if registry_ids.count(doc_id) > 1}
    if duplicates:
        problems.append(f"duplicate report paths in registry: {sorted(duplicates)}")
    unknown = sorted(set(registry_ids) - set(report))
    if unknown:
        problems.append(f"registry paths absent from the dataset: {unknown}")
    uncovered = sorted(path for path, status in report.items()
                       if status not in TERMINAL_REPORT_STATUSES and path not in set(registry_ids))
    if uncovered:
        problems.append(f"non-terminal reports without a probe: {uncovered}")
    for row in rows:
        if row["status"] == ERROR:
            problems.append(f"{row['key']}: probe error: {row['evidence']}")
        if row["status"] == FIXED and not row["evidence"].strip():
            problems.append(f"{row['key']}: fixed without evidence")
    return problems


# --- auto-close: fixed probe -> status fixed -> bugs/archive/ ---------------

ARCHIVE_DIR = "archive"
_MD_LINK = re.compile(r"(\]\()([^)\s]+)(\))")
_STATUS_LINE = re.compile(r'^status:\s*"?([A-Za-z_]+)"?\s*$', re.M)


def _archived(rel_path: str) -> bool:
    return ARCHIVE_DIR in Path(rel_path).parts[:-1]


def _archive_target(rel_path: str) -> str:
    path = Path(rel_path)
    return (path.parent / ARCHIVE_DIR / path.name).as_posix()


def close_plan(report: dict[str, str], rows: list[dict]) -> tuple[list[dict], list[tuple[str, str]]]:
    """What ``--close-fixed`` would do: reports to close and files to move.

    * close: the probe says ``fixed`` (with evidence) and the report status is not terminal;
    * move: every terminal report (``fixed`` / ``wontfix`` / ``duplicate``, including the ones
      closed now) that is not yet inside a ``bugs/archive/`` folder (``dir_type: archive``);
      a terminal report whose probe says ``open``/``stale`` again is a recurrence and stays put.
    """
    close = [row for row in rows if row["status"] == FIXED and row["evidence"].strip()
             and row["doc_id"] in report and report[row["doc_id"]] not in TERMINAL_REPORT_STATUSES]
    closing = {row["doc_id"] for row in close}
    recurring = {row["doc_id"] for row in rows if row["status"] in {OPEN, STALE}}
    moves = sorted((path, _archive_target(path)) for path, status in report.items()
                   if (status in TERMINAL_REPORT_STATUSES or path in closing)
                   and not _archived(path) and path not in recurring)
    return close, moves


def _text_files(repo: Path, live: Path) -> list[Path]:
    """Files that may reference a report: the dataset (minus ``.todoc/`` service data), tools, tests, repo docs."""
    skip = {".git", ".venv", "node_modules", "__pycache__", ".todoc"}
    found: set[Path] = set()
    for base in (live, repo / "tools", repo / "tests", repo / ".kilo"):
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".json", ".csv", ".py", ".yaml", ".yml"} \
                    and not skip.intersection(path.relative_to(repo).parts):
                found.add(path)
    found.update(p for p in repo.glob("*.md") if p.is_file())
    return sorted(found)


def _rewrite_links(text: str, file_old: Path, file_new: Path, moved: dict[Path, Path]) -> str:
    """Re-point relative Markdown links after a batch move.

    A file that moved (``file_old != file_new``) gets every relative link recomputed from its
    new directory; a file that stayed only changes links whose target moved.
    """
    relocated = file_old != file_new

    def repl(match: re.Match) -> str:
        target = match.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(("#", "/")):
            return match.group(0)
        raw, sep, anchor = target.partition("#")
        if not raw:
            return match.group(0)
        resolved = Path(os.path.normpath(file_old.parent / raw))
        if resolved not in moved and not relocated:
            return match.group(0)
        new = Path(os.path.relpath(moved.get(resolved, resolved), file_new.parent)).as_posix()
        return f"{match.group(1)}{new}{sep}{anchor}{match.group(3)}"
    return _MD_LINK.sub(repl, text)


def apply_close(live: Path, close: list[dict], moves: list[tuple[str, str]], today: str) -> list[str]:
    """Edit statuses, move reports into ``bugs/archive/`` and rewrite every reference.

    ``docs move`` is the single-file review-first path; it takes ~35 s per report and has no
    batch mode (bug-docs-move-slow-no-batch), so the batch is done here with the same rules: relative links are
    recomputed from each file's own directory, path-based ids/strings are rewritten, and
    ``todoc sync --apply`` re-indexes the dataset afterwards (``validate`` + linkcheck gate).
    """
    changed: list[str] = []
    for row in close:
        path = live / row["doc_id"]
        text = path.read_text(encoding="utf-8")
        text, count = _STATUS_LINE.subn("status: fixed", text, count=1)
        if count != 1:
            raise SystemExit(f"{row['doc_id']}: no status line in front matter")
        note = (f"- {today} — закрыт автоматически: проба `tools/bug_acceptance.py` ({row['key']}) → "
                f"`fixed` ({row['evidence']}); перенесён в `bugs/{ARCHIVE_DIR}/` (`--close-fixed --apply`).")
        text = text.rstrip("\n") + ("\n\n" if "\n## Заметки" not in text else "\n") + note + "\n"
        if "\n## Заметки" not in text:
            text = text.replace(note, "## Заметки\n\n" + note)
        path.write_text(text, encoding="utf-8")
        changed.append(row["doc_id"])

    moved = {Path(os.path.normpath(live / old)): Path(os.path.normpath(live / new)) for old, new in moves}
    closed_abs = {Path(os.path.normpath(live / row["doc_id"])) for row in close}
    for old_abs, new_abs in moved.items():
        new_abs.parent.mkdir(parents=True, exist_ok=True)
        text = old_abs.read_text(encoding="utf-8")
        new_abs.write_text(_rewrite_links(text, old_abs, new_abs, moved), encoding="utf-8")
        old_abs.unlink()

    repo = REPO.resolve()
    prefix = live.relative_to(repo).as_posix()
    string_map = {f"{prefix}/{old}": f"{prefix}/{new}" for old, new in moves}
    string_map.update({old: new for old, new in moves})
    pattern = re.compile("|".join(re.escape(key) for key in sorted(string_map, key=len, reverse=True))) \
        if string_map else None
    status_of: dict[Path, str] = {}  # every moved/closed report -> its status after the change
    for target in {moved.get(path, path) for path in closed_abs} | set(moved.values()):
        found = _STATUS_LINE.search(target.read_text(encoding="utf-8"))
        if found:
            status_of[target] = found.group(1)
    for path in _text_files(repo, live):
        text = path.read_text(encoding="utf-8")
        new_text = text
        if path.suffix == ".md":
            new_text = _rewrite_links(new_text, path, path, moved)
            lines = []
            for line in new_text.split("\n"):  # lists such as HOME: "[BUG-NNN: …](bugs/…) — `major`, open."
                targets = [Path(os.path.normpath(path.parent / m.group(2).partition("#")[0]))
                           for m in _MD_LINK.finditer(line) if m.group(2).partition("#")[0]]
                statuses = [status_of[t] for t in targets if t in status_of]
                if len(statuses) == 1:
                    line = re.sub(r"(— `[a-z]+`, )(open|triaged|in_progress|fixed|wontfix|duplicate)\b",
                                  lambda m: m.group(1) + statuses[0], line)
                lines.append(line)
            new_text = "\n".join(lines)
        if pattern is not None:
            new_text = pattern.sub(lambda m: string_map[m.group(0)], new_text)
        if new_text != text:
            path.write_text(new_text, encoding="utf-8")
            changed.append(path.relative_to(repo).as_posix())
    return changed


def sync_changed(live: Path, changed: list[str]) -> dict[str, int]:
    """``todoc sync --apply`` per project: a write outside the focus window is refused
    (``project.core_readonly`` / ``project.out_of_scope``), so each project syncs its own files."""
    prefix = live.relative_to(REPO.resolve()).as_posix() + "/"
    by_project: dict[str, list[str]] = {}
    for rel in changed:
        if rel.startswith(prefix + "projects/"):
            inner = rel[len(prefix):]
            by_project.setdefault(inner.split("/")[1], []).append(inner)
    exits: dict[str, int] = {}
    for slug, paths in sorted(by_project.items()):
        code, _, _ = call_args(["sync", "--apply", "--root", str(live), "--project", slug, *paths])
        exits[slug] = code
    return exits


def main() -> int:
    parser = argparse.ArgumentParser(description="Acceptance matrix for demo/bugs.")
    parser.add_argument("--root", default="demo", help="live dataset root (read-only)")
    parser.add_argument("--only", default="", help="comma-separated keys, e.g. bug-records-list-wrong-namespace or bug-change-apply-target-outside-root")
    parser.add_argument("--gate", action="store_true", help="fail on inventory gaps and unconfirmed fixed rows")
    parser.add_argument("--json", action="store_true", help="emit the matrix as JSON")
    parser.add_argument("--close-fixed", action="store_true",
                        help="close reports whose probe is fixed and move terminal reports to bugs/archive/ "
                             "(preview; add --apply to write)")
    parser.add_argument("--apply", action="store_true", help="with --close-fixed: write the changes")
    args = parser.parse_args()

    if args.gate and args.only.strip():
        parser.error("--gate requires a full run; drop --only")
    if args.apply and not args.close_fixed:
        parser.error("--apply is only meaningful with --close-fixed")

    live = (REPO / args.root).resolve()
    probes = select_probes(probe_registry(), args.only)
    today = date.today().isoformat()
    host = platform.system().lower()
    rows: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="acc-temp-") as tmp:
        ctx = Ctx(live=live, base=Path(tmp))
        for probe in probes:
            try:
                status, evidence = probe.fn(ctx)
            except Exception as exc:  # a broken probe must not hide the rest
                status, evidence = ERROR, f"{type(exc).__name__}: {exc}"
            rows.append({"key": probe.key, "doc_id": probe.doc_id, "platform": probe.platform,
                         "status": status, "evidence": evidence, "date": today, "host": host})

    rows.sort(key=lambda row: row["key"])
    problems = run_gate(live, probes, rows) if args.gate else []

    if args.json:
        print(json.dumps({"date": today, "host": host, "rows": rows, "gate_problems": problems},
                         ensure_ascii=False, indent=2))
    else:
        width = max((len(row["key"]) for row in rows), default=6)
        print(f"# {today} host={host} probes={len(rows)}")
        print(f"{'BUG':<{width}}  {'PLATFORM':<8}  {'STATUS':<14}  EVIDENCE")
        for row in rows:
            print(f"{row['key']:<{width}}  {row['platform']:<8}  {row['status']:<14}  {row['evidence']}")
        counts: dict[str, int] = {}
        for row in rows:
            counts[row["status"]] = counts.get(row["status"], 0) + 1
        print("\n" + "  ".join(f"{key}={value}" for key, value in sorted(counts.items())))
        if problems:
            print("\nGATE FAILED:")
            for problem in problems:
                print(f"- {problem}")
    if args.close_fixed:
        report = inventory(live)
        close, moves = close_plan(report, rows)
        print(f"# close-fixed: close={len(close)} move_to_archive={len(moves)} apply={args.apply}")
        for row in close:
            print(f"close  {row['key']:<12} {row['doc_id']}  ({row['evidence']})")
        for old, new in moves:
            print(f"move   {old} -> {new}")
        for row in rows:  # a closed report whose probe fails again is a recurrence, not an archive item
            if report.get(row["doc_id"]) in TERMINAL_REPORT_STATUSES and row["status"] in {OPEN, STALE}:
                print(f"WARNING recurrence? {row['key']} report={report[row['doc_id']]} probe={row['status']}: "
                      f"{row['evidence']}")
        if args.apply and problems:
            print("# refusing --apply: the gate failed")
            return 1
        if args.apply and (close or moves):
            changed = apply_close(live, close, moves, today)
            exits = sync_changed(live, changed)
            print(f"# changed files: {len(changed)}; sync exits: {exits}")
            if any(exits.values()):
                return 1
            # Rewritten links change section hashes: derived_from anchors on moved reports drift.
            for slug in sorted(exits):
                _, body, _ = call_args(["stale", "--root", str(live), "--project", slug])
                for diag in (body or {}).get("diagnostics") or []:
                    print(f"STALE {slug}: {diag.get('path')}: {diag.get('message')} — check, then "
                          f"`todoc stale --root {live.name} --project {slug} --reanchor <path>` → --apply --if-hash")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
