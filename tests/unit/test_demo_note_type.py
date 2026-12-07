"""Демо-тип `note`: одно непроверенное утверждение (план agent-friendly-product-spec §4.3.1).

Тип собран по `user/howto/create-type.md`; тест держит его контракт: поля схемы, разделы,
статусы с основанием, шаблон, промпты и то, что в `notes/` лежат только заметки, а тип `note`
не используется за пределами `notes/` (до движкового `allowed_doc_types`, задача 1 плана).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from todoc.typing_system.document_metadata import metadata_errors

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO = REPO_ROOT / "demo"
NOTE = DEMO / ".todoc" / "doc_types" / "note"
SECTIONS = ["## Утверждение", "## Почему не подтверждено", "## Как проверить", "## Итог"]


def _descriptor() -> dict:
    return json.loads((NOTE / "type.json").read_text(encoding="utf-8"))


def _schema() -> dict:
    return json.loads((NOTE / "schema.json").read_text(encoding="utf-8"))


def _front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        return {}
    pairs = (line.split(":", 1) for line in match.group(1).splitlines() if ":" in line and not line.startswith(" "))
    return {key.strip(): value.strip().strip('"') for key, value in pairs}


def test_descriptor_declares_sections_statuses_and_basis() -> None:
    descriptor = _descriptor()
    assert descriptor["kind"] == "doc_type" and descriptor["schema"] == "schema.json"
    assert descriptor["required_sections"] == SECTIONS
    assert descriptor["allowed_statuses"] == ["open", "verified", "refuted", "promoted"]
    assert descriptor["status_basis"] is True
    assert descriptor["status_phases"] == {"open": "open", "verified": "done", "refuted": "dropped",
                                           "promoted": "done"}
    # create-type.md: слишком общий тип путает агента — описание говорит, когда тип НЕ применять.
    assert "НЕ применять" in descriptor["description"]
    for op in ("read", "create", "edit", "delete"):
        assert (NOTE / descriptor["prompts"][op]).is_file()


VALID = {"claim": "Команда X делает Y при условии Z.", "source": "doc:a.md#раздел", "verify_by": "тест t"}


@pytest.mark.parametrize(("meta", "needle"), [
    ({k: v for k, v in VALID.items() if k != "claim"}, "'claim' is a required property"),
    ({k: v for k, v in VALID.items() if k != "source"}, "'source' is a required property"),
    ({k: v for k, v in VALID.items() if k != "verify_by"}, "'verify_by' is a required property"),
    ({**VALID, "claim": "коротко"}, "is too short"),
    ({**VALID, "status": "verified"}, "'evidence' is a required property"),
    ({**VALID, "status": "refuted"}, "'evidence' is a required property"),
    ({**VALID, "status": "promoted"}, "'promoted_to' is a required property"),
    ({**VALID, "status": "draft"}, "is not one of"),
])
def test_schema_rejects_incomplete_notes(meta: dict, needle: str) -> None:
    messages = [message for _, message in metadata_errors(meta, _schema(), "")]
    assert any(needle in message for message in messages), messages


@pytest.mark.parametrize("meta", [
    {**VALID, "status": "open"},
    {**VALID, "status": "verified", "evidence": "pytest tests/x.py::t passed", "status_basis": "проверено"},
    {**VALID, "status": "refuted", "evidence": "rg: кода нет", "scope": "capability:todoc-search-read"},
    {**VALID, "status": "promoted", "promoted_to": "projects/todoc/ideas/i.md", "found_in": "doc:b.md"},
])
def test_schema_accepts_complete_notes(meta: dict) -> None:
    assert metadata_errors(meta, _schema(), "") == []


def test_template_carries_every_required_section_and_open_outcome() -> None:
    template = (NOTE / "template.md").read_text(encoding="utf-8")
    for heading in SECTIONS:
        assert f"\n{heading}\n" in template
    assert template.rstrip().endswith("Не проверено.")


def test_prompts_teach_attributes_closing_and_no_deletion() -> None:
    create = (NOTE / "prompts" / "create.md").read_text(encoding="utf-8")
    edit = (NOTE / "prompts" / "edit.md").read_text(encoding="utf-8")
    delete = (NOTE / "prompts" / "delete.md").read_text(encoding="utf-8")
    assert "--attributes-file" in create and "claim" in create and "verify_by" in create
    assert "docs search" in create  # анти-дубль до создания
    assert "--basis" in edit and "evidence" in edit and "promoted_to" in edit and "todoc sync" in edit
    assert "Заметку не удаляют" in delete


def test_notes_folders_hold_only_notes_and_note_type_lives_only_there() -> None:
    notes = sorted(DEMO.glob("projects/*/notes/**/*.md"))
    assert notes, "в демо должна быть хотя бы одна заметка"
    for path in notes:
        meta = _front_matter(path)
        assert meta.get("doc_type") == "note", path
        assert meta.get("status") == "open", path  # закрытые уходят в archive/
        for key in ("claim", "source", "verify_by"):
            assert meta.get(key), (path, key)
    elsewhere = [path for path in DEMO.glob("projects/**/*.md")
                 if "/notes/" not in path.as_posix() and "/archive/" not in path.as_posix()
                 and _front_matter(path).get("doc_type") == "note"]
    assert elsewhere == []
