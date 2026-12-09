"""Plan folder checks end to end (wave 18, task 3): ``planning.*`` in sync/validate, never a writer block."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset

PLAN = "---\ntitle: W\ndoc_type: plan\n---\n# W\n\n## Задача 1: старт\n\nТекст.\n"
CONTEXT = "---\ntitle: C\ndoc_type: task_context\n---\n# C\n\n## Цель\n\nТекст.\n"
ROLE = "---\ntitle: Coder\ndoc_type: agent_role\n---\n# Coder\n\n## Роль\n\nПишет код.\n"
TASK_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object",
    "required": ["record_id", "entity_type", "title"],
    "properties": {"record_id": {"type": "string"}, "entity_type": {"const": "task"}, "title": {"type": "string"},
                   "plan": {"type": "string", "pattern": "^doc:"}, "context": {"type": "string", "pattern": "^doc:"},
                   "plan_section": {"type": "string"}, "agent": {"type": "string"},
                   "files": {"type": "object"}, "steps": {"type": "array", "minItems": 1}},
    "dependentRequired": {"plan": ["context", "plan_section", "agent", "files", "steps"]},
}


def _json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _doc_type(root: Path, type_id: str, sections: list[str]) -> None:
    _json(root / ".todoc/doc_types" / type_id / "type.json", {
        "schema_version": 1, "type_id": type_id, "version": 1, "kind": "doc_type", "description": f"{type_id}.",
        "format": "markdown", "required_sections": sections})


def _task(title: str, *, agent: str = "coder") -> dict:
    return {"record_id": f"task:{title}", "entity_type": "task", "title": title,
            "plan": "doc:plan/w/w.md", "context": "doc:plan/w/context.md", "plan_section": "Задача 1: старт",
            "agent": agent, "files": {"modify": ["src/x.py"]},
            "steps": [{"text": "Сделать", "verify": "pytest", "expected": "PASS"}]}


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root)
    _doc_type(root, "plan", ["## Задача 1: старт"])
    _doc_type(root, "task_context", ["## Цель"])
    _doc_type(root, "agent_role", ["## Роль"])
    _json(root / ".todoc/entity_types/task/type.json", {
        "schema_version": 1, "type_id": "task", "version": 1, "kind": "entity_type", "description": "Task.",
        "format": "json", "required_fields": ["record_id", "entity_type", "title"], "schema": "schema.json"})
    _json(root / ".todoc/entity_types/task/schema.json", TASK_SCHEMA)
    for rel, text in {"plan/w/w.md": PLAN, "plan/w/context.md": CONTEXT, "harness/agents/coder.md": ROLE,
                      "notes/n.md": "---\ntitle: N\ndoc_type: note\n---\n# N\n\n## Суть\n\nТекст.\n",
                      "HOME.md": "# Home\n\n[w](plan/w/w.md) [n](notes/n.md)\n"}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    _json(root / "plan/w/tasks/01-ok.json", _task("ok"))
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


def codes(payload) -> list[str]:
    return sorted(d["code"] for d in payload["diagnostics"])


def _break(root: Path) -> None:
    _json(root / "plan/w/02-loose.json", _task("loose", agent="ghost"))


def test_clean_plan_folder_validates(root):
    body(run(root, "sync", "--apply"))
    assert body(run(root, "validate", "--all"))["diagnostics"] == []


def test_validate_reports_planning_codes(root):
    _break(root)
    run(root, "sync", "--apply")
    validated = run(root, "validate", "--all")
    assert validated.exit_code == 3
    assert codes(json.loads(validated.stdout)) == ["planning.task_misplaced", "planning.task_ref_unresolved"]


def test_task_schema_requires_plan_fields(root):
    task = _task("bare")
    del task["steps"]
    _json(root / "plan/w/tasks/03-bare.json", task)
    run(root, "sync", "--apply")
    assert "record.schema_violation" in codes(json.loads(run(root, "validate", "--all").stdout))


def test_docs_move_not_blocked_by_planning_errors(root):
    _break(root)
    run(root, "sync", "--apply")
    preview = body(run(root, "docs", "move", "--from", "notes/n.md", "--to", "notes/m.md"))
    applied = body(CliRunner().invoke(cli, preview["next_actions"][0]["argv"][1:]))
    assert applied["data"]["result"]["applied"] and (root / "notes/m.md").is_file()


def test_sync_reports_context_duplicate(root):
    (root / "plan/w/research").mkdir()
    (root / "plan/w/research/context-2.md").write_text(CONTEXT, encoding="utf-8")
    synced = json.loads(run(root, "sync", "--apply").stdout)
    duplicates = [d for d in synced["diagnostics"] if d["code"] == "planning.context_duplicate"]
    assert sorted(d["path"] for d in duplicates) == ["plan/w/context.md", "plan/w/research/context-2.md"]


def test_sync_warns_long_context(root):
    (root / "plan/w/context.md").write_text(CONTEXT + "я" * 8001 + "\n", encoding="utf-8")
    synced = json.loads(run(root, "sync", "--apply").stdout)
    long = [d for d in synced["diagnostics"] if d["code"] == "context.too_long"]
    assert len(long) == 1 and long[0]["severity"] == "warning" and long[0]["location"]["chars"] > 8000


def test_context_checks_end_to_end(root):
    """Wave 19 (§4.20 item 5): context.* in validate, never a writer block (AD-24)."""
    (root / "contexts").mkdir()
    (root / "contexts/c.md").write_text(
        '---\ntitle: C2\ndoc_type: task_context\nsubject: ["doc:plan/w/w.md", "task:ghost"]\n'
        'derived_from: ["plan/w/w.md#section:Задача 1: старт"]\n---\n# C2\n\n## Цель\n\n'
        '<!-- ЗАПОЛНИ: цель -->\n', encoding="utf-8")
    run(root, "sync", "--apply")
    validated = json.loads(run(root, "validate", "--all").stdout)
    found = {d["code"]: d for d in validated["diagnostics"]}
    assert set(found) == {"context.subject_unresolved", "context.placeholder", "context.anchor_unhashed"}
    assert found["context.subject_unresolved"]["location"]["value"] == "task:ghost"
    assert found["context.placeholder"]["location"] == {"lines": [11]}
    moved = body(run(root, "docs", "move", "--from", "notes/n.md", "--to", "notes/m.md"))
    assert moved["ok"] is True
