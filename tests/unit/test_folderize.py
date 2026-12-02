"""Plan folderize, tasks 3–4: the folderize planner on top of the shared relocation core."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application import write_guard
from todoc.application.folderize import plan_folderize, plan_summary
from todoc.application.move import digest, plan_move
from todoc.application.paging import selection_key
from todoc.application.staleness import fragment_hash_text
from todoc.config import init_dataset
from todoc.errors import TodocError
from todoc.service import DatasetContext

IDEA = ("---\ntitle: \"Идея X\"\ntags: [idea]\n---\n# Идея X\n\n## Суть\n\nРазвернуть идею в папку.\n\n"
        "## Связи\n\nПлан: [y](../plan/y.md).\n")


def _rule(root: Path, glob: str, doc_type: str) -> None:
    path = root / ".todoc/rules/document-rules.json"
    rules = json.loads(path.read_text(encoding="utf-8"))
    rules["rules"].append({"id": "test-" + doc_type, "match": {"kind": "file", "glob": glob},
                           "assign": {"doc_type": doc_type}, "priority": 100})
    path.write_text(json.dumps(rules), encoding="utf-8")


@pytest.fixture()
def fz(tmp_path: Path) -> Path:
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-folderize")
    for folder in ("ideas", "plan", "notes", "tasks"):
        (root / folder).mkdir()
    (root / "ideas/x.md").write_text(IDEA, encoding="utf-8")
    section = fragment_hash_text(IDEA, {"path": "ideas/x.md", "section": "Суть"})[0]
    (root / "plan/y.md").write_text(
        f"---\ncovers: [\"doc:ideas/x.md\"]\nderived_from: [\"ideas/x.md#section:Суть@{section}\"]\n---\n"
        "# Y\n\nИдея: [[x]].\n", encoding="utf-8")
    (root / "HOME.md").write_text("# Home\n\n- [Идея X](ideas/x.md)\n", encoding="utf-8")
    (root / "tasks/t.json").write_text(json.dumps({"record_id": "task:t", "entity_type": "task",
                                                   "name": "Задача T", "summary": "Выгрузить."},
                                                  ensure_ascii=False) + "\n", encoding="utf-8")
    (root / "notes/hub.md").write_text("# Hub\n\n[t](../tasks/t.json)\n", encoding="utf-8")
    return root


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _files(plan) -> dict:
    return {f.path: f for f in plan.move.files}


def test_markdown_idea_becomes_a_folder(fz: Path) -> None:
    ctx = DatasetContext(fz)
    before = _tree(fz)
    plan = plan_folderize(ctx, path="ideas/x.md")
    files = _files(plan)
    assert set(files) == {"ideas/x/x.md", "ideas/x.md", "ideas/x/.config.json", "HOME.md", "plan/y.md"}
    assert files["ideas/x/x.md"].before is None and files["ideas/x.md"].after is None
    assert b"](../../plan/y.md)" in files["ideas/x/x.md"].after
    home = files["HOME.md"].after.decode()
    assert "](ideas/x/x.md)" in home
    plan_y = files["plan/y.md"].after.decode()
    assert "[[x]]" in plan_y and '"doc:ideas/x/x.md"' in plan_y and "ideas/x/x.md#section:Суть@" in plan_y
    assert json.loads(files["ideas/x/.config.json"].after) == plan.config == {
        "schema_version": 1, "title": "Идея X", "description": "Развернуть идею в папку.", "tags": ["idea"]}
    assert plan.kind == "document" and plan.folder == "ideas/x" and plan.record_id is None
    assert plan.move.new_id == "doc:ideas/x/x.md" and plan.move.old_id == "doc:ideas/x.md"
    assert plan.type_pinned is False and plan.move.rewrites["links"] == 2 and plan.move.rewrites["derived_from"] == 1
    assert plan.move.new_stale == ()
    assert _tree(fz) == before                                    # preview writes nothing, .todoc included
    assert plan_folderize(DatasetContext(fz), entity_id="doc:ideas/x.md").plan_hash == plan.plan_hash
    summary = plan_summary(plan, limit=2)
    assert summary["files_total"] == 5 and summary["files_returned"] == 2 and summary["files_truncated"]
    assert summary["config_path"] == "ideas/x/.config.json" and summary["files"][0]["before_hash"] is None
    other = plan_folderize(DatasetContext(fz), path="ideas/x.md", title="Другое")
    assert other.plan_hash != plan.plan_hash and other.options["title"] == "Другое"


def test_config_is_not_a_document_of_the_virtual_state(fz: Path) -> None:
    from todoc.application.move import validate_files
    ctx = DatasetContext(fz)
    plan = plan_folderize(ctx, path="ideas/x.md")
    corpus = tuple(f for f in plan.move.files if not f.path.endswith(".config.json"))
    virtual = validate_files(ctx, corpus, create_dir="ideas/x")
    paths = {d["path"] for d in virtual["documents"]}
    assert ".config.json" not in " ".join(paths) and "ideas/x/x.md" in paths
    assert len(virtual["documents"]) == len(ctx.read_index()["documents"])


def test_inferred_type_is_pinned(fz: Path) -> None:
    _rule(fz, "**/ideas/*.md", "note")
    plan = plan_folderize(DatasetContext(fz), path="ideas/x.md")
    assert plan.type_pinned and plan.move.old_type == plan.move.new_type == "note"
    assert b'doc_type: "note"' in _files(plan)["ideas/x/x.md"].after


def test_type_change_after_pin_is_refused(fz: Path) -> None:
    _rule(fz, "**/tasks/*.json", "note")
    with pytest.raises(TodocError) as caught:
        plan_folderize(DatasetContext(fz), path="tasks/t.json")
    assert caught.value.code == "folderize.type_changed"


def test_unpinned_validation_failure_retries_with_pin(fz: Path) -> None:
    _rule(fz, "**/ideas/*.md", "note")
    _rule(fz, "**/ideas/*/*.md", "adr")              # the folder would make it an ADR without the pin
    plan = plan_folderize(DatasetContext(fz), path="ideas/x.md")
    assert plan.type_pinned and plan.move.new_type == "note"


def test_record_moves_byte_for_byte(fz: Path) -> None:
    ctx = DatasetContext(fz)
    plan = plan_folderize(ctx, entity_id="task:t")
    files = _files(plan)
    assert files["tasks/t/t.json"].after == (fz / "tasks/t.json").read_bytes()
    assert b"](../tasks/t/t.json)" in files["notes/hub.md"].after
    assert plan.kind == "record" and plan.record_id == "task:t"
    assert plan.config == {"schema_version": 1, "title": "Задача T", "description": "Выгрузить."}
    assert plan.move.new_id == "doc:tasks/t/t.json"
    with pytest.raises(TodocError) as caught:
        plan_folderize(ctx, path="tasks/t.json", keep_id=True)
    assert caught.value.code == "usage.error"


def test_record_with_meta_envelope(fz: Path) -> None:
    (fz / "notes/env.json").write_text(json.dumps({"meta": {"title": "Конверт"}, "items": []}), encoding="utf-8")
    with pytest.raises(TodocError) as caught:      # a plain JSON document holds no record
        plan_folderize(DatasetContext(fz), path="notes/env.json")
    assert caught.value.code == "folderize.source_unsupported"


@pytest.mark.parametrize(("setup", "kwargs", "code"), [
    (lambda r: (r / "ideas/x").mkdir(), {"path": "ideas/x.md"}, "folderize.target_exists"),
    (lambda r: (r / "ideas/x").write_text("x"), {"path": "ideas/x.md"}, "folderize.target_exists"),
    (lambda r: (r / "ideas/z").mkdir() or (r / "ideas/z/z.md").write_text("# Z\n"),
     {"path": "ideas/z/z.md"}, "folderize.already_folderized"),
    (lambda r: (r / "skills/s").mkdir(parents=True) or (r / "skills/s/SKILL.md").write_text(
        "---\nname: s\ndescription: d\n---\n# S\n"), {"path": "skills/s/SKILL.md"}, "folderize.source_unsupported"),
    (lambda r: (r / "notes/t.csv").write_text("a,b\n1,2\n"), {"path": "notes/t.csv"}, "folderize.source_unsupported"),
    (lambda r: (r / "notes/two.json").write_text(json.dumps([
        {"record_id": "task:a", "entity_type": "task"}, {"record_id": "task:b", "entity_type": "task"}])),
     {"path": "notes/two.json"}, "folderize.source_unsupported"),
    (lambda r: None, {"path": "ideas/missing.md"}, "folderize.source_not_found"),
    (lambda r: None, {"entity_id": "doc:nope"}, "folderize.source_not_found"),
    (lambda r: (r / "notes/t.md").write_text("---\nid: task:t\n---\n# T\n"), {"entity_id": "task:t"},
     "folderize.source_ambiguous"),
    (lambda r: None, {}, "usage.error"),
    (lambda r: None, {"path": "ideas/x.md", "entity_id": "doc:ideas/x.md"}, "usage.error"),
    (lambda r: (r / "notes/bad.md").write_text("[broken](missing.md)\n"), {"path": "ideas/x.md"},
     "move.baseline_invalid"),
    (lambda r: (r / ".todocignore").write_text("ideas/x/\n"), {"path": "ideas/x.md"}, "folderize.target_ignored"),
    (lambda r: (r / ".todocignore").write_text("**/.config.json\n"), {"path": "ideas/x.md"},
     "folderize.target_ignored"),
    (lambda r: (r / ".todocignore").write_text("ideas/*/*.md\n"), {"path": "ideas/x.md"},
     "folderize.target_ignored"),
    (lambda r: None, {"path": "ideas/x.md", "title": "x" * 81}, "folderize.config_invalid"),
    (lambda r: (r / "notes/a").mkdir() or (r / "notes/a/.config.json").write_text(
        json.dumps({"schema_version": 1, "title": "A", "aliases": "Папка|другое"})),
     {"path": "ideas/x.md", "aliases": "x|папка"}, "folderize.alias_collision"),
])
def test_refusals(fz: Path, setup, kwargs, code: str) -> None:
    setup(fz)
    with pytest.raises(TodocError) as caught:
        plan_folderize(DatasetContext(fz), **kwargs)
    assert caught.value.code == code


def test_aliases_without_collision_are_kept(fz: Path) -> None:
    (fz / "notes/a").mkdir()
    (fz / "notes/a/.config.json").write_text(json.dumps({"schema_version": 1, "title": "A", "aliases": "иное"}))
    plan = plan_folderize(DatasetContext(fz), path="ideas/x.md", aliases="x|папка", order=2)
    assert plan.config["aliases"] == "x|папка" and plan.config["order"] == 2


def test_root_level_document(fz: Path) -> None:
    plan = plan_folderize(DatasetContext(fz), path="HOME.md")
    assert plan.folder == "HOME" and plan.move.target == "HOME/HOME.md"
    assert b"](../ideas/x.md)" in _files(plan)["HOME/HOME.md"].after


def test_owned_records(fz: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(write_guard.SEMANTIC_OWNERS, "owned", "queues")
    (fz / "tasks/q.json").write_text(json.dumps({"record_id": "owned:q", "entity_type": "owned",
                                                 "source_path": "ideas/x.md"}) + "\n", encoding="utf-8")
    with pytest.raises(TodocError) as caught:       # the rewrite would change an owned record
        plan_folderize(DatasetContext(fz), path="ideas/x.md")
    assert caught.value.code == "queue.semantic_write_required"
    plan = plan_folderize(DatasetContext(fz), entity_id="owned:q")   # same bytes elsewhere: allowed
    assert _files(plan)["tasks/q/q.json"].after == (fz / "tasks/q.json").read_bytes()


def test_plan_move_hash_keeps_its_formula(fz: Path) -> None:
    ctx = DatasetContext(fz)
    plan = plan_move(ctx, source="ideas/x.md", target="notes/x.md")
    expected = selection_key([1, plan.dataset_id, "ideas/x.md", "notes/x.md", "doc:ideas/x.md", "doc:notes/x.md",
                              plan.corpus_digest, plan.planned_on, {"keep_id": False, "pin_type": False},
                              [(f.path, digest(f.before), digest(f.after)) for f in plan.files]])
    assert plan.plan_hash == expected
    assert not any(f.path.endswith(".config.json") for f in plan.files)


def test_relocation_rejects_a_foreign_create_dir(fz: Path) -> None:
    from todoc.application.move import plan_relocation
    ctx = DatasetContext(fz)
    payload = ctx.read_index()
    doc = next(d for d in payload["documents"] if d["path"] == "ideas/x.md")
    with pytest.raises(TodocError) as caught:
        plan_relocation(ctx, payload, doc, "ideas/x/x.md", keep_id=False, pin_type=False, create_dir="other")
    assert caught.value.code == "move.target_dir_missing"


def test_core_refusals_pass_through(fz: Path) -> None:
    idea = fz / "ideas/x.md"
    plan_text = (fz / "plan/y.md").read_text(encoding="utf-8")
    y_hash = fragment_hash_text(plan_text, {"path": "plan/y.md"})[0]
    idea.write_text(idea.read_text(encoding="utf-8").replace(
        "tags: [idea]", f'tags: [idea]\nderived_from: ["plan/y.md@{y_hash}"]'), encoding="utf-8")
    with pytest.raises(TodocError) as caught:
        plan_folderize(DatasetContext(fz), path="ideas/x.md")
    assert caught.value.code == "move.dependency_cycle"


def test_unreadable_source_is_refused(fz: Path) -> None:
    from todoc.application.folderize import _resolve
    doc = {"path": "ideas/x.md", "document_id": "doc:ideas/x.md", "format": "markdown", "status": "unreadable"}
    with pytest.raises(TodocError) as caught:
        _resolve({"documents": [doc], "records": []}, fz, "ideas/x.md", None)
    assert caught.value.code == "move.source_unreadable"


# --- Task 4: apply, history and revert -------------------------------------------------------------

def _source_tree(root: Path) -> dict[str, bytes]:
    return {k: v for k, v in _tree(root).items() if not k.startswith(".todoc/")}


def _apply(root: Path, **kwargs):
    from todoc.application.folderize import apply_folderize
    ctx = DatasetContext(root)
    plan = plan_folderize(ctx, **kwargs)
    return ctx, plan, apply_folderize(ctx, plan, if_plan_hash=plan.plan_hash)


def test_apply_writes_one_event_and_validates(fz: Path) -> None:
    from todoc.application.folder_config import load_folder_configs
    ctx, plan, out = _apply(fz, path="ideas/x.md", aliases="икс")
    assert out["applied"] and out["committed"] and out["index_published"]
    assert out["change_id"].startswith("folderize:") and out["folder"] == "ideas/x"
    assert not (fz / "ideas/x.md").exists() and (fz / "ideas/x/x.md").is_file()
    assert json.loads((fz / "ideas/x/.config.json").read_text(encoding="utf-8"))["aliases"] == "икс"
    events = ctx.history_store.read_events(strict=True)
    assert [e["kind"] for e in events] == ["doc.folderize"] and len(events[0]["paths"]) == 5
    configs = load_folder_configs(fz)[0]
    assert configs["ideas/x"].title == "Идея X" and configs["ideas/x"].aliases == ["икс"]
    index = DatasetContext(fz).read_index()
    assert "ideas/x/x.md" in {d["path"] for d in index["documents"]}
    assert not [d for d in index["diagnostics"] if d["severity"] == "error"]
    from click.testing import CliRunner
    from todoc.cli import cli
    checked = CliRunner().invoke(cli, ["--root", str(fz), "validate", "--all"])
    assert checked.exit_code == 0 and json.loads(checked.output)["diagnostics"] == []


def test_stale_preview_is_refused(fz: Path) -> None:
    from todoc.application.folderize import apply_folderize
    from dataclasses import replace
    ctx = DatasetContext(fz)
    plan = plan_folderize(ctx, path="ideas/x.md")
    with pytest.raises(TodocError) as caught:
        apply_folderize(ctx, plan, if_plan_hash="")
    assert caught.value.code == "usage.error"
    with pytest.raises(TodocError) as caught:
        apply_folderize(ctx, plan, if_plan_hash="sha256:other")
    assert caught.value.code == "folderize.plan_stale"
    before = _source_tree(fz)
    (fz / "notes/new.md").write_text("# New\n", encoding="utf-8")
    with pytest.raises(TodocError) as caught:
        apply_folderize(ctx, plan, if_plan_hash=plan.plan_hash)
    assert caught.value.code == "folderize.plan_stale"
    assert _source_tree(fz) == {**before, "notes/new.md": b"# New\n"}
    fresh = plan_folderize(DatasetContext(fz), path="ideas/x.md")
    drifted = replace(fresh, options={**fresh.options, "title": "Другой"})   # same hash, different live plan
    with pytest.raises(TodocError) as caught:
        apply_folderize(DatasetContext(fz), drifted, if_plan_hash=fresh.plan_hash)
    assert caught.value.code == "folderize.plan_stale"


def test_write_failure_rolls_back_and_leaves_no_folder(fz: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import todoc.adapters.filesystem.scanner as scanner
    from todoc.application.folderize import apply_folderize
    from todoc.application.move import MoveFailure
    before = _source_tree(fz)
    ctx = DatasetContext(fz)
    plan = plan_folderize(ctx, path="ideas/x.md")
    real = scanner.atomic_write

    def write(path, *args, **kwargs):
        if path.name == "HOME.md":
            raise OSError("write failed")
        return real(path, *args, **kwargs)
    monkeypatch.setattr(scanner, "atomic_write", write)
    with pytest.raises(MoveFailure) as caught:
        apply_folderize(ctx, plan, if_plan_hash=plan.plan_hash)
    assert caught.value.code == "move.write_failed" and not caught.value.result["committed"]
    assert _source_tree(fz) == before and not (fz / "ideas/x").exists()


def test_index_failure_after_commit_keeps_the_folder(fz: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from todoc.application.folderize import apply_folderize
    from todoc.application.move import MoveFailure
    ctx = DatasetContext(fz)
    plan = plan_folderize(ctx, path="ideas/x.md")

    def fail(*args, **kwargs):
        raise OSError("index down")
    monkeypatch.setattr(DatasetContext, "rebuild_index", fail)
    with pytest.raises(MoveFailure) as caught:
        apply_folderize(ctx, plan, if_plan_hash=plan.plan_hash)
    assert caught.value.result["committed"] and (fz / "ideas/x/x.md").is_file()


def test_revert_restores_the_tree_and_removes_the_folder(fz: Path) -> None:
    from todoc.application.history import plan_revert_event, revert_event
    before = _source_tree(fz)
    ctx, _plan, out = _apply(fz, path="ideas/x.md")
    preview = plan_revert_event(ctx, out["change_id"])
    assert preview["kind"] == "doc.folderize" and preview["folder"] == "ideas/x"
    done = revert_event(ctx, out["change_id"], if_plan_hash=preview["plan_hash"])
    assert done["folder_removed"] is True and done["folder"] == "ideas/x"
    assert _source_tree(fz) == before
    assert not (fz / "ideas/x").exists()
    kinds = [e["kind"] for e in DatasetContext(fz).history_store.read_events(strict=True)]
    assert kinds == ["doc.folderize", "doc.folderize.revert"]
    folders = DatasetContext(fz).read_index().get("folders", [])
    assert "ideas/x" not in {f.get("path") for f in folders} and "ideas" in {f.get("path") for f in folders}
    with pytest.raises(TodocError) as caught:
        plan_revert_event(DatasetContext(fz), out["change_id"])
    assert caught.value.code == "move.revert_conflict"


def test_revert_keeps_a_folder_with_foreign_files(fz: Path) -> None:
    from todoc.application.history import plan_revert_event, revert_event
    ctx, _plan, out = _apply(fz, path="ideas/x.md")
    (fz / "ideas/x/extra.txt").write_text("чужое", encoding="utf-8")
    preview = plan_revert_event(DatasetContext(fz), out["change_id"])
    done = revert_event(DatasetContext(fz), out["change_id"], if_plan_hash=preview["plan_hash"])
    assert done["folder_removed"] is False and (fz / "ideas/x/extra.txt").is_file()
    assert (fz / "ideas/x.md").is_file()


def test_revert_after_an_edit_conflicts(fz: Path) -> None:
    from todoc.application.history import plan_revert_event
    ctx, _plan, out = _apply(fz, path="ideas/x.md")
    path = fz / "ideas/x/x.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nправка\n", encoding="utf-8")
    with pytest.raises(TodocError) as caught:
        plan_revert_event(DatasetContext(fz), out["change_id"])
    assert caught.value.code == "move.revert_conflict"


def test_record_folderize_round_trip(fz: Path) -> None:
    from todoc.application.history import plan_revert_event, revert_event
    record = (fz / "tasks/t.json").read_bytes()
    ctx, _plan, out = _apply(fz, entity_id="task:t")
    assert (fz / "tasks/t/t.json").read_bytes() == record and out["record_id"] == "task:t"
    preview = plan_revert_event(DatasetContext(fz), out["change_id"])
    revert_event(DatasetContext(fz), out["change_id"], if_plan_hash=preview["plan_hash"])
    assert (fz / "tasks/t.json").read_bytes() == record and not (fz / "tasks/t").exists()


def test_remove_empty_folder_guards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from todoc.application.folderize import remove_empty_folder
    assert remove_empty_folder(tmp_path, None) is False
    assert remove_empty_folder(tmp_path, "missing") is False
    (tmp_path / "real").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "real")
    assert remove_empty_folder(tmp_path, "link") is False
    (tmp_path / "full").mkdir()
    (tmp_path / "full/f").write_text("x")
    assert remove_empty_folder(tmp_path, "full") is False

    def denied(self):
        raise OSError("busy")
    monkeypatch.setattr(Path, "rmdir", denied)
    assert remove_empty_folder(tmp_path, "real") is False
