from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner
import pytest

from todoc.application.filters import SCOPES, matches_scope, parse_pipe_filter, resolve_archive_scope
from todoc.application.search import search_documents
from todoc.cli import cli
from todoc.errors import TodocError


def test_archive_hidden_by_default_across_docs_search_list_tree_and_suggest(root: Path) -> None:
    (root / "notes").mkdir(exist_ok=True)
    (root / "notes" / ".config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Заметки", "aliases": "notes"}),
        encoding="utf-8",
    )
    (root / "notes" / "live.md").write_text(
        "---\ntitle: Live token\ndoc_type: note\ntags: [auth]\n---\n\n# Live\n\n## Суть\n\nRefresh token rotation.\n",
        encoding="utf-8",
    )
    (root / "state").mkdir(exist_ok=True)
    (root / "state" / ".config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Состояние", "aliases": "token|state"}),
        encoding="utf-8",
    )
    (root / "state" / "auth-state.md").write_text(
        "---\ntitle: Auth state\ndoc_type: state_doc\ntags: [state]\n---\n\n# Auth\n\nRefresh token rotation AS-IS.\n",
        encoding="utf-8",
    )
    (root / "archive" / "ideas").mkdir(parents=True)
    (root / "archive" / ".config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Архив", "aliases": "token|архив"}),
        encoding="utf-8",
    )
    (root / "archive" / "ideas" / "old-idea.md").write_text(
        "---\nid: doc:old-idea\ntitle: Old token idea\ndoc_type: note\ntags: [auth]\n---\n\n# Old\n\n## Суть\n\nRefresh token rotation old.\n",
        encoding="utf-8",
    )

    runner = CliRunner()
    # 1. По умолчанию (без опции архива) архив НЕ виден ни в search, ни в list, ни в tree, ни в suggest
    s_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation"]).output)
    assert {i["path"] for i in s_default["data"]["result"]["items"]} == {"notes/live.md", "state/auth-state.md"}

    l_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "list"]).output)
    assert "archive/ideas/old-idea.md" not in {i["path"] for i in l_default["data"]["result"]["items"]}

    t_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "tree", "--view", "flat", "--limit", "200"]).output)
    assert not any(i["path"].startswith("archive") for i in t_default["data"]["result"]["items"])

    sug_default = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "suggest", "--query", "token"]).output)
    assert "archive" not in {i["path"] for i in sug_default["data"]["result"]["items"]}

    # 2. --scope archive и --scope all across search, list, tree, suggest
    s_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--scope", "archive"]).output)
    assert [i["path"] for i in s_arch["data"]["result"]["items"]] == ["archive/ideas/old-idea.md"]

    s_all = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--scope", "all"]).output)
    assert len(s_all["data"]["result"]["items"]) == 3

    l_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "list", "--scope", "archive", "--fields", "id,path,dir_type,archived"]).output)
    assert l_arch["data"]["result"]["items"] == [{
        "id": "doc:old-idea",
        "path": "archive/ideas/old-idea.md",
        # `ideas` is a reserved folder kind (wave 2), like `plan`: the archived idea keeps dir_type idea.
        "dir_type": "idea",
        "archived": True,
    }]

    t_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "tree", "--view", "flat", "--scope", "archive"]).output)
    assert {i["path"] for i in t_arch["data"]["result"]["items"]} >= {"archive", "archive/ideas", "archive/ideas/old-idea.md"}

    sug_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "suggest", "--query", "token", "--scope", "archive"]).output)
    assert [i["path"] for i in sug_arch["data"]["result"]["items"]] == ["archive"]

    sug_sub = root / "archive" / "ideas"
    (sug_sub / ".config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Старые идеи", "aliases": "token"}),
        encoding="utf-8",
    )
    sug_dir = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "suggest", "--query", "token", "--dir-type", "state"]).output)
    assert [i["path"] for i in sug_dir["data"]["result"]["items"]] == ["state"]
    sug_within = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "suggest", "--query", "token", "--within", "state"]).output)
    assert [i["path"] for i in sug_within["data"]["result"]["items"]] == ["state"]
    sug_arch_all = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "suggest", "--query", "token", "--scope", "archive"]).output)
    assert {i["path"] for i in sug_arch_all["data"]["result"]["items"]} == {"archive", "archive/ideas"}

    # 3. OR-фильтр --dir-type "archive|state", --within "notes|state", --tag "auth|state", и прямое чтение docs read --id
    s_or = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--dir-type", "archive|state"]
    ).output)
    assert {i["path"] for i in s_or["data"]["result"]["items"]} == {"archive/ideas/old-idea.md", "state/auth-state.md"}

    s_within_or = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "search", "--within", "notes|state"]
    ).output)
    assert {i["path"] for i in s_within_or["data"]["result"]["items"]} == {"notes/live.md", "state/auth-state.md"}

    t_within_or = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "tree", "--within", "notes|state"]
    ).output)
    assert t_within_or["ok"] is True

    l_dir_only_arch = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "list", "--dir-type", "archive"]
    ).output)
    assert [i["path"] for i in l_dir_only_arch["data"]["result"]["items"]] == ["archive/ideas/old-idea.md"]

    l_within_or = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "list", "--within", "notes|state", "--tag", "auth|state"]
    ).output)
    assert {i["path"] for i in l_within_or["data"]["result"]["items"]} == {"notes/live.md", "state/auth-state.md"}

    t_dir = json.loads(runner.invoke(
        cli, ["--root", str(root), "docs", "tree", "--view", "flat", "--dir-type", "state"]
    ).output)
    assert {i["path"] for i in t_dir["data"]["result"]["items"]} == {"state", "state/auth-state.md"}

    read_arch = json.loads(runner.invoke(cli, ["--root", str(root), "docs", "read", "--id", "doc:old-idea"]).output)
    assert read_arch["ok"] is True

    # 4. Ошибки использования на неизвестный dir_type, пустой фильтр и конфликт scope
    bad_dir = runner.invoke(cli, ["--root", str(root), "docs", "search", "--query", "rotation", "--dir-type", "nonexistent"])
    assert bad_dir.exit_code == 2
    assert json.loads(bad_dir.output)["diagnostics"][0]["code"] == "usage.unknown_value"

    empty_pipe = runner.invoke(cli, ["--root", str(root), "docs", "list", "--dir-type", "state|"])
    assert empty_pipe.exit_code == 2
    assert json.loads(empty_pipe.output)["diagnostics"][0]["code"] == "usage.empty_filter"

    conflict = runner.invoke(cli, ["--root", str(root), "docs", "list", "--within", "archive"])
    assert conflict.exit_code == 2
    assert json.loads(conflict.output)["diagnostics"][0]["code"] == "usage.scope_conflict"

    conflict_explicit = runner.invoke(cli, ["--root", str(root), "docs", "list", "--scope", "active", "--dir-type", "archive"])
    assert conflict_explicit.exit_code == 2
    assert json.loads(conflict_explicit.output)["diagnostics"][0]["code"] == "usage.scope_conflict"


def test_filter_helpers_and_direct_search_documents_branches(root: Path) -> None:
    assert SCOPES == ("active", "archive", "all")
    assert parse_pipe_filter(["state|archive", "state"]) == ("archive", "state")
    with pytest.raises(TodocError) as e_empty:
        parse_pipe_filter(["a|"])
    assert e_empty.value.code == "usage.empty_filter"
    with pytest.raises(TodocError) as e_unk:
        parse_pipe_filter(["bad"], allowed={"state", "archive"})
    assert e_unk.value.code == "usage.unknown_value"
    with pytest.raises(TodocError) as e_scope:
        resolve_archive_scope("bogus", explicit_scope=True)
    assert e_scope.value.code == "usage.unknown_value"
    assert matches_scope(True, "all") is True
    assert matches_scope(True, "archive") is True
    assert matches_scope(False, "active") is True

    (root / "a.md").write_text("# A\n\ntoken\n", encoding="utf-8")
    (root / "b.md").write_text("# B\n\ntoken\n", encoding="utf-8")
    docs = [
        {"document_id": "doc:a", "path": "a.md", "format": "markdown", "status": "ok", "title": "A", "dir_type": "state", "archived": False},
        {"document_id": "doc:b", "path": "b.md", "format": "markdown", "status": "ok", "title": "B", "dir_type": "plan", "archived": True},
    ]
    hits_active, _, _ = search_documents(root, docs, "token")
    assert [h.id for h in hits_active] == ["doc:a"]
    hits_arch_dir, _, _ = search_documents(root, docs, "token", scope="all", dir_types=("archive",))
    assert [h.id for h in hits_arch_dir] == ["doc:b"]
