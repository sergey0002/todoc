"""Inventory of the public Click command tree and the capability registry.

The registry is the single source of truth for command metadata (effect,
scope, supported formats, guidance profile) and for the canonical launch-key
names. Help text, agent discovery and the two-way contract tests all read from
here instead of re-deriving or hand-duplicating the contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Iterator

import click

from todoc.application.action_log import resolve_logging_config, update_call_options
from todoc.errors import EXIT_USAGE, TodocError
from todoc.output.envelope import Envelope, emit

# --- Capability metadata vocabulary -------------------------------------------

EFFECT_READ = "read"
EFFECT_WRITE = "write"
EFFECT_PREVIEW = "preview"

SCOPE_SINGLE_ROOT = "single-root"
SCOPE_MULTI_ROOT = "multi-root"
SCOPE_NO_ROOT = "no-root"

FORMATS_ALL = ("json", "table", "markdown")

#: Commands whose primary effect mutates the dataset (or its index/history).
_WRITE_COMMANDS = frozenset({
    "change apply", "change archive", "change open", "change revert",
    "docs edit", "docs flow render", "docs move", "docs mv", "docs new",
    "fix", "folderize", "history adopt", "history gc", "index rebuild", "interop export", "plan bind",
    "project add", "project focus", "project init", "project migrate-flat", "project remove", "project use",
    "queues create", "queues edit", "queues steps decide", "queues steps report", "queues steps retry",
    "queues types install", "flows types install", "flows clone",
    "records create", "records edit", "records undo-relation", "revert",
    "skills attach", "skills import", "state set", "state unset", "sync", "tag",
})

#: Commands that prepare/validate a plan or render without a side effect.
_PREVIEW_COMMANDS = frozenset({"change validate", "change verify"})

#: Commands that operate without a dataset root.
_NO_ROOT_COMMANDS = frozenset({"init"})


@dataclass(frozen=True)
class CommandMetadata:
    """Declarative capability metadata for one command."""

    effect: str
    scope: str
    formats: tuple[str, ...]
    guidance_profile: str
    next_actions: tuple[tuple[str, str], ...] = ()


def metadata_for(path: tuple[str, ...]) -> CommandMetadata:
    """Compute capability metadata for a command path from the registry tables."""
    name = " ".join(path)
    if name in _WRITE_COMMANDS:
        effect = EFFECT_WRITE
    elif name in _PREVIEW_COMMANDS:
        effect = EFFECT_PREVIEW
    else:
        effect = EFFECT_READ
    scope = SCOPE_NO_ROOT if name in _NO_ROOT_COMMANDS else SCOPE_SINGLE_ROOT
    guided = effect in (EFFECT_WRITE, EFFECT_PREVIEW)
    next_actions: tuple[tuple[str, str], ...] = (
        (("validate", "Проверить dataset после изменения"),) if guided else ()
    )
    return CommandMetadata(
        effect=effect,
        scope=scope,
        formats=FORMATS_ALL,
        guidance_profile="guided" if guided else "compact",
        next_actions=next_actions,
    )


# --- Canonical launch-key registry (stage 5, quiz decisions) -----------------

@dataclass(frozen=True)
class LaunchKey:
    """A launch option with its canonical name and any deprecated spellings."""

    canonical: str
    deprecated: tuple[str, ...] = ()
    note: str = ""


#: Top-level canonical launch keys.
CANONICAL_LAUNCH_KEYS: tuple[LaunchKey, ...] = (
    LaunchKey("--root", note="DATA_ROOT; repeatable"),
    LaunchKey("--output", note="json | table | markdown"),
    LaunchKey("--no-input", note="non-interactive mode"),
)

#: Option aliases: canonical name plus deprecated spellings (migration pending).
CANONICAL_OPTION_ALIASES: tuple[LaunchKey, ...] = (
    LaunchKey("--depth", ("--max-depth",), note="depth of printed trees"),
    LaunchKey("--dry-run", ("--preview",), note="show a plan without writing"),
    LaunchKey("--history-tag", ("--tag",), note="history tag for an operation"),
)

#: CAS (optimistic-concurrency) keys: one canonical, the rest deprecated.
CANONICAL_CAS_KEYS: tuple[LaunchKey, ...] = (
    LaunchKey("--if-hash", ("--if-plan-hash", "--expected-hash"),
              note="canonical CAS precondition"),
)

#: Overloaded ``--type`` split into explicit doc/entity types; ``--type`` is
#: the deprecated alias of both.
CANONICAL_TYPE_KEYS: tuple[LaunchKey, ...] = (
    LaunchKey("--doc-type", ("--type",), note="explicit document type"),
    LaunchKey("--entity-type", ("--type",), note="explicit entity type"),
)


def canonical_key(spelling: str) -> str | None:
    """Return the canonical spelling for a launch key, or None if unknown."""
    for group in (CANONICAL_LAUNCH_KEYS, CANONICAL_OPTION_ALIASES,
                  CANONICAL_CAS_KEYS, CANONICAL_TYPE_KEYS):
        for key in group:
            if spelling in (key.canonical, *key.deprecated):
                return key.canonical
    return None


def is_deprecated_spelling(spelling: str) -> bool:
    """True if the spelling is a deprecated alias of a canonical key."""
    for group in (CANONICAL_LAUNCH_KEYS, CANONICAL_OPTION_ALIASES,
                  CANONICAL_CAS_KEYS, CANONICAL_TYPE_KEYS):
        for key in group:
            if spelling in key.deprecated:
                return True
    return False


def global_log_options() -> tuple[click.Option, ...]:
    """Global operational logging flags shared by groups and leaf commands."""
    return (
        click.Option(
            ["--log-level"],
            type=str,
            default=None,
            metavar="off|error|warning|notice|all",
            help="Operational log level.",
        ),
        click.Option(
            ["--log-file"],
            type=str,
            default=None,
            help="Explicit JSONL path outside DATA_ROOT.",
        ),
        click.Option(
            ["--log-stderr"],
            is_flag=True,
            help="Mirror operational JSONL log line to stderr.",
        ),
        click.Option(
            ["--session-id"],
            type=str,
            default=None,
            help="Session correlation ID (or TODOC_SESSION_ID).",
        ),
    )


def candidate_roots_from_ctx(ctx: click.Context, preferences: dict) -> list[Path]:
    """Collect active DATA_ROOT candidates from current params, parent prefs, and ENV."""
    raw_roots = ctx.params.get("roots") or preferences.get("roots") or ()
    single_root = ctx.params.get("root")
    env_roots = os.environ.get("TODOC_ROOT") or ""
    candidates = (*raw_roots, single_root, *env_roots.split(os.pathsep))
    return [Path(str(item)) for item in candidates if item]


@dataclass(frozen=True)
class Parameter:
    name: str
    spellings: tuple[str, ...]
    type_name: str
    required: bool
    multiple: bool
    arity: int
    default: object

    @classmethod
    def from_click(cls, parameter: click.Parameter) -> Parameter:
        return cls(
            parameter.name or "",
            (*parameter.opts, *parameter.secondary_opts),
            parameter.type.name,
            parameter.required,
            parameter.multiple,
            parameter.nargs,
            parameter.default,
        )


@dataclass(frozen=True)
class CommandCapabilities:
    path: tuple[str, ...]
    parameters: tuple[Parameter, ...]
    group: bool
    metadata: CommandMetadata = field(default_factory=lambda: metadata_for(()))


def command_inventory(command: click.Command, path: tuple[str, ...] = ()) -> Iterator[CommandCapabilities]:
    """Describe command spellings, including groups and nested leaves."""
    is_group = isinstance(command, click.Group)
    yield CommandCapabilities(
        path,
        tuple(Parameter.from_click(p) for p in command.params),
        is_group,
        metadata_for(path),
    )
    if isinstance(command, click.Group):
        for name, child in sorted(command.commands.items()):
            yield from command_inventory(child, (*path, name))


def capability_registry(command: click.Command) -> list[CommandCapabilities]:
    """Full enriched inventory of the command tree (the capability registry)."""
    return list(command_inventory(command))


def group_discovery(group: click.Group, path: str) -> dict:
    """Return a bounded command menu from Click's public command definitions."""
    return {
        "meta": {"command": path, "scope": None},
        "executed": False,
        "result": {
            "commands": [
                {"name": name, "summary": (command.short_help or command.help or "").split("\n", 1)[0]}
                for name, command in sorted(group.commands.items()) if not command.hidden
            ]
        },
    }


def command_preferences(ctx: click.Context) -> dict:
    """Return the inherited preferences visible at this point in the command tree."""
    root = ctx.find_root()
    return {**root.params, **(ctx.obj or {})}


def resolved_output(ctx: click.Context) -> str:
    """Nearest parsed ``--output`` for this invocation; JSON when none was parsed.

    A leaf declares its own ``--output`` with a default, so its raw ``ctx.params``
    cannot distinguish an explicit value from that default. The parameter source
    does: an explicit command-line value wins, otherwise the nearest inherited
    preference applies.
    """
    source = ctx.get_parameter_source("output")
    if source is click.core.ParameterSource.COMMANDLINE:
        return ctx.params.get("output") or "json"
    return command_preferences(ctx).get("output") or "json"


class UnifiedCommand(click.Command):
    """Keep the command and renderer available to the application error boundary."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.params = list(self.params)
        if not any(param.name == "log_level" for param in self.params):
            self.params.extend(global_log_options())
        names = {param.name for param in self.params}
        if {"apply_", "if_hash"} <= names and "save_plan" not in names:
            self.params.append(click.Option(
                ["--save-plan"], default=None, metavar="FILE",
                help="Save this preview to FILE (outside the dataset); apply it later with "
                     "`todoc plan apply --plan-file FILE`."))

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        try:
            return super().parse_args(ctx, args)
        except click.MissingParameter:
            output = resolved_output(ctx)
            fields = [Parameter.from_click(item) for item in self.params if not getattr(item, "hidden", False)]
            response = Envelope.result({"command": command_name(ctx), "scope": None}, {
                "summary": (self.short_help or self.help or "").split("\n", 1)[0],
                "parameters": [{"name": item.name, "spellings": item.spellings, "type": item.type_name,
                                "required": item.required, "multiple": item.multiple, "arity": item.arity}
                               for item in fields],
            })
            response.data["executed"] = False
            emit(response, output)
            ctx.exit()

    def invoke(self, ctx: click.Context):
        preferences = command_preferences(ctx)
        leaf_level = ctx.params.pop("log_level", None)
        leaf_file = ctx.params.pop("log_file", None)
        leaf_stderr = bool(ctx.params.pop("log_stderr", False))
        leaf_session = ctx.params.pop("session_id", None)
        eff_level = leaf_level if leaf_level is not None else preferences.get("log_level")
        eff_file = leaf_file if leaf_file is not None else preferences.get("log_file")
        eff_stderr = leaf_stderr or bool(preferences.get("log_stderr"))
        eff_session = leaf_session if leaf_session is not None else preferences.get("session_id")
        if "output" in ctx.params and ctx.get_parameter_source("output") is click.core.ParameterSource.DEFAULT:
            preference = preferences.get("output")
            if preference is not None:
                ctx.params["output"] = preference
        if "no_input" in ctx.params and preferences.get("no_input"):
            ctx.params["no_input"] = True
        save_plan = ctx.params.pop("save_plan", None)
        save_token = None
        try:
            if save_plan is not None:
                if any(ctx.params.get(name) for name in ("apply_", "if_hash", "if_plan_hash", "expected_hash")):
                    raise TodocError("--save-plan saves a preview: drop --apply/--if-hash, then run "
                                     "`todoc plan apply --plan-file FILE`.", EXIT_USAGE, "usage.error")
                from todoc.application.action_log import current_call
                from todoc.output.saved_plan import request_save
                raw_argv = list(getattr(current_call(), "raw_argv", None) or [])
                save_token = request_save(save_plan, raw_argv, command_name(ctx))
            update_call_options(
                cli_level=eff_level,
                cli_file=eff_file,
                log_stderr=eff_stderr,
                cli_session_id=eff_session,
                command=command_name(ctx),
            )
            resolve_logging_config(
                cli_level=eff_level,
                cli_file=eff_file,
                log_stderr=eff_stderr,
                cli_session_id=eff_session,
                active_roots=candidate_roots_from_ctx(ctx, preferences),
            )
            return super().invoke(ctx)
        except TodocError as exc:
            exc.cli_context = ctx
            raise
        finally:
            if save_token is not None:
                from todoc.output.saved_plan import reset
                reset(save_token)


def command_name(ctx: click.Context) -> str:
    names = []
    current = ctx
    while current.parent is not None:
        names.append(current.info_name or current.command.name or "")
        current = current.parent
    return " ".join(reversed(names))
