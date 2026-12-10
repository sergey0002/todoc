"""bug-next-actions-drop-project-scope: next actions of a scoped call keep its project window (``--project`` & co.)."""
from __future__ import annotations

import json
from pathlib import Path

import click
from click.testing import CliRunner

from todoc.cli import _carry_scope, _scope_argv, cli
from todoc.config import init_dataset
from todoc.output.envelope import Envelope


def _envelope(*argvs) -> Envelope:
    return Envelope(True, {}, next_actions=[{"argv": argv, "purpose": "x"} for argv in argvs])


def _carried(flags: dict | None, *argvs) -> list:
    envelope = _envelope(*argvs)
    context = click.Context(cli)
    if flags is not None:
        context.meta["todoc.scope_flags"] = flags
    with context:
        _carry_scope(envelope)
    return [action["argv"] for action in envelope.next_actions]


def test_scope_argv_renders_every_flag() -> None:
    assert _scope_argv({}) == []
    assert _scope_argv({"scope_project": "a", "scope_projects": "a|b", "scope_all_projects": True,
                        "scope_no_core": True}) == ["--project", "a", "--projects", "a|b", "--all-projects",
                                                    "--no-core"]


def test_carry_scope_without_context_or_flags_changes_nothing() -> None:
    envelope = _envelope(["todoc", "docs", "read", "--id", "x"])
    _carry_scope(envelope)
    assert envelope.next_actions[0]["argv"] == ["todoc", "docs", "read", "--id", "x"]
    assert _carried(None, ["todoc", "docs", "read"]) == [["todoc", "docs", "read"]]
    assert _carried({"scope_project": None}, ["todoc", "docs", "read"]) == [["todoc", "docs", "read"]]


def test_carry_scope_appends_only_to_scoped_commands_without_flags() -> None:
    flags = {"scope_project": "billing"}
    argvs = [
        ["todoc", "--root", "/r", "docs", "read", "--id", "x"],      # scoped leaf → gets the flag
        ["todoc", "docs", "list", "--project", "auth"],               # explicit window is kept
        ["todoc", "docs", "list", "--fields-help"],                   # help reads no data
        ["todoc", "validate", "--root", "/r"],                        # command without scope flags
        ["todoc", "docs"],                                            # a group, not a command
        ["todoc", "docs", "read", "list"],                            # leaf reached, later tokens ignored
        ["python", "-m", "todoc"],                                    # not a todoc argv
        "todoc docs read",                                            # malformed argv
    ]
    assert _carried(flags, *argvs) == [
        ["todoc", "--root", "/r", "docs", "read", "--id", "x", "--project", "billing"],
        ["todoc", "docs", "list", "--project", "auth"],
        ["todoc", "docs", "list", "--fields-help"],
        ["todoc", "validate", "--root", "/r"],
        ["todoc", "docs"],
        ["todoc", "docs", "read", "list", "--project", "billing"],
        ["python", "-m", "todoc"],
        "todoc docs read",
    ]


def test_docs_read_budget_retry_keeps_the_project(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    for slug in ("core", "billing"):
        folder = root / "projects" / slug
        folder.mkdir(parents=True)
        (folder / ".config.json").write_text(json.dumps({"schema_version": 1, "title": slug}), encoding="utf-8")
    body = "\n".join(f"## Раздел {n}\n\nТекст раздела {n}." for n in range(5))
    (root / "projects" / "billing" / "plan.md").write_text(f'---\ntitle: "План"\n---\n\n# План\n\n{body}\n',
                                                           encoding="utf-8")
    first = CliRunner().invoke(cli, ["docs", "read", "--root", str(root), "--project", "billing",
                                     "--id", "doc:projects/billing/plan.md", "--budget", "40"])
    assert first.exit_code == 0, first.output
    argv = json.loads(first.output)["next_actions"][0]["argv"]
    assert argv[-2:] == ["--project", "billing"]
    retry = CliRunner().invoke(cli, argv[1:])
    assert retry.exit_code == 0, retry.output
    assert json.loads(retry.output)["data"]["result"]["headings"]


def test_docs_tree_depth_counts_from_the_project_folder(tmp_path: Path, monkeypatch) -> None:
    """bug-docs-tree-depth-counts-from-dataset-root: the default depth 3 reaches project documents two levels deep, like a flat dataset."""
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    for slug in ("core", "billing"):
        folder = root / "projects" / slug
        folder.mkdir(parents=True)
        (folder / ".config.json").write_text(json.dumps({"schema_version": 1, "title": slug}), encoding="utf-8")
    for rel in ("bugs/b.md", "plan/deep/x/y.md"):
        path = root / "projects" / "billing" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('---\ntitle: "T"\n---\n\n# T\n', encoding="utf-8")

    def paths(*extra: str) -> list[str]:
        out = CliRunner().invoke(cli, ["docs", "tree", "--root", str(root), "--project", "billing",
                                       "--view", "flat", "--fields", "id,path,kind", *extra])
        assert out.exit_code == 0, out.output
        return [item["path"] for item in json.loads(out.output)["data"]["result"]["items"]]

    assert "projects/billing/bugs/b.md" in paths()
    assert "projects/billing/plan/deep/x/y.md" not in paths()
    assert "projects/billing/plan/deep/x/y.md" in paths("--depth", "4")
    within = paths("--within", "projects/billing", "--depth", "1")
    assert "projects/billing/bugs" in within and "projects/billing/bugs/b.md" not in within
