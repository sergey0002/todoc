"""Contract tests for tools/refresh_demo_state.py (BUG-059 & state/ migration)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

import refresh_demo_state as refresh  # noqa: E402


@pytest.fixture()
def layout(tmp_path, monkeypatch):
    src = tmp_path / "docs" / "state"
    dst = tmp_path / "demo" / "state"
    src.mkdir(parents=True)
    dst.mkdir(parents=True)
    monkeypatch.setattr(refresh, "SRC", src)
    monkeypatch.setattr(refresh, "DST", dst)
    return src, dst


def _copy(dst: Path, name: str, created: str = "2026-11-24", updated: str = "2026-11-27") -> Path:
    target = dst / name
    target.write_text(
        f"---\ncreated: {created}\nupdated: {updated}\nid: doc:state-{name[:-3]}\n"
        f'title: "Состояние"\ndoc_type: state_doc\nstatus: active\nlang: ru\n'
        f"source: docs/state/{name}\ncopied: true\ntags: [state, as-is]\n---\n\n# Old\n",
        encoding="utf-8",
    )
    return target


def test_generated_cli_md_does_not_block_refresh(layout, capsys):
    src, dst = layout
    (src / "cli.md").write_text("# generated\n", encoding="utf-8")
    (src / "01-a.md").write_text("# A\n", encoding="utf-8")
    _copy(dst, "01-a.md")
    assert refresh.main([]) == 0
    assert "refreshed 1 of 1" in capsys.readouterr().out


def test_dates_and_second_run_are_stable(layout):
    src, dst = layout
    (src / "01-a.md").write_text("# A\n", encoding="utf-8")
    target = _copy(dst, "01-a.md")
    assert refresh.main([]) == 0
    first = target.read_bytes()
    assert b"created: 2026-11-24" in first
    assert b"updated: 2026-11-27" in first
    assert b"doc_type: state_doc" in first
    assert b"status: active" in first
    assert b"tags: [state, as-is]" in first
    assert refresh.main([]) == 0
    assert target.read_bytes() == first


def test_refresh_preserves_entire_front_matter_and_ignores_body_metadata(layout):
    src, dst = layout
    (src / "01-a.md").write_text("# New body\n", encoding="utf-8")
    target = _copy(dst, "01-a.md")
    header = target.read_text(encoding="utf-8").split("\n---\n", 1)[0]
    header += '\ntags: [reference, чтение]\nrelated: ["[[other]]"]\nstatus: draft\n# custom comment\nx-owner: team'
    target.write_text(header + '\n---\n\n# Old\ntitle: body is not metadata\n', encoding="utf-8")
    before = target.read_bytes()
    assert refresh.main(["--check"]) == 1
    assert target.read_bytes() == before
    assert refresh.main([]) == 0
    expected = (header + '\n---\n\n# New body\n').encode("utf-8")
    assert target.read_bytes() == expected
    assert refresh.main(["--check"]) == 0
    assert refresh.main([]) == 0
    assert target.read_bytes() == expected


def test_refresh_refuses_unterminated_front_matter_without_writing(layout, capsys):
    src, dst = layout
    (src / "01-a.md").write_text("# New\n", encoding="utf-8")
    target = dst / "01-a.md"
    target.write_text('---\nid: doc:copy\ntitle: Broken\n# No closing delimiter\n', encoding="utf-8")
    before = target.read_bytes()
    assert refresh.main([]) == 1
    assert "unterminated front matter" in capsys.readouterr().err
    assert target.read_bytes() == before


def test_link_remap_delink_and_after_plan(layout):
    src, dst = layout
    (dst.parent / "ideas").mkdir(parents=True, exist_ok=True)
    (src / "01-a.md").write_text(
        "[asset](../../demo/README.md) [repo](../README.md) "
        "[after](../plan/foo.after.md) [plan](../plan/constitution.md) "
        "[cli](cli.md) [code](../../src/todoc/cli.py) [guide](../guides/python-api-for-agents.md) "
        "[folder](../../demo/ideas) [schema](../../demo/.todoc/document-metadata.schema.json)\n",
        encoding="utf-8")
    target = _copy(dst, "01-a.md")
    assert refresh.main([]) == 0
    body = target.read_text(encoding="utf-8")
    assert "[asset](../README.md)" in body
    assert "[repo](../README.md)" not in body and "repo" in body
    assert "[after](../plan/after/foo.after.md)" in body
    assert "[plan](../plan/constitution.md)" in body
    assert "[cli](cli.md)" not in body and "cli" in body
    assert "](../../src/" not in body and "code" in body
    assert "](../guides/" not in body and "guide" in body
    assert "[folder]" not in body and "folder" in body
    assert "[schema]" not in body and "schema" in body


def test_missing_copy_still_fails(layout, capsys):
    src, dst = layout
    (src / "01-a.md").write_text("# A\n", encoding="utf-8")
    assert refresh.main([]) == 1
    assert "no demo copy" in capsys.readouterr().err


def test_copy_without_front_matter_is_reported(layout, capsys):
    src, dst = layout
    (src / "01-a.md").write_text("# A\n", encoding="utf-8")
    (dst / "01-a.md").write_text("# no front matter\n", encoding="utf-8")
    assert refresh.main([]) == 1
    assert "no front matter" in capsys.readouterr().err


def test_check_reports_drift_without_writing(layout, capsys):
    src, dst = layout
    (src / "01-a.md").write_text("# New body\n", encoding="utf-8")
    target = _copy(dst, "01-a.md")
    before = target.read_bytes()
    assert refresh.main(["--check"]) == 1
    assert "stale" in capsys.readouterr().out
    assert target.read_bytes() == before
    assert refresh.main([]) == 0
    assert refresh.main(["--check"]) == 0
    assert "up to date" in capsys.readouterr().out


def test_demo_state_lives_at_root_with_state_doc_and_refresh_check_passes() -> None:
    from todoc.service import DatasetContext

    demo = REPO / "demo"
    assert not (demo / "references" / "state").exists()
    assert (demo / "state" / ".config.json").is_file()
    assert (demo / "state" / "01-overview.md").is_file()
    assert refresh.main(["--check"]) == 0

    ctx = DatasetContext(demo)
    folders, docs, _records, _rels, diags = ctx.scan_and_validate(write_cache=False)
    assert diags == []
    state_folder = next(f for f in folders if f["path"] == "state")
    assert state_folder["dir_type"] == "state"
    overview = next(d for d in docs if d["path"] == "state/01-overview.md")
    assert overview["doc_type"] == "state_doc"
