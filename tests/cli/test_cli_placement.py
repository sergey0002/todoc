"""Folder placement end to end (wave 2): an error in sync/validate, a warning in previews, never a writer block."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.application.placement import CODE
from todoc.cli import cli
from todoc.config import init_dataset

AUDIT = "---\ntitle: A\ndoc_type: audit_report\n---\n# A\n\nText.\n"


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _restrict(root: Path) -> None:
    """``plan`` allows plans only, ``audits/`` folders are ``audit`` and allow ``audit_report``."""
    todoc = root / ".todoc"
    plan = json.loads((todoc / "dir_types/plan/type.json").read_text(encoding="utf-8"))
    plan["allowed_doc_types"] = ["plan", "after_plan", "roadmap"]
    _write_json(todoc / "dir_types/plan/type.json", plan)
    audit = todoc / "dir_types/audit/type.json"
    descriptor = json.loads(audit.read_text(encoding="utf-8")) if audit.exists() else {
        "schema_version": 1, "type_id": "audit", "version": 1, "kind": "dir_type", "description": "Audits."}
    descriptor["allowed_doc_types"] = ["audit_report"]
    _write_json(audit, descriptor)
    rules_path = todoc / "rules/directory-rules.json"
    rules = json.loads(rules_path.read_text(encoding="utf-8"))
    if not any(rule.get("match", {}).get("basename") == "audits" for rule in rules["rules"]):
        rules["rules"].append({"id": "t-audits", "match": {"kind": "directory", "basename": "audits"},
                               "assign": {"dir_type": "audit"}, "priority": 100})
        _write_json(rules_path, rules)


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root)
    _restrict(root)
    (root / "plan").mkdir()
    (root / "audits").mkdir()
    (root / "plan/a.md").write_text(AUDIT, encoding="utf-8")
    (root / "HOME.md").write_text("# Home\n\n[a](plan/a.md)\n", encoding="utf-8")
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


def codes(payload) -> list[str]:
    return [d["code"] for d in payload["diagnostics"]]


def _apply(preview) -> dict:
    return body(CliRunner().invoke(cli, preview["next_actions"][0]["argv"][1:]))


def test_sync_accepts_and_reports(root):
    synced = json.loads(run(root, "sync", "--apply").stdout)
    assert synced["ok"] is False and codes(synced) == [CODE]
    diag = synced["diagnostics"][0]
    assert diag["path"] == "plan/a.md" and diag["severity"] == "error"
    assert diag["suggested_fixes"][0]["replacement"] == "todoc docs move --from plan/a.md --to audits/a.md --preview"
    listed = body(run(root, "docs", "list"))
    assert "plan/a.md" in [item["path"] for item in listed["data"]["result"]["items"]]
    validated = run(root, "validate", "--all")
    assert validated.exit_code != 0 and codes(json.loads(validated.stdout)) == [CODE]


def test_move_not_blocked_by_placement_error(root):
    run(root, "sync", "--apply")
    preview = body(run(root, "docs", "move", "--from", "plan/a.md", "--to", "audits/a.md"))
    assert _apply(preview)["data"]["result"]["applied"]
    assert body(run(root, "validate", "--all"))["diagnostics"] == []


def test_move_blocked_by_other_error(root):
    (root / "plan/b.md").write_text("---\ntitle: B\ndoc_type: plan\n---\n# B\n\n[x](missing.md)\n", encoding="utf-8")
    run(root, "sync", "--apply")
    moved = run(root, "docs", "move", "--from", "plan/a.md", "--to", "audits/a.md")
    assert moved.exit_code != 0 and json.loads(moved.stdout)["diagnostics"][0]["code"] == "move.baseline_invalid"


def test_folderize_not_blocked_by_placement_error(root):
    run(root, "sync", "--apply")
    preview = body(run(root, "folderize", "--path", "plan/a.md"))
    assert _apply(preview)["data"]["result"]["applied"]


def test_revert_move_not_blocked_by_placement_error(root):
    run(root, "sync", "--apply")
    moved = _apply(body(run(root, "docs", "move", "--from", "plan/a.md", "--to", "audits/a.md")))
    reverse = body(run(root, "revert", "--change", moved["data"]["result"]["change_id"]))
    _apply(reverse)
    assert (root / "plan/a.md").exists() and not (root / "audits/a.md").exists()
    assert codes(json.loads(run(root, "validate", "--all").stdout)) == [CODE]


def test_migrate_flat_not_blocked_by_placement_error(root):
    run(root, "sync", "--apply")
    preview = body(run(root, "project", "migrate-flat", "--into", "p"))
    _apply(preview)
    assert (root / "projects/p/plan/a.md").exists()
    after = json.loads(run(root, "validate", "--all").stdout)
    assert codes(after) == [CODE] and after["diagnostics"][0]["path"] == "projects/p/plan/a.md"
