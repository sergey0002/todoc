"""``todoc context --for`` end to end (wave 19, task 18 step 4): drafts for a plan, a task, a bug and a project."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.application.context_pack import SECTIONS
from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError

REPO = Path(__file__).resolve().parents[2]
HASHED = re.compile(r"@sha256:[0-9a-f]{64}$")

PLAN = """---
title: W
doc_type: plan
---
# W — план

> **Исполнителю:** читай план.

**Цель:** перенос работает с двойником.
**Стек:** Python.

Исследование [r](research/r.md), баг [b](../../bugs/bug-1.md).

## 1. Критерии успеха

- `docs move` → ok.

## 3. Глобальные ограничения

- Покрытие 100 %.

## Задача 1: старт

**Файлы:**
- Modify: `src/x.py`

Сделать x без поломки y.

## 7. Риски

- Не трогать валидатор.
"""
RESEARCH = "---\ntitle: R\ndoc_type: research_report\n---\n# R\n\n## Выводы\n\nМарkdown важнее.\n"
BUG = """---
title: BUG-1 перенос
doc_type: bug_report
status: open
---
# BUG-1 перенос

## Сводка

`docs move` отказывает при двойнике.

## Шаги воспроизведения

1. `todoc docs move …`

## Ожидаемое поведение

Перенос проходит.
"""
HOME = """---
title: Проект P
---
# Проект P

Проект P: перенос документов без потерь.

- [ADR-1](adr/0001-files.md)
- [план](plan/w/w.md)
- [набор тестов](records/test_suites/unit-x.json)
- [модуль](records/code_modules/x.json)
- [термин](glossary/twin.md)
"""
ADR = "---\ntitle: ADR-1 Файлы — истина\ndoc_type: adr\nstatus: accepted\n---\n# ADR-1\n\n## Решение\n\nФайлы.\n"
TERM = "---\ntitle: Двойник\ndoc_type: glossary_entry\n---\n# Двойник\n\n## Определение\n\nЗапись.\n"
TASK = {"record_id": "task:p-01-start", "entity_type": "task", "title": "Старт переноса",
        "plan": "doc:projects/p/plan/w/w.md", "plan_section": "Задача 1: старт", "agent": "coder2",
        "files": {"modify": ["src/x.py"], "test": ["tests/test_x.py"]},
        "steps": [{"text": "тест", "verify": "pytest tests/test_x.py -q", "expected": "1 failed"},
                  {"text": "код", "verify": "pytest -q"}]}
SUITE = {"record_id": "test_suite:p-unit-x", "entity_type": "test_suite", "title": "tests/test_x.py",
         "facts": {"path": "tests/test_x.py", "test_count": 2}}
MODULE = {"record_id": "code_module:p-x", "entity_type": "code_module", "title": "x", "facts": {"path": "src/x.py"}}


def _write(root: Path, rel: str, text: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _doc_type(root: Path, type_id: str) -> None:
    _write(root, f".todoc/doc_types/{type_id}/type.json", json.dumps({
        "schema_version": 1, "type_id": type_id, "version": 1, "kind": "doc_type", "description": f"{type_id}.",
        "format": "markdown"}))


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-ctx")
    shutil.copytree(REPO / "demo/.todoc/doc_types/task_context", root / ".todoc/doc_types/task_context")
    for type_id in ("plan", "research_report", "bug_report", "adr"):
        _doc_type(root, type_id)
    for slug in ("core", "p", "q"):
        _write(root, f"projects/{slug}/.config.json", json.dumps({"schema_version": 1, "title": slug}))
    files = {"projects/p/HOME.md": HOME, "projects/p/plan/w/w.md": PLAN, "projects/p/plan/w/research/r.md": RESEARCH,
             "projects/p/bugs/bug-1.md": BUG, "projects/p/adr/0001-files.md": ADR, "projects/p/glossary/twin.md": TERM,
             "projects/q/HOME.md": "# Q\n\nЧужой проект.\n"}
    for rel, text in files.items():
        _write(root, rel, text)
    for rel, value in {"projects/p/plan/w/tasks/01-start.json": TASK,
                       "projects/p/records/test_suites/unit-x.json": SUITE,
                       "projects/p/records/code_modules/x.json": MODULE}.items():
        _write(root, rel, json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def ok(result) -> dict:
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)["data"]["result"]


def fail(result) -> str:
    assert result.exit_code != 0, result.output
    assert isinstance(result.exception, TodocError), (result.output, result.exception)
    return result.exception.code


def draft(root, subject, *extra) -> dict:
    return ok(run(root, "context", "--project", "p", "--for", subject, *extra))


def test_draft_for_plan(root):
    pack = draft(root, "doc:projects/p/plan/w/w.md")
    assert pack["path"] == "projects/p/plan/w/context.md" and list(pack["sections"]) == list(SECTIONS)
    attrs = pack["attributes"]
    assert attrs["subject"] == ["doc:projects/p/plan/w/w.md"] and attrs["plan"] == "doc:projects/p/plan/w/w.md"
    assert attrs["purpose"] == "task" and attrs["prepared_for"] == {"role": "coder", "model_class": "smart"}
    assert attrs["prepared_by"] == {"role": "context-manager", "model_class": "cheap"} and attrs["as_of"]
    sections = pack["sections"]
    assert sections["Постановка"][0].startswith("> **Цель:** перенос работает с двойником.")
    assert any("«3. Глобальные ограничения»" in line for line in sections["Ограничения"])
    assert any("«1. Критерии успеха»" in line for line in sections["Цель и критерий готовности"])
    assert any("«7. Риски»" in line for line in sections["Что пробовали и чего не делать"])
    facts = "\n".join(sections["Факты и ссылки"])
    assert facts.index("research/r.md") < facts.index("bugs/bug-1.md")  # research before bugs
    assert attrs["derived_from"] and all(HASHED.search(anchor) for anchor in attrs["derived_from"])
    assert pack["chars"] <= 8000 and pack["omitted"] == 0 and "<!-- ЗАПОЛНИ" in pack["markdown"]


def test_draft_for_task(root):
    pack = draft(root, "task:p-01-start")
    assert pack["path"] == "projects/p/contexts/p-01-start-task.md" and pack["subject"]["kind"] == "record"
    sections = pack["sections"]
    assert sections["Цель и критерий готовности"][0].startswith("- Старт переноса — `task:p-01-start`")
    assert sections["Постановка"][0].startswith("> Сделать x без поломки y.")  # file list skipped
    assert sections["Где смотреть"] == ["- `src/x.py` (modify).", "- `tests/test_x.py` (test)."]
    assert sections["Как проверить"] == ["- `pytest tests/test_x.py -q` → 1 failed.", "- `pytest -q`."]
    assert any(line.startswith("- план: W") for line in sections["Факты и ссылки"])
    assert pack["attributes"]["prepared_for"]["role"] == "coder2" and "plan" not in pack["attributes"]


def test_recipient_overrides_role(root):
    result = run(root, "context", "--project", "p", "--for", "projects/p/bugs/bug-1.md", "--recipient", "tester")
    assert ok(result)["attributes"]["prepared_for"]["role"] == "tester"
    argv = json.loads(result.stdout)["next_actions"][0]["argv"]
    assert argv[argv.index("--recipient") + 1] == "tester"


def test_draft_for_bug(root):
    pack = draft(root, "projects/p/bugs/bug-1.md", "--purpose", "review")
    assert pack["path"] == "projects/p/contexts/bug-1-review.md"
    assert pack["attributes"]["prepared_for"]["role"] == "reviewer"
    sections = pack["sections"]
    assert sections["Постановка"][0].startswith("> `docs move` отказывает при двойнике.")
    assert any("«Шаги воспроизведения»" in line for line in sections["Как проверить"])
    assert any("«Ожидаемое поведение»" in line for line in sections["Цель и критерий готовности"])
    assert any("doc:projects/p/plan/w/w.md" in line for line in sections["Факты и ссылки"])


def test_draft_for_project(root):
    pack = draft(root, "projects/p/HOME.md", "--purpose", "onboarding")
    assert pack["path"] == "projects/p/contexts/p-onboarding.md"
    sections = pack["sections"]
    assert sections["Постановка"][0].startswith("> Проект P: перенос документов без потерь.")
    assert any("ADR-1" in line for line in sections["Принятые решения"])
    assert any("Двойник" in line for line in sections["Термины"])
    assert any("test_suite:p-unit-x" in line for line in sections["Где смотреть"])
    assert sections["Как проверить"] == ["- `pytest tests/test_x.py -q` → passed."]
    assert any("#/record_id@sha256:" in anchor for anchor in pack["attributes"]["derived_from"])


def test_budget_cuts_the_tail(root):
    pack = draft(root, "projects/p/HOME.md", "--budget", "900")
    assert pack["truncated"] and pack["omitted"] > 0
    assert pack["sections"]["Не включено"][-1].startswith(f"- Не вошло в бюджет 900: {pack['omitted']} строк")


def test_write_preview_apply(root):
    base = ["context", "--project", "p", "--for", "projects/p/bugs/bug-1.md"]
    preview = ok(run(root, *base, "--write", "--preview"))
    assert preview["preview"] and preview["plan"]["target_path"] == "projects/p/contexts/bug-1-task.md"
    assert fail(run(root, *base, "--write", "--apply", "--if-hash", "sha256:stale")) == "write.hash_mismatch"
    applied = ok(run(root, *base, "--write", "--apply", "--if-hash", preview["plan_hash"]))
    assert applied["applied"] and applied["doc_type"] == "task_context" and applied["omitted"] == 0
    text = (root / applied["path"]).read_text(encoding="utf-8")
    assert 'subject: ["doc:projects/p/bugs/bug-1.md"]' in text and "budget: 8000" in text
    run(root, "sync", "--apply")
    codes = {d["code"] for d in json.loads(run(root, "validate", "--all").stdout)["diagnostics"]
             if d["path"] == applied["path"]}
    assert "context.placeholder" in codes  # a draft: the model finishes it
    assert not codes & {"context.subject_unresolved", "context.anchor_unhashed", "document.schema_violation",
                        "structure.missing_section"}
    assert fail(run(root, *base, "--write", "--preview")) == "docs.target_exists"


@pytest.mark.parametrize("args", [
    ["--for", "task:p-01-start", "--change", "c-1"],
    ["--for", "task:p-01-start", "--with-diff"],
    ["--write"],
    ["--for", "task:p-01-start", "--preview"],
    ["--for", "task:p-01-start", "--write", "--preview", "--apply"],
    [],
    ["--change", "c-1", "--recipient", "tester"],
])
def test_usage_errors(root, args):
    assert fail(run(root, "context", "--project", "p", *args)) == "usage.error"


def test_unknown_subject(root):
    assert fail(run(root, "context", "--project", "p", "--for", "task:nope")) == "context.subject_unresolved"


def test_subject_outside_scope(root):
    assert fail(run(root, "context", "--project", "p", "--no-core", "--for",
                    "projects/q/HOME.md")) == "project.out_of_scope"


def test_flat_dataset_without_type(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    flat = tmp_path / "flat"
    flat.mkdir()
    init_dataset(flat)
    _write(flat, "notes/n.md", "# N\n\nЗаметка без разделов.\n")
    pack = ok(run(flat, "context", "--for", "notes/n.md"))
    assert pack["path"] == "contexts/n-task.md" and "<!-- ЗАПОЛНИ: раздел не собран" in pack["markdown"]
    assert pack["sections"]["Постановка"][0].startswith("> Заметка без разделов.")
    assert fail(run(flat, "context", "--for", "notes/n.md", "--write", "--preview")) == "types.unknown"
    shutil.copytree(REPO / "demo/.todoc/doc_types/task_context", flat / ".todoc/doc_types/task_context")
    preview = ok(run(flat, "context", "--for", "notes/n.md", "--write", "--preview"))
    assert preview["plan"]["target_path"] == "contexts/n-task.md"


def test_target_exists_offers_read_and_other_purpose(root):
    """bug-context-for-spec-docs-share-one-path: second spec.md names the occupied package and a free purpose."""
    from todoc.output.guidance import _catalog

    _doc_type(root, "note")
    for name in ("a", "b"):
        _write(root, f"projects/p/specs/{name}/spec.md",
               f"---\ntitle: Спека {name}\ndoc_type: note\n---\n# Спека {name}\n\nТекст {name}.\n")
    base = ["context", "--project", "p"]
    preview = ok(run(root, *base, "--for", "projects/p/specs/a/spec.md", "--write", "--preview"))
    applied = ok(run(root, *base, "--for", "projects/p/specs/a/spec.md", "--write", "--apply",
                     "--if-hash", preview["plan_hash"]))
    assert applied["path"] == "projects/p/contexts/spec-task.md"
    _write(root, "projects/p/contexts/spec-review.md",
           "---\ntitle: Занятый обзор\ndoc_type: note\n---\n# Занятый обзор\n")
    conflict = run(root, *base, "--for", "projects/p/specs/b/spec.md", "--write", "--preview")
    assert conflict.exit_code != 0
    exc = conflict.exception
    assert exc.code == "docs.target_exists"
    read_actions = [a for a in exc.next_actions if "docs" in a["argv"] and "read" in a["argv"]]
    assert read_actions and "doc:projects/p/contexts/spec-task.md" in read_actions[0]["argv"]
    purpose_actions = [a for a in exc.next_actions if "--purpose" in a["argv"]]
    assert purpose_actions
    alternative = purpose_actions[0]["argv"][purpose_actions[0]["argv"].index("--purpose") + 1]
    assert alternative == "research"  # task is current, review is taken
    assert _catalog()["docs.target_exists"] != _catalog()["usage.error"]
    alt_preview = ok(run(root, *base, "--for", "projects/p/specs/b/spec.md", "--purpose", alternative,
                         "--write", "--preview"))
    assert alt_preview["plan"]["target_path"] == f"projects/p/contexts/spec-{alternative}.md"
    # plan folder has a fixed context.md: no alternative purpose, only reading the occupied package
    plan_preview = ok(run(root, *base, "--for", "projects/p/plan/w/w.md", "--write", "--preview"))
    assert plan_preview["plan"]["target_path"] == "projects/p/plan/w/context.md"
    ok(run(root, *base, "--for", "projects/p/plan/w/w.md", "--write", "--apply",
           "--if-hash", plan_preview["plan_hash"]))
    plan_conflict = run(root, *base, "--for", "projects/p/plan/w/w.md", "--recipient", "tester",
                        "--write", "--preview")
    assert plan_conflict.exception.code == "docs.target_exists"
    assert [a for a in plan_conflict.exception.next_actions if "read" in a["argv"]]
    assert not [a for a in plan_conflict.exception.next_actions if "--purpose" in a["argv"]]
    # non-empty recipient is kept in the alternative-purpose action
    recursive = run(root, *base, "--for", "projects/p/specs/b/spec.md", "--recipient", "tester",
                    "--write", "--preview")
    assert recursive.exception.code == "docs.target_exists"
    alt_action = [a for a in recursive.exception.next_actions if "--purpose" in a["argv"]][0]
    assert "--recipient" in alt_action["argv"]


def test_markdown_output(root):
    result = run(root, "context", "--project", "p", "--for", "projects/p/bugs/bug-1.md", "--output", "markdown")
    assert result.exit_code == 0 and "## Постановка" in result.output
