"""CLI group ``todoc project`` (plan multi-project-workspace, tasks 4, 7, 8)."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError


@pytest.fixture()
def projects_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    for slug in ("core", "billing", "auth", "crm"):
        folder = root / "projects" / slug
        folder.mkdir(parents=True)
        (folder / ".config.json").write_text(
            json.dumps({"schema_version": 1, "title": slug.title()}), encoding="utf-8")
    (root / "projects" / "billing" / "a.md").write_text("---\ntitle: A\n---\n\n# A\n", encoding="utf-8")
    return root


def _run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def _json(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.output)["data"]


def _error(result) -> str:
    assert result.exit_code != 0
    assert isinstance(result.exception, TodocError), result.output
    return result.exception.code


def test_project_show_reports_scope(projects_root):
    out = _json(_run(projects_root, "project", "show"))
    assert out["result"]["focus_project"] is None
    assert out["result"]["active_projects"] == ["core"]
    assert out["result"]["layout"] == "projects"
    assert out["result"]["scope_source"] == "default"
    assert out["result"]["projects"] == 4
    assert out["meta"]["scope"] == {"dataset_id": "dataset-projects", "root": str(projects_root)}


def test_project_show_on_flat_dataset(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "flat"
    init_dataset(root, dataset_id="dataset-flat")
    out = _json(_run(root, "project", "show"))["result"]
    assert out["layout"] == "legacy_flat" and out["active_projects"] == [] and out["projects"] == 0
    assert _json(_run(root, "project", "list"))["result"]["items"] == []
    assert _error(_run(root, "project", "use", "billing")) == "layout.not_projects"


def test_project_list_markers_and_counts(projects_root):
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "project", "list"))
    rows = out["result"]["items"]
    assert [row["project"] for row in rows] == ["billing", "core", "auth", "crm"]
    billing = rows[0]
    assert billing["focus"] and billing["active"] and not billing["core"]
    assert billing["title"] == "Billing" and billing["documents"] == 1
    assert rows[1]["core"] and rows[1]["active"] and not rows[2]["active"]
    assert out["meta"]["scope"]["focus_project"] == "billing"
    narrow = _json(_run(projects_root, "project", "list", "--fields", "project,documents", "--limit", "1"))
    assert narrow["result"]["items"] == [{"project": "billing", "documents": 1}]


def test_project_list_without_passport(projects_root):
    (projects_root / "projects" / "bare").mkdir()
    (projects_root / "loose.md").write_text("---\ntitle: Loose\n---\n\n# Loose\n", encoding="utf-8")
    rows = _json(_run(projects_root, "project", "list"))["result"]["items"]
    bare = next(row for row in rows if row["project"] == "bare")
    assert bare["title"] == "bare" and bare["description"] == "" and bare["related_projects"] == []


def test_project_init_preview_then_apply(projects_root):
    preview = _json(_run(projects_root, "project", "init", "crm2", "--title", "CRM 2", "--description", "d"))
    assert preview["result"]["applied"] is False
    assert not (projects_root / "projects" / "crm2").exists()
    plan_hash = preview["result"]["plan_hash"]
    out = _json(_run(projects_root, "project", "init", "crm2", "--title", "CRM 2", "--description", "d",
                     "--apply", "--if-hash", plan_hash))
    assert out["result"]["project"] == "crm2" and out["result"]["applied"] is True
    assert out["result"]["committed"] is True and out["result"]["index_published"] is True
    config = json.loads((projects_root / "projects" / "crm2" / ".config.json").read_text(encoding="utf-8"))
    assert config == {"schema_version": 1, "title": "CRM 2", "description": "d"}
    assert (projects_root / "projects" / "crm2" / "HOME.md").is_file()
    assert (projects_root / "projects" / "crm2" / "harness" / "skills").is_dir()
    assert (projects_root / "projects" / "crm2" / "tasks").is_dir()
    assert not (projects_root / ".todoc" / "locks" / "projects.lock").exists()
    validate = json.loads(_run(projects_root, "validate", "--all").output)
    assert validate["diagnostics"] == []


def test_project_init_apply_without_hash(projects_root):
    out = _json(_run(projects_root, "project", "init", "crm3", "--apply"))
    assert out["result"]["applied"] is True
    assert "title: \"crm3\"" in (projects_root / "projects" / "crm3" / "HOME.md").read_text(encoding="utf-8")


def test_project_init_is_create_only(projects_root):
    assert _error(_run(projects_root, "project", "init", "core", "--apply")) == "project.exists"


def test_project_init_errors(projects_root):
    assert _error(_run(projects_root, "project", "init", "Bad_Slug")) == "project.invalid_slug"
    assert _error(_run(projects_root, "project", "init", "crm4", "--if-hash", "x")) == "write.hash_mismatch"
    assert _error(_run(projects_root, "project", "init", "crm4", "--apply", "--if-hash", "x")) \
        == "write.hash_mismatch"
    assert not (projects_root / "projects" / "crm4").exists()
    assert _error(_run(projects_root, "project", "init", "crm4", "--apply", "--preview")) == "usage.error"


def test_project_use_preview_does_not_write(projects_root):
    out = _json(_run(projects_root, "project", "use", "billing", "auth"))
    assert out["result"]["applied"] is False and "scope_source" not in out["result"]
    assert out["result"]["active_projects"] == ["billing", "auth", "core"]
    argv = json.loads(_run(projects_root, "project", "use", "billing", "auth").output)["next_actions"][0]["argv"]
    assert argv[-3:] == ["--apply", "--if-hash", out["result"]["plan_hash"]]
    assert _json(_run(projects_root, "project", "show"))["result"]["scope_source"] == "default"


def test_project_use_sets_focus_and_active(projects_root):
    plan_hash = _json(_run(projects_root, "project", "use", "billing", "auth"))["result"]["plan_hash"]
    out = _json(_run(projects_root, "project", "use", "billing", "auth", "--apply", "--if-hash", plan_hash))
    assert out["result"]["focus_project"] == "billing"
    assert out["result"]["active_projects"] == ["billing", "auth", "core"]
    assert out["result"]["scope_source"] == "state"
    assert _json(_run(projects_root, "project", "show"))["result"]["scope_source"] == "state"


def test_project_use_stale_hash_is_refused(projects_root):
    assert _error(_run(projects_root, "project", "use", "billing", "--apply", "--if-hash", "x")) \
        == "write.hash_mismatch"


def test_project_use_with_related_expands(projects_root):
    config = projects_root / "projects" / "billing" / ".config.json"
    config.write_text(json.dumps({"schema_version": 1, "title": "Billing",
                                  "related_projects": ["auth"]}), encoding="utf-8")
    hinted = json.loads(_run(projects_root, "project", "use", "billing", "--apply").output)
    assert hinted["data"]["result"]["not_connected_related"] == ["auth"]
    assert hinted["next_actions"][0]["argv"][-4:] == ["project", "add", "auth", "--apply"]
    assert _json(_run(projects_root, "project", "show"))["result"]["not_connected_related"] == ["auth"]
    preview = json.loads(_run(projects_root, "project", "use", "billing", "--with-related").output)
    assert "--with-related" in preview["next_actions"][0]["argv"]
    out = _json(_run(projects_root, "project", "use", "billing", "--with-related", "--apply"))
    assert out["result"]["active_projects"] == ["billing", "auth", "core"]


def test_project_use_unknown_slug_is_refused(projects_root):
    assert _error(_run(projects_root, "project", "use", "nope")) == "project.not_found"


def test_project_remove_core_is_refused(projects_root):
    result = _run(projects_root, "project", "remove", "core")
    assert _error(result) == "project.core_protected" and result.exception.exit_code == 4


def test_project_remove_focus_moves_focus(projects_root):
    _json(_run(projects_root, "project", "use", "billing", "auth", "--apply"))
    out = _json(_run(projects_root, "project", "remove", "billing", "--apply"))
    assert out["result"]["focus_project"] == "auth"


def test_project_add_and_focus(projects_root):
    out = _json(_run(projects_root, "project", "add", "crm", "--apply"))
    assert out["result"]["focus_project"] == "crm"
    out = _json(_run(projects_root, "project", "focus", "auth", "--apply"))
    assert out["result"]["active_projects"] == ["auth", "crm", "core"]
    show = json.loads(_run(projects_root, "project", "show").output)
    assert show["data"]["result"]["focus_project"] == "auth"


def test_env_overrides_state_in_show(projects_root, monkeypatch):
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    monkeypatch.setenv("TODOC_PROJECT", "crm")
    out = _json(_run(projects_root, "project", "show"))["result"]
    assert out["scope_source"] == "env" and out["active_projects"] == ["crm", "core"]


def test_root_files_outside_projects_warn(projects_root):
    (projects_root / "ideas").mkdir()
    (projects_root / "ideas" / "x.md").write_text("---\ntitle: X\n---\n\n# X\n", encoding="utf-8")
    (projects_root / "node_modules").mkdir()
    (projects_root / "skipped.md").write_text("# s\n", encoding="utf-8")
    (projects_root / ".todocignore").write_text("skipped.md\n", encoding="utf-8")
    envelope = json.loads(_run(projects_root, "validate", "--all").output)
    hits = [item for item in envelope["diagnostics"] if item["code"] == "layout.outside_projects"]
    assert [item["path"] for item in hits] == ["ideas"]
    assert hits[0]["severity"] == "warning"
    assert "migrate-flat" in hits[0]["suggested_fixes"][0]["replacement"]
