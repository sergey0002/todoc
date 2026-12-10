"""Plan slug-ids-instead-of-numbers, задача 15: ``todoc docs merge-duplicate --keep A --duplicate B``."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from click.testing import CliRunner

from test_cli_interop import _run

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "dedupe"
KEEP = "doc:bugs/bug-cas-token-differs-docs-status-tags-set.md"
DUP = "doc:bugs/bug-if-hash-token-differs-per-command.md"
DUP_STEM = "bug-if-hash-token-differs-per-command"
HOME = f"""---
title: "Главная"
---

# Главная

- [{DUP_STEM}](bugs/{DUP_STEM}.md) и [[{DUP_STEM}]].
"""
OLD = f"""---
title: "Старый дубль дубля"
doc_type: bug_report
status: duplicate
duplicate_of: "{DUP_STEM}"
---

# Старый дубль дубля

См. [[{DUP_STEM}]].
"""
VIEW = f"""---
title: "Витрина"
generated: true
---

# Витрина

[[{DUP_STEM}]]
"""


def _dataset(tmp_path: Path) -> CliRunner:
    runner = CliRunner()
    assert _run(runner, ["init", "--apply", "--root", str(tmp_path), "--no-input"]).exit_code == 0
    shutil.copytree(REPO / "demo/.todoc/doc_types/bug_report", tmp_path / ".todoc/doc_types/bug_report")
    bugs = tmp_path / "bugs"
    (bugs / "archive").mkdir(parents=True)
    for path in sorted(FIXTURES.glob("bug-*.md")):
        text = path.read_text(encoding="utf-8").replace("doc:projects/p/bugs/", "doc:bugs/")
        (bugs / path.name).write_text(text.replace("status: open\n", 'status: open\nfound: "2026-12-06"\n'),
                                      encoding="utf-8")
    (bugs / "archive" / "bug-old-duplicate.md").write_text(OLD, encoding="utf-8")
    (tmp_path / "HOME.md").write_text(HOME, encoding="utf-8")
    (tmp_path / "views").mkdir()
    (tmp_path / "views" / "view.md").write_text(VIEW, encoding="utf-8")
    return runner


def _merge(runner, tmp_path, *extra, keep=KEEP, dup=DUP):
    return _run(runner, ["docs", "merge-duplicate", "--root", str(tmp_path), "--keep", keep, "--duplicate", dup,
                         *extra])


def test_preview_then_apply_glues_the_pair(tmp_path):
    runner = _dataset(tmp_path)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*.md")}
    preview = _merge(runner, tmp_path)
    assert preview.exit_code == 0, preview.output
    body = json.loads(preview.stdout)
    result = body["data"]["result"]
    assert result["applied"] is False and result["status"] == "duplicate"
    assert result["duplicate_of"] == "bug-cas-token-differs-docs-status-tags-set"
    assert result["links_rewritten"] == 2 and result["duplicates_retargeted"] == 1
    assert result["carried"]["Шаги воспроизведения"] >= 1
    assert sorted(result["files"]) == sorted(["bugs/bug-if-hash-token-differs-per-command.md",
                                              "bugs/bug-cas-token-differs-docs-status-tags-set.md", "HOME.md",
                                              "bugs/archive/bug-old-duplicate.md"])
    assert body["diagnostics"] == []
    assert body["next_actions"][0]["argv"][-2:] == ["--if-hash", result["plan_hash"]]
    assert {p: p.read_bytes() for p in tmp_path.rglob("*.md")} == before  # preview writes nothing

    stale = _merge(runner, tmp_path, "--apply", "--if-hash", "0" * 64)
    assert stale.exit_code == 5
    applied = _merge(runner, tmp_path, "--apply", "--if-hash", result["plan_hash"])
    assert applied.exit_code == 0, applied.output
    assert json.loads(applied.stdout)["data"]["result"]["applied"] is True

    dup = (tmp_path / "bugs" / f"{DUP_STEM}.md").read_text(encoding="utf-8")
    assert 'status: "duplicate"' in dup and 'duplicate_of: "bug-cas-token-differs-docs-status-tags-set"' in dup
    keep = (tmp_path / "bugs" / "bug-cas-token-differs-docs-status-tags-set.md").read_text(encoding="utf-8")
    assert f"**Дубль [[{DUP_STEM}]]**" in keep and "Из его «Шаги воспроизведения»" in keep
    home = (tmp_path / "HOME.md").read_text(encoding="utf-8")
    assert DUP_STEM not in home
    assert "[bug-cas-token-differs-docs-status-tags-set](bugs/bug-cas-token-differs-docs-status-tags-set.md)" in home
    old = (tmp_path / "bugs" / "archive" / "bug-old-duplicate.md").read_text(encoding="utf-8")
    assert 'duplicate_of: "bug-cas-token-differs-docs-status-tags-set"' in old
    assert f"[[{DUP_STEM}]]" in old  # archived text is history: only the duplicate_of chain moves
    assert DUP_STEM in (tmp_path / "views" / "view.md").read_text(encoding="utf-8")

    again = _merge(runner, tmp_path)
    assert again.exit_code == 3 and again.exception.code == "docs.merge_duplicate_invalid"


def test_keep_newer_warns(tmp_path):
    runner = _dataset(tmp_path)
    result = _merge(runner, tmp_path, keep=DUP, dup=KEEP)
    assert result.exit_code == 0, result.output
    assert [d["code"] for d in json.loads(result.stdout)["diagnostics"]] == ["docs.merge_duplicate_keep_newer"]


def test_refusals(tmp_path):
    runner = _dataset(tmp_path)
    (tmp_path / "notes").mkdir()
    for name in ("a", "b"):
        (tmp_path / "notes" / f"{name}.md").write_text(f'---\ntitle: "{name}"\n---\n\n# {name}\n', encoding="utf-8")
    cases = [(KEEP, KEEP), (KEEP, "doc:HOME.md"), ("doc:notes/a.md", "doc:notes/b.md")]
    for keep, dup in cases:
        result = _merge(runner, tmp_path, keep=keep, dup=dup)
        assert result.exit_code == 3 and result.exception.code == "docs.merge_duplicate_invalid", (keep, dup)
    missing = _merge(runner, tmp_path, dup="doc:bugs/nope.md")
    assert missing.exception.code == "docs.not_found"
    type_json = tmp_path / ".todoc/doc_types/bug_report/type.json"
    descriptor = json.loads(type_json.read_text(encoding="utf-8"))
    type_json.write_text(json.dumps({**descriptor, "allowed_statuses": ["open"]}), encoding="utf-8")
    refused = _merge(runner, tmp_path)
    assert refused.exit_code == 3 and refused.exception.code == "docs.status_not_allowed"
