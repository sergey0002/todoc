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


# --- Задача 9: сквозные флаги скоупа, блок scope и groups -------------------


def _code(result) -> str:
    """Error code whether the command raised it or emitted a collection error envelope."""
    assert result.exit_code != 0, result.output
    if isinstance(result.exception, TodocError):
        return result.exception.code
    return json.loads(result.output)["diagnostics"][0]["code"]


def _note(root, rel, title="Note", body="retry policy"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\ntitle: {title}\ndoc_type: note\n---\n\n# {title}\n\n{body}\n", encoding="utf-8")


def test_docs_list_has_scope_block_and_project_field(projects_root):
    _note(projects_root, "projects/billing/ideas/a.md", "A")
    out = _json(_run(projects_root, "docs", "list", "--project", "billing"))
    assert out["meta"]["scope"]["focus_project"] == "billing"
    assert out["meta"]["scope"]["layout"] == "projects"
    assert out["meta"]["scope"]["active_projects"] == ["billing", "core"]
    assert out["meta"]["scope"]["scope_source"] == "cli"
    assert out["meta"]["scope"]["all_projects"] is False
    assert out["result"]["items"][0]["project"] == "billing"
    assert out["result"]["groups"][0]["project"] == "billing"
    assert out["result"]["groups"][0]["total"] == 2


def test_closed_project_is_not_listed(projects_root):
    _note(projects_root, "projects/crm/ideas/x.md", "X")
    out = _json(_run(projects_root, "docs", "list", "--project", "billing"))
    assert all(item["project"] in ("billing", "core") for item in out["result"]["items"])
    out = _json(_run(projects_root, "docs", "list", "--project", "auth"))
    assert out["result"]["items"] == [] and out["result"]["groups"] == []


def test_docs_list_orders_focus_then_others_then_core(projects_root):
    _note(projects_root, "projects/core/guides/c.md", "C")
    _note(projects_root, "projects/auth/ideas/b.md", "B")
    out = _json(_run(projects_root, "docs", "list", "--projects", "auth|billing"))
    assert [group["project"] for group in out["result"]["groups"]] == ["auth", "billing", "core"]
    assert [item["project"] for item in out["result"]["items"]] == ["auth", "billing", "core"]


def test_all_projects_and_no_core(projects_root):
    _note(projects_root, "projects/core/guides/c.md", "C")
    _note(projects_root, "projects/crm/ideas/x.md", "X")
    out = _json(_run(projects_root, "docs", "list", "--all-projects"))
    assert {item["project"] for item in out["result"]["items"]} == {"billing", "core", "crm"}
    assert out["meta"]["scope"]["all_projects"] is True
    out = _json(_run(projects_root, "docs", "list", "--project", "billing", "--no-core"))
    assert {item["project"] for item in out["result"]["items"]} == {"billing"}


def test_scope_from_state_and_unknown_project(projects_root):
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "docs", "list"))
    assert out["meta"]["scope"]["scope_source"] == "state"
    assert {item["project"] for item in out["result"]["items"]} == {"billing"}
    assert _code(_run(projects_root, "docs", "list", "--project", "nope")) == "project.not_found"


def test_cursor_is_bound_to_scope(projects_root):
    for index in range(3):
        _note(projects_root, f"projects/billing/ideas/n{index}.md", f"N{index}")
    first = _json(_run(projects_root, "docs", "list", "--project", "billing", "--limit", "1"))
    cursor = first["meta"]["next_cursor"]
    assert _code(_run(projects_root, "docs", "list", "--project", "auth", "--limit", "1",
                       "--cursor", cursor)).startswith("cursor.")


def test_flat_dataset_output_has_no_scope_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "flat"
    init_dataset(root, dataset_id="dataset-flat")
    _note(root, "ideas/a.md", "A")
    out = _json(_run(root, "docs", "list", "--project", "billing"))
    assert out["meta"]["scope"] == {"dataset_id": "dataset-flat", "within": "."}
    assert "groups" not in out["result"] and "project" not in out["result"]["items"][0]


def test_grouped_table_output(projects_root):
    result = _run(projects_root, "--output", "table", "docs", "list", "--project", "billing")
    assert result.exit_code == 0, result.output
    assert "## billing (1)" in result.output


def test_groups_follow_projected_fields_and_root_files(projects_root):
    (projects_root / "HOME.md").write_text("---\ntitle: Home\n---\n\n# Home\n", encoding="utf-8")
    out = _json(_run(projects_root, "docs", "list", "--project", "billing", "--fields", "id,title"))
    assert all("project" not in item for group in out["result"]["groups"] for item in group["items"])
    result = _run(projects_root, "--output", "table", "docs", "list", "--all-projects")
    assert result.exit_code == 0, result.output
    assert "## - (1)" in result.output


# --- Задача 10: docs list/search/read — фильтр, project, группировка, подсказка


def test_search_groups_by_project_in_focus_order(projects_root):
    _note(projects_root, "projects/core/notes/core.md", "Core")
    _note(projects_root, "projects/billing/notes/billing.md", "Billing")
    _note(projects_root, "projects/auth/notes/auth.md", "Auth")
    _note(projects_root, "projects/crm/notes/crm.md", "CRM")
    _json(_run(projects_root, "project", "use", "billing", "auth", "--apply"))
    out = _json(_run(projects_root, "docs", "search", "--query", "retry"))
    assert [group["project"] for group in out["result"]["groups"]] == ["billing", "auth", "core"]
    assert all(item["project"] == group["project"]
               for group in out["result"]["groups"] for item in group["items"])
    assert [item["id"] for item in out["result"]["items"]] == [
        item["id"] for group in out["result"]["groups"] for item in group["items"]]
    assert out["meta"]["scope"]["active_projects"] == ["billing", "auth", "core"]
    page = _json(_run(projects_root, "docs", "search", "--query", "retry", "--limit", "1"))
    second = _json(_run(projects_root, "docs", "search", "--query", "retry", "--limit", "1",
                        "--cursor", page["meta"]["next_cursor"]))
    assert [page["result"]["items"][0]["project"], second["result"]["items"][0]["project"]] == ["billing", "auth"]


def test_search_metadata_filter_is_scoped(projects_root):
    _note(projects_root, "projects/billing/notes/billing.md", "Billing")
    _note(projects_root, "projects/crm/notes/crm.md", "CRM")
    out = _json(_run(projects_root, "docs", "search", "--doc-type", "note", "--project", "billing"))
    assert [item["project"] for item in out["result"]["items"]] == ["billing"]
    assert out["result"]["groups"][0]["total"] == 1


def test_zero_hits_hint_closed_project(projects_root):
    _note(projects_root, "projects/crm/notes/crm.md", "CRM")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    envelope = json.loads(_run(projects_root, "docs", "search", "--query", "retry").output)
    assert envelope["data"]["result"]["items"] == []
    assert envelope["next_actions"][0]["argv"][-2:] == ["add", "crm"]
    envelope = json.loads(_run(projects_root, "docs", "search", "--doc-type", "note").output)
    assert envelope["next_actions"][0]["argv"][-2:] == ["add", "crm"]
    envelope = json.loads(_run(projects_root, "docs", "search", "--query", "nothing-matches").output)
    assert envelope["next_actions"] == []


def test_read_out_of_scope_is_refused(projects_root):
    _note(projects_root, "projects/crm/notes/crm.md", "CRM")
    _note(projects_root, "projects/billing/notes/b.md", "B")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    assert _code(_run(projects_root, "docs", "read", "--id", "doc:projects/crm/notes/crm.md")) == \
        "project.out_of_scope"
    out = _json(_run(projects_root, "docs", "read", "--id", "doc:projects/billing/notes/b.md"))
    assert out["result"]["project"] == "billing"
    assert out["meta"]["scope"]["focus_project"] == "billing"
    out = _json(_run(projects_root, "docs", "read", "--id", "doc:projects/crm/notes/crm.md", "--all-projects"))
    assert out["result"]["project"] == "crm"


def test_explicit_within_closed_project_is_refused(projects_root):
    _note(projects_root, "projects/crm/notes/crm.md", "CRM")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    assert _code(_run(projects_root, "docs", "list", "--within", "projects/crm")) == "project.out_of_scope"
    assert _code(_run(projects_root, "docs", "search", "--query", "retry", "--within", "projects/crm")) == \
        "project.out_of_scope"


def test_relative_within_expands_to_active_projects(projects_root):
    _note(projects_root, "projects/billing/notes/b.md", "B")
    _note(projects_root, "projects/core/notes/c.md", "C")
    _note(projects_root, "projects/crm/notes/x.md", "X")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "docs", "list", "--within", "notes"))
    assert [item["path"] for item in out["result"]["items"]] == [
        "projects/billing/notes/b.md", "projects/core/notes/c.md"]
    assert out["meta"]["scope"]["within_resolved"] == ["projects/billing/notes", "projects/core/notes"]
    out = _json(_run(projects_root, "docs", "search", "--query", "retry", "--within", "notes"))
    assert [item["project"] for item in out["result"]["items"]] == ["billing", "core"]
    assert _code(_run(projects_root, "docs", "search", "--query", "retry", "--within", "missing")) == \
        "usage.path_not_found"
    out = _json(_run(projects_root, "docs", "list", "--within", "projects"))
    assert {item["project"] for item in out["result"]["items"]} == {"billing", "core"}
    out = _json(_run(projects_root, "docs", "list", "--within", "projects/billing/notes"))
    assert [item["path"] for item in out["result"]["items"]] == ["projects/billing/notes/b.md"]
    assert "within_resolved" not in out["meta"]["scope"]


# --- Задача 11: records list/query/read и relations graph ------------------------


def _record(root, rel, record_id, relations=()):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema_version": 1, "record_id": record_id, "entity_type": "note", "title": "Note",
        "relations": [{"type_id": "supports", "target": {"id": target, "kind": "record"}} for target in relations],
    }), encoding="utf-8")


def test_records_list_filters_closed_projects(projects_root):
    _record(projects_root, "projects/billing/records/note/a.json", "note:billing-a")
    _record(projects_root, "projects/core/records/note/c.json", "note:core-c")
    _record(projects_root, "projects/crm/records/note/b.json", "note:crm-b")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "records", "list", "--entity-type", "note"))
    assert [item["record_id"] for item in out["result"]["items"]] == ["note:billing-a", "note:core-c"]
    assert out["result"]["items"][0]["project"] == "billing"
    assert [group["project"] for group in out["result"]["groups"]] == ["billing", "core"]
    assert out["meta"]["scope"]["focus_project"] == "billing"
    out = _json(_run(projects_root, "records", "list", "--entity-type", "note", "--all-projects",
                     "--fields", "record_id"))
    assert [item["record_id"] for item in out["result"]["items"]] == ["note:billing-a", "note:crm-b", "note:core-c"]
    assert "project" not in out["result"]["items"][0]


def test_records_query_and_read_are_scoped(projects_root, tmp_path):
    _record(projects_root, "projects/billing/records/note/a.json", "note:billing-a")
    _record(projects_root, "projects/crm/records/note/b.json", "note:crm-b")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    spec = tmp_path / "q.json"
    spec.write_text(json.dumps({"schema_version": 1, "entity_type": "note"}), encoding="utf-8")
    out = _json(_run(projects_root, "records", "query", "--query-file", str(spec)))
    assert [item["record_id"] for item in out["result"]["items"]] == ["note:billing-a"]
    assert _code(_run(projects_root, "records", "read", "--id", "note:crm-b")) == "project.out_of_scope"
    out = _json(_run(projects_root, "records", "read", "--id", "note:billing-a"))
    assert out["result"]["project"] == "billing" and out["meta"]["scope"]["layout"] == "projects"


def test_relations_graph_marks_closed_boundary(projects_root):
    _record(projects_root, "projects/crm/records/note/b.json", "note:crm-b", relations=("note:billing-a",))
    _record(projects_root, "projects/billing/records/note/a.json", "note:billing-a", relations=("note:crm-b",))
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    envelope = json.loads(_run(projects_root, "relations", "graph", "--from", "note:crm-b").output)
    out = envelope["data"]
    assert out["result"]["nodes"] == ["note:crm-b"]
    assert out["result"]["boundary"] == [{"id": "note:crm-b", "project": "crm", "in_active_scope": False}]
    assert out["result"]["edges"] == []
    assert envelope["next_actions"][0]["argv"][-2:] == ["add", "crm"]
    out = _json(_run(projects_root, "relations", "graph", "--from", "note:billing-a"))
    assert out["result"]["nodes"] == ["note:billing-a", "note:crm-b"]
    assert out["result"]["boundary"] == [{"id": "note:crm-b", "project": "crm", "in_active_scope": False}]
    out = _json(_run(projects_root, "relations", "graph", "--from", "note:crm-b", "--all-projects"))
    assert "boundary" not in out["result"] and out["result"]["edges"]


def test_relations_graph_does_not_expand_closed_nodes(projects_root):
    _record(projects_root, "projects/billing/records/note/a.json", "note:billing-a", relations=("note:crm-b",))
    _record(projects_root, "projects/crm/records/note/b.json", "note:crm-b", relations=("note:crm-c",))
    _record(projects_root, "projects/crm/records/note/c.json", "note:crm-c")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    envelope = json.loads(_run(projects_root, "relations", "graph", "--from", "note:billing-a",
                               "--depth", "3").output)
    out = envelope["data"]
    assert out["result"]["nodes"] == ["note:billing-a", "note:crm-b"]
    assert [edge["to"] for edge in out["result"]["edges"]] == ["note:crm-b"]
    assert envelope["next_actions"][0]["argv"][-2:] == ["add", "crm"]
    out = _json(_run(projects_root, "relations", "graph", "--from", "note:billing-a", "--depth", "3",
                     "--all-projects"))
    assert out["result"]["nodes"] == ["note:billing-a", "note:crm-b", "note:crm-c"]


def _tree_paths(node):
    yield node.get("path")
    for child in node.get("children", []):
        yield from _tree_paths(child)


def test_tree_hides_closed_projects(projects_root):
    _note(projects_root, "projects/crm/ideas/c.md", "C")
    _note(projects_root, "projects/billing/ideas/b.md", "B")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "docs", "tree", "--limit", "1000", "--depth", "10"))
    paths = set(_tree_paths(out["result"]["root"]))
    assert {"projects", "projects/billing", "projects/billing/ideas/b.md", "projects/core"} <= paths
    assert not any(path and path.startswith("projects/crm") for path in paths)
    assert out["meta"]["scope"]["active_projects"] == ["billing", "core"]
    flat = _json(_run(projects_root, "docs", "tree", "--view", "flat", "--limit", "1000", "--depth", "10"))
    assert "projects/crm" not in {item["path"] for item in flat["result"]["items"]}
    everything = _json(_run(projects_root, "docs", "tree", "--view", "flat", "--limit", "1000",
                            "--depth", "10", "--all-projects"))
    assert "projects/crm/ideas/c.md" in {item["path"] for item in everything["result"]["items"]}


def test_tree_within_expands_to_active_projects(projects_root):
    _note(projects_root, "projects/crm/ideas/c.md", "C")
    _note(projects_root, "projects/billing/ideas/b.md", "B")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "docs", "tree", "--within", "ideas", "--view", "flat"))
    assert out["meta"]["scope"]["within_resolved"] == ["projects/billing/ideas"]
    assert [item["path"] for item in out["result"]["items"]] == [
        "projects/billing/ideas", "projects/billing/ideas/b.md"]
    assert _code(_run(projects_root, "docs", "tree", "--within", "projects/crm")) == "project.out_of_scope"


def _stale_owner(root, owner, source):
    from todoc.application.staleness import format_anchor, fragment_hash

    target = root / source
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"meta": {"date": "2026-11-01"}}), encoding="utf-8")
    dep = {"path": source, "pointer": "/meta/date"}
    anchor = format_anchor({**dep, "hash": fragment_hash(root, dep)[0]})
    path = root / owner
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'---\ntitle: Owner\ndoc_type: note\nderived_from: ["{anchor}"]\n---\n\n# Owner\n',
                    encoding="utf-8")
    target.write_text(json.dumps({"meta": {"date": "2026-11-30"}}), encoding="utf-8")


def test_stale_filters_closed_projects(projects_root):
    _stale_owner(projects_root, "projects/crm/notes/owner.md", "projects/crm/bench.json")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "stale"))
    assert out["result"]["stale"] == 0
    assert out["meta"]["scope"]["active_projects"] == ["billing", "core"]
    assert _json(_run(projects_root, "stale", "--all-projects"))["result"]["stale"] == 1
    _stale_owner(projects_root, "projects/billing/notes/owner.md", "projects/crm/other.json")
    out = _json(_run(projects_root, "stale"))
    assert out["result"]["stale"] == 1


def _status_doc(root, rel):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\ntitle: X\ndoc_type: note\nstatus: captured\n---\n\n# X\n", encoding="utf-8")
    return f"doc:{rel}"


def test_docs_new_requires_focus_in_projects_layout(projects_root):
    result = _run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Idea", "--apply")
    assert _error(result) == "project.not_selected"
    assert not (projects_root / "inbox").exists()


def test_docs_new_prefixes_focus_project(projects_root):
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    preview = _json(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Retry",
                         "--path", "ideas/retry.md"))
    assert preview["result"]["plan"]["target_path"] == "projects/billing/ideas/retry.md"
    out = _json(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Retry",
                     "--path", "ideas/retry.md", "--apply"))
    assert out["result"]["path"] == "projects/billing/ideas/retry.md"
    out = _json(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Inbox"))
    assert out["result"]["plan"]["target_path"] == "projects/billing/inbox/inbox.md"
    assert _error(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Window",
                       "--all-projects")) == "project.all_projects_readonly"


def test_docs_new_explicit_other_active_project(projects_root):
    _json(_run(projects_root, "project", "use", "billing", "auth", "--apply"))
    out = _json(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Retry",
                     "--project", "auth", "--path", "ideas/retry.md", "--apply"))
    assert out["result"]["path"] == "projects/auth/ideas/retry.md"
    out = _json(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Other",
                     "--path", "projects/auth/ideas/other.md", "--apply"))
    assert out["result"]["path"] == "projects/auth/ideas/other.md"
    assert _error(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Crm",
                       "--path", "projects/crm/ideas/x.md")) == "project.out_of_scope"
    assert _error(_run(projects_root, "docs", "new", "--doc-type", "note", "--title", "Core",
                       "--path", "projects/core/ideas/x.md")) == "project.core_readonly"


def test_core_write_requires_explicit_core(projects_root):
    doc_id = _status_doc(projects_root, "projects/core/notes/x.md")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    result = _run(projects_root, "docs", "status", "--id", doc_id, "--set", "done", "--apply")
    assert _code(result) == "project.core_readonly"
    assert "status: captured" in (projects_root / "projects/core/notes/x.md").read_text(encoding="utf-8")
    out = _json(_run(projects_root, "docs", "status", "--id", doc_id, "--set", "done",
                     "--projects", "billing|core", "--apply"))
    assert out["result"]["status"] == "done"
    out = _json(_run(projects_root, "docs", "status", "--id", doc_id, "--set", "captured",
                     "--project", "core", "--apply"))
    assert out["result"]["status"] == "captured"


def test_all_projects_is_readonly_for_mutation(projects_root):
    doc_id = _status_doc(projects_root, "projects/billing/notes/x.md")
    result = _run(projects_root, "docs", "status", "--id", doc_id, "--set", "done", "--all-projects", "--apply")
    assert _code(result) == "project.all_projects_readonly"
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    crm = _status_doc(projects_root, "projects/crm/notes/y.md")
    assert _code(_run(projects_root, "docs", "status", "--id", crm, "--set", "done", "--apply")) \
        == "project.out_of_scope"


def _plain(root, rel, body=""):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\ntitle: Plain\n---\n\n# Plain\n\n{body}\n", encoding="utf-8")


def test_sync_checks_write_window(projects_root):
    _plain(projects_root, "projects/crm/notes/y.md")
    _plain(projects_root, "loose.md")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    assert _code(_run(projects_root, "sync", "--apply", "projects/crm/notes/y.md")) == "project.out_of_scope"
    assert _code(_run(projects_root, "sync", "--apply", "loose.md")) == "project.outside_projects"
    assert _json(_run(projects_root, "sync", "projects/crm/notes/y.md"))["result"]["applied"] is False


def test_docs_move_keeps_forced_link_rewrites(projects_root):
    _plain(projects_root, "projects/billing/ideas/a.md")
    _plain(projects_root, "projects/crm/notes/ref.md", body="[A](../../billing/ideas/a.md)")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    preview = _json(_run(projects_root, "docs", "move", "--from", "projects/billing/ideas/a.md",
                         "--to", "projects/billing/ideas/b.md"))
    out = _json(_run(projects_root, "docs", "move", "--from", "projects/billing/ideas/a.md",
                     "--to", "projects/billing/ideas/b.md", "--apply",
                     "--if-hash", preview["result"]["plan_hash"]))
    assert out["result"]["applied"] is True
    assert "billing/ideas/b.md" in (projects_root / "projects/crm/notes/ref.md").read_text(encoding="utf-8")
    preview = _json(_run(projects_root, "docs", "move", "--from", "projects/crm/notes/ref.md",
                         "--to", "projects/billing/ref.md"))
    assert _code(_run(projects_root, "docs", "move", "--from", "projects/crm/notes/ref.md",
                      "--to", "projects/billing/ref.md", "--apply",
                      "--if-hash", preview["result"]["plan_hash"])) == "project.out_of_scope"


def test_change_open_goes_to_focus_project(projects_root):
    assert _error(_run(projects_root, "change", "open", "--title", "Nowhere")) == "project.not_selected"
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    preview = _json(_run(projects_root, "change", "open", "--title", "Fix billing"))
    assert preview["result"]["path"] == "projects/billing/changes/billing-fix-billing/change.json"
    out = _json(_run(projects_root, "change", "open", "--title", "Fix billing", "--apply"))
    assert out["result"]["path"] == "projects/billing/changes/billing-fix-billing/change.json"
    assert (projects_root / out["result"]["path"]).is_file()
    shown = _json(_run(projects_root, "change", "show", "change:billing-fix-billing"))
    assert shown["result"]["record"]["title"] == "Fix billing"
    assert _error(_run(projects_root, "change", "open", "--title", "Fix billing")) == "change.id_invalid"
    archived = _json(_run(projects_root, "change", "archive", "change:billing-fix-billing", "--apply"))
    assert archived["result"]["path"].startswith("projects/billing/changes/archive/")
    assert _json(_run(projects_root, "change", "show", "change:billing-fix-billing"))["result"]["record"]["status"] \
        == "archived"
    assert _code(_run(projects_root, "change", "open", "--title", "Window", "--all-projects")) \
        == "project.all_projects_readonly"


def test_records_create_namespaces_id_and_path(projects_root, tmp_path):
    payload = tmp_path / "note.json"
    payload.write_text(json.dumps({"schema_version": 1, "record_id": "note:0001",
                                   "entity_type": "note", "title": "Note"}), encoding="utf-8")
    assert _error(_run(projects_root, "records", "create", "--entity-type", "note",
                       "--input-file", str(payload))) == "project.not_selected"
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    preview = _json(_run(projects_root, "records", "create", "--entity-type", "note", "--input-file", str(payload)))
    assert preview["result"]["plan"]["target_path"] == "projects/billing/records/note/billing-0001.json"
    out = _json(_run(projects_root, "records", "create", "--entity-type", "note",
                     "--input-file", str(payload), "--apply"))
    assert out["result"]["created"] == "projects/billing/records/note/billing-0001.json"
    assert out["result"]["record_id"] == "note:billing-0001"
    stored = json.loads((projects_root / out["result"]["created"]).read_text(encoding="utf-8"))
    assert stored["record_id"] == "note:billing-0001"
    assert _error(_run(projects_root, "records", "create", "--entity-type", "note",
                       "--input-file", str(payload), "--apply")) == "record.duplicate_id"
    core = _json(_run(projects_root, "records", "create", "--entity-type", "note", "--input-file", str(payload),
                      "--project", "core"))
    assert core["result"]["plan"]["target_path"] == "projects/core/records/note/core-0001.json"
    assert _error(_run(projects_root, "records", "create", "--entity-type", "note", "--input-file", str(payload),
                       "--all-projects")) == "project.all_projects_readonly"


def test_queues_create_goes_to_focus_project(projects_root, tmp_path):
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    request = tmp_path / "queue.json"
    request.write_text(json.dumps({
        "request_id": "r1", "actor": {"kind": "agent", "id": "w"}, "expected_revision": 0,
        "payload": {"record_id": "work_queue:demo", "title": "Demo", "goal": "Check",
                    "tree": {"nodes": [{"id": "build", "type": "action", "prompt": "Build", "entry": "normal",
                                        "props": {"required": True, "acceptance": "ok"}}], "edges": []}}}),
        encoding="utf-8")
    preview = json.loads(_run(projects_root, "queues", "create", "--input-file", str(request)).output)
    assert preview["data"]["result"]["queue_id"] == "work_queue:billing-demo"
    applied = _json(_run(projects_root, *preview["next_actions"][0]["argv"][3:]))
    assert applied["result"]["applied"] is True
    stored = json.loads((projects_root / "projects/billing/queues/billing-demo.json").read_text(encoding="utf-8"))
    assert stored["record_id"] == "work_queue:billing-demo" and "path" not in stored


def _skill(root, rel, name, description="Deploy the service."):
    folder = root / rel / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name.lstrip('!')}\ndescription: {description}\n---\n\n# {name}\n", encoding="utf-8")


def test_project_skill_shadows_core_skill(projects_root):
    _skill(projects_root, "projects/core/harness/skills", "deploy")
    _skill(projects_root, "projects/billing/harness/skills", "deploy")
    _skill(projects_root, "projects/crm/harness/skills", "deploy")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    envelope = json.loads(_run(projects_root, "skills", "tree", "--limit", "100").output)
    out = envelope["data"]
    deploy = [item for item in out["result"]["skills"] if item["name"] == "deploy"]
    assert [item["project"] for item in deploy] == ["billing", "core"]
    core = next(item for item in deploy if item["project"] == "core")
    billing = next(item for item in deploy if item["project"] == "billing")
    assert core["shadowed_by"] == "projects/billing/harness/skills/deploy"
    assert billing["shadowed_by"] is None
    assert out["meta"]["scope"]["layers"] == ["projects/billing/harness/skills", "projects/core/harness/skills"]
    assert envelope["next_actions"][-1]["argv"][-2:] == ["--path", "projects/billing/harness/skills/deploy"]
    flat = _json(_run(projects_root, "skills", "tree", "--view", "flat", "--all-projects"))
    assert {item["project"] for item in flat["result"]["items"]} == {"billing", "core", "crm"}


def test_disabled_harness_hides_skill(projects_root):
    _skill(projects_root, "projects/core/harness/skills", "legacy")
    _skill(projects_root, "projects/core/harness/skills", "kept")
    config = projects_root / "projects" / "billing" / ".config.json"
    config.write_text(json.dumps({
        "schema_version": 1, "title": "Billing",
        "disabled_harness": ["doc:projects/core/harness/skills/legacy/SKILL.md"],
    }), encoding="utf-8")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "skills", "tree", "--limit", "100"))
    assert [item["name"] for item in out["result"]["skills"]] == ["kept"]
    assert out["result"]["counts"]["skills"] == 1
    assert _error(_run(projects_root, "skills", "read", "--path", "legacy")) == "skills.not_found"
    # Без billing в окне паспорт не действует.
    out = _json(_run(projects_root, "skills", "tree", "--project", "core"))
    assert sorted(item["name"] for item in out["result"]["skills"]) == ["kept", "legacy"]


def test_skills_read_resolves_cascade(projects_root):
    _skill(projects_root, "projects/core/harness/skills", "deploy")
    _skill(projects_root, "projects/core/harness/skills", "!muted")
    _skill(projects_root, "projects/core/harness/skills/ops", "!old")
    _skill(projects_root, "projects/billing/harness/skills", "deploy")
    _skill(projects_root, "projects/crm/harness/skills", "crm-only")
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    out = _json(_run(projects_root, "skills", "read", "--path", "deploy"))
    assert out["result"]["path"] == "projects/billing/harness/skills/deploy/SKILL.md"
    assert out["result"]["project"] == "billing"
    out = _json(_run(projects_root, "skills", "read", "--path", "projects/core/harness/skills/deploy/SKILL.md"))
    assert out["result"]["path"] == "projects/core/harness/skills/deploy/SKILL.md"
    assert _json(_run(projects_root, "skills", "read", "--path", "muted"))["result"]["muted"] is True
    nested = _json(_run(projects_root, "skills", "read", "--path", "ops/old"))["result"]  # «!» на вложенной папке
    assert nested["muted"] is True and nested["path"] == "projects/core/harness/skills/ops/!old/SKILL.md"
    assert _error(_run(projects_root, "skills", "read", "--path", "crm-only")) == "skills.not_found"
    assert _error(_run(projects_root, "skills", "read", "--path",
                       "projects/crm/harness/skills/crm-only")) == "project.out_of_scope"
    vault = _json(_run(projects_root, "skills", "read", "--vault", "projects/crm/harness/skills",
                       "--path", "crm-only"))
    assert vault["result"]["path"] == "crm-only/SKILL.md"


def test_validate_checks_each_project_vault(projects_root):
    _skill(projects_root, "projects/core/harness/skills", "deploy")
    _skill(projects_root, "projects/billing/harness/skills", "deploy")
    _skill(projects_root, "projects/billing/harness/skills", "broken", description="")
    config = projects_root / "projects" / "billing" / ".config.json"
    config.write_text(json.dumps({"schema_version": 1, "title": "Billing",
                                  "disabled_harness": ["doc:projects/core/harness/skills/gone/SKILL.md",
                                                       "doc:projects/core/harness/skills/deploy/SKILL.md"]}),
                      encoding="utf-8")
    result = _run(projects_root, "validate")
    diagnostics = json.loads(result.output)["diagnostics"]
    codes = {(d["code"], d["path"]) for d in diagnostics}
    assert ("skills.empty_description", "projects/billing/harness/skills/broken/SKILL.md") in codes
    assert ("folder.config.unknown_harness_id", "projects/billing/.config.json") in codes
    assert [d for d in diagnostics if d["code"] == "folder.config.unknown_harness_id"][0]["evidence"] \
        == "doc:projects/core/harness/skills/gone/SKILL.md"
    assert not any("deploy" in d["path"] for d in diagnostics)


def test_short_links_resolve_inside_own_project(projects_root):
    for slug in ("billing", "auth", "core"):
        _plain(projects_root, f"projects/{slug}/specs/overview.md", body="## Section\n")
    _plain(projects_root, "projects/crm/guides/setup.md")
    _plain(projects_root, "projects/auth/guides/setup.md")
    _plain(projects_root, "projects/billing/specs/api.md",
           body="[[overview#Section]] [[overview#Missing]] [[setup]]")
    _plain(projects_root, "projects/crm/notes/n.md", body="[[overview]]")
    diagnostics = json.loads(_run(projects_root, "validate").output)["diagnostics"]
    anchors = [d for d in diagnostics if d["code"] == "markdown.anchor_not_found"]
    # Без сужения [[overview#…]] неоднозначна и якорь не проверялся бы.
    assert [d["path"] for d in anchors] == ["projects/billing/specs/api.md"]
    assert "Missing" in anchors[0]["message"]
    _json(_run(projects_root, "project", "use", "billing", "--apply"))
    links = _json(_run(projects_root, "docs", "links", "--within", "projects/billing", "--limit", "100"))
    assert links["result"]["items"] == []  # [[setup]] неоднозначна между проектами, но не битая
    graph = _json(_run(projects_root, "relations", "graph", "--from", "projects/crm/notes/n.md",
                       "--all-projects"))
    assert "projects/core/specs/overview.md" in json.dumps(graph["result"])


def _flat_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-flat")
    (root / "ideas").mkdir()
    (root / "plan").mkdir()
    (root / "ideas" / "a.md").write_text(
        "---\ntitle: A\n---\n\n# A\n\nСм. [план](../plan/b.md).\n", encoding="utf-8")
    (root / "plan" / "b.md").write_text("---\ntitle: B\n---\n\n# B\n", encoding="utf-8")
    return root


def test_migrate_flat_moves_files_and_keeps_links_valid(tmp_path, monkeypatch):
    """Plan task 17 step 1, aligned with the review-first batch contract (apply needs --if-hash)."""
    root = _flat_root(tmp_path, monkeypatch)
    preview = _run(root, "project", "migrate-flat", "--into", "billing")
    assert preview.exit_code == 0, preview.output
    envelope = json.loads(preview.output)
    report = envelope["data"]["result"]
    assert (root / "ideas" / "a.md").exists() and report["applied"] is False
    assert report["moves_total"] == 2 and report["rewritten_links"] == 0 and report["skipped"] == []
    assert report["moves"] == [{"from": "ideas/a.md", "to": "projects/billing/ideas/a.md"},
                               {"from": "plan/b.md", "to": "projects/billing/plan/b.md"}]
    assert "core_convention" not in report
    assert envelope["next_actions"][0]["argv"][-5:] == ["--into", "billing", "--apply", "--if-hash",
                                                         report["plan_hash"]]

    refused = _run(root, "project", "migrate-flat", "--into", "billing", "--apply")
    assert _error(refused) == "usage.error" and refused.exception.exit_code == 2
    assert (root / "ideas" / "a.md").exists()

    applied = _run(root, "project", "migrate-flat", "--into", "billing", "--apply", "--if-hash", report["plan_hash"])
    assert applied.exit_code == 0, applied.output
    out = json.loads(applied.output)
    assert out["data"]["result"]["committed"] is True
    assert [action["argv"][-3:] for action in out["next_actions"]] == [
        ["use", "billing", "--apply"], [str(root), "validate", "--all"]]
    moved = root / "projects" / "billing" / "ideas" / "a.md"
    assert moved.is_file()
    assert "../plan/b.md" in moved.read_text(encoding="utf-8")
    assert (root / "projects" / "billing" / "plan" / "b.md").is_file()
    assert not (root / "ideas").exists()

    validate = _run(root, "validate", "--all")
    envelope = json.loads(validate.output)
    assert envelope["data"]["result"]["datasets"][0]["diagnostic_count"] == 0
    assert _json(_run(root, "project", "show"))["result"]["layout"] == "projects"


def test_migrate_flat_extract_core_and_stale_hash(tmp_path, monkeypatch):
    root = _flat_root(tmp_path, monkeypatch)
    (root / "guides").mkdir()
    (root / "guides" / "g.md").write_text("---\ntitle: G\n---\n\n# G\n\n[a](../ideas/a.md)\n", encoding="utf-8")
    report = _json(_run(root, "project", "migrate-flat", "--into", "billing", "--extract-core"))["result"]
    assert report["sections"]["guides"] == "projects/core/guides" and "core_convention" in report
    assert _error(_run(root, "project", "migrate-flat", "--into", "billing", "--if-hash", "0" * 64)) \
        == "write.hash_mismatch"
    assert _error(_run(root, "project", "migrate-flat", "--into", "billing", "--extract-core", "--apply",
                       "--if-hash", "0" * 64)) == "write.hash_mismatch"
    same = _json(_run(root, "project", "migrate-flat", "--into", "billing", "--extract-core",
                      "--if-hash", report["plan_hash"]))["result"]
    assert same["plan_hash"] == report["plan_hash"] and (root / "guides" / "g.md").exists()
    assert _error(_run(root, "project", "migrate-flat", "--into", "core")) == "project.core_protected"


def test_dod_scenario_flat_to_projects_end_to_end(tmp_path, monkeypatch):
    """Plan DoD: migrate-flat → project init → use billing auth → grouped search → docs new →
    records create → skills tree cascade → change open, then the dataset stays valid."""
    root = _flat_root(tmp_path, monkeypatch)
    _skill(root, "skills", "deploy", "Shared deploy skill.")
    preview = _json(_run(root, "project", "migrate-flat", "--into", "billing", "--extract-core"))["result"]
    _json(_run(root, "project", "migrate-flat", "--into", "billing", "--extract-core", "--apply",
               "--if-hash", preview["plan_hash"]))
    assert (root / "projects/core/harness/skills/deploy/SKILL.md").is_file()
    init = _json(_run(root, "project", "init", "auth"))["result"]
    _json(_run(root, "project", "init", "auth", "--apply", "--if-hash", init["plan_hash"]))
    _skill(root, "projects/auth/harness/skills", "deploy", "Auth deploy skill.")
    _plain(root, "projects/auth/notes/retry.md", "retry policy")
    _plain(root, "projects/billing/notes/retry.md", "retry billing")
    _json(_run(root, "project", "use", "billing", "auth", "--apply"))
    shown = _json(_run(root, "project", "show"))["result"]
    assert shown["focus_project"] == "billing" and shown["active_projects"] == ["billing", "auth", "core"]
    found = _json(_run(root, "docs", "search", "--query", "retry"))["result"]
    assert [group["project"] for group in found["groups"]] == ["billing", "auth"]
    new = _json(_run(root, "docs", "new", "--doc-type", "note", "--title", "Plan", "--apply"))["result"]
    assert new["path"].startswith("projects/billing/")
    payload = tmp_path / "note.json"
    payload.write_text(json.dumps({"schema_version": 1, "record_id": "note:0001", "entity_type": "note",
                                   "title": "Note"}), encoding="utf-8")
    record = _json(_run(root, "records", "create", "--entity-type", "note", "--input-file", str(payload),
                        "--apply"))["result"]
    assert record["record_id"] == "note:billing-0001" and record["created"].startswith("projects/billing/")
    tree = _json(_run(root, "skills", "tree", "--limit", "100"))
    deploy = [item for item in tree["result"]["skills"] if item["name"] == "deploy"]
    assert [item["project"] for item in deploy] == ["auth", "core"]
    assert deploy[1]["shadowed_by"] == "projects/auth/harness/skills/deploy"
    change = _json(_run(root, "change", "open", "--title", "Fix billing", "--apply"))["result"]
    assert change["path"] == "projects/billing/changes/billing-fix-billing/change.json"
    assert _error(_run(root, "project", "migrate-flat", "--into", "billing")) == "layout.already_projects"
    validate = json.loads(_run(root, "validate", "--all").output)
    assert [d for d in validate["diagnostics"] if d["severity"] == "error"] == []


def test_skills_tree_depth_and_sections_count_from_project_vault(projects_root):
    """bug-skills-tree-project-layers-depth: the projects/<slug>/harness/skills prefix spends neither depth nor the section count."""
    vault = "projects/core/harness/skills"
    _skill(projects_root, vault, "top")
    _skill(projects_root, f"{vault}/process", "plan")
    _skill(projects_root, f"{vault}/process/bmad/deep", "wave")
    _skill(projects_root, f"{vault}/coding/git", "commit")
    out = _json(_run(projects_root, "skills", "tree", "--project", "core", "--view", "flat", "--limit", "100"))
    assert out["meta"]["total"] == 4
    assert out["result"]["counts"] == {"skills": 4, "sections": 2, "muted": 0}
    assert sorted(item["name"] for item in out["result"]["items"]) == ["commit", "plan", "top", "wave"]
    # The same vault as a flat dataset vault gives the same slice.
    flat = _json(_run(projects_root, "skills", "tree", "--vault", vault, "--view", "flat", "--limit", "100"))
    assert flat["meta"]["total"] == 4 and flat["result"]["counts"] == out["result"]["counts"]
    # Depth counts from the vault: depth 2 shows top and process/plan, like the flat vault does.
    shallow = _json(_run(projects_root, "skills", "tree", "--project", "core", "--view", "flat",
                         "--max-depth", "2", "--limit", "100"))
    assert sorted(item["name"] for item in shallow["result"]["items"]) == ["plan", "top"]
    flat_shallow = _json(_run(projects_root, "skills", "tree", "--vault", vault, "--view", "flat",
                              "--max-depth", "2", "--limit", "100"))
    assert sorted(item["name"] for item in flat_shallow["result"]["items"]) == ["plan", "top"]
    # A within inside the vault needs no shift.
    inner = _json(_run(projects_root, "skills", "tree", "--project", "core", "--view", "flat",
                       "--within", f"{vault}/process", "--max-depth", "1", "--limit", "100"))
    assert [item["name"] for item in inner["result"]["items"]] == ["plan"]
