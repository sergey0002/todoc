"""Plan toggleable-rules, task 2: disabled items in ``docs search|list|tree``, ``tree`` and ``docs read``."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset

MUTED = "skills/coding/git/!legacy-deploy/SKILL.md"
LIVE = "skills/coding/git/release/SKILL.md"


def write(root, rel, title, body="Деплой стенда и релиз."):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    slug = rel.replace("/", "-").replace("!", "")
    path.write_text(f"---\nid: doc:{slug}\ntitle: \"{title}\"\nlang: ru\ncreated: 2026-12-03\n"
                    f"updated: 2026-12-03\n---\n\n# {title}\n\n{body}\n", encoding="utf-8")


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-disabled")
    write(root, MUTED, "Деплой legacy")
    write(root, LIVE, "Релиз")
    write(root, "notes/plain.md", "Заметка", "Ничего общего.")
    return root


def run(root, *args):
    result = CliRunner().invoke(cli, [*args, "--root", str(root)])
    return result, (json.loads(result.output) if result.output.startswith("{") else None)


def paths(items):
    return [(item["path"], item.get("disabled_by")) for item in items]


MODES = [
    ([], "hide", [(LIVE, None)], 1),
    (["--include-disabled"], "include", [(MUTED, "mute"), (LIVE, None)], 0),
    (["--disabled-only"], "only", [(MUTED, "mute")], 0),
]


@pytest.mark.parametrize(("flags", "mode", "expected", "hidden"), MODES)
def test_docs_list_modes(root, flags, mode, expected, hidden):
    _, out = run(root, "docs", "list", "--within", "skills", *flags)
    meta = out["data"]["meta"]
    assert (meta["disabled_mode"], meta["hidden_disabled"]) == (mode, hidden)
    assert paths(out["data"]["result"]["items"]) == expected


@pytest.mark.parametrize(("flags", "mode", "expected", "hidden"), MODES)
def test_docs_search_query_and_filter_modes(root, flags, mode, expected, hidden):
    _, out = run(root, "docs", "search", "--query", "деплой", "--within", "skills", *flags)
    meta = out["data"]["meta"]
    assert (meta["disabled_mode"], meta["hidden_disabled"]) == (mode, hidden)
    assert sorted(paths(out["data"]["result"]["items"])) == sorted(expected)
    _, out = run(root, "docs", "search", "--within", "skills", *flags)
    assert out["data"]["meta"]["hidden_disabled"] == hidden
    assert paths(out["data"]["result"]["items"]) == expected


def test_docs_search_hidden_counts_only_query_matches(root):
    _, out = run(root, "docs", "search", "--query", "заметка")
    assert out["data"]["meta"]["hidden_disabled"] == 0
    assert paths(out["data"]["result"]["items"]) == [("notes/plain.md", None)]


@pytest.mark.parametrize(("flags", "mode", "expected", "hidden"), [
    ([], "hide", ["skills/coding/git/release", LIVE], 2),
    (["--include-disabled"], "include",
     ["skills/coding/git/!legacy-deploy", "skills/coding/git/release", MUTED, LIVE], 0),
    (["--disabled-only"], "only", ["skills/coding/git/!legacy-deploy", MUTED], 0),
])
def test_docs_tree_modes(root, flags, mode, expected, hidden):
    _, out = run(root, "docs", "tree", "--within", "skills/coding/git", "--view", "flat", *flags)
    meta = out["data"]["meta"]
    assert (meta["disabled_mode"], meta["hidden_disabled"]) == (mode, hidden)
    items = [item for item in out["data"]["result"]["items"] if item["path"] != "skills/coding/git"]
    assert [item["path"] for item in items] == expected
    assert all(item.get("disabled") is ("!" in item["path"] or None) for item in items)


def walk(nodes):
    for node in nodes:
        yield node
        yield from node["items"]
        yield from walk(node["children"])


@pytest.mark.parametrize(("flags", "mode", "expected", "hidden"), [
    ([], "hide", {"skills/coding/git/release", LIVE}, 2),
    (["--include-disabled"], "include",
     {"skills/coding/git/!legacy-deploy", "skills/coding/git/release", MUTED, LIVE}, 0),
    (["--disabled-only"], "only", {"skills/coding/git/!legacy-deploy", MUTED}, 0),
])
def test_tree_modes(root, flags, mode, expected, hidden):
    _, out = run(root, "tree", "--within", "skills/coding/git", *flags)
    meta = out["data"]["meta"]
    assert (meta["disabled_mode"], meta["hidden_disabled"]) == (mode, hidden)
    seen = {node["path"] for node in walk(out["data"]["result"]["nodes"])} - {"skills/coding/git"}
    assert seen == expected
    marked = {node["path"]: node.get("disabled_by") for node in walk(out["data"]["result"]["nodes"])}
    assert all(marked[path] == ("mute" if "!" in path else None) for path in seen)


def test_human_outputs_mark_disabled(root):
    result, _ = run(root, "tree", "--within", "skills/coding/git", "--include-disabled", "--output", "table")
    assert "!legacy-deploy/ [unknown] [disabled]" in result.output
    assert "— Деплой legacy [disabled]" in result.output
    assert "release/ [unknown]\n" in result.output
    result, _ = run(root, "docs", "list", "--within", "skills", "--disabled-only", "--output", "markdown")
    assert "| [disabled] | mute |" in result.output


def test_docs_read_marks_disabled_and_leaves_enabled_unchanged(root):
    _, out = run(root, "docs", "read", "--id", "doc:skills-coding-git-legacy-deploy-SKILL.md")
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "mute")
    _, out = run(root, "docs", "read", "--id", "doc:skills-coding-git-release-SKILL.md")
    assert "disabled" not in out["data"]["result"]


def test_disabled_only_with_within_and_doc_type(root):
    _, out = run(root, "docs", "list", "--within", "notes", "--disabled-only")
    assert out["data"]["result"]["items"] == []
    doc_type = run(root, "docs", "list", "--disabled-only")[1]["data"]["result"]["items"][0]["doc_type"]
    _, out = run(root, "docs", "list", "--doc-type", doc_type, "--within", "skills/coding", "--disabled-only")
    assert paths(out["data"]["result"]["items"]) == [(MUTED, "mute")]
    _, out = run(root, "docs", "search", "--doc-type", doc_type, "--within", "notes", "--disabled-only")
    assert out["data"]["result"]["items"] == []


def test_both_flags_are_a_usage_error(root):
    result, _ = run(root, "docs", "list", "--include-disabled", "--disabled-only")
    assert result.exit_code == 2
    assert "mutually exclusive" in result.output


def test_disabled_mode_is_part_of_the_cursor(root):
    _, first = run(root, "docs", "list", "--within", "skills", "--include-disabled", "--limit", "1")
    cursor = first["data"]["meta"]["next_cursor"]
    _, again = run(root, "docs", "list", "--within", "skills", "--include-disabled", "--limit", "1", "--cursor", cursor)
    assert paths(again["data"]["result"]["items"]) == [(LIVE, None)]
    result, _ = run(root, "docs", "list", "--within", "skills", "--limit", "1", "--cursor", cursor)
    assert result.exit_code == 2
