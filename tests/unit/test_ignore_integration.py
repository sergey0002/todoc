from __future__ import annotations

import json
from pathlib import Path

from todoc.adapters.filesystem.scanner import scan_dataset
from todoc.application import history
from todoc.application.folder_config import load_folder_configs, validate_folder_configs
from todoc.application.skills import scan_skills
from todoc.service import DatasetContext


def test_todocignore_excludes_files_invalidates_index_and_keeps_skill_script_counts(root: Path) -> None:
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / "keep.md").write_text(
        "---\ntitle: Keep\n---\n\n# Keep\n\n## Суть\n\nOk.\n",
        encoding="utf-8",
    )
    dump = root / "tmp_dump"
    dump.mkdir()
    (dump / ".config.json").write_text(json.dumps({"schema_version": 1, "title": "Dump"}), encoding="utf-8")
    (dump / "broken.json").write_text("{not-json", encoding="utf-8")

    skill_dir = root / "skills" / "coding" / "demo-skill"
    (skill_dir / "scripts").mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: Demo skill.\n---\n\n# Demo\n",
        encoding="utf-8",
    )
    (skill_dir / "scripts" / "run.sh").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fixture_skill = root / "skills" / "tmp_fixture" / "fixture-skill"
    fixture_skill.mkdir(parents=True)
    (fixture_skill / "SKILL.md").write_text(
        "---\nname: fixture-skill\ndescription: Ignored.\n---\n\n# Ignored\n",
        encoding="utf-8",
    )

    ctx = DatasetContext(root)
    res1 = ctx.ensure_index()
    history.adopt(root, [{"path": f.rel_path, "hash": f.hash} for f in ctx.scan(strict=True)[1]], store=ctx.history_store)
    assert any(d["path"] == "tmp_dump/broken.json" for d in ctx.scan_and_validate()[4])

    (root / ".todocignore").write_text(
        "tmp_dump/\nskills/tmp_fixture/\nskills/**/scripts/\n",
        encoding="utf-8",
    )
    ctx2 = DatasetContext(root)
    res2 = ctx2.ensure_index()
    assert res2["generation_id"] != res1["generation_id"]
    assert ctx2.last_ignored_count >= 3
    (dump / "broken.json").unlink()
    assert ctx2.observe_history(ctx2.scan(strict=True)[1]) == []
    _folders, docs, _records, _rels, diags = ctx2.scan_and_validate()
    paths = {d["path"] for d in docs}
    assert "notes/keep.md" in paths
    assert "tmp_dump/broken.json" not in paths
    assert "skills/coding/demo-skill/scripts/run.sh" not in paths
    assert "skills/tmp_fixture/fixture-skill/SKILL.md" not in paths
    assert diags == []

    configs, cfg_diags = load_folder_configs(root, ignore_matcher=ctx2.ignore_matcher)
    assert "tmp_dump" not in configs and cfg_diags == []
    assert validate_folder_configs(root, ignore_matcher=ctx2.ignore_matcher) == []

    skills, skill_diags = scan_skills(root / "skills", ignore_matcher=ctx2.ignore_matcher)
    assert skill_diags == []
    by_name = {s.name: s for s in skills}
    assert "demo-skill" in by_name
    assert "fixture-skill" not in by_name
    assert by_name["demo-skill"].scripts == 1


def test_negation_keeps_parent_folder_only_when_non_empty_and_reports_unreadable_ignore(root: Path) -> None:
    pack = root / "skills" / "pack"
    (pack / "good").mkdir(parents=True)
    (pack / "good" / "SKILL.md").write_text(
        "---\nname: good\ndescription: Good skill.\n---\n\n# Good\n",
        encoding="utf-8",
    )
    (pack / "good" / "helper.md").write_text("# Helper\n", encoding="utf-8")
    (pack / "empty_sub").mkdir()
    (pack / "empty_sub" / "ignored.md").write_text("# Ignored\n", encoding="utf-8")
    (pack / ".todocignore").write_text("**\n!/*/\n!/*/SKILL.md\n", encoding="utf-8")

    stats: dict[str, int] = {}
    ctx = DatasetContext(root)
    folders, files = scan_dataset(root, ignore_matcher=ctx.ignore_matcher, stats=stats)
    folder_paths = {f.rel_path for f in folders}
    file_paths = {f.rel_path for f in files}
    assert "skills/pack/good" in folder_paths
    assert "skills/pack/empty_sub" not in folder_paths
    assert "skills/pack/good/SKILL.md" in file_paths
    assert "skills/pack/good/helper.md" not in file_paths
    assert stats["ignored"] >= 2

    # Нечитаемый .todocignore виден в scan_and_validate
    (root / ".todocignore").write_bytes(b"\xff\xfeinvalid")
    ctx_bad = DatasetContext(root)
    _f, _d, _r, _rel, bad_diags = ctx_bad.scan_and_validate()
    assert any(d["code"] == "ignore.unreadable" for d in bad_diags)
