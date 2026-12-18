# tests/cli/test_plan_report_cli.py — план plan-report-command, задача 2:
# контракт команды `todoc plan report`: окно, группы, прогресс, курсор, ошибки, read-only.
import json
from pathlib import Path
from shutil import copyfile

from click.testing import CliRunner
from importlib.resources import files
from jsonschema import Draft202012Validator

from todoc.cli import cli
from todoc.config import init_dataset

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
V2_SCHEMA = json.loads(files("todoc").joinpath("data", "output", "envelope-v2.json").read_text(encoding="utf-8"))


def _doc(path, doc_type, status, body, updated="2026-12-16"):
    return (f'---\nid: doc:{path}\ntitle: "{path}"\ndoc_type: {doc_type}\nlang: ru\n'
            f"updated: {updated}\nstatus: {status}\n---\n\n# {path}\n\n{body}\n")


def _projects_dataset(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "ds"
    init_dataset(root, dataset_id="dataset-report")
    for name in ("plan", "idea", "after_plan"):
        target = root / ".todoc" / "doc_types" / name
        target.mkdir(parents=True, exist_ok=True)
        copyfile(DEMO_TYPES / name / "type.json", target / "type.json")
    for slug in ("p1", "p2"):
        (root / "projects" / slug).mkdir(parents=True)
        (root / "projects" / slug / ".config.json").write_text(
            json.dumps({"schema_version": 1, "title": slug}), encoding="utf-8")
    (root / "projects" / "p1" / "plan").mkdir()
    (root / "projects" / "p2" / "plan").mkdir()
    (root / "projects" / "p1" / "plan" / "a.md").write_text(
        _doc("projects/p1/plan/a.md", "plan", "active",
             "## Задача 1: сделать\n- [x] Шаг 1\n- [ ] Шаг 2\n"), encoding="utf-8")
    (root / "projects" / "p1" / "ideas").mkdir()
    (root / "projects" / "p1" / "ideas" / "i.md").write_text(
        _doc("projects/p1/ideas/i.md", "idea", "captured", "## Суть\nИдея без чекбоксов\n", updated="2026-12-15"),
        encoding="utf-8")
    (root / "projects" / "p2" / "plan" / "done.md").write_text(
        _doc("projects/p2/plan/done.md", "plan", "done", "## Задача 1\n- [x] Шаг 1\n"), encoding="utf-8")
    return root


def _flat_dataset(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "flat"
    init_dataset(root, dataset_id="dataset-flat")
    for name in ("plan", "idea", "after_plan"):
        target = root / ".todoc" / "doc_types" / name
        target.mkdir(parents=True, exist_ok=True)
        copyfile(DEMO_TYPES / name / "type.json", target / "type.json")
    (root / "plan").mkdir()
    (root / "plan" / "a.md").write_text(
        _doc("plan/a.md", "plan", "active", "## Задача 1\n- [x] Шаг 1\n- [ ] Шаг 2\n"), encoding="utf-8")
    return root


def _sources(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def _report(root, *args):
    result = CliRunner().invoke(cli, ["plan", "report", "--root", str(root), *args])
    body = json.loads(result.stdout)
    Draft202012Validator(V2_SCHEMA).validate(body)
    return result.exit_code, body


def test_plan_report_json_groups_progress_and_read_only(tmp_path, monkeypatch):
    root = _projects_dataset(tmp_path, monkeypatch)
    before = _sources(root)
    code, body = _report(root, "--all-projects")
    assert code == 0 and body["ok"] is True and body["schema_version"] == 2
    assert body["data"]["meta"]["scope"]["all_projects"] is True
    result = body["data"]["result"]
    assert [group["project"] for group in result["groups"]] == ["p1"]
    assert [item["path"] for item in result["items"]] == [
        "projects/p1/ideas/i.md", "projects/p1/plan/a.md"]
    item = result["items"][1]
    assert item["title"] and item["updated"] == "2026-12-16" and item["project"] == "p1"
    assert item["steps_done"] == 1 and item["steps_total"] == 2 and item["progress_percent"] == 50
    assert item["next_step"] == "Задача 1: сделать: Шаг 2"
    idea = result["items"][0]
    assert idea["updated"] == "2026-12-15" and idea["progress_percent"] is None and idea["next_step"] is None
    assert _sources(root) == before


def test_plan_report_default_window_phase_type_and_flat_layout(tmp_path, monkeypatch):
    root = _projects_dataset(tmp_path, monkeypatch)
    code, body = _report(root)
    assert code == 0
    assert body["data"]["result"]["items"] == [] and body["data"]["result"]["groups"] == []
    code, done = _report(root, "--phase", "done", "--all-projects")
    assert code == 0 and [i["path"] for i in done["data"]["result"]["items"]] == [
        "projects/p2/plan/done.md"]
    assert done["data"]["result"]["phases"] == ["done"]
    code, ideas = _report(root, "--doc-type", "idea", "--all-projects")
    assert code == 0 and [i["path"] for i in ideas["data"]["result"]["items"]] == [
        "projects/p1/ideas/i.md"]
    assert ideas["data"]["result"]["types"] == ["idea"]
    flat = _flat_dataset(tmp_path, monkeypatch)
    code, flat_body = _report(flat)
    assert code == 0
    flat_result = flat_body["data"]["result"]
    assert "groups" not in flat_result
    assert flat_result["items"][0]["project"] is None
    assert flat_result["items"][0]["progress_percent"] == 50
    assert flat_body["data"]["meta"]["scope"] == {"dataset_id": "dataset-flat"}


def test_plan_report_scope_cursor_and_errors(tmp_path, monkeypatch):
    root = _projects_dataset(tmp_path, monkeypatch)
    code, body = _report(root, "--project", "p1")
    assert code == 0 and [g["project"] for g in body["data"]["result"]["groups"]] == ["p1"]
    code, first = _report(root, "--all-projects", "--limit", "1")
    assert code == 0 and first["data"]["meta"]["truncated"] is True
    cursor = first["data"]["meta"]["next_cursor"]
    code, second = _report(root, "--all-projects", "--limit", "1", "--cursor", cursor)
    assert code == 0 and len(second["data"]["result"]["items"]) == 1
    code, bad_cursor = _report(root, "--project", "p1", "--limit", "1", "--cursor", cursor)
    assert code == 2 and bad_cursor["diagnostics"][0]["code"] == "cursor.invalid"
    code, bad_phase = _report(root, "--phase", "closed", "--all-projects")
    assert code == 2 and bad_phase["diagnostics"][0]["code"] == "usage.unknown_value"
    code, bad_type = _report(root, "--doc-type", "ghost", "--all-projects")
    assert code == 2 and bad_type["diagnostics"][0]["code"] == "docs.unknown_type"
    code, bad_project = _report(root, "--project", "ghost")
    assert code != 0 and bad_project["diagnostics"][0]["code"] == "project.not_found"


def test_plan_report_markdown_table_warning_and_help(tmp_path, monkeypatch):
    root = _projects_dataset(tmp_path, monkeypatch)
    (root / "projects" / "p1" / "plan" / "odd.md").write_text(
        _doc("projects/p1/plan/odd.md", "plan", "draft", "## Задача 1\n- [ ] Шаг\n"), encoding="utf-8")
    code, body = _report(root, "--all-projects")
    assert code == 0 and [d["code"] for d in body["diagnostics"]] == ["portfolio.unmapped_status"]
    markdown = CliRunner().invoke(cli, ["plan", "report", "--root", str(root), "--all-projects",
                                        "--output", "markdown"])
    assert markdown.exit_code == 0 and "## p1" in markdown.stdout and "next_step" in markdown.stdout
    table = CliRunner().invoke(cli, ["plan", "report", "--root", str(root), "--all-projects",
                                     "--output", "table"])
    assert table.exit_code == 0 and "| id | path |" in table.stdout
    help_result = CliRunner().invoke(cli, ["plan", "report", "--help"])
    assert help_result.exit_code == 0
    assert all(flag in help_result.stdout for flag in ("--project", "--all-projects", "--phase", "--doc-type"))
    portfolio = CliRunner().invoke(cli, ["plan", "portfolio", "--root", str(root)])
    assert portfolio.exit_code == 0
    assert set(json.loads(portfolio.stdout)["data"]["result"]) == {
        "types", "counts", "items", "coverage", "file_collisions", "done_collisions",
        "wave_cards_lint", "ready_waves"}
