"""Tree, router and fold: one cascade in two shapes (API router and CLI tree)."""

import json
from dataclasses import asdict
from pathlib import Path, PurePosixPath

import pytest

from skill_manager.model import SectionMeta
from skill_manager.scan import scan_vault
from skill_manager.sections import load_section_meta
from skill_manager.tree import (
    filter_skills, fold_sections, match_skills, render_tree_text, router, section_dicts, vault_counts,
    within_depth,
)

GOLDEN = Path(__file__).parent / "fixtures" / "golden"
CODING = SectionMeta("coding", title="Кодинг", description="Разработка", order=1, aliases=("programming",))


def _skill(root: Path, rel: str, name: str, desc: str) -> None:
    d = root / rel
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n", encoding="utf-8")


@pytest.fixture
def vault(tmp_path):
    """The vault of the host characterization goldens (plan task 1)."""
    _skill(tmp_path, "coding/git/commit-message", "commit-message", "Пишет commit message.")
    _skill(tmp_path, "coding/review/adr", "adr", "Пишет ADR: контекст, решение, последствия.")
    _skill(tmp_path, "notes/jira-fetch", "jira-fetch", "Тянет задачу Jira в снимок.")
    _skill(tmp_path, "coding/git/!legacy-deploy", "legacy-deploy", "Мьютнутый: деплой legacy.")
    _skill(tmp_path, "notes/note-search", "note-search", "Ищет заметки по кириллическому запросу.")
    return tmp_path


def test_router_returns_children_descriptions_only(vault):
    skills, _ = scan_vault(vault)
    rows = router(skills, {"coding": SectionMeta("coding", title="Кодинг", order=1)})
    assert [r["path"] for r in rows] == ["coding", "notes"]
    assert rows[0] == {"kind": "section", "path": "coding", "title": "Кодинг",
                       "description": "", "count": 2}
    assert all("content" not in r for r in router(skills, {}, "coding/git"))


def test_filter_query_matches_section_alias(vault):
    skills, _ = scan_vault(vault)
    got = filter_skills(skills, query="programming",
                        sections={"coding": SectionMeta("coding", aliases=("programming",))})
    assert {s.name for s in got} == {"commit-message", "adr"}


def test_render_tree_text_matches_todoc_golden(vault):
    """``skills tree --within coding --max-depth 2 --output table`` of the host, without envelope lines."""
    body = json.loads((GOLDEN / "tree_table.json").read_text(encoding="utf-8"))["body"]
    expected = body.split("result:\n", 1)[1].split("\n\n| id", 1)[0]
    skills, _ = scan_vault(vault)
    sections = {"coding": CODING}
    shown = filter_skills(skills, within="coding", max_depth=2, sections=sections)
    folds = fold_sections(match_skills(skills, within="coding", sections=sections), "coding", 2, sections)
    text = render_tree_text([asdict(s) for s in shown], vault_counts(skills), False, section_dicts(sections),
                            ("name", "path", "description", "muted"),
                            cascade={f["path"]: f["count"] for f in folds},
                            collapsed={f["path"] for f in folds if f["collapsed"]})
    assert text == expected


def _golden_folds(node, found):
    if node.get("kind") == "folder":
        found.append({"path": node["path"], "count": node["count"], "collapsed": node["collapsed"]})
    for child in node.get("children", []):
        _golden_folds(child, found)
    return found


def test_fold_matches_todoc_golden_sections(vault):
    """``skills tree --depth 1`` of the host: the same folded nodes and cascading counts.

    The host fixture names its second section ``docs``; the package fixture uses
    ``notes`` because the boundary test forbids host-looking paths.
    """
    body = json.loads((GOLDEN / "tree_sections.json").read_text(encoding="utf-8"))["body"]
    root = body["data"]["result"]["root"]
    expected = [{**f, "path": "notes" if f["path"] == "docs" else f["path"]} for f in _golden_folds(root, [])]
    skills, _ = scan_vault(vault)
    folds = fold_sections(match_skills(skills), ".", 1, {"coding": CODING})
    # Like the host ``TreeResult.folders``, folds cover ancestors at every depth; the tree shows the boundary.
    assert [{k: f[k] for k in ("path", "count", "collapsed")} for f in folds
            if within_depth(f["path"], ".", 1)] == expected
    assert filter_skills(skills, max_depth=1) == []
    assert vault_counts(skills) == body["data"]["result"]["counts"]
    assert folds[1]["title"] == "Кодинг" and folds[2]["title"] == ""


def test_router_and_fold_are_one_cascade(vault):
    skills, _ = scan_vault(vault)
    sections = {"coding": CODING}
    for parent in (".", "coding", "coding/git"):
        routed = {r["path"]: r["count"] for r in router(skills, sections, parent) if r["kind"] == "section"}
        folded = {f["path"]: f["count"] for f in fold_sections(match_skills(skills, within=parent), parent, 1, sections)
                  if f["path"] != parent and PurePosixPath(f["path"]).parent == PurePosixPath(parent)}
        assert routed == folded
    git = router(skills, sections, "coding/git/", show_all=True)
    assert [(r["kind"], r["name"], r["muted"]) for r in git] == [("skill", "commit-message", False),
                                                                  ("skill", "legacy-deploy", True)]
    assert router(skills, sections, "coding/git") == [git[0]]


def test_slice_query_and_depth(vault):
    skills, _ = scan_vault(vault)
    assert [s.name for s in match_skills(skills, query="КИРИЛЛ")] == ["note-search"]       # description
    assert [s.name for s in match_skills(skills, query="review/")] == ["adr"]             # path
    assert [s.name for s in match_skills(skills, query="legacy", show_all=True)] == ["legacy-deploy"]
    assert match_skills(skills, query="legacy") == []                                      # muted hidden
    tagged = {"notes": SectionMeta("notes", tags=("jira",))}
    assert {s.name for s in match_skills(skills, query="jira", sections=tagged)} == {"jira-fetch", "note-search"}
    assert [s.name for s in filter_skills(skills, within="coding", max_depth=1)] == []
    assert within_depth("a/b", ".", 2) and not within_depth("a/b/c", "a", 1) and not within_depth("x", "a", 5)


def test_render_tree_text_folds_mutes_and_truncation(vault):
    skills, _ = scan_vault(vault)
    shown = filter_skills(skills, show_all=True, max_depth=3)
    folds = fold_sections(match_skills(skills, show_all=True), ".", 1, {})
    rows = [asdict(s) for s in shown]
    text = render_tree_text(rows, vault_counts(skills), True, section_dicts({"coding": CODING}), ("path", "muted"),
                            cascade={f["path"]: f["count"] for f in folds}, collapsed={"coding"},
                            root_label="vault")
    lines = text.splitlines()
    assert lines[0] == "vault/  (5 skills, 2 sections, 1 muted) [truncated]"
    assert "  coding/ — Кодинг: Разработка (3) ▸" in lines
    assert "      [!] coding/git/!legacy-deploy  " in lines                                  # no name field → path
    plain = render_tree_text([], vault_counts(skills), False, {"coding": {"title": "Кодинг"}}, ("name",),
                             cascade={"coding": 2}, collapsed={"coding", "."})
    assert plain.splitlines() == ["skills/  (5 skills, 2 sections, 1 muted)", "  coding/ — Кодинг (2) ▸"]
    root_fold = fold_sections(match_skills(skills), ".", 0, {})
    assert [f["path"] for f in root_fold if f["collapsed"]] == ["."]


def test_load_section_meta(tmp_path):
    def config(rel, value):
        folder = tmp_path / rel
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".config.json").write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    config("coding", {"schema_version": 1, "title": "Кодинг", "description": "Разработка", "order": 1,
                      "aliases": "programming| dev |programming|", "tags": ["code", " ", 3]})
    config("coding/git", {"title": 7, "order": True, "aliases": ["vcs", 1], "tags": "not-a-list"})
    config("numeric", {"title": "Numbers", "aliases": 5})
    config("broken", "{not json")
    config("array", "[1, 2]")
    config(".skill-manager/x", {"title": "hidden"})
    (tmp_path / "plain").mkdir()
    (tmp_path / ".config.json").write_text(json.dumps({"title": "root is not a section"}), encoding="utf-8")
    (tmp_path / "bad-utf8").mkdir()
    (tmp_path / "bad-utf8" / ".config.json").write_bytes(b"\xff\xfe")
    (tmp_path / "linked").symlink_to(tmp_path / "coding", target_is_directory=True)
    meta = load_section_meta(tmp_path)
    assert sorted(meta) == ["coding", "coding/git", "numeric"]
    assert meta["numeric"].aliases == ()
    assert meta["coding"] == SectionMeta("coding", title="Кодинг", description="Разработка", order=1,
                                         aliases=("programming", "dev"), tags=("code",))
    assert meta["coding/git"] == SectionMeta("coding/git", aliases=("vcs",))
    assert load_section_meta(tmp_path / "absent") == {}
