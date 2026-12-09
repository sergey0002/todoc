"""Multi-project geometry, layout and the EffectiveScope resolver (plan tasks 1, 4, 6)."""
import json

import pytest

from todoc.application.project_scope import (EffectiveScope, dataset_layout, group_by_project, list_projects,
                                             parse_projects, plan_scope_change, project_of, project_rank,
                                             project_relative, resolve_scope, scope_allows, scope_meta)
from todoc.application.state import load_state, set_var, set_vars
from todoc.domain.projects import is_valid_slug
from todoc.errors import AccessError, ValidationError


@pytest.fixture(autouse=True)
def _state_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))


def _layout(root, slugs=("core", "billing", "auth", "crm")):
    for slug in slugs:
        (root / "projects" / slug).mkdir(parents=True, exist_ok=True)


# --- task 1: geometry ----------------------------------------------------------


def test_project_of_reads_first_segment_after_projects():
    assert project_of("projects/billing/specs/api.md") == "billing"
    assert project_of("projects/core/harness/rules/x.md") == "core"
    assert project_of("projects/billing") == "billing"
    assert project_of("projects/a/projects/b/x.md") == "a"


def test_project_of_is_none_outside_projects_and_for_container():
    assert project_of("ideas/retry.md") is None
    assert project_of("projects") is None
    assert project_of(".") is None
    assert project_of("") is None


def test_project_relative_and_slugs():
    assert project_relative("projects/billing/specs/api.md") == "specs/api.md"
    assert project_relative("projects/billing") is None
    assert project_relative("specs/api.md") is None
    assert is_valid_slug("crm-2") and not is_valid_slug("Crm") and not is_valid_slug("a--b")
    assert not is_valid_slug("-a") and not is_valid_slug("")


# --- task 4: layout ------------------------------------------------------------


def test_layout_detects_projects_dir(tmp_path):
    (tmp_path / "projects" / "core").mkdir(parents=True)
    assert dataset_layout(tmp_path) == "projects"


def test_layout_defaults_to_legacy_flat(tmp_path):
    (tmp_path / "ideas").mkdir()
    assert dataset_layout(tmp_path) == "legacy_flat"


def test_explicit_dataset_layout_wins(tmp_path):
    (tmp_path / "projects" / "core").mkdir(parents=True)
    (tmp_path / ".todoc").mkdir()
    (tmp_path / ".todoc" / "dataset.json").write_text(
        '{"schema_version": 1, "dataset_id": "d", "layout": "legacy_flat"}', encoding="utf-8")
    assert dataset_layout(tmp_path) == "legacy_flat"
    assert dataset_layout(tmp_path, {"layout": "projects"}) == "projects"
    assert dataset_layout(tmp_path, {"layout": "weird"}) == "projects"  # unknown value: detection


def test_layout_survives_broken_dataset_json(tmp_path):
    (tmp_path / ".todoc").mkdir()
    (tmp_path / ".todoc" / "dataset.json").write_text("{", encoding="utf-8")
    assert dataset_layout(tmp_path) == "legacy_flat"


def test_list_projects_skips_files_symlinks_and_bad_slugs(tmp_path):
    assert list_projects(tmp_path) == ()
    _layout(tmp_path, ("core", "billing"))
    (tmp_path / "projects" / "README.md").write_text("x", encoding="utf-8")
    (tmp_path / "projects" / "Bad_Name").mkdir()
    (tmp_path / "projects" / "link").symlink_to(tmp_path / "projects" / "core")
    assert list_projects(tmp_path) == ("billing", "core")


# --- task 6: resolver ----------------------------------------------------------


def test_parse_projects():
    assert parse_projects(" a | b ||a| ") == ("a", "b")
    assert parse_projects("") == ()
    with pytest.raises(ValidationError) as err:
        parse_projects("ok|Not_Ok")
    assert err.value.code == "project.invalid_slug"


def test_default_scope_is_core_only(tmp_path):
    _layout(tmp_path)
    scope = resolve_scope(tmp_path, "ds", env={})
    assert scope.layout == "projects"
    assert scope.focus_project is None
    assert scope.active_projects == ("core",)
    assert scope.source == "default"


def test_default_scope_without_core_is_empty(tmp_path):
    _layout(tmp_path, ("billing",))
    assert resolve_scope(tmp_path, "ds", env={}).active_projects == ()


def test_state_scope_and_focus(tmp_path):
    _layout(tmp_path)
    set_var("ds", "context.current_project", "billing")
    set_var("ds", "context.projects", "core|billing|auth")
    scope = resolve_scope(tmp_path, "ds", env={})
    assert scope.focus_project == "billing"
    assert scope.active_projects == ("billing", "auth", "core")
    assert scope.source == "state"


def test_state_window_without_focus_keeps_focus_empty(tmp_path):
    _layout(tmp_path)
    set_var("ds", "context.projects", "auth|billing")
    scope = resolve_scope(tmp_path, "ds", env={})
    assert scope.focus_project is None
    assert scope.active_projects == ("auth", "billing", "core")


def test_env_overrides_state_and_cli_overrides_env(tmp_path):
    _layout(tmp_path)
    set_var("ds", "context.current_project", "billing")
    env = {"TODOC_PROJECT": "crm", "TODOC_PROJECTS": "crm|auth"}
    assert resolve_scope(tmp_path, "ds", env=env).active_projects == ("crm", "auth", "core")
    assert resolve_scope(tmp_path, "ds", env=env).source == "env"
    scope = resolve_scope(tmp_path, "ds", project="billing", env=env)
    assert scope.focus_project == "billing"
    assert scope.active_projects == ("billing", "core")
    assert scope.source == "cli"


def test_process_environment_is_the_default_env(tmp_path, monkeypatch):
    _layout(tmp_path)
    monkeypatch.setenv("TODOC_PROJECT", "auth")
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    scope = resolve_scope(tmp_path, "ds")
    assert (scope.source, scope.active_projects) == ("env", ("auth", "core"))


def test_core_is_always_last_and_focus_first(tmp_path):
    _layout(tmp_path)
    scope = resolve_scope(tmp_path, "ds", projects="auth|billing", env={})
    assert scope.focus_project == "auth"
    assert scope.active_projects == ("auth", "billing", "core")
    scope = resolve_scope(tmp_path, "ds", projects="core|crm", env={})
    assert scope.focus_project == "crm" and scope.active_projects == ("crm", "core")
    scope = resolve_scope(tmp_path, "ds", projects="core", env={})
    assert scope.focus_project == "core" and scope.active_projects == ("core",)


def test_no_core_and_all_projects(tmp_path):
    _layout(tmp_path)
    assert resolve_scope(tmp_path, "ds", no_core=True, env={}).active_projects == ()
    assert resolve_scope(tmp_path, "ds", project="crm", no_core=True, env={}).active_projects == ("crm",)
    explicit = resolve_scope(tmp_path, "ds", projects="crm|core", no_core=True, env={})
    assert explicit.active_projects == ("crm", "core")  # an explicitly named core stays
    scope = resolve_scope(tmp_path, "ds", all_projects=True, env={})
    assert scope.all_projects is True
    assert scope.active_projects == ("auth", "billing", "crm", "core")
    focused = resolve_scope(tmp_path, "ds", all_projects=True, project="crm", env={})
    assert focused.active_projects == ("crm", "auth", "billing", "core")


def test_all_projects_without_core(tmp_path):
    _layout(tmp_path, ("billing",))
    assert resolve_scope(tmp_path, "ds", all_projects=True, env={}).active_projects == ("billing",)


def test_cli_unknown_project_is_refused(tmp_path):
    _layout(tmp_path)
    with pytest.raises(ValidationError) as err:
        resolve_scope(tmp_path, "ds", projects="billing|ghost", env={})
    assert err.value.code == "project.not_found"


def test_stale_state_and_env_slugs_are_dropped_and_reported(tmp_path):
    _layout(tmp_path)
    set_vars("ds", {"context.current_project": "ghost", "context.projects": "ghost|auth"})
    scope = resolve_scope(tmp_path, "ds", env={})
    assert scope.focus_project is None
    assert scope.active_projects == ("auth", "core")
    assert scope.missing == ("ghost",)
    assert scope_meta(scope)["missing_projects"] == ["ghost"]
    env_scope = resolve_scope(tmp_path, "ds", env={"TODOC_PROJECTS": "gone|crm"})
    assert env_scope.focus_project == "crm" and env_scope.missing == ("gone",)


def test_flat_dataset_ignores_state(tmp_path):
    (tmp_path / "ideas").mkdir()
    set_var("ds", "context.current_project", "billing")
    scope = resolve_scope(tmp_path, "ds", project="billing", env={})
    assert scope == EffectiveScope("legacy_flat", None, (), "default")


def test_scope_allows_legacy_and_projects(tmp_path):
    _layout(tmp_path)
    scope = resolve_scope(tmp_path, "ds", project="billing", env={})
    assert scope_allows(scope, "billing")
    assert not scope_allows(scope, "crm")
    assert not scope_allows(scope, None)
    legacy = EffectiveScope(layout="legacy_flat", focus_project=None, active_projects=(), source="default")
    assert scope_allows(legacy, None)
    everything = resolve_scope(tmp_path, "ds", all_projects=True, env={})
    assert scope_allows(everything, None) and scope_allows(everything, "crm")


def test_rank_groups_and_meta(tmp_path):
    _layout(tmp_path)
    scope = resolve_scope(tmp_path, "ds", projects="billing|auth", env={})
    assert project_rank(scope, "billing") == (0, "")
    assert project_rank(scope, "auth") == (1, "auth")
    assert project_rank(scope, "core") == (2, "core")
    assert project_rank(scope, None) == (3, "")
    items = [{"id": 1, "project": "core"}, {"id": 2, "project": "auth"}, {"id": 3, "project": "billing"},
             {"id": 4, "project": "auth"}, {"id": 5, "project": None}]
    groups = group_by_project(items, scope)
    assert [g["project"] for g in groups] == ["billing", "auth", "core", None]
    assert [i["id"] for i in groups[1]["items"]] == [2, 4] and groups[1]["total"] == 2
    assert group_by_project(items, scope, totals={"auth": 9})[1]["total"] == 9
    assert group_by_project([], scope) == []
    assert scope_meta(scope) == {"layout": "projects", "focus_project": "billing",
                                 "active_projects": ["billing", "auth", "core"], "scope_source": "cli",
                                 "all_projects": False}


# --- task 8: window planning --------------------------------------------------


def test_plan_use_add_focus_remove(tmp_path):
    _layout(tmp_path)
    use = plan_scope_change(tmp_path, "ds", "use", ("billing", "auth"))
    assert use["vars"] == {"context.current_project": "billing", "context.projects": "billing|auth"}
    assert use["active_projects"] == ["billing", "auth", "core"]
    assert load_state("ds")["vars"] == {}  # planning never writes
    set_vars("ds", use["vars"])
    add = plan_scope_change(tmp_path, "ds", "add", ("crm", "auth"))
    assert add["focus_project"] == "billing" and add["vars"]["context.projects"] == "billing|auth|crm"
    focus = plan_scope_change(tmp_path, "ds", "focus", ("crm",))
    assert focus["vars"]["context.current_project"] == "crm"
    assert focus["active_projects"] == ["crm", "billing", "auth", "core"]
    removed = plan_scope_change(tmp_path, "ds", "remove", ("billing",))
    assert removed["focus_project"] == "auth" and removed["vars"]["context.projects"] == "auth"
    set_vars("ds", {"context.current_project": "auth", "context.projects": "auth"})
    emptied = plan_scope_change(tmp_path, "ds", "remove", ("auth",))
    assert emptied["vars"] == {"context.current_project": None, "context.projects": None}
    assert emptied["active_projects"] == ["core"]


def test_plan_add_into_empty_state_sets_focus(tmp_path):
    _layout(tmp_path)
    plan = plan_scope_change(tmp_path, "ds", "add", ("core", "crm"))
    assert plan["focus_project"] == "crm" and plan["vars"]["context.projects"] == "core|crm"
    assert plan_scope_change(tmp_path, "ds", "add", ("core",))["focus_project"] == "core"


def test_plan_focus_outside_window_joins_it(tmp_path):
    _layout(tmp_path)
    set_vars("ds", {"context.projects": "auth"})
    plan = plan_scope_change(tmp_path, "ds", "focus", ("crm",))
    assert plan["vars"] == {"context.current_project": "crm", "context.projects": "auth|crm"}
    assert plan["active_projects"] == ["crm", "auth", "core"]


def test_plan_drops_stale_state_entries(tmp_path):
    _layout(tmp_path)
    set_vars("ds", {"context.current_project": "ghost", "context.projects": "ghost|auth"})
    plan = plan_scope_change(tmp_path, "ds", "add", ("crm",))
    assert plan["vars"] == {"context.current_project": "crm", "context.projects": "auth|crm"}


def test_plan_use_with_related(tmp_path):
    _layout(tmp_path)
    related = {"billing": ["auth", "ghost", "billing"]}
    plain = plan_scope_change(tmp_path, "ds", "use", ("billing",), related=related)
    assert plain["active_projects"] == ["billing", "core"] and plain["not_connected_related"] == ["auth"]
    expanded = plan_scope_change(tmp_path, "ds", "use", ("billing",), related=related, with_related=True)
    assert expanded["active_projects"] == ["billing", "auth", "core"] and expanded["not_connected_related"] == []


@pytest.mark.parametrize(("action", "slugs", "exc", "code"), [
    ("remove", ("core",), AccessError, "project.core_protected"),
    ("use", ("ghost",), ValidationError, "project.not_found"),
    ("use", ("Bad",), ValidationError, "project.invalid_slug"),
    ("use", (" ",), ValidationError, "project.invalid_slug"),
    ("focus", ("billing", "auth"), ValidationError, "project.invalid_slug"),
])
def test_plan_errors(tmp_path, action, slugs, exc, code):
    _layout(tmp_path)
    with pytest.raises(exc) as err:
        plan_scope_change(tmp_path, "ds", action, slugs)
    assert err.value.code == code


def test_plan_refuses_flat_dataset(tmp_path):
    (tmp_path / "ideas").mkdir()
    with pytest.raises(ValidationError) as err:
        plan_scope_change(tmp_path, "ds", "use", ("billing",))
    assert err.value.code == "layout.not_projects"


def test_dataset_context_exposes_layout(tmp_path):
    from todoc.config import init_dataset
    from todoc.service import DatasetContext

    init_dataset(tmp_path / "kb", dataset_id="ds-layout")
    assert DatasetContext(tmp_path / "kb").layout == "legacy_flat"
    (tmp_path / "kb" / "projects" / "core").mkdir(parents=True)
    assert DatasetContext(tmp_path / "kb").layout == "projects"
    dataset = json.loads((tmp_path / "kb" / ".todoc" / "dataset.json").read_text(encoding="utf-8"))
    assert "layout" not in dataset  # detection, not a stored field


def test_plan_keeps_a_focus_missing_from_the_window(tmp_path):
    _layout(tmp_path)
    set_vars("ds", {"context.current_project": "crm"})
    plan = plan_scope_change(tmp_path, "ds", "add", ("auth",))
    assert plan["vars"] == {"context.current_project": "crm", "context.projects": "crm|auth"}
    set_vars("ds", plan["vars"])
    other = plan_scope_change(tmp_path, "ds", "remove", ("auth",))
    assert other["vars"] == {"context.current_project": "crm", "context.projects": "crm"}
    same = plan_scope_change(tmp_path, "ds", "focus", ("auth",))
    assert same["vars"] == {"context.current_project": "auth", "context.projects": "crm|auth"}


def test_plan_rejects_unknown_action(tmp_path):
    _layout(tmp_path)
    with pytest.raises(ValueError):
        plan_scope_change(tmp_path, "ds", "drop", ("auth",))


def test_write_window_rules():
    from todoc.application.project_scope import (armed_write_scope, check_write_paths, ensure_writable,
                                                 resolve_new_path)

    flat = EffectiveScope("legacy_flat", None, (), "default")
    assert resolve_new_path(flat, "inbox/a.md") == "inbox/a.md"
    ensure_writable(flat, "inbox/a.md")
    scope = EffectiveScope("projects", "billing", ("billing", "core"), "state")
    assert resolve_new_path(scope, "ideas/a.md") == "projects/billing/ideas/a.md"
    assert resolve_new_path(scope, "projects/core/a.md") == "projects/core/a.md"
    ensure_writable(scope, "projects/core/a.md", explicit_core=True)
    for path, code in (("HOME.md", "project.outside_projects"), ("projects/core/a.md", "project.core_readonly"),
                       ("projects/crm/a.md", "project.out_of_scope")):
        with pytest.raises(AccessError) as caught:
            ensure_writable(scope, path)
        assert caught.value.code == code
    check_write_paths(["projects/crm/a.md"])  # unarmed: no project check
    with armed_write_scope(lambda: (scope, False)):
        check_write_paths(["projects/billing/a.md"])
        with pytest.raises(AccessError):
            check_write_paths(["projects/crm/a.md"])
    with armed_write_scope(lambda: None):
        check_write_paths(["projects/crm/a.md"])


def test_namespace_record_id_adds_project_once():
    from todoc.application.project_scope import namespace_record_id, new_record_project, place_in_project

    assert namespace_record_id("task:0001", "billing") == "task:billing-0001"
    assert namespace_record_id("flow:login", "auth") == "flow:auth-login"
    assert namespace_record_id("task:billing-0001", "billing") == "task:billing-0001"
    assert namespace_record_id("note:2026:11", "crm") == "note:crm-2026:11"
    assert namespace_record_id("bare", "crm") == "crm-bare"
    assert namespace_record_id("task:0001", None) == "task:0001"
    assert place_in_project("tasks/a.json", "billing") == "projects/billing/tasks/a.json"
    assert place_in_project("projects/auth/a.json", "billing") == "projects/auth/a.json"
    assert place_in_project("tasks/a.json", None) == "tasks/a.json"
    assert new_record_project(EffectiveScope("legacy_flat", None, (), "default")) is None
    assert new_record_project(EffectiveScope("projects", "billing", ("billing",), "cli")) == "billing"
    for scope, code in ((EffectiveScope("projects", None, ("core",), "default"), "project.not_selected"),
                        (EffectiveScope("projects", "billing", ("billing",), "cli", True),
                         "project.all_projects_readonly")):
        with pytest.raises((AccessError, ValidationError)) as caught:
            new_record_project(scope)
        assert caught.value.code == code


def test_scoped_link_candidates_prefers_own_project_then_core():
    from todoc.application.project_scope import scoped_link_candidates

    candidates = ["projects/billing/specs/overview.md", "projects/auth/specs/overview.md",
                  "projects/core/specs/overview.md"]
    assert scoped_link_candidates("projects/billing/specs/api.md", candidates) == [
        "projects/billing/specs/overview.md"]
    assert scoped_link_candidates("projects/crm/a.md", candidates) == ["projects/core/specs/overview.md"]
    other = ["projects/auth/guides/setup.md", "projects/crm/guides/setup.md"]
    assert scoped_link_candidates("projects/billing/specs/api.md", other) == other
    assert scoped_link_candidates("notes/c.md", ["notes/a.md", "notes/b.md"]) == ["notes/a.md", "notes/b.md"]


def test_document_origin_sees_record_mirrors_inside_projects():
    """bug-record-mirrors-in-projects-counted-as-documents: JSON mirrors under projects/<slug>/records/ are records, not authored documents."""
    from todoc.application.documents import document_origin

    assert document_origin({"format": "json", "path": "records/documents/a.json"}) == "record"
    assert document_origin({"format": "json", "path": "projects/todoc/records/documents/a.json"}) == "record"
    assert document_origin({"format": "json", "path": "projects/todoc/plan/a.json"}) == "document"
    assert document_origin({"format": "markdown", "path": "projects/todoc/records/a.md"}) == "document"
    assert document_origin({"format": "json", "path": "projects/records/a.json"}) == "document"
