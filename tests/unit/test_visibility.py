"""Plan toggleable-rules, task 1: the disabled-item rule and the shared flags."""
from __future__ import annotations

import click
import pytest
from click.testing import CliRunner

from todoc.application.folder_config import FolderConfig
from todoc.application.visibility import (DISABLED_MODES, disabled_folders, disabled_mode,
                                          disabled_reason_for_path, disabled_reason_for_record, select)
from todoc.cli import _disabled_mode, disabled_options


@pytest.mark.parametrize("path", ["skills/!old/SKILL.md", "!top/a.md", "a/b/c/!deep", "a/b/!c/d/e.md"])
def test_mute_segment_at_any_depth(path: str) -> None:
    assert disabled_reason_for_path(path) == "mute"


def test_plain_path_and_bang_inside_name_are_enabled() -> None:
    assert disabled_reason_for_path("skills/coding/git/SKILL.md") is None
    assert disabled_reason_for_path("notes/why-not!.md") is None


def test_folder_covers_itself_and_subfolders_only() -> None:
    folders = {"skills/legacy"}
    assert disabled_reason_for_path("skills/legacy", disabled_folders=folders) == "folder"
    assert disabled_reason_for_path("skills/legacy/a/SKILL.md", disabled_folders=folders) == "folder"
    assert disabled_reason_for_path("skills/legacy-two/SKILL.md", disabled_folders=folders) is None
    assert disabled_reason_for_path("skills/leg", disabled_folders=folders) is None


def test_profile_skill_dirs_and_reason_order() -> None:
    dirs = {"skills/coding/git"}
    assert disabled_reason_for_path("skills/coding/git/SKILL.md", disabled_skill_dirs=dirs) == "profile"
    assert disabled_reason_for_path("skills/coding/gitx/SKILL.md", disabled_skill_dirs=dirs) is None
    assert disabled_reason_for_path("skills/coding/git/SKILL.md", disabled_folders={"skills"},
                                    disabled_skill_dirs=dirs) == "folder"
    assert disabled_reason_for_path("skills/!coding/git/SKILL.md", disabled_folders={"skills"}) == "mute"


FLOW = {"toggle_field": "enabled"}


@pytest.mark.parametrize(("descriptor", "data", "expected"), [
    (FLOW, {"enabled": False}, "field"),
    (FLOW, {"enabled": True}, None),
    (FLOW, {}, None),
    (FLOW, {"enabled": 0}, None),
    ({}, {"enabled": False}, None),
    (None, {"enabled": False}, None),
    ({"toggle_field": 7}, {"enabled": False}, None),
])
def test_toggle_field(descriptor, data, expected) -> None:
    record = {"path": "records/agent_flows/a.json", "data": data}
    assert disabled_reason_for_record(record, descriptor) == expected


def test_record_path_marks_win_over_field_and_missing_data_is_enabled() -> None:
    record = {"path": "records/!old/a.json", "data": {"enabled": True}}
    assert disabled_reason_for_record(record, FLOW) == "mute"
    folder = {"path": "records/off/a.json", "data": {"enabled": True}}
    assert disabled_reason_for_record(folder, FLOW, disabled_folders={"records/off"}) == "folder"
    assert disabled_reason_for_record({"path": "records/a.json"}, FLOW) is None
    assert disabled_reason_for_record({"path": "records/a.json", "data": [1]}, FLOW) is None


def test_disabled_folders_from_passports() -> None:
    configs = {"a": FolderConfig(path="a", title="A", enabled=False),
               "b": FolderConfig(path="b", title="B")}
    assert disabled_folders(configs) == {"a"}


ITEMS = [{"path": "a.md"}, {"path": "!b.md"}, {"path": "c.md"}]


def reason(item):
    return disabled_reason_for_path(item["path"])


def test_select_modes() -> None:
    assert DISABLED_MODES == ("hide", "include", "only")
    assert select(ITEMS, "hide", reason) == ([{"path": "a.md"}, {"path": "c.md"}], 1)
    included, hidden = select(ITEMS, "include", reason)
    assert hidden == 0
    assert included == [{"path": "a.md"}, {"path": "!b.md", "disabled": True, "disabled_by": "mute"},
                        {"path": "c.md"}]
    assert select(ITEMS, "only", reason) == ([{"path": "!b.md", "disabled": True, "disabled_by": "mute"}], 0)
    assert ITEMS[1] == {"path": "!b.md"}  # the input is not mutated


def test_disabled_mode_of_flags() -> None:
    assert disabled_mode(False, False) == "hide"
    assert disabled_mode(True, False) == "include"
    assert disabled_mode(False, True) == "only"


@click.command()
@disabled_options
def probe() -> None:
    click.echo(_disabled_mode())


@pytest.mark.parametrize(("args", "expected"), [
    ([], "hide"), (["--include-disabled"], "include"), (["--disabled-only"], "only"),
])
def test_decorator_sets_mode(args, expected) -> None:
    result = CliRunner().invoke(probe, args)
    assert result.exit_code == 0
    assert result.output.strip() == expected


def test_decorator_rejects_both_flags() -> None:
    result = CliRunner().invoke(probe, ["--include-disabled", "--disabled-only"])
    assert result.exit_code == 2
    assert "mutually exclusive" in result.output


def test_mode_defaults_to_hide_outside_decorator() -> None:
    @click.command()
    def bare() -> None:
        click.echo(_disabled_mode())

    assert CliRunner().invoke(bare).output.strip() == "hide"


def test_sdk_search_keeps_hiding_muted_documents(tmp_path) -> None:
    from todoc.application.search import search_documents

    for rel in ("!old/a.md", "new/a.md"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("# Деплой\n\nдеплой стенда\n", encoding="utf-8")
    docs = [{"document_id": f"doc:{rel}", "path": rel, "format": "markdown", "status": "ok", "doc_type": "unknown",
             "title": "Деплой"} for rel in ("!old/a.md", "new/a.md")]
    assert [hit.path for hit in search_documents(tmp_path, docs, "деплой")[0]] == ["new/a.md"]
    hits = search_documents(tmp_path, docs, "деплой", disabled_mode="include")[0]
    assert sorted(hit.path for hit in hits) == ["!old/a.md", "new/a.md"]


def test_attach_and_remember_disabled_warnings_dedupe():
    from todoc.cli import (_DISABLED_WARNINGS_KEY, _attach_disabled_warnings, _remember_disabled_warnings)
    from todoc.output.envelope import Envelope

    warning = {"code": "skills.profile_invalid", "severity": "warning", "path": "skills/.skill-manager/profile.json",
               "message": "bad"}
    other = {**warning, "path": "other/.skill-manager/profile.json"}
    _remember_disabled_warnings([warning])  # outside a click context is a no-op

    @click.command()
    def probe() -> None:
        _remember_disabled_warnings([warning, warning])
        _remember_disabled_warnings([warning, other])
        envelope = Envelope(True, {}, diagnostics=[warning])
        _attach_disabled_warnings(envelope)
        click.echo(len(envelope.diagnostics))

    assert CliRunner().invoke(probe, []).output.strip() == "2"
    outside = Envelope(True, {})
    _attach_disabled_warnings(outside)  # no click context: nothing to attach
    assert outside.diagnostics == []
