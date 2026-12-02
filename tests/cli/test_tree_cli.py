"""Plan typed-tree-implementation, task 2: the ``todoc tree`` command."""
import json

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset

RULES = [("r-platform", "**/platform", "project"), ("r-billing", "**/billing", "project"),
         ("r-empty", "**/empty", "project"), ("r-arch", "**/arch", "architecture"),
         ("r-research", "**/research", "research")]


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def md(title, doc_type=None, tags=()):
    lines = [f"title: {title}"]
    if doc_type:
        lines.append(f"doc_type: {doc_type}")
    if tags:
        lines.append(f"tags: {json.dumps(list(tags))}")
    return "---\n" + "\n".join(lines) + f"\n---\n\n# {title}\n"


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-tree")
    rules_path = root / ".todoc/rules/directory-rules.json"
    rules = json.loads(rules_path.read_text(encoding="utf-8"))
    rules["rules"].extend({"id": rule_id, "match": {"kind": "directory", "glob": glob},
                           "assign": {"dir_type": dir_type}, "priority": 120}
                          for rule_id, glob, dir_type in RULES)
    rules_path.write_text(json.dumps(rules), encoding="utf-8")
    write(root, "platform/.config.json", json.dumps({"schema_version": 1, "title": "Платформа"}))
    write(root, "platform/state.md", md("Состояние", "state_doc", ("core",)))
    write(root, "platform/arch/note.md", md("Заметка", "state_doc"))
    write(root, "platform/arch/deep/research/billing/state.md", md("Биллинг", "state_doc", ("billing", "core")))
    write(root, "platform/arch/deep/research/billing/n.md", md("Прочее", "note"))
    write(root, "platform/empty/.keep.md", md("Пусто", "note"))
    write(root, "platform/p.json", json.dumps({"schema_version": 1, "record_id": "product:p",
                                               "entity_type": "product", "title": "Продукт"}))
    write(root, "archive/platform/old.md", md("Старое", "state_doc"))
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)["data"]


def code(result):
    assert result.exit_code != 0, result.output
    return json.loads(result.stdout)["diagnostics"][0]["code"]


def paths(nodes):
    return [node["path"] for node in nodes]


def test_contracted_tree_with_skipped_dirs(root):
    data = body(run(root, "tree", "--within", "platform", "--dir-type", "project", "--doc-type", "state_doc"))
    assert data["meta"]["command"] == "tree"
    assert data["meta"]["scope"] == {"dataset_id": "dataset-tree", "within": "platform"}
    assert data["meta"]["complete"] is True and data["meta"]["truncated"] is False
    result = data["result"]
    assert result["mode"] == "subtree"
    assert result["filters"]["dir_type"] == ["project"] and result["filters"]["doc_type"] == ["state_doc"]
    assert "tree_outline" not in result
    [platform] = result["nodes"]
    assert platform["title"] == "Платформа" and platform["skipped_dirs"] == 0
    assert [item["path"] for item in platform["items"]] == ["platform/state.md"]
    assert platform["items"][0] == {"kind": "document", "id": "doc:platform/state.md",
                                    "document_id": "doc:platform/state.md", "path": "platform/state.md",
                                    "doc_type": "state_doc", "format": "markdown", "title": "Состояние"}
    [billing] = platform["children"]
    assert billing["path"] == "platform/arch/deep/research/billing" and billing["skipped_dirs"] == 3
    assert (result["total_folders"], result["total_items"]) == (2, 2)
    kept = body(run(root, "tree", "--within", "platform", "--dir-type", "project", "--doc-type", "state_doc",
                    "--keep-empty"))["result"]
    assert paths(kept["nodes"][0]["children"]) == ["platform/arch/deep/research/billing", "platform/empty"]


def test_records_and_union_of_doc_and_entity_types(root):
    result = body(run(root, "tree", "--within", "platform", "--dir-type", "project",
                      "--doc-type", "note", "--entity-type", "product"))["result"]
    [platform] = result["nodes"]
    assert platform["items"] == [{"kind": "record", "id": "product:p", "document_id": "doc:platform/p.json",
                                  "path": "platform/p.json", "doc_type": platform["items"][0]["doc_type"],
                                  "format": "json", "title": "Продукт", "entity_type": "product"}]
    assert [item["path"] for item in platform["children"][0]["items"]] == [
        "platform/arch/deep/research/billing/n.md"]
    only_json = body(run(root, "tree", "--format", "json"))["result"]
    assert only_json["total_items"] == 1


def test_tags_filter(root):
    result = body(run(root, "tree", "--tag-all", "billing|core"))["result"]
    assert result["total_items"] == 1
    any_tag = body(run(root, "tree", "--tag-in", "core"))["result"]
    assert any_tag["total_items"] == 2


def test_lineage_mode(root):
    data = body(run(root, "tree", "--lineage-for", "platform/arch/deep/research/billing", "--dir-type", "project"))
    assert data["meta"]["scope"]["lineage_for"] == "platform/arch/deep/research/billing"
    result = data["result"]
    assert result["mode"] == "lineage"
    assert paths(result["nodes"]) == ["platform", "platform/arch/deep/research/billing"]
    assert [node["skipped_dirs"] for node in result["nodes"]] == [0, 3]
    assert all(node["children"] == [] for node in result["nodes"])


def test_depth_and_limit(root):
    data = body(run(root, "tree", "--within", "platform", "--dir-type", "project", "--max-depth", "0"))
    [platform] = data["result"]["nodes"]
    assert platform["children"] == [] and platform["children_truncated"] == 2
    assert data["meta"]["max_depth"] == 0
    limited = body(run(root, "tree", "--within", "platform", "--limit", "2"))
    assert limited["meta"]["truncated"] is True and limited["meta"]["limit"] == 2
    assert limited["result"]["returned_folders"] + limited["result"]["returned_items"] == 2
    envelope = json.loads(run(root, "tree", "--within", "platform", "--limit", "2").stdout)
    assert envelope["next_actions"][0]["argv"][-2:] == ["tree", "--help"]


def test_archive_scope(root):
    active = body(run(root, "tree", "--doc-type", "state_doc"))["result"]
    assert "archive" not in json.dumps(active["nodes"])
    every = body(run(root, "tree", "--doc-type", "state_doc", "--scope", "all"))["result"]
    assert "archive/platform/old.md" in json.dumps(every["nodes"])
    assert code(run(root, "tree", "--within", "archive")) == "usage.scope_conflict"
    archived = body(run(root, "tree", "--within", "archive", "--scope", "archive"))["result"]
    assert archived["total_items"] == 1


@pytest.mark.parametrize("args, expected", [
    (("--within", "platform", "--lineage-for", "platform"), "usage.error"),
    (("--lineage-for", "platform", "--max-depth", "1"), "usage.error"),
    (("--lineage-for", "platform|archive"), "usage.error"),
    (("--within", "missing"), "usage.path_not_found"),
    (("--dir-type", "nope"), "usage.unknown_value"),
    (("--doc-type", "nope"), "usage.unknown_value"),
    (("--entity-type", "nope"), "usage.unknown_value"),
    (("--format", "pdf"), "usage.unknown_value"),
    (("--dir-type", "|"), "usage.empty_filter"),
])
def test_refusals(root, args, expected):
    assert code(run(root, "tree", *args)) == expected


def test_human_outputs_print_the_outline(root):
    for output in ("markdown", "table"):
        result = run(root, "tree", "--within", "platform", "--dir-type", "project", "--output", output)
        assert result.exit_code == 0, result.output
        assert "platform/ [project] — Платформа" in result.output
        assert "  arch/deep/research/billing/ [project] (skipped dirs: 3)" in result.output
        assert "nodes:" not in result.output and "total_items:" in result.output


def test_broken_folder_config_is_reported(root):
    write(root, "platform/arch/.config.json", "{broken")
    result = run(root, "tree", "--within", "platform")
    assert result.exit_code != 0
    envelope = json.loads(result.stdout)
    assert envelope["ok"] is False and envelope["data"]["result"]["nodes"]


@pytest.fixture
def projects_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("TODOC_PROJECT", raising=False)
    monkeypatch.delenv("TODOC_PROJECTS", raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-projects")
    for slug in ("core", "billing", "crm"):
        write(root, f"projects/{slug}/.config.json", json.dumps({"schema_version": 1, "title": slug.title()}))
        write(root, f"projects/{slug}/plan/{slug}-plan.md", md(f"План {slug}", "plan"))
    return root


def test_projects_window_and_project_relative_paths(projects_root):
    data = body(run(projects_root, "tree", "--within", "plan", "--project", "billing", "--no-core"))
    assert data["meta"]["scope"]["within_resolved"] == ["projects/billing/plan"]
    assert paths(data["result"]["nodes"]) == ["projects/billing/plan"]
    lineage = body(run(projects_root, "tree", "--lineage-for", "projects/billing/plan", "--project", "billing"))
    assert paths(lineage["result"]["nodes"]) == ["projects/billing/plan"]
    assert code(run(projects_root, "tree", "--lineage-for", "plan", "--projects", "billing|crm",
                    "--no-core")) == "usage.error"
    assert code(run(projects_root, "tree", "--within", "projects/crm", "--project", "billing",
                    "--no-core")) == "project.out_of_scope"
    whole = body(run(projects_root, "tree", "--project", "billing", "--no-core"))["result"]
    assert "crm" not in json.dumps(whole["nodes"])
