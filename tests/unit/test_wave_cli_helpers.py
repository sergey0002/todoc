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


# --- plan portfolio: wave keys (задача 3) ----------------------------------------

from todoc.application.portfolio import wave_candidates, wave_cards_failing, wave_report  # noqa: E402

PHASES = {"status_phases": {"active": "open", "done": "done", "superseded": "dropped"}}
DESCRIPTORS = {"plan": PHASES, "roadmap": PHASES, "idea": {}}

CARD = """- **Суть простыми словами:** делаем понятную вещь.
- **Зачем делаем сейчас:** снимаем боль.
- **Что получим на выходе:**
  - результат один;
  - результат два.
- **Чего в этой волне ТОЧНО НЕ делаем:** лишнего.
"""


def _doc(path, doc_type="plan", status="active", fmt="markdown", **attributes):
    return {"document_id": f"doc:{path}", "path": path, "doc_type": doc_type, "format": fmt,
            "lifecycle_status": status, "title": path, "attributes": attributes}


def test_wave_candidates_filter():
    docs = [_doc("plan/a.md"), _doc("plan/done.md", status="done"), _doc("ideas/i.md", doc_type="idea"),
            _doc("records/documents/x.json", fmt="json"), _doc("plan/r.md", doc_type="roadmap"),
            _doc("plan/t.json", fmt="json")]
    assert [d["path"] for d in wave_candidates(docs, DESCRIPTORS)] == ["plan/a.md", "plan/r.md"]


def test_roadmap_cards_lint():
    text = ("# R\n\n## 3. Волны\n\n### Волна 1: Понятный результат\n\n" + CARD +
            "\n**Технический паспорт волны (для агента и CLI):**\n- Затрагиваемые контуры кода: `src/a.py`\n\n"
            "### Волна 2: Вторая\n\n- **Суть простыми словами:** правим `src/todoc/cli.py` и doc:ideas/x.md\n"
            "  продолжение sha256:abc\n#### Подраздел\n- **Зачем делаем сейчас:** надо.\n\n"
            "### Волна без номера\n\n" + CARD + "\n## 4. Отложено\n")
    docs = [_doc("plan/r.md", doc_type="roadmap")]
    cards = wave_report(docs, DESCRIPTORS, {"plan/r.md": text})["wave_cards_lint"]
    assert [(c["wave"], c["title"], c["missing"], c["jargon"]) for c in cards] == [
        ("Волна 1", "Понятный результат", [], []),
        ("Волна 2", "Вторая", ["Что получим на выходе", "Чего в этой волне ТОЧНО НЕ делаем"],
         ["doc:ideas/x.md", "sha256:abc", "src/todoc/cli.py"]),
        ("Волна без номера", "", ["heading"], []),
    ]
    assert wave_cards_failing(cards) and not wave_cards_failing(cards[:1])
    empty = wave_report(docs, DESCRIPTORS, {"plan/r.md": "# R\n\n## Нет волн\n"})["wave_cards_lint"]
    assert empty == [{"id": "doc:plan/r.md", "path": "plan/r.md", "wave": None, "title": "",
                      "missing": ["waves"], "jargon": []}]


def test_plan_cards_lint():
    docs = [_doc("plan/w1.md", wave=1), _doc("plan/w2.md", wave="2"), _doc("plan/w3.md", wave=3),
            _doc("plan/plain.md")]
    texts = {
        "plan/w1.md": "---\nwave: 1\n---\n\n# Волна 1: Итог — план реализации\n\n" + CARD + "\n## Задачи\n",
        "plan/w2.md": "# План без волны в заголовке\n\n> **Резюме волны для занятого человека:**\n> "
                      + CARD.replace("\n", "\n> "),
        "plan/w3.md": "Без заголовка.\n- **Суть простыми словами:** x\n",
        "plan/plain.md": "# Обычный план\n",
    }
    cards = {c["path"]: c for c in wave_report(docs, DESCRIPTORS, texts)["wave_cards_lint"]}
    assert set(cards) == {"plan/w1.md", "plan/w2.md", "plan/w3.md"}
    assert cards["plan/w1.md"]["missing"] == [] and cards["plan/w1.md"]["title"] == "Итог — план реализации"
    assert cards["plan/w2.md"]["missing"] == [] and cards["plan/w2.md"]["wave"] == "Волна 2"
    assert cards["plan/w3.md"]["missing"][0] == "heading" and cards["plan/w3.md"]["wave"] == "Волна 3"


def test_file_collisions():
    docs = [_doc("plan/a.md", files_touched=["src/x.py", "src/y.py"]), _doc("plan/b.md", files_touched="src/x.py"),
            _doc("plan/c.md"), _doc("plan/old.md", status="done", files_touched=["src/y.py"]),
            _doc("plan/d.md", files_touched=[" "])]
    texts = {"plan/a.md": "", "plan/b.md": "- Modify: `src/z.py` (`ещё`)\n",
             "plan/c.md": "- **Create:** `src/z.py`\n- Test: `src/x.py`\n- Create: src/no-backticks.py\n",
             "plan/old.md": "", "plan/d.md": ""}
    assert wave_report(docs, DESCRIPTORS, texts)["file_collisions"] == [
        {"file": "src/x.py", "plans": ["doc:plan/a.md", "doc:plan/b.md", "doc:plan/c.md"]},
        {"file": "src/z.py", "plans": ["doc:plan/b.md", "doc:plan/c.md"]},
    ]


def test_ready_waves_and_dependency_warnings():
    docs = [
        _doc("plan/w1.md", status="done", wave=1, roadmap="doc:plan/r.md"),
        _doc("plan/w2.md", wave=2, roadmap="doc:plan/r.md", depends_on_waves=["Волна 1"]),
        _doc("plan/w3.md", wave=3, roadmap="doc:plan/r.md", depends_on_waves=[2, "doc:plan/w1.md"]),
        _doc("plan/w4.md", wave=4, depends_on_waves="plan/w1.md"),
        _doc("plan/w5.md", wave=5, depends_on_waves=7),
        _doc("plan/w6.md", wave=6),
        _doc("plan/nodeps.md", depends_on_waves=None),
        _doc("plan/other.md", wave=1, roadmap="doc:plan/other-r.md", depends_on_waves=["1"]),
    ]
    texts = {d["path"]: "" for d in docs}
    report = wave_report(docs, DESCRIPTORS, texts)
    assert report["ready_waves"] == ["doc:plan/w2.md", "doc:plan/w4.md", "doc:plan/w6.md"]
    assert [(w["path"], w["evidence"]) for w in report["warnings"]] == [("plan/other.md", "1"), ("plan/w5.md", "7")]
    assert all(w["code"] == "portfolio.unknown_wave_dependency" for w in report["warnings"])


def test_wave_report_skips_unread_candidates():
    assert wave_report([_doc("plan/a.md", wave=1)], DESCRIPTORS, {}) == {
        "file_collisions": [], "done_collisions": [], "wave_cards_lint": [], "ready_waves": [], "warnings": []}


def test_done_plan_collisions():
    docs = [_doc("plan/new.md", files_touched=["src/x.py"]),
            _doc("plan/shipped.md", status="done", files_touched=["src/x.py"])]
    report = wave_report(docs, DESCRIPTORS, {"plan/new.md": "", "plan/shipped.md": ""})
    assert report["done_collisions"] == [
        {"file": "src/x.py", "open": ["doc:plan/new.md"], "done": ["doc:plan/shipped.md"]}]
    assert report["file_collisions"] == []


def _plan_dataset(tmp_path: Path) -> Path:
    from shutil import copytree
    demo_types = Path(__file__).resolve().parents[2] / "demo" / ".todoc" / "doc_types"
    root = tmp_path / "ds"
    assert CliRunner().invoke(cli, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    for name in ("idea", "plan", "roadmap"):
        copytree(demo_types / name, root / ".todoc" / "doc_types" / name)
    (root / "ideas").mkdir()
    for name in ("a", "b"):
        (root / "ideas" / f"{name}.md").write_text(
            f'---\nid: doc:ideas/{name}.md\ntitle: "Идея {name}"\ndoc_type: idea\nlang: ru\ncreated: 2020-01-01\n'
            f'updated: 2020-01-01\nstatus: captured\n---\n\n# Идея {name}\n\n## Предложение\n\nТекст {name}.\n',
            encoding="utf-8")
    (root / "plan").mkdir()
    (root / "plan" / "w1.md").write_text(
        '---\nid: doc:plan/w1.md\ntitle: "Волна 1: Итог"\ndoc_type: plan\nlang: ru\ncreated: 2020-01-01\n'
        'updated: 2020-01-01\nstatus: active\nwave: 1\n---\n\n# Волна 1: Итог\n\n- **Суть простыми словами:** '
        'правим src/x.py\n\n## Задачи\n\nТело.\n', encoding="utf-8")
    return root


def test_plan_portfolio_wave_keys_and_escalation(tmp_path):
    root = _plan_dataset(tmp_path)
    code, body, _ = _invoke("plan", "portfolio", "--root", str(root), "--doc-type", "plan|idea")
    result = body["data"]["result"]
    assert result["wave_cards_lint"][0]["jargon"] == ["src/x.py"]
    assert result["ready_waves"] == ["doc:plan/w1.md"] and result["file_collisions"] == []
    argv = body["next_actions"][0]["argv"]
    assert argv[-4:] == ["--path", "process/bmad/bmad-wave-plan", "--mode", "guided"]


def test_read_texts_skips_unreadable(tmp_path):
    from todoc.cli import _read_texts
    (tmp_path / "ok.md").write_text("ok", encoding="utf-8")
    (tmp_path / "bad.md").write_bytes(b"\xff\xfe")
    assert _read_texts(tmp_path, [{"path": "ok.md"}, {"path": "bad.md"}, {"path": "gone.md"}]) == {"ok.md": "ok"}


# --- plan bind -------------------------------------------------------------------


def _bind(root: Path, *args: str):
    return _invoke("plan", "bind", "--root", str(root), "--plan", "doc:plan/w1.md", *args)


def test_plan_bind_preview_apply_and_noop(tmp_path):
    root = _plan_dataset(tmp_path)
    before = (root / "plan" / "w1.md").read_text(encoding="utf-8")
    code, body, _ = _bind(root, "--idea", "doc:ideas/a.md", "--idea", "doc:ideas/b.md",
                          "--section", "Предложение", "--set-status", "planned")
    result = body["data"]["result"]
    assert code == 0 and result["applied"] is False and (root / "plan" / "w1.md").read_text(encoding="utf-8") == before
    assert result["covers_added"] == ["doc:ideas/a.md", "doc:ideas/b.md"]
    assert [a.split("@")[0] for a in result["anchors_added"]] == ["ideas/a.md#section:Предложение",
                                                                  "ideas/b.md#section:Предложение"]
    assert result["status_changed"] == ["doc:ideas/a.md", "doc:ideas/b.md"]
    assert result["files"] == ["plan/w1.md", "ideas/a.md", "ideas/b.md"]
    argv = body["next_actions"][0]["argv"]
    assert argv[-2:] == ["--if-hash", result["plan_hash"]] and "--set-status" in argv and "--section" in argv
    assert _bind(root, "--idea", "doc:ideas/a.md", "--apply")[2] == "usage.error"  # no --if-hash
    assert _bind(root, "--idea", "doc:ideas/a.md", "--idea", "doc:ideas/b.md", "--section", "Предложение",
                 "--set-status", "planned", "--if-hash", "stale")[2] == "write.hash_mismatch"
    code, body, _ = _bind(root, "--idea", "doc:ideas/a.md", "--idea", "doc:ideas/b.md", "--section", "Предложение",
                          "--set-status", "planned", "--apply", "--if-hash", result["plan_hash"])
    assert code == 0 and body["data"]["result"]["applied"] is True
    assert body["next_actions"][0]["argv"][-3:-1] == ["portfolio", "--root"]
    text = (root / "plan" / "w1.md").read_text(encoding="utf-8")
    assert 'covers: ["doc:ideas/a.md", "doc:ideas/b.md"]' in text and "ideas/b.md#section:Предложение@sha256:" in text
    assert text.endswith("# Волна 1: Итог\n\n- **Суть простыми словами:** правим src/x.py\n\n## Задачи\n\nТело.\n")
    assert "status: planned" in (root / "ideas" / "a.md").read_text(encoding="utf-8")
    code, body, _ = _bind(root, "--idea", "doc:ideas/a.md", "--section", "Предложение", "--set-status", "planned")
    assert body["data"]["result"]["applied"] is False and "plan_hash" not in body["data"]["result"]
    assert body["guidance"]["items"][0]["code"] == "plan.bind_nothing"
    assert _invoke("stale", "--root", str(root))[1]["data"]["result"]["stale"] == 0


def test_plan_bind_replaces_drifted_anchor(tmp_path):
    root = _plan_dataset(tmp_path)
    code, body, _ = _bind(root, "--idea", "doc:ideas/a.md")
    _bind(root, "--idea", "doc:ideas/a.md", "--apply", "--if-hash", body["data"]["result"]["plan_hash"])
    idea = root / "ideas" / "a.md"
    idea.write_text(idea.read_text(encoding="utf-8") + "\nДобавка.\n", encoding="utf-8")
    code, body, _ = _bind(root, "--idea", "doc:ideas/a.md")
    result = body["data"]["result"]
    assert result["covers_added"] == [] and result["anchors_added"] == []
    assert [pair["new"].split("@")[0] for pair in result["anchors_replaced"]] == ["ideas/a.md"]


@pytest.mark.parametrize(("args", "expected"), [
    (["--idea", "doc:ideas/a.md", "--idea", "doc:ideas/a.md"], "usage.error"),
    (["--idea", "doc:ideas/a.md", "--preview", "--apply"], "usage.error"),
    (["--idea", "doc:ideas/missing.md"], "docs.not_found"),
    (["--idea", "doc:plan/w1.md"], "plan.bind_not_idea"),
    (["--idea", "doc:ideas/a.md", "--section", "Нет такого"], "staleness.anchor_unresolved"),
    (["--idea", "doc:ideas/a.md", "--set-status", "nonsense"], "docs.status_not_allowed"),
])
def test_plan_bind_errors(tmp_path, args, expected):
    assert _bind(_plan_dataset(tmp_path), *args)[2] == expected


def test_plan_bind_target_must_be_plan(tmp_path):
    root = _plan_dataset(tmp_path)
    code, _body, error = _invoke("plan", "bind", "--root", str(root), "--plan", "doc:ideas/b.md",
                                 "--idea", "doc:ideas/a.md")
    assert error == "plan.bind_not_plan"


def test_plan_binding_string_covers(tmp_path):
    from todoc.application.plan_bind import plan_binding
    root = _plan_dataset(tmp_path)
    plan = root / "plan" / "w1.md"
    plan.write_text(plan.read_text(encoding="utf-8").replace("wave: 1\n", 'wave: 1\ncovers: doc:ideas/a.md\n'
                                                             'derived_from: " "\n'), encoding="utf-8")
    entry = {"document_id": "doc:plan/w1.md", "path": "plan/w1.md", "doc_type": "plan", "format": "markdown"}
    idea = {"document_id": "doc:ideas/a.md", "path": "ideas/a.md", "doc_type": "idea", "format": "markdown"}
    result = plan_binding(root, entry, [idea], None)
    assert result["covers_added"] == [] and len(result["anchors_added"]) == 1
    assert 'covers: ["doc:ideas/a.md"]' in result["new_text"]


# --- docs status: several --id ----------------------------------------------------


def test_docs_status_many_ids(tmp_path):
    root = _plan_dataset(tmp_path)
    ids = ["--id", "doc:ideas/a.md", "--id", "doc:ideas/b.md"]
    code, body, _ = _invoke("docs", "status", "--root", str(root), *ids)
    assert body["data"]["result"] == {"items": [{"id": "doc:ideas/a.md", "status": "captured"},
                                                {"id": "doc:ideas/b.md", "status": "captured"}]}
    code, body, _ = _invoke("docs", "status", "--root", str(root), *ids, "--set", "planned")
    result = body["data"]["result"]
    assert result["applied"] is False and [row["id"] for row in result["items"]] == ["doc:ideas/a.md", "doc:ideas/b.md"]
    code, body, _ = _invoke("docs", "status", "--root", str(root), *ids, "--set", "planned",
                            "--apply", "--if-hash", result["plan_hash"])
    assert code == 0 and [row["applied"] for row in body["data"]["result"]["items"]] == [True, True]
    assert all("status: planned" in (root / "ideas" / f"{n}.md").read_text(encoding="utf-8") for n in "ab")


def test_docs_status_many_ids_validates_before_writing(tmp_path):
    root = _plan_dataset(tmp_path)
    before = (root / "ideas" / "a.md").read_text(encoding="utf-8")
    code, _body, error = _invoke("docs", "status", "--root", str(root), "--id", "doc:ideas/a.md",
                                 "--id", "doc:plan/w1.md", "--set", "planned", "--apply")
    assert error == "docs.status_not_allowed" and (root / "ideas" / "a.md").read_text(encoding="utf-8") == before
    assert _invoke("docs", "status", "--root", str(root), "--id", "doc:ideas/a.md",
                   "--id", "doc:ideas/a.md")[2] == "usage.error"


def test_docs_status_many_ids_reports_drift(tmp_path):
    root = _plan_dataset(tmp_path)
    code, body, _ = _bind(root, "--idea", "doc:ideas/a.md", "--idea", "doc:ideas/b.md")
    _bind(root, "--idea", "doc:ideas/a.md", "--idea", "doc:ideas/b.md", "--apply",
          "--if-hash", body["data"]["result"]["plan_hash"])
    ids = ["--id", "doc:ideas/a.md", "--id", "doc:ideas/b.md"]
    code, body, _ = _invoke("docs", "status", "--root", str(root), *ids, "--set", "planned")
    code, body, _ = _invoke("docs", "status", "--root", str(root), *ids, "--set", "planned", "--apply",
                            "--if-hash", body["data"]["result"]["plan_hash"])
    assert body["data"]["result"]["dependents_drifted"] == ["plan/w1.md"]
    assert body["next_actions"][0]["argv"][-1] == "plan/w1.md"


def test_docs_status_reads_json_document_as_no_status(tmp_path):
    root = _plan_dataset(tmp_path)
    (root / "data.json").write_text('{"status": "x"}\n', encoding="utf-8")
    code, body, _ = _invoke("docs", "status", "--root", str(root), "--id", "doc:data.json", "--id", "doc:ideas/a.md")
    assert body["data"]["result"]["items"] == [{"id": "doc:data.json", "status": None},
                                               {"id": "doc:ideas/a.md", "status": "captured"}]
