"""``project migrate-flat`` as one transactional batch (plan multi-project-workspace, task 17)."""
import json
import os
from pathlib import Path

import pytest

from todoc.application.migrate import apply_migration, plan_migration, rewrite_ignore_rules, target_path
from todoc.application.project_scope import dataset_layout
from todoc.application.source_commit import SourceCommitFailure
from todoc.application.staleness import anchors_for
from todoc.config import init_dataset
from todoc.errors import AccessError, ConflictError, ValidationError
from todoc.service import DatasetContext


def _write(root: Path, rel: str, text: str | bytes) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8")


def _md(title: str, body: str = "", front: str = "") -> str:
    return f"---\ntitle: {title}\n{front}---\n\n# {title}\n\n{body}\n"


def _manifest(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*"))
            if path.is_file() and ".todoc" not in path.relative_to(root).parts}


def _events(ctx: DatasetContext) -> int:
    return len(ctx.history_store.read_events(strict=True))


@pytest.fixture()
def flat(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-flat")
    _write(root, "ideas/a.md", _md("A", "См. [план](../plan/b.md) и [гайд](../guides/g.md#раздел)."))
    _write(root, "plan/b.md", _md("B", "[[a]] и [идея](../ideas/a.md)."))
    _write(root, "guides/g.md", _md("G", "## Раздел\n\nОбратно: [a](../ideas/a.md)."))
    return root


def _apply(root: Path, into: str = "billing", *, extract_core: bool = False) -> dict:
    ctx = DatasetContext(root)
    plan = plan_migration(ctx, into, extract_core=extract_core)
    return apply_migration(ctx, plan, if_hash=plan.plan_hash)


def test_target_path_mapping():
    assert target_path("ideas/a.md", "app", False) == "projects/app/ideas/a.md"
    assert target_path("guides/g.md", "app", False) == "projects/app/guides/g.md"
    assert target_path("guides/g.md", "app", True) == "projects/core/guides/g.md"
    assert target_path("skills/x/SKILL.md", "app", True) == "projects/core/harness/skills/x/SKILL.md"
    assert target_path("skills/x/SKILL.md", "app", False) == "projects/app/harness/skills/x/SKILL.md"
    assert target_path("skill", "app", True) == "projects/core/harness/skill"
    assert target_path("README.md", "app", True) == "projects/app/README.md"


def test_migration_batch_rewrites_cross_links_once(flat):
    ctx = DatasetContext(flat)
    events = _events(ctx)
    plan = plan_migration(ctx, "billing", extract_core=True)
    assert [move for move in plan.moves] == [
        ("guides/g.md", "projects/core/guides/g.md"), ("ideas/a.md", "projects/billing/ideas/a.md"),
        ("plan/b.md", "projects/billing/plan/b.md")]
    assert plan.counts["links"] == 2  # a → guide and guide → a cross the core split; the rest keep bytes
    assert _manifest(flat).keys() >= {"ideas/a.md", "plan/b.md", "guides/g.md"}  # preview writes nothing
    result = apply_migration(ctx, plan, if_hash=plan.plan_hash)
    assert result["applied"] and result["committed"] and result["index_published"]
    assert result["rewritten_links"] == 2 and result["removed_dirs"] == 3 and result["kept_dirs"] == []
    assert "core_convention" in result
    assert _events(ctx) == events + 1
    manifest = _manifest(flat)
    assert sorted(manifest) == [
        ".todocignore", "projects/billing/.config.json", "projects/billing/HOME.md",
        "projects/billing/ideas/a.md", "projects/billing/plan/b.md", "projects/core/.config.json",
        "projects/core/HOME.md", "projects/core/guides/g.md"]
    a = manifest["projects/billing/ideas/a.md"].decode()
    assert "[план](../plan/b.md)" in a and "[гайд](../../core/guides/g.md#раздел)" in a
    assert "[a](../../billing/ideas/a.md)" in manifest["projects/core/guides/g.md"].decode()
    assert manifest["projects/billing/plan/b.md"] == _md("B", "[[a]] и [идея](../ideas/a.md).").encode()
    assert json.loads(manifest["projects/core/.config.json"]) == {"schema_version": 1, "title": "core"}
    fresh = DatasetContext(flat)
    assert fresh.layout == "projects"
    assert not [d for d in fresh.ensure_index()["diagnostics"] if d["severity"] == "error"]


def test_migration_handles_records_assets_and_skills(flat, monkeypatch):
    _write(flat, "records/notes/n-1.json", json.dumps(
        {"schema_version": 1, "record_id": "note:n-1", "entity_type": "note", "title": "N",
         "source_path": "guides/g.md", "relations": []}, ensure_ascii=False, indent=2) + "\n")
    _write(flat, "notes/pic.png", b"\x89PNG\r\n\x1a\nbinary\xff")
    _write(flat, "notes/see.md", _md("See", "![pic](pic.png) [g](../guides/g.md)",
                                     'related: ["[[g]]"]\nsource: guides/g.md\nalso: [plan/b.md, guides, 3]\n'))
    _write(flat, "skills/demo/SKILL.md", "---\nname: demo\ndescription: Demo skill for migration tests.\n---\n\n"
                                         "# Demo\n\nСм. [ref](references/r.md).\n")
    _write(flat, "skills/demo/references/r.md", "raw reference, not data\n")
    _write(flat, "skills/demo/.todocignore", "references/\n")
    _write(flat, ".todocignore", (flat / ".todocignore").read_text() + "skills/**/scripts/\n*/tmp/x\n")
    _write(flat, "skills/demo/scripts/run.md", "not data either\n")
    anchor = anchors_for(flat, "guides/g.md")
    _write(flat, "notes/derived.md", _md("D", "", f'derived_from: ["{anchor}", "plan/b.md@sha256:00"]\n'))
    _write(flat, "records/notes/n-2.json", json.dumps(
        {"schema_version": 1, "record_id": "note:n-2", "entity_type": "note", "title": "Owned",
         "source_path": "guides/g.md", "relations": []}) + "\n")
    _write(flat, ".config.json", json.dumps({"schema_version": 1, "disabled_harness": ["doc:skills/demo/SKILL.md"]}))
    _write(flat, "ideas/.todoc.json", "{legacy, not json")
    import todoc.application.migrate as migrate

    monkeypatch.setattr(migrate, "semantic_entity_type", lambda path, data: "work_queue" if "n-2" in path else None)
    ctx = DatasetContext(flat)
    owned_before = (flat / "records/notes/n-2.json").read_bytes()
    plan = plan_migration(ctx, "billing", extract_core=True)
    codes = [w["code"] for w in plan.warnings]
    assert "migration.owned_record_paths_kept" in codes
    review = next(w for w in plan.warnings if w["code"] == "migration.ignore_rules_kept")
    assert review["rules"] == ["*/tmp/x"]
    assert plan.counts["ignore_rules"] == 1 and plan.counts["derived_from"] == 1
    result = apply_migration(ctx, plan, if_hash=plan.plan_hash)
    core, app = flat / "projects/core", flat / "projects/billing"
    record = json.loads((app / "records/notes/n-1.json").read_text())
    assert record["source_path"] == "projects/core/guides/g.md" and record["record_id"] == "note:n-1"
    assert (app / "notes/pic.png").read_bytes() == b"\x89PNG\r\n\x1a\nbinary\xff"
    see = (app / "notes/see.md").read_text()
    assert "![pic](pic.png)" in see and "[g](../../core/guides/g.md)" in see
    assert 'source: "projects/core/guides/g.md"' in see and 'related: ["[[g]]"]' in see
    assert 'also: ["projects/billing/plan/b.md", "guides", "3"]' in see  # a tag-like "guides" is no path
    assert (core / "harness/skills/demo/references/r.md").read_text() == "raw reference, not data\n"
    assert (core / "harness/skills/demo/scripts/run.md").is_file()
    assert "projects/core/harness/skills/**/scripts/" in (flat / ".todocignore").read_text()
    assert "*/tmp/x" in (flat / ".todocignore").read_text()
    derived = (app / "notes/derived.md").read_text()
    assert anchors_for(flat, "projects/core/guides/g.md") in derived
    assert "projects/billing/plan/b.md@sha256:00" in derived  # stale stays stale
    assert (app / "records/notes/n-2.json").read_bytes() == owned_before
    assert json.loads((flat / ".config.json").read_text())["disabled_harness"] == [
        "doc:projects/core/harness/skills/demo/SKILL.md"]
    assert (app / "ideas/.todoc.json").read_text() == "{legacy, not json"
    assert result["moves_total"] == len(plan.moves)
    fresh = DatasetContext(flat)
    assert (core / "harness/skills/demo/SKILL.md").is_file() and fresh.layout == "projects"
    assert not [d for d in fresh.ensure_index()["diagnostics"] if d["severity"] == "error"]


def test_migration_mid_batch_failure_restores_all_bytes_and_history(flat, monkeypatch):
    import todoc.adapters.filesystem.scanner as scanner

    ctx = DatasetContext(flat)
    before, events = _manifest(flat), _events(ctx)
    plan = plan_migration(ctx, "billing", extract_core=True)
    real = scanner.atomic_write
    calls = []

    def flaky(path, *args, **kwargs):
        calls.append(path)
        if len(calls) == 3:
            raise OSError("disk full")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(scanner, "atomic_write", flaky)
    with pytest.raises(SourceCommitFailure) as caught:
        apply_migration(ctx, plan, if_hash=plan.plan_hash)
    assert caught.value.code == "source.write_failed" and not caught.value.result["committed"]
    assert _manifest(flat) == before and _events(ctx) == events
    assert not (flat / "projects").exists() and dataset_layout(flat) == "legacy_flat"


def test_migration_history_failure_rolls_back(flat, monkeypatch):
    import todoc.application.history as history

    ctx = DatasetContext(flat)
    before, events = _manifest(flat), _events(ctx)
    plan = plan_migration(ctx, "billing")

    def fail(*_args, **_kwargs):
        raise OSError("journal")

    monkeypatch.setattr(history, "_record_event_locked", fail)
    with pytest.raises(SourceCommitFailure):
        apply_migration(ctx, plan, if_hash=plan.plan_hash)
    assert _manifest(flat) == before and _events(ctx) == events and not (flat / "projects").exists()


def test_migration_index_failure_reports_committed_state(flat, monkeypatch):
    ctx = DatasetContext(flat)
    events = _events(ctx)
    plan = plan_migration(ctx, "billing")

    def fail(*_args, **_kwargs):
        raise OSError("index")

    monkeypatch.setattr(DatasetContext, "rebuild_index", fail)
    with pytest.raises(SourceCommitFailure) as caught:
        apply_migration(ctx, plan, if_hash=plan.plan_hash)
    assert caught.value.code == "source.index_failed"
    assert caught.value.result == {"applied": True, "committed": True, "index_published": False}
    assert (flat / "projects/billing/ideas/a.md").is_file() and _events(ctx) == events + 1


def test_migration_preview_apply_binds_full_readset(flat):
    _write(flat, "notes/pic.png", b"one")
    ctx = DatasetContext(flat)
    plan = plan_migration(ctx, "billing")
    assert plan_migration(DatasetContext(flat), "billing").plan_hash == plan.plan_hash  # deterministic
    _write(flat, "notes/pic.png", b"two")  # an opaque asset is part of the read-set too
    before = _manifest(flat)
    with pytest.raises(ConflictError) as caught:
        apply_migration(DatasetContext(flat), plan, if_hash=plan.plan_hash)
    assert caught.value.code == "write.hash_mismatch" and _manifest(flat) == before
    assert plan_migration(DatasetContext(flat), "billing", extract_core=True).plan_hash != plan.plan_hash


def test_migration_preconditions(flat, tmp_path):
    ctx = DatasetContext(flat)
    with pytest.raises(ValidationError) as caught:
        plan_migration(ctx, "Bad Slug")
    assert caught.value.code == "project.invalid_slug"
    with pytest.raises(AccessError) as caught:
        plan_migration(ctx, "core")
    assert caught.value.code == "project.core_protected"
    dataset = flat / ".todoc" / "dataset.json"
    value = json.loads(dataset.read_text())
    dataset.write_text(json.dumps({**value, "layout": "legacy_flat"}))
    with pytest.raises(ValidationError) as caught:
        plan_migration(DatasetContext(flat), "billing")
    assert caught.value.code == "layout.explicit_flat"
    dataset.write_text(json.dumps(value))
    _write(flat, "plan/broken.md", _md("Broken", "[x](missing.md)"))
    with pytest.raises(ValidationError) as caught:
        plan_migration(DatasetContext(flat), "billing")
    assert caught.value.code == "migration.baseline_invalid"
    (flat / "plan/broken.md").unlink()
    _apply(flat)
    with pytest.raises(ValidationError) as caught:
        plan_migration(DatasetContext(flat), "billing")
    assert caught.value.code == "layout.already_projects"


def test_migration_target_conflicts_before_any_write(flat):
    _write(flat, "harness/skills/x/SKILL.md", "---\nname: x\ndescription: Harness skill for a collision.\n---\n\n# X\n")
    _write(flat, "skills/x/SKILL.md", "---\nname: x\ndescription: Flat skill for a collision test.\n---\n\n# X\n")
    before = _manifest(flat)
    with pytest.raises(ConflictError) as caught:
        plan_migration(DatasetContext(flat), "billing")
    assert caught.value.code == "migration.target_exists" and _manifest(flat) == before


def test_migration_existing_passport_target_conflicts(flat, monkeypatch):
    import todoc.application.migrate as migrate

    ctx = DatasetContext(flat)
    real = Path.exists

    def exists(path):
        return path.as_posix().endswith("projects/billing/HOME.md") or real(path)

    monkeypatch.setattr(migrate.Path, "exists", exists)
    with pytest.raises(ConflictError) as caught:
        plan_migration(ctx, "billing")
    assert caught.value.code == "migration.target_exists"


def test_migration_moved_target_exists(flat, monkeypatch):
    import todoc.application.migrate as migrate

    ctx = DatasetContext(flat)
    real = Path.exists
    monkeypatch.setattr(migrate.Path, "exists",
                        lambda path: path.as_posix().endswith("projects/billing/ideas/a.md") or real(path))
    with pytest.raises(ConflictError) as caught:
        plan_migration(ctx, "billing")
    assert caught.value.code == "migration.target_exists"


def test_migration_keeps_root_home_and_skips_entries(flat):
    _write(flat, "HOME.md", _md("Home", "[a](ideas/a.md) [web](https://example.org) [d](drafts/tmp.md)"))
    _write(flat, "ideas/.config.json", json.dumps({"schema_version": 1, "title": "Ideas"}))
    _write(flat, "ideas/node_modules/x.md", "vendored\n")
    _write(flat, "drafts/tmp.md", "ignored at the root\n")
    _write(flat, ".todocignore", (flat / ".todocignore").read_text() + "drafts/\n")
    os.symlink(flat / "plan", flat / "linked")
    os.symlink(flat / "plan" / "b.md", flat / "ideas" / "b-link.md")
    os.symlink(flat / "plan", flat / "ideas" / "plan-link")
    (flat / "empty").mkdir()
    result = _apply(flat)
    assert "projects/billing/HOME.md" not in result["created"]
    home = (flat / "projects/billing/HOME.md").read_text()
    assert "[a](ideas/a.md)" in home and "[d](../../drafts/tmp.md)" in home  # the ignored target stays put
    assert json.loads((flat / "projects/billing/ideas/.config.json").read_text())["title"] == "Ideas"
    assert {(row["path"], row["reason"]) for row in result["skipped"]} == {
        ("drafts", "ignored"), ("linked", "symlink"), ("ideas/node_modules", "hard_excluded"),
        ("ideas/b-link.md", "symlink"), ("ideas/plan-link", "symlink")}
    assert result["kept_dirs"] == ["ideas"] and (flat / "ideas/node_modules/x.md").is_file()
    assert not (flat / "empty").exists() and (flat / "drafts/tmp.md").is_file()


def test_migration_rmdir_failure_is_reported_not_fatal(flat, monkeypatch):
    import todoc.application.migrate as migrate

    real = Path.rmdir

    def rmdir(path):
        if path.name == "plan":
            raise OSError("busy")
        return real(path)

    monkeypatch.setattr(migrate.Path, "rmdir", rmdir)
    result = _apply(flat)
    assert result["committed"] and result["kept_dirs"] == ["plan"]


def test_migration_rejects_invalid_virtual_corpus(flat):
    import todoc.application.migrate as migrate

    ctx = DatasetContext(flat)

    real = ctx.scan_and_validate

    def failing(*args, **kwargs):
        folders, docs, records, relations, diags = real(*args, **kwargs)
        return folders, docs, records, relations, [*diags, {"severity": "error", "code": "x.y", "path": "p"}]

    ctx.scan_and_validate = failing
    with pytest.raises(ValidationError) as caught:
        migrate._validate_virtual(ctx, (), (), set(), [])
    assert caught.value.code == "migration.validation_failed"


def test_migration_active_change_conflict(flat):
    _write(flat, "changes/c1/change.json", json.dumps({"status": "proposed"}))
    _write(flat, "changes/c1/deltas/01.md", "---\ntarget: guides/g.md\n---\n\n## MODIFY: Раздел\n\nx\n")
    _write(flat, "changes/archive/2026-01-01-c0/change.json", json.dumps({"status": "archived"}))
    _write(flat, "changes/archive/2026-01-01-c0/deltas/01.md", "---\ntarget: guides/g.md\n---\n\n# Old\n")
    _write(flat, "changes/c2/deltas/01.md", "---\ntarget: plan/b.md\n---\n\n# Untouched target\n")
    _write(flat, "changes/c3/deltas/bin.md", b"\xff\xfe")
    from todoc.application import migrate

    moves = tuple((rel, target_path(rel, "billing", True)) for rel in (
        "changes/c1/deltas/01.md", "changes/archive/2026-01-01-c0/deltas/01.md", "changes/c2/deltas/01.md",
        "changes/c3/deltas/bin.md", "guides/g.md", "plan/b.md", "ideas/a.md"))
    before = {rel: (flat / rel).read_bytes() for rel, _new in moves}
    before["changes/c1/change.json"] = (flat / "changes/c1/change.json").read_bytes()
    before["changes/archive/2026-01-01-c0/change.json"] = b'{"status": "archived"}'
    mapping = dict(moves)
    final = {new: before[old] for old, new in moves}
    migrate._check_active_changes(moves, before, final, mapping)  # target bytes unchanged: fine
    final[mapping["guides/g.md"]] = b"rewritten"
    with pytest.raises(ConflictError) as caught:
        migrate._check_active_changes(moves, before, final, mapping)
    assert caught.value.code == "migration.active_change_conflict"
    assert migrate._change_status(b"\xff") is None and migrate._change_status(b"[1]") is None


def test_migration_link_without_proven_span(flat):
    _write(flat, "ideas/a.md", _md("A", "[гайд](../guides/g.md) <br>"))
    with pytest.raises(ValidationError) as caught:
        plan_migration(DatasetContext(flat), "billing", extract_core=True)
    assert caught.value.code == "migration.link_unsupported"


def test_migration_dependency_chain_reanchors_to_final_bytes(flat):
    _write(flat, "plan/c.md", _md("C", "[g](../guides/g.md)"))
    _write(flat, "plan/b2.md", _md("B2", "", f'derived_from: ["{anchors_for(flat, "plan/c.md")}"]\n'))
    _write(flat, "ideas/a2.md", _md("A2", "", f'derived_from: ["{anchors_for(flat, "plan/b2.md")}", '
                                              '{"path": "plan/c.md", "hash": "sha256:00"}, "junk"]\n'))
    result = _apply(flat, extract_core=True)
    assert result["rewritten"]["derived_from"] >= 2
    app = "projects/billing"
    assert anchors_for(flat, f"{app}/plan/c.md") in (flat / app / "plan/b2.md").read_text()
    assert anchors_for(flat, f"{app}/plan/b2.md") in (flat / app / "ideas/a2.md").read_text()


def test_rewrite_ignore_rules_shapes():
    tops = {"skills": "projects/core/harness/skills", "plan": "projects/app/plan"}
    text = ("# c\n*.tmp\nbuild/\n/plan/secret.md\n!skills/x/keep.md\n**/cache/\n*/tmp/\n"
            "attachments/raw/\n\n")
    out, count, review = rewrite_ignore_rules(text, tops)
    assert count == 2 and review == ["*/tmp/"]
    assert "/projects/app/plan/secret.md\n" in out and "!projects/core/harness/skills/x/keep.md\n" in out
    assert "*.tmp\nbuild/\n" in out and "**/cache/\n" in out and "attachments/raw/\n" in out


def test_migration_non_utf8_and_binary_dependency_target(flat):
    _write(flat, "notes/blob.bin", b"\xff\xfe\x00")
    _write(flat, "notes/d.md", _md("D", "", 'derived_from: ["notes/blob.bin@sha256:00"]\n'))
    result = _apply(flat)
    assert (flat / "projects/billing/notes/blob.bin").read_bytes() == b"\xff\xfe\x00"
    assert "projects/billing/notes/blob.bin@sha256:00" in (flat / "projects/billing/notes/d.md").read_text()
    assert result["committed"]


def test_migration_without_root_ignore_and_ignore_flips(flat):
    (flat / ".todocignore").unlink()
    result = _apply(flat)
    assert result["committed"] and result["rewritten"]["ignore_rules"] == 0 and result["warnings"] == []


def test_migration_reports_files_changing_ignore_status(flat):
    _write(flat, ".todocignore", "*/junk/\n")
    _write(flat, "ideas/junk/x.md", _md("X"))
    plan = plan_migration(DatasetContext(flat), "billing")
    flipped = next(w for w in plan.warnings if w["code"] == "migration.ignore_changed")
    assert flipped["paths"] == ["projects/billing/ideas/junk/x.md"] and flipped["count"] == 1
    assert next(w for w in plan.warnings if w["code"] == "migration.ignore_rules_kept")["rules"] == ["*/junk/"]


def test_prune_empty_keeps_files(tmp_path):
    from todoc.application.migrate import _prune_empty

    _write(tmp_path, "projects/a/b/keep.md", "x")
    (tmp_path / "projects/c/d").mkdir(parents=True)
    _prune_empty(tmp_path / "projects")
    assert (tmp_path / "projects/a/b/keep.md").is_file() and not (tmp_path / "projects/c").exists()
