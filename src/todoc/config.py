"""Dataset config loading and portable ``init``."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from todoc.adapters.filesystem.ignore import DEFAULT_TODOCIGNORE_TEXT
from todoc.adapters.filesystem.scanner import atomic_write
from todoc.errors import ValidationError
from todoc.typing_system.descriptors import (
    load_json_file,
    require_schema_version,
    type_kind_dir,
    validate_type_id_for_create,
)
from todoc.typing_system.document_metadata import SCHEMA_PATH, default_metadata_schema

DEFAULT_LIMITS: dict[str, int] = {
    "max_file_bytes": 10485760,
    "max_json_depth": 128,
    "max_csv_rows": 1000000,
    "max_query_results": 200,
    "max_record_create_path": 512,
    # История и контекст (план §8). Это потолки обслуживания, а не записи:
    # запись в журнал из-за них не отказывает никогда — иначе P1 (файлы — истина)
    # зависел бы от размера служебной папки.
    "max_journal_bytes": 8388608,
    "max_history_objects": 20000,
    "max_diff_lines": 2000,
}


def default_dataset(dataset_id: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "dataset_id": dataset_id,
        "enabled_formats": ["csv", "json", "markdown"],
        "directory_rules": "rules/directory-rules.json",
        "document_rules": "rules/document-rules.json",
        "directory_types": "dir_types",
        "document_types": "doc_types",
        "entity_types": "entity_types",
        "relation_types": "relation_types",
        "queries": "queries",
        "trusted_workflows": {
            "record-capture-v1": {
                "kind": "external-skill",
                "workflow_id": "todoc-record-capture",
                "version": "0.1.0",
            }
        },
        "follow_symlinks": False,
        "limits": dict(DEFAULT_LIMITS),
    }


def default_directory_rules() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "rules": [
            {"id": "reserved-research", "match": {"kind": "directory", "basename": ".research"}, "assign": {"dir_type": "research"}, "priority": 100},
            {"id": "reserved-plan", "match": {"kind": "directory", "glob": "**/plan"}, "assign": {"dir_type": "plan"}, "priority": 100},
            {"id": "reserved-architecture", "match": {"kind": "directory", "basename": "architecture"}, "assign": {"dir_type": "architecture"}, "priority": 100},
            {"id": "reserved-constitution", "match": {"kind": "directory", "basename": "constitution"}, "assign": {"dir_type": "constitution"}, "priority": 100},
            {"id": "reserved-harness", "match": {"kind": "directory", "basename": "harness"}, "assign": {"dir_type": "harness"}, "priority": 100},
            {"id": "reserved-glossary", "match": {"kind": "directory", "basename": "glossary"}, "assign": {"dir_type": "glossary"}, "priority": 100},
            {"id": "reserved-state", "match": {"kind": "directory", "glob": "**/state"}, "assign": {"dir_type": "state"}, "priority": 100},
            {"id": "reserved-archive", "match": {"kind": "directory", "glob": "**/archive"}, "assign": {"dir_type": "archive"}, "priority": 100},
            {"id": "reserved-ideas", "match": {"kind": "directory", "basename": "ideas"}, "assign": {"dir_type": "idea"}, "priority": 100},
            {"id": "reserved-audits", "match": {"kind": "directory", "basename": "audits"}, "assign": {"dir_type": "audit"}, "priority": 100},
            {"id": "reserved-notes", "match": {"kind": "directory", "basename": "notes"}, "assign": {"dir_type": "notes"}, "priority": 100},
            # Wave 18 (§4.17.1, §4.19): a folder whose same-named main file is a plan is a plan folder.
            {"id": "default-plan-folder", "match": {"kind": "directory", "main_doc_type": "plan"}, "assign": {"dir_type": "plan_folder"}, "priority": 100},
            {"id": "default-tasks", "match": {"kind": "directory", "basename": "tasks"}, "assign": {"dir_type": "tasks"}, "priority": 100},
            {"id": "default-agents", "match": {"kind": "directory", "glob": "**/harness/agents"}, "assign": {"dir_type": "agents"}, "priority": 100},
            # Wave 19 (§4.20, AD-27): context packages outside plan folders.
            {"id": "default-contexts", "match": {"kind": "directory", "basename": "contexts"}, "assign": {"dir_type": "contexts"}, "priority": 100},
            # Root-only: masks starting with the container are never project-relative.
            {"id": "reserved-projects", "match": {"kind": "directory", "glob": "projects"}, "assign": {"dir_type": "projects"}, "priority": 100},
            {"id": "projects-subdirs", "match": {"kind": "directory", "glob": "projects/*"}, "assign": {"dir_type": "project"}, "priority": 110},
        ],
    }


#: Descriptions of default folder types that need more than a stub: the layer's question, what goes in, what not.
DIR_TYPE_DESCRIPTIONS: dict[str, str] = {
    "projects": "Project container: the root folder projects/, each child is a project.",
    "project": "Project projects/<slug>/: passport .config.json, own harness, ideas, plans and tasks.",
    "idea": "Ideas (ideas/, ideas/<slug>/): what could be done later. Only idea documents; a plan goes to plan/, "
            "a finished idea to archive/.",
    "plan": "Plans (plan/, ideas/<slug>/plan/): what is approved for the transition. Only plan, after_plan and "
            "roadmap; research, audits, constitution and finished plans live elsewhere.",
    "state": "Current state (state/ and below): how the system works now, proven by code. Only state_doc, "
             "spec_doc and architecture_doc; unproven claims go to notes/, user explanations to user/.",
    "notes": "Notes (notes/ at any depth): claims not yet confirmed by code, one per file. Only note; a closed "
             "note (verified, refuted, promoted) goes to archive/.",
    "research": "Research (.research/): what is known from outside. Only research_report, research_note and "
                "competitive_analysis.",
    "audit": "Audits (audits/ at any depth): does the fact match the code. Only audit_report.",
    "plan_folder": "Plan folder plan/<slug>/: the folder of a plan whose same-named main file <slug>.md is a plan. "
                   "Plan, one task_context, research, audits and notes; task records live in tasks/.",
    "tasks": "Tasks (tasks/ at any depth): task records, one JSON file per task; in a plan folder — the plan's tasks.",
    "agents": "Subagent roles (harness/agents/): one agent_role document per role; a project overrides a core role "
              "with a file of the same name.",
    "contexts": "Context packages (contexts/): one task_context per goal and recipient, attached to a project, task, bug "
                "or change by its subject field; a plan's own context is context.md in the plan folder.",
}

#: Layer restrictions written into fresh datasets (plan agent-friendly-product-spec §4.3, П1).
#: A listed type the registry does not know yet is fine: the user creates it later.
DEFAULT_ALLOWED_DOC_TYPES: dict[str, list[str]] = {
    "idea": ["idea"],
    "plan": ["plan", "after_plan", "roadmap"],
    "state": ["state_doc", "spec_doc", "architecture_doc"],
    "notes": ["note"],
    "research": ["research_report", "research_note", "competitive_analysis"],
    "audit": ["audit_report"],
    "plan_folder": ["plan", "task_context", "research_report", "audit_report", "note"],
    "agents": ["agent_role"],
    "contexts": ["task_context"],
}


def default_document_rules() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "rules": [
            {"id": "adr-markdown", "match": {"kind": "file", "glob": "**/adr/*.md"}, "assign": {"doc_type": "adr"}, "priority": 50},
            {"id": "state-markdown", "match": {"kind": "file", "glob": "**/state/*.md"}, "assign": {"doc_type": "state_doc"}, "priority": 50},
            {"id": "change-delta", "match": {"kind": "file", "glob": "**/changes/*/deltas/*.md"}, "assign": {"doc_type": "delta"}, "priority": 150},
            {"id": "glossary-by-front-matter", "match": {"kind": "file", "front_matter": {"doc_type": "glossary_entry"}}, "assign": {"doc_type": "glossary_entry"}, "priority": 200},
            {"id": "note-by-front-matter", "match": {"kind": "file", "front_matter": {"doc_type": "note"}}, "assign": {"doc_type": "note"}, "priority": 200},
            {"id": "change-proposal-by-front-matter", "match": {"kind": "file", "front_matter": {"doc_type": "change_proposal"}}, "assign": {"doc_type": "change_proposal"}, "priority": 200},
            {"id": "change-tasks-by-front-matter", "match": {"kind": "file", "front_matter": {"doc_type": "change_tasks"}}, "assign": {"doc_type": "change_tasks"}, "priority": 200},
            {"id": "state-by-front-matter", "match": {"kind": "file", "front_matter": {"doc_type": "state_doc"}}, "assign": {"doc_type": "state_doc"}, "priority": 200},
        ],
    }


def _type_stub(type_id: str, description: str, kind: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {"schema_version": 1, "type_id": type_id, "version": "0.1", "kind": kind,
                            "description": description}
    if extra:
        data.update(extra)
    return data


#: Default document types of a fresh dataset: type_id -> required sections.
DEFAULT_DOC_TYPES: dict[str, list[str]] = {
    "adr": ["## Контекст", "## Решение", "## Последствия"],
    "glossary_entry": ["## Определение", "## Пример"],
    "research_note": ["## Вопрос", "## Источники", "## Вывод"],
    "note": ["## Суть"],
    # bug-change-open-archive-schema-violating-files: proposal.md / tasks.md папки изменения (`change open`) — свои типы, не `note`.
    "change_proposal": ["## Суть"],
    "change_tasks": ["## Суть"],
}

#: Default entity types of a fresh dataset: type_id -> required fields.
DEFAULT_ENTITY_TYPES: dict[str, list[str]] = {
    "note": ["record_id", "entity_type", "title"],
    "research": ["record_id", "entity_type", "topic"],
    "link": ["record_id", "entity_type", "url"],
    "plan": ["record_id", "entity_type", "title", "status"],
    "product": ["record_id", "entity_type", "name"],
    "person": ["record_id", "entity_type", "name"],
    "workout": ["record_id", "entity_type", "date"],
    "change": ["record_id", "entity_type", "title", "status"],
}


def build_type_scaffold(dataset: dict[str, Any], kind: str, type_id: str, description: str) -> dict[str, str]:
    """Build relative_path -> content map for creating a new type descriptor bundle."""
    validate_type_id_for_create(type_id)
    from todoc.typing_system.prompts import build_prompts, build_template

    desc = description.strip() or f"{kind} {type_id}."
    base_rel = f".todoc/{type_kind_dir(dataset, kind)}/{type_id}"
    extra: dict[str, Any] | None = None
    if kind == "doc_type":
        extra = {"format": "markdown", "template": "template.md", "required_sections": ["## Суть"]}
    elif kind == "entity_type":
        extra = {"format": "json", "template": "template.json",
                 "required_fields": ["record_id", "entity_type"],
                 "path_template": f"records/{type_id}/{{slug}}.json"}
    descriptor = _type_stub(type_id, desc, kind, extra)
    files: dict[str, str] = {
        f"{base_rel}/type.json": json.dumps(descriptor, indent=2, ensure_ascii=False) + "\n",
    }
    if kind in ("doc_type", "entity_type"):
        ext = "md" if kind == "doc_type" else "json"
        files[f"{base_rel}/template.{ext}"] = build_template(type_id, kind, desc, descriptor)
        for op, text in build_prompts(type_id, kind, desc, descriptor).items():
            files[f"{base_rel}/prompts/{op}.md"] = text
    return files


def _write_type_assets(type_dir: Path, kind: str, type_id: str, description: str,
                       descriptor: dict[str, Any]) -> None:
    """Write ``type.json`` + starter template + the four CRUD prompts of a type."""
    validate_type_id_for_create(type_id)
    from todoc.typing_system.prompts import build_prompts, build_template

    (type_dir / "type.json").write_text(
        json.dumps(descriptor, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    extension = "md" if kind == "doc_type" else "json"
    (type_dir / f"template.{extension}").write_text(
        build_template(type_id, kind, description, descriptor), encoding="utf-8")
    prompts_dir = type_dir / "prompts"
    prompts_dir.mkdir(parents=True, exist_ok=True)
    for operation, text in build_prompts(type_id, kind, description, descriptor).items():
        (prompts_dir / f"{operation}.md").write_text(text, encoding="utf-8")


def init_dataset(root: Path, dataset_id: str | None = None, *,
                 document_metadata: bool = False) -> dict[str, Any]:
    """Create .todoc/ control files. Never scans/moves user data.

    ``dataset_id`` по умолчанию случаен, но его можно задать явно: без этого
    демо-датасет и тестовые фикстуры невозможно воспроизвести байт в байт, а
    одинаковый набор файлов каждый раз даёт разный идентификатор.
    """
    todoc_dir = root / ".todoc"
    metadata_path = root / SCHEMA_PATH
    if document_metadata and metadata_path.exists():
        raise ValidationError(f"Metadata schema already exists at {metadata_path}", "metadata.schema_exists")
    if (todoc_dir / "dataset.json").is_file():
        raise ValidationError(f"Dataset already initialized at {root}", "config.already_initialized")
    if dataset_id is not None:
        if not isinstance(dataset_id, str) or not dataset_id.strip():
            raise ValidationError("dataset_id must be a non-empty string", "config.invalid_schema")
        dataset_id = dataset_id.strip()
    else:
        dataset_id = f"dataset-{uuid.uuid4().hex[:8]}"
    dataset = default_dataset(dataset_id)

    (todoc_dir / "rules").mkdir(parents=True, exist_ok=True)
    (todoc_dir / "dir_types").mkdir(parents=True, exist_ok=True)
    (todoc_dir / "doc_types").mkdir(parents=True, exist_ok=True)
    (todoc_dir / "entity_types").mkdir(parents=True, exist_ok=True)
    (todoc_dir / "relation_types").mkdir(parents=True, exist_ok=True)
    # Everything that belongs to a type lives in that type's folder: descriptor,
    # template, prompts and JSON Schema. No parallel top-level catalogs.
    (todoc_dir / "queries").mkdir(parents=True, exist_ok=True)
    (todoc_dir / "generated").mkdir(parents=True, exist_ok=True)

    if document_metadata:
        with metadata_path.open("x", encoding="utf-8") as handle:
            json.dump(default_metadata_schema(), handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    (todoc_dir / "dataset.json").write_text(json.dumps(dataset, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (todoc_dir / "rules" / "directory-rules.json").write_text(
        json.dumps(default_directory_rules(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (todoc_dir / "rules" / "document-rules.json").write_text(
        json.dumps(default_document_rules(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    for type_id in ("research", "plan", "architecture", "constitution", "harness", "glossary", "state", "archive",
                    "projects", "project", "idea", "audit", "notes", "plan_folder", "tasks", "agents",
                    "contexts"):
        d = todoc_dir / "dir_types" / type_id
        d.mkdir(parents=True, exist_ok=True)
        allowed = DEFAULT_ALLOWED_DOC_TYPES.get(type_id)
        stub = _type_stub(type_id, DIR_TYPE_DESCRIPTIONS.get(type_id, f"Folder type {type_id}."), "dir_type",
                          {"allowed_doc_types": allowed} if allowed is not None else None)
        (d / "type.json").write_text(json.dumps(stub, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for type_id, sections in DEFAULT_DOC_TYPES.items():
        d = todoc_dir / "doc_types" / type_id
        d.mkdir(parents=True, exist_ok=True)
        descriptor = _type_stub(type_id, f"Document type {type_id}.", "doc_type",
                               {"format": "markdown", "template": "template.md",
                                "required_sections": sections})
        _write_type_assets(d, "doc_type", type_id, f"Document type {type_id}.", descriptor)
    state_doc_dir = todoc_dir / "doc_types" / "state_doc"
    state_doc_dir.mkdir(parents=True, exist_ok=True)
    state_doc_descriptor = _type_stub(
        "state_doc",
        "Срез актуального состояния системы AS-IS (триада idea -> plan -> state).",
        "doc_type",
        {"format": "markdown", "template": "template.md",
         "allowed_statuses": ["active", "deprecated", "superseded"]},
    )
    _write_type_assets(state_doc_dir, "doc_type", "state_doc", state_doc_descriptor["description"], state_doc_descriptor)
    (state_doc_dir / "template.md").write_text(
        "# {title}\n\n"
        "- Тип: `state_doc`\n"
        "- Создан: {date}\n"
        "- Идентификатор: `{id}`\n\n"
        "## Назначение\n\n"
        "<!-- ЗАПОЛНИ: какую часть реальной системы описывает этот срез AS-IS. -->\n\n"
        "## Реализованное поведение\n\n"
        "<!-- ЗАПОЛНИ: что реально работает сегодня (без будущих идей и планов). -->\n\n"
        "## Контракты и инварианты\n\n"
        "<!-- ЗАПОЛНИ: команды, форматы, диагностические коды и гарантии. -->\n",
        encoding="utf-8",
    )
    delta_dir = todoc_dir / "doc_types" / "delta"
    delta_dir.mkdir(parents=True, exist_ok=True)
    delta_descriptor = _type_stub(
        "delta", "Дельта изменения: ADDED / MODIFIED / REMOVED относительно цели.", "doc_type",
        {"format": "markdown", "template": "template.md",
         # section_rules намеренно нет: тело операции — это новое содержимое раздела,
         # а не обязательный подраздел третьего уровня. Требование `###` отвергло бы
         # канонический формат дельты из плана §5.4, где после заголовка идёт текст.
         "any_of_sections": ["## ADDED:", "## MODIFIED:", "## REMOVED:"],
         "schema": "schema.json"})
    _write_type_assets(delta_dir, "doc_type", "delta", delta_descriptor["description"], delta_descriptor)
    # target обязателен, base_hash опционален: дельта без привязки к цели неприменима.
    (delta_dir / "schema.json").write_text(json.dumps({
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": ["target"],
        "properties": {"target": {"type": "string", "minLength": 1},
                       "base_hash": {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}},
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for type_id, fields in DEFAULT_ENTITY_TYPES.items():
        d = todoc_dir / "entity_types" / type_id
        d.mkdir(parents=True, exist_ok=True)
        descriptor = _type_stub(type_id, f"Entity type {type_id}.", "entity_type",
                               {"format": "json", "template": "template.json",
                                "required_fields": fields,
                                "path_template": f"records/{type_id}/{{slug}}.json"})
        _write_type_assets(d, "entity_type", type_id, f"Entity type {type_id}.", descriptor)
    # The same immutable bundle backs fresh init and the explicit installer.
    from todoc.application.queue_assets import queue_assets
    for name, content in queue_assets().items():
        path = todoc_dir / "entity_types" / "work_queue" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    # Plan agent-flows §3: the agent_flow bundle follows the same rule as work_queue.
    from todoc.application.agent_flows import agent_flow_assets
    for name, content in agent_flow_assets().items():
        path = todoc_dir / "entity_types" / "agent_flow" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    for type_id in ("performed_by", "derived_from", "supports", "contradicts", "blocked_by"):
        d = todoc_dir / "relation_types" / type_id
        d.mkdir(parents=True, exist_ok=True)
        (d / "type.json").write_text(
            json.dumps(_type_stub(type_id, f"Relation type {type_id}.", "relation_type"), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    ignore_path = root / ".todocignore"
    if not ignore_path.exists():
        atomic_write(ignore_path, DEFAULT_TODOCIGNORE_TEXT)
    return dataset


def load_dataset(root: Path) -> dict[str, Any]:
    dataset_file = root / ".todoc" / "dataset.json"
    if not dataset_file.is_file():
        raise ValidationError(f"No dataset at {root}: missing .todoc/dataset.json", "config.missing_dataset")
    dataset = require_schema_version(load_json_file(dataset_file), dataset_file)
    if not isinstance(dataset.get("dataset_id"), str) or not dataset["dataset_id"]:
        raise ValidationError(f"{dataset_file}: dataset_id is required", "config.invalid_schema")
    if dataset.get("logging") is not None:
        from todoc.application.action_log import validate_logging_section

        dataset["logging"] = validate_logging_section(dataset["logging"], str(dataset_file))
    limits = dict(DEFAULT_LIMITS)
    limits.update(dataset.get("limits") or {})
    dataset["limits"] = limits
    return dataset


def load_rules(root: Path, dataset: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    todoc_dir = root / ".todoc"
    dir_file = todoc_dir / dataset.get("directory_rules", "rules/directory-rules.json")
    doc_file = todoc_dir / dataset.get("document_rules", "rules/document-rules.json")
    dir_rules: list[dict[str, Any]] = []
    doc_rules: list[dict[str, Any]] = []
    if dir_file.is_file():
        data = require_schema_version(load_json_file(dir_file), dir_file)
        dir_rules = list(data.get("rules") or [])
    if doc_file.is_file():
        data = require_schema_version(load_json_file(doc_file), doc_file)
        doc_rules = list(data.get("rules") or [])
    return dir_rules, doc_rules
