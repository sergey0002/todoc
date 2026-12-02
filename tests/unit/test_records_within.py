"""Plan folderize, task 1: ``records list|query --within`` scopes records to a folder subtree."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError


def _workout(path: Path, record_id: str, *, date: str = "2026-11-28") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "record_id": record_id, "entity_type": "workout",
                                "date": date, "volume": {"value": 1, "unit": "kg"}}) + "\n", encoding="utf-8")


def _run(root: Path, *args: str):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def _code(result) -> str:
    assert result.exit_code != 0
    assert isinstance(result.exception, TodocError), result.output
    return result.exception.code


def _ids(result) -> list[str]:
    assert result.exit_code == 0, (result.output, result.exception)
    return sorted(item["record_id"] for item in json.loads(result.output)["data"]["result"]["items"])


@pytest.fixture()
def kb(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root)
    _workout(root / "ideas" / "alpha" / "tasks" / "a1.json", "workout:a1")
    _workout(root / "ideas" / "alpha" / "a2.json", "workout:a2", date="2026-11-01")
    _workout(root / "ideas" / "alphabet" / "b1.json", "workout:b1")
    _workout(root / "records" / "workouts" / "w1.json", "workout:w1")
    _workout(root / "records" / "workouts" / "archive" / "old.json", "workout:old")
    return root


def test_records_list_within_subtree_and_union(kb: Path) -> None:
    assert _ids(_run(kb, "records", "list", "--within", "ideas/alpha")) == ["workout:a1", "workout:a2"]
    assert _ids(_run(kb, "records", "list", "--within", "ideas/alpha/tasks|records/workouts")) == [
        "workout:a1", "workout:w1"]
    assert _ids(_run(kb, "records", "list", "--within", "nowhere")) == []
    out = json.loads(_run(kb, "records", "list", "--within", "ideas/alpha|ideas/alphabet").output)
    assert out["data"]["meta"]["scope"]["within"] == ["ideas/alpha", "ideas/alphabet"]
    single = json.loads(_run(kb, "records", "list", "--within", "ideas/alpha/").output)
    assert single["data"]["meta"]["scope"]["within"] == "ideas/alpha"


def test_records_list_within_archive_needs_explicit_scope(kb: Path) -> None:
    assert _code(_run(kb, "records", "list", "--within", "records/workouts/archive")) == "usage.scope_conflict"
    assert _ids(_run(kb, "records", "list", "--within", "records/workouts/archive", "--scope", "archive")) == [
        "workout:old"]
    assert _ids(_run(kb, "records", "list", "--within", "records/workouts", "--scope", "all")) == [
        "workout:old", "workout:w1"]


def test_records_query_within_with_filters_and_spec_scope(kb: Path, tmp_path: Path) -> None:
    assert _ids(_run(kb, "records", "query", "--within", "ideas/alpha")) == ["workout:a1", "workout:a2"]
    assert _ids(_run(kb, "records", "query", "--within", "ideas/alpha", "--attribute", "date", "2026-11-01")) == [
        "workout:a2"]
    spec = tmp_path / "q.json"
    spec.write_text(json.dumps({"schema_version": 1, "entity_type": "workout", "scope": "archive"}), encoding="utf-8")
    assert _ids(_run(kb, "records", "query", "--query-file", str(spec), "--within", "records/workouts/archive")) == [
        "workout:old"]
    assert _code(_run(kb, "records", "query", "--within", "records/workouts/archive")) == "usage.scope_conflict"


def test_records_within_cursor_is_bound_to_the_subtree(kb: Path) -> None:
    first = json.loads(_run(kb, "records", "list", "--within", "ideas", "--limit", "1").output)["data"]["meta"]
    assert first["truncated"] is True
    other = _run(kb, "records", "list", "--within", "ideas/alpha", "--limit", "1", "--cursor", first["next_cursor"])
    assert other.exit_code != 0


def test_records_within_is_project_relative(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    for slug in ("core", "billing", "auth"):
        folder = root / "projects" / slug
        folder.mkdir(parents=True)
        (folder / ".config.json").write_text(json.dumps({"schema_version": 1, "title": slug}), encoding="utf-8")
    _workout(root / "projects" / "billing" / "tasks" / "b.json", "workout:billing")
    _workout(root / "projects" / "auth" / "tasks" / "a.json", "workout:auth")
    assert _ids(_run(root, "records", "list", "--project", "billing", "--within", "tasks")) == ["workout:billing"]
    out = json.loads(_run(root, "records", "list", "--project", "billing", "--within", "tasks").output)
    assert out["data"]["meta"]["scope"]["within"] == ["projects/billing/tasks", "projects/core/tasks"]
    hidden = _run(root, "records", "list", "--project", "billing", "--within", "projects/auth/tasks")
    assert _code(hidden) == "project.out_of_scope"
