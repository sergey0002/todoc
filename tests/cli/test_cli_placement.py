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
    report = todoc / "doc_types/audit_report"
    if not (report / "type.json").exists():
        _write_json(report / "type.json", {"schema_version": 1, "type_id": "audit_report", "version": 1,
                                           "kind": "doc_type", "description": "Audit report.",
                                           "format": "markdown", "template": "template.md"})
        (report / "template.md").write_text("# {{title}}\n\n## Вердикт\n\nТекст.\n", encoding="utf-8")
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


def _warning(payload) -> dict:
    assert payload["ok"] is True
    [diag] = payload["diagnostics"]
    assert diag["code"] == CODE and diag["severity"] == "warning"
    assert CODE in [item["code"] for item in payload["guidance"]["items"]]
    return diag


def test_docs_new_preview_warns(root):
    run(root, "sync", "--apply")
    preview = body(run(root, "docs", "new", "--title", "X", "--doc-type", "audit_report", "--path", "plan/x.md",
                       "--preview"))
    assert _warning(preview)["path"] == "plan/x.md"
    applied = body(run(root, "docs", "new", "--title", "X", "--doc-type", "audit_report", "--path", "plan/x.md",
                       "--apply", "--if-hash", preview["data"]["result"]["plan_hash"]))
    assert _warning(applied)["suggested_fixes"][0]["replacement"].endswith("--to audits/x.md --preview")
    assert (root / "plan/x.md").exists()


def test_docs_new_new_folder_type_resolved(root):
    preview = body(run(root, "docs", "new", "--title", "X", "--doc-type", "audit_report",
                       "--path", "fresh/plan/x.md", "--preview"))
    assert _warning(preview)["location"]["dir_type"] == "plan"
    assert not (root / "fresh").exists()


def test_docs_new_allowed_no_warning(root):
    preview = body(run(root, "docs", "new", "--title", "X", "--doc-type", "audit_report", "--path", "audits/x.md",
                       "--preview"))
    assert preview["diagnostics"] == [] and preview["guidance"]["items"] == []
    untyped = body(run(root, "docs", "new", "--title", "Y", "--path", "plan/y.md", "--preview"))
    assert untyped["diagnostics"] == []


def test_docs_move_preview_warns(root):
    (root / "plan/a.md").rename(root / "audits/a.md")
    (root / "HOME.md").write_text("# Home\n\n[a](audits/a.md)\n", encoding="utf-8")
    run(root, "sync", "--apply")
    preview = body(run(root, "docs", "move", "--from", "audits/a.md", "--to", "plan/a.md"))
    assert _warning(preview)["path"] == "plan/a.md"
    applied = _apply(preview)
    assert applied["data"]["result"]["applied"] and _warning(applied)


LAYERS = {"idea": ["idea"], "plan": ["plan", "after_plan", "roadmap"],
          "state": ["state_doc", "spec_doc", "architecture_doc"], "notes": ["note"],
          "research": ["research_report", "research_note", "competitive_analysis"], "audit": ["audit_report"]}


def test_init_reserves_layer_folders(tmp_path):
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    init_dataset(fresh)
    rules = json.loads((fresh / ".todoc/rules/directory-rules.json").read_text(encoding="utf-8"))["rules"]
    by_id = {rule["id"]: rule for rule in rules}
    for rule_id, basename, dir_type in (("reserved-ideas", "ideas", "idea"), ("reserved-audits", "audits", "audit"),
                                        ("reserved-notes", "notes", "notes")):
        assert by_id[rule_id]["match"] == {"kind": "directory", "basename": basename}
        assert by_id[rule_id]["assign"] == {"dir_type": dir_type}
    for dir_type, allowed in LAYERS.items():
        descriptor = json.loads((fresh / f".todoc/dir_types/{dir_type}/type.json").read_text(encoding="utf-8"))
        assert descriptor["allowed_doc_types"] == allowed and descriptor["description"].strip()
    harness = json.loads((fresh / ".todoc/dir_types/harness/type.json").read_text(encoding="utf-8"))
    assert "allowed_doc_types" not in harness
    assert body(run(fresh, "check-config"))["ok"] is True


def test_explain_path_audits_any_depth(tmp_path):
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    init_dataset(fresh)
    (fresh / "audits").mkdir()
    (fresh / "ideas/a/audits").mkdir(parents=True)
    (fresh / "misc").mkdir()
    for path in ("audits", "ideas/a/audits"):
        info = body(run(fresh, "explain-path", path))["data"]["result"]
        assert info["dir_type"] == "audit" and info["allowed_doc_types"] == ["audit_report"]
    assert body(run(fresh, "explain-path", "ideas"))["data"]["result"]["allowed_doc_types"] == ["idea"]
    assert body(run(fresh, "explain-path", "misc"))["data"]["result"]["allowed_doc_types"] is None
