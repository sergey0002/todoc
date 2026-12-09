# tests/cli/test_saved_plan.py — design-q-review-first-cost, вариант «б»: предпросмотр сохраняется в файл
# (`--save-plan FILE`), а `todoc plan apply --plan-file FILE` применяет ровно его.
import json
from pathlib import Path

from click.testing import CliRunner

from todoc.cli import cli
from todoc.errors import TodocError
from todoc.output import saved_plan
from todoc.output.envelope import Envelope

IDEA_MD = ('---\nid: doc:idea-x\ntitle: "Идея"\ndoc_type: idea\nlang: ru\n'
           "created: 2026-01-01\nupdated: 2026-01-01\nstatus: captured\n---\n\n# Идея\n\nТело.\n")


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _setup(tmp_path):
    root = tmp_path / "kb"
    runner = CliRunner()
    assert _run(runner, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    idea = root / ".todoc" / "doc_types" / "idea"
    idea.mkdir(parents=True)
    (idea / "type.json").write_text(json.dumps(
        {"schema_version": 1, "type_id": "idea", "version": "0.1", "kind": "doc_type", "description": "Идея.",
         "format": "markdown", "allowed_statuses": ["captured", "planned", "done"]}), encoding="utf-8")
    (root / "ideas").mkdir()
    (root / "ideas" / "x.md").write_text(IDEA_MD, encoding="utf-8")
    assert _run(runner, ["index", "rebuild", "--apply", "--root", str(root)]).exit_code == 0
    return runner, root


def _out(result):
    return json.loads(result.stdout)


def test_save_then_apply_exactly_the_preview(tmp_path):
    runner, root = _setup(tmp_path)
    plan_file = tmp_path / "plans" / "p.json"
    preview = _run(runner, ["docs", "status", "--root", str(root), "--id", "doc:idea-x", "--set", "planned",
                            "--preview", "--save-plan", str(plan_file)])
    assert preview.exit_code == 0, preview.output
    body = _out(preview)
    assert body["data"]["result"]["saved_plan"] == str(plan_file.resolve())
    assert body["next_actions"][0]["argv"] == ["todoc", "plan", "apply", "--plan-file", str(plan_file.resolve())]
    saved = json.loads(plan_file.read_text(encoding="utf-8"))
    assert saved["kind"] == saved_plan.SAVED_PLAN_KIND and saved["version"] == 1
    assert saved["command"] == "docs status"
    assert saved["argv"] == ["docs", "status", "--root", str(root), "--id", "doc:idea-x", "--set", "planned"]
    assert saved["if_hash"] == body["data"]["result"]["plan_hash"]
    assert saved["preview"]["status"] == "planned" and saved["dataset_id"]
    assert "status: captured" in (root / "ideas" / "x.md").read_text(encoding="utf-8")
    applied = _run(runner, ["plan", "apply", "--plan-file", str(plan_file)])
    assert applied.exit_code == 0, applied.output
    assert _out(applied)["data"]["result"]["applied"] is True
    assert "status: planned" in (root / "ideas" / "x.md").read_text(encoding="utf-8")
    # The data moved on: the same file is refused, nothing is written.
    again = _run(runner, ["plan", "apply", "--plan-file", str(plan_file), "--root", str(root)])
    assert again.exit_code == 5
    assert again.exception.code == "write.hash_mismatch" and "saved preview is stale" in again.exception.message


def test_expected_hash_previews_and_root_before_command(tmp_path):
    runner, root = _setup(tmp_path)
    patch = tmp_path / "patch.json"
    patch.write_text(json.dumps({"ops": [{"line": 10, "text": "# Идея 2"}]}), encoding="utf-8")
    plan_file = tmp_path / "edit.json"
    preview = _run(runner, ["--root", str(root), "docs", "edit", "--id", "doc:idea-x", "--patch-file", str(patch),
                            f"--save-plan={plan_file}"])
    assert preview.exit_code == 0, preview.output
    saved = json.loads(plan_file.read_text(encoding="utf-8"))
    assert saved["argv"][:3] == ["--root", str(root), "docs"] and saved["if_hash"].startswith("sha256:")
    applied = _run(runner, ["plan", "apply", "--plan-file", str(plan_file)])
    assert applied.exit_code == 0, applied.output
    assert "# Идея 2" in (root / "ideas" / "x.md").read_text(encoding="utf-8")


def test_unsavable_previews_warn_and_write_nothing(tmp_path):
    runner, root = _setup(tmp_path)
    read_only = _run(runner, ["docs", "status", "--root", str(root), "--id", "doc:idea-x",
                              "--save-plan", str(tmp_path / "r.json")])
    assert read_only.exit_code == 0 and not (tmp_path / "r.json").exists()
    assert [d["code"] for d in _out(read_only)["diagnostics"]] == ["plan.not_saved"]
    inside = _run(runner, ["docs", "status", "--root", str(root), "--id", "doc:idea-x", "--set", "done",
                           "--save-plan", str(root / "p.json")])
    assert not (root / "p.json").exists()
    assert "вне корня датасета" in _out(inside)["diagnostics"][0]["message"]


def test_save_plan_refuses_apply_flags(tmp_path):
    runner, root = _setup(tmp_path)
    base = ["docs", "status", "--root", str(root), "--id", "doc:idea-x", "--set", "done",
            "--save-plan", str(tmp_path / "p.json")]
    for extra in (["--apply"], ["--if-hash", "sha256:x"]):
        r = _run(runner, base + extra)
        assert r.exit_code == 2 and r.exception.code == "usage.error"
    assert not (tmp_path / "p.json").exists()


def test_save_plan_option_only_on_cas_write_commands():
    def names(*path):
        command = cli
        for part in path:
            command = command.commands[part]
        return {p.name for p in command.params}

    assert "save_plan" in names("docs", "status") and "save_plan" in names("records", "status")
    assert "save_plan" not in names("docs", "read") and "save_plan" not in names("index", "rebuild")


def _saved(tmp_path, root, **overrides):
    data = {"kind": saved_plan.SAVED_PLAN_KIND, "version": 1, "command": "docs status",
            "argv": ["docs", "status", "--root", str(root), "--id", "doc:idea-x", "--set", "done"],
            "cwd": str(tmp_path), "dataset_id": "x", "if_hash": "sha256:0"}
    data.update(overrides)
    path = tmp_path / "saved.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def test_plan_apply_rejects_bad_saved_plans(tmp_path):
    runner, root = _setup(tmp_path)
    cases = [({"version": 2}, "plan.invalid_shape"),
             ({"argv": []}, "plan.invalid_shape"),
             ({"if_hash": ""}, "plan.invalid_shape"),
             ({"argv": ["docs", "status", "--apply"]}, "plan.invalid_shape"),
             ({"argv": ["docs", "status", "--if-hash=sha256:1"]}, "plan.invalid_shape"),
             ({"cwd": str(tmp_path / "gone")}, "plan.invalid_shape")]
    for overrides, code in cases:
        r = _run(runner, ["plan", "apply", "--plan-file", _saved(tmp_path, root, **overrides)])
        assert r.exit_code != 0 and r.exception.code == code, overrides
    mismatch = _run(runner, ["plan", "apply", "--root", str(root), "--plan-file", _saved(tmp_path, root)])
    assert mismatch.exception.code == "plan.dataset_mismatch"
    sdk_flags = _run(runner, ["plan", "apply", "--plan-file", _saved(tmp_path, root), "--expected-digest", "d"])
    assert sdk_flags.exit_code == 2 and sdk_flags.exception.code == "usage.error"
    # A non-conflict failure of the replayed command passes through unchanged.
    missing = _run(runner, ["plan", "apply", "--plan-file", _saved(tmp_path, root, argv=[
        "docs", "status", "--root", str(root), "--id", "doc:nope", "--set", "done"])])
    assert missing.exception.code == "docs.not_found"
    assert Path.cwd() != tmp_path


def test_on_emit_edge_cases(tmp_path):
    envelope = Envelope.result({"command": "x", "scope": {"dataset_id": "d", "root": None}}, {"plan_hash": "h"})
    saved_plan.on_emit(envelope)  # not armed: nothing happens
    assert "saved_plan" not in envelope.data["result"]
    for result, ok in (({"plan_hash": "h"}, False), ({"plan_hash": "h", "applied": True}, True)):
        token = saved_plan.request_save(str(tmp_path / "p.json"), ["x"], "x")
        try:
            env = Envelope.result({"command": "x", "scope": {"dataset_id": "d"}}, result)
            env.ok = ok
            saved_plan.on_emit(env)
        finally:
            saved_plan.reset(token)
        assert not (tmp_path / "p.json").exists()
    assert saved_plan.strip_argv(["a", "--preview", "--save-plan", "f", "--save-plan=g", "b"]) == ["a", "b"]
