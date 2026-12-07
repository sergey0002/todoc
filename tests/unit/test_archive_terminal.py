"""Batch archiving of terminal plans / ideas / tasks (tools/archive_terminal.py)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location("archive_terminal", REPO / "tools" / "archive_terminal.py")
at = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("archive_terminal", at)
_SPEC.loader.exec_module(at)  # type: ignore[union-attr]


def test_target_keeps_top_folder_and_flattens_tasks() -> None:
    assert at.target_of("projects/p/plan/x.md") == "projects/p/archive/plan/x.md"
    assert at.target_of("projects/p/ideas/y.md") == "projects/p/archive/ideas/y.md"
    assert at.target_of("projects/p/ideas/i/plan/tasks/t1.json") == "projects/p/archive/tasks/t1.json"


def test_candidates_pick_only_terminal_kinds_outside_archive(tmp_path: Path) -> None:
    index = tmp_path / ".todoc" / "index" / "current"
    index.mkdir(parents=True)
    docs = [
        {"path": "projects/p/plan/done.md", "doc_type": "plan", "lifecycle_status": "done"},
        {"path": "projects/p/plan/live.md", "doc_type": "plan", "lifecycle_status": "in_progress"},
        {"path": "projects/p/ideas/old.md", "doc_type": "idea", "lifecycle_status": "superseded"},
        {"path": "projects/p/state/s.md", "doc_type": "state_doc", "lifecycle_status": "done"},
        {"path": "projects/p/archive/plan/a.md", "doc_type": "plan", "lifecycle_status": "done"},
        {"path": "projects/p/plan/tasks/t1.json", "doc_type": None},
        {"path": "projects/p/plan/tasks/t2.json", "doc_type": None},
        {"path": "demo-root.md", "doc_type": "plan", "lifecycle_status": "done"},
    ]
    records = [
        {"path": "projects/p/plan/tasks/t1.json", "entity_type": "task", "data": {"status": "done"}},
        {"path": "projects/p/plan/tasks/t2.json", "entity_type": "task", "data": {"status": "todo"}},
    ]
    (index / "documents.json").write_text(json.dumps(docs), encoding="utf-8")
    (index / "records.json").write_text(json.dumps(records), encoding="utf-8")
    assert at.candidates(tmp_path) == [
        ("projects/p/ideas/old.md", "idea", "superseded"),
        ("projects/p/plan/done.md", "plan", "done"),
        ("projects/p/plan/tasks/t1.json", "task", "done"),
    ]


def test_apply_requires_owner_basis(tmp_path: Path, capsys) -> None:
    index = tmp_path / ".todoc" / "index" / "current"
    index.mkdir(parents=True)
    (index / "documents.json").write_text(json.dumps([]), encoding="utf-8")
    (index / "records.json").write_text(json.dumps([]), encoding="utf-8")
    assert at.main(["--root", str(tmp_path)]) == 0  # preview: absolute root is fine
    assert "0 files, apply=False" in capsys.readouterr().out
    assert at.main(["--root", str(tmp_path), "--apply"]) == 2  # no owner phrase -> usage error
    assert "--basis" in capsys.readouterr().err
