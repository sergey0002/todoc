"""Plan slug-ids-instead-of-numbers, задача 14: ``todoc docs dedupe`` (read-only duplicate candidates)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from click.testing import CliRunner

from test_cli_interop import _run

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "dedupe"
OTHER = """---
title: "Дерево считает глубину от корня набора"
doc_type: bug_report
status: open
---

# Дерево считает глубину от корня набора

## Шаги воспроизведения

1. `todoc docs tree --root R --depth 1` — лишний уровень.
"""


def _dataset(tmp_path: Path) -> CliRunner:
    runner = CliRunner()
    assert _run(runner, ["init", "--apply", "--root", str(tmp_path), "--no-input"]).exit_code == 0
    shutil.copytree(REPO / "demo/.todoc/doc_types/bug_report", tmp_path / ".todoc/doc_types/bug_report")
    bugs = tmp_path / "bugs"
    (bugs / "archive").mkdir(parents=True)
    for path in sorted(FIXTURES.glob("bug-*.md")):
        target = bugs / ("archive" if "if-hash" in path.name else "") / path.name
        target.write_text(path.read_text(encoding="utf-8").replace("doc:projects/p/bugs/", "doc:bugs/"),
                          encoding="utf-8")
    (bugs / "bug-docs-tree-depth.md").write_text(OTHER, encoding="utf-8")
    return runner


def _items(result):
    assert result.exit_code == 0, result.output
    body = json.loads(result.stdout)
    return body, body["data"]["result"]["items"]


def test_dedupe_finds_the_pair_and_suggests_reading(tmp_path):
    runner = _dataset(tmp_path)
    body, items = _items(_run(runner, ["docs", "dedupe", "--root", str(tmp_path)]))
    assert [(Path(i["a_path"]).name, Path(i["b_path"]).name) for i in items] == [
        ("bug-if-hash-token-differs-per-command.md", "bug-cas-token-differs-docs-status-tags-set.md")]
    meta = body["data"]["meta"]
    assert meta["compared"] == 3 and meta["total"] == 1 and meta["min_score"] == 0.3
    assert meta["scope"]["archive_scope"] == "all" and meta["scope"]["doc_type"] == "bug_report"
    assert "write.hash_mismatch" in items[0]["shared"]["codes"]
    assert body["next_actions"][0]["argv"][-4:] == ["--id", items[0]["a"], "--section", "## Шаги воспроизведения"]


def test_dedupe_scope_focus_threshold_and_fields(tmp_path):
    runner = _dataset(tmp_path)
    _body, active = _items(_run(runner, ["docs", "dedupe", "--root", str(tmp_path), "--scope", "active"]))
    assert active == []  # one of the pair is archived
    focus = "doc:bugs/bug-docs-tree-depth.md"
    body, items = _items(_run(runner, ["docs", "dedupe", "--root", str(tmp_path), "--id", focus, "--min-score", "0",
                                       "--limit", "1", "--fields", "score,b"]))
    assert len(items) == 1 and set(items[0]) == {"score", "a", "b"} and focus in (items[0]["a"], items[0]["b"])
    assert body["data"]["meta"]["truncated"] is True and "next_actions" in body
    unknown = _run(runner, ["docs", "dedupe", "--root", str(tmp_path), "--id", "doc:nope.md"])
    assert unknown.exit_code != 0
    assert json.loads(unknown.stdout)["diagnostics"][0]["code"] == "docs.dedupe_focus_unknown"


def test_dedupe_type_without_identity_and_unreadable_file(tmp_path):
    runner = _dataset(tmp_path)
    notes = tmp_path / "notes"
    notes.mkdir()
    for name, title in (("a", "Кошки любят молоко"), ("b", "Погода сегодня дождливая")):
        (notes / f"{name}.md").write_text(f"---\ntitle: \"{title}\"\ndoc_type: note\n---\n\n# {title}\n",
                                          encoding="utf-8")
    body, items = _items(_run(runner, ["docs", "dedupe", "--root", str(tmp_path), "--doc-type", "note",
                                       "--min-score", "0", "--output", "json"]))
    assert body["data"]["meta"]["compared"] == 2 and len(items) == 1 and "next_actions" in body
    _body, none = _items(_run(runner, ["docs", "dedupe", "--root", str(tmp_path), "--doc-type", "note"]))
    assert none == []
    (notes / "broken.md").write_bytes(b"\xff")
    broken = _run(runner, ["docs", "dedupe", "--root", str(tmp_path)])
    assert broken.exit_code == 6
    assert json.loads(broken.stdout)["diagnostics"][0]["path"] == "notes/broken.md"
