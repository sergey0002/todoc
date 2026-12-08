"""BMAD plan: ``doc_type: roadmap`` wave card (Task 1) and the ``process/bmad`` skill pack (Task 9)."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from click.testing import CliRunner

from todoc.application.portfolio import _plan_card
from todoc.cli import cli

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO = REPO_ROOT / "demo"
TYPE_DIR = DEMO / ".todoc" / "doc_types" / "roadmap"
HUMAN_POINTS = ("**Суть простыми словами:**", "**Зачем делаем сейчас:**", "**Что получим на выходе:**",
                "**Чего в этой волне ТОЧНО НЕ делаем:**")
SECTIONS = ("## 1. Резюме дорожной карты простыми словами", "## 2. Матрица коллизий и швов прямой совместимости",
            "## 3. Волны реализации", "## 4. Отложено и вне скоупа", "## 5. Прогресс волн",
            "## 6. Связанные документы")
BMAD_DIR = DEMO / "projects" / "core" / "harness" / "skills" / "process" / "bmad"
BMAD_SKILLS = ("bmad-forge-idea", "bmad-architecture-spine", "bmad-slice-roadmap", "bmad-wave-plan",
               "bmad-adversarial-review", "bmad-wave-retro")
PLAN_ID = "doc:plan/bmad-wave-planning-skills.md"


def test_roadmap_descriptor_and_rule():
    descriptor = json.loads((TYPE_DIR / "type.json").read_text(encoding="utf-8"))
    assert descriptor["type_id"] == "roadmap" and descriptor["kind"] == "doc_type"
    assert descriptor["allowed_statuses"] == ["active", "in_progress", "done", "superseded"]
    assert tuple(descriptor["required_sections"]) == SECTIONS
    assert {p.name for p in (TYPE_DIR / "prompts").iterdir()} == {"read.md", "create.md", "edit.md", "delete.md"}
    rules = json.loads((DEMO / ".todoc" / "rules" / "document-rules.json").read_text(encoding="utf-8"))["rules"]
    rule = next(r for r in rules if r["id"] == "fm-roadmap")
    assert rule["assign"] == {"doc_type": "roadmap"} and rule["priority"] == 200


def test_prompts_forbid_jargon_in_the_human_layer():
    for name in ("create.md", "edit.md"):
        text = (TYPE_DIR / "prompts" / name).read_text(encoding="utf-8")
        assert all(marker in text for marker in (".py", "doc:", "sha256", "4 пункт")), name
        assert "todoc sync" in text or name == "create.md"


def test_docs_new_creates_canonical_wave_card(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    shutil.copytree(DEMO / ".todoc", root / ".todoc", ignore=shutil.ignore_patterns("cache", "history"))
    # Only the config is copied: drop the demo types' agent-flow bindings, whose flows live in the data.
    for type_json in (root / ".todoc").glob("*_types/*/type.json"):
        descriptor = json.loads(type_json.read_text(encoding="utf-8"))
        if descriptor.pop("flows", None) is not None:
            type_json.write_text(json.dumps(descriptor, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "plan").mkdir()
    result = CliRunner().invoke(cli, ["docs", "new", "--root", str(root), "--doc-type", "roadmap",
                                      "--title", "Волны поиска", "--dir", "plan", "--apply"])
    assert result.exit_code == 0, result.output
    created = json.loads(result.output)["data"]["result"]
    assert created["doc_type"] == "roadmap"
    text = (root / created["path"]).read_text(encoding="utf-8")
    assert "doc_type: roadmap" in text and "# Волны поиска — дорожная карта волн" in text
    assert all(section in text for section in SECTIONS)
    card = text[text.index("### Волна 1:"):text.index("## 4.")]
    assert all(point in card for point in HUMAN_POINTS)
    human, passport = card.split("**Технический паспорт волны (для агента и CLI):**")
    assert "src/" not in human and "[[" not in human
    assert "Покрываемые идеи" in passport and "Швы прямой совместимости" in passport
    check = CliRunner().invoke(cli, ["validate", "--root", str(root), "--all"])
    assert check.exit_code == 0 and json.loads(check.output)["diagnostics"] == []


def _front_matter(text: str) -> str:
    assert text.startswith("---\n"), "front matter expected"
    return text[4:text.index("\n---\n", 4)]


def test_bmad_skill_pack_is_complete_and_valid(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    found = sorted(path.parent.name for path in BMAD_DIR.glob("*/SKILL.md"))
    assert found == sorted(BMAD_SKILLS)
    for name in BMAD_SKILLS:
        text = (BMAD_DIR / name / "SKILL.md").read_text(encoding="utf-8")
        meta = _front_matter(text)
        assert re.search(rf"^name: ['\"]?{name}['\"]?$", meta, re.M), name
        description = re.search(r"^description: (.+)$", meta, re.M).group(1).strip().strip("'\"")
        assert description.startswith("Use when") and len(description) <= 1024, name
        assert "doc_type: agent_skill" in meta and "bmad" in meta, name
        assert all(section in text for section in ("## When to Use", "## Procedure", "## Verification")), name
    check = CliRunner().invoke(cli, ["validate", "--root", str(DEMO), "--all", "--lint"])
    diagnostics = json.loads(check.output)["diagnostics"]
    assert [d for d in diagnostics if "process/bmad" in json.dumps(d)] == []


def test_bmad_references_are_one_level_deep():
    link = re.compile(r"\]\(([^)#\s]+)[^)]*\)|`[^`]*?(references/[^`\s]+)`")
    for name in BMAD_SKILLS:
        skill = BMAD_DIR / name
        for path in skill.rglob("*"):
            if path.is_file():
                relative = path.relative_to(skill).parts
                assert len(relative) == 1 or (relative[0] == "references" and len(relative) == 2), path
        for ref in (skill / "references").glob("*.md") if (skill / "references").is_dir() else ():
            body = ref.read_text(encoding="utf-8")
            for match in link.finditer(body):
                target = match.group(1) or ""
                assert "references/" not in target, (ref, target)
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        for match in link.finditer(text):
            target = match.group(1) or match.group(2)
            if target.startswith("references/"):
                assert target.count("/") == 1, (name, target)


def test_bmad_plan_wave_card_is_clean():
    """The plan's own card passes ``wave_cards_lint`` rules even after the plan is closed."""
    path = DEMO / "projects" / "todoc" / "archive" / "plan" / "bmad-wave-planning-skills.md"
    text = path.read_text(encoding="utf-8")
    doc = {"document_id": PLAN_ID, "path": "plan/bmad-wave-planning-skills.md", "attributes": {"wave": 0}}
    card = _plan_card(doc, text)
    assert card["missing"] == [] and card["jargon"] == [], card
