"""Draft child skill from a successful segment (review-first; the agent supplies name, description, section)."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_manager import DESC_MAX, NAME_RE, load_section_meta, scan_vault, suggest_sections

from session_mining import __version__
from session_mining.errors import MiningError
from session_mining.jsonio import atomic_write, canonical_hash, digest
from session_mining.metrics import tool_events
from session_mining.workspace import skills_dir, write_index

RESERVED = "_system"
MAX_STEPS = 30
MAX_PITFALLS = 10


@dataclass(frozen=True)
class DraftPlan:
    workspace: Path
    section: str
    name: str
    files: dict[str, str]
    candidates: list[dict[str, Any]]

    @property
    def plan_hash(self) -> str:
        return canonical_hash({rel: digest(text, 64) for rel, text in self.files.items()})

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "section": self.section, "files": sorted(self.files), "index": "index.md",
                "candidates": self.candidates, "plan_hash": self.plan_hash, "content": self.files}


def _step_text(event: dict[str, Any], redact: Callable[[str], str]) -> str:
    path = (event["files"]["read"] or event["files"]["written"] or [""])[0]
    kind = event["kind"]
    if event["command"] is not None:
        line = redact(event["command"].strip().splitlines()[0] if event["command"].strip() else "")
        return f"Run `{line[:160]}`" + (" (temporary script)" if kind == "tool.script.temp" else "")
    if kind == "tool.file.read":
        return f"Read `{redact(path)}`"
    if kind == "tool.file.write":
        return f"Write `{redact(path)}`"
    if kind == "tool.file.edit":
        return f"Edit `{redact(path)}`"
    return f"Use `{event['tool']}`: {redact(event['summary'])}"


def _program(event: dict[str, Any]) -> str:
    argv = event["argv"] or []
    return argv[0] if argv else str(event["tool"])


def _unique(items: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(items))


def render_skill(meta: dict[str, Any], segment: dict[str, Any], events: Sequence[dict[str, Any]],
                 findings: Sequence[dict[str, Any]], name: str, description: str,
                 redact: Callable[[str], str]) -> tuple[str, str]:
    inside = [e for e in events if e["session_id"] == meta["id"]
              and segment["start_seq"] <= e["seq"] <= segment["end_seq"]]
    tools = tool_events(inside)
    changes = [e["seq"] for e in inside if e["state_change"]]
    last_change = changes[-1] if changes else 0
    procedure: list[str] = []
    for event in tools:
        if event["outcome"] != "ok" or (event["verify"] and event["seq"] > last_change):
            continue
        text = _step_text(event, redact)
        if not procedure or procedure[-1] != text:
            procedure.append(text)
    verification = _unique([_step_text(e, redact) for e in tools
                            if e["verify"] and e["outcome"] == "ok" and e["seq"] > last_change])
    pitfalls: list[str] = []
    for i, event in enumerate(tools):
        if event["outcome"] != "error":
            continue
        fix = next((later for later in tools[i + 1:] if later["outcome"] == "ok"
                    and _program(later) == _program(event)), None)
        exit_note = f" (exit {event['exit_code']})" if event["exit_code"] is not None else ""
        failed = _step_text(event, redact).removeprefix("Run ")
        pitfalls.append(f"{failed} failed{exit_note} → " + (_step_text(fix, redact).removeprefix("Run ") + " worked."
                                                           if fix else "no direct fix in the session."))
    for finding in findings:
        if segment["start_seq"] <= finding["step_refs"][0] <= segment["end_seq"]:
            refs = ", ".join(str(s) for s in finding["step_refs"][:6])
            pitfalls.append(f"{finding['type']}: {finding['suggestion_hint']} (steps {refs})")
    pitfalls = _unique(pitfalls)[:MAX_PITFALLS]
    title = name.replace("-", " ").capitalize()
    goal = redact(segment["goal"])
    lines = [
        "---", f"name: {name}", f"description: {json.dumps(description, ensure_ascii=False)}", "metadata:",
        f"  source_session: {json.dumps(meta['id'])}", f"  segment: \"{segment['index']}\"",
        "  mode: \"recommend\"", "  trust: \"provisional\"", f"  generated_by: \"session-mining {__version__}\"",
        "---", f"# {title}", "", "## When to Use", "", f"- {description}",
    ]
    if goal:
        lines.append(f"- Source task: «{goal}»")
    lines += ["", "## Procedure", ""]
    lines += [f"{n}. {text}" for n, text in enumerate(procedure[:MAX_STEPS], 1)] or ["1. (no successful steps)"]
    lines += ["", "## Verification", ""]
    lines += [f"- {text.removeprefix('Run ')}" for text in verification] or ["- (no verification step)"]
    lines += ["", "## Pitfalls", ""]
    lines += [f"- {text}" for text in pitfalls] or ["- None observed in the source session."]
    lines += ["", "Evidence: [references/evidence.md](references/evidence.md) (draft: `mode: recommend`, "
                  "`trust: provisional`)."]
    evidence = ["# Evidence", "",
                f"Source: {meta['driver']} session `{meta['id']}`, segment {segment['index']} "
                f"(steps {segment['start_seq']}–{segment['end_seq']}), verdict `{segment['verdict']}`.", "",
                "| step | kind | summary | outcome |", "|---|---|---|---|"]
    for event in inside:
        if event["kind"] == "message.assistant":
            continue
        summary = redact(event["summary"]).replace("|", "\\|")[:160]
        evidence.append(f"| {event['seq']} | {event['kind']} | {summary} | {event['outcome']} |")
    return "\n".join(lines) + "\n", "\n".join(evidence) + "\n"


def plan_draft(workspace: Path, meta: dict[str, Any], events: Sequence[dict[str, Any]],
               segments: Sequence[dict[str, Any]], findings: Sequence[dict[str, Any]], *, segment_index: int,
               name: str, description: str, section: str, redact: Callable[[str], str]) -> DraftPlan:
    if not NAME_RE.match(name):
        raise MiningError("skill.invalid_name", f"Invalid skill name {name!r}.", kind="usage",
                          hint="Lowercase letters, digits and single hyphens, e.g. fix-failing-test.")
    if not description.strip() or len(description) > DESC_MAX:
        raise MiningError("skill.invalid_description", f"The description must have 1–{DESC_MAX} characters.",
                          kind="usage", hint="One sentence: what the skill does; «Use when …».")
    segment = next((s for s in segments if s["index"] == segment_index), None)
    if segment is None:
        raise MiningError("segment.not_found", f"No segment {segment_index}.", kind="usage",
                          hint="List segments with `session-mining segments SESSION`.")
    if segment["verdict"] != "success":
        raise MiningError("segment.not_successful", f"Segment {segment_index} has verdict {segment['verdict']}.",
                          kind="validation", hint="Only verified successful segments become skills.")
    vault = skills_dir(workspace)
    skills, _ = scan_vault(vault)
    existing = next((s.path for s in skills if s.name == name), None)
    if existing is not None:
        raise MiningError("skill.exists", f"A skill named {name!r} already exists: {existing}.", kind="conflict",
                          hint="Pick another name; updating a skill is out of scope of the draft command.")
    candidates: list[dict[str, Any]] = []
    if section == "auto":
        result = suggest_sections(name, description, load_section_meta(vault),
                                  [s for s in skills if not s.section.startswith(RESERVED)])
        candidates = [{"section": c.section, "score": c.score} for c in result.candidates
                      if not c.section.startswith(RESERVED)]
        if not candidates or (len(candidates) > 1 and candidates[0]["score"] == candidates[1]["score"]):
            raise MiningError("skill.section_ambiguous", "The section cannot be chosen from the words alone.",
                              kind="validation", hint="Choose one and pass --section <path> (agent judgement).",
                              details={"candidates": candidates})
        section = candidates[0]["section"]
    parts = section.strip("/").split("/")
    if not section.strip("/") or any(p in ("", ".", "..") for p in parts) or parts[0] == RESERVED:
        raise MiningError("skill.section_invalid", f"Invalid section {section!r}.", kind="usage",
                          hint="A relative folder under skills/, not _system and without '..'.")
    section = "/".join(parts)
    skill_md, evidence = render_skill(meta, segment, events, findings, name, description, redact)
    base = f"skills/{section}/{name}"
    return DraftPlan(workspace, section, name,
                     {f"{base}/SKILL.md": skill_md, f"{base}/references/evidence.md": evidence}, candidates)


def apply_draft(plan: DraftPlan) -> bool:
    for rel, text in plan.files.items():
        atomic_write(plan.workspace / rel, text.encode("utf-8"), exclusive=True)
    return write_index(plan.workspace)
