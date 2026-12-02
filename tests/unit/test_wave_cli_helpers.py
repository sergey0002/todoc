# tests/unit/test_wave_cli_helpers.py — план bmad-wave-planning-skills, Задача 2:
# секционный `docs edit` (replace_section / append_section), `stale --git-range`
# и режимы `skills read --mode auto|compact|guided` + ключ стейта `agent.guidance_mode`.
import json
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.application.staleness import CODE_CHANGED, code_drift
from todoc.application.state import set_var
from todoc.application.write import plan_edit_ops
from todoc.cli import cli
from todoc.errors import IncompleteError, TodocError, ValidationError

DOC = "---\na: 1\n---\n\n# T\n\n## One\n\nx\n\n### Sub\ny\n\n## Two\nz\n"


def _invoke(*args: str):
    """(exit_code, body | None, exception code | None)."""
    result = CliRunner().invoke(cli, list(args))
    if isinstance(result.exception, TodocError):
        return result.exception.exit_code, None, result.exception.code
    return result.exit_code, json.loads(result.stdout), None


def _edit(tmp_path: Path, ops, text: str = DOC) -> str:
    (tmp_path / "doc.md").write_text(text, encoding="utf-8")
    plan, _original, _bumped = plan_edit_ops(tmp_path, "doc.md", ops)
    return plan.new_content


# --- replace_section / append_section ------------------------------------------


def test_replace_section_keeps_heading_and_spacing(tmp_path):
    out = _edit(tmp_path, [{"op": "replace_section", "heading": "## One", "text": ["", "new", "more", ""]}])
    assert out == "---\na: 1\n---\n\n# T\n\n## One\n\nnew\nmore\n\n## Two\nz\n"


def test_replace_section_last_and_empty_text(tmp_path):
    assert _edit(tmp_path, [{"op": "replace_section", "heading": "Two", "text": "a\nb"}]).endswith("## Two\n\na\nb\n")
    assert _edit(tmp_path, [{"op": "replace_section", "heading": "## Two", "text": ""}]).endswith("y\n\n## Two\n")


def test_append_section_before_trailing_blank_lines(tmp_path):
    out = _edit(tmp_path, [{"op": "append_section", "heading": "One", "text": "added"}])
    assert "### Sub\ny\nadded\n\n## Two" in out
    out = _edit(tmp_path, [{"op": "append_section", "heading": "## Two", "text": ["t1", "t2"]}])
    assert out.endswith("## Two\nz\nt1\nt2\n")


def test_append_section_to_empty_section(tmp_path):
    out = _edit(tmp_path, [{"op": "append_section", "heading": "## Empty", "text": "first"}],
                text="# T\n\n## Empty\n\n## Next\n")
    assert out == "# T\n\n## Empty\n\nfirst\n\n## Next\n"


def test_section_ops_compose_with_line_ops(tmp_path):
    out = _edit(tmp_path, [{"op": "replace_section", "heading": "## One", "text": "new"},
                           {"op": "insert_after", "line": 0, "text": "top"}])
    assert out.startswith("top\n---") and "## One\n\nnew\n\n## Two" in out


@pytest.mark.parametrize(("op", "code"), [
    ({"op": "replace_section", "text": "x"}, "edit.invalid_patch"),
    ({"op": "append_section", "heading": "  ", "text": "x"}, "edit.invalid_patch"),
    ({"op": "replace_section", "heading": "## One", "text": {"a": 1}}, "edit.invalid_patch"),
    ({"op": "append_section", "heading": "## Missing", "text": "x"}, "edit.section_not_found"),
])
def test_section_op_errors(tmp_path, op, code):
    with pytest.raises(ValidationError) as exc:
        _edit(tmp_path, [op])
    assert exc.value.code == code


def test_docs_edit_cli_replace_section(tmp_path):
    root = tmp_path / "ds"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    (root / "note.md").write_text("# Note\n\n## Status\n\nold\n", encoding="utf-8")
    patch = tmp_path / "edit.json"
    patch.write_text(json.dumps({"ops": [{"op": "replace_section", "heading": "## Status", "text": ["new"]}]}),
                     encoding="utf-8")
    code, body, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:note.md",
                            "--patch-file", str(patch))
    assert code == 0 and (root / "note.md").read_text(encoding="utf-8").endswith("old\n")
    expected = body["data"]["result"]["expected_hash"]
    code, _body, _ = _invoke("docs", "edit", "--root", str(root), "--id", "doc:note.md",
                             "--patch-file", str(patch), "--apply", "--if-hash", expected)
    assert code == 0 and (root / "note.md").read_text(encoding="utf-8") == "# Note\n\n## Status\n\nnew\n"


# --- stale --git-range ---------------------------------------------------------


def test_code_drift_reports_unchanged_mentions(tmp_path):
    (tmp_path / "ds" / "architecture").mkdir(parents=True)
    (tmp_path / "ds" / "architecture" / "a.md").write_text(
        "# A\n\nСм. `src/pkg/mod.py` и [код](../src/pkg/mod.py).\nИ src/pkg/other.py.\n", encoding="utf-8")
    (tmp_path / "ds" / "b.md").write_text("Только src/pkg/mod.pyc и lib/src/pkg/mod.py.\n", encoding="utf-8")
    (tmp_path / "ds" / "c.md").write_text("src/pkg/mod.py\n", encoding="utf-8")
    (tmp_path / "ds" / "readme-only.md").write_text("См. README.md.\n", encoding="utf-8")
    (tmp_path / "ds" / "bad.md").write_bytes(b"\xff\xfe src/pkg/mod.py")
    docs = ["architecture/a.md", "b.md", "c.md", "bad.md", "gone.md", "readme-only.md"]
    changed = ["src/pkg/mod.py", "src/pkg/other.py", "ds/c.md", "ds/notes.txt", "README.md"]
    diags = code_drift("ds-1", tmp_path / "ds", docs, tmp_path, changed)
    assert [(d.path, d.code, d.evidence, d.location) for d in diags] == [
        ("architecture/a.md", CODE_CHANGED, "src/pkg/mod.py, src/pkg/other.py", {"line": 3})]


def test_code_drift_edge_cases(tmp_path):
    (tmp_path / "a.md").write_text("src/x.py\n", encoding="utf-8")
    assert code_drift("d", tmp_path, ["a.md"], tmp_path / "elsewhere", ["src/x.py"]) == []
    assert code_drift("d", tmp_path, ["a.md"], tmp_path, ["a.md"]) == []
    # dataset root == repository root: code lives inside the dataset
    assert [d.path for d in code_drift("d", tmp_path, ["a.md"], tmp_path, ["src/x.py"])] == ["a.md"]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], cwd=repo,
                   check=True, capture_output=True)


@pytest.fixture
def git_dataset(tmp_path):
    repo = tmp_path / "repo"
    root = repo / "ds"
    repo.mkdir()
    _git(repo, "init", "-q")
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    (repo / "src").mkdir()
    (repo / "src" / "mod.py").write_text("x = 1\n", encoding="utf-8")
    (root / "arch.md").write_text("# Arch\n\nКод: `src/mod.py`.\n", encoding="utf-8")
    (root / "state.md").write_text("# State\n\nКод: `src/mod.py`.\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "mod.py").write_text("x = 2\n", encoding="utf-8")
    (root / "state.md").write_text("# State\n\nКод: `src/mod.py`, x = 2.\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "change")
    return root


def test_stale_git_range_cli(git_dataset):
    code, body, _ = _invoke("stale", "--root", str(git_dataset), "--git-range", "HEAD~1..HEAD")
    result = body["data"]["result"]
    assert code == 0 and result["git_range"] == "HEAD~1..HEAD" and result["changed"] == 2
    assert result["stale"] == 1
    assert [d["path"] for d in body["diagnostics"]] == ["arch.md"]
    code, body, _ = _invoke("stale", "--root", str(git_dataset), "--git-range", "HEAD~1..HEAD", "--path", "state.md")
    assert body["data"]["result"]["stale"] == 0
    code, body, _ = _invoke("stale", "--root", str(git_dataset), "--git-range", "HEAD~1..HEAD", "--path", "arch")
    assert body["data"]["result"]["stale"] == 0  # a folder prefix, not a name prefix
    (git_dataset / "docs").mkdir()
    (git_dataset / "docs" / "d.md").write_text("`src/mod.py`\n", encoding="utf-8")
    code, body, _ = _invoke("stale", "--root", str(git_dataset), "--git-range", "HEAD~1..HEAD", "--path", "docs/")
    assert [d["path"] for d in body["diagnostics"]] == ["docs/d.md"]
    code, body, _ = _invoke("stale", "--root", str(git_dataset), "--git-range", "HEAD~1..HEAD",
                            "--severity", "error")
    assert body["data"]["result"]["stale"] == 0


@pytest.mark.parametrize(("args", "expected"), [
    (["--git-range", "nope..HEAD"], "staleness.git_range_invalid"),
    (["--git-range", "--output=x"], "usage.error"),
    (["--git-range", "HEAD~1..HEAD", "--ack", "arch.md"], "usage.error"),
])
def test_stale_git_range_errors(git_dataset, args, expected):
    assert _invoke("stale", "--root", str(git_dataset), *args)[2] == expected


def test_stale_git_range_outside_git(tmp_path):
    root = tmp_path / "plain"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    code, _body, error = _invoke("stale", "--root", str(root), "--git-range", "HEAD~1..HEAD")
    assert error == "staleness.git_unavailable" and code == 1


# --- skills read --mode ----------------------------------------------------------


@pytest.fixture
def vault(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg"))
    root = tmp_path / "ds"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    for name in ("guided-skill", "old-skill"):
        folder = root / "skills" / "process" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Скил {name}.\n---\n\n# {name}\n",
                                         encoding="utf-8")
    (root / "skills" / "process" / "guided-skill" / "references").mkdir()
    (root / "skills" / "process" / "guided-skill" / "references" / "worked-example.md").write_text(
        "# Образец\n\nГотовая карточка.\n", encoding="utf-8")
    return root


def _read(root: Path, *args: str):
    code, body, error = _invoke("skills", "read", "--root", str(root), *args)
    assert error is None and code == 0
    return body


def test_skills_read_guided_appends_example(vault):
    result = _read(vault, "--path", "process/guided-skill", "--mode", "guided")["data"]["result"]
    assert result["mode"] == "guided" and result["guided_example_included"] is True
    assert result["content"].endswith("# guided-skill\n\n\n---\n\n# Образец\n\nГотовая карточка.\n")
    assert result["truncated"] is False


@pytest.mark.parametrize("args", [
    ["--path", "process/guided-skill", "--mode", "compact"],
    ["--path", "process/guided-skill"],
    ["--path", "process/old-skill", "--mode", "guided"],
    ["--path", "process/guided-skill", "--mode", "guided", "--line-range", "1-3"],
])
def test_skills_read_without_example(vault, args):
    result = _read(vault, *args)["data"]["result"]
    assert result["guided_example_included"] is False and "Образец" not in result["content"]


def test_skills_read_mode_from_state_and_budget(vault):
    code, body, _ = _invoke("state", "set", "--root", str(vault), "agent.guidance_mode", "guided", "--apply")
    assert code == 0, body
    body = _read(vault, "--path", "process/guided-skill", "--budget", "20")
    result = body["data"]["result"]
    assert result["mode"] == "guided" and result["guided_example_included"] is True
    assert result["truncated"] is True and len(result["content"]) == 20
    argv = body["next_actions"][0]["argv"]
    assert argv[-2:] == ["--mode", "guided"] and int(argv[argv.index("--budget") + 1]) > 20


def test_worked_example_symlink_outside_and_unreadable(vault, tmp_path):
    example = vault / "skills" / "process" / "guided-skill" / "references" / "worked-example.md"
    example.unlink()
    outside = tmp_path / "outside.md"
    outside.write_text("секрет\n", encoding="utf-8")
    example.symlink_to(outside)
    result = _read(vault, "--path", "process/guided-skill", "--mode", "guided")["data"]["result"]
    assert result["guided_example_included"] is False and "секрет" not in result["content"]
    example.unlink()
    example.write_bytes(b"\xff\xfe")
    result = CliRunner().invoke(cli, ["skills", "read", "--root", str(vault), "--path", "process/guided-skill",
                                      "--mode", "guided"])
    assert isinstance(result.exception, IncompleteError) and result.exception.code == "file.unreadable"


def test_state_guidance_mode_is_validated(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    set_var("ds-x", "agent.guidance_mode", "compact")
    with pytest.raises(ValidationError) as exc:
        set_var("ds-x", "agent.guidance_mode", "verbose")
    assert exc.value.code == "state.invalid_value"
