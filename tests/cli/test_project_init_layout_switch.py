"""bug-project-init-flat-layout-hides-corpus: the first project of a flat dataset switches the layout — preview warns, apply needs consent."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError


@pytest.fixture()
def flat_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-flat")
    (root / "notes").mkdir()
    for name in ("a", "b"):
        (root / "notes" / f"{name}.md").write_text(f"---\ntitle: {name}\n---\n\n# {name}\n", encoding="utf-8")
    (root / "README.md").write_text("---\ntitle: R\n---\n\n# R\n", encoding="utf-8")
    return root


def _invoke(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), "project", "init", *args])


def _envelope(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.output)


def test_preview_warns_about_layout_switch(flat_root):
    env = _envelope(_invoke(flat_root, "todoc"))
    switch = env["data"]["result"]["layout_switch"]
    assert switch["from"] == "legacy_flat" and switch["to"] == "projects"
    assert switch["entries_outside"] == ["README.md", "notes"]
    assert switch["documents_outside"] == 3
    assert [d["code"] for d in env["diagnostics"]] == ["project.layout_switch"]
    assert env["diagnostics"][0]["severity"] == "warning"
    assert [item["code"] for item in env["guidance"]["items"]] == ["project.layout_switch"]
    argvs = [action["argv"] for action in env["next_actions"]]
    assert argvs[0][-4:] == ["project", "migrate-flat", "--into", "todoc"]
    assert argvs[1][-1] == "--allow-layout-switch"
    assert not (flat_root / "projects").exists()


def test_apply_without_consent_is_refused_and_writes_nothing(flat_root):
    plan_hash = _envelope(_invoke(flat_root, "todoc"))["data"]["result"]["plan_hash"]
    result = _invoke(flat_root, "todoc", "--apply", "--if-hash", plan_hash)
    assert result.exit_code != 0
    assert isinstance(result.exception, TodocError) and result.exception.code == "project.layout_switch"
    assert not (flat_root / "projects").exists()


def test_apply_with_consent_switches_layout(flat_root):
    plan_hash = _envelope(_invoke(flat_root, "todoc"))["data"]["result"]["plan_hash"]
    env = _envelope(_invoke(flat_root, "todoc", "--apply", "--if-hash", plan_hash, "--allow-layout-switch"))
    assert env["data"]["result"]["applied"] is True
    assert (flat_root / "projects" / "todoc" / ".config.json").is_file()
    # The second project no longer switches anything.
    again = _envelope(_invoke(flat_root, "crm"))
    assert again["data"]["result"]["layout_switch"] is None and again["diagnostics"] == []


def test_no_switch_without_data_or_with_declared_layout(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    empty = tmp_path / "empty"
    empty.mkdir()
    init_dataset(empty, dataset_id="dataset-empty")
    env = _envelope(_invoke(empty, "todoc"))
    assert env["data"]["result"]["layout_switch"] is None and env["diagnostics"] == []
    declared = tmp_path / "declared"
    declared.mkdir()
    init_dataset(declared, dataset_id="dataset-declared")
    (declared / "n.md").write_text("---\ntitle: N\n---\n\n# N\n", encoding="utf-8")
    dataset_json = declared / ".todoc" / "dataset.json"
    dataset = json.loads(dataset_json.read_text(encoding="utf-8"))
    dataset["layout"] = "legacy_flat"
    dataset_json.write_text(json.dumps(dataset), encoding="utf-8")
    assert _envelope(_invoke(declared, "todoc"))["data"]["result"]["layout_switch"] is None
