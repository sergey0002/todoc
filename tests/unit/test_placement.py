"""Folder placement check (wave 2, П1, AD-24): ``folder.doc_type_not_allowed`` is a check, not a ban."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application.placement import (
    CODE,
    NON_BLOCKING_CODES,
    allowed_doc_types,
    blocking_errors,
    placement_diagnostics,
    suggest_folder,
)
from todoc.typing_system.descriptors import descriptor_diagnostics

REPO_ROOT = Path(__file__).resolve().parents[2]
DIR_TYPES = {
    "plan": {"allowed_doc_types": ["plan", "after_plan", "roadmap"]},
    "audit": {"allowed_doc_types": ["audit_report"]},
    "notes": {"allowed_doc_types": ["note"]},
    "archive": {},
    "unknown": {},
}


def _doc(path: str, dir_type: str, doc_type: str | None = "audit_report", **extra) -> dict:
    attributes = {"doc_type": doc_type} if doc_type is not None else {}
    return {"path": path, "dir_type": dir_type, "format": "markdown", "archived": False,
            "attributes": attributes, **extra}


def _folders(*pairs: tuple[str, str]) -> list[dict]:
    return [{"path": path, "dir_type": dir_type} for path, dir_type in pairs]


def test_foreign_type_reported_with_move_fix() -> None:
    folders = _folders(("projects/p/plan", "plan"), ("projects/p/audits", "audit"))
    found = placement_diagnostics("ds", [_doc("projects/p/plan/a.md", "plan")], folders, DIR_TYPES)
    assert len(found) == 1
    diag = found[0]
    assert diag["code"] == CODE and diag["severity"] == "error" and diag["path"] == "projects/p/plan/a.md"
    assert diag["location"] == {"doc_type": "audit_report", "dir_type": "plan", "folder": "projects/p/plan",
                                "allowed": ["plan", "after_plan", "roadmap"]}
    assert diag["suggested_fixes"][0]["replacement"] == (
        "todoc docs move --from projects/p/plan/a.md --to projects/p/audits/a.md --preview")
    assert diag["suggested_fixes"][0]["autofixable"] is False
    warning = placement_diagnostics("ds", [_doc("projects/p/plan/a.md", "plan")], folders, DIR_TYPES,
                                    severity="warning")
    assert warning[0]["severity"] == "warning"


def test_rule_assigned_type_not_checked() -> None:
    folders = _folders(("projects/p/plan", "plan"))
    assert placement_diagnostics("ds", [_doc("projects/p/plan/a.md", "plan", doc_type=None)], folders, DIR_TYPES) == []
    blank = _doc("projects/p/plan/b.md", "plan", doc_type="  ")
    assert placement_diagnostics("ds", [blank], folders, DIR_TYPES) == []
    odd = _doc("projects/p/plan/c.md", "plan")
    odd["attributes"] = ["not", "a", "mapping"]
    assert placement_diagnostics("ds", [odd], folders, DIR_TYPES) == []


def test_no_allowed_list_no_restriction() -> None:
    assert allowed_doc_types(DIR_TYPES, "unknown") is None
    assert allowed_doc_types(DIR_TYPES, "missing") is None
    assert allowed_doc_types(DIR_TYPES, "audit") == ("audit_report",)
    assert placement_diagnostics("ds", [_doc("misc/a.md", "unknown")], [], DIR_TYPES) == []


def test_allowed_type_passes() -> None:
    assert placement_diagnostics("ds", [_doc("projects/p/audits/a.md", "audit")], [], DIR_TYPES) == []


def test_archived_skipped() -> None:
    doc = _doc("projects/p/archive/plan/a.md", "plan", archived=True)
    assert placement_diagnostics("ds", [doc], [], DIR_TYPES) == []


def test_record_skipped() -> None:
    record = _doc("projects/p/plan/r.json", "plan", entity_type="task")
    as_json = _doc("projects/p/plan/s.json", "plan")
    as_json["format"] = "json"
    assert placement_diagnostics("ds", [record, as_json], [], DIR_TYPES) == []


def test_suggest_flat_layout() -> None:
    folders = _folders(("plan", "plan"), ("audits", "audit"), ("x/audits", "audit"))
    assert suggest_folder("plan/a.md", "audit_report", folders, DIR_TYPES) == "audits"


def test_suggest_same_project_nearest() -> None:
    folders = _folders(("projects/q/audits", "audit"), ("projects/p/plan", "plan"), ("projects/p/audits", "audit"))
    assert suggest_folder("projects/p/plan/a.md", "audit_report", folders, DIR_TYPES) == "projects/p/audits"
    # Shared prefix wins over a shorter path.
    nested = _folders(("projects/p/audits", "audit"), ("projects/p/plan/sub/audits", "audit"))
    assert suggest_folder("projects/p/plan/sub/a.md", "audit_report", nested, DIR_TYPES) == "projects/p/plan/sub/audits"
    # Equal prefix: the shorter path, then alphabetical.
    shorter = _folders(("projects/p/b/c/audits", "audit"), ("projects/p/z/audits", "audit"))
    assert suggest_folder("projects/p/plan/a.md", "audit_report", shorter, DIR_TYPES) == "projects/p/z/audits"
    alpha = _folders(("projects/p/b/audits", "audit"), ("projects/p/a/audits", "audit"))
    assert suggest_folder("projects/p/plan/a.md", "audit_report", alpha, DIR_TYPES) == "projects/p/a/audits"
    # Archived folders are never suggested.
    archived = _folders(("projects/p/archive", "archive"), ("projects/p/archive/audits", "audit"))
    assert suggest_folder("projects/p/plan/a.md", "audit_report", archived, DIR_TYPES) is None


def test_no_suitable_folder_names_folder_kinds() -> None:
    folders = _folders(("projects/p/plan", "plan"), ("projects/q/audits", "audit"))
    diag = placement_diagnostics("ds", [_doc("projects/p/plan/a.md", "plan")], folders, DIR_TYPES)[0]
    assert diag["suggested_fixes"] == [] and "audit" in diag["message"]
    unknown = placement_diagnostics("ds", [_doc("projects/p/plan/x.md", "plan", doc_type="brand_new")],
                                    folders, DIR_TYPES)[0]
    assert unknown["suggested_fixes"] == [] and "Ни один вид папки" in unknown["message"]


def test_blocking_errors_filters_placement() -> None:
    diags = [{"code": CODE, "severity": "error"}, {"code": "x", "severity": "error"},
             {"code": "y", "severity": "warning"}]
    assert blocking_errors(diags) == [{"code": "x", "severity": "error"}]
    assert CODE in NON_BLOCKING_CODES


@pytest.mark.parametrize("value", ["plan", ["plan", ""], ["plan", "plan"], [1]])
def test_descriptor_allowed_doc_types_shape(tmp_path: Path, value: object) -> None:
    descriptor = {"schema_version": 1, "type_id": "plan", "kind": "dir_type", "allowed_doc_types": value}
    codes = [d["code"] for d in descriptor_diagnostics(tmp_path, {}, "dir_type", descriptor, "c.json")]
    assert codes == ["config.invalid_schema"]


def test_descriptor_unknown_doc_type_is_fine(tmp_path: Path) -> None:
    descriptor = {"schema_version": 1, "type_id": "plan", "kind": "dir_type",
                  "allowed_doc_types": ["not_registered_yet"]}
    assert descriptor_diagnostics(tmp_path, {}, "dir_type", descriptor, "c.json") == []


def test_placement_code_has_hint() -> None:
    catalog = json.loads((REPO_ROOT / "src/todoc/data/guidance/ru.json").read_text(encoding="utf-8"))
    entries = catalog.get("codes", catalog)
    entry = entries[CODE]
    assert entry["hint"].strip()
    for skill in entry["skills"]:
        assert list((REPO_ROOT / "demo/projects/core/harness/skills").glob(f"**/{skill.split('/')[-1]}/SKILL.md"))


def test_main_doc_types_only_same_named() -> None:
    from todoc.application.placement import main_doc_types
    doc_types = {"plan/x/x.md": "plan", "plan/y/z.md": "plan", "plan/w/w.json": "plan", "a.md": "note"}
    assert main_doc_types(["plan/x", "plan/y", "plan/w", "plan", "."], doc_types) == {"plan/x": "plan"}
