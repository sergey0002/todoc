"""Auto-close of fixed bug reports into ``bugs/archive/`` (tools/bug_acceptance.py --close-fixed)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location("bug_acceptance", REPO / "tools" / "bug_acceptance.py")
ba = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("bug_acceptance", ba)
_SPEC.loader.exec_module(ba)  # type: ignore[union-attr]

BUGS = "projects/p/bugs"


def _row(key: str, path: str, status: str, evidence: str = "probe ok") -> dict:
    return {"key": key, "doc_id": path, "status": status, "evidence": evidence}


def test_close_plan_closes_fixed_probes_and_archives_terminal_reports() -> None:
    report = {
        f"{BUGS}/bug-001-a.md": "open",          # probe fixed -> close + move
        f"{BUGS}/bug-002-b.md": "fixed",         # already closed -> move only
        f"{BUGS}/bug-003-c.md": "open",          # probe open -> untouched
        f"{BUGS}/bug-004-d.md": "duplicate",     # terminal -> move
        f"{BUGS}/archive/bug-005-e.md": "fixed",  # already archived -> untouched
        f"{BUGS}/bug-006-f.md": "fixed",         # closed but probe fails again -> recurrence, stays
        f"{BUGS}/bug-007-g.md": "open",          # fixed without evidence -> not closed
    }
    rows = [_row("bug-fm-doc-type-unknown", f"{BUGS}/bug-001-a.md", ba.FIXED),
            _row("bug-readme-counters-stale", f"{BUGS}/bug-003-c.md", ba.OPEN),
            _row("bug-cyrillic-slug-docs-new", f"{BUGS}/bug-006-f.md", ba.OPEN),
            _row("bug-linkcheck-command-missing", f"{BUGS}/bug-007-g.md", ba.FIXED, evidence=" ")]
    close, moves = ba.close_plan(report, rows)
    assert [row["key"] for row in close] == ["bug-fm-doc-type-unknown"]
    assert moves == [(f"{BUGS}/bug-001-a.md", f"{BUGS}/archive/bug-001-a.md"),
                     (f"{BUGS}/bug-002-b.md", f"{BUGS}/archive/bug-002-b.md"),
                     (f"{BUGS}/bug-004-d.md", f"{BUGS}/archive/bug-004-d.md")]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_apply_close_rewrites_status_links_and_registry(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path
    live = repo / "demo"
    bugs = live / BUGS
    _write(bugs / "bug-001-a.md", '---\nid: "doc:projects/p/bugs/bug-001-a.md"\nstatus: "open"\n---\n\n# A\n\n'
           "See [B](bug-002-b.md#notes) and [plan](../plan/x.md).\n\n## Заметки\n\n- found\n")
    _write(bugs / "bug-002-b.md", "---\nstatus: fixed\n---\n\n# B\n\n[A](bug-001-a.md)\n")
    _write(bugs / "bug-003-c.md", "---\nstatus: open\n---\n\n# C\n\n[A](bug-001-a.md)\n")
    _write(live / "projects/p/plan/x.md", "# X\n")
    _write(live / "projects/p/HOME.md",
           "- [bug-fm-doc-type-unknown: A](bugs/bug-001-a.md) — `major`, open.\n- [bug-readme-counters-stale: C](bugs/bug-003-c.md) — `minor`, open.\n")
    _write(repo / "tools" / "registry.py", 'Probe("bug-fm-doc-type-unknown", "projects/p/bugs/bug-001-a.md")\n')
    monkeypatch.setattr(ba, "REPO", repo)

    close = [_row("bug-fm-doc-type-unknown", f"{BUGS}/bug-001-a.md", ba.FIXED, evidence="exit=0")]
    moves = [(f"{BUGS}/bug-001-a.md", f"{BUGS}/archive/bug-001-a.md"),
             (f"{BUGS}/bug-002-b.md", f"{BUGS}/archive/bug-002-b.md")]
    changed = ba.apply_close(live, close, moves, "2026-12-07")

    a = (bugs / "archive" / "bug-001-a.md").read_text(encoding="utf-8")
    assert not (bugs / "bug-001-a.md").exists() and not (bugs / "bug-002-b.md").exists()
    assert "status: fixed" in a and 'id: "doc:projects/p/bugs/archive/bug-001-a.md"' in a
    assert "[B](bug-002-b.md#notes)" in a and "[plan](../../plan/x.md)" in a
    assert "- 2026-12-07 — закрыт автоматически" in a and "(bug-fm-doc-type-unknown) → `fixed` (exit=0)" in a
    assert a.index("## Заметки") < a.index("закрыт автоматически")
    assert "[A](bug-001-a.md)" in (bugs / "archive" / "bug-002-b.md").read_text(encoding="utf-8")
    assert "[A](archive/bug-001-a.md)" in (bugs / "bug-003-c.md").read_text(encoding="utf-8")
    home = (live / "projects/p/HOME.md").read_text(encoding="utf-8")
    assert "(bugs/archive/bug-001-a.md) — `major`, fixed." in home
    assert "(bugs/bug-003-c.md) — `minor`, open." in home
    assert "projects/p/bugs/archive/bug-001-a.md" in (repo / "tools" / "registry.py").read_text(encoding="utf-8")
    assert "tools/registry.py" in changed


def test_apply_close_adds_notes_section_when_missing(tmp_path: Path, monkeypatch) -> None:
    live = tmp_path / "demo"
    _write(live / BUGS / "bug-001-a.md", "---\nstatus: open\n---\n\n# A\n")
    monkeypatch.setattr(ba, "REPO", tmp_path)
    ba.apply_close(live, [_row("bug-fm-doc-type-unknown", f"{BUGS}/bug-001-a.md", ba.FIXED)], [], "2026-12-07")
    text = (live / BUGS / "bug-001-a.md").read_text(encoding="utf-8")
    assert text.endswith("## Заметки\n\n- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` "
                         "(bug-fm-doc-type-unknown) → `fixed` (probe ok); перенесён в `bugs/archive/` (`--close-fixed --apply`).\n")
