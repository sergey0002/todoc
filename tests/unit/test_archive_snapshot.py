from __future__ import annotations

import json
from pathlib import Path

from todoc.service import DatasetContext, effective_dir_type, is_archived_path
from todoc.typing_system.resolver import RESERVED_DIR_TYPES


def test_archive_dir_type_propagates_to_documents_and_records_at_any_depth(root: Path) -> None:
    assert RESERVED_DIR_TYPES.get("archive") == "archive"
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "active.md").write_text("---\ntitle: Active\n---\n\n# Active\n", encoding="utf-8")
    (root / "archive" / "plans").mkdir(parents=True)
    (root / "archive" / "plans" / "done-plan.md").write_text("---\ntitle: Done\n---\n\n# Done\n", encoding="utf-8")
    (root / "changes" / "archive" / "2026-11-28-old").mkdir(parents=True)
    (root / "changes" / "archive" / "2026-11-28-old" / "proposal.md").write_text("# Old\n", encoding="utf-8")
    (root / "records" / "workouts" / "archive").mkdir(parents=True)
    (root / "records" / "workouts" / "archive" / "w-old.json").write_text(
        json.dumps({"schema_version": 1, "record_id": "workout:old", "entity_type": "workout", "date": "2026-11-01"}) + "\n",
        encoding="utf-8",
    )

    ctx = DatasetContext(root)
    folders, docs, records, _rels, diags = ctx.scan_and_validate()
    assert diags == []
    ftypes = {f["path"]: f["dir_type"] for f in folders}
    assert ftypes["archive"] == "archive"
    assert ftypes["changes/archive"] == "archive"
    assert ftypes["records/workouts/archive"] == "archive"
    assert is_archived_path("archive", ftypes) is True
    assert is_archived_path("archive/plans/done-plan.md", ftypes) is True
    assert is_archived_path("changes/archive/2026-11-28-old/proposal.md", ftypes) is True
    assert is_archived_path("notes/active.md", ftypes) is False
    assert is_archived_path(".", ftypes) is False
    assert effective_dir_type("archive/plans/done-plan.md", ftypes) == "archive"
    assert effective_dir_type("HOME.md", ftypes) == "unknown"

    by_path = {d["path"]: d for d in docs}
    assert by_path["notes/active.md"]["archived"] is False
    assert by_path["archive/plans/done-plan.md"]["archived"] is True
    assert by_path["archive/plans/done-plan.md"]["dir_type"] == "archive"
    assert by_path["changes/archive/2026-11-28-old/proposal.md"]["archived"] is True
    assert by_path["changes/archive/2026-11-28-old/proposal.md"]["dir_type"] == "archive"
    rec = next(r for r in records if r["record_id"] == "workout:old")
    assert rec["archived"] is True
    assert rec["dir_type"] == "archive"
