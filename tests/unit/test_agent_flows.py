"""Agent flows: packaged type and graph checks (plan agent-flows, task 1)."""
import json
from copy import deepcopy
from pathlib import Path

import jsonschema
import pytest

from todoc.application.agent_flows import (
    AGENT_FLOW_ASSET_PATHS, agent_findings, agent_flow_assets, build_step, declared_flows, graph_findings,
    reference_findings,
)
from todoc.application.flow_view import build_flow_view
from todoc.service import DatasetContext
from todoc.typing_system.descriptors import descriptor_diagnostics


def flow(nodes, edges, record_id="agent_flow:x"):
    return {"schema_version": 1, "record_id": record_id, "entity_type": "agent_flow", "title": "Флоу",
            "description": "Тестовый агентный флоу.", "tree": {"nodes": nodes, "edges": edges}}


def node(node_id, kind="action", **props):
    return {"id": node_id, "type": kind, "prompt": node_id, **({"props": props} if props else {})}


def codes(value):
    return sorted(f["code"] for f in graph_findings(value))


def write_flow(root: Path, rel: str, value: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def diagnostics(root: Path, prefix: str = "agent_flow.") -> list[dict]:
    ctx = DatasetContext(root)
    *_rest, diags = ctx.scan_and_validate()
    return [d for d in diags if d["code"].startswith(prefix)]


def test_fresh_init_installs_the_bundle(root):
    bundle = agent_flow_assets()
    assert set(bundle) == set(AGENT_FLOW_ASSET_PATHS)
    for path, expected in bundle.items():
        assert (root / ".todoc/entity_types/agent_flow" / path).read_bytes() == expected
    ctx = DatasetContext(root)
    assert not descriptor_diagnostics(root, ctx.dataset, "entity_type", ctx.registry_types.entity_types["agent_flow"],
                                      ".todoc/entity_types/agent_flow/type.json")
    for path in AGENT_FLOW_ASSET_PATHS:
        if path.startswith("prompts/"):
            assert "todoc" in bundle[path].decode()


def test_template_is_a_clean_flow_and_schema_rejects_bad_shapes():
    bundle = agent_flow_assets()
    schema = json.loads(bundle["schema.json"])
    jsonschema.Draft202012Validator.check_schema(schema)
    template = json.loads(bundle["template.json"])
    jsonschema.validate(template, schema)
    assert graph_findings(template) == []
    for mutate in (lambda v: v["tree"]["nodes"][0].update(type="loop"),
                   lambda v: v["tree"]["nodes"][1]["props"].update(mode="maybe"),
                   lambda v: v.pop("description"),
                   lambda v: v.update(record_id="flow:x")):
        bad = deepcopy(template)
        mutate(bad)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema)


def test_clean_graph_with_a_return_loop_and_subflow():
    value = flow([node("start"), node("q", "question", mode="auto"), node("retry"),
                  node("sub", "subflow", flow_id="agent_flow:y"), node("end", "terminal")],
                 [{"from": "start", "to": "q"}, {"from": "q", "when": "нет", "to": "retry", "priority": 1},
                  {"from": "retry", "to": "q"}, {"from": "q", "when": "да", "to": "sub", "priority": 2},
                  {"from": "sub", "to": "end"}])
    assert graph_findings(value) == []


def test_every_structural_code():
    assert codes(flow([node("a"), node("a", "terminal")], [{"from": "a", "to": "a"}])) == [
        "agent_flow.no_terminal", "agent_flow.node_duplicate"]
    assert codes(flow([node("a"), node("b", "terminal")], [{"from": "a", "to": "zz"}, {"from": "a", "to": "b"}])) == [
        "agent_flow.edge_dangling"]
    assert codes(flow([node("a"), node("b"), node("c", "terminal")], [{"from": "a", "to": "b"}])) == [
        "agent_flow.dead_end", "agent_flow.no_terminal"]
    assert codes(flow([node("a", default_branch="c"), node("b", "terminal"), node("c", "terminal")],
                      [{"from": "a", "to": "b"}])) == ["agent_flow.default_branch_invalid"]
    assert codes(flow([node("a", "subflow"), node("b", "terminal")], [{"from": "a", "to": "b"}])) == [
        "agent_flow.subflow_target"]
    assert codes(flow([node("a", "subflow", flow_id="agent_flow:x"), node("b", "terminal")],
                      [{"from": "a", "to": "b"}])) == ["agent_flow.subflow_target"]
    quiz = flow([node("q", "question", mode="ask-user"), node("b", "terminal")], [{"from": "q", "to": "b"}])
    finding, = graph_findings(quiz)
    assert finding["code"] == "agent_flow.quiz_options" and finding["severity"] == "warning"
    assert graph_findings({"tree": None}) == [] and graph_findings({"tree": {"nodes": ["x"]}}) == []


def test_reference_findings_and_declared_flows():
    caller = flow([node("a", "subflow", flow_id="agent_flow:missing"), node("s", skill="process/x"),
                   node("own", "subflow", flow_id="agent_flow:x"), node("b", "terminal")], [])
    records = [{"record_id": "agent_flow:x", "entity_type": "agent_flow", "path": "f.json", "data": caller},
               {"record_id": "task:1", "entity_type": "task", "path": "t.json", "data": {}}]
    found = reference_findings(records, lambda ref: False)
    assert [(path, f["code"], f["severity"]) for path, f in found] == [
        ("f.json", "agent_flow.subflow_target", "error"), ("f.json", "agent_flow.skill_missing", "warning")]
    assert reference_findings(records, lambda ref: True)[1:] == []
    rows = declared_flows([("doc_type", "p", {"type_id": "idea", "flows": ["agent_flow:a", 3]}),
                           ("dir_type", "q", {"type_id": "d"})])
    assert rows == [("doc_type", "idea", "p", "agent_flow:a")]


def test_validate_reports_flow_codes_with_pointers(root):
    write_flow(root, "flows/broken.json", flow([node("a"), node("b", "terminal")], [{"from": "a", "to": "zz"}],
                                               record_id="agent_flow:broken"))
    found = diagnostics(root)
    assert {d["code"] for d in found} == {"agent_flow.edge_dangling", "agent_flow.dead_end",
                                         "agent_flow.no_terminal"}
    dangling = next(d for d in found if d["code"] == "agent_flow.edge_dangling")
    assert dangling["path"] == "flows/broken.json" and dangling["location"]["pointer"] == "/tree/edges/0"


def test_validate_cross_checks_skills_subflows_and_type_flows(root):
    skill = root / "skills/process/known/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: known\ndescription: Known skill for tests.\n---\n\n# Known\n", encoding="utf-8")
    write_flow(root, "flows/a.json", flow(
        [node("s", skill="process/known"), node("t", skill="process/known/SKILL.md"), node("u", skill="../x"),
         node("v", skill="process/absent"), node("sub", "subflow", flow_id="agent_flow:b"), node("end", "terminal")],
        [{"from": "s", "to": "t"}, {"from": "t", "to": "u"}, {"from": "u", "to": "v"}, {"from": "v", "to": "sub"},
         {"from": "sub", "to": "end"}], record_id="agent_flow:a"))
    write_flow(root, "flows/b.json", flow([node("end", "terminal")], [], record_id="agent_flow:b"))
    type_json = root / ".todoc/doc_types/note/type.json"
    descriptor = json.loads(type_json.read_text(encoding="utf-8"))
    type_json.write_text(json.dumps({**descriptor, "flows": ["agent_flow:a", "agent_flow:gone"]}), encoding="utf-8")
    found = diagnostics(root)
    assert sorted((d["code"], d["location"].get("pointer")) for d in found) == [
        ("agent_flow.skill_missing", "/tree/nodes/2/props/skill"),
        ("agent_flow.skill_missing", "/tree/nodes/3/props/skill"),
        ("agent_flow.type_flow_unknown", "/flows")]
    unknown = next(d for d in found if d["code"] == "agent_flow.type_flow_unknown")
    assert unknown["path"] == ".todoc/doc_types/note/type.json" and "agent_flow:gone" in unknown["message"]


def test_project_vault_skills_resolve(tmp_path):
    from todoc.config import init_dataset

    init_dataset(tmp_path, dataset_id="ds")
    vault = tmp_path / "projects/app/harness/skills/ops/run/SKILL.md"
    vault.parent.mkdir(parents=True)
    vault.write_text("---\nname: run\ndescription: Run things for tests.\n---\n\n# Run\n", encoding="utf-8")
    write_flow(tmp_path, "projects/app/flows/a.json",
               flow([node("s", skill="ops/run"), node("end", "terminal")], [{"from": "s", "to": "end"}],
                    record_id="agent_flow:app-a"))
    assert diagnostics(tmp_path) == []


def test_descriptor_flows_field_shape(root):
    ctx = DatasetContext(root)
    descriptor = dict(ctx.registry_types.doc_types["note"])
    ok = descriptor_diagnostics(root, ctx.dataset, "doc_type", {**descriptor, "flows": ["agent_flow:a"]}, "p")
    assert ok == []
    for bad in ("agent_flow:a", ["flow:a"], [1]):
        found = descriptor_diagnostics(root, ctx.dataset, "doc_type", {**descriptor, "flows": bad}, "p")
        assert [d["code"] for d in found] == ["config.invalid_schema"]


def test_flow_view_draws_subflow():
    value = flow([node("a", "subflow", flow_id="agent_flow:y"), node("b", "terminal")], [{"from": "a", "to": "b"}])
    view = build_flow_view(value)
    assert 'a[["a"]]' in view["sections"]["mermaid"] and 'b(["b"])' in view["sections"]["mermaid"]
    assert "Вложенные флоу:\n- `agent_flow:y`" in view["sections"]["lineage"]
    assert view["sections"]["state"] == "" and "| `a` | subflow | auto |" in view["sections"]["steps"]


def test_agent_flow_view_table_marks_the_recommended_option():
    value = flow([node("q", "question", mode="ask-user", default_branch="no"), node("yes", "terminal"),
                  node("no", "terminal"), node("end", "terminal")],
                 [{"from": "q", "to": "yes", "when": "да", "priority": 1, "hint": "a | b"},
                  {"from": "q", "to": "no", "when": "нет", "priority": 2},
                  {"from": "q", "to": "end", "when": 'и "<всё>" #1', "priority": 3}])
    value["states"] = ["s"]
    view = build_flow_view(value)
    table = view["sections"]["table"]
    assert "| 1 | q | да | `yes` | ask-user | a \\| b |" in table
    assert "нет [Рекомендуется]" in table and "Правило" not in table
    mermaid = view["sections"]["mermaid"]
    assert 'q -->|"и #quot;#lt;всё#gt;#quot; #35;1"| end_' in mermaid and "end_([" in mermaid
    assert view["sections"]["state"].startswith("## Жизненный цикл")
    auto = flow([node("q", "question"), node("x", "terminal")], [{"from": "q", "to": "x", "when": "x"}])
    assert "[Рекомендуется]" not in build_flow_view(auto)["sections"]["table"]
    lone = flow([node("a", "action"), node("b", "terminal")], [{"from": "a", "to": "b"}])
    assert build_flow_view(lone)["sections"]["table"] == ""


def test_cursor_stack_rules():
    from todoc.application.agent_flows import format_cursor, next_stack, parse_cursor

    assert parse_cursor(None) == [] and parse_cursor("agent_flow:a") == [] and parse_cursor("@x") == []
    frames = parse_cursor("agent_flow:a@sub > agent_flow:b@q")
    assert frames == [("agent_flow:a", "sub"), ("agent_flow:b", "q")]
    assert format_cursor(frames) == "agent_flow:a@sub > agent_flow:b@q"
    flows = {"agent_flow:a": flow([node("sub", "subflow", flow_id="agent_flow:b")], []),
             "agent_flow:b": flow([node("q")], [])}
    assert next_stack(frames, "agent_flow:b", "r", flows) == [("agent_flow:a", "sub"), ("agent_flow:b", "r")]
    assert next_stack(frames, "agent_flow:a", "next", flows) == [("agent_flow:a", "next")]
    assert next_stack(frames[:1], "agent_flow:b", "q", flows) == frames
    assert next_stack(frames, "agent_flow:c", "s", flows) == [("agent_flow:c", "s")]
    assert next_stack([], "agent_flow:c", "s", flows) == [("agent_flow:c", "s")]


def test_descriptor_toggle_field(root):
    """Plan toggleable-rules, task 3: ``toggle_field`` is an entity_type key naming a boolean schema field."""
    ctx = DatasetContext(root)
    flow = dict(ctx.registry_types.entity_types["agent_flow"])
    assert flow["toggle_field"] == "enabled"
    rel = ".todoc/entity_types/agent_flow/type.json"
    assert descriptor_diagnostics(root, ctx.dataset, "entity_type", flow, rel) == []
    for bad in ("title", "absent", "", 7):
        found = descriptor_diagnostics(root, ctx.dataset, "entity_type", {**flow, "toggle_field": bad}, rel)
        assert [d["code"] for d in found] == ["config.invalid_schema"], bad
    note = dict(ctx.registry_types.doc_types["note"])
    found = descriptor_diagnostics(root, ctx.dataset, "doc_type", {**note, "toggle_field": "enabled"}, "p")
    assert [d["code"] for d in found] == ["config.unknown_field"]


def test_toggle_field_without_a_readable_schema(root):
    ctx = DatasetContext(root)
    flow = {key: value for key, value in ctx.registry_types.entity_types["agent_flow"].items() if key != "schema"}
    schema = root / ".todoc/entity_types/agent_flow/schema.json"
    schema.write_text("{broken", encoding="utf-8")
    found = descriptor_diagnostics(root, ctx.dataset, "entity_type", flow, "p")
    assert [d["code"] for d in found] == ["config.invalid_schema"]
    schema.write_text("[]", encoding="utf-8")
    found = descriptor_diagnostics(root, ctx.dataset, "entity_type", flow, "p")
    assert [d["code"] for d in found] == ["config.invalid_schema"]
    schema.unlink()
    found = descriptor_diagnostics(root, ctx.dataset, "entity_type", flow, "p")
    assert [d["code"] for d in found] == ["config.invalid_schema"]


# --- wave 18, task 5: the role of a flow step (props.agent) ---------------------------------------------

REPO = Path(__file__).resolve().parents[2]
ROLES = {"core": {"coder": "subagent", "orchestrator": "primary"}, "p": {"local": "subagent", "coder": "primary"}}


def flow_record(path, *nodes):
    return {"record_id": "agent_flow:r", "entity_type": "agent_flow", "path": path, "data": flow(list(nodes), [])}


def agent_codes(records, roles=ROLES):
    return [(path, f["code"], f["location"]["pointer"]) for path, f in agent_findings(records, roles)]


def test_agent_unknown():
    found = agent_codes([flow_record("projects/p/flows/f.json", node("a", agent="ghost"))])
    assert found == [("projects/p/flows/f.json", "agent_flow.agent_unknown", "/tree/nodes/0/props/agent")]


def test_agent_known_core_role():
    assert agent_codes([flow_record("projects/q/flows/f.json", node("a", agent="coder"))]) == []
    assert agent_codes([flow_record("flows/f.json", node("a", agent="coder"))]) == []


def test_agent_project_override_visible_only_in_project():
    assert agent_codes([flow_record("projects/p/flows/f.json", node("a", agent="local"))]) == []
    assert [c for _, c, _ in agent_codes([flow_record("projects/q/flows/f.json", node("a", agent="local"))])] == [
        "agent_flow.agent_unknown"]
    # the project's coder is primary: it overrides the core subagent inside the project only
    ask = node("q", "question", mode="ask-user", agent="coder")
    assert agent_codes([flow_record("projects/p/flows/f.json", ask)]) == []
    assert [c for _, c, _ in agent_codes([flow_record("projects/q/flows/f.json", ask)])] == [
        "agent_flow.ask_user_subagent"]


def test_ask_user_subagent():
    found = agent_codes([flow_record("flows/f.json", node("q", "question", mode="ask-user", agent="coder"))])
    assert found == [("flows/f.json", "agent_flow.ask_user_subagent", "/tree/nodes/0/props/agent")]


def test_ask_user_primary_ok():
    assert agent_codes([flow_record("flows/f.json", node("q", "question", mode="ask-user", agent="orchestrator"))]) == []


def test_node_without_agent_not_checked():
    records = [flow_record("flows/f.json", node("a"), node("q", "question", mode="ask-user"), node("n", agent=5)),
               {"record_id": "task:1", "entity_type": "task", "path": "t.json", "data": {"agent": "ghost"}}]
    assert agent_codes(records) == [] and agent_codes(records, {}) == []


def test_build_step_exposes_agent():
    record = flow_record("flows/f.json", node("a", agent="coder"), node("b"))
    data = record["data"]
    assert build_step(record, data["tree"]["nodes"][0], {})["node"]["agent"] == "coder"
    assert build_step(record, data["tree"]["nodes"][1], {})["node"]["agent"] is None


def test_schema_copies_identical():
    packaged = REPO / "src/todoc/data/agent_flow/schema.json"
    demo = REPO / "demo/.todoc/entity_types/agent_flow/schema.json"
    assert packaged.read_bytes() == demo.read_bytes()
    schema = json.loads(packaged.read_text(encoding="utf-8"))
    agent = schema["properties"]["tree"]["properties"]["nodes"]["items"]["properties"]["props"]["properties"]["agent"]
    assert agent == {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"}


def test_validate_checks_flow_roles(root):
    role = root / "harness/agents/coder.md"
    role.parent.mkdir(parents=True)
    role.write_text("---\ntitle: Coder\ndoc_type: agent_role\nmode: subagent\n---\n# Coder\n", encoding="utf-8")
    write_flow(root, "flows/r.json", flow(
        [node("a", agent="coder"), node("q", "question", mode="ask-user", agent="coder"), node("g", agent="ghost"),
         node("end", "terminal")],
        [{"from": "a", "to": "q"}, {"from": "q", "to": "g", "when": "да"}, {"from": "q", "to": "end", "when": "нет"},
         {"from": "g", "to": "end"}],
        record_id="agent_flow:r"))
    found = diagnostics(root)
    assert sorted((d["code"], d["location"]["pointer"]) for d in found) == [
        ("agent_flow.agent_unknown", "/tree/nodes/2/props/agent"),
        ("agent_flow.ask_user_subagent", "/tree/nodes/1/props/agent")]


def test_flow_roles_from_doc_info():
    from todoc.application.validator import flow_roles
    role = {"doc_type": "agent_role", "front_matter": {"mode": "primary"}}
    doc_info = {
        "projects/core/harness/agents/orchestrator.md": role,
        "projects/p/harness/agents/local.md": {"doc_type": "agent_role", "front_matter": {"mode": 3}},
        "harness/agents/solo.md": {"doc_type": "agent_role", "front_matter": {}},
        "projects/p/deep/harness/agents/nested.md": role,
        "projects/p/notes/stray.md": role,
        "projects/p/harness/agents/readme.md": {"doc_type": "note"},
    }
    assert flow_roles(doc_info) == {"core": {"orchestrator": "primary"}, "p": {"local": ""}, "": {"solo": ""}}
