from __future__ import annotations

from pathlib import Path

from todoc.config import init_dataset
from todoc.service import DatasetContext

DEMO = Path(__file__).resolve().parents[2] / "demo"


def test_init_creates_todocignore_without_clobbering_existing(tmp_path: Path) -> None:
    kb = tmp_path / "kb"
    kb.mkdir()
    init_dataset(kb)
    assert (kb / ".todocignore").is_file()

    kb2 = tmp_path / "kb2"
    kb2.mkdir()
    (kb2 / ".todocignore").write_text("custom/\n", encoding="utf-8")
    init_dataset(kb2)
    assert (kb2 / ".todocignore").read_text(encoding="utf-8") == "custom/\n"


def test_demo_todocignore_removes_superpowers_unknown_and_script_noise() -> None:
    ctx = DatasetContext(DEMO)
    _folders, docs, _records, _rels, diags = ctx.scan_and_validate(write_cache=False)
    assert diags == []
    skill_docs = [d for d in docs if d["path"].startswith("projects/core/harness/skills/")]
    assert not any(d["doc_type"] == "unknown" or d["format"] == "opaque" for d in skill_docs)
    superpowers_docs = [d for d in skill_docs if d["path"].startswith("projects/core/harness/skills/process/superpowers/")]
    assert len(superpowers_docs) == 15
    assert all(d["path"].endswith("/SKILL.md") for d in superpowers_docs)
    assert any(d["path"] == "projects/core/harness/skills/docs/todoc-docs/references/query-cheatsheet.md" for d in skill_docs)
