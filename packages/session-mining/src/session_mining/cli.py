"""``session-mining`` command line: a JSON envelope ``{ok, command, result, diagnostics}`` on stdout."""

from __future__ import annotations

import functools
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

import click

from session_mining import __version__
from session_mining import markers as mk
from session_mining.config import load_config
from session_mining.detectors import detect, wasted_total
from session_mining.draft import apply_draft, plan_draft
from session_mining.drivers import DRIVERS, get_driver, parse_text
from session_mining.drivers.file import FORMATS
from session_mining.errors import MiningError
from session_mining.feed import build as build_feed
from session_mining.jsonio import atomic_write, dumps
from session_mining.metrics import by_level
from session_mining.parse import normalize
from session_mining.redact import Redactor
from session_mining.render import load, write_outputs
from session_mining.segments import find_segments
from session_mining.workspace import (
    INDEX_NAME,
    OUT_DIR,
    apply_init,
    check_hash,
    check_workspace,
    out_dir,
    plan_init,
    render_workspace_index,
    require_workspace,
    resolve_workspace,
    write_index,
)

F = TypeVar("F", bound=Callable[..., Any])


def _text(value: Any, indent: str = "") -> list[str]:
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                lines += [f"{indent}{key}:", *_text(item, indent + "  ")]
            else:
                lines.append(f"{indent}{key}: {json.dumps(item, ensure_ascii=False)}")
        return lines
    if isinstance(value, list):
        lines = []
        for item in value:
            sub = _text(item, indent + "  ")
            lines.append(f"{indent}- {sub[0].strip()}" if sub else f"{indent}-")
            lines += sub[1:]
        return lines
    return [f"{indent}{json.dumps(value, ensure_ascii=False)}"]


def _emit(command: str, result: Any, diagnostics: list[dict[str, Any]], text: bool, ok: bool = True) -> None:
    if text:
        click.echo("\n".join(_text(result)))
        for diag in diagnostics:
            click.echo(f"{diag.get('severity', 'error')}: {diag['code']}: {diag['message']}", err=True)
        return
    click.echo(dumps({"ok": ok, "command": command, "result": result, "diagnostics": diagnostics}), nl=False)


def command(name: str) -> Callable[[F], F]:
    """Envelope, ``--text`` and the mapping of :class:`MiningError` to exit codes."""

    def wrap(func: F) -> F:
        @click.option("--text", is_flag=True, help="Human-readable output instead of JSON.")
        @functools.wraps(func)
        def inner(*args: Any, text: bool, **kwargs: Any) -> None:
            try:
                result, diagnostics = func(*args, **kwargs)
            except MiningError as exc:
                _emit(name, None, [exc.diagnostic()], text, ok=False)
                sys.exit(exc.exit_code)
            errors = any(d.get("severity") == "error" for d in diagnostics)
            _emit(name, result, diagnostics, text, ok=not errors)
            if errors:
                sys.exit(3)

        return inner  # type: ignore[return-value]

    return wrap


def _workspace(ctx: click.Context) -> Path:
    return require_workspace(ctx.obj["workspace"])


def _analysis(ctx: click.Context, ref: str) -> tuple[Path, dict[str, Any], list[dict[str, Any]], dict[str, Any],
                                                     list[dict[str, Any]], int]:
    workspace = _workspace(ctx)
    config = load_config(workspace)
    folder, meta, events = load(workspace / OUT_DIR, ref)
    findings = detect(events, config)
    return folder, meta, events, config, findings, wasted_total(events, findings)


@click.group()
@click.version_option(__version__, prog_name="session-mining")
@click.option("--workspace", "workspace", default=None,
              help="Workspace folder (env SESSION_MINING_HOME, default ./session-mining).")
@click.pass_context
def main(ctx: click.Context, workspace: str | None) -> None:
    """Mine agent sessions: drivers, events, dead ends, feed and skill drafts."""
    ctx.obj = {"workspace": resolve_workspace(workspace)}


@main.command("init")
@click.argument("target", required=False)
@click.option("--apply", is_flag=True, help="Write; without it only the plan is shown.")
@click.option("--if-hash", default=None, help="plan_hash of the preview (required with --apply).")
@click.pass_context
@command("init")
def init_cmd(ctx: click.Context, target: str | None, apply: bool, if_hash: str | None) -> Any:
    """Create the workspace (preview first)."""
    plan = plan_init(Path(target) if target else ctx.obj["workspace"])
    result = {**plan.as_dict(), "applied": False}
    if apply:
        check_hash(plan.plan_hash, if_hash)
        apply_init(plan)
        result["applied"] = True
    return result, []


@main.command("drivers")
@click.pass_context
@command("drivers")
def drivers_cmd(ctx: click.Context) -> Any:
    """Drivers: availability, store version and number of sessions."""
    config = load_config(ctx.obj["workspace"])
    rows = []
    for name in DRIVERS:
        driver = get_driver(name, config)
        row: dict[str, Any] = {"driver": name, "available": driver.available(), "location": driver.location(),
                               "store_version": None, "sessions": None}
        if row["available"]:
            try:
                row["store_version"] = driver.store_version()
                row["sessions"] = driver.count()
            except MiningError as exc:
                row["error"] = exc.diagnostic()
        rows.append(row)
    return {"drivers": rows}, []


@main.command("find")
@click.argument("needle")
@click.option("--driver", "driver_name", default="kilo", show_default=True)
@click.option("--cwd", default=None, help="Only sessions started in this directory.")
@click.option("--limit", default=50, show_default=True, type=click.IntRange(1, 1000))
@click.pass_context
@command("find")
def find_cmd(ctx: click.Context, needle: str, driver_name: str, cwd: str | None, limit: int) -> Any:
    """Sessions where NEEDLE occurs (title, text, tool input and output), newest first."""
    driver = get_driver(driver_name, load_config(ctx.obj["workspace"]))
    refs = driver.find_ids(needle, limit=limit, cwd=cwd)
    return {"needle": needle, "sessions": [r.as_dict() for r in refs], "count": len(refs)}, []


@main.command("parse")
@click.option("--driver", "driver_name", default=None, help="Harness driver, with --session.")
@click.option("--session", "session_id", default=None)
@click.option("--file", "file_path", default=None, type=click.Path(dir_okay=False))
@click.option("--stdin", "from_stdin", is_flag=True)
@click.option("--format", "fmt", default="auto", type=click.Choice(FORMATS), show_default=True)
@click.option("--cwd", default=None, help="Working directory for transcripts that do not store it.")
@click.option("--with-children", is_flag=True, help="Nest sub-agent sessions (driver kilo).")
@click.pass_context
@command("parse")
def parse_cmd(ctx: click.Context, driver_name: str | None, session_id: str | None, file_path: str | None,
              from_stdin: bool, fmt: str, cwd: str | None, with_children: bool) -> Any:
    """Normalize one session into out/<session>/: session.json, steps.jsonl, session.md."""
    workspace = _workspace(ctx)
    config = load_config(workspace)
    sources = [bool(file_path), from_stdin, bool(driver_name or session_id)]
    if sum(sources) != 1 or (sources[2] and not (driver_name and session_id)):
        raise MiningError("usage.source", "Give exactly one source: --file, --stdin or --driver with --session.",
                          kind="usage", hint="Example: session-mining parse --driver kilo --session ses_…")
    if file_path:
        try:
            text = Path(file_path).read_text(encoding="utf-8")
        except OSError as exc:
            raise MiningError("parse.unreadable", f"Cannot read {file_path}: {exc.strerror}.", kind="access",
                              hint="Check the transcript path.") from exc
        raw = parse_text(text, fmt=fmt, cwd=cwd)
    elif from_stdin:
        raw = parse_text(sys.stdin.read(), fmt=fmt, cwd=cwd, driver="stdin")
    else:
        raw = get_driver(str(driver_name), config).read(str(session_id), with_children=with_children)
        if cwd:
            raw["cwd"] = cwd
    normalized = normalize(raw, config)
    meta = normalized["session"]
    folder = out_dir(workspace, meta["key"])
    files = write_outputs(folder, normalized, Redactor(config["redact"]["patterns"]))
    return {"session": meta["key"], "id": meta["id"], "driver": meta["driver"], "folder": str(folder),
            "files": files, "events": len(normalized["events"]), "turns": meta["turns"],
            "children": len(meta["children"])}, []


@main.command("stats")
@click.argument("session")
@click.pass_context
@command("stats")
def stats_cmd(ctx: click.Context, session: str) -> Any:
    """Metrics by level: session, turns, skills."""
    _, meta, events, config, _, wasted = _analysis(ctx, session)
    return {"session": meta["key"], **by_level(events, config, wasted)}, []


@main.command("findings")
@click.argument("session")
@click.pass_context
@command("findings")
def findings_cmd(ctx: click.Context, session: str) -> Any:
    """Dead-end findings → out/<session>/findings.json."""
    folder, meta, events, _, findings, wasted = _analysis(ctx, session)
    payload = {"schema": "session-mining/findings@1", "session": meta["id"], "wasted_tokens": wasted,
               "findings": findings}
    atomic_write(folder / "findings.json", dumps(payload).encode("utf-8"))
    return {**payload, "file": str(folder / "findings.json")}, []


@main.command("feed")
@click.argument("session")
@click.option("--budget", default=None, type=click.IntRange(500, 200000), help="Token budget (config feed.budget_tokens).")
@click.pass_context
@command("feed")
def feed_cmd(ctx: click.Context, session: str, budget: int | None) -> Any:
    """Compact feed for an analysing model → out/<session>/feed.json."""
    folder, meta, events, config, findings, wasted = _analysis(ctx, session)
    metrics = by_level(events, config, wasted)["session"]
    feed = build_feed(meta, events, findings, metrics, budget=budget or int(config["feed"]["budget_tokens"]),
                      summary_chars=int(config["feed"]["summary_chars"]),
                      redact=Redactor(config["redact"]["patterns"]))
    atomic_write(folder / "feed.json", dumps(feed).encode("utf-8"))
    return {"file": str(folder / "feed.json"), "items": len(feed["items"]), "used_tokens": feed["used_tokens"],
            "budget_tokens": feed["budget_tokens"], "omitted": feed["omitted"]}, []


@main.command("segments")
@click.argument("session")
@click.pass_context
@command("segments")
def segments_cmd(ctx: click.Context, session: str) -> Any:
    """Candidate segments with verdict success | failure | unknown."""
    _, meta, events, _, _, _ = _analysis(ctx, session)
    return {"session": meta["key"], "segments": find_segments(meta, events)}, []


@main.group("skill")
def skill_group() -> None:
    """Child skills drafted from sessions."""


@skill_group.command("draft")
@click.argument("session")
@click.option("--segment", "segment_index", required=True, type=int)
@click.option("--name", required=True)
@click.option("--description", required=True)
@click.option("--section", default="auto", show_default=True, help="Folder under skills/ or auto.")
@click.option("--apply", is_flag=True)
@click.option("--if-hash", default=None)
@click.pass_context
@command("skill draft")
def draft_cmd(ctx: click.Context, session: str, segment_index: int, name: str, description: str, section: str,
              apply: bool, if_hash: str | None) -> Any:
    """Draft skills/<section>/<name>/SKILL.md from a successful segment (preview first)."""
    folder, meta, events, config, findings, _ = _analysis(ctx, session)
    plan = plan_draft(ctx.obj["workspace"], meta, events, find_segments(meta, events), findings,
                      segment_index=segment_index, name=name, description=description, section=section,
                      redact=Redactor(config["redact"]["patterns"]))
    result = {**plan.as_dict(), "applied": False}
    if apply:
        check_hash(plan.plan_hash, if_hash)
        result["index_changed"] = apply_draft(plan)
        result["applied"] = True
        result.pop("content")
    return result, []


@main.command("index")
@click.option("--check", "check_only", is_flag=True, help="Only compare index.md with the skills.")
@click.pass_context
@command("index")
def index_cmd(ctx: click.Context, check_only: bool) -> Any:
    """Rebuild (or check) the derived index.md of the workspace skills."""
    workspace = _workspace(ctx)
    if check_only:
        path = workspace / INDEX_NAME
        fresh = path.is_file() and path.read_text(encoding="utf-8") == render_workspace_index(workspace)
        diags = [] if fresh else [{"code": "skills.index_stale", "severity": "error", "message":
                                   "index.md differs from the skills.", "hint": "Run `session-mining index`."}]
        return {"fresh": fresh}, diags
    return {"changed": write_index(workspace), "file": str(workspace / INDEX_NAME)}, []


@main.command("check")
@click.pass_context
@command("check")
def check_cmd(ctx: click.Context) -> Any:
    """Workspace check: skills (strict), index freshness, protocol, ignored out/."""
    diags = check_workspace(_workspace(ctx))
    return {"diagnostics": len(diags)}, diags


@main.group("marker")
def marker_group() -> None:
    """Marking protocol helpers."""


@marker_group.command("new-session")
@command("marker new-session")
def marker_new() -> Any:
    """Print a fresh session marker line."""
    return {"marker": mk.new_session_marker()}, []


@marker_group.command("validate")
@click.argument("file", required=False, type=click.Path(dir_okay=False, exists=True))
@click.option("--stdin", "from_stdin", is_flag=True)
@command("marker validate")
def marker_validate(file: str | None, from_stdin: bool) -> Any:
    """Check marker grammar, pairing and nesting of an assistant transcript."""
    if bool(file) == from_stdin:
        raise MiningError("usage.source", "Give FILE or --stdin.", kind="usage", hint="marker validate reply.md")
    text = sys.stdin.read() if from_stdin else Path(str(file)).read_text(encoding="utf-8")
    markers, _ = mk.scan(text)
    return {"markers": [{"line": m.line, "kind": m.kind, "value": m.value} for m in markers]}, mk.validate(text)
