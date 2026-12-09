"""Plan slug-ids-instead-of-numbers, задача 11: merge driver ``todoc-record`` and ``-merge`` for generated files."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("merge_record", REPO / "tools" / "merge_record.py")
mr = importlib.util.module_from_spec(SPEC)
sys.modules["merge_record"] = mr
SPEC.loader.exec_module(mr)

BASE = {"record_id": "code_module:x", "title": "x", "responsibility": "old", "facts": {"lines": 10}}


def test_facts_from_current_branch_other_keys_three_way():
    ours = {**BASE, "facts": {"lines": 12}, "invariants": ["ours"]}
    theirs = {**BASE, "facts": {"lines": 11}, "responsibility": "new"}
    merged, conflicts = mr.merge(BASE, ours, theirs)
    assert merged == {"record_id": "code_module:x", "title": "x", "responsibility": "new", "facts": {"lines": 12},
                      "invariants": ["ours"]}
    assert list(merged) == ["record_id", "title", "responsibility", "facts", "invariants"]  # ours' key order
    assert conflicts == []


def test_same_change_both_sides_and_deletions():
    ours = {k: v for k, v in BASE.items() if k != "title"} | {"gotchas": ["g"]}
    theirs = {**BASE, "gotchas": ["g"]}
    merged, conflicts = mr.merge(BASE, ours, theirs)
    assert "title" not in merged and merged["gotchas"] == ["g"] and conflicts == []
    merged, _ = mr.merge(BASE, BASE, {k: v for k, v in BASE.items() if k != "title"})
    assert "title" not in merged  # deleted by the other branch only


def test_facts_missing_on_current_branch_taken_from_other():
    merged, _ = mr.merge({}, {"record_id": "r"}, {"record_id": "r", "facts": {"a": 1}})
    assert merged == {"record_id": "r", "facts": {"a": 1}}


def test_both_changed_one_key_is_conflict_keeping_ours():
    merged, conflicts = mr.merge(BASE, {**BASE, "responsibility": "A"}, {**BASE, "responsibility": "B"})
    assert merged["responsibility"] == "A" and conflicts == ["responsibility"]


def _files(tmp_path, base, ours, theirs):
    paths = []
    for name, data in (("base", base), ("ours", ours), ("theirs", theirs)):
        path = tmp_path / name
        path.write_text(data if isinstance(data, str) else mr.dump_json(data), encoding="utf-8")
        paths.append(str(path))
    return paths


def test_main_writes_merged_record(tmp_path, capsys):
    paths = _files(tmp_path, BASE, {**BASE, "facts": {"lines": 1}}, {**BASE, "responsibility": "new"})
    assert mr.main([*paths, "records/x.json"]) == 0
    assert json.loads(Path(paths[1]).read_text(encoding="utf-8"))["responsibility"] == "new"
    assert mr.main(paths) == 0 and capsys.readouterr().err == ""


def test_main_conflict_exit_1(tmp_path, capsys):
    paths = _files(tmp_path, BASE, {**BASE, "responsibility": "A"}, {**BASE, "responsibility": "B"})
    assert mr.main([*paths, "records/x.json"]) == 1
    assert "records/x.json: both branches changed responsibility" in capsys.readouterr().err


def test_main_empty_base_means_added_on_both_sides(tmp_path):
    paths = _files(tmp_path, "", {"record_id": "r", "facts": {"a": 1}}, {"record_id": "r", "purpose": "p"})
    assert mr.main(paths) == 0
    assert json.loads(Path(paths[1]).read_text(encoding="utf-8")) == {"record_id": "r", "facts": {"a": 1},
                                                                      "purpose": "p"}


@pytest.mark.parametrize("broken", ["not json\n", "[1, 2]\n"])
def test_main_not_an_object_falls_back_to_text_merge(tmp_path, broken):
    paths = _files(tmp_path, broken, broken, broken)
    assert mr.main(paths) == 0


def test_main_usage():
    assert mr.main(["only-one"]) == 2


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def test_git_merge_uses_attributes(tmp_path):
    """Real ``git merge``: the generated view keeps our copy without markers, the record merges by key."""
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
                 ("config", "merge.todoc-record.driver", f"{sys.executable} {REPO / 'tools/merge_record.py'} %O %A %B %P")):
        _git(repo, *args)
    (repo / ".gitattributes").write_text((REPO / ".gitattributes").read_text(encoding="utf-8"), encoding="utf-8")
    view = repo / "demo/projects/p/references/cli/docs.md"
    record = repo / "demo/projects/p/records/code_modules/x.json"
    view.parent.mkdir(parents=True)
    record.parent.mkdir(parents=True)
    view.write_text("---\ngenerated: true\n---\n\nbase\n", encoding="utf-8")
    record.write_text(mr.dump_json(BASE), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    _git(repo, "checkout", "-qb", "other")
    view.write_text("---\ngenerated: true\n---\n\nother\n", encoding="utf-8")
    record.write_text(mr.dump_json({**BASE, "facts": {"lines": 11}, "responsibility": "new"}), encoding="utf-8")
    _git(repo, "commit", "-qam", "other")
    _git(repo, "checkout", "-q", "main")
    view.write_text("---\ngenerated: true\n---\n\nmain\n", encoding="utf-8")
    record.write_text(mr.dump_json({**BASE, "facts": {"lines": 12}}), encoding="utf-8")
    _git(repo, "commit", "-qam", "main")
    result = _git(repo, "merge", "-q", "other")
    assert result.returncode != 0  # the -merge view is reported as conflicted
    assert view.read_text(encoding="utf-8").endswith("\nmain\n")  # our copy, no markers
    assert "<<<<<<<" not in view.read_text(encoding="utf-8")
    assert json.loads(record.read_text(encoding="utf-8")) == {**BASE, "facts": {"lines": 12}, "responsibility": "new"}
    unmerged = _git(repo, "diff", "--name-only", "--diff-filter=U").stdout.split()
    assert unmerged == ["demo/projects/p/references/cli/docs.md"]
