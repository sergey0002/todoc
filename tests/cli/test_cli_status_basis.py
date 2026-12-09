# tests/cli/test_cli_status_basis.py — design-q-terminal-status-guard, вариант «б»: терминальный статус без
# основания проходит, но validate и сам ответ status предупреждают `status.basis_missing`.
import json

from click.testing import CliRunner

from todoc.cli import cli
from todoc.errors import TodocError
from todoc.typing_system.descriptors import descriptor_diagnostics, terminal_statuses

IDEA_STATUSES = ["captured", "done", "rejected"]
PHASES = {"captured": "open", "done": "done", "rejected": "dropped"}
TASK_STATUSES = ["open", "done", "cancelled"]

IDEA_MD = ('---\nid: doc:idea-x\ntitle: "Идея"\ndoc_type: idea\nlang: ru\n'
           "created: 2026-01-01\nupdated: 2026-01-01\nstatus: captured\n---\n\n# Идея\n\nТело.\n")


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _setup(tmp_path, *, strict_schema=False, task_basis=("done", "cancelled")):
    runner = CliRunner()
    assert _run(runner, ["init", "--apply", "--root", str(tmp_path), "--no-input"]).exit_code == 0
    idea = tmp_path / ".todoc" / "doc_types" / "idea"
    idea.mkdir(parents=True)
    (idea / "type.json").write_text(json.dumps(
        {"schema_version": 1, "type_id": "idea", "version": "0.1", "kind": "doc_type", "description": "Идея.",
         "format": "markdown", "allowed_statuses": IDEA_STATUSES, "status_phases": PHASES,
         "status_basis": True}, ensure_ascii=False), encoding="utf-8")
    task = tmp_path / ".todoc" / "entity_types" / "task"
    task.mkdir(parents=True)
    descriptor = {"schema_version": 1, "type_id": "task", "version": "0.1", "kind": "entity_type",
                  "description": "Задача.", "format": "json", "schema": "schema.json",
                  "path_template": "tasks/{slug}.json", "required_fields": ["record_id", "entity_type", "title"],
                  "status_basis": list(task_basis)}
    (task / "type.json").write_text(json.dumps(descriptor, ensure_ascii=False), encoding="utf-8")
    schema = {"type": "object", "properties": {
        "schema_version": {"const": 1}, "record_id": {"type": "string"}, "entity_type": {"const": "task"},
        "title": {"type": "string"}, "status": {"enum": TASK_STATUSES}}}
    if strict_schema:
        schema["additionalProperties"] = False
    (task / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
    (tmp_path / "ideas").mkdir()
    (tmp_path / "ideas" / "x.md").write_text(IDEA_MD, encoding="utf-8")
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "t.json").write_text(json.dumps(
        {"schema_version": 1, "record_id": "task:t", "entity_type": "task", "title": "Дело",
         "status": "open"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)]).exit_code == 0
    return runner


def _codes(result):
    return [d["code"] for d in json.loads(result.stdout)["diagnostics"]]


def _validate_codes(runner, root):
    r = _run(runner, ["validate", "--root", str(root), "--all"])
    return [(d["code"], d["path"], d["severity"]) for d in json.loads(r.stdout)["diagnostics"]]


def test_terminal_statuses_from_phases_or_list():
    assert terminal_statuses({"status_basis": True, "status_phases": PHASES}) == {"done", "rejected"}
    assert terminal_statuses({"status_basis": ["done"]}) == {"done"}
    assert terminal_statuses({"status_basis": True}) == frozenset()
    assert terminal_statuses({"status_basis": False, "status_phases": PHASES}) == frozenset()
    assert terminal_statuses({}) == frozenset()


def test_status_basis_descriptor_shape(tmp_path):
    base = {"schema_version": 1, "type_id": "idea", "version": "0.1", "kind": "doc_type",
            "description": "Идея.", "format": "markdown", "allowed_statuses": IDEA_STATUSES}

    def messages(extra, start=base):
        descriptor = {**start, **extra}
        return [d["message"] for d in descriptor_diagnostics(tmp_path, {}, descriptor["kind"], descriptor, "type.json")
                if "status_basis" in d["message"]]

    assert messages({"status_basis": False}) == []
    assert messages({"status_basis": True, "status_phases": PHASES}) == []
    assert "requires status_phases" in messages({"status_basis": True})[0]
    assert "non-empty list" in messages({"status_basis": []})[0]
    assert "non-empty list" in messages({"status_basis": "done"})[0]
    assert "not in allowed_statuses" in messages({"status_basis": ["done", "closed"]})[0]
    entity = {k: v for k, v in base.items() if k != "allowed_statuses"}
    assert messages({"kind": "entity_type", "format": "json", "status_basis": ["closed"]}, entity) == []


def test_doc_terminal_without_basis_warns_but_applies(tmp_path):
    runner = _setup(tmp_path)
    r = _run(runner, ["docs", "status", "--root", str(tmp_path), "--id", "doc:idea-x", "--set", "done", "--apply"])
    assert r.exit_code == 0, r.output
    assert json.loads(r.stdout)["data"]["result"]["applied"] is True
    assert _codes(r) == ["status.basis_missing"]
    assert ("status.basis_missing", "ideas/x.md", "warning") in _validate_codes(runner, tmp_path)


def test_doc_basis_written_replaced_and_dropped(tmp_path):
    runner = _setup(tmp_path)
    path = tmp_path / "ideas" / "x.md"
    args = ["docs", "status", "--root", str(tmp_path), "--id", "doc:idea-x"]
    preview = _run(runner, args + ["--set", "done", "--basis", ' да, "закрывай" '])
    assert preview.exit_code == 0 and _codes(preview) == []
    result = json.loads(preview.stdout)["data"]["result"]
    assert result["status_basis"] == 'да, "закрывай"' and "status_basis" not in path.read_text(encoding="utf-8")
    applied = _run(runner, args + ["--set", "done", "--basis", ' да, "закрывай" ', "--apply",
                                   "--if-hash", result["plan_hash"]])
    assert applied.exit_code == 0, applied.output
    text = path.read_text(encoding="utf-8")
    assert 'status: done\nstatus_basis: "да, \\"закрывай\\""\n' in text
    assert _validate_codes(runner, tmp_path) == []
    # Same status again without --basis keeps the basis; a new basis replaces it.
    assert _run(runner, args + ["--set", "done", "--apply"]).exit_code == 0
    assert "status_basis:" in path.read_text(encoding="utf-8")
    assert _run(runner, args + ["--set", "done", "--basis", "второе", "--apply"]).exit_code == 0
    assert path.read_text(encoding="utf-8").count("status_basis:") == 1
    assert 'status_basis: "второе"' in path.read_text(encoding="utf-8")
    # A real change without --basis drops the old basis, including folded continuation lines.
    text = path.read_text(encoding="utf-8").replace('status_basis: "второе"', "status_basis: >\n  длинное\n  основание")
    path.write_text(text, encoding="utf-8")
    reopened = _run(runner, args + ["--set", "captured", "--apply"])
    assert reopened.exit_code == 0 and _codes(reopened) == []
    text = path.read_text(encoding="utf-8")
    assert "status_basis" not in text and "основание" not in text and "status: captured\n" in text


def test_doc_basis_above_status_line_is_replaced(tmp_path):
    runner = _setup(tmp_path)
    path = tmp_path / "ideas" / "x.md"
    path.write_text(IDEA_MD.replace("status: captured\n", "status_basis: старое\nstatus: captured\n"),
                    encoding="utf-8")
    assert _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)]).exit_code == 0
    r = _run(runner, ["docs", "status", "--root", str(tmp_path), "--id", "doc:idea-x", "--set", "rejected",
                      "--basis", "новое", "--apply"])
    assert r.exit_code == 0, r.output
    front = path.read_text(encoding="utf-8").split("---")[1]
    assert "старое" not in front and 'status: rejected\nstatus_basis: "новое"\nupdated' not in front
    assert 'status: rejected\nstatus_basis: "новое"\n' in front


def test_status_basis_usage_errors(tmp_path):
    runner = _setup(tmp_path)
    for cmd, ident in (("docs", "doc:idea-x"), ("records", "task:t")):
        base = [cmd, "status", "--root", str(tmp_path), "--id", ident]
        assert _run(runner, base + ["--basis", "x"]).exit_code == 2
        assert _run(runner, base + ["--set", "done", "--basis", "  "]).exit_code == 2
        assert _run(runner, base + ["--set", "done", "--basis", "a\nb"]).exit_code == 2
        assert _run(runner, base + ["--set", "done", "--basis", "x" * 501]).exit_code == 2


def test_records_terminal_basis(tmp_path):
    runner = _setup(tmp_path)
    path = tmp_path / "tasks" / "t.json"
    base = ["records", "status", "--root", str(tmp_path), "--id", "task:t"]
    open_again = _run(runner, base + ["--set", "open"])
    assert open_again.exit_code == 0 and _codes(open_again) == []
    bare = _run(runner, base + ["--set", "done", "--apply"])
    assert bare.exit_code == 0 and _codes(bare) == ["status.basis_missing"]
    assert [c for c in _validate_codes(runner, tmp_path) if c[0] == "status.basis_missing"] == [
        ("status.basis_missing", "tasks/t.json", "warning")]
    preview = _run(runner, base + ["--set", "cancelled", "--basis", "отменяй"])
    assert preview.exit_code == 0 and _codes(preview) == []
    assert json.loads(preview.stdout)["data"]["result"]["status_basis"] == "отменяй"
    applied = _run(runner, base + ["--set", "cancelled", "--basis", "отменяй", "--apply"])
    assert json.loads(applied.stdout)["data"]["result"]["status_basis"] == "отменяй"
    assert json.loads(path.read_text(encoding="utf-8"))["status_basis"] == "отменяй"
    assert _validate_codes(runner, tmp_path) == []
    assert _run(runner, base + ["--set", "cancelled", "--apply"]).exit_code == 0
    assert "status_basis" in json.loads(path.read_text(encoding="utf-8"))
    assert _run(runner, base + ["--set", "open", "--apply"]).exit_code == 0
    assert "status_basis" not in json.loads(path.read_text(encoding="utf-8"))


def test_records_basis_refused_by_closed_schema(tmp_path):
    runner = _setup(tmp_path, strict_schema=True)
    r = _run(runner, ["records", "status", "--root", str(tmp_path), "--id", "task:t", "--set", "done",
                      "--basis", "да"])
    assert r.exit_code != 0
    assert getattr(r.exception, "code", "") == "records.status_basis_unsupported"
    plain = _run(runner, ["records", "status", "--root", str(tmp_path), "--id", "task:t", "--set", "done"])
    assert plain.exit_code == 0 and _codes(plain) == ["status.basis_missing"]


def test_multi_doc_status_warns_per_document(tmp_path):
    runner = _setup(tmp_path)
    (tmp_path / "ideas" / "y.md").write_text(IDEA_MD.replace("doc:idea-x", "doc:idea-y"), encoding="utf-8")
    assert _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)]).exit_code == 0
    args = ["docs", "status", "--root", str(tmp_path), "--id", "doc:idea-x", "--id", "doc:idea-y", "--set", "done"]
    r = _run(runner, args)
    assert sorted(d["path"] for d in json.loads(r.stdout)["diagnostics"]) == ["ideas/x.md", "ideas/y.md"]
    ok = _run(runner, args + ["--basis", "оба да", "--apply"])
    assert _codes(ok) == [] and json.loads(ok.stdout)["data"]["result"]["status_basis"] == "оба да"
    # Non-terminal target: no warning even without a basis.
    back = _run(runner, ["docs", "status", "--root", str(tmp_path), "--id", "doc:idea-x", "--id", "doc:idea-y",
                         "--set", "captured"])
    assert _codes(back) == []
