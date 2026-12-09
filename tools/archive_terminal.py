#!/usr/bin/env python3
"""Batch-archive terminal plans, ideas and tasks: ``projects/<slug>/…`` → ``projects/<slug>/archive/…``.

Rule (skill ``todoc-transitions``, AGENTS.md): a plan / idea / task in a terminal status
(``done`` / ``superseded`` / ``rejected``) moves into ``archive/`` (``dir_type: archive``, hidden
from ``--scope active``) **only after an explicit phrase of the owner** — pass it as
``--basis "<phrase>"``; it is written to the run report and must be quoted in the commit / plan log.
Bug reports have their own automatic path (``tools/bug_acceptance.py --close-fixed``).

``todoc docs move`` is the single-file review-first path (~40 s per file, no batch mode — bug-docs-move-slow-no-batch),
so this tool applies the same rules in one pass, reusing the batch mover of ``bug_acceptance``:

* targets: ``archive/<top folder>/<file>`` of the same project (``ideas/x.md`` →
  ``archive/ideas/x.md``, ``plan/x.md`` → ``archive/plan/x.md``, any ``…/tasks/x.json`` →
  ``archive/tasks/x.json``);
* relative Markdown links are recomputed (moved files and files that point at them);
* path strings are rewritten everywhere (path-based ids ``doc:projects/…``, anchors, catalog
  ``source_path``, wikilinks ``[[projects/…/x]]`` written without the extension);
* ``todoc sync --apply`` per project re-indexes the touched files.

Usage::

    python tools/archive_terminal.py --root demo                       # preview
    python tools/archive_terminal.py --root demo --apply --basis "ДА"  # write
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("bug_acceptance", REPO / "tools" / "bug_acceptance.py")
ba = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("bug_acceptance", ba)
_SPEC.loader.exec_module(ba)

TERMINAL = {"done", "superseded", "rejected"}
KINDS = {"plan", "idea", "after_plan", "task"}  # doc_type of markdown / entity_type of records


def _archived(rel: str) -> bool:
    return "archive" in Path(rel).parts[:-1]


def target_of(rel: str) -> str:
    parts = Path(rel).parts  # projects/<slug>/<top>/…/<file>
    slug, top, name = parts[1], parts[2], parts[-1]
    folder = "tasks" if "tasks" in parts[2:-1] else top
    return Path("projects", slug, "archive", folder, name).as_posix()


def candidates(live: Path) -> list[tuple[str, str, str]]:
    """``(path, kind, status)`` of terminal plans/ideas/tasks outside an archive folder."""
    index = live / ".todoc" / "index" / "current"
    records = {r["path"]: r for r in json.loads((index / "records.json").read_text(encoding="utf-8"))}
    found = []
    for doc in json.loads((index / "documents.json").read_text(encoding="utf-8")):
        path = doc["path"]
        if not path.startswith("projects/") or _archived(path) or doc.get("archived"):
            continue
        record = records.get(path)
        kind = record["entity_type"] if record else doc.get("doc_type")
        status = ((record.get("data") or {}).get("status") if record else None) or doc.get("lifecycle_status")
        if kind in KINDS and status in TERMINAL:
            found.append((path, kind, status))
    return sorted(found)


def apply(live: Path, moves: list[tuple[str, str]]) -> list[str]:
    moved = {Path(os.path.normpath(live / old)): Path(os.path.normpath(live / new)) for old, new in moves}
    for old_abs, new_abs in moved.items():
        new_abs.parent.mkdir(parents=True, exist_ok=True)
        text = old_abs.read_text(encoding="utf-8")
        if old_abs.suffix == ".md":
            text = ba._rewrite_links(text, old_abs, new_abs, moved)
        new_abs.write_text(text, encoding="utf-8")
        old_abs.unlink()

    repo = REPO.resolve()
    prefix = live.relative_to(repo).as_posix()
    string_map: dict[str, str] = {}
    for old, new in moves:
        string_map[f"{prefix}/{old}"] = f"{prefix}/{new}"
        string_map[old] = new
    pattern = re.compile("|".join(re.escape(k) for k in sorted(string_map, key=len, reverse=True)))
    stems = {str(Path(old).with_suffix("")): str(Path(new).with_suffix("")) for old, new in moves}
    wiki = re.compile(r"\[\[(" + "|".join(re.escape(k) for k in sorted(stems, key=len, reverse=True)) + r")(?=[\]|#])")

    files = set(ba._text_files(repo, live)) | set(moved.values())
    files |= {p for base in (repo / "docs", repo / "src") for p in base.rglob("*")
              if p.is_file() and p.suffix in {".md", ".py", ".json"} and "research" not in p.parts}
    changed: list[str] = [p.relative_to(repo).as_posix() for p in moved.values()]
    for path in sorted(files):
        text = path.read_text(encoding="utf-8")
        new_text = ba._rewrite_links(text, path, path, moved) if path.suffix == ".md" else text
        new_text = pattern.sub(lambda m: string_map[m.group(0)], new_text)
        new_text = wiki.sub(lambda m: "[[" + stems[m.group(1)], new_text)
        if new_text != text:
            path.write_text(new_text, encoding="utf-8")
            rel = path.relative_to(repo).as_posix()
            if rel not in changed:
                changed.append(rel)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--root", default="demo")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--basis", default="", help="owner phrase that allows the move (required with --apply)")
    args = parser.parse_args(argv)
    live = (REPO / args.root).resolve()
    rows = candidates(live)
    moves = [(path, target_of(path)) for path, _, _ in rows]
    clash = [new for _, new in moves if (live / new).exists()]
    for (path, kind, status), (_, new) in zip(rows, moves):
        print(f"move  {kind:10s} {status:10s} {path} -> {new}")
    print(f"# archive-terminal: {len(moves)} files, apply={args.apply}")
    if clash:
        print(f"target exists: {clash}", file=sys.stderr)
        return 5
    if not args.apply:
        return 0
    if not args.basis.strip():
        print("--apply needs --basis \"<owner phrase>\" (todoc-transitions)", file=sys.stderr)
        return 2
    changed = apply(live, moves)
    exits = ba.sync_changed(live, changed)
    print(f"# basis: {args.basis!r}; changed files: {len(changed)}; sync exits: {exits}")
    return 0 if all(code == 0 for code in exits.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
