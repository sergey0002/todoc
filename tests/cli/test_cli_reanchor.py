# tests/cli/test_cli_reanchor.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задачи 8–9 (bug-derived-from-drift-reanchoring): `stale --anchor`, `stale --reanchor`
# и подсказки о дрейфе после `docs status --apply` / `docs edit --apply`.
import json
from pathlib import Path
from shutil import copytree

from click.testing import CliRunner
from jsonschema import Draft202012Validator
from importlib.resources import files
import pytest

from todoc.cli import cli
from todoc.errors import TodocError

DEMO_TYPES = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
V2_SCHEMA = json.loads(files("todoc").joinpath("data", "output", "envelope-v2.json").read_text(encoding="utf-8"))


def _invoke(*args: str):
    """(exit_code, body | None, exception code | None) — ошибки CliRunner приходят исключением."""
    result = CliRunner().invoke(cli, list(args))
    if isinstance(result.exception, TodocError):
        return result.exception.exit_code, None, result.exception.code
    body = json.loads(result.stdout)
    Draft202012Validator(V2_SCHEMA).validate(body)
    return result.exit_code, body, None


def _result(body):
    return body["data"]["result"]


def _dataset(tmp_path: Path, owners: int = 1) -> Path:
    root = tmp_path / "ds"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    for name in ("idea", "plan"):
        copytree(DEMO_TYPES / name, root / ".todoc" / "doc_types" / name)
    (root / "ideas").mkdir()
    (root / "ideas" / "x.md").write_text(
        '---\nid: doc:ideas/x.md\ntitle: "Идея"\ndoc_type: idea\nlang: ru\ncreated: 2020-01-01\n'
        'updated: 2020-01-01\nstatus: captured\n---\n\n# Идея\n\n## Суть\n\nТекст.\n', encoding="utf-8")
    code, body, _ = _invoke("stale", "--root", str(root), "--anchor", "ideas/x.md")
    anchor = _result(body)["anchors"][0]["anchor"]
    (root / "plan").mkdir()
    for index in range(owners):
        name = "x" if index == 0 else f"p{index}"
        (root / "plan" / f"{name}.md").write_text(
            f'---\nid: doc:plan/{name}.md\ntitle: "План"\ndoc_type: plan\nlang: ru\ncreated: 2020-01-01\n'
            f'updated: 2020-01-01\nstatus: active\nderived_from: ["{anchor}"]\n---\n\n# План\n\nТело.\n',
            encoding="utf-8")
    return root


def _stale_count(root: Path, *args: str) -> int:
    code, body, _ = _invoke("stale", "--root", str(root), *args)
    assert code == 0
    return _result(body)["stale"]


def test_report_scenario_status_then_reanchor(tmp_path):
    root = _dataset(tmp_path)
    idea = root / "ideas" / "x.md"
    code, body, _ = _invoke("docs", "status", "--root", str(root), "--id", "doc:ideas/x.md", "--set", "planned")
    code, body, _ = _invoke("docs", "status", "--root", str(root), "--id", "doc:ideas/x.md", "--set", "planned",
                            "--apply", "--if-hash", _result(body)["plan_hash"])
    assert code == 0 and _result(body)["dependents_drifted"] == ["plan/x.md"]
    hint = body["next_actions"][0]["argv"]
    assert hint == ["todoc", "stale", "--root", str(root), "--reanchor", "plan/x.md"]
    assert body["next_actions"][-1]["argv"][-3:] == ["--root", str(root), "--all"]
    assert _stale_count(root) == 1
    owner = root / "plan" / "x.md"
    before, idea_after_status = owner.read_bytes(), idea.read_bytes()
    code, preview, _ = _invoke(*hint[1:])
    result = _result(preview)
    assert code == 0 and result["applied"] is False and len(result["changes"]) == 1
    assert result["unresolved"] == [] and owner.read_bytes() == before
    assert preview["next_actions"][0]["argv"][-3:] == ["--apply", "--if-hash", result["expected_hash"]]
    code, applied, _ = _invoke(*preview["next_actions"][0]["argv"][1:])
    assert code == 0 and _result(applied)["applied"] is True
    assert applied["next_actions"][0]["argv"][-2:] == ["--path", "plan/x.md"]
    assert _stale_count(root, "--path", "plan/x.md") == 0
    assert idea.read_bytes() == idea_after_status
    text = owner.read_text(encoding="utf-8")
    assert result["changes"][0]["new"] in text and "updated: 2020-01-01" not in text
    assert text.endswith("# План\n\nТело.\n")
    code, anchors, _ = _invoke("stale", "--root", str(root), "--anchor", "ideas/x.md")
    assert _result(anchors)["anchors"][0]["anchor"] == result["changes"][0]["new"]
    code, log, _ = _invoke("log", "--root", str(root), "--path", "plan/x.md")
    assert [item["basis"] for item in log["data"]["result"]["items"]] == ["stale --reanchor"]
    code, again, _ = _invoke("stale", "--root", str(root), "--reanchor", "plan/x.md")
    assert _result(again)["changes"] == [] and again["next_actions"] == []
    assert again["guidance"]["items"][0]["code"] == "staleness.nothing_to_reanchor"


def test_anchor_section_and_only(tmp_path):
    root = _dataset(tmp_path)
    code, body, _ = _invoke("stale", "--root", str(root), "--anchor", "ideas/x.md", "--section", "Суть")
    assert _result(body)["anchors"][0]["anchor"].startswith("ideas/x.md#section:Суть@sha256:")
    (root / "ideas" / "x.md").write_text("изменено\n", encoding="utf-8")
    code, body, _ = _invoke("stale", "--root", str(root), "--reanchor", "plan/x.md", "--only", "other.md")
    assert _result(body)["changes"] == [] and _result(body)["only"] == "other.md"
    code, body, _ = _invoke("stale", "--root", str(root), "--reanchor", "plan/x.md", "--apply")
    assert code == 2


@pytest.mark.parametrize(("args", "expected"), [
    (["--ack", "plan/x.md", "--reanchor", "plan/x.md"], (2, "usage.error")),
    (["--anchor", "ideas/x.md", "--reanchor", "plan/x.md"], (2, "usage.error")),
    (["--apply"], (2, "usage.error")),
    (["--anchor", "a.md", "--anchor", "b.md", "--section", "S"], (2, "usage.error")),
    (["--only", "ideas/x.md"], (2, "usage.error")),
    (["--anchor", "missing.md"], (None, "staleness.anchor_unresolved")),
    (["--reanchor", "nobody.md"], (None, "staleness.owner_not_found")),
    (["--reanchor", "plan/x.md", "--if-hash", "sha256:00"], (None, "write.hash_mismatch")),
])
def test_stale_reanchor_errors(tmp_path, args, expected):
    root = _dataset(tmp_path)
    code, _body, error = _invoke("stale", "--root", str(root), *args)
    exit_code, error_code = expected
    assert error == error_code
    if exit_code is not None:
        assert code == exit_code


def test_reanchor_json_owner_unsupported(tmp_path):
    root = _dataset(tmp_path)
    records = root / "records" / "task"
    records.mkdir(parents=True)
    (records / "t1.json").write_text(json.dumps({
        "record_id": "task:t1", "entity_type": "task",
        "derived_from": [{"path": "ideas/x.md", "hash": "sha256:aa"}]}) + "\n", encoding="utf-8")
    _code, _body, error = _invoke("stale", "--root", str(root), "--reanchor", "records/task/t1.json")
    assert error == "staleness.reanchor_unsupported"


def test_edit_apply_hints_and_limit(tmp_path):
    root = _dataset(tmp_path, owners=7)
    patch = tmp_path / "lines.json"
    patch.write_text(json.dumps({"ops": [{"op": "replace", "line": 15, "text": "Новый текст."}]}),
                     encoding="utf-8")
    code, preview, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:ideas/x.md",
                               "--patch-file", str(patch))
    assert "dependents_drifted" not in _result(preview) and preview["next_actions"] == []
    code, body, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:ideas/x.md", "--patch-file",
                            str(patch), "--apply", "--if-hash", _result(preview)["expected_hash"])
    assert code == 0 and len(_result(body)["dependents_drifted"]) == 7
    assert [action["argv"][-1] for action in body["next_actions"]] == [
        "plan/p1.md", "plan/p2.md", "plan/p3.md", "plan/p4.md", "plan/p5.md"]


def test_metadata_edit_hint_and_no_dependents(tmp_path):
    root = _dataset(tmp_path)
    meta = tmp_path / "meta.json"
    meta.write_text(json.dumps({"metadata": [{"op": "set", "field": "title", "value": "Идея 2"}]}),
                    encoding="utf-8")
    code, preview, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:ideas/x.md",
                               "--patch-file", str(meta))
    code, body, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:ideas/x.md", "--patch-file",
                            str(meta), "--apply", "--if-hash", _result(preview)["expected_hash"])
    assert code == 0 and _result(body)["dependents_drifted"] == ["plan/x.md"]
    assert body["next_actions"][0]["argv"][-2:] == ["--reanchor", "plan/x.md"]
    # правка документа без зависимых — ключа нет, действий нет
    code, preview, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:plan/x.md",
                               "--patch-file", str(meta))
    code, body, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:plan/x.md", "--patch-file",
                            str(meta), "--apply", "--if-hash", _result(preview)["expected_hash"])
    assert code == 0 and "dependents_drifted" not in _result(body) and body["next_actions"] == []
