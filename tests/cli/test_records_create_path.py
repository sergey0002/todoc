"""Plan dev-lifecycle-flow, task 1: ``records create --path`` places a record in a domain folder."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset


def write(root, rel, value):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), encoding="utf-8")


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


def code(result):
    assert result.exit_code != 0, result.output
    if result.stdout:
        return json.loads(result.stdout)["diagnostics"][0]["code"]
    return result.exception.code


NOTE = {"schema_version": 1, "record_id": "note:a", "entity_type": "note", "title": "Заметка А"}


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    for name in ("TODOC_PROJECT", "TODOC_PROJECTS"):
        monkeypatch.delenv(name, raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-create-path")
    write(tmp_path, "note.json", NOTE)
    write(root, "plan/x/existing.json", {**NOTE, "record_id": "note:existing"})
    return root


def create(root, *extra, record=None):  # the input file lives outside DATA_ROOT
    return run(root, "records", "create", "--entity-type", "note", "--input-file",
               str(root.parent / "note.json") if record is None else record, *extra)


def test_path_places_record_in_domain_folder(root):
    preview = body(create(root, "--path", "plan/x/tasks/a.json"))["data"]["result"]
    assert preview["preview"] is True and preview["plan"]["target_path"] == "plan/x/tasks/a.json"
    assert code(create(root, "--path", "plan/x/tasks/a.json", "--apply", "--if-hash", "stale")) \
        == "write.hash_mismatch"
    created = body(create(root, "--path", "plan/x/tasks/a.json", "--apply", "--if-hash", preview["plan_hash"]))
    assert created["data"]["result"]["created"] == "plan/x/tasks/a.json"
    assert json.loads((root / "plan/x/tasks/a.json").read_text(encoding="utf-8"))["record_id"] == "note:a"
    listed = body(run(root, "records", "list", "--within", "plan/x/tasks"))["data"]["result"]["items"]
    assert [item["record_id"] for item in listed] == ["note:a"]


def test_without_path_keeps_template(root):
    preview = body(create(root))["data"]["result"]
    assert preview["plan"]["target_path"] != "plan/x/tasks/a.json"
    assert not preview["plan"]["target_path"].startswith("plan/")


@pytest.mark.parametrize("path, expected", [
    ("plan/x/tasks/a.md", "usage.error"),
    ("../outside.json", "docs.invalid_scope"),
    ("/abs/a.json", "docs.invalid_scope"),
    ("plan/x/existing.json", "record.target_exists"),
    (".todoc/a.json", "write.path_ignored"),
])
def test_path_refusals(root, path, expected):
    assert code(create(root, "--path", path)) == expected


def test_path_inside_focus_project(root):
    for slug in ("core", "billing"):
        write(root, f"projects/{slug}/.config.json", {"schema_version": 1, "title": slug.title()})
    preview = body(create(root, "--path", "plan/x/tasks/a.json", "--project", "billing", "--no-core"))
    assert preview["data"]["result"]["plan"]["target_path"] == "projects/billing/plan/x/tasks/a.json"
