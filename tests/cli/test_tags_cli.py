# tests/cli/test_tags_cli.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задачи 5–6 (bug-no-tag-listing-or-record-filter): `todoc tags list` и `todoc tags set`.
import json
from pathlib import Path
from shutil import copytree

from click.testing import CliRunner
from jsonschema import Draft202012Validator
from importlib.resources import files

from todoc.application.folder_config import load_folder_configs
from todoc.cli import cli

DEMO_TODOC = Path(__file__).resolve().parents[2] / "demo" / ".todoc"
V2_SCHEMA = json.loads(files("todoc").joinpath("data", "output", "envelope-v2.json").read_text(encoding="utf-8"))

IDEA = """---
id: doc:ideas/x.md
title: "Идея X"
lang: ru
created: 2026-01-01
updated: 2026-01-01
tags: [Security, cli]
---

# Идея X

Тело строка 1.
Тело строка 2.
"""


def _write_json(path: Path, value: dict, indent: int | None = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")


def _dataset(tmp_path: Path) -> Path:
    root = tmp_path / "ds"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    for name in ("document", "decision"):
        copytree(DEMO_TODOC / "entity_types" / name, root / ".todoc" / "entity_types" / name)
    (root / "ideas").mkdir()
    (root / "ideas" / "x.md").write_text(IDEA, encoding="utf-8")
    (root / "notes").mkdir()
    (root / "notes" / "y.md").write_text(IDEA.replace("ideas/x.md", "notes/y.md").replace(
        "[Security, cli]", "[security, ops]"), encoding="utf-8")
    _write_json(root / "records" / "documents" / "x.json", {
        "schema_version": 1, "record_id": "document:x", "entity_type": "document", "title": "Идея X",
        "source_path": "ideas/x.md", "doc_type": "idea", "lang": "ru", "origin": "copied",
        "tags": ["security"], "relations": []})
    _write_json(root / "records" / "decisions" / "d.json", {
        "schema_version": 1, "record_id": "decision:d", "entity_type": "decision", "title": "Решение D",
        "status": "accepted", "decision": "Делаем так.", "rationale": "Потому что.", "tags": ["ops"]})
    _write_json(root / "ideas" / ".config.json", {"schema_version": 1, "title": "Идеи", "tags": ["security"]},
                indent=None)
    return root


def _run(*args: str):
    result = CliRunner().invoke(cli, list(args))
    body = json.loads(result.stdout)
    Draft202012Validator(V2_SCHEMA).validate(body)
    return result.exit_code, body


def _list(root: Path, *args: str):
    return _run("tags", "list", "--root", str(root), *args)


def _set(root: Path, *args: str):
    return _run("tags", "set", "--root", str(root), *args)


def _apply(root: Path, *args: str):
    code, body = _set(root, *args)
    assert code == 0, body
    return _set(root, *args, "--apply", "--if-hash", body["data"]["result"]["expected_hash"])


def test_tags_list_catalog(tmp_path):
    root = _dataset(tmp_path)
    code, body = _list(root)
    assert code == 0 and body["ok"] is True
    assert body["data"]["result"]["items"] == [
        {"tag": "security", "count": 3, "docs": 2, "records": 0, "folders": 1, "mirrors": 1},
        {"tag": "ops", "count": 2, "docs": 1, "records": 1, "folders": 0, "mirrors": 0},
        {"tag": "cli", "count": 1, "docs": 1, "records": 0, "folders": 0, "mirrors": 0},
    ]
    assert body["data"]["meta"]["total"] == 3
    assert body["next_actions"][0]["argv"][-4:] == ["--tag-in", "security", "--fields", "id,path,tags"]


def test_tags_list_paging_filters(tmp_path):
    root = _dataset(tmp_path)
    code, first = _list(root, "--limit", "2")
    meta = first["data"]["meta"]
    assert code == 0 and meta["truncated"] is True and meta["returned"] == 2
    code, rest = _list(root, "--limit", "2", "--cursor", meta["next_cursor"])
    assert [row["tag"] for row in rest["data"]["result"]["items"]] == ["cli"]
    assert [row["tag"] for row in _list(root, "--match", "SEC")[1]["data"]["result"]["items"]] == ["security"]
    assert [row["tag"] for row in _list(root, "--sort", "tag")[1]["data"]["result"]["items"]] == [
        "cli", "ops", "security"]
    records = _list(root, "--kind", "record")[1]["data"]["result"]["items"]
    assert [(row["tag"], row["count"], row["mirrors"]) for row in records] == [("ops", 1, 0), ("security", 0, 1)]
    scoped = _list(root, "--within", "notes", "--kind", "document|folder")[1]
    assert scoped["data"]["meta"]["scope"]["within"] == "notes"
    assert [row["tag"] for row in scoped["data"]["result"]["items"]] == ["ops", "security"]
    code, bad = _list(root, "--kind", "page")
    assert code != 0 and bad["diagnostics"][0]["code"] == "usage.unknown_value"


def test_tags_list_empty_dataset(tmp_path):
    root = tmp_path / "empty"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    code, body = _list(root)
    assert code == 0 and body["ok"] is True and body["data"]["result"]["items"] == []
    assert body["next_actions"] == []


def test_tags_set_document_preview_then_apply(tmp_path):
    root = _dataset(tmp_path)
    before = (root / "ideas" / "x.md").read_text(encoding="utf-8")
    code, preview = _set(root, "--id", "doc:ideas/x.md", "--tags", "Security|tags", "--mode", "add")
    result = preview["data"]["result"]
    assert code == 0 and result["preview"] is True and result["applied"] is False
    assert result["tags"] == ["security", "cli", "tags"] and result["new_tags"] == ["tags"]
    assert preview["guidance"]["items"][0]["code"] == "tags.new_tag"
    assert "--apply" in preview["next_actions"][0]["argv"]
    assert (root / "ideas" / "x.md").read_text(encoding="utf-8") == before
    code, applied = _set(root, "--id", "doc:ideas/x.md", "--tags", "Security|tags", "--mode", "add",
                         "--apply", "--if-hash", result["expected_hash"])
    assert code == 0 and applied["data"]["result"]["applied"] is True
    after = (root / "ideas" / "x.md").read_text(encoding="utf-8")
    changed = [(old, new) for old, new in zip(before.splitlines(), after.splitlines()) if old != new]
    assert [old.split(":")[0] for old, _ in changed] == ["updated", "tags"]
    assert after.split("---", 2)[2] == before.split("---", 2)[2]
    rows = {row["tag"]: row for row in _list(root)[1]["data"]["result"]["items"]}
    assert rows["tags"]["docs"] == 1


def test_tags_set_record_and_folder(tmp_path):
    root = _dataset(tmp_path)
    record_path = root / "records" / "decisions" / "d.json"
    original = json.loads(record_path.read_text(encoding="utf-8"))
    code, body = _apply(root, "--id", "decision:d", "--tags", "ops", "--tags", "arch")
    assert code == 0 and body["data"]["result"]["kind"] == "record"
    updated = json.loads(record_path.read_text(encoding="utf-8"))
    assert updated.pop("tags") == ["ops", "arch"] and original.pop("tags") == ["ops"]
    assert updated == original
    code, body = _apply(root, "--id", "folder:ideas", "--tags", "security|ideas")
    assert code == 0 and body["data"]["result"]["path"] == "ideas/.config.json"
    configs, diagnostics = load_folder_configs(root)
    assert configs["ideas"].tags == ["security", "ideas"] and diagnostics == []
    assert json.loads((root / "ideas" / ".config.json").read_text(encoding="utf-8"))["title"] == "Идеи"
    _write_json(root / "notes" / ".config.json", {"schema_version": 1, "title": "Заметки"})
    code, body = _apply(root, "--id", "folder:notes", "--tags", "notes")
    assert code == 0
    assert (root / "notes" / ".config.json").read_text(encoding="utf-8").startswith("{\n  ")
    code, again = _set(root, "--id", "folder:notes", "--tags", "notes")
    assert again["data"]["result"]["changed"] is False and again["next_actions"] == []
    code, noop = _set(root, "--id", "folder:notes", "--tags", "notes", "--apply",
                      "--if-hash", again["data"]["result"]["expected_hash"])
    assert code == 0 and noop["data"]["result"]["applied"] is False


def test_tags_set_errors(tmp_path):
    root = _dataset(tmp_path)
    code, mirror = _set(root, "--id", "document:x", "--tags", "a1")
    assert code != 0 and mirror["diagnostics"][0]["code"] == "tags.mirror_record"
    assert mirror["next_actions"][0]["argv"][5:7] == ["--id", "doc:ideas/x.md"]
    code, missing = _set(root, "--id", "doc:nope.md", "--tags", "a1")
    assert code != 0 and missing["diagnostics"][0]["code"] == "tags.target_not_found"
    before = (root / "ideas" / "x.md").read_bytes()
    code, invalid = _set(root, "--id", "doc:ideas/x.md", "--tags", "a_b")
    assert code != 0 and invalid["diagnostics"][0]["code"] == "tags.invalid"
    code, stale = _set(root, "--id", "doc:ideas/x.md", "--tags", "a1", "--apply", "--if-hash", "sha256:00")
    assert code != 0 and stale["diagnostics"][0]["code"] == "write.hash_mismatch"
    assert (root / "ideas" / "x.md").read_bytes() == before
    for args in (["--tags", "a1", "--apply"], ["--tags", "a1", "--preview", "--apply"], ["--mode", "add"]):
        code, usage = _set(root, "--id", "doc:ideas/x.md", *args)
        assert code != 0 and usage["diagnostics"][0]["code"] == "usage.error"
    code, cleared = _set(root, "--id", "doc:ideas/x.md")
    assert code == 0 and cleared["data"]["result"]["tags"] == []
