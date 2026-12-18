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


# Task 3: records and flows — toggle_field, records list|query|read, flows tree|step.

def flow(slug, **extra):
    return {"schema_version": 1, "record_id": f"agent_flow:{slug}", "entity_type": "agent_flow",
            "title": f"Флоу {slug}", "description": f"Описание {slug}.",
            "tree": {"nodes": [{"id": "s", "type": "action", "prompt": "Шаг"},
                               {"id": "e", "type": "terminal", "prompt": "Конец"}],
                     "edges": [{"from": "s", "to": "e"}]}, **extra}


@pytest.fixture
def flows_root(root):
    for rel, value in (("records/agent_flows/on.json", flow("on")),
                       ("records/agent_flows/off.json", flow("off", enabled=False)),
                       ("records/!old/muted.json", flow("muted"))):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    (root / "query.json").write_text(json.dumps({"entity_type": "agent_flow"}), encoding="utf-8")
    return root


def ids(items):
    return sorted((item.get("record_id") or item["id"], item.get("disabled_by")) for item in items)


FLOW_MODES = [
    ([], "hide", [("agent_flow:on", None)], 2),
    (["--include-disabled"], "include",
     [("agent_flow:muted", "mute"), ("agent_flow:off", "field"), ("agent_flow:on", None)], 0),
    (["--disabled-only"], "only", [("agent_flow:muted", "mute"), ("agent_flow:off", "field")], 0),
]


@pytest.mark.parametrize(("flags", "mode", "expected", "hidden"), FLOW_MODES)
def test_records_list_query_and_flows_tree_modes(flows_root, flags, mode, expected, hidden):
    for args in (("records", "list", "--entity-type", "agent_flow"),
                 ("records", "query", "--query-file", str(flows_root / "query.json")),
                 ("flows", "tree")):
        result, out = run(flows_root, *args, *flags)
        assert result.exit_code == 0, (args, result.output)
        meta = out["data"]["meta"]
        assert (meta["disabled_mode"], meta["hidden_disabled"]) == (mode, hidden), args
        assert ids(out["data"]["result"]["items"]) == expected, args


def test_records_read_marks_and_flows_step_refuses(flows_root):
    _, out = run(flows_root, "records", "read", "--id", "agent_flow:off")
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "field")
    _, out = run(flows_root, "records", "read", "--id", "agent_flow:on")
    assert "disabled" not in out["data"]["result"]
    for slug, reason in (("off", "field"), ("muted", "mute")):
        result, _ = run(flows_root, "flows", "step", "--id", f"agent_flow:{slug}")
        assert result.exit_code != 0
        assert result.exception.code == "flows.disabled" and reason in result.exception.message
    result, out = run(flows_root, "flows", "step", "--id", "agent_flow:on")
    assert out["data"]["result"]["node"]["id"] == "s"


def test_offered_flows_skip_muted_flows(flows_root):
    idea = flows_root / ".todoc/doc_types/note/type.json"
    descriptor = json.loads(idea.read_text(encoding="utf-8"))
    descriptor["flows"] = ["agent_flow:on", "agent_flow:off", "agent_flow:muted"]
    idea.write_text(json.dumps(descriptor), encoding="utf-8")
    (flows_root / "notes/n.md").write_text("---\nid: doc:n\ntitle: N\ndoc_type: note\nlang: ru\ncreated: 2026-12-03\n"
                                           "updated: 2026-12-03\n---\n\n# N\n", encoding="utf-8")
    _, out = run(flows_root, "docs", "read", "--id", "doc:n")
    offered = [item for item in out["guidance"]["items"] if item.get("code") == "flows.available"]
    assert [flow["id"] for flow in offered[0]["flows"]] == ["agent_flow:on"]


# Task 4: folder passports, skill-manager profiles, skills tree/read.

def write_skill(root, rel, name, description="Описание скила."):
    path = root / rel / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n\n# {name}\n", encoding="utf-8")


def test_folder_enabled_false_hides_docs_skills_and_read_marks(root):
    write_skill(root, "skills/coding/git/release", "release")
    write_skill(root, "skills/coding/git/!legacy-deploy", "legacy-deploy")
    (root / "skills/coding/git/.config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Git", "enabled": False}), encoding="utf-8")
    result, out = run(root, "docs", "list", "--within", "skills")
    assert result.exit_code == 0
    assert out["data"]["result"]["items"] == []
    assert (out["data"]["meta"]["disabled_mode"], out["data"]["meta"]["hidden_disabled"]) == ("hide", 2)
    _, out = run(root, "docs", "list", "--within", "skills", "--include-disabled")
    assert {item["path"]: item["disabled_by"] for item in out["data"]["result"]["items"]} == {
        MUTED: "mute", LIVE: "folder"}
    _, out = run(root, "skills", "tree", "--view", "flat")
    assert out["data"]["result"]["items"] == []
    assert (out["data"]["meta"]["disabled_mode"], out["data"]["meta"]["hidden_disabled"]) == ("hide", 2)
    _, out = run(root, "skills", "tree", "--view", "flat", "--include-disabled")
    assert {item["path"]: item["disabled_by"] for item in out["data"]["result"]["items"]} == {
        "coding/git/!legacy-deploy": "mute", "coding/git/release": "folder"}
    _, out = run(root, "skills", "read", "--path", "coding/git/release")
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "folder")


def test_profile_disabled_skill_is_hidden_everywhere(root):
    write_skill(root, "skills/coding/git/release", "release")
    write_skill(root, "skills/coding/git/!legacy-deploy", "legacy-deploy")
    profile = root / "skills/.skill-manager/profile.json"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(json.dumps({"schema_version": 1, "disabled": [
        {"kind": "skill", "name": "release"}]}), encoding="utf-8")
    _, out = run(root, "docs", "list", "--within", "skills")
    assert out["data"]["result"]["items"] == []
    assert out["data"]["meta"]["hidden_disabled"] == 2
    _, out = run(root, "docs", "list", "--within", "skills", "--disabled-only")
    assert {item["path"]: item["disabled_by"] for item in out["data"]["result"]["items"]} == {
        MUTED: "mute", LIVE: "profile"}
    live_doc_id = next(item["id"] for item in out["data"]["result"]["items"] if item["path"] == LIVE)
    _, out = run(root, "skills", "tree", "--view", "flat", "--disabled-only")
    assert [(item["path"], item["disabled_by"]) for item in out["data"]["result"]["items"]] == [
        ("coding/git/!legacy-deploy", "mute"), ("coding/git/release", "profile")]
    _, out = run(root, "skills", "read", "--path", "coding/git/release")
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "profile")
    _, out = run(root, "docs", "read", "--id", live_doc_id)
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "profile")


def test_profile_narrowed_entries_do_not_hide_and_broken_profile_warns(root):
    write_skill(root, "skills/coding/git/release", "release")
    profile = root / "skills/.skill-manager/profile.json"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(json.dumps({"schema_version": 1, "disabled": [
        {"kind": "skill", "name": "release", "role": "dev"},
        {"kind": "skill", "name": "release", "target": "kilo"}]}), encoding="utf-8")
    _, out = run(root, "skills", "tree", "--view", "flat")
    assert [item["path"] for item in out["data"]["result"]["items"]] == ["coding/git/release"]
    profile.write_text("{not json", encoding="utf-8")
    result, out = run(root, "docs", "list", "--within", "skills")
    assert result.exit_code == 0
    assert out["data"]["result"]["items"][0]["path"] == LIVE
    warning = next(d for d in out["diagnostics"] if d["code"] == "skills.profile_invalid")
    assert warning["severity"] == "warning" and warning["path"] == "skills/.skill-manager/profile.json"
    result, out = run(root, "skills", "tree", "--view", "flat")
    assert result.exit_code == 0
    assert [item["path"] for item in out["data"]["result"]["items"]] == ["coding/git/release"]
    assert any(d["code"] == "skills.profile_invalid" for d in out["diagnostics"])


def test_skills_tree_flags_all_alias_modes_and_cursor(root):
    write_skill(root, "skills/coding/git/release", "release")
    write_skill(root, "skills/coding/git/!legacy-deploy", "legacy-deploy")
    _, default = run(root, "skills", "tree", "--view", "flat")
    assert (default["data"]["meta"]["disabled_mode"], default["data"]["meta"]["hidden_disabled"]) == ("hide", 1)
    assert [item["path"] for item in default["data"]["result"]["items"]] == ["coding/git/release"]
    _, include = run(root, "skills", "tree", "--view", "flat", "--include-disabled")
    _, all_alias = run(root, "skills", "tree", "--view", "flat", "--all")
    assert include["data"]["result"]["items"] == all_alias["data"]["result"]["items"]
    assert include["data"]["meta"]["disabled_mode"] == "include"
    _, only = run(root, "skills", "tree", "--view", "flat", "--disabled-only")
    assert only["data"]["meta"]["disabled_mode"] == "only"
    assert [(item["path"], item["disabled_by"]) for item in only["data"]["result"]["items"]] == [
        ("coding/git/!legacy-deploy", "mute")]
    result, _ = run(root, "skills", "tree", "--all", "--disabled-only")
    assert result.exit_code == 2 and "mutually exclusive" in result.output
    _, first = run(root, "skills", "tree", "--view", "flat", "--include-disabled", "--limit", "1")
    cursor = first["data"]["meta"]["next_cursor"]
    result, _ = run(root, "skills", "tree", "--view", "flat", "--cursor", cursor)
    assert result.exit_code != 0 and result.exception.code == "cursor.invalid"


def test_profile_is_read_per_project_vault(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-disabled-projects")
    for slug in ("core", "app"):
        folder = root / "projects" / slug
        folder.mkdir(parents=True)
        (folder / ".config.json").write_text(
            json.dumps({"schema_version": 1, "title": slug.title()}), encoding="utf-8")
    (root / "projects/empty").mkdir()  # a project without a skills vault
    write_skill(root, "projects/core/harness/skills/core-only", "core-only")
    write_skill(root, "projects/app/harness/skills/app-only", "app-only")
    profile = root / "projects/core/harness/skills/.skill-manager/profile.json"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(json.dumps({"schema_version": 1, "disabled": [
        {"kind": "skill", "name": "core-only"}]}), encoding="utf-8")
    _, out = run(root, "skills", "tree", "--project", "app", "--view", "flat")
    assert [item["name"] for item in out["data"]["result"]["items"]] == ["app-only"]
    _, out = run(root, "skills", "tree", "--project", "app", "--view", "flat", "--include-disabled")
    rows = {item["name"]: item.get("disabled_by") for item in out["data"]["result"]["items"]}
    assert rows == {"app-only": None, "core-only": "profile"}
    _, out = run(root, "skills", "read", "--project", "app", "--path", "core-only")
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "profile")


def test_folder_enabled_false_hides_records_and_flows(flows_root):
    for rel, value in (("records/off/folder.json", flow("folder")),):
        path = flows_root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    (flows_root / "records/off/.config.json").write_text(
        json.dumps({"schema_version": 1, "title": "Off", "enabled": False}), encoding="utf-8")
    _, out = run(flows_root, "records", "list", "--entity-type", "agent_flow")
    assert [item["record_id"] for item in out["data"]["result"]["items"]] == ["agent_flow:on"]
    assert out["data"]["meta"]["hidden_disabled"] == 3
    _, out = run(flows_root, "records", "list", "--entity-type", "agent_flow", "--include-disabled")
    assert {item["record_id"]: item.get("disabled_by") for item in out["data"]["result"]["items"]} == {
        "agent_flow:on": None, "agent_flow:off": "field", "agent_flow:muted": "mute", "agent_flow:folder": "folder"}
    _, out = run(flows_root, "records", "read", "--id", "agent_flow:folder")
    assert (out["data"]["result"]["disabled"], out["data"]["result"]["disabled_by"]) == (True, "folder")
    result, _ = run(flows_root, "flows", "step", "--id", "agent_flow:folder")
    assert result.exit_code != 0 and result.exception.code == "flows.disabled" and "folder" in result.exception.message
    _, out = run(flows_root, "flows", "tree", "--disabled-only")
    assert "agent_flow:folder" in {item["id"] for item in out["data"]["result"]["items"]}


# Task 5: disabled vertices stay in the relations graph, marked but not hidden.

def _linked_flows_root(flows_root):
    on = flows_root / "records/agent_flows/on.json"
    value = json.loads(on.read_text(encoding="utf-8"))
    value["relations"] = [
        {"type_id": "supports", "target": {"kind": "record", "id": "agent_flow:off"}},
        {"type_id": "supports", "target": {"kind": "record", "id": "agent_flow:muted"}},
    ]
    on.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return flows_root


def test_relations_search_marks_disabled_nodes_inline(flows_root):
    root = _linked_flows_root(flows_root)
    result, out = run(root, "relations", "search", "--from", "agent_flow:on", "--detail", "minimal")
    assert result.exit_code == 0
    nodes = {node["id"]: node for node in out["data"]["result"]["nodes"]}
    assert nodes["agent_flow:on"] == {"id": "agent_flow:on", "path": "records/agent_flows/on.json"}
    assert (nodes["agent_flow:off"]["disabled"], nodes["agent_flow:off"]["disabled_by"]) == (True, "field")
    assert (nodes["agent_flow:muted"]["disabled"], nodes["agent_flow:muted"]["disabled_by"]) == (True, "mute")
    edges = {(edge["type_id"], edge["from"], edge["to"]) for edge in out["data"]["result"]["edges"]}
    assert {("supports", "agent_flow:on", "agent_flow:off"),
            ("supports", "agent_flow:on", "agent_flow:muted")} <= edges


def test_relations_graph_and_tree_add_disabled_nodes_only_when_needed(flows_root):
    root = _linked_flows_root(flows_root)
    result, graph = run(root, "relations", "graph", "--from", "agent_flow:on")
    assert result.exit_code == 0
    assert graph["data"]["result"]["nodes"] == ["agent_flow:on", "agent_flow:muted", "agent_flow:off"]
    marks = {item["id"]: item for item in graph["data"]["result"]["disabled_nodes"]}
    assert marks["agent_flow:off"] == {"id": "agent_flow:off", "path": "records/agent_flows/off.json",
                                       "disabled": True, "disabled_by": "field"}
    assert marks["agent_flow:muted"]["disabled_by"] == "mute" and "agent_flow:on" not in marks
    edges = {(edge["type_id"], edge["from"], edge["to"]) for edge in graph["data"]["result"]["edges"]}
    assert ("supports", "agent_flow:on", "agent_flow:off") in edges
    tree = run(root, "relations", "tree", "--from", "agent_flow:on")[1]
    tree_marks = {item["id"]: item["disabled_by"] for item in tree["data"]["result"]["disabled_nodes"]}
    assert tree_marks == {"agent_flow:off": "field", "agent_flow:muted": "mute"}
    result, zero = run(root, "relations", "graph", "--from", "agent_flow:on", "--depth", "0")
    assert result.exit_code == 0 and "disabled_nodes" not in zero["data"]["result"]
    result, zero_tree = run(root, "relations", "tree", "--from", "agent_flow:on", "--depth", "0")
    assert result.exit_code == 0 and "disabled_nodes" not in zero_tree["data"]["result"]
