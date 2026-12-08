"""Kilo subagent configs from ``agent_role`` documents (wave 18, task 7): tools/gen_kilo_agents.py."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location("gen_kilo_agents", REPO / "tools" / "gen_kilo_agents.py")
gk = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("gen_kilo_agents", gk)
_SPEC.loader.exec_module(gk)  # type: ignore[union-attr]

SEVEN = ["researcher", "context-manager", "planner", "auditor", "coder", "reviewer", "tester"]


def role_text(title: str, *, mode: str = "subagent", model_class: str = "cheap", extra: str = "",
              body: str = "Пишет код.") -> str:
    return (f"---\ntitle: \"{title}\"\ndoc_type: agent_role\ndescription: \"{title}: роль.\"\nmode: \"{mode}\"\n"
            f"model_class: \"{model_class}\"\npermission_edit: \"allow\"\npermission_bash: \"ask\"\n{extra}---\n\n"
            f"# {title}\n\nВводная строка.\n\n## Роль\n\n{body}\n\n## Что получаешь\n\nПоручение.\n\n"
            f"## Что отдаёшь\n\nИтог.\n\n## Скилы\n\n- `process/x`\n\n## Запреты\n\n- Не спрашивай человека.\n")


@pytest.fixture
def kb(tmp_path: Path) -> Path:
    root = tmp_path / "kb"
    agents = root / "projects/core/harness/agents"
    agents.mkdir(parents=True)
    (agents / "coder.md").write_text(role_text("Кодер", extra="temperature: 0.2\nsteps: 40\n"), encoding="utf-8")
    task = "permission_task: [" + ", ".join(f'"{name}"' for name in SEVEN) + "]\n"
    (agents / "orchestrator.md").write_text(role_text("Оркестратор", mode="primary", model_class="smart", extra=task),
                                            encoding="utf-8")
    (agents / "notes.md").write_text("---\ntitle: N\ndoc_type: note\n---\n# N\n", encoding="utf-8")
    schema = root / ".todoc/doc_types/agent_role/schema.json"
    schema.parent.mkdir(parents=True)
    schema.write_text((REPO / "demo/.todoc/doc_types/agent_role/schema.json").read_text(encoding="utf-8"),
                      encoding="utf-8")
    return root


def models(tmp_path: Path, mapping: dict) -> Path:
    path = tmp_path / "models.json"
    path.write_text(json.dumps(mapping), encoding="utf-8")
    return path


def run(kb: Path, out: Path, *extra: str, capsys=None) -> tuple[int, dict]:
    code = gk.main(["--root", str(kb), "--out", str(out), *extra])
    report = json.loads(capsys.readouterr().out) if capsys is not None else {}
    return code, report


def unmapped(report: dict) -> list[dict]:
    """``model_class_unmapped`` warnings (the fixture's orchestrator also names roles the base lacks)."""
    return [w for w in report["warnings"] if w["code"] == "model_class_unmapped"]


def frontmatter(text: str) -> str:
    return text.split("---\n", 2)[1]


def test_render_frontmatter_kilo(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    code, report = run(kb, out, "--models", str(models(tmp_path, {"cheap": "openrouter/qwen", "smart": "x/y"})),
                       capsys=capsys)
    assert code == 0 and report["changed"] == ["coder.md", "orchestrator.md"]
    assert unmapped(report) == []
    fm = frontmatter((out / "coder.md").read_text(encoding="utf-8"))
    assert fm == ('description: "Кодер: роль."\nmode: subagent\nmodel: openrouter/qwen\ntemperature: 0.2\nsteps: 40\n'
                  'permission:\n  edit: allow\n  bash: ask\n')
    assert not (out / "notes.md").exists()


def test_unmapped_class_omits_model_and_warns(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    code, report = run(kb, out, "--models", str(models(tmp_path, {"smart": "<provider/model>"})), capsys=capsys)
    assert code == 0
    assert "model:" not in frontmatter((out / "coder.md").read_text(encoding="utf-8"))
    assert "model:" not in frontmatter((out / "orchestrator.md").read_text(encoding="utf-8"))
    assert [w["role"] for w in unmapped(report)] == ["coder", "orchestrator"]


def test_orchestrator_task_permission(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    run(kb, out, capsys=capsys)
    fm = frontmatter((out / "orchestrator.md").read_text(encoding="utf-8"))
    task = fm.split("  task:\n", 1)[1]
    assert task.splitlines() == ['    "*": deny', *[f"    {name}: allow" for name in SEVEN]]
    assert "task:" not in frontmatter((out / "coder.md").read_text(encoding="utf-8"))


def test_unknown_task_role_warns(kb, tmp_path, capsys):
    (kb / "projects/core/harness/agents/coder.md").write_text(
        role_text("Кодер", extra='permission_task: ["ghost"]\n'), encoding="utf-8")
    _, report = run(kb, tmp_path / "agents", capsys=capsys)
    codes = [(w["code"], w["role"]) for w in report["warnings"]]
    assert ("task_role_unknown", "coder") in codes


def test_project_override_wins(kb, tmp_path, capsys):
    own = kb / "projects/shop/harness/agents/coder.md"
    own.parent.mkdir(parents=True)
    own.write_text(role_text("Кодер магазина", body="Пишет код магазина."), encoding="utf-8")
    out = tmp_path / "agents"
    run(kb, out, "--project", "shop", capsys=capsys)
    text = (out / "coder.md").read_text(encoding="utf-8")
    assert "Пишет код магазина." in text and "from projects/shop/harness/agents/coder.md" in text
    run(kb, out, capsys=capsys)
    assert "Пишет код магазина." not in (out / "coder.md").read_text(encoding="utf-8")


def test_flat_dataset_roles(tmp_path, capsys):
    root = tmp_path / "flat"
    (root / "harness/agents").mkdir(parents=True)
    (root / "harness/agents/solo.md").write_text(role_text("Соло", extra="steps: 7\n"), encoding="utf-8")
    out = tmp_path / "agents"
    code, report = run(root, out, capsys=capsys)
    assert code == 0 and report["changed"] == ["solo.md"]
    assert "steps: 7" in (out / "solo.md").read_text(encoding="utf-8")


def test_marker_and_tail(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    run(kb, out, capsys=capsys)
    coder = (out / "coder.md").read_text(encoding="utf-8")
    body = coder.split("---\n", 2)[2]
    assert body.splitlines()[0] == ("<!-- generated by tools/gen_kilo_agents.py from projects/core/harness/agents/"
                                    "coder.md; edit the role in the knowledge base -->")
    for section in ("## Роль", "## Что получаешь", "## Что отдаёшь", "## Скилы", "## Запреты", "Пишет код."):
        assert section in body
    assert "Вводная строка." in body
    assert "todoc docs read --id" in body and "todoc flows step --id" in body and "todoc skills read --path" in body
    assert "evidence_refs" in body and "человеку вопросов не задавать" in body
    assert "вопросы человеку — только твои" not in body
    orchestrator = (out / "orchestrator.md").read_text(encoding="utf-8")
    assert "вопросы человеку — только твои" in orchestrator and "человеку вопросов не задавать" not in orchestrator


def test_foreign_files_untouched(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    out.mkdir()
    (out / "mine.md").write_text("my own agent\n", encoding="utf-8")
    (out / "coder.md").write_text("hand-made coder\n", encoding="utf-8")
    (out / "readme.txt").write_text("x\n", encoding="utf-8")
    code, report = run(kb, out, capsys=capsys)
    assert code == 0
    assert (out / "mine.md").read_text(encoding="utf-8") == "my own agent\n"
    assert (out / "coder.md").read_text(encoding="utf-8") == "hand-made coder\n"
    assert ("foreign_file", "coder") in [(w["code"], w["role"]) for w in report["warnings"]]
    assert report["changed"] == ["orchestrator.md"] and report["removed"] == []


def test_removed_role_file_deleted(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    run(kb, out, capsys=capsys)
    (kb / "projects/core/harness/agents/coder.md").unlink()
    code, report = run(kb, out, capsys=capsys)
    assert code == 0 and report["removed"] == ["coder.md"] and not (out / "coder.md").exists()


def test_check_exit_code(kb, tmp_path, capsys):
    out = tmp_path / "agents"
    code, report = run(kb, out, "--check", capsys=capsys)
    assert code == 1 and report["check"] is True and report["changed"] == ["coder.md", "orchestrator.md"]
    assert not out.exists()
    run(kb, out, capsys=capsys)
    assert run(kb, out, "--check", capsys=capsys)[0] == 0
    (out / "coder.md").write_text((out / "coder.md").read_text(encoding="utf-8") + "drift\n", encoding="utf-8")
    code, report = run(kb, out, "--check", capsys=capsys)
    assert code == 1 and report["changed"] == ["coder.md"]
    assert (out / "coder.md").read_text(encoding="utf-8").endswith("drift\n")


def test_missing_models_file_is_unmapped(kb, tmp_path, capsys):
    code, report = run(kb, tmp_path / "agents", "--models", str(tmp_path / "absent.json"), capsys=capsys)
    assert code == 0 and len(unmapped(report)) == 2


def test_kilo_agents_up_to_date(capsys):
    """Gate: the repository's .kilo/agents match the demo roles."""
    code = gk.main(["--root", str(REPO / "demo"), "--project", "todoc", "--out", str(REPO / ".kilo/agents"),
                    "--models", str(REPO / ".kilo/absent-models.json"), "--check"])
    report = json.loads(capsys.readouterr().out)
    assert code == 0, report
