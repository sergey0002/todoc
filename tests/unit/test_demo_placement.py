"""Demo folder layers (wave 2, tasks 4–5): ``allowed_doc_types`` per §4.3 and no misplaced documents."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO = REPO_ROOT / "demo"
TODOC = DEMO / "projects" / "todoc"
LAYERS = {
    "idea": ["idea"],
    "plan": ["plan", "after_plan", "roadmap"],
    "state": ["state_doc", "spec_doc", "architecture_doc"],
    "notes": ["note"],
    "research": ["research_report", "research_note", "competitive_analysis"],
    "audit": ["audit_report"],
}


def _descriptor(kind: str, type_id: str) -> dict:
    return json.loads((DEMO / ".todoc" / kind / type_id / "type.json").read_text(encoding="utf-8"))


def _doc_type(path: Path) -> str | None:
    match = re.search(r"^doc_type:\s*(\S+)\s*$", path.read_text(encoding="utf-8").split("\n---", 1)[0], re.M)
    return match.group(1) if match else None


@pytest.mark.parametrize("dir_type", sorted(LAYERS))
def test_demo_layers_declare_allowed_doc_types(dir_type: str) -> None:
    descriptor = _descriptor("dir_types", dir_type)
    assert descriptor["allowed_doc_types"] == LAYERS[dir_type]
    assert descriptor["kind"] == "dir_type" and descriptor["description"].strip()


def test_demo_audits_rule_and_types() -> None:
    rules = json.loads((DEMO / ".todoc/rules/directory-rules.json").read_text(encoding="utf-8"))["rules"]
    audits = next(rule for rule in rules if rule["id"] == "demo-dir-audits")
    assert audits["match"] == {"kind": "directory", "basename": "audits"} and audits["assign"] == {"dir_type": "audit"}
    report = _descriptor("doc_types", "audit_report")
    assert report["required_sections"] == ["## Вердикт"]
    assert report["any_of_sections"] == ["## Находки", "## P0 — критические баги (все доказаны эмпирически)"]
    template = (DEMO / ".todoc/doc_types/audit_report/template.md").read_text(encoding="utf-8")
    assert re.findall(r"^## .+$", template, re.M) == ["## Охват и метод", "## Вердикт", "## Находки", "## Действия"]
    explanation = _descriptor("doc_types", "explanation")
    assert explanation["required_sections"] == ["## Связанные тексты"]
    assert set(explanation["prompts"]) == {"create", "read", "edit", "delete"}


def test_demo_plan_folder_holds_plans_only() -> None:
    for path in sorted((TODOC / "plan").glob("*.md")):
        assert _doc_type(path) in LAYERS["plan"], path


def test_demo_misplaced_documents_moved() -> None:
    assert (TODOC / "audits/benchmark.md").is_file() and not (TODOC / "state/15-benchmark.md").exists()
    assert _doc_type(TODOC / "audits/benchmark.md") == "audit_report"
    assert (TODOC / ".research/competitive-analysis.md").is_file()
    assert (TODOC / "constitution/constitution.md").is_file()
    # docs intake 2026-12-09: the verbatim copy was retired (stage 7.5 "CI" was false → ADR-0006);
    # the plan lives on as the docs/ snapshot on GitHub.
    assert not (TODOC / "archive/plan/implementation-plan.md").exists()
    assert (TODOC / "adr/0006-no-ci.md").is_file()
    explanations = sorted((TODOC / "user/explanation").glob("*.md"))
    assert len(explanations) == 6
    assert {_doc_type(path) for path in explanations} == {"explanation"}


def test_demo_has_no_placement_errors() -> None:
    from todoc.service import DatasetContext

    ctx = DatasetContext(DEMO)
    diagnostics = ctx.scan_and_validate(write_cache=False)[4]
    assert [d["path"] for d in diagnostics if d["code"] == "folder.doc_type_not_allowed"] == []


def _rule(rule_id: str) -> tuple[int, dict]:
    rules = json.loads((DEMO / ".todoc/rules/directory-rules.json").read_text(encoding="utf-8"))["rules"]
    return next((index, rule) for index, rule in enumerate(rules) if rule["id"] == rule_id)


def _rule_index(rule_id: str) -> int:
    return _rule(rule_id)[0]


def test_demo_plan_folder_rule() -> None:
    index, rule = _rule("demo-plan-folder")
    assert rule["match"] == {"kind": "directory", "main_doc_type": "plan"}
    assert rule["assign"] == {"dir_type": "plan_folder"} and index > _rule_index("reserved-plan")
    descriptor = _descriptor("dir_types", "plan_folder")
    assert descriptor["allowed_doc_types"] == ["plan", "task_context", "research_report", "audit_report", "note"]
    assert descriptor["kind"] == "dir_type" and descriptor["description"].strip()
    assert "план" in _descriptor("dir_types", "tasks")["description"]


def test_demo_agents_rule() -> None:
    index, rule = _rule("demo-dir-agents")
    assert rule["match"] == {"kind": "directory", "glob": "**/harness/agents"}
    assert rule["assign"] == {"dir_type": "agents"} and index > _rule_index("demo-dir-skill")
    descriptor = _descriptor("dir_types", "agents")
    assert descriptor["allowed_doc_types"] == ["agent_role"] and descriptor["description"].strip()


def test_demo_contexts_rule() -> None:
    index, rule = _rule("demo-dir-contexts")
    assert rule["match"] == {"kind": "directory", "basename": "contexts"}
    assert rule["assign"] == {"dir_type": "contexts"} and index > _rule_index("demo-dir-agents")
    descriptor = _descriptor("dir_types", "contexts")
    assert descriptor["allowed_doc_types"] == ["task_context"] and "subject" in descriptor["description"]
