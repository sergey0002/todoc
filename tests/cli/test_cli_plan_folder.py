"""Plan folders end to end (wave 18): a folder whose same-named main file is a plan is a ``plan_folder``."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.application.placement import CODE
from todoc.cli import cli
from todoc.config import init_dataset

PLAN = "---\ntitle: P\ndoc_type: plan\n---\n# P\n\nText.\n"
RESEARCH = "---\ntitle: R\ndoc_type: research_report\n---\n# R\n\nText.\n"
AUDIT = "---\ntitle: A\ndoc_type: audit_report\n---\n# A\n\nText.\n"
PLAN_FOLDER_TYPES = ["plan", "task_context", "research_report", "audit_report", "note"]


def _doc_type(root: Path, type_id: str) -> None:
    folder = root / ".todoc/doc_types" / type_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "type.json").write_text(json.dumps({
        "schema_version": 1, "type_id": type_id, "version": 1, "kind": "doc_type",
        "description": f"{type_id}.", "format": "markdown"}, ensure_ascii=False) + "\n", encoding="utf-8")


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root)
    for type_id in ("plan", "research_report", "audit_report"):
        _doc_type(root, type_id)
    return root


def write(root: Path, rel: str, text: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


def explain(root, path) -> dict:
    return body(run(root, "explain-path", path))["data"]["result"]


def codes(payload) -> list[str]:
    return [d["code"] for d in payload["diagnostics"]]


def tree_types(root) -> dict[str, str]:
    payload = body(run(root, "tree", "--keep-empty", "--limit", "500", "--output", "json"))
    out: dict[str, str] = {}

    def walk(node):
        if isinstance(node, dict):
            if node.get("kind") == "folder" or "dir_type" in node:
                if node.get("path") is not None and node.get("dir_type") is not None:
                    out[str(node["path"])] = str(node["dir_type"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(payload["data"]["result"])
    return out


def test_folderized_plan_is_plan_folder(root):
    write(root, "plan/p.md", PLAN)
    write(root, "HOME.md", "# Home\n\n[p](plan/p.md)\n")
    body(run(root, "sync", "--apply"))
    preview = body(run(root, "folderize", "--path", "plan/p.md", "--preview"))
    body(CliRunner().invoke(cli, preview["next_actions"][0]["argv"][1:]))
    assert (root / "plan/p/p.md").is_file()
    body(run(root, "sync", "--apply"))
    info = explain(root, "plan/p")
    assert info["dir_type"] == "plan_folder"
    assert info["allowed_doc_types"] == PLAN_FOLDER_TYPES
    assert tree_types(root).get("plan/p") == "plan_folder"


def test_folder_without_plan_main_keeps_type(root):
    write(root, "plan/q/q.md", "---\ntitle: Q\ndoc_type: research_report\n---\n# Q\n")
    write(root, "plan/r/other.md", PLAN)
    assert explain(root, "plan/q")["dir_type"] != "plan_folder"
    assert explain(root, "plan/r")["dir_type"] != "plan_folder"


def test_research_subfolder_inherits_plan_folder(root):
    write(root, "plan/p/p.md", PLAN)
    write(root, "plan/p/research/r.md", RESEARCH)
    synced = json.loads(run(root, "sync", "--apply").stdout)
    assert CODE not in codes(synced)


def test_audit_report_in_plan_folder_audits(root):
    write(root, "plan/p/p.md", PLAN)
    write(root, "plan/p/audits/a.md", AUDIT)
    assert explain(root, "plan/p/audits")["dir_type"] == "audit"
    synced = json.loads(run(root, "sync", "--apply").stdout)
    assert CODE not in codes(synced)


def test_tasks_and_agents_folders_typed(root):
    write(root, "plan/p/p.md", PLAN)
    (root / "plan/p/tasks").mkdir(parents=True)
    (root / "projects/core/harness/agents").mkdir(parents=True)
    assert explain(root, "plan/p/tasks")["dir_type"] == "tasks"
    agents = explain(root, "projects/core/harness/agents")
    assert agents["dir_type"] == "agents" and agents["allowed_doc_types"] == ["agent_role"]


def test_contexts_folder_typed(root):
    """Wave 19 (spec §4.20 item 3): projects/<P>/contexts/ holds context packages only."""
    (root / "projects/p/contexts").mkdir(parents=True)
    contexts = explain(root, "projects/p/contexts")
    assert contexts["dir_type"] == "contexts" and contexts["allowed_doc_types"] == ["task_context"]
    descriptor = json.loads((root / ".todoc/dir_types/contexts/type.json").read_text(encoding="utf-8"))
    assert "task_context" in descriptor["description"] and descriptor["allowed_doc_types"] == ["task_context"]


def test_archived_plan_folder_stays_archived(root):
    write(root, "archive/plan/p/p.md", PLAN)
    write(root, "archive/plan/p/research/r.md", RESEARCH)
    body(run(root, "sync", "--apply"))
    assert explain(root, "archive/plan/p")["dir_type"] == "plan_folder"
    listed = body(run(root, "docs", "list"))["data"]["result"]["items"]
    assert not any(item["path"].startswith("archive/") for item in listed)


def test_rename_folder_type_follows_content(root):
    write(root, "plan/p/p.md", PLAN)
    (root / "plan/p").rename(root / "plan/z")
    assert explain(root, "plan/z")["dir_type"] != "plan_folder"
    (root / "plan/z/p.md").rename(root / "plan/z/z.md")
    assert explain(root, "plan/z")["dir_type"] == "plan_folder"
    (root / "plan/z/z.md").write_bytes(b"\xff\xfe broken")
    assert explain(root, "plan/z")["dir_type"] != "plan_folder"


def test_placement_preview_uses_main_document(root):
    write(root, "plan/p/p.md", PLAN)
    body(run(root, "sync", "--apply"))
    preview = body(run(root, "docs", "new", "--doc-type", "research_report", "--title", "R",
                       "--path", "plan/p/r.md", "--preview"))
    assert CODE not in codes(preview)


def test_main_doc_type_direct(root):
    from todoc.service import DatasetContext
    write(root, "plan/p/p.md", PLAN)
    (root / "plan/z").mkdir(parents=True)
    (root / "plan/z/z.md").write_bytes(b"\xff\xfe broken")
    ctx = DatasetContext(root)
    assert ctx.main_doc_type("plan/p") == "plan"
    assert ctx.main_doc_type("plan/z") is None
    assert ctx.main_doc_type("plan") is None
    assert ctx.main_doc_type(".") is None
