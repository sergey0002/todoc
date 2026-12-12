"""Plan agent-flows, task 2: ``todoc flows types install|tree|step|clone`` and ``docs flow`` for agent flows."""
import json
import shutil

import pytest
from click.testing import CliRunner

from todoc.application.queues import QueueFailure
from todoc.cli import cli
from todoc.config import init_dataset


def write(root, rel, value):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def node(node_id, kind="action", **props):
    return {"id": node_id, "type": kind, "prompt": f"Шаг {node_id}", **({"props": props} if props else {})}


def flow(record_id, nodes, edges, **extra):
    return {"schema_version": 1, "record_id": record_id, "entity_type": "agent_flow", "title": f"Флоу {record_id}",
            "description": f"Описание {record_id} для оглавления.", "tree": {"nodes": nodes, "edges": edges},
            **extra}


PARENT = flow("agent_flow:parent", [
    node("start", skill="process/known"),
    node("q", "question", mode="ask-user", default_branch="sub"),
    node("sub", "subflow", flow_id="agent_flow:child"),
    node("ghost", "subflow", flow_id="agent_flow:absent"),
    node("end", "terminal", check="todoc validate --all"),
], [
    {"from": "start", "to": "q"},
    {"from": "q", "when": "закончить", "to": "end", "priority": 1, "hint": "всё готово"},
    {"from": "q", "to": "sub", "priority": 2},
    {"from": "q", "when": "призрак", "to": "ghost", "priority": 3},
    {"from": "sub", "when": "дальше", "to": "end", "priority": 1},
    {"from": "ghost", "to": "end"},
], tags=["ideas", "triz"])

CHILD = flow("agent_flow:child", [node("c1"), node("done", "terminal")], [{"from": "c1", "to": "done"}])


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-flows")
    write(root, "harness/parent.json", PARENT)
    write(root, "harness/child.json", CHILD)
    write(root, "other/off.json", flow("agent_flow:off", [node("x", "terminal")], [], enabled=False))
    write(root, "records/flows/biz.json", {"schema_version": 1, "record_id": "flow:biz", "entity_type": "flow",
                                           "title": "Бизнес", "actor": "Покупатель", "states": ["a", "b"],
                                           "outcomes": ["ok"], "relations": [], "origin": {"task": None},
                                           "tree": {"nodes": [node("s", "terminal")], "edges": []}})
    type_json = root / ".todoc/doc_types/note/type.json"
    descriptor = json.loads(type_json.read_text(encoding="utf-8"))
    type_json.write_text(json.dumps({**descriptor, "flows": ["agent_flow:parent"]}), encoding="utf-8")
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


def code(result):
    """Refusal code: an envelope on stdout, or the raised error (CliRunner does not run ``main``)."""
    assert result.exit_code != 0, result.output
    if result.stdout:
        return json.loads(result.stdout)["diagnostics"][0]["code"]
    return result.exception.code


def test_types_install_preview_apply_and_refusals(root, monkeypatch):
    shutil.rmtree(root / ".todoc/entity_types/agent_flow")
    preview = body(run(root, "flows", "types", "install"))
    plan_hash = preview["data"]["result"]["plan_hash"]
    assert len(preview["data"]["result"]["files"]) == 7 and preview["next_actions"]
    assert code(run(root, "flows", "types", "install", "--apply")) == "usage.error"
    assert code(run(root, "flows", "types", "install", "--if-hash", "stale")) == "flows.plan_stale"
    applied = body(run(root, "flows", "types", "install", "--apply", "--if-hash", plan_hash))["data"]["result"]
    assert applied["applied"] and applied["committed"] and "index" not in applied
    again = body(run(root, "flows", "types", "install"))
    assert again["data"]["result"]["already_installed"] and again["next_actions"] == []
    (root / ".todoc/entity_types/agent_flow/prompts/read.md").write_text("changed", encoding="utf-8")
    assert code(run(root, "flows", "types", "install")) == "flows.bundle_conflict"

    def fail(ctx, **kwargs):
        raise QueueFailure("flows.install_failed", {"applied": False, "committed": False}, "boom")

    monkeypatch.setattr("todoc.cli.apply_queue_type_install", fail)
    assert code(run(root, "flows", "types", "install", "--apply", "--if-hash", "x")) == "flows.install_failed"


def test_tree_filters(root):
    rows = body(run(root, "flows", "tree"))["data"]["result"]["items"]
    assert [row["id"] for row in rows] == ["agent_flow:child", "agent_flow:parent"]
    parent = rows[1]
    assert parent["for_types"] == ["note"] and parent["nodes"] == 5 and parent["enabled"] is True
    every = body(run(root, "flows", "tree", "--include-disabled"))["data"]["result"]["items"]
    assert [row["id"] for row in every][-1] == "agent_flow:off"
    assert [r["id"] for r in body(run(root, "flows", "tree", "--for-type", "note"))["data"]["result"]["items"]] == [
        "agent_flow:parent"]
    assert [r["id"] for r in body(run(root, "flows", "tree", "--query", "TRIZ описание"))["data"]["result"]["items"]] \
        == ["agent_flow:parent"]
    assert body(run(root, "flows", "tree", "--within", "other"))["data"]["result"]["items"] == []
    page = body(run(root, "flows", "tree", "--limit", "1", "--fields", "title"))["data"]
    assert page["meta"]["next_cursor"] and set(page["result"]["items"][0]) == {"id", "path", "title"}


def test_step_quiz_subflow_stack_and_return(root):
    first = body(run(root, "flows", "step", "--id", "agent_flow:parent", "--save-cursor"))
    result = first["data"]["result"]
    assert result["node"]["skill"] == "process/known" and result["quiz"] is None
    assert result["cursor"] == "agent_flow:parent@start"
    assert [a["argv"][-3:] for a in first["next_actions"]] == [["--at", "q", "--save-cursor"],
                                                               ["read", "--path", "process/known"]]
    quiz = body(run(root, "flows", "step", "--id", "agent_flow:parent", "--at", "q"))["data"]["result"]["quiz"]
    assert [o["to"] for o in quiz["options"]] == ["sub", "end", "ghost"] and quiz["options"][0]["recommended"]
    assert quiz["options"][0]["label"] == "Шаг sub" and quiz["options"][1]["label"] == "закончить"
    assert quiz["allow_custom"] is True
    sub = body(run(root, "flows", "step", "--at", "sub", "--save-cursor"))
    assert sub["data"]["result"]["subflow"] == {"id": "agent_flow:child", "start": "c1"}
    assert sub["next_actions"][0]["argv"][-5:] == ["--id", "agent_flow:child", "--at", "c1", "--save-cursor"]
    inner = body(run(root, "flows", "step", "--id", "agent_flow:child", "--save-cursor"))["data"]["result"]
    assert inner["cursor"] == "agent_flow:parent@sub > agent_flow:child@c1"
    done = body(run(root, "flows", "step", "--id", "agent_flow:child", "--at", "done", "--save-cursor"))
    result = done["data"]["result"]
    assert result["terminal"] and result["return_to"]["id"] == "agent_flow:parent"
    assert result["return_to"]["options"][0]["to"] == "end"
    assert result["cursor"] == "agent_flow:parent@sub"
    assert done["next_actions"][0]["argv"][-5:] == ["--id", "agent_flow:parent", "--at", "end", "--save-cursor"]
    resumed = body(run(root, "flows", "step"))["data"]["result"]
    assert resumed["node"]["id"] == "sub" and resumed["cursor"] is None
    ghost = body(run(root, "flows", "step", "--id", "agent_flow:parent", "--at", "ghost"))
    assert ghost["data"]["result"]["subflow"] == {"id": "agent_flow:absent", "start": None}
    assert [a["purpose"] for a in ghost["next_actions"]] == ["Рекомендуемый следующий шаг"]
    end = body(run(root, "flows", "step", "--id", "agent_flow:parent", "--at", "end"))["data"]["result"]
    assert end["terminal"] and end["return_to"] is None and end["node"]["check"] == "todoc validate --all"


def test_step_refusals(root):
    assert code(run(root, "flows", "step")) == "flows.no_cursor"
    assert code(run(root, "flows", "step", "--id", "agent_flow:nope")) == "flows.not_found"
    assert code(run(root, "flows", "step", "--id", "agent_flow:off")) == "flows.disabled"
    assert code(run(root, "flows", "step", "--id", "agent_flow:child", "--at", "zz")) == "flows.node_not_found"


def test_clone_preview_apply_and_refusals(root):
    assert code(run(root, "flows", "clone", "--from", "flow:biz", "--to", "flow:x")) == "usage.error"
    assert code(run(root, "flows", "clone", "--from", "flow:biz", "--to", "agent_flow:x", "--path", "a.md")) \
        == "usage.error"
    assert code(run(root, "flows", "clone", "--from", "flow:biz", "--to", "agent_flow:x", "--apply")) == "usage.error"
    assert code(run(root, "flows", "clone", "--from", "flow:none", "--to", "agent_flow:x")) == "flows.not_found"
    write(root, "records/flows/bare.json", {"schema_version": 1, "record_id": "flow:bare", "entity_type": "flow",
                                            "title": "Без дерева", "actor": "Покупатель", "states": ["a", "b"],
                                            "outcomes": ["ok"]})
    assert code(run(root, "flows", "clone", "--from", "flow:bare", "--to", "agent_flow:x")) == "flows.source_no_tree"
    preview = body(run(root, "flows", "clone", "--from", "flow:biz", "--to", "agent_flow:biz-triage",
                       "--path", "anywhere/triage.json"))
    plan_hash = preview["data"]["result"]["plan_hash"]
    assert preview["data"]["result"]["plan"]["target_path"] == "anywhere/triage.json"
    assert "--apply" in preview["next_actions"][0]["argv"]
    assert code(run(root, "flows", "clone", "--from", "flow:biz", "--to", "agent_flow:biz-triage",
                    "--path", "anywhere/triage.json", "--apply", "--if-hash", "stale")) == "write.hash_mismatch"
    created = body(run(root, "flows", "clone", "--from", "flow:biz", "--to", "agent_flow:biz-triage",
                       "--path", "anywhere/triage.json", "--apply", "--if-hash", plan_hash))
    assert created["data"]["result"]["record_id"] == "agent_flow:biz-triage"
    clone = json.loads((root / "anywhere/triage.json").read_text(encoding="utf-8"))
    assert clone["actor"] == "agent" and clone["enabled"] is True and "relations" not in clone and "origin" not in clone
    assert clone["description"] == "Клон flow:biz: Бизнес" and clone["states"] == ["a", "b"]
    copy = body(run(root, "flows", "clone", "--from", "agent_flow:child", "--to", "agent_flow:child-copy"))
    assert copy["data"]["result"]["plan"]["target_path"] == "records/agent_flows/child-copy.json"
    assert code(run(root, "flows", "clone", "--from", "flow:biz", "--to", "agent_flow:child")) == "record.duplicate_id"


def test_docs_flow_render_and_walk_accept_agent_flows(root):
    view = body(run(root, "docs", "flow", "render", "--id", "agent_flow:parent"))["data"]["result"]
    assert 'sub[["Шаг sub"]]' in view["markdown"] and "## Шаги" in view["markdown"]
    walk = body(run(root, "docs", "flow", "walk", "--id", "agent_flow:child"))["data"]["result"]
    assert [step["node_id"] for step in walk["steps"]] == ["c1", "done"]


@pytest.fixture
def projects_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    for name in ("TODOC_PROJECT", "TODOC_PROJECTS"):
        monkeypatch.delenv(name, raising=False)
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-flow-projects")
    for slug in ("core", "billing", "crm"):
        write(root, f"projects/{slug}/.config.json", json.dumps({"schema_version": 1, "title": slug.title()}))
    write(root, "projects/billing/flows/a.json", flow("agent_flow:billing-a", [node("x", "terminal")], []))
    write(root, "projects/crm/flows/b.json", flow("agent_flow:crm-b", [node("x", "terminal")], []))
    return root


def test_projects_window(projects_root):
    scope = ("--project", "billing", "--no-core")
    rows = body(run(projects_root, "flows", "tree", *scope))["data"]["result"]["items"]
    assert [row["id"] for row in rows] == ["agent_flow:billing-a"]
    assert body(run(projects_root, "flows", "tree", "--within", "flows", *scope))["data"]["result"]["items"] == rows
    assert code(run(projects_root, "flows", "step", "--id", "agent_flow:crm-b", *scope)) == "project.out_of_scope"
    preview = body(run(projects_root, "flows", "clone", "--from", "agent_flow:billing-a", "--to", "agent_flow:c",
                       "--path", "flows/c.json", *scope))["data"]["result"]
    assert preview["plan"]["target_path"] == "projects/billing/flows/c.json"


def offered(envelope):
    items = [item for item in (envelope.get("guidance") or {}).get("items", []) if item["code"] == "flows.available"]
    return [row["id"] for row in items[0]["flows"]] if items else []


def test_reads_offer_the_type_flows(root):
    type_json = root / ".todoc/doc_types/note/type.json"
    descriptor = json.loads(type_json.read_text(encoding="utf-8"))
    descriptor["flows"] = ["agent_flow:parent", "agent_flow:off", "agent_flow:parent"]
    type_json.write_text(json.dumps(descriptor), encoding="utf-8")
    entity_json = root / ".todoc/entity_types/agent_flow/type.json"
    entity = json.loads(entity_json.read_text(encoding="utf-8"))
    entity_json.write_text(json.dumps({**entity, "flows": ["agent_flow:child"]}), encoding="utf-8")
    write(root, "notes/n.md", "---\ntitle: Заметка\ndoc_type: note\n---\n\n# Заметка\n")
    read = body(run(root, "docs", "read", "--id", "doc:notes/n.md"))
    assert offered(read) == ["agent_flow:parent"]
    assert read["next_actions"][-1]["argv"][-3:] == ["step", "--id", "agent_flow:parent"]
    budget = body(run(root, "docs", "read", "--id", "doc:notes/n.md", "--budget", "5"))
    assert [item["code"] for item in budget["guidance"]["items"]] == ["docs.read.metadata_budget", "flows.available"]
    assert offered(body(run(root, "records", "read", "--id", "agent_flow:parent"))) == ["agent_flow:child"]
    assert offered(body(run(root, "records", "read", "--id", "flow:biz"))) == []
    assert offered(body(run(root, "types", "prompt", "note", "--op", "read"))) == ["agent_flow:parent"]
    assert offered(body(run(root, "types", "prompt", "note", "--op", "create"))) == []
    assert offered(body(run(root, "types", "prompt", "adr", "--op", "read"))) == []
    descriptor["flows"] = ["agent_flow:off"]
    type_json.write_text(json.dumps(descriptor), encoding="utf-8")
    assert offered(body(run(root, "types", "prompt", "note", "--op", "read"))) == []


def _render_write(root, flow_id, rel):
    preview = body(run(root, "docs", "flow", "render", "--id", flow_id, "--write", rel))["data"]["result"]
    body(run(root, "docs", "flow", "render", "--id", flow_id, "--write", rel, "--apply", "--if-hash",
             preview["plan_hash"]))
    return (root / rel).read_text(encoding="utf-8")


def test_render_write_gives_agent_views_their_own_type(root):
    untyped = _render_write(root, "agent_flow:child", "views/child.md")
    assert "id: doc:views/child.md\n" in untyped and 'title: "Флоу agent_flow:child"' in untyped
    assert "doc_type:" not in untyped and "lang: ru" in untyped
    write(root, ".todoc/doc_types/agentflow_doc/type.json",
          {"schema_version": 1, "type_id": "agentflow_doc", "version": "0.1", "kind": "doc_type",
           "description": "Витрина агентного флоу.", "format": "markdown", "generated": True})
    typed = _render_write(root, "agent_flow:parent", "views/parent.md")
    assert "doc_type: agentflow_doc\n" in typed and "## Шаги" in typed
    business = _render_write(root, "flow:biz", "views/biz.md")
    assert "doc_type:" not in business
    path = root / "views/parent.md"
    created = typed.split("created: ")[1][:10]
    path.write_text(typed.replace(f"created: {created}", "created: 2020-01-02", 1), encoding="utf-8")
    write(root, "harness/parent.json", {**PARENT, "title": "Флоу-родитель"})
    body(run(root, "index", "rebuild", "--apply"))
    again = _render_write(root, "agent_flow:parent", "views/parent.md")
    assert "created: 2020-01-02\n" in again and 'title: "Флоу-родитель"' in again
    path.write_text(again + "\nручная правка\n", encoding="utf-8")
    refused = run(root, "sync", "--apply", "views/parent.md")
    assert "docs.derived_edited_directly" in (refused.stdout or str(refused.exception))


DEMO = __import__("pathlib").Path(__file__).resolve().parents[2] / "demo"


@pytest.fixture
def lifecycle_root(tmp_path, monkeypatch):
    """The demo agent flows on a fresh dataset (plan dev-lifecycle-flow, task 3)."""
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root, dataset_id="dataset-lifecycle")
    shutil.copytree(DEMO / "projects" / "todoc" / "records" / "agent_flows", root / "records" / "agent_flows")
    return root


def _at(root, flow_id, node_id):
    return body(run(root, "flows", "step", "--id", flow_id, "--at", node_id, "--save-cursor"))["data"]["result"]


def test_dev_lifecycle_walks_through_subflows_and_returns(lifecycle_root):
    root, dev = lifecycle_root, "agent_flow:dev-lifecycle"
    first = body(run(root, "flows", "step", "--id", dev, "--save-cursor"))["data"]["result"]
    assert first["node"]["id"] == "q-scale" and first["quiz"]["options"][0]["recommended"]
    assert [o["to"] for o in first["quiz"]["options"]] == ["idea", "micro"]
    audit = _at(root, dev, "audit")
    assert audit["subflow"] == {"id": "agent_flow:plan-audit", "start": "start"}
    _at(root, "agent_flow:plan-audit", "start")
    fresh = _at(root, "agent_flow:plan-audit", "fresh")
    assert fresh["terminal"] and fresh["return_to"]["id"] == dev
    assert [o["to"] for o in fresh["return_to"]["options"]] == ["make-tasks", "draft-plan"]
    assert fresh["cursor"] == f"{dev}@audit"
    exec_ = _at(root, dev, "exec")
    assert exec_["subflow"] == {"id": "agent_flow:task-exec", "start": "entry-audit"}
    _at(root, "agent_flow:task-exec", "entry-audit")
    verified = _at(root, "agent_flow:task-exec", "verified")
    assert verified["node"]["check"] == "todoc validate --root KB --all"
    assert [o["to"] for o in verified["return_to"]["options"]] == ["q-open", "audit"]
    close = body(run(root, "flows", "step", "--id", dev, "--at", "q-close"))["data"]["result"]
    assert [o["to"] for o in close["quiz"]["options"]] == ["close", "add-tasks"]
    end = body(run(root, "flows", "step", "--id", dev, "--at", "implemented"))["data"]["result"]
    assert end["terminal"] and end["return_to"] is None


def test_flows_step_agent_field(root):
    """Wave 18, task 5: a step names its role (``props.agent``) and ``flows step`` passes it on."""
    write(root, "harness/agents/coder.md",
          "---\ntitle: Coder\ndoc_type: agent_role\nmode: subagent\n---\n# Coder\n\nПишет код.\n")
    write(root, "harness/team.json", flow("agent_flow:team", [node("impl", agent="coder"), node("end", "terminal")],
                                         [{"from": "impl", "to": "end"}]))
    step = body(run(root, "flows", "step", "--id", "agent_flow:team"))["data"]["result"]
    assert step["node"]["agent"] == "coder"
    validated = json.loads(run(root, "validate", "--all").stdout)
    assert not [d for d in validated["diagnostics"] if d["code"].startswith("agent_flow.agent")]
