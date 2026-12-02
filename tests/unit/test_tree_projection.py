"""Typed tree projection core (plan typed-tree-implementation, task 1)."""

from __future__ import annotations

from typing import Any

from todoc.application.tree_projection import (
    apply_limit,
    count,
    cut_depth,
    lineage_paths,
    project_lineage,
    project_subtree,
    render_outline,
)


def folder(path: str, dir_type: str, matches: bool = True, **extra: Any) -> dict[str, Any]:
    return {"path": path, "dir_type": dir_type, "matches": matches, **extra}


def doc(path: str, doc_type: str = "state_doc", **extra: Any) -> dict[str, Any]:
    return {"kind": "document", "path": path, "doc_type": doc_type, **extra}


CHAIN = [
    folder("platform", "project"),
    folder("platform/notes", "notes", False),
    folder("platform/notes/deep", "notes", False),
    folder("platform/notes/deep/research", "research", False),
    folder("platform/notes/deep/research/billing", "project"),
    folder("platform/empty", "project"),
]
CHAIN_ITEMS = [
    doc("platform/state.md"),
    doc("platform/notes/note.md"),
    doc("platform/notes/deep/research/billing/state.md"),
]


def paths(nodes: list[dict[str, Any]]) -> list[str]:
    return [node["path"] for node in nodes]


def test_contraction_skips_intermediate_folders_and_drops_their_items() -> None:
    roots = project_subtree(CHAIN, CHAIN_ITEMS, ("platform",))
    assert paths(roots) == ["platform"]
    platform = roots[0]
    assert platform["skipped_dirs"] == 0
    assert [item["path"] for item in platform["items"]] == ["platform/state.md"]
    assert paths(platform["children"]) == ["platform/notes/deep/research/billing"]
    billing = platform["children"][0]
    assert billing["skipped_dirs"] == 3
    assert billing["dir_type"] == "project"
    assert count(roots) == (2, 2)


def test_keep_empty_shows_empty_matching_folders() -> None:
    roots = project_subtree(CHAIN, CHAIN_ITEMS, ("platform",), keep_empty=True)
    assert paths(roots[0]["children"]) == ["platform/empty", "platform/notes/deep/research/billing"]


def test_without_type_filter_every_folder_matches_and_empty_branches_are_pruned() -> None:
    every = [dict(entry, matches=True) for entry in CHAIN]
    roots = project_subtree(every, CHAIN_ITEMS, ("platform",))
    notes = roots[0]["children"][0]
    assert notes["path"] == "platform/notes" and notes["skipped_dirs"] == 0
    assert [item["path"] for item in notes["items"]] == ["platform/notes/note.md"]
    assert count(roots) == (5, 3)


def test_non_matching_within_gives_several_roots_counted_from_within() -> None:
    folders = [folder(".", "unknown", False), folder("plan", "plan"), folder("a", "notes", False),
               folder("a/b", "notes", False), folder("a/b/plan", "plan")]
    items = [doc("plan/x.md", "plan"), doc("a/b/plan/y.md", "plan"), doc("top.md", "note")]
    roots = project_subtree(folders, items, (".",))
    assert paths(roots) == ["a/b/plan", "plan"]
    assert [root["skipped_dirs"] for root in roots] == [2, 0]


def test_nested_within_paths_use_the_deepest_anchor() -> None:
    folders = [folder("a", "x", False), folder("a/b", "x", False), folder("a/b/c", "y")]
    roots = project_subtree(folders, [doc("a/b/c/z.md")], ("a", "a/b"))
    assert roots[0]["skipped_dirs"] == 0


def test_root_folder_of_dataset_can_be_a_node() -> None:
    folders = [folder(".", "project"), folder("plan", "plan")]
    roots = project_subtree(folders, [doc("top.md"), doc("plan/x.md")], (".",))
    assert paths(roots) == ["."]
    assert paths(roots[0]["children"]) == ["plan"]
    assert roots[0]["children"][0]["skipped_dirs"] == 0


def test_children_follow_config_order_then_path() -> None:
    folders = [folder("r", "p"), folder("r/a", "p", order=2), folder("r/b", "p", order=1), folder("r/c", "p")]
    items = [doc("r/a/1.md"), doc("r/b/1.md"), doc("r/c/1.md")]
    roots = project_subtree(folders, items, ("r",))
    assert paths(roots[0]["children"]) == ["r/b", "r/a", "r/c"]


def test_items_of_unknown_folders_are_ignored() -> None:
    roots = project_subtree([folder("r", "p")], [doc("elsewhere/x.md"), doc("r/y.md")], ("r",))
    assert [item["path"] for item in roots[0]["items"]] == ["r/y.md"]


def test_cut_depth_counts_on_the_contracted_tree() -> None:
    roots = project_subtree(CHAIN, CHAIN_ITEMS, ("platform",))
    cut_depth(roots, 0)
    assert roots[0]["children"] == [] and roots[0]["children_truncated"] == 1
    roots = project_subtree(CHAIN, CHAIN_ITEMS, ("platform",))
    cut_depth(roots, 1)
    assert "children_truncated" not in roots[0]
    assert paths(roots[0]["children"]) == ["platform/notes/deep/research/billing"]


def test_apply_limit_cuts_items_and_folders_in_pre_order() -> None:
    folders = [folder("r", "p"), folder("r/a", "p"), folder("r/b", "p")]
    items = [doc("r/1.md"), doc("r/2.md"), doc("r/a/1.md"), doc("r/b/1.md")]
    roots = project_subtree(folders, items, ("r",))
    assert apply_limit(roots, 100) is False
    roots = project_subtree(folders, items, ("r",))
    assert apply_limit(roots, 2) is True
    assert [item["path"] for item in roots[0]["items"]] == ["r/1.md"]
    assert roots[0]["items_truncated"] == 1
    assert roots[0]["children"] == [] and roots[0]["children_truncated"] == 2
    roots = project_subtree(folders, items, ("r",))
    assert apply_limit(roots, 5) is True
    assert paths(roots[0]["children"]) == ["r/a"]
    assert roots[0]["children_truncated"] == 1


def test_apply_limit_drops_extra_roots_and_adds_to_depth_counts() -> None:
    folders = [folder("a", "p"), folder("a/x", "p"), folder("b", "p")]
    items = [doc("a/1.md"), doc("a/x/1.md"), doc("b/1.md")]
    roots = project_subtree(folders, items, (".",))
    cut_depth(roots, 0)
    assert apply_limit(roots, 2) is True
    assert paths(roots) == ["a"]
    assert roots[0]["children_truncated"] == 1


def test_lineage_paths() -> None:
    assert lineage_paths(".") == ["."]
    assert lineage_paths("a/b/c") == [".", "a", "a/b", "a/b/c"]


def test_lineage_keeps_matching_ancestors_with_their_own_items() -> None:
    folders = [folder(".", "unknown", False), folder("skills", "skill"), folder("skills/proc", "skill"),
               folder("skills/proc/x", "unknown", False), folder("skills/proc/x/references", "references"),
               folder("other", "skill")]
    items = [doc("skills/SKILL.md", "agent_skill"), doc("skills/proc/x/references/r.md", "reference"),
             doc("skills/proc/x/deep.md"), doc("other/SKILL.md")]
    chain = project_lineage(folders, items, "skills/proc/x/references")
    assert paths(chain) == ["skills", "skills/proc/x/references"]
    assert [node["skipped_dirs"] for node in chain] == [0, 2]
    assert all(node["children"] == [] for node in chain)
    with_empty = project_lineage(folders, items, "skills/proc/x/references", keep_empty=True)
    assert paths(with_empty) == ["skills", "skills/proc", "skills/proc/x/references"]
    assert [node["skipped_dirs"] for node in with_empty] == [0, 0, 1]


def test_render_outline_subtree_lineage_and_empty() -> None:
    roots = project_subtree(CHAIN + [folder("platform/many", "project")],
                            CHAIN_ITEMS + [doc("platform/many/a.md", title="A"), doc("platform/many/b.md")],
                            ("platform",))
    roots[0]["title"] = "Platform"
    record = {"kind": "record", "path": "platform/c.json", "entity_type": "competitor", "title": "c.json"}
    roots[0]["items"].append(record)
    roots[0]["children"][1]["items_truncated"] = 2
    roots[0]["children_truncated"] = 4
    text = render_outline(roots)
    assert text.splitlines()[0] == "platform/ [project] — Platform"
    assert "  - state.md [state_doc]" in text
    assert "  - c.json [record: competitor]" in text
    assert "  many/ [project]" in text and "    - a.md [state_doc] — A" in text
    assert "  notes/deep/research/billing/ [project] (skipped dirs: 3)" in text
    assert "    … +2 items" in text and "  … +4 folders" in text
    chain = project_lineage(CHAIN, CHAIN_ITEMS, "platform/notes/deep/research/billing")
    lineage = render_outline(chain, mode="lineage").splitlines()
    assert lineage[0] == "platform/ [project]"
    assert lineage[2] == "  platform/notes/deep/research/billing/ [project] (skipped dirs: 3)"
    assert render_outline([]) == "(empty)"
