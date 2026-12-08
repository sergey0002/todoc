"""Eight subagent roles of core (wave 18, task 6): ``agent_role`` documents in ``harness/agents/``."""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from todoc.adapters.formats.markdown import parse_markdown
from todoc.typing_system.document_metadata import normalize_markdown_attributes

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENTS = REPO_ROOT / "demo/projects/core/harness/agents"
SKILLS = REPO_ROOT / "demo/projects/core/harness/skills"
SCHEMA = json.loads((REPO_ROOT / "demo/.todoc/doc_types/agent_role/schema.json").read_text(encoding="utf-8"))
ROLES = {"orchestrator", "researcher", "context-manager", "planner", "auditor", "coder", "reviewer", "tester"}
SECTIONS = ["Роль", "Что получаешь", "Что отдаёшь", "Скилы", "Запреты"]
#: Skills written by wave 18, task 8; that task empties this set.
PENDING_SKILLS = {"process/team-task", "process/task-context", "process/task-audit"}


def roles() -> dict[str, dict]:
    out = {}
    for path in sorted(AGENTS.glob("*.md")):
        doc = parse_markdown(path.read_text(encoding="utf-8"))
        out[path.stem] = {"fm": normalize_markdown_attributes(doc.front_matter, [(SCHEMA, "schema")]),
                          "headings": [h.title for h in doc.headings if h.level == 2]}
    return out


def test_eight_roles_of_kind_agent_role():
    found = roles()
    assert set(found) == ROLES
    validator = Draft202012Validator(SCHEMA)
    for name, role in found.items():
        assert role["fm"]["doc_type"] == "agent_role", name
        assert role["headings"] == SECTIONS, name
        assert list(validator.iter_errors(role["fm"])) == [], name


def test_only_orchestrator_is_primary_and_calls_the_rest():
    found = roles()
    assert [name for name, role in found.items() if role["fm"]["mode"] == "primary"] == ["orchestrator"]
    assert set(found["orchestrator"]["fm"]["permission_task"]) == ROLES - {"orchestrator"}
    assert all("permission_task" not in role["fm"] for name, role in found.items() if name != "orchestrator")
    classes = {name: role["fm"]["model_class"] for name, role in found.items()}
    assert {name for name, cls in classes.items() if cls == "smart"} == {"orchestrator", "planner", "auditor"}


def test_role_skills_exist_in_vault():
    missing = set()
    for name, role in roles().items():
        for skill in role["fm"].get("skills", []):
            if not (SKILLS / skill / "SKILL.md").is_file():
                missing.add(skill)
    assert missing <= PENDING_SKILLS, missing - PENDING_SKILLS


def test_subordinate_roles_never_ask_the_human():
    for name in ROLES - {"orchestrator"}:
        text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
        assert "Не задавай вопросов человеку" in text, name
