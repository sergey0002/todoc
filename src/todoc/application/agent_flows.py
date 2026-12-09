"""Agent flows (``agent_flow``): packaged type, graph checks and the step navigator.

Plan agent-flows §4. An agent flow is a JSON record whose ``tree`` (nodes and
edges, modes ``auto | ask-user``) is compatible with the business ``flow`` and
adds ``subflow`` nodes. Everything here is pure: the CLI reads the index and
the session state, this module computes graph findings, one step with its quiz,
the cursor stack, the table of contents and a clone.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from importlib.resources import files
from typing import Any, Callable, Iterable, Mapping

AGENT_FLOW_TYPE = "agent_flow"
AGENT_FLOW_ASSET_PATHS = (
    "type.json", "schema.json", "template.json",
    "prompts/read.md", "prompts/create.md", "prompts/edit.md", "prompts/delete.md",
)
MODES = ("auto", "ask-user")
QUIZ_MIN, QUIZ_MAX = 2, 4


def agent_flow_assets() -> dict[str, bytes]:
    """The immutable ``agent_flow`` bundle: the same bytes for ``init`` and the installer."""
    base = files("todoc").joinpath("data", "agent_flow")
    return {path: base.joinpath(*path.split("/")).read_bytes() for path in AGENT_FLOW_ASSET_PATHS}


# --- graph ---------------------------------------------------------------------


def _nodes(value: dict[str, Any]) -> list[dict[str, Any]]:
    tree = value.get("tree")
    nodes = tree.get("nodes") if isinstance(tree, dict) else None
    return [node for node in nodes if isinstance(node, dict)] if isinstance(nodes, list) else []


def _edges(value: dict[str, Any]) -> list[dict[str, Any]]:
    tree = value.get("tree")
    edges = tree.get("edges") if isinstance(tree, dict) else None
    return [edge for edge in edges if isinstance(edge, dict)] if isinstance(edges, list) else []


def _props(node: dict[str, Any]) -> dict[str, Any]:
    props = node.get("props")
    return props if isinstance(props, dict) else {}


def node_mode(node: dict[str, Any]) -> str:
    mode = _props(node).get("mode")
    return mode if mode in MODES else "auto"


def outgoing(edges: Iterable[dict[str, Any]], node_id: str) -> list[dict[str, Any]]:
    """Edges leaving ``node_id`` in priority order (then target id), as the business flow walks them."""
    rows = [edge for edge in edges if edge.get("from") == node_id]
    return sorted(rows, key=lambda e: (e.get("priority") if isinstance(e.get("priority"), int) else 0,
                                      str(e.get("to", ""))))


def _finding(code: str, message: str, pointer: str, severity: str = "error") -> dict[str, Any]:
    return {"code": code, "severity": severity, "message": message, "location": {"pointer": pointer}}


def graph_findings(value: dict[str, Any]) -> list[dict[str, Any]]:
    """Structural findings of one agent flow (§4.2); cross-record checks are separate.

    Malformed shapes (no tree, non-object nodes) are left to the JSON Schema.
    Cycles are allowed: only "no terminal reachable from the start" is an error.
    """
    nodes = _nodes(value)
    if not nodes:
        return []
    out: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for index, node in enumerate(nodes):
        node_id = str(node.get("id", ""))
        if node_id in by_id:
            out.append(_finding("agent_flow.node_duplicate", f"Duplicate node id: {node_id}",
                                f"/tree/nodes/{index}/id"))
            continue
        by_id[node_id] = node
    valid: list[dict[str, Any]] = []
    for index, edge in enumerate(_edges(value)):
        missing = [end for end in ("from", "to") if str(edge.get(end, "")) not in by_id]
        if missing:
            names = ", ".join(f"{end}={edge.get(end)!r}" for end in missing)
            out.append(_finding("agent_flow.edge_dangling", f"Edge points to an unknown node: {names}",
                                f"/tree/edges/{index}"))
            continue
        valid.append(edge)
    record_id = str(value.get("record_id", ""))
    positions = {str(node.get("id", "")): index for index, node in reversed(list(enumerate(nodes)))}
    for node_id, node in by_id.items():
        pointer = f"/tree/nodes/{positions[node_id]}"
        props = _props(node)
        leaving = outgoing(valid, node_id)
        kind = node.get("type")
        if kind != "terminal" and not leaving:
            out.append(_finding("agent_flow.dead_end", f"Node {node_id!r} has no outgoing edge and is not terminal.",
                                pointer))
        branch = props.get("default_branch")
        if branch is not None and branch not in {edge["to"] for edge in leaving}:
            out.append(_finding("agent_flow.default_branch_invalid",
                                f"default_branch {branch!r} of {node_id!r} is not a target of its edges.",
                                pointer + "/props/default_branch"))
        if kind == "subflow":
            target = props.get("flow_id")
            if not target:
                out.append(_finding("agent_flow.subflow_target", f"Subflow node {node_id!r} has no props.flow_id.",
                                    pointer + "/props"))
            elif target == record_id:
                out.append(_finding("agent_flow.subflow_target", f"Subflow node {node_id!r} calls its own flow.",
                                    pointer + "/props/flow_id"))
        if kind == "question" and node_mode(node) == "ask-user" and not QUIZ_MIN <= len(leaving) <= QUIZ_MAX:
            out.append(_finding("agent_flow.quiz_options",
                                f"ask-user question {node_id!r} has {len(leaving)} options "
                                f"(a quiz needs {QUIZ_MIN}-{QUIZ_MAX}).", pointer, "warning"))
    start = str(nodes[0].get("id", ""))
    seen = {start}
    queue = deque([start])
    reached_terminal = False
    while queue:
        current = queue.popleft()
        if by_id[current].get("type") == "terminal":
            reached_terminal = True
            break
        for edge in outgoing(valid, current):
            if edge["to"] not in seen:
                seen.add(edge["to"])
                queue.append(edge["to"])
    if not reached_terminal:
        out.append(_finding("agent_flow.no_terminal", f"No terminal node is reachable from the start {start!r}.",
                            "/tree"))
    return out


def reference_findings(records: list[dict[str, Any]],
                       skill_exists: Callable[[str], bool]) -> list[tuple[str, dict[str, Any]]]:
    """Cross-record findings: subflow targets and step skills. Returns ``(path, finding)``."""
    flows = {r["record_id"] for r in records if r.get("entity_type") == AGENT_FLOW_TYPE}
    out: list[tuple[str, dict[str, Any]]] = []
    for record in records:
        if record.get("entity_type") != AGENT_FLOW_TYPE:
            continue
        for index, node in enumerate(_nodes(record.get("data") or {})):
            props = _props(node)
            pointer = f"/tree/nodes/{index}/props"
            target = props.get("flow_id")
            if node.get("type") == "subflow" and target and target != record["record_id"] and target not in flows:
                out.append((record["path"], _finding("agent_flow.subflow_target",
                                                     f"Subflow target is not an agent_flow record: {target}",
                                                     pointer + "/flow_id")))
            skill = props.get("skill")
            if isinstance(skill, str) and skill and not skill_exists(skill):
                out.append((record["path"], _finding("agent_flow.skill_missing",
                                                     f"Step skill not found in the skills vault: {skill}",
                                                     pointer + "/skill", "warning")))
    return out


def _flow_project(path: str) -> str:
    parts = path.split("/")
    return parts[1] if len(parts) >= 3 and parts[0] == "projects" else ""


def agent_findings(records: list[dict[str, Any]],
                   roles: Mapping[str, Mapping[str, str]]) -> list[tuple[str, dict[str, Any]]]:
    """Roles of flow steps (wave 18, AD-25): ``agent_flow.agent_unknown`` and ``agent_flow.ask_user_subagent``.

    ``roles`` maps a project slug (``""`` for a flat dataset) to ``role name -> mode``. A flow sees the
    ``core`` roles and those of its own project; a project role overrides a core role of the same name.
    A node without ``props.agent`` is not checked, so older flows keep working.
    """
    out: list[tuple[str, dict[str, Any]]] = []
    for record in records:
        if record.get("entity_type") != AGENT_FLOW_TYPE:
            continue
        visible = {**(roles.get("core") or {}), **(roles.get(_flow_project(str(record["path"]))) or {})}
        for index, node in enumerate(_nodes(record.get("data") or {})):
            agent = _props(node).get("agent")
            if not isinstance(agent, str):
                continue
            pointer = f"/tree/nodes/{index}/props/agent"
            if agent not in visible:
                out.append((record["path"], _finding("agent_flow.agent_unknown",
                                                     f"Step role is not an agent_role of core or the project: {agent}",
                                                     pointer)))
            elif node_mode(node) == "ask-user" and visible[agent] != "primary":
                out.append((record["path"], _finding(
                    "agent_flow.ask_user_subagent",
                    f"An ask-user step belongs to a role with mode {visible[agent]!r}; only a primary role talks to "
                    f"the human: {agent}", pointer)))
    return out


def declared_flows(descriptors: Iterable[tuple[str, str, dict[str, Any]]]) -> list[tuple[str, str, str, str]]:
    """``(kind, type_id, descriptor_path, flow_id)`` for every ``flows`` entry of ``(kind, path, descriptor)``."""
    out = []
    for kind, path, descriptor in descriptors:
        flows = descriptor.get("flows")
        if isinstance(flows, list):
            type_id = str(descriptor.get("type_id", ""))
            out.extend((kind, type_id, path, flow) for flow in flows if isinstance(flow, str))
    return out


# --- step navigator (§4.3) ----------------------------------------------------

CURSOR_SEPARATOR = " > "


def start_node(value: dict[str, Any]) -> str | None:
    """The first node of ``tree.nodes`` is the start, as in ``flow``."""
    nodes = _nodes(value)
    return str(nodes[0].get("id")) if nodes else None


def find_node(value: dict[str, Any], node_id: str) -> dict[str, Any] | None:
    return next((node for node in _nodes(value) if node.get("id") == node_id), None)


def parse_cursor(text: str | None) -> list[tuple[str, str]]:
    """``"agent_flow:a@sub > agent_flow:b@q"`` → frames; a malformed value is an empty stack."""
    frames = []
    for part in (text or "").split(CURSOR_SEPARATOR.strip()):
        flow_id, sep, node_id = part.strip().rpartition("@")
        if not sep or not flow_id or not node_id:
            return []
        frames.append((flow_id, node_id))
    return frames


def format_cursor(frames: list[tuple[str, str]]) -> str:
    return CURSOR_SEPARATOR.join(f"{flow_id}@{node_id}" for flow_id, node_id in frames)


def next_stack(stack: list[tuple[str, str]], flow_id: str, node_id: str,
               flows: dict[str, dict[str, Any]]) -> list[tuple[str, str]]:
    """Cursor stack after stepping to ``flow_id@node_id``.

    The top frame's flow moves to the node; the flow a top ``subflow`` node calls
    pushes a frame; a flow lower in the stack pops back to it; any other flow
    starts a new stack. ``flows`` maps record ids to record data.
    """
    if stack and stack[-1][0] == flow_id:
        return stack[:-1] + [(flow_id, node_id)]
    if stack:
        parent = find_node(flows.get(stack[-1][0]) or {}, stack[-1][1]) or {}
        if parent.get("type") == "subflow" and _props(parent).get("flow_id") == flow_id:
            return stack + [(flow_id, node_id)]
    for depth in range(len(stack) - 2, -1, -1):
        if stack[depth][0] == flow_id:
            return stack[:depth] + [(flow_id, node_id)]
    return [(flow_id, node_id)]


def step_options(value: dict[str, Any], node: dict[str, Any]) -> list[dict[str, Any]]:
    """Outgoing choices of a node; the recommended one is ``default_branch`` or the first by priority."""
    leaving = outgoing(_edges(value), str(node.get("id")))
    branch = _props(node).get("default_branch")
    recommended = branch if branch in {edge.get("to") for edge in leaving} else (
        leaving[0].get("to") if leaving else None)
    rows = []
    for edge in leaving:
        target = find_node(value, str(edge.get("to"))) or {}
        rows.append({"to": edge.get("to"), "when": edge.get("when"), "hint": edge.get("hint"),
                     "priority": edge.get("priority"), "recommended": edge.get("to") == recommended,
                     "terminal": target.get("type") == "terminal"})
    return rows


def build_step(record: dict[str, Any], node: dict[str, Any], flows: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """One step: the node, its options and, for an ``ask-user`` question, a ready quiz."""
    value = record.get("data") or {}
    props = _props(node)
    options = step_options(value, node)
    kind = node.get("type")
    quiz = None
    if kind == "question" and node_mode(node) == "ask-user":
        ordered = sorted(options, key=lambda row: not row["recommended"])
        quiz = {"question": node.get("prompt"), "allow_custom": True,
                "options": [{"label": row["when"] or str((find_node(value, str(row["to"])) or {}).get("prompt")
                                                         or row["to"]),
                             "to": row["to"], "recommended": row["recommended"], "hint": row["hint"]}
                            for row in ordered]}
    subflow = None
    if kind == "subflow" and props.get("flow_id"):
        target = flows.get(str(props["flow_id"]))
        subflow = {"id": props["flow_id"], "start": start_node(target) if target is not None else None}
    return {
        "flow": {"id": record["record_id"], "title": value.get("title"), "path": record["path"]},
        "node": {"id": node.get("id"), "type": kind, "prompt": node.get("prompt"), "mode": node_mode(node),
                 "skill": props.get("skill"), "check": props.get("check"), "flow_id": props.get("flow_id"),
                 "agent": props.get("agent")},
        "options": options, "quiz": quiz, "terminal": kind == "terminal", "subflow": subflow,
    }


# --- table of contents and clone ----------------------------------------------


def toc_row(record: dict[str, Any], for_types: list[str]) -> dict[str, Any]:
    value = record.get("data") or {}
    return {"id": record["record_id"], "title": value.get("title"), "description": value.get("description"),
            "path": record["path"], "enabled": value.get("enabled", True) is not False,
            "nodes": len(_nodes(value)), "tags": list(value.get("tags") or []), "for_types": for_types}


def matches_query(row: dict[str, Any], query: str | None) -> bool:
    """Every word of ``query`` occurs in the id, title, description or tags (case-insensitive)."""
    if not query:
        return True
    haystack = " ".join([str(row["id"]), str(row["title"] or ""), str(row["description"] or ""),
                         *map(str, row["tags"])]).lower()
    return all(word in haystack for word in query.lower().split())


def clone_record(source: dict[str, Any], to_id: str) -> dict[str, Any]:
    """An ``agent_flow`` copy of a ``flow`` or ``agent_flow``: graph, states and outcomes, new identity."""
    title = str(source.get("title") or source.get("record_id"))
    clone: dict[str, Any] = {
        "schema_version": 1, "record_id": to_id, "entity_type": AGENT_FLOW_TYPE, "title": title,
        "description": str(source.get("description") or f"Клон {source.get('record_id')}: {title}"),
        "actor": "agent", "enabled": True,
    }
    for key in ("states", "outcomes", "tags", "tree"):
        if key in source:
            clone[key] = deepcopy(source[key])
    clone.setdefault("tree", {"nodes": [], "edges": []})
    return clone
