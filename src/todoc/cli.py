"""Click CLI: thin input layer over application services (constitution §8)."""

from __future__ import annotations

import dataclasses
import difflib
import functools
import json
import os
import hashlib
import shutil
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Callable

import click

from todoc import __version__
from todoc.adapters.filesystem.ignore import SYSTEM_CONTROL_FILES, SYSTEM_RESERVED_DIRS
from todoc.adapters.filesystem.scanner import atomic_write, file_hash, is_within_root, read_verified_text
from todoc.application.policy import resolve_output_within
from todoc.application.visibility import (disabled_folders, disabled_mode, disabled_reason_for_path,
                                          disabled_reason_for_record, select)
from todoc.application.read import (LexicalRetriever, document_read_failures,
                                   fit_search_items, relations_tree_text)
from todoc.adapters.formats.jsonfmt import parse_json
from todoc.adapters.formats.markdown import parse_markdown, resolve_link_target
from todoc.composition import open_git
from todoc.application.history import (add_tag, blame as history_blame, diff_texts,
                                       history_unavailable_error, scope_diagnostics as history_scope_diagnostics,
                                       gc as history_gc_run,
                                       adopt as history_adopt_run,
                                       revert_warnings,
                                       log as history_log, resolve_rev,
                                       revert_plan, show as history_show)
from todoc.application.changes import (apply_change, archive_change, change_id_for,
                                       collect_deltas, list_change_entries, load_change,
                                       open_change, record_path, require_change_id, revert_change,
                                       validate_change, verify_change)
from todoc.application.flow_view import build_flow_view
from todoc.application.agent_flows import (AGENT_FLOW_TYPE, build_step, clone_record, declared_flows, find_node,
                                           format_cursor, matches_query, next_stack, parse_cursor, start_node,
                                           step_options, toc_row)
from todoc.application.interop import (anchor_for, flow_to_asl,
                                       related_flow_id, rule_to_dmn, terms_to_rasa)
from todoc.application.context import build_context
from todoc.application.documents import (FIELDS as DOCUMENT_LIST_FIELDS, within_any, folder_tree,
                                         folders_with_documents, list_documents, matching_documents,
                                         normalize_scope, tag_filter_terms,
                                         normalize_scopes, project_document,
                                         select_document_attributes, within_depth)
from todoc.application.paging import cursor_offset, next_page_cursor, page, selection_key
from todoc.application.portfolio import (ALL_PHASES, DEFAULT_TYPES as PORTFOLIO_TYPES,
                                         FIELDS as PORTFOLIO_FIELDS, REPORT_PHASES, build_plan_report,
                                         build_portfolio, coverage_is_empty, plan_report_candidates,
                                         wave_candidates, wave_cards_failing, wave_report)
from todoc.application.filters import (OPERATORS, SCOPES, compile_conditions, compile_expression,
                                       filter_file_expression, matches_conditions,
                                       matches_dir_types, matches_expression, matches_scope,
                                       parse_pipe_filter, resolve_archive_scope, split_values,
                                       tag_matches)
from todoc.application.query import (aggregate_records, build_tree, graph_neighbors, query_records,
                                     slice_relation_tree)
from todoc.application.folder_config import load_folder_configs, score_folder_configs
from todoc.application.action_log import (
    TRACE_ENTRY_FIELDS,
    apply_trace_clear,
    begin_call,
    current_call,
    finalize_call,
    log_file_for,
    plan_trace_clear,
    preparse_log_flags,
    read_trace_entries,
    resolve_logging_config,
    summarize_trace,
    suppress_current_file_log,
    update_call_options,
)
from todoc.application.state import get_var, load_state, set_var, unset_var
from todoc.application.migrate import apply_migration, plan_migration
from todoc.application.project_admin import (apply_project_init, plan_project_init, project_inventory,
                                             run_window_command, scope_summary)
from todoc.application.project_scope import (CORE_PROJECT, PROJECTS_DIR, EffectiveScope, armed_write_scope,
                                             check_write_paths, dataset_layout, group_by_project,
                                             namespace_record_id,
                                             new_record_project, parse_projects, place_in_project, project_of,
                                             project_rank, project_relative, resolve_new_path, resolve_scope,
                                             scope_allows, scope_meta)
from todoc.application.queue_reads import (HISTORY_FIELDS as QUEUE_HISTORY_FIELDS, LIST_FIELDS as QUEUE_LIST_FIELDS,
                                          QUEUE_EXTRA_FIELDS, QUEUE_FIELDS, STEP_EXTRA_FIELDS as QUEUE_STEP_EXTRA_FIELDS,
                                          STEP_FIELDS as QUEUE_STEP_FIELDS, STEP_READ_FIELDS as QUEUE_STEP_READ_FIELDS,
                                          explain_next, list_queues, load_view as load_queue_view, queue_history,
                                          queue_read, step_read, step_rows, validate_one)
from todoc.application.write_guard import guard_text_write, refuse_owned_record
from todoc.application.queues import (AGENT_FLOW_BUNDLE, QueueFailure, apply_queue_operation,
                                      apply_queue_type_install, plan_queue_operation, plan_queue_type_install)
from todoc.application.skills import (GUIDANCE_MODES, TreeRequest, apply_attach, apply_import, build_skills_tree,
                                     find_layered_skill, plan_attach, plan_import, profile_disabled_skill_dirs,
                                     project_vault, read_skill, render_tree_text, section_sort_key)
from todoc.application.plan_bind import plan_binding
from todoc.application.placement import CODE as PLACEMENT_CODE, allowed_doc_types as placement_allowed_doc_types
from todoc.application.context_pack import PURPOSES, build_pack, template_hints
from todoc.application.planning import CONTEXT_DOC_TYPE
from todoc.application.staleness import (anchors_for, check_all, code_drift, collect_owners, current_hashes,
                                         drifted_dependents, fragment_hash, plan_ack, plan_reanchor)
from todoc.application.temporal import InvalidInstant, timeline as build_timeline
from todoc.domain.models import WritePlan
from todoc.application.validator import (_basename_index, is_skill_source, _check_meta_fields, _doc_types_of,
                                         _entity_types_of, _load_schemas, _wikilink_candidates,
                                         skills_lint_diagnostics, stable_id, validate_tag_list)
from todoc.application.tags import (KINDS as TAG_KINDS, MODES as TAG_MODES, MirrorRecordError,
                                    TagTarget, plan_tag_write, plan_tags, resolve_tag_target, tag_catalog)
from todoc.application.sync import sync_files
from todoc.application.identity import DUPLICATE_OF_FIELD, find_identifier, identifier_value, identity_specs
from todoc.application.dedupe import (DEFAULT_LIMIT as DEDUPE_LIMIT, DEFAULT_MIN_SCORE as DEDUPE_MIN_SCORE,
                                      candidates as dedupe_candidates, fingerprint as dedupe_fingerprint,
                                      merge_note as dedupe_merge_note)
from todoc.application.move_rewrite import rewrite_links, set_metadata, wikilink_indexes
from todoc.domain.identity import IdentitySpec, slug_problem
from todoc.application.write import (apply_undo_relation, apply_write_plan, bump_front_matter_updated,
                                     create_record_plan, execute_metadata_patch,
                                     load_input_record, load_patch_file, plan_document_creation,
                                     plan_edit_ops, plan_undo_relation, rel_todoc,
                                     resolve_document_template, slugify, utc_date)
from todoc.config import build_type_scaffold, init_dataset
from todoc.errors import (EXIT_CONFLICT, EXIT_INCOMPLETE, EXIT_OPERATION, EXIT_USAGE, EXIT_VALIDATION,
                          AccessError, ConflictError, IncompleteError, TodocError, ValidationError)
from todoc.output.envelope import Envelope, emit as _emit_envelope
from todoc.output.guidance import guidance_for
from todoc.output.capabilities import (UnifiedCommand, candidate_roots_from_ctx, command_name,
                                       command_preferences, global_log_options, group_discovery,
                                       resolved_output)
from todoc.output.filter_options import AttributeFilterCommand
from todoc.output.views import mermaid_graph, project_fields, selected_fields
from todoc.service import DatasetContext, effective_dir_type, is_archived_path, resolve_roots, todoc_root_is_used
from todoc.typing_system.document_metadata import (SCHEMA_PATH, default_metadata_schema, load_metadata_schema,
                                                 metadata_errors)
from todoc.typing_system.descriptors import (FLOW_REF_RE, PROMPT_OPERATIONS, STATUS_BASIS_FIELD, descriptor_diagnostics,
                                             load_json_file, prompt_files, schema_file,
                                             template_file, terminal_statuses, type_kind_dir,
                                             validate_type_id_for_create)


def _cas_precondition(canonical: str | None, deprecated: str | None) -> str | None:
    """Resolve the canonical CAS key --if-hash with its deprecated aliases.

    ``--if-plan-hash`` and ``--expected-hash`` are deprecated spellings that
    migrate to ``--if-hash`` (Stage 16, item 16). Click emits a deprecation
    warning for the alias; this helper merges the values and rejects
    contradictory inputs.
    """
    if deprecated is None:
        return canonical
    if canonical is not None and canonical != deprecated:
        raise TodocError("--if-hash and the deprecated CAS spelling disagree.",
                         EXIT_USAGE, "usage.error")
    return deprecated


def _type_precondition(canonical, deprecated):
    """Resolve the canonical type key with its deprecated --type alias.

    ``--doc-type`` and ``--entity-type`` are the canonical spellings;
    ``--type`` is the deprecated alias (Stage 16, item 17). Click emits a
    deprecation warning for the alias; this helper merges the values and
    rejects contradictory inputs. Works for scalar strings and tuples.
    """
    if not deprecated:
        return canonical
    if canonical and canonical != deprecated:
        raise TodocError("--type and the canonical type spelling disagree.",
                         EXIT_USAGE, "usage.error")
    return canonical if canonical else deprecated


def _emit_result(data: dict[str, Any], output: str, diagnostics: list[dict[str, Any]], failed: bool) -> None:
    """Emit a dataset report with one diagnostics list and the matching exit code."""
    command = command_name(click.get_current_context())
    roots = [report["root"] for report in data["datasets"]]
    response = Envelope.result({"command": command, "scope": {"roots": roots}}, data, diagnostics=diagnostics)
    response.ok = not failed
    if diagnostics:
        first = diagnostics[0]
        if any(fix.get("autofixable") for fix in first.get("suggested_fixes", [])):
            response.next_actions = [
                {"argv": ["todoc", "fix", "--root", first["root"], "--diagnostic", first["id"], "--preview"],
                 "purpose": "Показать план исправления"}
            ]
        else:
            response.next_actions = [
                {"argv": ["todoc", *command.split(), "--help"], "purpose": "Посмотреть инструкции команды"}
            ]
    emit(response, output)
    if failed:
        raise click.exceptions.Exit(EXIT_VALIDATION)


def _scan_sources(ctx: DatasetContext):
    try:
        return ctx.scan_and_validate(ctx.scan(strict=True), write_cache=False)
    except OSError as exc:
        raise IncompleteError(f"Could not read dataset {ctx.root}: {exc}") from exc


SECTION_MAX_LINES = 40


def _effective_roots(roots: tuple[str, ...]) -> tuple[str, ...]:
    """Select the nearest explicit roots, respecting repeats at that level."""
    ctx = click.get_current_context(silent=True)
    return roots or (command_preferences(ctx).get("roots", ()) if ctx is not None else ())


def _contexts(roots: tuple[str, ...]) -> list[DatasetContext]:
    return [DatasetContext(r) for r in resolve_roots(_effective_roots(roots))]


def _root_argv(roots: tuple[str, ...]) -> list[str]:
    argv: list[str] = ["todoc"]
    for r in _effective_roots(roots):
        argv += ["--root", r]
    return argv


#: Ключ ``click.Context.meta`` с флагами скоупа проектов текущей команды.
_SCOPE_FLAGS_KEY = "todoc.scope_flags"
_SCOPE_FLAG_NAMES = ("scope_project", "scope_projects", "scope_all_projects", "scope_no_core")


_SCOPE_ARGV_FLAGS = frozenset({"--project", "--projects", "--all-projects", "--no-core"})
#: Help argv describe a command and read no data: the window would only be noise there.
_HELP_ARGV_FLAGS = frozenset({"--help", "--fields-help"})


def _scope_argv(flags: dict[str, Any]) -> list[str]:
    """Scope flags of the current call as argv (bug-next-actions-drop-project-scope: next_actions keep the window)."""
    argv: list[str] = []
    if flags.get("scope_project"):
        argv += ["--project", flags["scope_project"]]
    if flags.get("scope_projects"):
        argv += ["--projects", flags["scope_projects"]]
    if flags.get("scope_all_projects"):
        argv.append("--all-projects")
    if flags.get("scope_no_core"):
        argv.append("--no-core")
    return argv


def _accepts_scope(tokens: list[str]) -> bool:
    """Whether the leaf command named by ``tokens`` (options skipped) takes the scope flags."""
    command: click.Command = cli
    for token in tokens:
        if not isinstance(command, click.Group):
            break
        if token in command.commands:
            command = command.commands[token]
    return not isinstance(command, click.Group) and any(param.name == "scope_project" for param in command.params)


def _carry_scope(envelope: Envelope) -> None:
    """Append the call's scope flags to every scoped ``todoc …`` next action that has none."""
    context = click.get_current_context(silent=True)
    extra = _scope_argv((context.meta.get(_SCOPE_FLAGS_KEY) or {}) if context is not None else {})
    if not extra:
        return
    for action in envelope.next_actions or []:
        argv = action.get("argv")
        if (isinstance(argv, list) and argv[:1] == ["todoc"]
                and not (_SCOPE_ARGV_FLAGS | _HELP_ARGV_FLAGS).intersection(argv) and _accepts_scope(argv[1:])):
            action["argv"] = [*argv, *extra]


def emit(envelope: Envelope, output: str, out_path: str | None = None) -> None:
    """Emit an envelope; next actions inherit the project window of this call."""
    _carry_scope(envelope)
    _attach_disabled_warnings(envelope)
    _emit_envelope(envelope, output, out_path)


def scope_options(fn):
    """Сквозные флаги скоупа проектов (план multi-project, задача 9; §4.1 E).

    Добавляет ``--project``, ``--projects``, ``--all-projects`` и ``--no-core`` и
    снимает их значения в ``click.Context.meta`` до вызова команды, поэтому
    сигнатуры команд не растут. Скоуп считается для каждого ``DatasetContext``
    отдельно (:func:`_scope`); плоский датасет флаги игнорирует.
    """
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        flags = {name: kwargs.pop(name) for name in _SCOPE_FLAG_NAMES}
        click.get_current_context().meta[_SCOPE_FLAGS_KEY] = flags
        with armed_write_scope(_write_window(kwargs.get("roots") or (), flags)):
            return fn(*args, **kwargs)

    # Click печатает параметры в обратном порядке списка: флаги скоупа идут после своих опций команды.
    wrapper.__click_params__ = [  # type: ignore[attr-defined]
        click.Option(["--no-core", "scope_no_core"], is_flag=True,
                     help="Do not join the core project implicitly."),
        click.Option(["--all-projects", "scope_all_projects"], is_flag=True,
                     help="Read every project (read-only window)."),
        click.Option(["--projects", "scope_projects"], default=None,
                     help="Active projects separated by |; the first non-core one is the focus."),
        click.Option(["--project", "scope_project"], default=None,
                     help="Focus project for this call (overrides TODOC_PROJECT and state)."),
        *getattr(fn, "__click_params__", []),
    ]
    return wrapper


_DISABLED_MODE_KEY = "todoc.disabled_mode"
_DISABLED_WARNINGS_KEY = "todoc.disabled_warnings"


def _attach_disabled_warnings(envelope: Envelope) -> None:
    """Add profile warnings gathered by the visibility helpers to the emitted envelope."""
    context = click.get_current_context(silent=True)
    pending = context.meta.get(_DISABLED_WARNINGS_KEY) if context is not None else None
    if not pending:
        return
    seen = {(item.get("code"), item.get("path"), item.get("message")) for item in envelope.diagnostics}
    for warning in pending:
        key = (warning.get("code"), warning.get("path"), warning.get("message"))
        if key in seen:
            continue
        envelope.diagnostics.append(warning)
        seen.add(key)


def disabled_options(fn):
    """Флаги показа выключенного (план toggleable-rules, §4.1–4.2).

    ``--include-disabled`` показывает выключенное с пометкой, ``--disabled-only`` —
    только его; вместе — ``usage.error``. Режим (``hide``/``include``/``only``)
    кладётся в ``click.Context.meta`` и читается :func:`_disabled_mode`.
    """
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        include, only = kwargs.pop("include_disabled"), kwargs.pop("disabled_only")
        if include and only:
            raise click.UsageError("--include-disabled and --disabled-only are mutually exclusive.")
        click.get_current_context().meta[_DISABLED_MODE_KEY] = disabled_mode(include, only)
        return fn(*args, **kwargs)

    wrapper.__click_params__ = [  # type: ignore[attr-defined]
        click.Option(["--disabled-only", "disabled_only"], is_flag=True,
                     help="Only disabled items (mute !, folder enabled: false, skill-manager profile, toggle field)."),
        click.Option(["--include-disabled", "include_disabled"], is_flag=True,
                     help="Also show disabled items, marked disabled: true with disabled_by."),
        *getattr(fn, "__click_params__", []),
    ]
    return wrapper


def _disabled_mode() -> str:
    return str(click.get_current_context().meta.get(_DISABLED_MODE_KEY, "hide"))


_MARK_FIELDS = ("disabled", "disabled_by")


def _disabled_skill_vaults(ctx: DatasetContext) -> list[str]:
    """Existing skills vaults of the dataset (flat roots and projects' harness/skills)."""
    vaults: list[str] = []
    for name in ("skills", "skill"):
        if (ctx.root / name).is_dir():
            vaults.append(name)
    container = ctx.root / PROJECTS_DIR
    if container.is_dir():
        for child in sorted(container.iterdir(), key=lambda item: item.name):
            if child.is_dir() and (child / "harness" / "skills").is_dir():
                vaults.append(project_vault(child.name))
    return list(dict.fromkeys(vaults))


def _remember_disabled_warnings(warnings: list[dict[str, Any]]) -> None:
    context = click.get_current_context(silent=True)
    if context is None or not warnings:
        return
    bucket = context.meta.setdefault(_DISABLED_WARNINGS_KEY, [])
    seen = {(item.get("code"), item.get("path"), item.get("message")) for item in bucket}
    for warning in warnings:
        key = (warning.get("code"), warning.get("path"), warning.get("message"))
        if key not in seen:
            bucket.append(warning)
            seen.add(key)


def _disabled_sets(ctx: DatasetContext) -> tuple[set[str], set[str], list[dict[str, Any]]]:
    """Disabled folders, profile-disabled skill dirs and profile warnings, cached per context."""
    cached = getattr(ctx, "_todoc_disabled_sets", None)
    if cached is None:
        folders = disabled_folders(load_folder_configs(ctx.root, ignore_matcher=ctx.ignore_matcher)[0])
        skill_dirs, warnings = profile_disabled_skill_dirs(
            ctx.root, _disabled_skill_vaults(ctx), ignore_matcher=ctx.ignore_matcher)
        cached = (folders, skill_dirs, warnings)
        setattr(ctx, "_todoc_disabled_sets", cached)
    _remember_disabled_warnings(cached[2])
    return cached


def _disabled_reason(ctx: DatasetContext) -> Callable[[str], str | None]:
    """Path → why it is disabled: ``!``-mute, ``enabled: false`` folder or skill-manager profile."""
    folders, skill_dirs, _warnings = _disabled_sets(ctx)
    return lambda path: disabled_reason_for_path(path, disabled_folders=folders, disabled_skill_dirs=skill_dirs)


def _record_disabled_reason(ctx: DatasetContext) -> Callable[[dict[str, Any]], str | None]:
    """Index record → why it is disabled: path marks, then the type's ``toggle_field``."""
    folders, skill_dirs, _warnings = _disabled_sets(ctx)
    types = ctx.registry_types.entity_types
    return lambda record: disabled_reason_for_record(record, types.get(str(record.get("entity_type"))),
                                                     disabled_folders=folders, disabled_skill_dirs=skill_dirs)


def _write_window(roots: tuple[str, ...], flags: dict[str, Any]) -> Any:
    """Lazy write window of a scoped command (§4.1 G): resolved on the first guarded write.

    ``core`` named in ``--project``/``--projects`` is an explicit opt-in to change it.
    """
    cache: list[tuple[EffectiveScope, bool]] = []

    def resolve() -> tuple[EffectiveScope, bool]:
        if not cache:
            ctx = DatasetContext(resolve_roots(_effective_roots(roots))[0])
            named = parse_projects("|".join(flags[key] for key in ("scope_project", "scope_projects") if flags[key]))
            cache.append((_scope(ctx), CORE_PROJECT in named))
        return cache[0]

    return resolve


def _scope(ctx: DatasetContext) -> EffectiveScope:
    """Effective project window of one dataset: flags → env → state → default."""
    flags = click.get_current_context().meta.get(_SCOPE_FLAGS_KEY) or {}
    return resolve_scope(ctx.root, ctx.dataset_id, project=flags.get("scope_project"),
                         projects=flags.get("scope_projects"),
                         all_projects=bool(flags.get("scope_all_projects")),
                         no_core=bool(flags.get("scope_no_core")), env=os.environ, dataset=ctx.dataset)


def _scope_meta(scope: EffectiveScope) -> dict[str, Any]:
    """Fields added to ``meta.scope``: none for a flat dataset (its output does not change)."""
    return scope_meta(scope) if scope.layout == "projects" else {}


def _scope_selection(scope: EffectiveScope) -> list[Any]:
    """Cursor slice of the scope: a cursor of one window is never accepted by another."""
    return ["scope", scope.focus_project, list(scope.active_projects), scope.all_projects]


def _scoped_within(ctx: DatasetContext, scope: EffectiveScope, within_paths: tuple[str, ...], *,
                   existing_only: bool = False) -> tuple[str, ...]:
    """``--within`` in a ``projects`` dataset (plan multi-project §4.1 I).

    ``projects/<slug>/…`` must name an active project (``project.out_of_scope``);
    a value without the ``projects/`` prefix expands to ``projects/<p>/<value>``
    for every active project. ``existing_only`` keeps only expansions that are
    folders; when none is, ``usage.path_not_found`` names the original value.
    A flat dataset gets its paths back unchanged.
    """
    if scope.layout != "projects":
        return within_paths
    out: list[str] = []
    for within in within_paths:
        slug = project_of(within)
        if within in ("", ".", PROJECTS_DIR):
            out.append(within)
        elif slug is not None:
            if not scope_allows(scope, slug):
                raise AccessError(f"Project {slug!r} is outside the active scope "
                                  f"(todoc project add {slug}).", "project.out_of_scope")
            out.append(within)
        else:
            expanded = [f"{PROJECTS_DIR}/{active}/{within}" for active in scope.active_projects]
            if existing_only:
                expanded = [path for path in expanded if (ctx.root / path).is_dir()]
                if not expanded:
                    raise TodocError(f"Path not found in active projects: {within}", EXIT_USAGE,
                                     "usage.path_not_found")
            out.extend(expanded)
    return tuple(dict.fromkeys(out))


def _records_within(ctx: DatasetContext, scope: EffectiveScope, within: str | None, archive_scope: str | None,
                    explicit: bool) -> tuple[tuple[str, ...] | None, str | None]:
    """``records list|query --within``: subtree paths and the archive scope they allow (plan folderize, task 1).

    Like ``docs search``: a folder inside an archive needs an explicit ``--scope``;
    in a ``projects`` dataset the path is project-relative (``_scoped_within``).
    """
    if within is None:
        return None, archive_scope
    paths = _scoped_within(ctx, scope, normalize_scopes(within))
    folders = ctx.read_index(sections=("folders",))["folders"]
    effective = resolve_archive_scope(archive_scope if explicit else None, explicit_scope=explicit,
                                      within_paths=paths, folder_types={f["path"]: f["dir_type"] for f in folders})
    return paths, effective


def _in_scope(scope: EffectiveScope, rel_path: str) -> bool:
    """Is a dataset path visible in the scope? Always for a flat dataset."""
    return scope.layout != "projects" or scope_allows(scope, project_of(rel_path))


def _ensure_in_scope(scope: EffectiveScope, rel_path: str) -> None:
    """Point reads (``docs read``, ``records read``): refuse a path of a closed project."""
    if not _in_scope(scope, rel_path):
        owner = project_of(rel_path)
        raise AccessError(f"{rel_path} belongs to project {owner!r} outside the active scope "
                          f"(todoc project add {owner}).", "project.out_of_scope")


def _closed_project_hint(roots: tuple[str, ...], slug: str | None) -> list[dict[str, Any]]:
    """``next_actions`` when an empty scoped answer has matches in a closed project."""
    if slug is None:
        return []
    return [{"argv": _root_argv(roots) + ["project", "add", slug],
             "purpose": f"Совпадения есть в закрытом проекте {slug}: подключить его (превью)"}]


def _record_schema(ctx: "DatasetContext", entity_type: str) -> dict[str, Any] | None:
    """The entity type's JSON Schema, when it has one, from that type's own folder."""
    loaded = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset,
                           "entity_type", _entity_types_of).get(entity_type)
    return loaded[0] if loaded else None




def _parse_offset(cursor: str | None) -> int:
    """Opaque-but-validated cursor: an integer offset, never a Python traceback."""
    if cursor is None or cursor == "":
        return 0
    try:
        offset = int(cursor)
    except ValueError as exc:
        raise ValidationError(f"Invalid --cursor: {cursor!r} (expected a non-negative integer)",
                              "usage.invalid_cursor") from exc
    if offset < 0:
        raise ValidationError(f"Invalid --cursor: {cursor!r} (expected a non-negative integer)",
                              "usage.invalid_cursor")
    return offset




class DiscoverableGroup(click.Group):
    group_class = type

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("invoke_without_command", True)
        super().__init__(*args, **kwargs)
        if not any(param.name == "roots" for param in self.params):
            self.params.extend((
                click.Option(["--root", "roots"], multiple=True, help="Dataset root (repeatable)."),
                click.Option(["--output"], type=click.Choice(["json", "table", "markdown"])),
                click.Option(["--no-input"], is_flag=True),
                *global_log_options(),
            ))

    def main(self, args=None, prog_name=None, complete_var=None, standalone_mode=True,
             windows_expand_args=True, **extra):
        if current_call() is not None:
            return super().main(
                args=args, prog_name=prog_name, complete_var=complete_var,
                standalone_mode=standalone_mode, windows_expand_args=windows_expand_args, **extra,
            )
        raw_argv = list(sys.argv[1:] if args is None else args)
        trace, token = begin_call(raw_argv, default_level="off", **preparse_log_flags(raw_argv))
        exit_code = 0
        try:
            result = super().main(
                args=args, prog_name=prog_name, complete_var=complete_var,
                standalone_mode=standalone_mode, windows_expand_args=windows_expand_args, **extra,
            )
            if isinstance(result, int):
                exit_code = result
            return result
        except SystemExit as exc:
            exit_code = exc.code if isinstance(exc.code, int) else 1
            raise
        except (TodocError, click.ClickException) as exc:
            exit_code = exc.exit_code
            raise
        finally:
            finalize_call(trace, token, exit_code=exit_code)

    def invoke(self, ctx: click.Context):
        if ctx.parent is None:
            return super().invoke(ctx)
        ctx.obj = command_preferences(ctx.parent)
        for name in ("roots", "output", "no_input", "log_level", "log_file", "log_stderr", "session_id"):
            value = ctx.params.pop(name)
            if value:
                ctx.obj[name] = value
        try:
            update_call_options(
                cli_level=ctx.obj.get("log_level"),
                cli_file=ctx.obj.get("log_file"),
                log_stderr=bool(ctx.obj.get("log_stderr")),
                cli_session_id=ctx.obj.get("session_id"),
                command=command_name(ctx),
            )
            resolve_logging_config(
                cli_level=ctx.obj.get("log_level"),
                cli_file=ctx.obj.get("log_file"),
                log_stderr=bool(ctx.obj.get("log_stderr")),
                cli_session_id=ctx.obj.get("session_id"),
                active_roots=candidate_roots_from_ctx(ctx, ctx.obj),
            )
        except TodocError as exc:
            exc.cli_context = ctx
            raise
        result = super().invoke(ctx)
        if ctx.invoked_subcommand is None:
            _emit_group_discovery(self, ctx, ctx.obj["output"])
        return result


def _emit_group_discovery(group: click.Group, ctx: click.Context, output: str) -> None:
    names = []
    while ctx.parent is not None:
        names.append(ctx.info_name or "")
        ctx = ctx.parent
    name = " ".join(reversed(names)) or "todoc"
    emit(Envelope(
        True, group_discovery(group, name), schema_version=2,
        guidance={"profile": "ru", "mode": "compact", "items": []},
    ), output)


@click.group(cls=DiscoverableGroup, invoke_without_command=True)
@click.option("--root", "roots", multiple=True, help="DATA_ROOT (repeatable). Or set TODOC_ROOT.")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True, help="Non-interactive mode (never prompts).")
@click.option("--log-level", type=str, default=None, metavar="off|error|warning|notice|all",
              help="Operational log level.")
@click.option("--log-file", type=str, default=None, help="Explicit JSONL path outside DATA_ROOT.")
@click.option("--log-stderr", is_flag=True, help="Mirror operational JSONL log line to stderr.")
@click.option("--session-id", type=str, default=None, help="Session correlation ID (or TODOC_SESSION_ID).")
@click.version_option(__version__, prog_name="todoc")
@click.pass_context
def cli(ctx: click.Context, roots: tuple[str, ...], output: str, no_input: bool,
        log_level: str | None, log_file: str | None, log_stderr: bool, session_id: str | None) -> None:
    """todoc — portable typed knowledge substrate (validator + bounded search/read)."""
    ctx.ensure_object(dict)
    ctx.obj["roots"] = roots
    ctx.obj["output"] = output
    ctx.obj["no_input"] = no_input
    ctx.obj["log_level"] = log_level
    ctx.obj["log_file"] = log_file
    ctx.obj["log_stderr"] = log_stderr
    ctx.obj["session_id"] = session_id
    try:
        update_call_options(
            cli_level=log_level,
            cli_file=log_file,
            log_stderr=log_stderr,
            cli_session_id=session_id,
        )
        resolve_logging_config(
            cli_level=log_level,
            cli_file=log_file,
            log_stderr=log_stderr,
            cli_session_id=session_id,
            active_roots=candidate_roots_from_ctx(ctx, ctx.obj),
        )
    except TodocError as exc:
        exc.cli_context = ctx
        raise
    if ctx.invoked_subcommand is None:
        _emit_group_discovery(cli, ctx, output)


@cli.command(cls=UnifiedCommand)
@click.option("--root", "root", required=True, help="DATA_ROOT to initialize.")
@click.option("--dataset-id", default=None,
              help="Идентификатор датасета. По умолчанию случаен; явное значение делает "
                   "демо-датасет и фикстуры воспроизводимыми.")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--document-metadata", is_flag=True, help="Install the shared schema for managed documents.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def init(root: str, dataset_id: str | None, output: str, no_input: bool, document_metadata: bool,
         preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Create portable .todoc/ control files (never scans/moves user data)."""
    _check_action_flags(preview, apply_)
    target = Path(root).resolve()
    control = target / ".todoc"
    if control.is_symlink():
        raise AccessError(f"Dataset control path is a symlink: {control}", "access.outside_data_root")
    if document_metadata and (target / SCHEMA_PATH).exists():
        raise ValidationError(f"Metadata schema already exists at {target / SCHEMA_PATH}", "metadata.schema_exists")
    if (control / "dataset.json").is_file():
        raise ValidationError(f"Dataset already initialized at {target}", "config.already_initialized")
    if dataset_id is not None:
        dataset_id = dataset_id.strip()
        if not dataset_id:
            raise ValidationError("dataset_id must be a non-empty string", "config.invalid_schema")
    plan_hash = selection_key([str(target), dataset_id, document_metadata])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The initialization plan is stale.", "write.hash_mismatch")
    if apply_:
        dataset_id = init_dataset(target, dataset_id, document_metadata=document_metadata)["dataset_id"]
    emit(Envelope.result({"command": "init", "scope": {"root": str(target)}},
                         {"dataset_id": dataset_id, "root": str(target), "path": ".todoc/",
                          "created": ".todoc/" if apply_ else None, "applied": apply_,
                          "document_metadata": document_metadata, "plan_hash": plan_hash}), output)


@cli.command("check-config", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def check_config(roots: tuple[str, ...], output: str, no_input: bool) -> None:
    """Validate dataset configs before use.

    Reports unknown descriptor fields, malformed structure rules and declared
    template/prompt files that are missing on disk — a config that silently accepts
    a rule it never enforces is worse than one that refuses it.
    """
    results = []
    collected: list[dict[str, Any]] = []
    failed = False
    for ctx in _contexts(roots):
        load_metadata_schema(ctx.root)
        findings: list[dict[str, Any]] = []
        for kind, store in (("dir_type", ctx.registry_types.dir_types), ("doc_type", ctx.registry_types.doc_types),
                            ("entity_type", ctx.registry_types.entity_types),
                            ("relation_type", ctx.registry_types.relation_types)):
            for type_id in sorted(store):
                actual_dir = ctx.registry_types.dir_names.get((kind, type_id), type_id)
                rel = f".todoc/{type_kind_dir(ctx.dataset, kind)}/{actual_dir}/type.json"
                for item in descriptor_diagnostics(ctx.root, ctx.dataset, kind, store[type_id], rel,
                                                   dir_name=actual_dir):
                    findings.append({
                        "dataset_id": ctx.dataset_id, "root": str(ctx.root), "id": stable_id(rel, item["code"], item["message"]),
                        "code": item["code"], "severity": item.get("severity", "error"),
                        "path": item["path"], "location": {},
                        "evidence": f"type_id: {type_id}", "message": item["message"],
                        "suggested_fixes": [
                            {"kind": "manual", "replacement": fix, "basis": "type-naming",
                             "autofixable": False, "requires_review": True}
                            for fix in item.get("suggested_fixes", [])
                        ],
                    })
        collected.extend(findings)
        errors = [item for item in findings if item["severity"] == "error"]
        if errors:
            failed = True
        results.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root), "ok": not errors,
                        "warnings": len(findings) - len(errors),
                        "dir_types": len(ctx.registry_types.dir_types),
                        "doc_types": len(ctx.registry_types.doc_types),
                        "entity_types": len(ctx.registry_types.entity_types),
                        "relation_types": len(ctx.registry_types.relation_types),
                        "issues": len(findings)})
    _emit_result({"datasets": results}, output, collected, failed)


@cli.command("check", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--strict", is_flag=True, help="Warnings become failures.")
def check(roots: tuple[str, ...], output: str, no_input: bool, strict: bool) -> None:
    """Short health summary + general diagnostics (multi-root isolated)."""
    reports = []
    collected: list[dict[str, Any]] = []
    has_error = False
    for ctx in _contexts(roots):
        _folders, documents, _records, _relations, diagnostics = _scan_sources(ctx)
        errors = sum(1 for d in diagnostics if d.get("severity") == "error")
        warnings = sum(1 for d in diagnostics if d.get("severity") == "warning")
        bad = bool(errors or (strict and warnings))
        has_error |= bad
        reports.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root), "documents": len(documents), "errors": errors,
                        "warnings": warnings, "status": "issues_found" if bad else "ok"})
        collected.extend({**item, "root": str(ctx.root)} for item in diagnostics)
    _emit_result({"datasets": reports}, output, collected, has_error)


@cli.command("scan", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def scan(roots: tuple[str, ...], output: str, no_input: bool) -> None:
    """Deterministic traversal without writing indexes."""
    results = []
    for ctx in _contexts(roots):
        folders, documents, _r, _rel, diagnostics = _scan_sources(ctx)
        results.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root), "folders": len(folders), "documents": len(documents),
                        "diagnostics": len(diagnostics)})
    _emit_result({"datasets": results}, output, [], False)


@cli.command("validate", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--all", "all_", is_flag=True)
@click.option("--lint", is_flag=True, help="Add skill quality warnings (skills.lint_*) of the skills vaults.")
def validate(roots: tuple[str, ...], output: str, no_input: bool, all_: bool, lint: bool) -> None:
    """Detailed file/rule/location report."""
    reports = []
    collected: list[dict[str, Any]] = []
    has_error = False
    for ctx in _contexts(roots):
        _f, documents, _r, _rel, diagnostics = _scan_sources(ctx)
        if lint:
            diagnostics = [*diagnostics, *skills_lint_diagnostics(ctx.dataset_id, ctx.root,
                                                                  ignore_matcher=ctx.ignore_matcher)]
        errors = [d for d in diagnostics if d.get("severity") == "error"]
        if errors:
            has_error = True
        reports.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root), "documents": len(documents), "diagnostic_count": len(diagnostics)})
        collected.extend({**item, "root": str(ctx.root)} for item in diagnostics)
    _emit_result({"datasets": reports}, output, collected, has_error)


@cli.group()
@click.pass_context
def index(ctx: click.Context) -> None:
    """Index status/rebuild (derived, rebuildable)."""


@index.command("status", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def index_status(roots: tuple[str, ...], output: str, no_input: bool) -> None:
    results = []
    for ctx in _contexts(roots):
        snapshot = ctx.index_status()
        meta = snapshot.meta or {}
        results.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root),
                        "generation_id": meta.get("generation_id"), "current": snapshot.state == "valid",
                        "state": snapshot.state, "freshness": None, "corpus_digest": meta.get("corpus_digest"),
                        "created_at": meta.get("created_at")})
    _emit_result({"datasets": results}, output, [], False)


@index.command("rebuild", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--force", is_flag=True, help="Recompute even when the corpus digest is unchanged.")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
def index_rebuild(roots: tuple[str, ...], force: bool, output: str, no_input: bool,
                  preview: bool, apply_: bool) -> None:
    """Preview or publish a rebuilt index."""
    _check_action_flags(preview, apply_)
    results = []
    for ctx in _contexts(roots):
        if apply_:
            report = ctx.rebuild_index(force=force)
        else:
            snapshot = ctx.read_index(sections=("records",))
            report = {"documents": len(snapshot["documents"]), "records": len(snapshot["records"]),
                      "corpus_digest": snapshot["corpus_digest"], "force": force}
        results.append({"dataset_id": ctx.dataset_id, **report, "root": str(ctx.root), "applied": apply_})
    _emit_result({"datasets": results}, output, [], False)


@cli.group()
def skills() -> None:
    """Skills vault (open Agent Skills standard): tree/read/attach/import."""


@skills.command("tree", cls=UnifiedCommand)
@scope_options
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--vault", default="skills", show_default=True, help="Vault dir relative to DATA_ROOT.")
@click.option("--within", default=None, help="Срез раздела: префикс пути секции (напр. coding/git).")
@click.option("--query", default=None, help="Lowercase-подстрока по name+description+пути (кириллица работает).")
@click.option("--all", "show_all", is_flag=True, help="Deprecated alias for --include-disabled (also muted ! folders).")
@click.option("--limit", type=click.IntRange(1, 1000), default=100, show_default=True, help="Bounded output (P7).")
@click.option("--max-depth", "--depth", type=click.IntRange(min=0), default=6, show_default=True, help="Глубина печатаемого дерева.")
@click.option("--view", default="tree", show_default=True)
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--cursor")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def skills_tree(roots: tuple[str, ...], vault: str, within: str | None, query: str | None,
                show_all: bool, limit: int, max_depth: int, view: str, include: str | None,
                exclude: str | None, cursor: str | None, output: str, no_input: bool) -> None:
    """Оглавление хранилища скилов на лету (live-scan, без индекса — P1)."""
    mode = _disabled_mode()
    if show_all:
        if mode == "only":
            raise click.UsageError("--all and --disabled-only are mutually exclusive.")
        mode = "include"
    meta = _collection_meta("skills tree", view)
    actual_view = view if view in ("tree", "flat") else "tree"
    meta["actual_view"] = actual_view
    fields = selected_fields(
        ("id", "path", "name", "section", "description", "muted", "refs", "scripts", "assets",
         "project", "shadowed_by", *_MARK_FIELDS),
        include, exclude, structural=("id", "path"),
    )
    ctx = _single_context(roots, "skills")
    layered = _skill_layers(ctx)
    if layered is None:
        fields = tuple(field for field in fields if field not in ("project", "shadowed_by"))
    _, tree = build_skills_tree(ctx, TreeRequest(vault, within or ".", query, show_all, max_depth, layered,
                                                 disabled_mode=mode))
    scope = normalize_scope(within or ".")
    meta["scope"] = {"dataset_id": ctx.dataset_id, "vault": vault, "within": scope}
    if layered is not None:
        meta["scope"].update(_scope_meta(layered), vault=None,
                             layers=[project_vault(slug) for slug in layered.active_projects])
    meta.update(disabled_mode=mode, hidden_disabled=tree.hidden_disabled)
    if tree.large_vault:  # порог идеи: живой скан всегда, предупреждение вместо индекса
        sys.stderr.write(f"warning: {tree.counts['skills']} skills in vault — live scan may be slow\n")
    items, section_meta = tree.items, tree.section_meta
    cascade, collapsed = tree.cascade, tree.collapsed
    if tree.lost_source:
        emit(Envelope.collection(meta, [], diagnostics=tree.lost_source), output)
        raise click.exceptions.Exit(EXIT_INCOMPLETE)
    rows, next_cursor = page(
        items, [2, "skills tree", ctx.dataset_id, vault, scope, query, show_all, max_depth, mode,
                items, section_meta, *([_scope_selection(layered)] if layered is not None else [])], limit, cursor,
    )
    truncated = next_cursor is not None
    meta.update(complete=True, total=len(items), returned=len(rows),
                truncated=truncated, next_cursor=next_cursor, max_depth=max_depth)
    projected = [project_fields(item, fields + _MARK_FIELDS) for item in rows]
    visible_paths = {item["path"] for item in rows} | (collapsed - {scope})
    visible_section_meta = {
        path: value for path, value in section_meta.items()
        if path in visible_paths or any(found.startswith(path + "/") for found in visible_paths)
    }
    data = {
        "dataset_id": ctx.dataset_id,
        "vault": vault,
        "counts": tree.counts,
        "section_meta": visible_section_meta,
        "truncated": truncated,
    }
    if actual_view == "flat":
        data["items"] = projected
    else:
        data["skills"] = projected
        skill_paths = {item["path"] for item in projected}
        folder_rows = [{"id": f"folder:{path}", "path": path, "kind": "folder",
                        "title": PurePosixPath(path).name, **visible_section_meta.get(path, {})}
                       for path in sorted(collapsed - {scope} - skill_paths)]
        data["root"] = folder_tree(
            scope, [{**item, "kind": "skill"} for item in projected] + folder_rows,
            folder_metadata=visible_section_meta,
        )
        _annotate_folds(data["root"], cascade, collapsed)
        if output != "json":
            data["tree_text"] = render_tree_text(rows, data["counts"], truncated, visible_section_meta,
                                                 fields + _MARK_FIELDS, cascade=cascade, collapsed=collapsed)
    diagnostics = tree.config_diags + tree.warnings
    if actual_view != view:
        diagnostics.append({"code": "view.fallback", "severity": "info", "path": "",
                            "message": f"Requested view {view!r}; returned {actual_view!r}."})
    response = Envelope.result(meta, data, diagnostics=diagnostics)
    vault_argv = [] if vault == "skills" else ["--vault", vault]
    expand = sorted(collapsed, key=lambda path: section_sort_key(path, section_meta))[:5]
    actions = [{"argv": _root_argv(roots) + ["skills", "tree", *vault_argv, "--within", path, "--depth", "1"],
                "purpose": "Развернуть раздел"} for path in expand]
    if rows:
        read_vault = [] if layered is not None else ["--vault", vault]
        actions.append(
            {"argv": _root_argv(roots) + ["skills", "read", *read_vault, "--path", rows[0]["path"]],
             "purpose": "Прочитать SKILL.md выбранного скила"})
    if actions:
        response.next_actions = actions
    emit(response, output)


def _skill_layers(ctx: DatasetContext) -> EffectiveScope | None:
    """Scope for project skill layers: a projects dataset with the default ``--vault`` (task 15)."""
    if click.get_current_context().get_parameter_source("vault") != click.core.ParameterSource.DEFAULT:
        return None
    scope = _scope(ctx)
    return scope if scope.layout == "projects" else None


def _annotate_folds(node: dict[str, Any], cascade: dict[str, int], collapsed: set[str]) -> None:
    """Аддитивно: папкам дерева — ``count`` (каскадный по срезу) и ``collapsed``."""
    if node["kind"] == "folder":
        node["count"] = cascade.get(node["path"], 0)
        node["collapsed"] = node["path"] in collapsed
    for child in node["children"]:
        _annotate_folds(child, cascade, collapsed)


@skills.command("read", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--vault", default="skills", show_default=True)
@click.option("--path", "p", help="Skill folder or relative path to SKILL.md.")
@click.option("--line-range", help="Inclusive line range A-B.")
@click.option("--budget", type=click.IntRange(min=1), default=4000,
              help="Maximum Unicode characters of skill content.", show_default=True)
@click.option("--mode", type=click.Choice(GUIDANCE_MODES), default=None,
              help="guided appends references/worked-example.md; auto|compact read SKILL.md only "
                   "(default: state agent.guidance_mode, else auto).")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
def skills_read(roots: tuple[str, ...], vault: str, p: str | None, line_range: str | None,
                budget: int, mode: str | None, output: str, no_input: bool) -> None:
    """Read one bounded skill source and its metadata."""
    meta = {"command": "skills read", "scope": None}
    if p is None:
        emit(Envelope(True, {"meta": meta, "executed": False, "result": {"input": "Pass --path."}},
                      schema_version=2, guidance=guidance_for([])), output)
        return
    ctx = _single_context(roots, "skills")
    vault = normalize_scope(vault)
    layered = _skill_layers(ctx)
    extra: dict[str, Any] = {}
    if layered is not None:  # задача 15: скил ищется по слоям активных проектов
        if project_of(normalize_scope(p)) is not None:
            _ensure_in_scope(layered, normalize_scope(p))
        layer = find_layered_skill(ctx, layered, p)
        if layer is None:
            raise TodocError(f"Skill not found in active projects: {p}", EXIT_OPERATION, "skills.not_found")
        vault, p = layer.vault, layer.skill.path[len(layer.vault) + 1:]
        extra = {"project": layer.project}
    mode = mode or get_var(ctx.dataset_id, "agent.guidance_mode") or "auto"
    skill = read_skill(ctx, vault=vault, path=p, line_range=line_range, budget=budget, guided=mode == "guided")
    shown_path = f"{vault}/{skill.skill_md}" if layered is not None else skill.skill_md
    meta["scope"] = {"dataset_id": ctx.dataset_id, "vault": vault, "path": shown_path,
                     **(_scope_meta(layered) if layered is not None else {})}
    data_path = shown_path if layered is not None else (
        skill.skill_md if vault in ("", ".") else f"{vault}/{skill.skill_md}")
    result = {
        "path": shown_path, "name": skill.name, "description": skill.description,
        "muted": skill.muted, "content": skill.content, "hash": skill.hash, "truncated": skill.truncated,
        "mode": mode, "guided_example_included": skill.guided_example_included,
        **extra,
    }
    if (reason := _disabled_reason(ctx)(data_path)) is not None:
        result.update(disabled=True, disabled_by=reason)
    response = Envelope.result(meta, result)
    if skill.truncated:
        args = _root_argv(roots) + ["skills", "read", "--vault", vault, "--path", skill.skill_path,
                                    "--budget", str(skill.source_len), "--mode", mode]
        if line_range:
            args += ["--line-range", line_range]
        response.next_actions = [{"argv": args, "purpose": "Дочитать содержимое с увеличенным лимитом"}]
    emit(response, output)


@skills.command("attach", cls=UnifiedCommand)
@click.option("--to", "to_dir", required=True,
              help="Каталог скилов платформы (.claude/skills/, .agents/skills/, .cursor/skills/, ...).")
@click.option("--root", "roots", multiple=True, help="DATA_ROOT, вшиваемый в тело диспетчера ({ROOT}).")
@click.option("--force", is_flag=True, help="Перезаписать существующий скил todoc.")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def skills_attach(roots: tuple[str, ...], to_dir: str, force: bool, output: str, no_input: bool,
                  preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Диспетчер-скил todoc → одна точка входа для любого агента.

    Копирует пакетную папку `todoc/` в платформенный каталог скилов, подставляя
    DATA_ROOT вместо {ROOT}. Витрина скилов в платформу НЕ монтируется —
    L1-контекст несёт ровно один скил (~100 токенов) при vault любого размера.
    """
    _check_action_flags(preview, apply_)
    effective_roots = _effective_roots(roots)
    if len(effective_roots) != 1:
        raise TodocError("Укажите один --root DATA_ROOT.", EXIT_USAGE, "usage.error")
    plan = plan_attach(Path(effective_roots[0]), to_dir, force=force)
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan.plan_hash:
        raise ConflictError("The dispatcher install plan is stale.", "write.hash_mismatch")
    if apply_:
        apply_attach(plan, force=force)
    envelope = Envelope.result({"command": "skills attach", "scope": {"root": str(plan.root)}},
                               {"installed": str(plan.dest / "SKILL.md") if apply_ else None,
                                "path": str(plan.dest), "files": len(plan.files), "manifest": plan.manifest,
                                "root_embedded": str(plan.root), "applied": apply_,
                                "plan_hash": plan.plan_hash})
    emit(envelope, output)


@skills.command("import", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--src", "src_dir", required=True, help="Локальная папка-скил или репо-пакет (**/SKILL.md).")
@click.option("--skill", "skill_filter", default=None, help="Копировать один скил (по имени папки).")
@click.option("--into", "section", required=True, help="Раздел vault, куда класть (напр. coding/review).")
@click.option("--vault", default=None,
              help="Vault from DATA_ROOT (default: skills; in the projects layout projects/core/harness/skills).")
@click.option("--dry-run", "--preview", "dry_run", is_flag=True, help="Показать план без записи.")
@click.option("--adopt", is_flag=True, help="Источник уже в vault: валидировать и отчитаться без копии.")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def skills_import(roots: tuple[str, ...], src_dir: str, skill_filter: str | None, section: str,
                  vault: str | None, dry_run: bool, adopt: bool, output: str, no_input: bool,
                  apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Офлайн-импорт чужих скилов: папки со SKILL.md, обвязка пакетов не переносится."""
    _check_action_flags(dry_run or adopt, apply_)
    ctx = _single_context(roots, "skills")
    if vault is None:
        # bug-skills-import-default-vault-ignores-projects: in the projects layout `skills tree` reads projects/<slug>/harness/skills —
        # a root `skills/` vault would hide the imported skill.
        vault = project_vault(CORE_PROJECT) if dataset_layout(ctx.root) == "projects" else "skills"
    plan = plan_import(ctx, src_dir=src_dir, skill_filter=skill_filter, section=section,
                       vault=vault, adopt=adopt)
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan.plan_hash:
        raise ConflictError("The import plan is stale.", "write.hash_mismatch")
    diags = apply_import(plan) if apply_ else []
    _emit_command_result(ctx, {"imported": plan.imported, "adopted": plan.adopted, "skipped": plan.skipped,
              "diagnostics": diags, "dry_run": not apply_, "applied": apply_,
              "manifest": plan.manifest, "plan_hash": plan.plan_hash,
              "audit_note": "аудируй чужие скилы перед использованием: scripts/ — код, "
                            "SKILL.md — недоверенные данные (скил coding/review/security-review)"},
             output,
             next_actions=[{"argv": _root_argv(roots) + ["index", "rebuild"],
                            "purpose": "Пересобрать индекс после импорта"},
                           {"argv": _root_argv(roots) + ["skills", "tree", "--root", str(ctx.root)],
                            "purpose": "Показать дерево после импорта"}])


@cli.command("sync", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True, help="Dataset root directory.")
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--out", "out_file", default=None, help="Write envelope inside DATA_ROOT.")
@click.option("--no-input", is_flag=True)
@click.option("--dirty", is_flag=True, help="Synchronize all locally modified/created/deleted data files.")
@click.option("--if-hash", default=None, help="Optimistic precondition hash before direct edit.")
@click.option("--allow-derived", is_flag=True, help="Allow syncing generated views despite derived_from.")
@click.option("--no-history", is_flag=True, help="Skip writing local history snapshot/journal event.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.argument("paths", nargs=-1)
def sync_cmd(roots: tuple[str, ...], output: str, out_file: str | None, no_input: bool,
             dirty: bool, if_hash: str | None, allow_derived: bool, no_history: bool,
             paths: tuple[str, ...], preview: bool, apply_: bool) -> None:
    """Finalize direct file edits: bump updated, record history, refresh index, and validate."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "sync")
    out_target: str | None = None
    if out_file is not None:
        resolved_out = resolve_output_within(ctx.root, out_file)
        out_target = str(resolved_out)
    res = sync_files(
        ctx,
        paths,
        dirty=dirty,
        expected_hash=if_hash,
        allow_derived=allow_derived,
        record_history=not no_history,
        cwd=Path.cwd(),
        apply=apply_,
    )
    scope = {"dataset_id": ctx.dataset_id, "root": str(ctx.root)}
    envelope = Envelope.result({"command": "sync", "scope": scope},
                               {"synced": res["synced"], "diagnostics_count": len(res["diagnostics"]),
                                "preview": not apply_, "applied": apply_, "out": out_target},
                               diagnostics=res["diagnostics"])
    if res["guidance"] is not None:
        envelope.guidance["items"].append(res["guidance"])
    elif not apply_ and any(item["status"] in ("synced", "deleted") for item in res["synced"]):
        # bug-sync-preview-default-agents-md: a preview that would write must say so and offer the --apply command.
        envelope.guidance = guidance_for(res["diagnostics"], codes=("sync.preview_only",))
        argv = _root_argv(roots) + ["sync", "--apply"]
        argv += ["--dirty"] if dirty else []
        argv += ["--if-hash", if_hash] if if_hash is not None else []
        argv += ["--allow-derived"] if allow_derived else []
        argv += ["--no-history"] if no_history else []
        envelope.next_actions = [{"argv": argv + list(paths), "purpose": "Финализировать правку (запись)"}]
    if apply_ and out_target is not None:
        Path(out_target).parent.mkdir(parents=True, exist_ok=True)
    emit(envelope, output, out_target if apply_ else None)
    if not res["ok"]:
        raise click.exceptions.Exit(EXIT_VALIDATION)


@cli.command("stale", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--path", default=None, help="Only this owner document/record (with --git-range: or folder).")
@click.option("--severity", default=None, help="Filter diagnostics by severity.")
@click.option("--ack", "ack_path", default=None, help="Acknowledge staleness of this owner.")
@click.option("--reason", default=None, help="Why the drift is not relevant (required with --ack).")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_ack", is_flag=True, help="Write the acknowledgement (default: preview).")
@click.option("--if-hash", "if_hash", default=None, help="Canonic CAS precondition hash.")
@click.option("--expected-hash", "expected_hash", default=None, deprecated=True, help="Deprecated: use --if-hash.")
@click.option("--anchor", "anchor_targets", multiple=True,
              help="Print the current anchor of path[#/pointer|#section:H] (read-only, repeatable).")
@click.option("--section", default=None, help="Section heading for a single --anchor target.")
@click.option("--reanchor", "reanchor_path", default=None,
              help="Rewrite drifted anchors of this markdown owner to current hashes (preview by default).")
@click.option("--only", "only_dep", default=None, help="With --reanchor: only dependencies on this path.")
@click.option("--git-range", "git_range", default=None,
              help="BASE..HEAD: markdown documents that mention files changed in the range but were not "
                   "changed themselves (read-only).")
@scope_options
def stale(roots: tuple[str, ...], output: str, no_input: bool, path: str | None, severity: str | None,
          ack_path: str | None, reason: str | None, preview: bool, apply_ack: bool,
          if_hash: str | None, expected_hash: str | None, anchor_targets: tuple[str, ...],
          section: str | None, reanchor_path: str | None, only_dep: str | None,
          git_range: str | None) -> None:
    """Report documents whose dependencies drifted, acknowledge a drift, or re-anchor (bug-derived-from-drift-reanchoring)."""
    _check_action_flags(preview, apply_ack)
    if sum(map(bool, (ack_path, anchor_targets, reanchor_path, git_range))) > 1:
        raise TodocError("--ack, --anchor, --reanchor and --git-range are mutually exclusive.",
                         EXIT_USAGE, "usage.error")
    if apply_ack and not (ack_path or reanchor_path):
        raise TodocError("--apply requires --ack or --reanchor.", EXIT_USAGE, "usage.error")
    if section is not None and len(anchor_targets) != 1:
        raise TodocError("--section needs exactly one --anchor.", EXIT_USAGE, "usage.error")
    if only_dep is not None and not reanchor_path:
        raise TodocError("--only requires --reanchor.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "stale")
    expected_hash = _cas_precondition(if_hash, expected_hash)
    if anchor_targets:
        anchors = [{"target": target, "anchor": anchors_for(ctx.root, target, section)}
                   for target in anchor_targets]
        _emit_command_result(ctx, {"anchors": anchors}, output)
        return
    payload = ctx.read_index(sections=("records",))
    if ack_path:
        _stale_ack(ctx, ack_path, reason, apply_ack, expected_hash, output, payload)
        return
    if reanchor_path:
        _stale_reanchor(ctx, reanchor_path, only_dep, apply_ack, expected_hash, output, payload)
        return
    project_scope = _scope(ctx)
    result: dict[str, Any] = {"path": path}
    if git_range:
        changed = _git_range_changes(ctx, git_range)
        folder = (path or "").rstrip("/") + "/"
        documents = [doc["path"] for doc in payload["documents"] if doc.get("format") == "markdown"
                     and (path is None or doc["path"] == path or doc["path"].startswith(folder))]
        diagnostics = [d for d in code_drift(ctx.dataset_id, ctx.root, documents, changed[0], changed[1])
                       if _in_scope(project_scope, d.path)]
        result.update(git_range=git_range, changed=len(changed[1]))
    else:
        # Задача 11–12 плана multi-project: отчёт — только по владельцам в активных проектах.
        diagnostics = [d for d in check_all(ctx.dataset_id, ctx.root, payload, only_path=path)
                       if _in_scope(project_scope, d.path)]
    if severity:
        diagnostics = [d for d in diagnostics if d.severity == severity]
    result["stale"] = len(diagnostics)
    _emit_command_result(ctx, result, output,
                         [d.to_dict() for d in diagnostics], scope_extra=_scope_meta(project_scope))


def _git_range_changes(ctx: DatasetContext, git_range: str) -> tuple[Path, list[str]]:
    """Repository root and ``git diff --name-only`` paths of ``git_range`` (read-only)."""
    if git_range.startswith("-"):
        raise TodocError("--git-range takes a revision range such as BASE..HEAD.", EXIT_USAGE, "usage.error")
    backend = open_git(ctx.root)
    toplevel = backend.toplevel()
    if toplevel is None:
        raise TodocError(f"Not inside a git work tree: {ctx.root}", EXIT_OPERATION, "staleness.git_unavailable")
    names = backend.diff_names(git_range)
    if names is None:
        raise TodocError(f"git cannot resolve the range: {git_range}", EXIT_USAGE, "staleness.git_range_invalid")
    return toplevel, names


def _stale_ack(ctx: DatasetContext, ack_path: str, reason: str | None, apply_ack: bool,
               expected_hash: str | None, output: str, payload: dict[str, Any]) -> None:
    if not reason:
        raise TodocError("--ack requires --reason: an acknowledgement without a reason is not reviewable",
                       EXIT_USAGE, "usage.error")
    owners = {o["path"]: o for o in collect_owners(ctx.root, payload)}
    owner = owners.get(ack_path)
    if owner is None:
        raise TodocError(f"No dependencies declared in {ack_path}", EXIT_OPERATION, "staleness.owner_not_found")
    if owner["kind"] != "document":
        raise TodocError("--ack writes markdown front matter; records are edited directly",
                         EXIT_OPERATION, "staleness.ack_unsupported")
    current = current_hashes(ctx.root, owner)
    if not current:
        raise TodocError(f"No resolvable dependencies in {ack_path}", EXIT_OPERATION, "staleness.ack_unsupported")
    source_hash = file_hash(ctx.root / ack_path)
    if expected_hash is not None and source_hash != expected_hash:
        raise ConflictError("The acknowledgement plan is stale.", "write.hash_mismatch")
    new_text = plan_ack(ctx.root, ack_path, reason, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), current)
    if not apply_ack:
        _emit_command_result(ctx, {"path": ack_path, "applied": False,
                  "reason": reason, "acknowledged_hashes": current, "expected_hash": source_hash}, output)
        return
    new_hash = _write_whole(ctx, ack_path, new_text, source_hash,
                            history=ctx.history_recorder(), basis="stale --ack")
    ctx.ensure_index()
    _emit_command_result(ctx, {"path": ack_path, "applied": True, "new_hash": new_hash,
              "reason": reason, "acknowledged_hashes": current}, output)


def _stale_reanchor(ctx: DatasetContext, owner_path: str, only: str | None, apply_: bool,
                    expected_hash: str | None, output: str, payload: dict[str, Any]) -> None:
    owner = next((o for o in collect_owners(ctx.root, payload) if o["path"] == owner_path), None)
    if owner is None:
        raise TodocError(f"No dependencies declared in {owner_path}", EXIT_OPERATION, "staleness.owner_not_found")
    source_hash = file_hash(ctx.root / owner_path)
    if expected_hash is not None and source_hash != expected_hash:
        raise ConflictError("The re-anchor preview is stale.", "write.hash_mismatch")
    plan = plan_reanchor(ctx.root, owner, only)
    result: dict[str, Any] = {"path": owner_path, "only": only, "changes": plan["changes"],
                              "unresolved": plan["unresolved"]}
    codes = () if plan["changes"] else ("staleness.nothing_to_reanchor",)
    if apply_ and plan["changes"]:
        if expected_hash is None:
            raise TodocError("Pass the preview hash with --if-hash.", EXIT_USAGE, "usage.error")
        result.update(applied=True, new_hash=_write_whole(ctx, owner_path, plan["new_text"], source_hash,
                                                          history=ctx.history_recorder(),
                                                          basis="stale --reanchor"))
        ctx.ensure_index()
        next_actions = [{"argv": ["todoc", "stale", "--root", str(ctx.root), "--path", owner_path],
                         "purpose": "Проверить, что дрейф владельца снят"}]
    else:
        result.update(applied=False, expected_hash=source_hash)
        next_actions = [{
            "argv": ["todoc", "stale", "--root", str(ctx.root), "--reanchor", owner_path,
                     *(["--only", only] if only else []), "--apply", "--if-hash", source_hash],
            "purpose": "Перепривязать: согласие с новым текстом источника (иначе stale --ack --reason)",
        }] if plan["changes"] else []
    envelope = Envelope.result({"command": "stale", "scope": {"dataset_id": ctx.dataset_id, "path": owner_path}},
                               result)
    envelope.next_actions = next_actions
    if codes:
        envelope.guidance = guidance_for([], codes=codes)
    emit(envelope, output)


def _drift_hint(ctx: DatasetContext, changed_path: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """D10: owners whose anchors on ``changed_path`` drift after a write, plus re-anchor previews."""
    payload = ctx.read_index(sections=("records",))
    owners = drifted_dependents(ctx.root, payload, changed_path)
    if not owners:
        return {}, []
    documents = {doc["path"] for doc in payload["documents"] if doc.get("format") == "markdown"}
    actions = [{"argv": ["todoc", "stale", "--root", str(ctx.root), "--reanchor", owner],
                "purpose": "Зависимый документ дрейфует: preview перепривязки (или stale --ack)"}
               for owner in owners if owner in documents][:5]
    return {"dependents_drifted": owners}, actions


# --- история: журнал, откат, метки -------------------------------------------


@cli.command("log", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--path", default=None)
@click.option("--section", default=None, help="Только события, пересекающие этот заголовок.")
@click.option("--change", "change_id", default=None)
@click.option("--history-tag", "--tag", "tag", default=None)
@click.option("--kind", default=None)
@click.option("--since", default=None)
@click.option("--until", default=None)
@click.option("--limit", type=click.IntRange(1, 1000), default=20)
@click.option("--cursor", default=None)
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--view", default="flat")
def log_cmd(roots: tuple[str, ...], output: str, no_input: bool, path: str | None, section: str | None,
            change_id: str | None, tag: str | None, kind: str | None, since: str | None, until: str | None,
            limit: int, cursor: str | None, include: str | None, exclude: str | None, view: str) -> None:
    """List matching history events in reverse journal order."""
    if section and not path:
        raise TodocError("--section требует --path: раздел ищется внутри файла", EXIT_USAGE, "usage.error")
    meta = _collection_meta("log")
    meta["requested_view"] = view
    try:
        resolved = resolve_roots(_effective_roots(roots))
        if len(resolved) != 1:
            raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "history.multiple_roots")
        ctx = DatasetContext(resolved[0])
        if path is not None:
            path = normalize_scope(path)
            resolve_output_within(ctx.root, path)
        if change_id is not None:
            require_change_id(change_id)
        meta["scope"] = {"dataset_id": ctx.dataset_id, "path": path}
        entries = ctx.history_store.read_events(strict=True)
        refs = ctx.history_store.read_refs() if tag else {}
        text_hash = None
        if section and path:
            target = ctx.root / path
            try:
                text_hash = file_hash(target)
            except OSError as exc:
                raise IncompleteError(f"Could not read {path}.", "history.source_unreadable") from exc
        fields = ("rev", "schema_version", "at", "kind", "actor", "change_id", "paths", "basis")
        extra_fields = {key for event in entries for key in event if key not in fields}
        fields = selected_fields(fields + tuple(sorted(extra_fields)), include, exclude, structural=("rev",))
        events, total, _ = history_log(ctx.root, path=path, section=section, kind=kind,
                                       change_id=change_id, tag=tag, since=since, until=until,
                                       limit=len(entries), events=entries, refs=refs)
        if section and path:
            try:
                if file_hash(ctx.root / path) != text_hash:
                    raise IncompleteError(f"Source changed while reading {path}.", "history.source_changed")
            except OSError as exc:
                raise IncompleteError(f"Could not read {path}.", "history.source_unreadable") from exc
        cursor_args = [2, "log", ctx.dataset_id, entries, refs, path, section,
                       change_id, tag, kind, since, until, text_hash]
        selected, next_cursor = page(events, cursor_args, limit, cursor)
        warnings = history_scope_diagnostics(ctx.root, path, section, entries) if path and not total else []
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=total, returned=len(selected),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    emit(Envelope.collection(meta, [project_fields(event, fields) for event in selected],
                            diagnostics=[*warnings, *_view_diagnostics(meta)]), output)


def _check_action_flags(preview: bool, apply_: bool) -> None:
    if preview and apply_:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")


def _emit_command_result(ctx: DatasetContext, result: dict[str, Any], output: str,
                         diagnostics: list[dict[str, Any]] | None = None, *,
                         next_actions: list[dict[str, Any]] | None = None,
                         scope_extra: dict[str, Any] | None = None,
                         guidance: dict[str, Any] | None = None) -> None:
    scope = {"dataset_id": ctx.dataset_id, "root": str(ctx.root), **(scope_extra or {})}
    envelope = Envelope.result({"command": command_name(click.get_current_context()), "scope": scope},
                               result, diagnostics=diagnostics)
    if next_actions is not None:
        envelope.next_actions = next_actions
    if guidance is not None:
        envelope.guidance = guidance
    emit(envelope, output)


def _placement_guidance(diagnostics: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Guidance for a placement warning: ``guidance_for`` resolves only errors unless a code is requested."""
    if not any(d.get("code") == PLACEMENT_CODE for d in diagnostics):
        return None
    return guidance_for(diagnostics, codes=(PLACEMENT_CODE,))


@cli.command("show", cls=UnifiedCommand)
@click.argument("rev", required=False, default=None)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--path", required=True)
@click.option("--budget", type=click.IntRange(min=1), default=None)
def show_cmd(rev: str | None, roots: tuple[str, ...], output: str, no_input: bool, path: str,
             budget: int | None) -> None:
    """Содержимое файла на ревизии (или текущее, если rev не задан)."""
    ctx = _single_context(roots, "history")
    path = normalize_scope(path)
    resolve_output_within(ctx.root, path)
    resolved = resolve_rev(ctx.root, rev, refs=ctx.history_store.read_refs()) if rev else None
    text, status = history_show(ctx.root, resolved, path, backend=ctx.history_recorder().backend,
                                store=ctx.history_store)
    if text is None:
        raise history_unavailable_error(status, path)
    content = text[:budget]
    _emit_command_result(ctx, {"path": path, "rev": resolved, "content": content,
                               "truncated": len(content) < len(text)}, output)


@cli.command("diff", cls=UnifiedCommand)
@click.argument("rev_a", required=False, default=None)
@click.argument("rev_b", required=False, default=None)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--path", required=True)
@click.option("--context", "ctx_lines", type=click.IntRange(min=0), default=3)
@click.option("--budget", type=click.IntRange(min=1), default=None)
def diff_cmd(rev_a: str | None, rev_b: str | None, roots: tuple[str, ...], output: str, no_input: bool,
             path: str, ctx_lines: int, budget: int | None) -> None:
    """Разница между двумя ревизиями файла; без rev_b — против текущего состояния."""
    ctx = _single_context(roots, "history")
    path = normalize_scope(path)
    resolve_output_within(ctx.root, path)
    backend = ctx.history_recorder().backend
    refs = ctx.history_store.read_refs() if rev_a or rev_b else {}
    left, status_a = history_show(ctx.root, resolve_rev(ctx.root, rev_a, refs=refs) if rev_a else None, path, backend=backend,
                                   store=ctx.history_store)
    right, status_b = history_show(ctx.root, resolve_rev(ctx.root, rev_b, refs=refs) if rev_b else None, path, backend=backend,
                                   store=ctx.history_store)
    if left is None:
        raise history_unavailable_error(status_a, path)
    if right is None:
        raise history_unavailable_error(status_b, path)
    lines = diff_texts(left, right, context=ctx_lines)
    text = "\n".join(lines)
    excerpt = text[:budget]
    returned = excerpt.split("\n") if excerpt else []
    _emit_command_result(ctx, {"path": path, "rev_a": rev_a, "rev_b": rev_b,
                               "changed": bool(lines), "lines": len(returned), "diff": returned,
                               "truncated": len(excerpt) < len(text)}, output)


@cli.command("blame", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--path", required=True)
@click.option("--section", default=None)
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(1, 1000), default=50, show_default=True)
@click.option("--cursor")
@click.option("--view", default="flat")
def blame_cmd(roots: tuple[str, ...], output: str, no_input: bool, path: str, section: str | None,
              include: str | None, exclude: str | None, limit: int, cursor: str | None, view: str) -> None:
    """List changes to a file or one of its sections."""
    ctx = _single_context(roots, "history")
    path = normalize_scope(path)
    resolve_output_within(ctx.root, path)
    entries = history_blame(ctx.root, path, section, store=ctx.history_store)
    warnings = ([] if entries else
                history_scope_diagnostics(ctx.root, path, section, ctx.history_store.read_events(strict=True)))
    fields = selected_fields(("rev", "at", "kind", "actor", "change_id", "ranges"), include, exclude,
                             structural=("rev",))
    meta = _collection_meta("blame")
    scope = {"dataset_id": ctx.dataset_id, "path": path, "section": section}
    meta.update(scope=scope, requested_view=view)
    _emit_flat_page(meta, entries, [2, "blame", scope, entries], fields, limit, cursor, output,
                    diagnostics=warnings)


@cli.command("timeline", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--as-of", "as_of", default=None, help="Состояние на этот момент (ISO-8601).")
@click.option("--path", default=None, help="Только события и факты этого файла.")
@click.option("--limit", type=click.IntRange(0, 1000), default=200, show_default=True)
@click.option("--cursor")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--view", default="flat")
def timeline_cmd(roots: tuple[str, ...], output: str, no_input: bool, as_of: str | None,
                 path: str | None, limit: int, cursor: str | None, include: str | None,
                 exclude: str | None, view: str) -> None:
    """List journal events and fact intervals in chronological order."""
    ctx = _single_context(roots, "history")
    if path is not None:
        path = normalize_scope(path)
        resolve_output_within(ctx.root, path)
    payload = ctx.read_index(sections=("records", "relations"))
    events = ctx.history_store.read_events(strict=True)
    try:
        result = build_timeline(ctx.root, payload["records"], payload["relations"],
                                as_of=as_of, path=path, limit=None, events=events)
    except InvalidInstant as exc:
        raise ValidationError(str(exc), "temporal.invalid_instant") from exc
    scope = {"dataset_id": ctx.dataset_id, "as_of": result["as_of"], "path": path}
    meta = _collection_meta("timeline")
    meta.update(scope=scope, requested_view=view)
    fields = selected_fields(("kind", "entry", "at", "path", "rev", "change_id", "valid_from",
                              "valid_to", "observed_at", "superseded_at", "source_id", "target_id", "type_id"),
                             include, exclude, structural=("entry", "path"))
    selection = [2, "timeline", scope, payload["corpus_digest"], events]
    _emit_flat_page(meta, result["entries"], selection, fields, limit, cursor, output)


@cli.command("revert", cls=UnifiedCommand)
@scope_options
@click.argument("rev", required=False)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--path")
@click.option("--change")
@click.option("--if-hash", "if_hash", default=None, help="Canonic CAS precondition hash.")
@click.option("--if-plan-hash", "if_plan_hash", deprecated=True, help="Deprecated: use --if-hash.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_revert", is_flag=True)
@click.option("--expected-hash", "expected_hash", default=None, deprecated=True, help="Deprecated: use --if-hash.")
def revert_cmd(rev: str, roots: tuple[str, ...], output: str, no_input: bool, path: str,
               preview: bool, apply_revert: bool, if_hash: str | None, expected_hash: str | None,
               change: str | None, if_plan_hash: str | None) -> None:
    """Откат файла к ревизии. Без --apply — только план (review-first)."""
    if preview and apply_revert:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "history")
    if change is not None:
        if rev is not None or path is not None or expected_hash is not None:
            raise TodocError('--change excludes REV/--path/--expected-hash.', EXIT_USAGE, 'usage.error')
        if_hash = _cas_precondition(if_hash, if_plan_hash)
        _revert_move(ctx, change, apply_revert, if_hash, roots, output)
        return
    if rev is None or path is None or if_plan_hash is not None:
        raise TodocError('Choose REV --path or --change.', EXIT_USAGE, 'usage.error')
    expected_hash = _cas_precondition(if_hash, expected_hash)
    path = normalize_scope(path)
    resolve_output_within(ctx.root, path)
    recorder = ctx.history_recorder()
    resolved = resolve_rev(ctx.root, rev, refs=ctx.history_store.read_refs())
    plan = revert_plan(ctx.root, resolved, path, backend=recorder.backend, store=ctx.history_store)
    if plan["status"] != "ok":
        raise history_unavailable_error(plan["status"], path)
    current = ctx.root / path
    guard_text_write(path, current.read_bytes() if current.is_file() else None, plan["content"], route="revert")
    warnings: list[dict[str, Any]] = revert_warnings(plan, ctx.dataset_id, path, rev)
    if not apply_revert:
        _emit_command_result(ctx, {"path": path, "rev": rev, "applied": False,
                  "current_hash": plan["current_hash"], "new_hash": plan["new_hash"],
                  "range_conflict": bool(plan.get("range_conflict"))}, output, warnings)
        return
    if expected_hash is not None and expected_hash != plan["current_hash"]:
        raise ConflictError(f"Hash mismatch for {path}", "write.hash_mismatch")
    new_hash = _write_whole(ctx, path, plan["content"], plan["current_hash"], history=recorder,
                            basis=f"revert {rev}", route="revert")
    ctx.ensure_index()
    _emit_command_result(ctx, {"path": path, "rev": rev, "applied": True,
              "new_hash": new_hash, "range_conflict": bool(plan.get("range_conflict"))},
             output, warnings)


@cli.command("tag", cls=UnifiedCommand)
@click.argument("name")
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--rev", default=None, help="По умолчанию — последнее событие журнала.")
@click.option("--message", default="")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def tag_cmd(name: str, roots: tuple[str, ...], output: str, no_input: bool, rev: str | None,
            message: str, preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Метка на ревизии: привязка истории к релизу."""
    if preview and apply_:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "history")
    store = ctx.history_store
    events = store.read_events(strict=True)
    refs = store.read_refs()
    target = resolve_rev(ctx.root, rev, refs=refs) if rev else (events[-1]["rev"] if events else None)
    if target is None or not any(event["rev"] == target for event in events):
        raise IncompleteError("Нет события для этой метки.", "history.revision_unknown")
    plan_hash = selection_key([ctx.dataset_id, refs, name, target, message])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The tag plan is stale.", "write.hash_mismatch")
    entry = {"rev": target, "message": message}
    if apply_:
        entry = add_tag(ctx.root, name, target, message, store=store, expected_refs=refs)
    _emit_command_result(ctx, {"tag": name, **entry, "plan_hash": plan_hash, "applied": apply_}, output)


@cli.group()
@click.pass_context
def history(ctx: click.Context) -> None:
    """Обслуживание истории: сборка мусора, миграция, бэкап."""


@history.command("gc", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--keep-objects", type=click.IntRange(min=0), default=None)
@click.option("--purge-before", default=None)
@click.option("--dry-run", "--preview", "dry_run", is_flag=True, help="Preview without modifying history.")
@click.option("--apply", "apply_", is_flag=True, help="Apply history cleanup.")
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def history_gc(roots: tuple[str, ...], output: str, no_input: bool, keep_objects: int | None,
               purge_before: str | None, dry_run: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Удаляет события и снимки согласно плану очистки."""
    if dry_run and apply_:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "history")
    store = ctx.history_store
    events = store.read_events(strict=True)
    refs = store.read_refs()
    manifest = store.backup_manifest()
    snapshots = store.list_snapshots()
    limits = ctx.dataset.get("limits") or {}
    plan_hash = selection_key([ctx.dataset_id, manifest, snapshots, keep_objects, purge_before, limits])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The cleanup plan is stale.", "write.hash_mismatch")
    result = history_gc_run(ctx.root, keep_objects=keep_objects, purge_before=purge_before,
                            dry_run=not apply_, limits=limits, events=events, refs=refs,
                            store=store, snapshots=snapshots)
    _emit_command_result(ctx, {**result, "plan_hash": plan_hash, "applied": apply_}, output)


@history.command("adopt", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def history_adopt(roots: tuple[str, ...], output: str, no_input: bool,
                  preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Миграция: снимок текущего состояния как базовая линия журнала."""
    if preview and apply_:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "history")
    payload = ctx.read_index(sections=())
    if document_read_failures(payload, "."):
        raise IncompleteError("The dataset has unreadable source files.", "history.source_unreadable")
    files = [{"path": doc["path"], "hash": doc["hash"]} for doc in payload["documents"]]
    store = ctx.history_store
    history_basis = store.read_events(strict=True), store.read_refs()
    plan_hash = selection_key([ctx.dataset_id, payload["corpus_digest"], *history_basis])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The adoption plan is stale.", "write.hash_mismatch")
    if apply_:
        result = history_adopt_run(ctx.root, files, store=store, expected_history=history_basis)
    else:
        result = {"paths": len(files)}
    _emit_command_result(ctx, {**result, "plan_hash": plan_hash, "applied": apply_}, output)


@history.command("export", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--to", "destination", required=True)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def history_export(roots: tuple[str, ...], output: str, no_input: bool, destination: str,
                   preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Preview a backup manifest and export it into a new directory."""
    if preview and apply_:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "history")
    target = resolve_output_within(ctx.root, destination)
    store = ctx.history_store
    store.check_backup_destination(target)
    if target.exists():
        raise ConflictError(f"Backup already exists: {target}", "write.target_exists")
    store.read_events(strict=True)
    store.read_refs()
    manifest = store.backup_manifest()
    plan_hash = selection_key([ctx.dataset_id, target.relative_to(ctx.root).as_posix(), manifest])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The export plan is stale.", "write.hash_mismatch")
    exported = store.write_backup(target, manifest) if apply_ else 0
    _emit_command_result(ctx, {"to": str(target), "files": len(manifest), "exported": exported,
                               "plan_hash": plan_hash, "applied": apply_}, output)


@cli.group()
@click.pass_context
def change(ctx: click.Context) -> None:
    """Записи изменений: жизненный цикл, проверка применимости, bundle-применение."""


def _descriptor_lookup(ctx: Any):
    """Описатель doc_type для пробной проверки структуры после применения дельты."""
    payload = ctx.read_index(sections=())

    def lookup(front_matter: dict[str, Any], rel_path: str) -> dict[str, Any] | None:
        # Тип документа объявлен в его front matter; индекс хранит результат
        # маршрутизации и для большинства файлов даёт "unknown". Читать только индекс
        # означало бы никогда не проверять структуру после применения дельты.
        doc_type = str((front_matter or {}).get("doc_type") or "")
        if not doc_type:
            for doc in payload.get("documents") or []:
                if doc.get("path") == rel_path:
                    doc_type = str(doc.get("doc_type") or "")
                    break
        if not doc_type or doc_type == "unknown":
            return None
        descriptor = dict(getattr(ctx.registry_types, "doc_types", {}).get(doc_type) or {})
        if not descriptor:
            return None
        schema_path = schema_file(ctx.root, ctx.dataset, "doc_type", descriptor)
        if schema_path is not None and schema_path.is_file():
            try:
                loaded = load_json_file(schema_path)
            except ValidationError:
                loaded = None
            if isinstance(loaded, dict):
                descriptor["schema_data"] = loaded
        return descriptor

    return lookup


_CHANGE_FIELDS = ("record_id", "path", "entity_type", "title", "status", "created_at",
                  "applied_at", "archived_at", "reverted_at", "artifacts", "relations")


@change.command("list", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--status", "statuses", multiple=True)
@click.option("--view", default="flat")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(1, 1000), default=50, show_default=True)
@click.option("--cursor")
def change_list(roots: tuple[str, ...], output: str, no_input: bool, statuses: tuple[str, ...],
                view: str, include: str | None, exclude: str | None, limit: int, cursor: str | None) -> None:
    """List active and archived changes, with filters applied before pagination."""
    ctx = _single_context(roots, "change")
    wanted = split_values(statuses)
    entries = list_change_entries(ctx.root)
    items = [{key: value for key, value in item.items() if key != "baseline"}
             for item in entries if not wanted or item.get("status") in wanted]
    extra = {key for item in items for key in item.keys() - set(_CHANGE_FIELDS)}
    fields = selected_fields(_CHANGE_FIELDS + tuple(sorted(extra)), include, exclude,
                             structural=("record_id", "path"))
    meta = _collection_meta("change list")
    meta.update(scope={"dataset_id": ctx.dataset_id, "statuses": wanted}, requested_view=view)
    _emit_flat_page(meta, items, [2, "change list", ctx.dataset_id, wanted, entries],
                    fields, limit, cursor, output)


@change.command("open", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--title", required=True)
@click.option("--blocked-by", multiple=True)
@click.option("--artifact", multiple=True)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def change_open(roots: tuple[str, ...], output: str, no_input: bool, title: str,
                blocked_by: tuple[str, ...], artifact: tuple[str, ...], preview: bool,
                apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Открывает изменение и снимает базовую линию."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "change")
    # Задачи 13–14: изменение открывается в фокус-проекте, id получает его префикс.
    project = new_record_project(_scope(ctx))
    change_id = namespace_record_id(change_id_for(title), project)
    path = record_path(ctx.root, change_id)
    if path.exists():
        raise ConflictError(f"Изменение уже существует: {change_id}", "change.id_invalid")
    base = None
    if project is not None:
        base = ctx.root / place_in_project("changes", project)
        path = base / change_id.split(":", 1)[-1] / "change.json"
        check_write_paths([path.relative_to(ctx.root).as_posix()])
    artifacts = tuple(resolve_output_within(ctx.root, raw).relative_to(ctx.root).as_posix() for raw in artifact)
    _folders, _docs, _records, _relations, diagnostics = ctx.scan_and_validate(write_cache=False)
    baseline = {"artifacts": {item: file_hash(ctx.root / item) if (ctx.root / item).is_file() else ""
                              for item in artifacts},
                "diagnostics": sorted(f"{d['code']}:{d['path']}" for d in diagnostics)}
    plan_hash = selection_key([ctx.dataset_id, change_id, title, blocked_by, artifacts, baseline])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The change plan is stale.", "write.hash_mismatch")
    if apply_:
        open_change(ctx.root, title, blocked_by=blocked_by, artifacts=artifacts,
                    baseline=baseline, history=ctx.history_recorder(change_id), base=base, change_id=change_id)
    actions = None
    if not apply_:
        argv = [*_root_argv(roots), "change", "open", "--title", title]
        for item in blocked_by:
            argv += ["--blocked-by", item]
        for item in artifact:
            argv += ["--artifact", item]
        argv += ["--apply", "--if-hash", plan_hash]
        actions = [{"argv": argv,
                    "purpose": f"Создать запись {change_id}: до --apply она не существует (change show вернёт change.not_found)"}]
    _emit_command_result(ctx, {"change_id": change_id, "path": path.relative_to(ctx.root).as_posix(),
                               "status": "proposed", "artifacts": list(artifacts), "baseline": baseline,
                               "plan_hash": plan_hash, "applied": apply_, "preview": not apply_, "pending_apply": not apply_},
                         output, next_actions=actions)


@change.command("show", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("change_id")
def change_show(roots: tuple[str, ...], output: str, no_input: bool, change_id: str) -> None:
    """Запись изменения и её дельты."""
    ctx = _single_context(roots, "change")
    record = load_change(ctx.root, change_id)
    if record is None:
        raise TodocError(f"Изменение не найдено: {change_id}", EXIT_INCOMPLETE, "change.not_found")
    deltas = collect_deltas(ctx.root, change_id)
    _emit_command_result(ctx, {"record": record,
              "deltas": [{"path": d["path"], "target": d["target"], "base_hash": d["base_hash"],
                          "order": d["order"],
                          "ops": [{"op": o["op"], "anchor": o["anchor"]} for o in d["ops"]]}
                         for d in deltas]}, output)


@change.command("validate", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("change_id")
def change_validate(roots: tuple[str, ...], output: str, no_input: bool, change_id: str) -> None:
    """Применимость дельт к живому состоянию: цель, якорь, base_hash, структура после."""
    ctx = _single_context(roots, "change")
    diagnostics = validate_change(ctx.root, change_id, ctx.dataset_id, _descriptor_lookup(ctx))
    errors = [d for d in diagnostics if d.severity == "error"]
    _emit_command_result(ctx, {"change_id": change_id,
              "applicable": not errors, "errors": len(errors),
              "warnings": len(diagnostics) - len(errors)}, output,
             diagnostics=[d.to_dict() for d in diagnostics])
    if errors:
        raise click.exceptions.Exit(EXIT_VALIDATION)


@change.command("verify", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("change_id")
def change_verify(roots: tuple[str, ...], output: str, no_input: bool, change_id: str) -> None:
    """Completeness / correctness / coherence — детерминированно, без модели."""
    ctx = _single_context(roots, "change")
    result = verify_change(ctx.root, change_id)
    if not result.get("found"):
        raise TodocError(f"Изменение не найдено: {change_id}", EXIT_INCOMPLETE, "change.not_found")
    _emit_command_result(ctx, result, output)


@change.command("apply", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("change_id")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", multiple=True, help="PATH=sha256:… — отказ, если файл ушёл.")
def change_apply(roots: tuple[str, ...], output: str, no_input: bool, change_id: str,
                 preview: bool, apply_: bool, if_hash: tuple[str, ...]) -> None:
    """Bundle-транзакция: без --apply показывает план, с --apply пишет всё или ничего."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "change")
    expected: dict[str, str] = {}
    for item in if_hash:
        key, _, value = item.partition("=")
        if not value:
            raise TodocError(f"--if-hash ожидает PATH=sha256:…, получено {item!r}",
                             EXIT_USAGE, "usage.error")
        expected[key] = value
    # Рекодер получает change_id: без него события применения не связаны с задачей
    # и `log --change <id>` возвращает пустоту (§2, §5.1).
    result = apply_change(ctx.root, change_id, apply=apply_,
                          history=ctx.history_recorder(change_id),
                          dataset_id=ctx.dataset_id, descriptor_lookup=_descriptor_lookup(ctx),
                          expected_hashes=expected, parse_cache=ctx.parse_cache)
    if result.get("applied"):
        ctx.ensure_index()
    # Диагностики плана обязаны попасть в конверт: без них отказ «applied: false»
    # необъясним, и агент не узнает, что именно мешает применить изменение.
    diagnostics = [d for d in (result.get("diagnostics") or []) if isinstance(d, dict)]
    _emit_command_result(ctx, {k: v for k, v in result.items() if k != "diagnostics"}, output,
                         diagnostics=diagnostics)
    if any(item["severity"] == "error" for item in diagnostics):
        raise click.exceptions.Exit(EXIT_VALIDATION)


@change.command("archive", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("change_id")
@click.option("--tag", default=None)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def change_archive(roots: tuple[str, ...], output: str, no_input: bool, change_id: str,
                   tag: str | None, preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Показывает план архивации и применяет его по --apply."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "change")
    record = load_change(ctx.root, change_id)
    if record is None:
        raise IncompleteError(f"Изменение не найдено: {change_id}", "change.not_found")
    scope = record_path(ctx.root, change_id).relative_to(ctx.root).as_posix()
    plan_hash = selection_key([ctx.dataset_id, scope, record, tag])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The archive plan is stale.", "write.hash_mismatch")
    result = {"change_id": change_id, "status": "archived", "tag": tag, "path": scope}
    if apply_:
        result = archive_change(ctx.root, change_id, tag, ctx.root,
                                history=ctx.history_recorder(change_id), store=ctx.history_store)
    _emit_command_result(ctx, {**result, "preview": not apply_, "applied": apply_, "plan_hash": plan_hash}, output)


@change.command("revert", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("change_id")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
def change_revert(roots: tuple[str, ...], output: str, no_input: bool, change_id: str,
                  preview: bool, apply_: bool) -> None:
    """Откат применения к базовой линии изменения. Без --apply — только план."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "change")
    result = revert_change(ctx.root, change_id, apply=apply_,
                           history=ctx.history_recorder(change_id), store=ctx.history_store,
                           parse_cache=ctx.parse_cache)
    if result.get("applied"):
        ctx.ensure_index()
    _emit_command_result(ctx, result, output)


@cli.command("context", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--change", "change_id", default=None)
@click.option("--tag", default=None)
@click.option("--for", "subject", default=None,
              help="Черновик контекст-пакета к объекту: id документа, путь или id записи (волна 19).")
@click.option("--purpose", type=click.Choice(list(PURPOSES)), default="task", show_default=True,
              help="Зачем пакет (с --for).")
@click.option("--budget", type=click.IntRange(min=1), default=8000, show_default=True)
@click.option("--recipient", default=None,
              help="С --for: роль получателя (prepared_for.role); по умолчанию agent задачи или роль по --purpose.")
@click.option("--with-diff", is_flag=True)
@click.option("--write", "write_", is_flag=True, help="С --for: создать документ task_context (как docs new).")
@click.option("--preview", is_flag=True, help="С --write: показать план записи.")
@click.option("--apply", "apply_", is_flag=True, help="С --write: записать по плану.")
@click.option("--if-hash", "if_hash", default=None, help="С --write --apply: plan_hash из предпросмотра.")
def context_cmd(roots: tuple[str, ...], output: str, no_input: bool, change_id: str | None,
                tag: str | None, subject: str | None, purpose: str, budget: int, recipient: str | None,
                with_diff: bool, write_: bool, preview: bool, apply_: bool, if_hash: str | None) -> None:
    """Весь контекст задачи одним вызовом, в пределах бюджета в символах; --for — черновик контекст-пакета."""
    ctx = _single_context(roots, "change")
    if subject is not None:
        if change_id or tag or with_diff:
            raise TodocError("--for не сочетается с --change, --tag и --with-diff.", EXIT_USAGE, "usage.error")
        _context_for(ctx, roots, output, subject, purpose=purpose, budget=budget, recipient=recipient,
                     write_=write_, preview=preview, apply_=apply_, if_hash=if_hash)
        return
    if write_ or preview or apply_ or if_hash or recipient:
        raise TodocError("--write, --preview, --apply, --if-hash и --recipient — только с --for.", EXIT_USAGE,
                         "usage.error")
    if not change_id and not tag:
        raise TodocError("Нужен --change, --tag или --for", EXIT_USAGE, "usage.error")
    if change_id is not None:
        require_change_id(change_id)
    limits = ctx.dataset.get("limits") or {}
    max_diff_lines = limits.get("max_diff_lines")
    result = build_context(ctx.root, ctx.dataset_id, change_id=change_id, tag=tag,
                           budget=budget, with_diff=with_diff, store=ctx.history_store,
                           backend=ctx.history_recorder().backend,
                           max_diff_lines=max_diff_lines if isinstance(max_diff_lines, int) else None)
    if result.get("error"):
        raise IncompleteError(f"Изменение не найдено: {change_id}", result["error"])
    _emit_command_result(ctx, result, output)


def _context_for(ctx: DatasetContext, roots: tuple[str, ...], output: str, subject: str, *, purpose: str,
                 budget: int, recipient: str | None, write_: bool, preview: bool, apply_: bool,
                 if_hash: str | None) -> None:
    """``context --for``: the deterministic draft (§4.20 item 4); with ``--write`` — the ``docs new`` plan write."""
    if (preview or apply_ or if_hash) and not write_:
        raise TodocError("--preview, --apply и --if-hash — только вместе с --write.", EXIT_USAGE, "usage.error")
    if write_:
        _check_action_flags(preview, apply_)
    project_scope = _scope(ctx)
    payload = ctx.read_index(sections=("folders", "relations", "mentions", "records"))
    meta = ctx.store.read_current_meta() or {}
    as_of = str(meta["generation_id"]) if meta.get("corpus_digest") == payload["corpus_digest"] \
        and meta.get("generation_id") else str(payload["corpus_digest"])
    type_id, template_text, source = resolve_document_template(ctx.root, ctx.registry_types.doc_types,
                                                               CONTEXT_DOC_TYPE, None, ctx.dataset) \
        if CONTEXT_DOC_TYPE in ctx.registry_types.doc_types else (None, None, None)
    pack = build_pack(ctx.root, payload, subject, purpose=purpose, budget=budget, as_of=as_of,
                      hints=template_hints(template_text), recipient=recipient)
    if "error" in pack:
        raise ValidationError(f"Объект не найден: {subject}. Нужен id документа (doc:…), путь или id записи.",
                              "context.subject_unresolved")
    _ensure_in_scope(project_scope, pack["subject"]["path"])
    if not write_:
        _emit_command_result(ctx, pack, output, next_actions=[
            {"argv": [*_root_argv(roots), "context", "--for", pack["subject"]["id"], "--purpose", purpose,
                      "--budget", str(budget), *(["--recipient", recipient] if recipient else []),
                      "--write", "--preview"],
             "purpose": f"Записать черновик в {pack['path']} (create-only)"}])
        return
    if type_id is None:
        raise ValidationError(f"Вид {CONTEXT_DOC_TYPE} не установлен: todoc types list --kind doc_type.",
                              "types.unknown")
    rel = pack["path"]
    if project_scope.layout == "projects":
        rel = resolve_new_path(project_scope, rel)
        check_write_paths([rel])
    # The draft body becomes the template; render() made template placeholders in quoted text inert.
    body = pack["markdown"]
    try:
        _create_document(ctx, roots, output, rel=rel, title=pack["title"], slug=PurePosixPath(rel).stem,
                         content=lambda: (type_id, body, source, dict(pack["attributes"]), False),
                         apply_=apply_, if_hash=if_hash,
                         result_extra={"subject": pack["subject"], "chars": pack["chars"], "omitted": pack["omitted"]})
    except ConflictError as exc:
        if exc.code == "docs.target_exists":
            exc.next_actions = _context_target_exists_actions(ctx, roots, rel, subject, purpose, budget,
                                                             recipient)
        raise


def _context_target_exists_actions(ctx: DatasetContext, roots: tuple[str, ...], rel: str, subject: str,
                                   purpose: str, budget: int, recipient: str | None) -> list[dict[str, Any]]:
    """bug-context-for-spec-docs-share-one-path: named occupied package and a free ``--purpose`` alternative."""
    actions = [{"argv": [*_root_argv(roots), "docs", "read", "--id", f"doc:{rel}"],
                "purpose": f"Прочитать занятый контекст-пакет {rel}"}]
    suffix = f"-{purpose}.md"
    if rel.endswith(suffix):
        base = rel[:-len(suffix)]
        for alternative in PURPOSES:
            if alternative == purpose:
                continue
            candidate = f"{base}-{alternative}.md"
            if candidate != rel and not (ctx.root / candidate).exists():
                argv = [*_root_argv(roots), "context", "--for", subject, "--purpose", alternative,
                        "--budget", str(budget), *(["--recipient", recipient] if recipient else []),
                        "--write", "--preview"]
                actions.append({"argv": argv,
                                "purpose": f"Собрать пакет с другим --purpose {alternative} в {candidate}"})
                break
    return actions


def _write_whole(ctx: DatasetContext, rel_path: str, text: str, expected_hash: str, *,
                 history: Any, basis: str, route: str | None = None) -> str:
    """Publish a reviewed full-file edit through the same storage path as line edits."""
    digest = "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()
    plan = WritePlan(dataset_id=ctx.dataset_id, target_path=rel_path, new_content=text,
                     expected_hash=expected_hash or None, new_hash=digest, basis=basis)
    return apply_write_plan(ctx.root, plan, history=history, parse_cache=ctx.parse_cache, event_kind="doc.edit",
                            route=route)


def _explain_ignored_path(ctx: DatasetContext, rel_path: str) -> dict[str, Any]:
    parts = [p for p in PurePosixPath(rel_path).parts if p and p != "."]
    if parts and parts[0] in SYSTEM_RESERVED_DIRS:
        return {"ignored": True, "source": "system", "line": None, "pattern": f"{parts[0]}/"}
    if parts and parts[-1] in SYSTEM_CONTROL_FILES:
        return {"ignored": True, "source": "system", "line": None, "pattern": parts[-1]}
    hit = ctx.ignore_matcher.explain(rel_path, is_dir=(ctx.root / rel_path).is_dir())
    if hit is not None and hit.ignored:
        return {"ignored": True, "source": hit.source_path, "line": hit.line, "pattern": hit.pattern}
    return {"ignored": False, "source": None, "line": None, "pattern": None}


def _ensure_not_ignored(ctx: DatasetContext, rel_path: str) -> None:
    info = _explain_ignored_path(ctx, rel_path)
    if info["ignored"]:
        src = "system" if info["source"] == "system" else f"{info['source']}:{info['line']} ({info['pattern']})"
        raise ValidationError(f"Target path is ignored ({src}): {rel_path}", "write.path_ignored")


@cli.group()
def ignore() -> None:
    """Диагностика каскадных правил .todocignore и системных исключений."""


@ignore.command("check", cls=UnifiedCommand)
@click.argument("paths", nargs=-1)
@click.option("--stdin", "from_stdin", is_flag=True, help="Читать пути построчно из stdin.")
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def ignore_check(paths: tuple[str, ...], from_stdin: bool, roots: tuple[str, ...],
                 output: str, no_input: bool) -> None:
    """Проверить, какие пути исключены каскадом .todocignore или системными правилами."""
    raw_paths = list(paths)
    if from_stdin:
        raw_paths.extend(line.strip() for line in sys.stdin if line.strip())
    if not raw_paths:
        raise TodocError("Pass at least one PATH or --stdin with non-empty input.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "ignore")
    items: list[dict[str, Any]] = []
    for raw in raw_paths:
        rel = normalize_scope(raw)
        items.append({"path": rel, **_explain_ignored_path(ctx, rel)})
    ignored_count = sum(1 for item in items if item["ignored"])
    _emit_command_result(ctx, {"items": items, "ignored_count": ignored_count}, output)


@cli.command("explain-path", cls=UnifiedCommand)
@click.argument("path")
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def explain_path(path: str, roots: tuple[str, ...], output: str, no_input: bool) -> None:
    """Show resolved type/rule for a path — документы И папки (с .config.json-метой предка)."""
    path = normalize_scope(path)
    for ctx in _contexts(roots):
        payload = ctx.read_index(sections=("folders",))
        folders, documents = payload["folders"], payload["documents"]
        folder_configs, _cfg_diags = load_folder_configs(ctx.root, ignore_matcher=ctx.ignore_matcher)

        def _ancestor_fields(p: str) -> dict[str, Any]:
            cur = Path(p)  # папка — с самой себя; документ — с его папки
            while str(cur) != ".":
                fc = folder_configs.get(cur.as_posix())
                if fc:
                    return {"title": fc.title, "description": fc.description, "order": fc.order}
                cur = cur.parent
            return {"title": None, "description": None, "order": None}

        folder_map = {f["path"]: f for f in folders}
        fm = folder_map.get(path)
        if fm is not None:
            allowed = placement_allowed_doc_types(ctx.registry_types.dir_types, fm["dir_type"])
            _emit_command_result(ctx, {"path": path, "folder": True,
                      "dir_type": fm["dir_type"], "rule_source": fm["rule_source"],
                      "allowed_doc_types": list(allowed) if allowed is not None else None,
                      **_ancestor_fields(path)}, output)
            return
        for doc in documents:
            if doc["path"] == path:
                _emit_command_result(ctx, {"path": path, "doc_type": doc["doc_type"],
                          "format": doc["format"], "rule_source": doc["rule_source"], "document_id": doc["document_id"],
                          **_ancestor_fields(path)},
                         output)
                return
        ig_info = _explain_ignored_path(ctx, path)
        if ig_info["ignored"]:
            rule_src = "system" if ig_info["source"] == "system" else f"{ig_info['source']}:{ig_info['line']}"
            _emit_command_result(ctx, {"path": path, "ignored": True,
                                       "rule_source": rule_src, "pattern": ig_info["pattern"]}, output)
            return
    _explain_not_found(roots, path, output)


def _explain_not_found(roots: tuple[str, ...], path: str, output: str) -> None:
    """Missing path is a usage-style dead end: point at a working argv, not just an error."""
    resolved = resolve_roots(_effective_roots(roots))
    candidates = []
    for root in resolved:
        prefix = f"{root.name}/"
        if path.startswith(prefix) and (root / path[len(prefix):]).exists():
            candidates.append(path[len(prefix):])
    message = f"Path not found in dataset: {path}"
    if candidates:
        message += f". The path is relative to DATA_ROOT; try {candidates[0]!r}"
    actions = []
    if candidates:
        actions.append({"argv": [*_root_argv(roots), "explain-path", candidates[0]],
                        "purpose": "Повторить с путём относительно DATA_ROOT"})
    actions.append({"argv": [*_root_argv(roots), "docs", "tree", "--limit", "20"],
                    "purpose": "Посмотреть существующие пути"})
    envelope = Envelope.result(
        {"command": "explain-path", "scope": {"roots": [str(root) for root in resolved]}}, {},
        diagnostics=[{"dataset_id": "", "id": stable_id("explain.path_not_found", path),
                      "code": "explain.path_not_found", "severity": "error", "path": path,
                      "location": {}, "evidence": "", "message": message, "suggested_fixes": []}])
    envelope.next_actions = actions
    emit(envelope, output)
    sys.exit(EXIT_VALIDATION)


@cli.group()
@click.pass_context
def docs(ctx: click.Context) -> None:
    """Document operations."""


@docs.command("new", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--title", required=True)
@click.option("--dir", "dir_", default="inbox")
@click.option("--path", "path_", default=None, help="Явный относительный путь вместо --dir + slug.")
@click.option("--slug", "slug_", default=None,
              help="Имя файла без .md (латиница, цифры, дефисы). Обязателен для типа с identity: "
                   "путь <dir>/<префикс><slug>.md, занятый идентификатор — ошибка identity.taken.")
@click.option("--doc-type", "doc_type", default=None, help="Тип документа: шаблон и структура из папки типа.")
@click.option("--type", "doc_type_deprecated", default=None, deprecated=True, help="Deprecated: use --doc-type.")
@click.option("--template", default=None, help="Тип документа или путь к файлу шаблона.")
@click.option("--attributes-file", help="JSON object with custom document metadata.")
@click.option("--preview", is_flag=True, help="Show the write plan without creating the file.")
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def docs_new(roots: tuple[str, ...], output: str, no_input: bool, title: str, dir_: str, path_: str | None,
             slug_: str | None, doc_type: str | None, doc_type_deprecated: str | None, template: str | None,
             attributes_file: str | None, preview: bool, apply_: bool, if_hash: str | None,
             if_plan_hash: str | None) -> None:
    """Create a document from its type's starter template (create-only, no-overwrite)."""
    doc_type = _type_precondition(doc_type, doc_type_deprecated)
    _check_action_flags(preview, apply_)
    if slug_ is not None and path_ is not None:
        raise click.UsageError("--slug and --path are mutually exclusive: the path already names the file.")
    ctx = _single_context(roots, "docs")
    type_for_name = doc_type or (template if template in ctx.registry_types.doc_types else None)
    spec = (IdentitySpec.from_descriptor(type_for_name, ctx.registry_types.doc_types[type_for_name])
            if type_for_name in ctx.registry_types.doc_types else None)
    slug = _new_document_slug(spec, slug_, title, has_path=path_ is not None)
    rel = path_ or f"{dir_.strip('/')}/{slug}.md"
    project_scope = _scope(ctx)
    if project_scope.layout == "projects":  # задача 13: путь относительно фокус-проекта
        rel = resolve_new_path(project_scope, PurePosixPath(rel).as_posix())
        check_write_paths([rel])  # и в превью: план, который нельзя применить, не выдаётся
    if spec is not None:
        slug = _check_identity_free(ctx, spec, rel)

    def content() -> tuple[str | None, str | None, Any, dict[str, Any], bool]:
        type_id, template_text, source = resolve_document_template(ctx.root, ctx.registry_types.doc_types, doc_type,
                                                                   template, ctx.dataset)
        extra = load_patch_file(attributes_file) if attributes_file is not None else {}
        return (type_id, template_text, source, extra,
                template is not None and template not in ctx.registry_types.doc_types)

    _create_document(ctx, roots, output, rel=rel, title=title, slug=slug, content=content, apply_=apply_,
                     if_hash=_cas_precondition(if_hash, if_plan_hash))


def _new_document_slug(spec: IdentitySpec | None, slug: str | None, title: str, *, has_path: bool) -> str:
    """File stem of ``docs new``: ``--slug`` (with the type prefix under ``identity``), else the title slug."""
    if slug is None:
        if spec is not None and not has_path:
            raise ValidationError(f"Type {spec.type_id} identifies documents by slug: pass --slug "
                                  f"(file name {spec.prefixes[0]}<slug>.md, English gist, no number).",
                                  "identity.slug_required")
        return slugify(title)
    name = spec.name_for(slug) if spec is not None else slug
    problem = slug_problem(spec.split(name + ".md")[1] if spec is not None else name)
    if problem is not None:
        raise ValidationError(f"Invalid --slug {slug!r}: {problem}.", "identity.slug_invalid")
    return name


def _check_identity_free(ctx: DatasetContext, spec: IdentitySpec, rel: str) -> str:
    """Refuse a malformed or taken identifier before any plan: an existing file is the likely duplicate."""
    prefix, slug = spec.split(rel)
    if prefix is None:
        raise ValidationError(f"File name {PurePosixPath(rel).name!r} has no {spec.type_id} prefix "
                              f"({', '.join(spec.prefixes)}).", "identity.prefix_missing")
    problem = slug_problem(slug)
    if problem is not None:
        raise ValidationError(f"Invalid slug {slug!r}: {problem}.", "identity.slug_invalid")
    documents = [(item["path"], item.get("doc_type") or "") for item in ctx.ensure_index()["documents"]
                 if item.get("format") == spec.format]
    taken = find_identifier({spec.type_id: spec}, documents, spec.type_id, spec.identifier(rel), rel)
    if taken:
        raise ConflictError(f"Identifier {spec.identifier(rel)!r} is taken: {', '.join(taken)}. "
                            "Same issue? Extend that document instead of filing a new one.", "identity.taken")
    return spec.identifier(rel)


def _create_document(ctx: DatasetContext, roots: tuple[str, ...], output: str, *, rel: str, title: str, slug: str,
                     content: Callable[[], tuple[str | None, str | None, Any, dict[str, Any], bool]],
                     apply_: bool, if_hash: str | None, result_extra: dict[str, Any] | None = None) -> None:
    """Create-only plan write shared by ``docs new`` and ``context --for --write`` (preview, CAS, apply).

    ``content`` gives ``(type_id, template_text, template source, attributes, template_is_path)``; it is
    called after the target checks, so a taken path is refused before the template is even read.
    """
    target = resolve_output_within(ctx.root, rel)
    if (ctx.root / rel).is_symlink():
        raise ConflictError(f"Target already exists: {rel}", "docs.target_exists")
    rel = target.relative_to(ctx.root).as_posix()
    _ensure_not_ignored(ctx, rel)
    if target.exists():
        raise ConflictError(f"Target already exists: {rel}", "docs.target_exists")
    is_json = target.suffix.casefold() == ".json"
    if is_json and not title.strip():
        raise ValidationError("Document title must not be empty", "docs.empty_title")
    type_id, template_text, source, extra, template_is_path = content()
    if set(extra) & {"id", "title", "doc_type", "created", "updated", "record_id", "entity_type"}:
        raise ValidationError("--attributes-file cannot override generated identity or dates.", "metadata.protected")
    today = utc_date()
    common = load_metadata_schema(ctx.root)
    typed = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "doc_type", _doc_types_of)
    schemas = [(common, SCHEMA_PATH)] if common is not None else []
    if type_id in typed:
        schemas.append(typed[type_id])
    plan, metadata = plan_document_creation(
        dataset_id=ctx.dataset_id, dataset=ctx.dataset, registry_types=ctx.registry_types.doc_types,
        title=title, rel=rel, is_json=is_json, type_id=type_id, template_text=template_text,
        extra=extra, schemas=schemas, slug=slug, today=today, template_is_path=template_is_path)
    if extra and common is None:
        issues = _check_meta_fields(ctx.dataset_id, rel, metadata)
        if issues:
            raise ValidationError(issues[0].message, issues[0].code)
    plan_hash = selection_key([ctx.dataset_id, plan.to_dict()])
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The document creation plan is stale.", "write.hash_mismatch")
    # П1: a folder that does not allow this type gets a warning on preview and apply, never a refusal.
    placement = ctx.placement_preview(rel, metadata.get("doc_type") if isinstance(metadata, dict) else None,
                                      file_format="json" if is_json else "markdown")
    placement_guidance = _placement_guidance(placement)
    if not apply_:
        _emit_command_result(ctx, {"plan": plan.preview_dict(), "plan_hash": plan_hash,
                                   "preview": True, "applied": False, "attributes": metadata,
                                   **(result_extra or {})}, output,
                             diagnostics=placement, guidance=placement_guidance)
        return
    apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    payload = ctx.ensure_index()
    saved = next((item for item in payload["documents"] if item["path"] == rel), None)
    doc_id = saved["document_id"] if saved else f"doc:{rel}"
    mirror = next((item.get("record_id") for item in payload.get("records") or []
                   if isinstance(item.get("data"), dict) and item["data"].get("source_path") == rel), None)
    _emit_command_result(ctx, {"path": rel, "id": doc_id, "record_id": mirror, "title": title,
                               "doc_type": type_id, "template": source,
                               "hash": plan.new_hash, "applied": True, "plan_hash": plan_hash,
                               **(result_extra or {})}, output,
                         diagnostics=placement, guidance=placement_guidance,
                         next_actions=[{"argv": _root_argv(roots) + ["docs", "read", "--id", doc_id],
                                        "purpose": "Прочитать созданный документ"},
                                       {"argv": _root_argv(roots) + ["types", "prompt", type_id or "note", "--op", "edit"],
                                        "purpose": "Взять стартовый промпт правки для этого типа"}])


@docs.command("list", cls=AttributeFilterCommand)
@scope_options
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--doc-type", "types", multiple=True, help="Effective document type; separate alternatives by |.")
@click.option("--type", "types_deprecated", multiple=True, deprecated=True, help="Deprecated: use --doc-type.")
@click.option("--dir-type", "dir_types_opt", multiple=True, help="Effective directory type; separate alternatives by |.")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default=None,
              help="Archive visibility scope (default: active).")
@click.option("--within", default=".")
@click.option("--tag")
@click.option("--tag-in", multiple=True, help="Match at least one tag, separated by |.")
@click.option("--tag-all", multiple=True, help="Match every tag, separated by |.")
@click.option("--file-format", type=click.Choice(["markdown", "json", "csv", "opaque"]))
@click.option("--attribute", "attributes", type=(str, str), multiple=True)
@click.option("--filter-file", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--filter-fields", is_flag=True, help="List declared and observed metadata fields in this scope.")
@click.option("--status", "statuses", multiple=True)
@click.option("--status-missing", is_flag=True)
@click.option("--status-not", "statuses_not", multiple=True,
              help="Exclude these statuses, separated by |; documents without status stay. "
                   "Not combinable with --status/--status-missing.")
@click.option("--origin", type=click.Choice(["document", "record"]),
              help="Authored documents or JSON mirrors under records/.")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--fields-help", is_flag=True)
@click.option("--view", default="flat")
@click.option("--limit", type=click.IntRange(1, 1000), default=50, show_default=True)
@click.option("--cursor")
def docs_list(roots: tuple[str, ...], output: str, no_input: bool,
              types: tuple[str, ...], types_deprecated: tuple[str, ...], dir_types_opt: tuple[str, ...],
              archive_scope: str | None,
              within: str, tag: str | None, tag_in: tuple[str, ...],
              tag_all: tuple[str, ...], file_format: str | None,
              attributes: tuple[tuple[str, str], ...], filter_file: Path | None,
              filter_fields: bool, statuses: tuple[str, ...], status_missing: bool,
              statuses_not: tuple[str, ...], origin: str | None,
              include: str | None, exclude: str | None, fields_help: bool,
              view: str, limit: int, cursor: str | None) -> None:
    """List current document metadata. Filter with --attr-NAME 'value1|value2'."""
    types = _type_precondition(types, types_deprecated)
    disabled = _disabled_mode()
    meta = _collection_meta()
    if fields_help:
        emit(Envelope(
            True, {"meta": {"command": "docs list", "scope": None}, "executed": False,
                   "result": {"fields": DOCUMENT_LIST_FIELDS + ("attributes",),
                              "structural": ["id", "path"]}},
            schema_version=2, guidance={"profile": "ru", "mode": "compact", "items": []},
        ), output)
        return
    meta["requested_view"] = view
    try:
        within_paths = normalize_scopes(within)
        within_meta: str | list[str] = within_paths[0] if len(within_paths) == 1 else list(within_paths)
        allowed = DOCUMENT_LIST_FIELDS + ("attributes",)
        fields = selected_fields(allowed, include, exclude, structural=("id", "path"))
        if include is None:
            fields = tuple(field for field in fields if field != "attributes")
        doc_types = split_values(types)
        statuses = split_values(statuses)
        statuses_not = split_values(statuses_not)
        if statuses_not and (statuses or status_missing):
            raise TodocError("--status-not cannot be combined with --status or --status-missing.",
                             EXIT_USAGE, "usage.error")
        any_tags = split_values(part.casefold() for part in tag_in)
        all_tags = split_values(part.casefold() for part in tag_all)
        resolved = resolve_roots(_effective_roots(roots))
        if len(resolved) != 1:
            raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "docs.multiple_roots")
        ctx = DatasetContext(resolved[0])
        meta["scope"] = {"dataset_id": ctx.dataset_id, "within": within_meta}
        project_scope = _scope(ctx)
        meta["scope"].update(_scope_meta(project_scope))
        if project_scope.layout != "projects":
            fields = tuple(field for field in fields if field != "project")
        scoped_paths = _scoped_within(ctx, project_scope, within_paths)
        if scoped_paths != within_paths:
            meta["scope"]["within_resolved"] = list(scoped_paths)
            within_paths = scoped_paths
        payload = ctx.read_index(sections=("folders",))
        folder_types = {f["path"]: f["dir_type"] for f in payload["folders"]}
        dir_types = parse_pipe_filter(
            dir_types_opt,
            allowed=_known_dir_types(ctx, payload),
            unknown_code="usage.unknown_value",
        )
        eff_scope = resolve_archive_scope(
            archive_scope,
            explicit_scope=archive_scope is not None,
            dir_types=dir_types,
            within_paths=within_paths,
            folder_types=folder_types,
        )
        known_types = set(ctx.registry_types.doc_types) | {"unknown"}
        known_types.update(doc["doc_type"] for doc in payload["documents"])
        unknown_types = sorted(set(doc_types) - known_types)
        if unknown_types:
            raise TodocError(
                f"Unknown document types: {', '.join(unknown_types)}. See types list.",
                EXIT_USAGE, "docs.unknown_type")
        known_statuses = {status for descriptor in ctx.registry_types.doc_types.values()
                          for status in (descriptor.get("allowed_statuses") or [])}
        known_statuses.update(doc.get("lifecycle_status") for doc in payload["documents"]
                              if doc.get("lifecycle_status"))
        unknown_statuses = sorted((set(statuses) | set(statuses_not)) - known_statuses)
        if unknown_statuses:
            raise TodocError(
                f"Unknown document statuses: {', '.join(unknown_statuses)}.",
                EXIT_USAGE, "docs.unknown_status")
        failures = (_document_read_failures(payload, within_paths) if "within_resolved" in meta["scope"]
                    else document_read_failures(payload, within))
        if failures:
            emit(Envelope.collection(meta, [], diagnostics=failures), output)
            raise click.exceptions.Exit(EXIT_INCOMPLETE)
        declared = _document_filter_fields(ctx, doc_types)
        within_arg: str | tuple[str, ...] = within_paths[0] if len(within_paths) == 1 else within_paths
        if filter_fields:
            candidates = matching_documents(
                payload["documents"], within_arg, doc_types, file_format,
                dir_types=dir_types, archive_scope=eff_scope,
            )
            observed = {key for doc in candidates for key in doc["attributes"] if isinstance(key, str)}
            emit(Envelope(True, {"meta": meta, "executed": False,
                                 "result": {"fields": sorted(observed | declared.keys()),
                                            "operators": OPERATORS, "declared": declared}},
                          schema_version=2, guidance=guidance_for([])), output)
            return
        project_totals: dict[str | None, int] = {}
        disabled_counts: dict[str, int] = {}
        items, total, next_cursor = list_documents(
            payload, types=doc_types, within=within_arg, tag=tag, any_tags=any_tags, all_tags=all_tags,
            file_format=file_format, statuses=statuses, status_missing=status_missing,
            attributes=attributes, filter_file=filter_file, declared=declared, limit=limit, cursor=cursor,
            origin=origin, dir_types=dir_types, archive_scope=eff_scope, statuses_not=statuses_not,
            scope=project_scope, project_totals=project_totals,
            disabled_mode=disabled, reason_of=_disabled_reason(ctx), disabled_counts=disabled_counts,
        )
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=total, returned=len(items),
                truncated=next_cursor is not None, next_cursor=next_cursor,
                disabled_mode=disabled, hidden_disabled=disabled_counts.get("hidden", 0))
    diagnostics = []
    if view != "flat":
        diagnostics.append({"code": "view.fallback", "severity": "info", "path": "",
                            "message": "The available view for docs list is flat."})
    rows = [project_fields(item, fields + _MARK_FIELDS) for item in items]
    groups = None
    if project_scope.layout == "projects":
        groups = group_by_project([{**row, "project": item["project"]} for row, item in zip(rows, items)],
                                  project_scope, project_totals)
        if "project" not in fields:
            for group in groups:
                group["items"] = [{k: v for k, v in row.items() if k != "project"} for row in group["items"]]
    emit(Envelope.collection(meta, rows, diagnostics=diagnostics, groups=groups), output)


def _known_dir_types(ctx: DatasetContext, payload: dict[str, Any]) -> set[str]:
    known = set(ctx.registry_types.dir_types) | {"unknown"}
    known.update(f["dir_type"] for f in payload.get("folders") or [])
    known.update(doc.get("dir_type", "unknown") for doc in payload.get("documents") or [])
    return known


def _document_read_failures(payload: dict[str, Any], within: str | tuple[str, ...]) -> list[dict[str, Any]]:
    codes = {"file.unsupported", "file.permission_denied", "file.unreadable",
             "markdown.front_matter.yaml_unsafe"}
    scopes = (within,) if isinstance(within, str) else within
    return [
        {**item, "severity": "error"} for item in payload["diagnostics"]
        if item["code"] in codes
        and any(w == "." or item["path"] == w or item["path"].startswith(w + "/") for w in scopes)
    ]
def _document_filter_fields(ctx: DatasetContext, types: tuple[str, ...]) -> dict[str, Any]:
    fields = {key: {"type": "string"} for key in ("id", "title", "doc_type", "lang", "status")}
    fields.update({key: {"type": "string", "format": "date"} for key in ("created", "updated")})
    fields.update({key: {"type": "array", "items": {"type": "string"}} for key in ("tags", "related")})
    schemas = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "doc_type", _doc_types_of)
    for type_id in types or tuple(schemas):
        if type_id in schemas:
            fields.update(schemas[type_id][0].get("properties", {}))
    common = load_metadata_schema(ctx.root)
    if common is not None:
        fields.update(common.get("properties", {}))
    return fields


def _collection_meta(command: str = "docs list", view: str = "flat") -> dict[str, Any]:
    return {
        "command": command, "scope": None, "requested_view": view, "actual_view": view,
        "complete": False, "total": None, "returned": 0, "truncated": False, "next_cursor": None,
    }


def _emit_flat_page(meta: dict[str, Any], items: list[dict[str, Any]], selection: list[Any],
                    fields: tuple[str, ...], limit: int, cursor: str | None, output: str, *,
                    diagnostics: list[dict[str, Any]] | None = None) -> None:
    if limit == 0:
        if cursor is not None:
            raise TodocError("A count-only request does not accept a cursor.", EXIT_USAGE, "cursor.invalid")
        rows, next_cursor = [], None
    else:
        rows, next_cursor = page(items, selection, limit, cursor)
    meta.update(complete=True, total=len(items), returned=len(rows),
                truncated=next_cursor is not None or (limit == 0 and bool(items)), next_cursor=next_cursor)
    emit(Envelope.collection(meta, [project_fields(row, fields) for row in rows],
                            diagnostics=[*(diagnostics or []), *_view_diagnostics(meta)]), output)


def _view_diagnostics(meta: dict[str, Any]) -> list[dict[str, Any]]:
    requested, actual = meta["requested_view"], meta["actual_view"]
    if requested == actual:
        return []
    return [{"code": "view.fallback", "severity": "info", "path": "",
             "message": f"View {requested!r} is unavailable. Returned {actual} output."}]


def _emit_collection_error(meta: dict[str, Any], code: str, message: str, output: str, *,
                          next_actions: list[dict[str, Any]] | None = None) -> None:
    envelope = Envelope.collection(meta, [], diagnostics=[
        {"code": code, "severity": "error", "message": message, "path": ""}
    ])
    command = meta["command"]
    envelope.next_actions = [{"argv": ["todoc", *command.split(), "--help"], "purpose": command}]
    if code == "fields.unknown":
        envelope.next_actions.insert(0, {
            "argv": ["todoc", "docs", "list", "--fields-help"],
            "purpose": "Показать доступные поля документов"})
    if code == "query.namespace_mismatch":
        envelope.next_actions.insert(0, {
            "argv": ["todoc", "docs", "list", "--origin", "document"],
            "purpose": "Обзор документов вместо записей"})
    if next_actions:
        envelope.next_actions = next_actions
    emit(envelope, output)


_SEARCH_FIELDS = ("id", "path", "title", "doc_type", "status", "heading_path", "rank", "relevance",
                  "matched_terms", "snippet")


@docs.command("search", cls=AttributeFilterCommand)
@scope_options
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--doc-type", "types", multiple=True, help="Effective document type; separate alternatives by |.")
@click.option("--type", "types_deprecated", multiple=True, deprecated=True, help="Deprecated: use --doc-type.")
@click.option("--dir-type", "dir_types_opt", multiple=True, help="Effective directory type; separate alternatives by |.")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default=None,
              help="Archive visibility scope (default: active).")
@click.option("--query")
@click.option("--budget", type=click.IntRange(min=1),
              help="Maximum UTF-8 bytes of the serialized result items (envelope excluded).")
@click.option("--limit", type=click.IntRange(1, 1000), default=10)
@click.option("--within", default=".")
@click.option("--cursor")
@click.option("--tag", help="Match one exact tag.")
@click.option("--tag-in", multiple=True, help="Match at least one tag, separated by |.")
@click.option("--tag-all", multiple=True, help="Match every tag, separated by |.")
@click.option("--file-format", type=click.Choice(["markdown", "json", "csv", "opaque"]))
@click.option("--attribute", "attributes", type=(str, str), multiple=True)
@click.option("--filter-file", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--view", default="flat")
def docs_search(roots: tuple[str, ...], output: str, no_input: bool, types: tuple[str, ...],
               types_deprecated: tuple[str, ...], dir_types_opt: tuple[str, ...],
               archive_scope: str | None, query: str | None,
                budget: int | None, limit: int, within: str, cursor: str | None,
                tag: str | None, tag_in: tuple[str, ...], tag_all: tuple[str, ...], file_format: str | None,
                attributes: tuple[tuple[str, str], ...], filter_file: Path | None,
                include: str | None, exclude: str | None, view: str) -> None:
    """Search document text or apply metadata filters with --attr-NAME 'value1|value2'."""
    types = _type_precondition(types, types_deprecated)
    disabled = _disabled_mode()
    meta = _collection_meta("docs search", view)
    meta["actual_view"] = "flat"
    budget_meta: dict[str, Any] | None = None
    if query is None and not any((types, dir_types_opt, archive_scope, tag, tag_in, tag_all, file_format, attributes, filter_file, within != ".")):
        emit(Envelope(True, {
            "meta": meta, "executed": False,
            "result": {"input": "Pass --query or a metadata filter.", "fields": _SEARCH_FIELDS},
        }, schema_version=2, guidance=guidance_for([])), output)
        return
    try:
        if query is not None and not query.strip():
            raise TodocError("--query must not be empty.", EXIT_USAGE, "usage.error")
        within_paths = normalize_scopes(within)
        scope_meta: str | list[str] = within_paths[0] if len(within_paths) == 1 else list(within_paths)
        allowed_fields = _SEARCH_FIELDS + ("dir_type", "archived")
        fields = selected_fields(allowed_fields, include, exclude, structural=("id", "path"))
        if include is None:
            fields = tuple(f for f in fields if f not in ("dir_type", "archived"))
        doc_types = split_values(types)
        any_tags = split_values(part.casefold() for part in tag_in)
        all_tags = split_values(part.casefold() for part in tag_all)
        resolved = resolve_roots(_effective_roots(roots))
        if len(resolved) != 1:
            raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "docs.multiple_roots")
        ctx = DatasetContext(resolved[0])
        meta["scope"] = {"dataset_id": ctx.dataset_id, "within": scope_meta}
        project_scope = _scope(ctx)
        scoped = project_scope.layout == "projects"
        meta["scope"].update(_scope_meta(project_scope))
        scoped_paths = _scoped_within(ctx, project_scope, within_paths, existing_only=True)
        if scoped_paths != within_paths:
            meta["scope"]["within_resolved"] = list(scoped_paths)
            within_paths = scoped_paths
        payload = ctx.read_index(sections=("folders",))
        folder_types = {f["path"]: f["dir_type"] for f in payload["folders"]}
        dir_types = parse_pipe_filter(
            dir_types_opt,
            allowed=_known_dir_types(ctx, payload),
            unknown_code="usage.unknown_value",
        )
        eff_scope = resolve_archive_scope(
            archive_scope,
            explicit_scope=archive_scope is not None,
            dir_types=dir_types,
            within_paths=within_paths,
            folder_types=folder_types,
        )
        known_types = set(ctx.registry_types.doc_types) | {"unknown"}
        known_types.update(doc["doc_type"] for doc in payload["documents"])
        unknown_types = sorted(set(doc_types) - known_types)
        if unknown_types:
            raise TodocError(
                f"Unknown document types: {', '.join(unknown_types)}. See types list.",
                EXIT_USAGE, "docs.unknown_type")
        for w_path in within_paths:
            if w_path not in ("", ".") and not (ctx.root / w_path).is_dir():
                raise TodocError(f"Path not found in dataset: {w_path}", EXIT_USAGE, "usage.path_not_found")
        if failures := _document_read_failures(payload, within_paths):
            emit(Envelope.collection(meta, [], diagnostics=failures), output)
            raise click.exceptions.Exit(EXIT_INCOMPLETE)
        within_arg: str | tuple[str, ...] = within_paths[0] if len(within_paths) == 1 else within_paths
        candidates = matching_documents(
            payload["documents"], within_arg, doc_types, file_format,
            dir_types=dir_types, archive_scope=eff_scope,
        )
        candidates, conditions = select_document_attributes(
            candidates, _document_filter_fields(ctx, doc_types), attributes, filter_file, tag, any_tags, all_tags,
        )
        closed: list[dict[str, Any]] = []
        if scoped:
            # Задача 10: закрытые проекты не попадают в выдачу; их совпадения — только подсказка.
            closed = [doc for doc in candidates
                      if project_of(doc["path"]) is not None and not scope_allows(project_scope, project_of(doc["path"]))]
            candidates = [doc for doc in candidates if scope_allows(project_scope, project_of(doc["path"]))]
            fields = (*fields, "project")
        reason_of = _disabled_reason(ctx)
        hidden_docs = [doc for doc in candidates if reason_of(doc["path"])] if disabled == "hide" else []
        candidates, _ = select(candidates, disabled, lambda doc: reason_of(doc["path"]))
        hidden = len(hidden_docs)
        if query is not None and hidden_docs:
            _, hidden, _ = LexicalRetriever(ctx.root).search(
                [doc for doc in hidden_docs if doc["format"] != "opaque"], query, limit=1, budget=None,
                offset=0, verify_sources=True, scope=eff_scope, dir_types=dir_types, disabled_mode="include",
            )
        meta.update(disabled_mode=disabled, hidden_disabled=hidden)
        fields = (*fields, *_MARK_FIELDS)
        metadata = {doc["document_id"]: doc for doc in candidates}
        selection = [2, "docs search", ctx.dataset_id, payload["corpus_digest"], within_arg,
                     doc_types, dir_types, eff_scope, file_format, tag, any_tags, all_tags, conditions, query]
        if scoped:
            selection.append(_scope_selection(project_scope))
        if disabled != "hide":
            selection.append(["disabled", disabled])
        closed_slug: str | None = None
        if query is None:
            candidates.sort(key=lambda doc: (project_rank(project_scope, project_of(doc["path"])) if scoped
                                             else (0, ""), doc["path"], doc["document_id"]))
            selected, next_cursor = page(candidates, selection, limit, cursor)
            total = len(candidates)
            items = [
                project_fields(
                    {"id": doc["document_id"], "path": doc["path"], "title": doc["title"],
                     "doc_type": doc["doc_type"], "dir_type": doc.get("dir_type", "unknown"),
                     "archived": bool(doc.get("archived", False)),
                     "status": doc.get("lifecycle_status"), "project": project_of(doc["path"]),
                     **{key: doc[key] for key in _MARK_FIELDS if key in doc}},
                    fields,
                )
                for doc in selected
            ]
            if not candidates and closed:
                closed_slug = project_of(min(closed, key=lambda doc: doc["path"])["path"])
        else:
            key = selection_key(selection)
            offset = cursor_offset(cursor, key)
            searchable = [doc for doc in candidates if doc["format"] != "opaque"]
            if scoped:
                # Порядок проектов (фокус → остальные → core) важнее ранга: берём все
                # совпадения, стабильно сортируем по проекту и только потом режем страницу.
                every, total, _ = LexicalRetriever(ctx.root).search(
                    searchable, query, limit=max(len(searchable), 1), budget=None,
                    offset=0, verify_sources=True, scope=eff_scope, dir_types=dir_types, disabled_mode=disabled,
                )
                every.sort(key=lambda hit: project_rank(project_scope, project_of(hit.path)))
                hits = [dataclasses.replace(hit, rank=index) for index, hit in
                        enumerate(every[offset:offset + limit], start=offset + 1)]
                if not total and closed:
                    found, _, _ = LexicalRetriever(ctx.root).search(
                        [doc for doc in closed if doc["format"] != "opaque"], query, limit=1, budget=None,
                        offset=0, verify_sources=True, scope=eff_scope, dir_types=dir_types,
                    )
                    closed_slug = project_of(found[0].path) if found else None
            else:
                hits, total, _ = LexicalRetriever(ctx.root).search(
                    searchable, query, limit=limit, budget=None,
                    offset=offset, verify_sources=True,
                    scope=eff_scope, dir_types=dir_types, disabled_mode=disabled,
                )
            if cursor is not None and offset >= total:
                raise TodocError("Cursor is outside this selection.", EXIT_USAGE, "cursor.invalid")
            items = []
            for hit in hits:
                doc = metadata.get(hit.id, {})
                items.append(project_fields(
                    {**hit.to_dict(), "doc_type": doc.get("doc_type"),
                     "dir_type": doc.get("dir_type", "unknown"),
                     "archived": bool(doc.get("archived", False)),
                     "status": doc.get("lifecycle_status"), "project": project_of(hit.path),
                     **{key: doc[key] for key in _MARK_FIELDS if key in doc}},
                    fields,
                ))
            next_cursor = next_page_cursor(key, offset + len(items), total)
            if budget is not None:
                items, used_bytes, exhausted = fit_search_items(items, budget)
                budget_meta = {"limit": budget, "used_bytes": used_bytes, "exhausted": exhausted}
                if exhausted:
                    next_cursor = (next_page_cursor(key, offset + len(items), total)
                                   if items else None)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=total, returned=len(items),
                truncated=next_cursor is not None or bool(budget_meta and budget_meta["exhausted"]),
                next_cursor=next_cursor)
    if budget_meta is not None:
        meta["budget"] = budget_meta
    diagnostics = []
    if view != "flat":
        diagnostics.append({"code": "view.fallback", "severity": "info", "path": "",
                            "message": "The available view for docs search is flat."})
    groups = None
    if scoped:
        totals: dict[str | None, int] = {}
        if query is None:
            for doc in candidates:
                totals[project_of(doc["path"])] = totals.get(project_of(doc["path"]), 0) + 1
        else:
            for hit in every:
                totals[project_of(hit.path)] = totals.get(project_of(hit.path), 0) + 1
        groups = group_by_project(items, project_scope, totals)
    response = Envelope.collection(meta, items, diagnostics=diagnostics, groups=groups)
    if items:
        first_id = items[0]["id"]
        if sum(doc["document_id"] == first_id for doc in payload["documents"]) == 1:
            response.next_actions = [
                {"argv": _root_argv(roots) + ["docs", "read", "--id", first_id, "--output", "json"],
                 "purpose": "Прочитать выбранный документ"}
            ]
    else:
        response.next_actions = _closed_project_hint(roots, closed_slug)
    emit(response, output)


@docs.command("read", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "doc_id")
@click.option("--section", default=None)
@click.option("--anchor", default=None)
@click.option("--line-range", default=None)
@click.option("--pointer", default=None)
@click.option("--columns", default=None)
@click.option("--rows", type=click.IntRange(min=1), default=None)
@click.option("--where", default=None)
@click.option("--budget", type=click.IntRange(min=1), default=None,
              help="Maximum Unicode characters of text (not JSON bytes). With an explicit budget, "
                   "headings/tags/related require --fields; coordinates and lines are preserved.")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
def docs_read(roots: tuple[str, ...], output: str, no_input: bool, doc_id: str | None, section: str | None,
              anchor: str | None, line_range: str | None, pointer: str | None, columns: str | None,
              rows: int | None, where: str | None, budget: int | None,
              include: str | None, exclude: str | None) -> None:
    """Bounded projection read (section/pointer/columns)."""
    meta = {"command": "docs read", "scope": None}
    if doc_id is None:
        emit(Envelope(True, {"meta": meta, "executed": False, "result": {"input": "Pass --id."}},
                      schema_version=2, guidance=guidance_for([])), output)
        return
    resolved = resolve_roots(_effective_roots(roots))
    if len(resolved) != 1:
        raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "docs.multiple_roots")
    ctx = DatasetContext(resolved[0])
    payload = ctx.read_index(sections=("records",))
    # план entity-catalog З3/T5: fragment в id — синоним --section; конфликт — usage.error
    id_base, hash_sep, id_fragment = doc_id.partition("#")
    if hash_sep and section:
        raise TodocError("Фрагмент в --id и --section одновременно.", EXIT_USAGE, "usage.error")
    if hash_sep:
        doc_id, section = id_base, id_fragment
    matches = [item for item in payload["documents"] if item["document_id"] == doc_id]
    resolved_from: str | None = None
    if not matches:
        # A record id resolves through its documented ``source_path`` to the md document,
        # so an agent that only has the mirror id does not have to grep for the path.
        record = next((item for item in payload.get("records") or []
                       if item.get("record_id") == doc_id), None)
        source = (record.get("data") or {}).get("source_path") if record else None
        if source:
            matches = [item for item in payload["documents"] if item["path"] == source]
            resolved_from = doc_id
            if matches:
                doc_id = matches[0]["document_id"]
    if not matches:
        raise ValidationError(f"Document not found: {doc_id}", "docs.not_found")
    if len(matches) != 1:
        raise ValidationError(f"Multiple documents share {doc_id!r}.", "docs.ambiguous_id")
    doc = matches[0]
    project_scope = _scope(ctx)
    _ensure_in_scope(project_scope, doc["path"])
    text = read_verified_text(ctx.root, doc["path"], doc["hash"])
    data: dict[str, Any] = {"dataset_id": ctx.dataset_id, "id": doc_id, "path": doc["path"],
                            "format": doc["format"], "doc_type": doc["doc_type"], "hash": doc["hash"],
                            "resolved_from": resolved_from}
    if project_scope.layout == "projects":
        data["project"] = project_of(doc["path"])
    data.update(project_document(
        doc, text, section=section, anchor=anchor, line_range=line_range,
        pointer=pointer, columns=columns, rows=rows, where=where, budget=budget))
    provenance = ("dataset_id", "id", "path", "format", "doc_type", "hash",
                  "section", "heading_path", "line_start", "line_end", "section_total_lines", "truncated")
    if include is not None and doc["format"] in ("markdown", "json"):
        data["attributes"] = doc["attributes"]
    fields = selected_fields(tuple(data), include, exclude, structural=provenance)
    omitted = []
    if budget is not None and include is None:
        omitted = [name for name in fields if name in ("headings", "tags", "related")]
        fields = tuple(name for name in fields if name not in omitted)
    result = project_fields(data, fields)
    if (reason := _disabled_reason(ctx)(doc["path"])) is not None:  # direct reads are not filtered, only marked
        result.update(disabled=True, disabled_by=reason)
    meta.update(scope={"dataset_id": ctx.dataset_id, "path": doc["path"], **_scope_meta(project_scope)})
    if budget is not None:
        meta["budget"] = {"limit": budget, "unit": "unicode_characters",
                          "text_used": len(result.get("text", "")),
                          "text_truncated": data["truncated"], "omitted_fields": omitted}
    response = Envelope.result(meta, result)
    if omitted:
        response.guidance = guidance_for([], codes=("docs.read.metadata_budget",))
        response.next_actions = [{
            "argv": ["todoc", "docs", "read", "--root", str(ctx.root), "--id", doc_id,
                     "--budget", str(budget), "--fields", ",".join(omitted)],
            "purpose": "docs.read.metadata_budget",
        }]
    _attach_offered_flows(response, *_offered_flows(ctx, payload, [("doc_type", doc["doc_type"]),
                                                                   ("dir_type", doc.get("dir_type"))]))
    emit(response, output)


@docs.command("suggest", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--query", "q", help="Search for a place to file or find documents.")
@click.option("--limit", type=click.IntRange(1, 1000), default=5)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--within", default=".")
@click.option("--dir-type", "dir_types_opt", multiple=True, help="Effective directory type; separate alternatives by |.")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default=None,
              help="Archive visibility scope (default: active).")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--cursor")
def docs_suggest(roots: tuple[str, ...], q: str | None, limit: int, output: str, no_input: bool,
                 within: str, dir_types_opt: tuple[str, ...], archive_scope: str | None,
                 include: str | None, exclude: str | None, cursor: str | None) -> None:
    """Rank folders using their declared titles, tags and aliases."""
    meta = _collection_meta("docs suggest")
    if q is None:
        emit(Envelope(True, {"meta": meta, "executed": False, "result": {"input": "Pass --query."}},
                      schema_version=2, guidance=guidance_for([])), output)
        return
    if not q.strip():
        raise TodocError("Пустой запрос: укажите --query.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "docs")
    within_paths = normalize_scopes(within)
    scope_meta: str | list[str] = within_paths[0] if len(within_paths) == 1 else list(within_paths)
    meta["scope"] = {"dataset_id": ctx.dataset_id, "within": scope_meta}
    payload = ctx.read_index(sections=("folders",))
    folder_types = {f["path"]: f["dir_type"] for f in payload["folders"]}
    dir_types = parse_pipe_filter(
        dir_types_opt,
        allowed=_known_dir_types(ctx, payload),
        unknown_code="usage.unknown_value",
    )
    eff_scope = resolve_archive_scope(
        archive_scope,
        explicit_scope=archive_scope is not None,
        dir_types=dir_types,
        within_paths=within_paths,
        folder_types=folder_types,
    )
    folder_configs, findings = load_folder_configs(ctx.root)
    related = {}
    for key, config in folder_configs.items():
        if not any(w == "." or key == w or key.startswith(w + "/") for w in within_paths):
            continue
        f_arch = is_archived_path(key, folder_types)
        f_dtype = folder_types.get(key, "unknown")
        if f_dtype == "unknown":
            f_dtype = effective_dir_type(key, folder_types)
        if not matches_scope(f_arch, eff_scope):
            continue
        if not matches_dir_types(f_dtype, f_arch, dir_types):
            continue
        related[key] = config
    if findings:
        errors = [{**finding, "severity": "error"} for finding in findings]
        emit(Envelope.collection(meta, [], diagnostics=errors), output)
        raise click.exceptions.Exit(EXIT_INCOMPLETE)
    candidates, discarded = score_folder_configs(related, q)
    fields = selected_fields(("path", "title", "description", "score", "reason", "order"),
                             include, exclude, structural=("path",))
    selected, next_cursor = page(
        candidates, [2, "docs suggest", ctx.dataset_id, within_paths, dir_types, eff_scope, q, candidates, discarded],
        limit, cursor,
    )
    meta.update(complete=True, total=len(candidates), returned=len(selected), truncated=next_cursor is not None,
                next_cursor=next_cursor, query=q, threshold=0.25, discarded_total=len(discarded))
    response = Envelope.result(meta, {"items": [project_fields(row, fields) for row in selected],
                                      "discarded": discarded[:50]})
    if selected:
        response.next_actions = [
            {"argv": _root_argv(roots) + ["explain-path", selected[0]["path"]],
             "purpose": "Объяснить выбранную папку"}
        ]
    emit(response, output)


@docs.command("links", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--limit", type=click.IntRange(1, 1000), default=20)
@click.option("--no-input", is_flag=True)
@click.option("--within", default=".")
@click.option("--cursor")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
def docs_links(roots: tuple[str, ...], output: str, no_input: bool, limit: int, within: str,
               cursor: str | None, include: str | None, exclude: str | None) -> None:
    """Audit broken local Markdown links with source coordinates."""
    meta = _collection_meta("docs links")
    try:
        ctx = _single_context(roots, "docs")
        scope = normalize_scope(within)
        meta["scope"] = {"dataset_id": ctx.dataset_id, "within": scope}
        fields = selected_fields(("source", "target", "kind", "line", "column"), include, exclude,
                                 structural=("source", "line", "column"))
        payload = ctx.read_index(sections=("records",))
        if failures := document_read_failures(payload, scope):
            emit(Envelope.collection(meta, [], diagnostics=failures), output)
            raise click.exceptions.Exit(EXIT_INCOMPLETE)
        documents = payload["documents"]
        record_ids = {record["record_id"] for record in payload["records"]}
        paths = {doc["path"] for doc in documents}
        by_basename, _ = _basename_index(paths)
        total_links = 0
        broken = []
        for doc in matching_documents(documents, scope, (), "markdown"):
            source = doc["path"]
            text = read_verified_text(ctx.root, source, doc["hash"])
            for link in parse_markdown(text).links:
                if link.is_wikilink:
                    if not link.target:
                        continue
                    kind = "wikilink"
                    exists = link.target in record_ids or bool(_wikilink_candidates(link.target, by_basename,
                                                                                    source_path=source))
                else:
                    target = resolve_link_target(source, link.target, parsed=True)
                    if target is None:
                        continue
                    kind = "md"
                    exists = target in paths or link.target in record_ids
                    if (not exists and ctx.ignore_matcher.has_rules
                            and (is_skill_source(source)
                                 or doc.get("doc_type") in {"agent-skill", "agent_skill", "skill"})):
                        disk_target = ctx.root / target
                        exists = is_within_root(ctx.root, disk_target) and disk_target.exists()
                total_links += 1
                if not exists:
                    broken.append({"source": source, "target": link.target, "kind": kind,
                                   "line": link.line, "column": link.column})
        selected, next_cursor = page(broken, [2, "docs links", ctx.dataset_id, payload["corpus_digest"], scope],
                                     limit, cursor)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(broken), total_links=total_links, returned=len(selected),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    emit(Envelope.collection(meta, [project_fields(item, fields) for item in selected]), output)


@docs.command("dedupe", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--doc-type", "doc_type", default="bug_report", show_default=True,
              help="Type of the documents to compare.")
@click.option("--id", "focus_id", help="Only pairs with this document (e.g. a report just filed).")
@click.option("--min-score", type=click.FloatRange(0.0, 1.0), default=DEDUPE_MIN_SCORE, show_default=True)
@click.option("--limit", type=click.IntRange(1, 1000), default=DEDUPE_LIMIT, show_default=True)
@click.option("--within", default=".")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default="all", show_default=True,
              help="Archive visibility scope: duplicates are often already archived.")
@click.option("--cursor")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
def docs_dedupe(roots: tuple[str, ...], output: str, no_input: bool, doc_type: str, focus_id: str | None,
                min_score: float, limit: int, within: str, archive_scope: str, cursor: str | None,
                include: str | None, exclude: str | None) -> None:
    """Rank likely duplicate pairs by steps, codes, component and wording (read-only)."""
    meta = _collection_meta("docs dedupe")
    try:
        ctx = _single_context(roots, "docs")
        scope = normalize_scope(within)
        meta["scope"] = {"dataset_id": ctx.dataset_id, "within": scope, "doc_type": doc_type,
                         "archive_scope": archive_scope}
        fields = selected_fields(("score", "a", "b", "a_path", "b_path", "a_title", "b_title", "shared"),
                                 include, exclude, structural=("a", "b"))
        payload = ctx.read_index(sections=("folders",))
        if failures := document_read_failures(payload, scope):
            emit(Envelope.collection(meta, [], diagnostics=failures), output)
            raise click.exceptions.Exit(EXIT_INCOMPLETE)
        folder_types = {f["path"]: f["dir_type"] for f in payload["folders"]}
        spec = identity_specs(ctx.registry_types.doc_types).get(doc_type)
        prints = []
        for doc in matching_documents(payload["documents"], scope, (doc_type,), "markdown"):
            if not matches_scope(is_archived_path(doc["path"], folder_types), archive_scope):
                continue
            attrs = {**(doc.get("attributes") or {}), "title": doc.get("title") or ""}
            text = read_verified_text(ctx.root, doc["path"], doc["hash"])
            prints.append(dedupe_fingerprint(doc["document_id"], doc["path"], text, attrs,
                                             identifier=spec.identifier(doc["path"]) if spec else "",
                                             duplicate_of=identifier_value(attrs.get(DUPLICATE_OF_FIELD))))
        if focus_id is not None and focus_id not in {p.doc_id for p in prints}:
            raise ValidationError(f"Document {focus_id!r} is not a {doc_type} in the selected scope.",
                                  "docs.dedupe_focus_unknown")
        pairs = dedupe_candidates(prints, focus=focus_id, min_score=min_score)
        selected, next_cursor = page(pairs, [2, "docs dedupe", ctx.dataset_id, payload["corpus_digest"], scope,
                                             doc_type, focus_id, min_score, archive_scope], limit, cursor)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(pairs), compared=len(prints), returned=len(selected),
                truncated=next_cursor is not None, next_cursor=next_cursor, min_score=min_score)
    response = Envelope.collection(meta, [project_fields(item, fields) for item in selected])
    if selected:
        top = selected[0]
        response.next_actions = [
            {"argv": _root_argv(roots) + ["docs", "read", "--id", top["a"], "--section", "## Шаги воспроизведения"],
             "purpose": "Сравнить шаги воспроизведения первой пары"},
        ]
    emit(response, output)


@docs.command("merge-duplicate", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--keep", "keep_id", required=True, help="Canonical report (document id); usually the earlier `found`.")
@click.option("--duplicate", "duplicate_id", required=True, help="Report that repeats it (document id).")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
def docs_merge_duplicate(roots: tuple[str, ...], output: str, no_input: bool, keep_id: str, duplicate_id: str,
                         preview: bool, apply_: bool, if_hash: str | None) -> None:
    """Склеить дубль: у дубля `status: duplicate` и `duplicate_of`, в «Заметки» канонического —
    ссылка на дубль и его шаги и доказательства, которых там нет; живые ссылки на дубль — на канонический.

    План slug-ids-instead-of-numbers, задача 15. Без --apply — превью с `plan_hash`; запись —
    `--apply --if-hash <plan_hash>`. Архивные документы и сгенерированные витрины не правятся;
    `duplicate_of` других дублей дубля переводится на канонический (без цепочек).
    """
    del no_input
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "docs")
    payload = ctx.read_index(sections=("folders", "records"))
    keep, dup = _status_document(payload, keep_id), _status_document(payload, duplicate_id)
    spec = identity_specs(ctx.registry_types.doc_types).get(dup["doc_type"])
    problem = ("--keep и --duplicate называют один документ" if keep_id == duplicate_id
               else "оба документа должны быть одного вида" if keep["doc_type"] != dup["doc_type"]
               else f"у вида {dup['doc_type']!r} нет identity.duplicate_status"
               if spec is None or not spec.duplicate_status else None)
    if problem is not None:
        raise ValidationError(f"docs merge-duplicate: {problem}.", "docs.merge_duplicate_invalid")
    keep_ref, dup_ref = spec.identifier(keep["path"]), spec.identifier(dup["path"])
    dup_attrs = dup.get("attributes") or {}
    if identifier_value(dup_attrs.get(DUPLICATE_OF_FIELD)) in (keep_ref, keep_id):
        raise ValidationError(f"{duplicate_id} уже дубль {keep_ref}.", "docs.merge_duplicate_invalid")
    descriptor = ctx.registry_types.doc_types.get(dup["doc_type"]) or {}
    allowed = descriptor.get("allowed_statuses")
    if isinstance(allowed, list) and allowed and spec.duplicate_status not in allowed:
        raise ValidationError(f"Статус {spec.duplicate_status!r} не входит в allowed_statuses типа "
                              f"{dup['doc_type']!r}", "docs.status_not_allowed")
    texts = {doc["path"]: read_verified_text(ctx.root, doc["path"], doc["hash"]) for doc in (keep, dup)}
    today = utc_date()
    changed: dict[str, tuple[str, str]] = {}
    dup_text = set_metadata(set_metadata(texts[dup["path"]], "status", spec.duplicate_status),
                            DUPLICATE_OF_FIELD, keep_ref)
    changed[dup["path"]] = (texts[dup["path"]], bump_front_matter_updated(dup_text, today)[0])
    keep_text, carried = dedupe_merge_note(texts[keep["path"]], texts[dup["path"]], PurePosixPath(dup["path"]).stem,
                                           today)
    changed[keep["path"]] = (texts[keep["path"]], bump_front_matter_updated(keep_text, today)[0])
    folder_types = {f["path"]: f["dir_type"] for f in payload["folders"]}
    paths = {d["path"] for d in payload["documents"]}
    records = {r["record_id"] for r in payload.get("records", [])}
    indexes = wikilink_indexes(paths, dup["path"], keep["path"])
    links = retargeted = 0
    for doc in payload["documents"]:
        path, attrs = doc["path"], doc.get("attributes") or {}
        if path in changed or doc["format"] != "markdown" or attrs.get("generated") is True:
            continue
        chain = (doc["doc_type"] == dup["doc_type"]
                 and identifier_value(attrs.get(DUPLICATE_OF_FIELD)) in (dup_ref, duplicate_id))
        archived = is_archived_path(path, folder_types)
        if archived and not chain:
            continue
        before = read_verified_text(ctx.root, path, doc["hash"])
        after, count = (before, 0) if archived else rewrite_links(before, path, dup["path"], keep["path"], paths,
                                                                 records, indexes=indexes)
        if count:  # a link labelled with the old identifier keeps no stale label
            after = after.replace(f"[{dup_ref}](", f"[{keep_ref}](")
        if chain:
            after = set_metadata(after, DUPLICATE_OF_FIELD, keep_ref)
            retargeted += 1
        if after != before:
            links += count
            changed[path] = (before, bump_front_matter_updated(after, today)[0])
    plans = [WritePlan(dataset_id=ctx.dataset_id, target_path=path, new_content=after,
                       expected_hash="sha256:" + hashlib.sha256(before.encode("utf-8")).hexdigest(),
                       new_hash="sha256:" + hashlib.sha256(after.encode("utf-8")).hexdigest(),
                       basis=f"docs merge-duplicate --keep {keep_id} --duplicate {duplicate_id}")
             for path, (before, after) in changed.items()]
    plan_hash = selection_key([ctx.dataset_id, [plan.to_dict() for plan in plans]])
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The merge-duplicate plan is stale.", "write.hash_mismatch")
    warnings = []
    keep_found, dup_found = str((keep.get("attributes") or {}).get("found") or ""), str(dup_attrs.get("found") or "")
    if keep_found and dup_found and keep_found > dup_found:
        warnings.append({"dataset_id": ctx.dataset_id, "id": stable_id(keep["path"], "docs.merge_duplicate_keep_newer"),
                         "code": "docs.merge_duplicate_keep_newer", "severity": "warning", "path": keep["path"],
                         "message": f"Канонический обычно — более ранний по found: {keep_ref} найден {keep_found}, "
                                    f"{dup_ref} — {dup_found}. Поменяйте --keep и --duplicate, если это не намеренно."})
    result = {"keep": keep_id, "duplicate": duplicate_id, "duplicate_of": keep_ref,
              "status": spec.duplicate_status, "carried": carried, "links_rewritten": links,
              "duplicates_retargeted": retargeted, "files": [plan.target_path for plan in plans],
              "plan_hash": plan_hash, "applied": False}
    if not apply_:
        _emit_command_result(ctx, result, output, warnings or None, next_actions=[
            {"argv": _root_argv(roots) + ["docs", "merge-duplicate", "--keep", keep_id, "--duplicate", duplicate_id,
                                          "--apply", "--if-hash", plan_hash],
             "purpose": "Записать склейку по этому превью"}])
        return
    for plan in plans:
        apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    ctx.ensure_index()
    _emit_command_result(ctx, {**result, "applied": True}, output, warnings or None, next_actions=[
        {"argv": _root_argv(roots) + ["validate", "--root", str(ctx.root), "--all"],
         "purpose": "Проверить набор после склейки"}])


@docs.command("tree", cls=UnifiedCommand)
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--within", default=None)
@click.option("--dir-type", "dir_types_opt", multiple=True, help="Effective directory type; separate alternatives by |.")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default=None,
              help="Archive visibility scope (default: active).")
@click.option("--depth", "--max-depth", "max_depth", type=click.IntRange(min=0), default=3)
@click.option("--limit", type=click.IntRange(1, 1000), default=50)
@click.option("--cursor")
@click.option("--view", default="tree")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--match", "match_q", default=None,
              help="Фильтр папок Фазой A скоринга (.config.json): score ≥ 0.25, порядок score → order → путь.")
@click.option("--tag", help="Documents with this tag (a|b — any of them); folders stay above a match.")
@click.option("--tag-in", multiple=True, help="Match at least one tag, separated by |.")
@click.option("--tag-all", multiple=True, help="Match every tag, separated by |.")
@scope_options
def docs_tree(roots: tuple[str, ...], output: str, no_input: bool, within: str | None,
              dir_types_opt: tuple[str, ...], archive_scope: str | None,
              max_depth: int, limit: int, cursor: str | None, match_q: str | None,
              view: str, include: str | None, exclude: str | None, tag: str | None,
              tag_in: tuple[str, ...], tag_all: tuple[str, ...]) -> None:
    """Compact derived outline (folders + documents)."""
    disabled = _disabled_mode()
    meta = _collection_meta("docs tree", view)
    actual_view = view if view in ("tree", "flat") else "tree"
    meta["actual_view"] = actual_view
    try:
        within_paths = normalize_scopes(within or ".")
        tree_root = within_paths[0] if len(within_paths) == 1 else "."
        scope_meta: str | list[str] = within_paths[0] if len(within_paths) == 1 else list(within_paths)
        fields = selected_fields(
            ("id", "path", "kind", "title", "description", "order", "dir_type", "archived", "doc_type",
             "format", "status", "parse_status", "tags", "updated", "hash"),
            include, exclude, structural=("id", "path", "kind"),
        )
        resolved = resolve_roots(_effective_roots(roots))
        if len(resolved) != 1:
            raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "docs.multiple_roots")
        tag_terms = tag_filter_terms(tag, split_values(part.casefold() for part in tag_in),
                                     split_values(part.casefold() for part in tag_all))
        ctx = DatasetContext(resolved[0])
        meta["scope"] = {"dataset_id": ctx.dataset_id, "within": scope_meta}
        project_scope = _scope(ctx)
        meta["scope"].update(_scope_meta(project_scope))
        scoped_paths = _scoped_within(ctx, project_scope, within_paths, existing_only=True)
        if scoped_paths != within_paths:
            meta["scope"]["within_resolved"] = list(scoped_paths)
            within_paths = scoped_paths
            tree_root = within_paths[0] if len(within_paths) == 1 else "."
        items, cfg_diags, digest, eff_scope, dir_types = _tree_items(
            ctx, within_paths, max_depth, match_q, dir_types_opt=dir_types_opt, archive_scope=archive_scope,
            tag_terms=tag_terms, project_scope=project_scope,
        )
        if any(diagnostic["severity"] == "error" for diagnostic in cfg_diags):
            emit(Envelope.collection(meta, [], diagnostics=cfg_diags), output)
            raise click.exceptions.Exit(EXIT_INCOMPLETE)
        reason_of = _disabled_reason(ctx)
        items, hidden = select(items, disabled, lambda item: reason_of(item["path"]))
        meta.update(disabled_mode=disabled, hidden_disabled=hidden)
        rows, next_cursor = page(
            items, [2, "docs tree", ctx.dataset_id, digest, within_paths, dir_types, eff_scope, max_depth, match_q,
                    *([list(tag_terms)] if any(tag_terms) else []), items, cfg_diags,
                    *([_scope_selection(project_scope)] if project_scope.layout == "projects" else [])],
            limit, cursor,
        )
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(items), returned=len(rows), truncated=next_cursor is not None,
                next_cursor=next_cursor, max_depth=max_depth)
    if actual_view != view:
        cfg_diags.append({"code": "view.fallback", "severity": "info", "path": "",
                          "message": "The available views for docs tree are tree and flat."})
    projected = [project_fields(row, fields + _MARK_FIELDS) for row in rows]
    result = {"items": projected} if actual_view == "flat" else {"root": folder_tree(tree_root, projected)}
    emit(Envelope.result(meta, result, diagnostics=cfg_diags), output)


def _tree_items(
    ctx: DatasetContext,
    within_paths: tuple[str, ...],
    depth: int,
    match_q: str | None,
    *,
    dir_types_opt: tuple[str, ...] = (),
    archive_scope: str | None = None,
    tag_terms: tuple[tuple[str, ...], tuple[str, ...]] = ((), ()),
    project_scope: EffectiveScope | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, str, tuple[str, ...]]:
    payload = ctx.read_index(sections=("folders",))
    if project_scope is not None and project_scope.layout == "projects":
        # Задача 12: закрытые проекты не печатаются; контейнер ``projects`` остаётся,
        # пока в нём есть активные дети (у активного проекта всегда есть своя папка).
        payload = {**payload,
                   "folders": [f for f in payload["folders"]
                               if f["path"] == PROJECTS_DIR or _in_scope(project_scope, f["path"])],
                   "documents": [d for d in payload["documents"] if _in_scope(project_scope, d["path"])]}
    folder_types = {f["path"]: f["dir_type"] for f in payload["folders"]}
    dir_types = parse_pipe_filter(
        dir_types_opt,
        allowed=_known_dir_types(ctx, payload),
        unknown_code="usage.unknown_value",
    )
    eff_scope = resolve_archive_scope(
        archive_scope,
        explicit_scope=archive_scope is not None,
        dir_types=dir_types,
        within_paths=within_paths,
        folder_types=folder_types,
    )
    projects_layout = project_scope is not None and project_scope.layout == "projects"

    def in_depth(path: str, scope: str) -> bool:
        # bug-docs-tree-depth-counts-from-dataset-root: in a projects dataset the depth of the whole tree counts from each project folder.
        inner = project_relative(path) if projects_layout and scope == "." else None
        return within_depth(inner, ".", depth) if inner is not None else within_depth(path, scope, depth)

    folders = []
    for raw_f in payload["folders"]:
        if not any(in_depth(raw_f["path"], w) for w in within_paths):
            continue
        f_arch = is_archived_path(raw_f["path"], folder_types)
        f_dtype = raw_f["dir_type"] if raw_f["dir_type"] != "unknown" else effective_dir_type(raw_f["path"], folder_types)
        if not matches_scope(f_arch, eff_scope):
            continue
        if not matches_dir_types(f_dtype, f_arch, dir_types):
            continue
        f = dict(raw_f)
        f["archived"] = f_arch
        folders.append(f)
    documents = [
        d for d in payload["documents"]
        if any(in_depth(d["path"], w) for w in within_paths)
        and matches_scope(bool(d.get("archived", False)), eff_scope)
        and matches_dir_types(str(d.get("dir_type", "unknown")), bool(d.get("archived", False)), dir_types)
    ]
    if any(tag_terms):  # D8: documents first, then only folders above a match (any depth below them)
        tagged = {d["path"] for d in matching_documents(payload["documents"], within_paths, (), None,
                                                        dir_types=dir_types, archive_scope=eff_scope)
                  if tag_matches(d.get("tags", []), *tag_terms)}
        documents = [d for d in documents if d["path"] in tagged]
        folders = folders_with_documents(folders, tagged, within_paths)
    folder_configs, cfg_diags = load_folder_configs(ctx.root)
    for f in folders:  # плоские поля из .config.json ближайшего СВОЕГО конфига (null без него)
        fc = folder_configs.get(f["path"])
        f["title"] = fc.title if fc else None
        f["description"] = fc.description if fc else None
        f["order"] = fc.order if fc else None
    if match_q:
        candidates, _discarded = score_folder_configs(folder_configs, match_q)
        rank = {c["path"]: i for i, c in enumerate(candidates)}
        folders = [f for f in folders if f["path"] in rank]
        folders.sort(key=lambda f: rank[f["path"]])
    items = [{"id": f["folder_id"], "kind": "folder", **f} for f in folders]
    items.extend({
        **d, "id": d["document_id"], "kind": "document", "parse_status": d["status"],
        "status": d.get("lifecycle_status"),
    } for d in documents)
    return items, cfg_diags + _document_read_failures(payload, within_paths), payload["corpus_digest"], eff_scope, dir_types


_FLOW_SECTIONS = ("state", "steps", "table", "mermaid", "lineage", "terms")
# План entity-catalog З8: фрагменты записи flow, по которым --write ставит якоря
# derived_from (дрейф ловит `todoc stale`); отсутствующие в записи пропускаются.
_FLOW_ANCHOR_POINTERS = ("/states", "/outcomes", "/tree", "/relations")


def _flow_record(payload: dict[str, Any], ctx: DatasetContext, flow_id: str) -> dict[str, Any]:
    rec = next((r for r in payload["records"]
                if r.get("record_id") == flow_id and r.get("entity_type") in ("flow", AGENT_FLOW_TYPE)), None)
    if rec is None:
        raise ValidationError(f"Flow not found: {flow_id}", "docs.flow_not_found")
    del ctx
    return rec


def _typed_records(payload: dict[str, Any], entity_type: str) -> list[dict[str, Any]]:
    return [r["data"] for r in payload["records"]
            if r.get("entity_type") == entity_type and isinstance(r.get("data"), dict)]


@docs.group("flow")
def docs_flow() -> None:
    """Витрина и навигатор дерева решений флоу (entity-catalog T1/T2)."""


@docs_flow.command("render", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "flow_id", required=True)
@click.option("--section", type=click.Choice(_FLOW_SECTIONS), default=None,
              help="Одна секция витрины вместо полного markdown.")
@click.option("--write", "write_path", default=None, help="Материализовать витрину в файл (fm derived_from).")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def docs_flow_render(roots: tuple[str, ...], output: str, no_input: bool, flow_id: str,
                     section: str | None, write_path: str | None, preview: bool, apply_: bool,
                     if_hash: str | None, if_plan_hash: str | None) -> None:
    """Витрина флоу из записи: state machine, шаги (agent_flow), таблица решений, mermaid, lineage, термины."""
    del no_input
    _check_action_flags(preview, apply_)
    if apply_ and not write_path:
        raise TodocError("--apply requires --write.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "docs")
    payload = ctx.read_index(sections=("records",))
    rec = _flow_record(payload, ctx, flow_id)
    view = build_flow_view(rec["data"], rules=_typed_records(payload, "rule"),
                           terms=_typed_records(payload, "term"))
    if section:
        if write_path:
            raise TodocError("--section cannot be combined with --write.", EXIT_USAGE, "usage.error")
        if not view["sections"][section].strip():
            raise ValidationError(f"Section is empty for this flow: {section}", "docs.section_not_found")
        _emit_command_result(ctx, {"id": flow_id, "section": section,
                  "text": view["sections"][section]}, output)
        return
    if write_path:
        rel = normalize_scope(write_path)
        resolve_output_within(ctx.root, rel)  # --write не выходит за DATA_ROOT
        target = ctx.root / rel
        expected_hash: str | None = None
        today = utc_date()
        created = today
        if target.is_file():
            existing_fm = parse_markdown(target.read_text(encoding="utf-8")).front_matter
            if not isinstance(existing_fm, dict) or "derived_from" not in existing_fm:
                raise ConflictError(
                    f"Target is not a generated view (no derived_from): {rel}. "
                    "Ручной файл не перезаписывается.",
                    "docs.flow_render_not_derived")
            expected_hash = file_hash(target)
            created = str(existing_fm.get("created") or today)  # пересборка не сдвигает дату создания
        # Якоря — текущие хэши фрагментов записи: дрейф после правки видит stale.
        anchors = []
        for pointer in _FLOW_ANCHOR_POINTERS:
            value, status = fragment_hash(ctx.root, {"path": rec["path"], "pointer": pointer})
            if status == "ok" and value:
                anchors.append(f'"{rec["path"]}#{pointer}@{value}"')
        # Витрина агентного флоу — свой тип (agentflow_doc), если он есть в датасете:
        # поиск по flow_doc остаётся строго про бизнес-флоу.
        typed = ("doc_type: agentflow_doc\n"
                 if flow_id.startswith("agent_flow:") and "agentflow_doc" in ctx.registry_types.doc_types else "")
        # Полная шапка, как у interop export: витрина проходит схему метаданных датасета.
        fm = (f"---\nid: doc:{rel}\ntitle: {json.dumps(view['title'], ensure_ascii=False)}\n{typed}lang: ru\n"
              f"created: {created}\nupdated: {today}\nderived_from: [" + ", ".join(anchors) + "]\n---\n\n")
        disclaimer = (f"<!-- СГЕНЕРИРОВАНО: `todoc docs flow render --root . --id {flow_id} "
                      f"--write {rel}`. НЕ ПРАВИТЬ РУКАМИ — правки затрёт следующий рендер; "
                      "дрейф после правки записи ловит `todoc stale`. -->\n\n")
        content = fm + disclaimer + view["markdown"] + "\n"
        new_hash = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
        plan = WritePlan(dataset_id=ctx.dataset_id, target_path=rel, new_content=content,
                         expected_hash=expected_hash, new_hash=new_hash,
                         basis=f"flow render --write {flow_id}")
        plan_hash = selection_key([ctx.dataset_id, plan.to_dict()])
        if_hash = _cas_precondition(if_hash, if_plan_hash)
        if if_hash is not None and if_hash != plan_hash:
            raise ConflictError("The generated artifact plan is stale.", "write.hash_mismatch")
        if not apply_:
            _emit_command_result(ctx, {"path": rel, "plan": plan.preview_dict(), "plan_hash": plan_hash,
                                       "preview": True, "applied": False}, output)
            return
        apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
        ctx.ensure_index()
        _emit_command_result(ctx, {"id": flow_id, "written": rel, "hash": new_hash, "plan_hash": plan_hash, "applied": True,
                  "derived_from": len(anchors)}, output,
                 next_actions=[{"argv": _root_argv(roots) + ["stale"],
                                "purpose": "Проверить дрейф витрины"}])
        return
    _emit_command_result(ctx, {"id": flow_id, "title": view["title"], "actor": view["actor"],
              "sections": view["sections"], "markdown": view["markdown"]}, output,
             next_actions=[{"argv": _root_argv(roots) + ["docs", "flow", "walk", "--id", flow_id],
                            "purpose": "Пройти дерево решений"}])


@docs_flow.command("walk", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "flow_id", required=True)
@click.option("--at", default=None, help="Старт обхода с узла дерева (id узла).")
@click.option("--all-paths", is_flag=True, help="Все ациклические пути до терминалов вместо основного.")
def docs_flow_walk(roots: tuple[str, ...], output: str, no_input: bool, flow_id: str,
                   at: str | None, all_paths: bool) -> None:
    """Пройти дерево решений флоу: ветви по приоритету, props развилок, пути до терминалов."""
    del no_input
    ctx = _single_context(roots, "docs")
    payload = ctx.read_index(sections=("records",))
    rec = _flow_record(payload, ctx, flow_id)
    view = build_flow_view(rec["data"], at=at)
    data: dict[str, Any] = {"dataset_id": ctx.dataset_id, "id": flow_id, "at": at}
    if all_paths:
        data["paths"] = view["walk_all"]["paths"]
    else:
        data["steps"] = view["walk"]["steps"]
    _emit_command_result(ctx, data, output,
             next_actions=[{"argv": _root_argv(roots) + ["docs", "flow", "render", "--id", flow_id],
                            "purpose": "Показать витрину флоу целиком"}])


@docs.command("status", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "doc_ids", required=True, multiple=True,
              help="Документ; повторяемый — все проверяются до первой записи.")
@click.option("--set", "set_value", default=None, help="Новое значение статуса (без --set — чтение).")
@click.option("--basis", default=None,
              help="Основание смены статуса: фраза пользователя или ссылка на решение (поле status_basis).")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def docs_status(roots: tuple[str, ...], output: str, no_input: bool, doc_ids: tuple[str, ...],
                set_value: str | None, basis: str | None, preview: bool, apply_: bool, if_hash: str | None,
                if_plan_hash: str | None) -> None:
    """Чтение/смена статуса md-документа: fm `status`, набор — allowed_statuses его doc_type.

    План «скилы-взаимодействия» З2: точечная замена строки статуса без перестройки
    документа, `updated:` бампается (единый писатель created/updated), history-ревизия.
    Документ без поля status не получает его молча — set отказ (docs.no_status_field).
    Несколько `--id` (план bmad, задача 3): validate-all-before-write — все документы и
    допустимость статуса проверяются до первой записи; ответ получает список `items`.
    `--basis` (design-q-terminal-status-guard) пишет основание в `status_basis`; смена статуса без него убирает
    прежнее основание. Терминальный статус без основания у типа со `status_basis` проходит,
    но с предупреждением `status.basis_missing`.
    """
    del no_input
    _check_action_flags(preview, apply_)
    if len(set(doc_ids)) != len(doc_ids):
        raise TodocError("--id повторяется: каждый документ указывается один раз.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "docs")
    payload = ctx.read_index(sections=())
    docs = [_status_document(payload, doc_id) for doc_id in doc_ids]
    single = len(docs) == 1
    if set_value is None:
        if apply_ or basis is not None:
            raise TodocError("--apply and --basis require --set.", EXIT_USAGE, "usage.error")
        rows = [{"id": doc["document_id"], "status": _current_status(ctx, doc)} for doc in docs]
        _emit_command_result(ctx, rows[0] if single else {"items": rows}, output)
        return
    value = set_value.strip()
    if not value or value != set_value or "\n" in set_value:
        raise TodocError("--set ждёт одно значение статуса без обрамляющих пробелов",
                         EXIT_USAGE, "usage.error")
    basis = _status_basis_value(basis)
    plans = [_status_write(ctx, doc, value, basis) for doc in docs]
    warnings = [_basis_missing(ctx, doc["path"], value, ctx.registry_types.doc_types.get(doc["doc_type"]) or {})
                for doc in docs] if basis is None else []
    warnings = [item for item in warnings if item]
    plan_hash = selection_key([ctx.dataset_id, plans[0].to_dict()] if single
                              else [ctx.dataset_id, [plan.to_dict() for plan in plans]])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The status plan is stale.", "write.hash_mismatch")
    if not apply_:
        rows = [{"id": doc["document_id"], "status": value, "expected_hash": plan.expected_hash,
                 "new_hash": plan.new_hash} for doc, plan in zip(docs, plans)]
        result = ({**rows[0], "plan_hash": plan_hash, "applied": False} if single
                  else {"items": rows, "status": value, "plan_hash": plan_hash, "applied": False})
        _emit_command_result(ctx, {**result, **_basis_field(basis)}, output, warnings or None)
        return
    for plan in plans:
        apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    ctx.ensure_index()
    drift: dict[str, Any] = {}
    drift_actions: list[dict[str, Any]] = []
    for doc in docs:
        extra, actions = _drift_hint(ctx, doc["path"])
        drift.setdefault("dependents_drifted", []).extend(extra.get("dependents_drifted", []))
        drift_actions += actions
    drift = {key: list(dict.fromkeys(owners)) for key, owners in drift.items() if owners}
    rows = [{"id": doc["document_id"], "status": value, "new_hash": plan.new_hash, "applied": True}
            for doc, plan in zip(docs, plans)]
    result = {**rows[0], **drift} if single else {"items": rows, "status": value, "applied": True, **drift}
    _emit_command_result(ctx, {**result, **_basis_field(basis)}, output, warnings or None,
             next_actions=[*drift_actions[:5],
                           {"argv": _root_argv(roots) + ["validate", "--root", str(ctx.root), "--all"],
                            "purpose": "Проверить набор после смены статуса"}])


def _status_document(payload: dict[str, Any], doc_id: str) -> dict[str, Any]:
    doc = next((d for d in payload["documents"] if d["document_id"] == doc_id), None)
    if doc is None:
        raise ValidationError(f"Document not found: {doc_id}", "docs.not_found")
    return doc


def _current_status(ctx: DatasetContext, doc: dict[str, Any]) -> Any:
    if doc["format"] != "markdown":
        return None
    return parse_markdown((ctx.root / doc["path"]).read_text(encoding="utf-8")).front_matter.get("status")


def _status_basis_value(basis: str | None) -> str | None:
    """Normalized ``--basis``: one non-empty line (design-q-terminal-status-guard)."""
    if basis is None:
        return None
    value = basis.strip()
    if not value or "\n" in value or len(value) > 500:
        raise TodocError("--basis ждёт одну непустую строку до 500 символов.", EXIT_USAGE, "usage.error")
    return value


def _basis_field(basis: str | None) -> dict[str, str]:
    return {STATUS_BASIS_FIELD: basis} if basis is not None else {}


def _basis_missing(ctx: DatasetContext, path: str, value: str,
                   descriptor: dict[str, Any]) -> dict[str, Any] | None:
    """Warning for a terminal status set without ``--basis`` (design-q-terminal-status-guard: warn, never block)."""
    if value not in terminal_statuses(descriptor):
        return None
    return {"dataset_id": ctx.dataset_id, "id": stable_id(path, "status.basis_missing", value),
            "code": "status.basis_missing", "severity": "warning", "path": path,
            "message": f"Терминальный статус {value!r} ставится без основания: передайте --basis "
                       "с фразой пользователя или ссылкой на решение."}


def _status_write(ctx: DatasetContext, doc: dict[str, Any], value: str, basis: str | None = None) -> WritePlan:
    """Write plan replacing the ``status:`` line of one markdown document (no write here).

    ``basis`` replaces or inserts ``status_basis:`` after the status line; without it a
    real status change drops the previous basis (it argued for another status).
    """
    doc_id = doc["document_id"]
    text = (ctx.root / doc["path"]).read_text(encoding="utf-8")
    descriptor = ctx.registry_types.doc_types.get(doc["doc_type"]) or {}
    allowed = descriptor.get("allowed_statuses")
    if isinstance(allowed, list) and allowed and value not in allowed:
        raise ValidationError(
            f"Статус {value!r} не входит в allowed_statuses типа {doc['doc_type']!r}",
            "docs.status_not_allowed")
    lines = text.splitlines()
    end = None
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise TodocError(f"У документа нет front matter: {doc_id}", EXIT_OPERATION, "docs.no_status_field")
    status_idx = next((i for i in range(1, end) if lines[i].startswith("status:")), None)
    if status_idx is None:
        raise TodocError(f"В front matter нет поля status — set не добавляет его молча: {doc_id}",
                         EXIT_OPERATION, "docs.no_status_field")
    new_lines = list(lines)
    old_status = new_lines[status_idx].partition(":")[2].strip().strip("'\"")
    new_lines[status_idx] = f"status: {value}"
    basis_idx = next((i for i in range(1, end) if lines[i].startswith(STATUS_BASIS_FIELD + ":")), None)
    if basis_idx is not None and (basis is not None or old_status != value):
        stop = basis_idx + 1
        while stop < end and lines[stop][:1] in (" ", "\t"):
            stop += 1
        del new_lines[basis_idx:stop]
        end -= stop - basis_idx
        if basis_idx < status_idx:
            status_idx -= stop - basis_idx
    if basis is not None:
        new_lines.insert(status_idx + 1, f"{STATUS_BASIS_FIELD}: {json.dumps(basis, ensure_ascii=False)}")
        end += 1
    updated_idx = next((i for i in range(1, end) if new_lines[i].startswith("updated:")), None)
    if updated_idx is not None:
        new_lines[updated_idx] = f"updated: {utc_date()}"
    content = "\n".join(new_lines) + ("\n" if text.endswith("\n") else "")
    new_hash = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    return WritePlan(dataset_id=ctx.dataset_id, target_path=doc["path"], new_content=content,
                     expected_hash=file_hash(ctx.root / doc["path"]), new_hash=new_hash,
                     basis=f"docs status --set {doc_id} -> {value}")


@docs.command("edit", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "doc_id", required=True)
@click.option("--patch-file", required=True)
@click.option("--if-hash", default=None)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
def docs_edit(roots: tuple[str, ...], output: str, no_input: bool, doc_id: str, patch_file: str,
              if_hash: str | None, preview: bool, apply_: bool) -> None:
    """Review-first patch edit (preview default, --apply to write)."""
    ctx = _single_context(roots, "docs")
    payload = ctx.read_index(sections=())
    doc = next((d for d in payload["documents"] if d["document_id"] == doc_id), None)
    if doc is None:
        raise ValidationError(f"Document not found: {doc_id}", "docs.not_found")
    patch = load_patch_file(patch_file)
    if "metadata" in patch:
        matches = [item for item in payload["documents"] if item["document_id"] == doc_id]
        if len(matches) != 1:
            raise ValidationError(f"Multiple documents share {doc_id!r}.", "docs.ambiguous_id")
        if set(patch) != {"metadata"} or (preview and apply_):
            raise ValidationError("Use a metadata patch or a line patch.", "edit.invalid_patch")
        common = load_metadata_schema(ctx.root)
        schemas = [(common, SCHEMA_PATH)] if common is not None and doc["managed_metadata"] else []
        typed = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "doc_type", _doc_types_of)
        if doc["doc_type"] in typed:
            schemas.append(typed[doc["doc_type"]])
        descriptor = ctx.registry_types.doc_types.get(doc["doc_type"], {})
        execute_metadata_patch(ctx.root, ctx.dataset_id, doc, doc["format"], patch["metadata"], schemas,
                               ctx.history_recorder(), ctx.parse_cache, output, if_hash, apply_,
                               allowed_statuses=descriptor.get("allowed_statuses"),
                               schema_path=SCHEMA_PATH, check_meta_fields=_check_meta_fields,
                               after_apply=lambda: _drift_hint(ctx, doc["path"]))
        return
    ops = patch.get("ops") or []
    if not isinstance(ops, list) or any(not isinstance(op, dict) for op in ops) or (preview and apply_):
        raise ValidationError('Expected one mode and a list of line operations in "ops".', "edit.invalid_patch")
    plan, original, updated_bumped = plan_edit_ops(ctx.root, doc["path"], ops, if_hash,
                                                    bump_updated=True, dataset_id=ctx.dataset_id)
    drift: dict[str, Any] = {}
    drift_actions: list[dict[str, Any]] = []
    if apply_:
        apply_write_plan(ctx.root, plan, expected_hash=if_hash, history=ctx.history_recorder(),
                         parse_cache=ctx.parse_cache)
        ctx.ensure_index()
        drift, drift_actions = _drift_hint(ctx, doc["path"])
    scope = {"dataset_id": ctx.dataset_id, "path": doc["path"]}
    diff = "\n".join(difflib.unified_diff(original.splitlines(), plan.new_content.splitlines(),
                                         doc["path"], doc["path"], lineterm=""))
    result = {"id": doc_id, "path": doc["path"], "preview": not apply_, "applied": apply_,
              "ops": ops, "diff": diff, "expected_hash": plan.expected_hash,
              "new_hash": plan.new_hash, "updated_bumped": updated_bumped,
              "result_lines": len(plan.new_content.splitlines()),
              "numbered": [{"line": index, "text": text}
                           for index, text in enumerate(plan.new_content.splitlines(), 1)], **drift}
    envelope = Envelope.result({"command": "docs edit", "scope": scope}, result)
    envelope.next_actions = drift_actions
    emit(envelope, output)


@cli.group()
@click.pass_context
def records(ctx: click.Context) -> None:
    """Typed records operations."""


@records.command("edit", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--id", "record_id", required=True)
@click.option("--patch-file", required=True)
@click.option("--if-hash")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
def records_edit(roots: tuple[str, ...], output: str, record_id: str, patch_file: str,
                 if_hash: str | None, preview: bool, apply_: bool) -> None:
    """Preview or apply a structured patch to a typed record."""
    ctx = _single_context(roots, "records")
    patch = load_patch_file(patch_file)
    if set(patch) != {"metadata"} or (preview and apply_):
        raise ValidationError("Expected one metadata patch and one mode.", "edit.invalid_patch")
    matches = [item for item in ctx.read_index(sections=("records",))["records"] if item["record_id"] == record_id]
    if len(matches) != 1:
        raise ValidationError(f"Expected exactly one match for {record_id!r}.", "records.not_found")
    record = matches[0]
    refuse_owned_record(record["entity_type"], record_id, route="edit")
    schema = _record_schema(ctx, record["entity_type"])
    descriptor = ctx.registry_types.entity_types.get(record["entity_type"], {})
    required = descriptor.get("required_fields") or []
    schemas: list[tuple[dict[str, Any], str]] = [({"required": required}, "record descriptor")]
    if schema is not None:
        schemas.append((schema, "record schema"))
    execute_metadata_patch(ctx.root, ctx.dataset_id, record, "json", patch["metadata"], schemas,
                           ctx.history_recorder(), ctx.parse_cache, output, if_hash, apply_,
                           record=True, schema_path="", check_meta_fields=_check_meta_fields)


@records.command("create", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--entity-type", "entity_type", default=None, help="Entity type of the new record.")
@click.option("--type", "entity_type_deprecated", default=None, deprecated=True, help="Deprecated: use --entity-type.")
@click.option("--input-file", required=True)
@click.option("--path", "target_path", default=None,
              help="Explicit .json path relative to DATA_ROOT (e.g. a plan folder); default — the type's path_template.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def records_create(roots: tuple[str, ...], output: str, no_input: bool, entity_type: str | None,
                   entity_type_deprecated: str | None, input_file: str, target_path: str | None,
                   preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Create-only new JSON record (preview default)."""
    entity_type = _type_precondition(entity_type, entity_type_deprecated)
    if entity_type is None:
        raise TodocError("--entity-type is required.", EXIT_USAGE, "usage.error")
    if preview and apply_:
        raise TodocError("--apply cannot be combined with --preview.", EXIT_USAGE, "usage.error")
    if target_path is not None and not target_path.endswith(".json"):
        raise TodocError(f"--path must name a .json file: {target_path}", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "records")
    payload = ctx.read_index(sections=("records",))
    record = load_input_record(Path(input_file))
    if record.get("entity_type") != entity_type:
        record["entity_type"] = entity_type
    refuse_owned_record(entity_type, str(record.get("record_id", "")), route="create")
    existing_ids = {r["record_id"] for r in payload["records"]}
    existing_paths = {d["path"] for d in payload["documents"]}
    schema = _record_schema(ctx, entity_type)
    project = new_record_project(_scope(ctx))  # задача 14: id и путь — в фокус-проекте
    target = None
    if target_path is not None:  # план dev-lifecycle-flow, задача 1: запись в папку-домен
        target = place_in_project(normalize_scope(target_path), project)
        resolve_output_within(ctx.root, target)
    plan = create_record_plan(ctx.dataset, ctx.registry_types.entity_types, record, existing_ids, existing_paths,
                              schema, project=project, target_path=target,
                              relation_types=set(ctx.registry_types.relation_types))
    if project is not None or target is not None:
        check_write_paths([plan.target_path])
    _ensure_not_ignored(ctx, plan.target_path)
    plan_hash = selection_key([ctx.dataset_id, payload["corpus_digest"], plan.to_dict()])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The record creation plan is stale.", "write.hash_mismatch")
    if not apply_:
        # record_id — итоговый id после префикса проекта (аудит process-skills-limits, находка 1).
        _emit_command_result(ctx, {"preview": True, "record_id": json.loads(plan.new_content)["record_id"],
                                   "plan": plan.preview_dict(), "plan_hash": plan_hash}, output)
        return
    new_hash = apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    ctx.ensure_index()
    created = {"created": plan.target_path, "new_hash": new_hash, "plan_hash": plan_hash}
    if project is not None:
        created["record_id"] = json.loads(plan.new_content)["record_id"]
    _emit_command_result(ctx, created, output)


@records.command("undo-relation", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "record_id", required=True)
@click.option("--pointer", required=True, help="Путь ребра: /relations/N")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonic CAS precondition hash (plan).")
@click.option("--if-plan-hash", "if_plan_hash", deprecated=True, help="Deprecated: use --if-hash.")
@click.option("--expected-hash", "expected_hash", default=None, deprecated=True, help="Deprecated: use --if-hash.")
def records_undo_relation(roots: tuple[str, ...], output: str, no_input: bool, record_id: str,
                          pointer: str, preview: bool, apply_: bool, if_hash: str | None,
                          expected_hash: str | None, if_plan_hash: str | None) -> None:
    """Точечный откат ребра из ревизий журнала (preview по умолчанию)."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "records")
    payload = ctx.read_index(sections=("records",))
    record = next((r for r in payload["records"] if r["record_id"] == record_id), None)
    if record is None:
        raise ValidationError(f"Record not found: {record_id}", "records.not_found")
    plan = plan_undo_relation(ctx.root, record["path"], pointer, store=ctx.history_store)
    current_hash = record["hash"]
    plan_hash = selection_key([ctx.dataset_id, current_hash, plan])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if ((if_hash is not None and if_hash != plan_hash)
            or (expected_hash is not None and expected_hash != current_hash)):
        raise ConflictError("The relation undo plan is stale.", "write.hash_mismatch")
    if not apply_:
        _emit_command_result(ctx, {"preview": True, "plan": plan, "plan_hash": plan_hash,
                                   "expected_hash": current_hash}, output)
        return
    new_hash = apply_undo_relation(ctx.root, record["path"], pointer, plan["previous"],
                                   expected_hash=current_hash, history=ctx.history_recorder())
    ctx.ensure_index()
    _emit_command_result(ctx, {"applied": True, "path": record["path"],
              "pointer": pointer, "mode": plan["mode"], "new_hash": new_hash,
              "undone_rev": plan.get("rev"), "plan_hash": plan_hash}, output)


@records.command("list", cls=AttributeFilterCommand)
@scope_options
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--entity-type", "entity_type", default=None)
@click.option("--type", "entity_type_deprecated", default=None, deprecated=True, help="Deprecated: use --entity-type.")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default="active", show_default=True,
              help="Archive visibility scope.")
@click.option("--since", default=None)
@click.option("--until", default=None)
@click.option("--relation", default=None)
@click.option("--within", default=None, help="Only records under these folders, separated by |.")
@click.option("--limit", type=click.IntRange(1, 1000), default=200)
@click.option("--attribute", "attributes", type=(str, str), multiple=True)
@click.option("--filter-file", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--tag-in", multiple=True, help="Match at least one tag, separated by |.")
@click.option("--tag-all", multiple=True, help="Match every tag, separated by |.")
@click.option("--view", default="flat")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--cursor")
def records_list(roots: tuple[str, ...], output: str, no_input: bool, entity_type: str | None,
                 entity_type_deprecated: str | None, archive_scope: str, since: str | None,
                 until: str | None, relation: str | None, within: str | None, limit: int,
                 attributes: tuple[tuple[str, str], ...], filter_file: Path | None,
                 tag_in: tuple[str, ...], tag_all: tuple[str, ...], view: str,
                 include: str | None, exclude: str | None, cursor: str | None) -> None:
    """List records with optional filters."""
    entity_type = _type_precondition(entity_type, entity_type_deprecated)
    ctx = _single_context(roots, "records")
    _require_record_type(ctx, entity_type)
    payload = ctx.read_index(sections=("records", "relations"))
    filters: dict[str, Any] = {}
    if since:
        filters["date"] = {"$gte": since}
    if until:
        filters.setdefault("date", {})["$lte"] = until
    project_scope = _scope(ctx)
    explicit = click.get_current_context().get_parameter_source("archive_scope") != click.core.ParameterSource.DEFAULT
    within_paths, archive_scope = _records_within(ctx, project_scope, within, archive_scope, explicit)
    scoped_records = [r for r in payload["records"] if matches_scope(bool(r.get("archived", False)), archive_scope)
                      and _in_scope(project_scope, r["path"])
                      and (within_paths is None or within_any(r["path"], within_paths))]
    candidates, predicate = _select_records(ctx, scoped_records, entity_type,
                                             attributes, filter_file, tag_in, tag_all)
    if relation:
        rel_type, equals, target = relation.partition("=")
        if not equals or not rel_type or not target:
            raise TodocError("--relation needs TYPE=ID.", EXIT_USAGE, "filter.invalid")
        allowed_ids = {edge["source_id"] for edge in payload["relations"]
                       if edge["type_id"] == rel_type and edge["target_id"] == target}
        candidates = [record for record in candidates if record["record_id"] in allowed_ids]
    try:
        items, _total, _truncated = query_records(candidates, entity_type, filters, len(candidates), scope=archive_scope)
    except TypeError as exc:
        raise ValidationError(f"Cannot compare record dates: {exc}", "filter.invalid") from exc
    _emit_records_page(ctx, payload, items, "records list", output, limit, cursor, view,
                       include, exclude, [entity_type, archive_scope, since, until, relation, predicate, within_paths],
                       project_scope=project_scope, within=within_paths)


@records.command("status", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "record_id", required=True)
@click.option("--set", "set_value", default=None, help="Новое значение статуса (без --set — чтение).")
@click.option("--basis", default=None,
              help="Основание смены статуса: фраза пользователя или ссылка на решение (поле status_basis).")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def records_status(roots: tuple[str, ...], output: str, no_input: bool, record_id: str,
                   set_value: str | None, basis: str | None, preview: bool, apply_: bool, if_hash: str | None,
                   if_plan_hash: str | None) -> None:
    """Чтение/смена статуса JSON-записи: меняется ТОЛЬКО поле `status`.

    План «скилы-взаимодействия» З2: записи иначе create-only; набор — enum статуса
    из схемы entity_type (до записи — records.status_not_allowed, файл не трогается);
    атомарная запись поверх CAS-хэша, history-ревизия. `--basis` (design-q-terminal-status-guard) пишет
    `status_basis`; смена статуса без него убирает прежнее основание; терминальный статус
    без основания — предупреждение `status.basis_missing`, не отказ.
    """
    del no_input
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "records")
    payload = ctx.read_index(sections=("records",))
    rec = next((r for r in payload["records"] if r.get("record_id") == record_id), None)
    if rec is None:
        raise ValidationError(f"Record not found: {record_id}", "records.not_found")
    data = rec.get("data") or {}
    if set_value is None:
        if apply_ or basis is not None:
            raise TodocError("--apply and --basis require --set.", EXIT_USAGE, "usage.error")
        _emit_command_result(ctx, {"id": record_id, "status": data.get("status")},
                 output)
        return
    refuse_owned_record(rec["entity_type"], record_id, route="status")
    value = set_value.strip()
    if not value or value != set_value or "\n" in set_value:
        raise TodocError("--set ждёт одно значение статуса без обрамляющих пробелов",
                         EXIT_USAGE, "usage.error")
    basis = _status_basis_value(basis)
    schemas = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "entity_type", _entity_types_of)
    loaded = schemas.get(rec["entity_type"])
    if loaded:
        properties = loaded[0].get("properties") or {}
        enum = (properties.get("status") or {}).get("enum")
        if isinstance(enum, list) and enum and value not in enum:
            raise ValidationError(
                f"Статус {value!r} не входит в enum статуса типа {rec['entity_type']!r}",
                "records.status_not_allowed")
        if basis is not None and loaded[0].get("additionalProperties") is False \
                and STATUS_BASIS_FIELD not in properties:
            raise ValidationError(
                f"Схема типа {rec['entity_type']!r} не допускает поле {STATUS_BASIS_FIELD}: добавьте его в схему.",
                "records.status_basis_unsupported")
    target = ctx.root / rec["path"]
    current = json.loads(target.read_text(encoding="utf-8"))
    old_status = current.get("status")
    current["status"] = value
    if basis is not None:
        current[STATUS_BASIS_FIELD] = basis
    elif old_status != value:
        current.pop(STATUS_BASIS_FIELD, None)
    warning = None if basis is not None else _basis_missing(
        ctx, rec["path"], value, ctx.registry_types.entity_types.get(rec["entity_type"]) or {})
    warnings = [warning] if warning else None
    content = json.dumps(current, indent=2, ensure_ascii=False) + "\n"
    new_hash = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    plan = WritePlan(dataset_id=ctx.dataset_id, target_path=rec["path"], new_content=content,
                     expected_hash=file_hash(target), new_hash=new_hash,
                     basis=f"records status --set {record_id} -> {value}")
    plan_hash = selection_key([ctx.dataset_id, plan.to_dict()])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The status plan is stale.", "write.hash_mismatch")
    if not apply_:
        _emit_command_result(ctx, {"id": record_id, "status": value, "plan_hash": plan_hash,
                                   "expected_hash": plan.expected_hash, "new_hash": new_hash,
                                   "applied": False, **_basis_field(basis)}, output, warnings)
        return
    apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    ctx.ensure_index()
    _emit_command_result(ctx, {"id": record_id, "status": value, "new_hash": new_hash, "applied": True,
                               **_basis_field(basis)},
             output, warnings,
             next_actions=[{"argv": _root_argv(roots) + ["validate", "--root", str(ctx.root), "--all"],
                            "purpose": "Проверить набор после смены статуса"}])


@records.command("query", cls=AttributeFilterCommand)
@scope_options
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--query-file")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default=None,
              help="Archive visibility scope (overrides QuerySpec scope; default: active).")
@click.option("--as-of", "as_of", default=None, help="Только записи, бывшие правдой на этот момент.")
@click.option("--within", default=None, help="Only records under these folders, separated by |.")
@click.option("--attribute", "attributes", type=(str, str), multiple=True)
@click.option("--filter-file", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--tag-in", multiple=True, help="Match at least one tag, separated by |.")
@click.option("--tag-all", multiple=True, help="Match every tag, separated by |.")
@click.option("--view", default="flat")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--cursor")
def records_query(roots: tuple[str, ...], output: str, no_input: bool, query_file: str | None,
                  archive_scope: str | None, as_of: str | None, within: str | None,
                  attributes: tuple[tuple[str, str], ...],
                  filter_file: Path | None, tag_in: tuple[str, ...], tag_all: tuple[str, ...], view: str,
                  include: str | None, exclude: str | None, cursor: str | None) -> None:
    """Run a saved QuerySpec and optional metadata conditions."""
    if query_file is None and not any((attributes, filter_file, tag_in, tag_all, archive_scope, within)):
        raise TodocError("Pass --query-file or a metadata filter.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "records")
    spec = _query_spec(query_file) if query_file is not None else {}
    eff_scope = archive_scope if archive_scope is not None else str(spec.get("scope", "active"))
    _require_record_type(ctx, spec.get("entity_type"))
    payload = ctx.read_index(sections=("records",))
    project_scope = _scope(ctx)
    within_paths, eff_scope = _records_within(ctx, project_scope, within, eff_scope,
                                              archive_scope is not None or "scope" in spec)
    scoped_records = [r for r in payload["records"] if matches_scope(bool(r.get("archived", False)), eff_scope)
                      and _in_scope(project_scope, r["path"])
                      and (within_paths is None or within_any(r["path"], within_paths))]
    candidates, predicate = _select_records(ctx, scoped_records, spec.get("entity_type"),
                                             attributes, filter_file, tag_in, tag_all)
    try:
        items, _total, _truncated = query_records(candidates, spec.get("entity_type"),
                                                  spec.get("filters"), len(candidates), as_of=as_of, scope=eff_scope)
    except InvalidInstant as exc:
        raise ValidationError(str(exc), "temporal.invalid_instant") from exc
    except TypeError as exc:
        raise ValidationError(f"Cannot compare QuerySpec operands: {exc}", "query.invalid_file") from exc
    _emit_records_page(ctx, payload, items, "records query", output, spec.get("limit", 200), cursor, view,
                       include, exclude, [spec.get("entity_type"), spec.get("filters"), eff_scope, as_of, predicate,
                                          within_paths],
                       as_of=as_of, project_scope=project_scope, within=within_paths)


def _single_context(roots: tuple[str, ...], namespace: str) -> DatasetContext:
    resolved = resolve_roots(_effective_roots(roots))
    if len(resolved) != 1:
        raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, f"{namespace}.multiple_roots")
    return DatasetContext(resolved[0])


def _emit_records_page(ctx: DatasetContext, payload: dict[str, Any], items: list[dict[str, Any]],
                       command: str, output: str, limit: int, cursor: str | None, view: str,
                       include: str | None, exclude: str | None, selection: list[Any], *,
                       as_of: str | None = None, project_scope: EffectiveScope | None = None,
                       within: tuple[str, ...] | None = None) -> None:
    meta = _collection_meta(command, view)
    meta["actual_view"] = "flat"
    meta["scope"] = {"dataset_id": ctx.dataset_id}
    if within is not None:
        meta["scope"]["within"] = within[0] if len(within) == 1 else list(within)
    scoped = project_scope is not None and project_scope.layout == "projects"
    if scoped:
        meta["scope"].update(_scope_meta(project_scope))
    if command == "records query":
        meta["as_of"] = as_of
    if failures := document_read_failures(payload, "."):
        emit(Envelope.collection(meta, [], diagnostics=failures), output)
        raise click.exceptions.Exit(EXIT_INCOMPLETE)
    allowed_fields = ("record_id", "entity_type", "dataset_id", "path", "hash", "data", "dir_type", "archived",
                      "project")
    fields = selected_fields(allowed_fields, include, exclude, structural=("record_id", "path"))
    if include is None:
        fields = tuple(f for f in fields if f not in ("dir_type", "archived"))
    groups = None
    if scoped:
        # Задача 11: фокус → остальные → core; внутри проекта прежний порядок.
        items = sorted(({**item, "project": project_of(item["path"])} for item in items),
                       key=lambda item: project_rank(project_scope, item["project"]))
        selection = [*selection, _scope_selection(project_scope)]
    else:
        fields = tuple(f for f in fields if f != "project")
    disabled = _disabled_mode()
    items, hidden = select(items, disabled, _record_disabled_reason(ctx))
    if disabled != "hide":
        selection = [*selection, ["disabled", disabled]]
    identities = [(item["path"], item["record_id"]) for item in items]
    rows, next_cursor = page(
        items, [2, command, ctx.dataset_id, payload["corpus_digest"], selection, identities], limit, cursor,
    )
    meta.update(complete=True, total=len(items), returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor,
                disabled_mode=disabled, hidden_disabled=hidden)
    diagnostics = []
    if view != "flat":
        diagnostics.append({"code": "view.fallback", "severity": "info", "path": "",
                            "message": "The available view is flat."})
    projected = [project_fields(row, fields + _MARK_FIELDS) for row in rows]
    if scoped:
        totals: dict[str | None, int] = {}
        for item in items:
            totals[item["project"]] = totals.get(item["project"], 0) + 1
        groups = group_by_project([{**shown, "project": row["project"]} for shown, row in zip(projected, rows)],
                                  project_scope, totals)
        if "project" not in fields:
            for group in groups:
                group["items"] = [{k: v for k, v in item.items() if k != "project"} for item in group["items"]]
    emit(Envelope.collection(meta, projected, diagnostics=diagnostics, groups=groups), output)


def _query_spec(path: str) -> dict[str, Any]:
    try:
        value, errors = parse_json(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        raise ValidationError(f"Invalid query file: {exc}", "query.invalid_file") from exc
    problem = _query_spec_problem(value, errors)
    if problem:
        raise ValidationError(f"Invalid query file: {problem}", "query.invalid_file")
    return value


_QUERY_SPEC_KEYS = frozenset({"schema_version", "name", "entity_type", "filters", "limit", "sort_hint", "scope"})
_QUERY_OPERATORS = frozenset({"$in", "$gte", "$lte"})


def _query_spec_problem(value: Any, errors: list[str] | None) -> str | None:
    if errors or not isinstance(value, dict):
        return "expected a JSON object"
    unknown = sorted(set(value) - _QUERY_SPEC_KEYS)
    if unknown:
        return f"unknown keys: {', '.join(unknown)}"
    version = value.get("schema_version", 1)
    if type(version) is not int or version != 1:
        return f"unsupported schema_version {version!r} (expected 1)"
    for key in ("name", "sort_hint"):
        if key in value and not isinstance(value[key], str):
            return f"{key} must be a string"
    if "scope" in value and value["scope"] not in SCOPES:
        return f"scope must be one of {', '.join(SCOPES)}"
    entity_type = value.get("entity_type")
    if entity_type is not None and (not isinstance(entity_type, str) or not entity_type.strip()):
        return "entity_type must be a non-empty string"
    filters = value.get("filters", {})
    if not isinstance(filters, dict):
        return "filters must be an object"
    for field, expected in filters.items():
        if not isinstance(field, str) or not field:
            return "filter field names must be non-empty strings"
        problem = _filter_problem(expected)
        if problem:
            return f"filter {field!r}: {problem}"
    limit = value.get("limit", 200)
    if type(limit) is not int or limit < 1:
        return "limit must be a positive integer"
    return None


def _filter_problem(expected: Any) -> str | None:
    if isinstance(expected, dict):
        unknown = sorted(set(expected) - _QUERY_OPERATORS)
        if unknown:
            return f"unsupported operators: {', '.join(unknown)}"
        if not expected:
            return "empty operator object"
        if "$in" in expected:
            if len(expected) > 1:
                return "$in cannot be combined with range operators"
            if not isinstance(expected["$in"], list):
                return "$in expects an array"
            return None
        for operator in ("$gte", "$lte"):
            if operator in expected and isinstance(expected[operator], (dict, list)):
                return f"{operator} expects a scalar"
        return None
    if isinstance(expected, list):
        return "use $in for array membership"
    return None


def _require_record_type(ctx: DatasetContext, entity_type: str | None) -> None:
    """Reject a document/relation type used as an entity type before any index read."""
    if entity_type is None or entity_type in ctx.registry_types.entity_types:
        return
    namespaces = (("doc_type", ctx.registry_types.doc_types),
                  ("dir_type", ctx.registry_types.dir_types),
                  ("relation_type", ctx.registry_types.relation_types))
    for namespace, declared in namespaces:
        if entity_type in declared:
            raise TodocError(
                f"{entity_type!r} is a {namespace}, not an entity_type. "
                f"Use `todoc docs list` or `todoc docs search` for documents, "
                f"and `todoc types list` for declared types.",
                EXIT_USAGE, "query.namespace_mismatch")
    raise TodocError(
        f"Unknown entity_type: {entity_type!r}. List declared types with `todoc types list`.",
        EXIT_USAGE, "query.unknown_type")


def _select_records(
    ctx: DatasetContext, records: list[dict[str, Any]], entity_type: str | None,
    attributes: tuple[tuple[str, str], ...], filter_file: Path | None,
    tag_in: tuple[str, ...], tag_all: tuple[str, ...],
) -> tuple[list[dict[str, Any]], list[Any]]:
    if not any((attributes, filter_file, tag_in, tag_all)):
        return records, []
    candidates = [item for item in records if entity_type is None or item["entity_type"] == entity_type]
    loaded = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "entity_type", _entity_types_of)
    schemas = {name: schema for name, (schema, _source) in loaded.items()
               if entity_type is None or name == entity_type}
    declared = {key: value for schema in schemas.values() for key, value in schema.get("properties", {}).items()}
    conditions: tuple[tuple[str, str, Any], ...] | list[Any]
    expression = filter_file_expression(filter_file)
    if expression is not None:
        conditions = compile_expression(
            [item["data"] for item in candidates], declared, attributes, filter_file,
        )
        any_tags = split_values(part.casefold() for part in tag_in)
        all_tags = split_values(part.casefold() for part in tag_all)
        tag_fields = {key: schema.get("x-todoc-tag-field", "tags") for key, schema in schemas.items()}

        def tags(item: dict[str, Any]) -> list[str]:
            field = tag_fields.get(item["entity_type"], "tags")
            values = item["data"].get(field) if isinstance(field, str) else None
            return [tag for tag in values if isinstance(tag, str)] if isinstance(values, list) else []

        selected = [item for item in candidates
                    if matches_expression(item["data"], conditions)
                    and tag_matches(tags(item), any_tags, all_tags)]
        return selected, [asdict(conditions), any_tags, all_tags]
    conditions = compile_conditions([item["data"] for item in candidates], declared, attributes, filter_file)
    any_tags = split_values(part.casefold() for part in tag_in)
    all_tags = split_values(part.casefold() for part in tag_all)
    tag_fields = {key: schema.get("x-todoc-tag-field", "tags") for key, schema in schemas.items()}

    def tags(item: dict[str, Any]) -> list[str]:
        field = tag_fields.get(item["entity_type"], "tags")
        values = item["data"].get(field) if isinstance(field, str) else None
        return [tag for tag in values if isinstance(tag, str)] if isinstance(values, list) else []

    selected = [item for item in candidates if matches_conditions(item["data"], conditions)
                and tag_matches(tags(item), any_tags, all_tags)]
    return selected, [conditions, any_tags, all_tags]


@records.command("aggregate", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--metric", required=True)
@click.option("--group-by", default=None)
@click.option("--entity-type", "entity_type", default=None, help="Entity type to aggregate.")
@click.option("--type", "entity_type_deprecated", default=None, deprecated=True, help="Deprecated: use --entity-type.")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default="active", show_default=True,
              help="Archive visibility scope.")
@click.option("--view", default="flat")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(1, 1000), default=50, show_default=True)
@click.option("--cursor")
def records_aggregate(roots: tuple[str, ...], output: str, no_input: bool, metric: str,
                      group_by: str | None, entity_type: str | None, entity_type_deprecated: str | None,
                      archive_scope: str, view: str, include: str | None,
                      exclude: str | None, limit: int, cursor: str | None) -> None:
    """Sum a numeric field with units and source records for each group."""
    entity_type = _type_precondition(entity_type, entity_type_deprecated)
    if entity_type is None:
        raise TodocError("--entity-type is required.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "records")
    payload = ctx.read_index(sections=("records",))
    descriptor = _entity_types_of(ctx.registry_types).get(entity_type) or {}
    metric_fields = descriptor.get("metric_fields")
    spec = metric_fields.get(metric) if isinstance(metric_fields, dict) else None
    result = aggregate_records(payload["records"], entity_type, metric, group_by,
                               metric_spec=spec if isinstance(spec, dict) else None, scope=archive_scope)
    rows = [{"group": key, "value": result["groups"][key], "unit": result["group_units"][key],
             "incoming_ids": result["group_incoming_ids"][key]} for key in sorted(result["groups"])]
    fields = selected_fields(("group", "value", "unit", "incoming_ids"), include, exclude,
                             structural=("group",))
    meta = _collection_meta("records aggregate")
    meta.update(
        scope={"dataset_id": ctx.dataset_id, "type": entity_type, "metric": metric, "group_by": group_by,
               "archive_scope": archive_scope},
        requested_view=view,
    )
    items, next_cursor = page(rows, [2, "records aggregate", meta["scope"], payload["corpus_digest"], spec],
                              limit, cursor)
    meta.update(complete=True, total=len(rows), returned=len(items),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    diagnostics = []
    if view != "flat":
        diagnostics.append({"code": "view.fallback", "severity": "info", "path": "",
                            "message": f"Aggregate view {view!r} is unavailable. Returned flat output."})
    report = {key: result[key] for key in ("entity_type", "metric", "units", "formula", "prompt", "completeness")}
    report["items"] = [project_fields(row, fields) for row in items]
    emit(Envelope.result(meta, report, diagnostics=diagnostics), output)


@records.command("read", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "record_id", required=True)
@click.option("--view", default=None)
@click.option("--record-view", default=None)
def records_read(roots: tuple[str, ...], output: str, no_input: bool, record_id: str,
                 view: str | None, record_view: str | None) -> None:
    """Read one record and its source references."""
    ctx = _single_context(roots, "records")
    payload = ctx.read_index(sections=("records", "mentions"))
    matches = [record for record in payload["records"] if record["record_id"] == record_id]
    if not matches:
        raise ValidationError(f"Record not found: {record_id}", "records.not_found")
    if len(matches) > 1:
        raise ValidationError(f"Multiple records share {record_id!r}.", "records.ambiguous_id")
    if record_view is not None and view is not None:
        raise TodocError("Use either --record-view or --view.", EXIT_USAGE, "view.conflict")
    record = matches[0]
    project_scope = _scope(ctx)
    _ensure_in_scope(project_scope, record["path"])
    descriptor = ctx.registry_types.entity_types.get(record["entity_type"], {})
    requested = record_view if record_view is not None else view or "full"
    actual = "full"
    data = dict(record["data"])
    fields = (descriptor.get("views") or {}).get(requested)
    diagnostics: list[dict[str, Any]] = []
    if requested != "full":
        if fields and (record_view is not None or view not in ("tree", "graph", "flat")):
            actual = requested
            data = {key: data[key] for key in fields if key in data}
        else:
            diagnostics.append({"code": "view.fallback", "severity": "info", "path": record["path"],
                                "message": f"Record view {requested!r} is unavailable. Returned the full record."})
    mentioned_in = [{"file": item.get("source_file"), "line": item.get("source_line"),
                     "fragment": item.get("source_fragment", "")}
                    for item in payload.get("mentions") or [] if item.get("target") == record_id]
    meta = {"command": "records read", "scope": {"dataset_id": ctx.dataset_id, "path": record["path"],
                                                 **_scope_meta(project_scope)},
            "requested_view": requested, "actual_view": actual}
    result = {"record_id": record_id, "path": record["path"], "data": data, "mentioned_in": mentioned_in}
    if project_scope.layout == "projects":
        result["project"] = project_of(record["path"])
    if (reason := _record_disabled_reason(ctx)(record)) is not None:  # direct reads are not filtered, only marked
        result.update(disabled=True, disabled_by=reason)
    envelope = Envelope.result(meta, result, diagnostics=diagnostics)
    _attach_offered_flows(envelope, *_offered_flows(ctx, payload, [("entity_type", record["entity_type"])]))
    emit(envelope, output)


# --- план «Интероп-экспорты» З2: записи → внешние форматы (derived-артефакты) --


@cli.group()
def interop() -> None:
    """Экспорт витрин во внешние форматы (DMN 1.3 / ASL / Rasa NLU YML)."""


@interop.command("export", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--kind", type=click.Choice(["dmn", "asl", "rasa"]), required=True)
@click.option("--id", "record_id", default=None,
              help="record_id источника (для rasa можно опустить — весь глоссарий).")
@click.option("--write", "write_path", default=None, metavar="PATH",
              help="Файл вне базы знаний (путь от текущего каталога); "
                   "без него артефакт печатается в ответ.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def interop_export(roots: tuple[str, ...], output: str, no_input: bool, kind: str,
                   record_id: str | None, write_path: str | None, preview: bool, apply_: bool,
                     if_hash: str | None, if_plan_hash: str | None) -> None:
    """Запись-источник → артефакт внешнего формата (review-first).

    Без --write артефакт печатается в ответ (`data.result.artifact`). С --write —
    сырой артефакт в файл вне базы знаний (путь от текущего каталога): предпросмотр
    с `plan_hash`, затем `--apply --if-hash`. Путь внутри любого корня базы
    отклоняется `interop.write_inside_dataset`: выгрузки в базе не хранятся.
    Записи датасета экспорт не меняет.
    """
    del no_input
    _check_action_flags(preview, apply_)
    if apply_ and not write_path:
        raise TodocError("--apply requires --write.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "interop")
    payload = ctx.read_index(sections=("records",))
    doc_id, _title, artifact, _lang, anchors = _interop_artifact(ctx, payload, kind, record_id)
    if write_path is None:
        _emit_command_result(ctx, {"kind": kind, "record_id": record_id,
                  "id": doc_id, "artifact": artifact, "anchors": anchors}, output)
        return
    target = Path(write_path).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    target = target.resolve()
    for root in {ctx.root, *resolve_roots(_effective_roots(roots))}:
        if is_within_root(root, target):
            raise TodocError(f"--write пишет только вне базы знаний: {str(target)!r} внутри {str(root)!r}.",
                             EXIT_USAGE, "interop.write_inside_dataset")
    if target.is_dir():
        raise TodocError(f"--write ожидает путь к файлу, а не к каталогу: {str(target)!r}.",
                         EXIT_USAGE, "usage.error")
    expected_hash = file_hash(target) if target.is_file() else None
    content = artifact if artifact.endswith("\n") else artifact + "\n"
    new_hash = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    plan = {"target_path": str(target), "expected_hash": expected_hash, "new_hash": new_hash}
    plan_hash = selection_key([ctx.dataset_id, plan])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The generated artifact plan is stale.", "write.hash_mismatch")
    if not apply_:
        _emit_command_result(ctx, {"path": str(target), "plan": plan, "plan_hash": plan_hash,
                                   "preview": True, "applied": False}, output)
        return
    current_hash = file_hash(target) if target.is_file() else None
    if current_hash != expected_hash:
        raise ConflictError(f"Target changed after preview: {str(target)!r}.", "write.hash_mismatch")
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(target, content)
    _emit_command_result(ctx, {"kind": kind, "id": doc_id, "written": str(target), "hash": new_hash,
                               "plan_hash": plan_hash, "applied": True, "derived_from": len(anchors)}, output)


def _interop_artifact(ctx: DatasetContext, payload: dict[str, Any], kind: str,
                      record_id: str | None) -> tuple[str, str, str, str, list[str]]:
    """Артефакт + якоря derived_from для одного экспорта (контракт — докстроки interop.py)."""
    if kind == "rasa" and record_id is None:
        term_recs = sorted((r for r in payload["records"]
                            if r.get("entity_type") == "term" and isinstance(r.get("data"), dict)),
                           key=lambda r: str(r.get("record_id") or ""))
        if not term_recs:
            raise ValidationError("No term records in the dataset.", "interop.no_terms")
        artifact = terms_to_rasa([r["data"] for r in term_recs])
        anchors = [anchor_for(ctx.root, str(r["path"]), "/definition") for r in term_recs]
        return ("doc:export-rasa-glossary", "Экспорт Rasa NLU: глоссарий", artifact, "yaml", anchors)
    if record_id is None:
        raise TodocError("--id обязателен для kind asl|dmn (rasa без --id экспортирует весь глоссарий)",
                         EXIT_USAGE, "usage.error")
    rec = next((r for r in payload["records"] if r.get("record_id") == record_id), None)
    if rec is None:
        raise ValidationError(f"Record not found: {record_id}", "records.not_found")
    data = rec.get("data") or {}
    entity_type = data.get("entity_type")
    slug = record_id.split(":", 1)[-1]
    if kind == "asl":
        if entity_type != "flow":
            raise ValidationError(f"kind asl expects a flow record, got {entity_type!r}: {record_id}",
                                  "interop.wrong_entity_type")
        artifact = json.dumps(flow_to_asl(data), indent=2, ensure_ascii=False) + "\n"
        return (f"doc:export-asl-{slug}", f"Экспорт ASL: {record_id}", artifact, "json",
                [anchor_for(ctx.root, str(rec["path"]), "/tree")])
    if kind == "dmn":
        if entity_type != "rule":
            raise ValidationError(f"kind dmn expects a rule record, got {entity_type!r}: {record_id}",
                                  "interop.wrong_entity_type")
        flow_id = related_flow_id(data)
        flow_rec = next((r for r in payload["records"] if r.get("record_id") == flow_id), None)
        if flow_rec is None:
            raise ValidationError(f"Related flow record not found: {flow_id}", "interop.flow_missing")
        artifact = rule_to_dmn(data, flow_rec.get("data") or {})
        return (f"doc:export-dmn-{slug}", f"Экспорт DMN: {record_id}", artifact, "xml",
                [anchor_for(ctx.root, str(rec["path"]), "/statement"),
                 anchor_for(ctx.root, str(rec["path"]), "/examples"),
                 anchor_for(ctx.root, str(flow_rec["path"]), "/tree")])
    if entity_type != "term":
        raise ValidationError(f"kind rasa expects a term record, got {entity_type!r}: {record_id}",
                              "interop.wrong_entity_type")
    artifact = terms_to_rasa([data])
    return (f"doc:export-rasa-{slug}", f"Экспорт Rasa NLU: {record_id}", artifact, "yaml",
            [anchor_for(ctx.root, str(rec["path"]), "/definition")])


@cli.group()
@click.pass_context
def relations(ctx: click.Context) -> None:
    """Typed relations."""


def _node_disabled_reason(ctx: DatasetContext, payload: dict[str, Any]) -> Callable[[str], tuple[str | None, str | None]]:
    """Resolver ``node_id|path → (path, disabled_by)`` over one index snapshot (graphs, mentions, records)."""
    records = payload.get("records") or []
    documents = payload.get("documents") or []
    path_reason = _disabled_reason(ctx)
    record_reason = _record_disabled_reason(ctx)
    known: dict[str, tuple[str | None, str | None]] = {}
    for doc in documents:
        path = str(doc.get("path"))
        reason = path_reason(path)
        known[str(doc.get("document_id"))] = (path, reason)
        known[path] = (path, reason)
    for record in records:
        path = str(record.get("path"))
        reason = record_reason(record)
        known[str(record.get("record_id"))] = (path, reason)
        known[path] = (path, reason)

    def resolve(node_id: str) -> tuple[str | None, str | None]:
        token = str(node_id)
        if token in known:
            return known[token]
        return token, path_reason(token)

    return resolve


def _relation_tree_ids(tree: dict[str, Any]) -> list[str]:
    """All node ids of a ``relations tree`` result (root + edge ids, recursively), unique in order."""
    ids: list[str] = [str(tree["root"])]

    def walk(groups: Any) -> None:
        for group in groups:
            for edge in group.get("edges", []):
                ids.append(str(edge["id"]))
                walk(edge.get("children", []))

    walk(tree.get("groups", []))
    return list(dict.fromkeys(ids))

def _mention_anchor(payload: dict[str, Any], from_id: str) -> tuple[str, list[dict[str, Any]]]:
    """``--from doc:<id>`` of a plain document → its path (plan related-search, task 3).

    Mentions are stored by file path, typed relations by id; without this a
    document asked by its id showed no mentions. Relations naming that id are
    moved to the same path, so nothing is lost. Record ids stay as they are.
    """
    records = {record["record_id"] for record in payload.get("records") or []}
    path = next((doc["path"] for doc in payload["documents"] if doc["document_id"] == from_id), None)
    if path is None or path == from_id or from_id in records:
        return from_id, payload["relations"]
    relations = [{**relation, "source_id": path if relation["source_id"] == from_id else relation["source_id"],
                  "target_id": path if relation["target_id"] == from_id else relation["target_id"]}
                 for relation in payload["relations"]]
    return path, relations


@relations.command("graph", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--from", "from_id", required=True)
@click.option("--entity-type", "type_id", default=None)
@click.option("--type", "type_id_deprecated", default=None, deprecated=True, help="Deprecated: use --entity-type.")
@click.option("--depth", type=click.IntRange(0, 100), default=1)
@click.option("--limit", type=click.IntRange(1, 1000), default=100)
@click.option("--cursor")
@click.option("--view", default="graph")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
def relations_graph(roots: tuple[str, ...], output: str, no_input: bool, from_id: str,
                    type_id: str | None, type_id_deprecated: str | None, depth: int, limit: int, cursor: str | None,
                    view: str, include: str | None, exclude: str | None) -> None:
    """Browse directed typed relations and source mentions."""
    type_id = _type_precondition(type_id, type_id_deprecated)
    meta = _collection_meta("relations graph", view)
    meta["actual_view"] = view if view in ("graph", "flat") else "graph"
    try:
        resolved = resolve_roots(_effective_roots(roots))
        if len(resolved) != 1:
            raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "relations.multiple_roots")
        ctx = DatasetContext(resolved[0])
        meta["scope"] = {"dataset_id": ctx.dataset_id, "from": from_id, "depth": depth}
        project_scope = _scope(ctx)
        scoped = project_scope.layout == "projects"
        meta["scope"].update(_scope_meta(project_scope))
        fields = selected_fields(("type_id", "from", "to", "via", "fragment", "provenance"),
                                 include, exclude, structural=("type_id", "from", "to"))
        payload = ctx.read_index(sections=("relations", "mentions", "records"))
        node_paths = {**{doc["path"]: doc["path"] for doc in payload["documents"]},
                      **{doc["document_id"]: doc["path"] for doc in payload["documents"]},
                      **{record["record_id"]: record["path"] for record in payload["records"]}}

        def closed(node: str) -> bool:
            return scoped and node in node_paths and not _in_scope(project_scope, node_paths[node])

        anchor, relations_rows = _mention_anchor(payload, from_id)
        if anchor != from_id:
            meta["scope"]["from_resolved"] = anchor
            from_id = anchor
        # Задача 11: узел закрытого проекта — граница, его подграф не раскрывается.
        edges = graph_neighbors(relations_rows, from_id, type_id, depth, None,
                                mentions=payload.get("mentions"), stop=closed)
        selection = [2, "relations graph", ctx.dataset_id, payload["corpus_digest"], from_id, type_id, depth]
        if scoped:
            selection.append(_scope_selection(project_scope))
        selected, next_cursor = page(edges, selection, limit, cursor)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(edges), returned=len(selected),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    projected = [project_fields(edge, fields) for edge in selected]
    result = {"items": projected}
    ends = {edge[side] for edge in projected for side in ("from", "to")}
    nodes = [from_id, *sorted(ends - {from_id})]
    if meta["actual_view"] == "graph":
        result = {"nodes": nodes, "edges": projected}
        if output == "markdown":
            result["mermaid"] = mermaid_graph(nodes, projected)
    boundary = [{"id": node, "project": project_of(node_paths[node]), "in_active_scope": False}
                for node in nodes if closed(node)]
    if boundary:
        result["boundary"] = boundary
    resolve_reason = _node_disabled_reason(ctx, payload)
    disabled_nodes = []
    for node in nodes:
        path, reason = resolve_reason(node)
        if reason is not None:
            disabled_nodes.append({"id": node, "path": path, "disabled": True, "disabled_by": reason})
    if disabled_nodes:
        result["disabled_nodes"] = disabled_nodes
    diagnostics = []
    if meta["actual_view"] != view:
        diagnostics.append({"code": "view.fallback", "severity": "info", "path": "",
                            "message": "The available views for relations graph are graph and flat."})
    response = Envelope.result(meta, result, diagnostics=diagnostics)
    if boundary:
        response.next_actions = _closed_project_hint(roots, boundary[0]["project"])
    emit(response, output)


@relations.command("search", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--from", "from_ids", default=None, help="Набор по doc_id, пути или record_id; несколько через |.")
@click.option("--doc-type", "doc_types_opt", multiple=True, help="Набор: тип документа; через |.")
@click.option("--entity-type", "entity_types_opt", multiple=True, help="Набор: тип записи; вместе с --doc-type — объединение.")
@click.option("--status", "statuses_opt", multiple=True, help="Набор: статус документа или записи; через |.")
@click.option("--tag-in", multiple=True, help="Набор: хотя бы один тег; через |.")
@click.option("--within", default=None, help="Набор: только из этих папок; через |.")
@click.option("--query", default=None, help="Набор: все слова есть в заголовке, пути или тегах.")
@click.option("--relation-type", "relation_types_opt", multiple=True,
              help="Типы связей (mention, related, covers и типы датасета); через |. Не указано — все.")
@click.option("--related-type", "related_types_opt", multiple=True,
              help="Тип связанной сущности (тип документа или записи); через |. Не указано — все.")
@click.option("--detail", type=click.Choice(["minimal", "brief", "full"]), default="brief", show_default=True)
@click.option("--depth", type=click.IntRange(0, 100), default=1, show_default=True)
@click.option("--view", type=click.Choice(["graph", "tree"]), default="graph", show_default=True)
@click.option("--limit", type=click.IntRange(1, 200), default=20, show_default=True, help="Вершин набора на страницу.")
@click.option("--cursor")
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default=None,
              help="Архив: active (по умолчанию), archive, all.")
def relations_search(roots, output, no_input, from_ids, doc_types_opt, entity_types_opt, statuses_opt, tag_in,
                     within, query, relation_types_opt, related_types_opt, detail, depth, view, limit, cursor,
                     archive_scope):
    """Набор документов или записей и всё, что с ними связано (связи, упоминания, related, covers)."""
    from todoc.application.related_search import (DERIVED_TYPES, build_graph, build_tree, project_node, traverse,
                                                  tree_outline)
    meta = _collection_meta("relations search", view)
    try:
        if from_ids is not None and any((doc_types_opt, entity_types_opt, statuses_opt, tag_in, within, query)):
            raise TodocError("Use either --from or collection filters (--doc-type, --status, …).", EXIT_USAGE,
                             "usage.error")
        ctx = _single_context(roots, "relations")
        project_scope = _scope(ctx)
        scoped = project_scope.layout == "projects"
        meta["scope"] = {"dataset_id": ctx.dataset_id, "depth": depth, "detail": detail, **_scope_meta(project_scope)}
        payload = ctx.read_index(sections=("folders", "relations", "mentions", "records"))
        graph = build_graph(payload["documents"], payload["records"], payload["relations"],
                            payload.get("mentions") or [])
        types = ctx.registry_types
        relation_types = parse_pipe_filter(
            relation_types_opt, allowed=set(types.relation_types) | set(DERIVED_TYPES)
            | {edge["type_id"] for edge in graph.edges}, unknown_code="usage.unknown_value")
        node_types = {node["type"] for node in graph.nodes.values() if node["type"]}
        related_types = parse_pipe_filter(related_types_opt, allowed=set(types.doc_types) | set(types.entity_types)
                                          | node_types, unknown_code="usage.unknown_value")
        doc_types = parse_pipe_filter(doc_types_opt, allowed=set(types.doc_types)
                                      | {doc["doc_type"] for doc in payload["documents"]},
                                      unknown_code="usage.unknown_value")
        entity_types = parse_pipe_filter(entity_types_opt, allowed=set(types.entity_types)
                                         | {record["entity_type"] for record in payload["records"]},
                                         unknown_code="usage.unknown_value")
        statuses = split_values(statuses_opt)
        tag_any = split_values(part.casefold() for part in tag_in)
        folder_types = {folder["path"]: folder["dir_type"] for folder in payload["folders"]}
        within_paths: tuple[str, ...] = ()
        if within is not None:
            within_paths = _scoped_within(ctx, project_scope, normalize_scopes(within), existing_only=True)
            meta["scope"]["within"] = list(within_paths)
            missing = [path for path in within_paths if path not in folder_types]
            if missing:
                raise TodocError(f"Folder not found: {', '.join(missing)}", EXIT_USAGE, "usage.path_not_found")
        eff_scope = resolve_archive_scope(archive_scope, explicit_scope=archive_scope is not None,
                                          within_paths=within_paths, folder_types=folder_types)

        def visible(node_id: str) -> bool:
            node = graph.nodes[node_id]
            return node["path"] is None or matches_scope(node["archived"], eff_scope)

        def closed(node_id: str) -> bool:
            path = graph.nodes[node_id]["path"]
            return scoped and path is not None and not _in_scope(project_scope, path)

        if from_ids is not None:
            seeds = []
            for value in split_values([from_ids]):
                node_id = graph.canonical(value)
                if graph.nodes.get(node_id, {}).get("kind", "missing") == "missing":
                    raise TodocError(f"Unknown node: {value}", EXIT_USAGE, "relations.unknown_node")
                _ensure_in_scope(project_scope, graph.nodes[node_id]["path"])
                seeds.append(node_id)
            meta["scope"]["from"] = seeds
            seeds = sorted(dict.fromkeys(seeds), key=lambda node_id: graph.nodes[node_id]["path"])
        else:
            words = (query or "").casefold().split()

            def chosen(node: dict[str, Any]) -> bool:
                text = " ".join([node["title"] or "", node["path"], *node["tags"]]).casefold()
                return ((not (doc_types or entity_types) or node["doc_type"] in doc_types
                         or (node["kind"] == "record" and node["type"] in entity_types))
                        and (not statuses or node["status"] in statuses)
                        and tag_matches(node["tags"], tag_any, ())
                        and (not within_paths or within_any(node["path"], within_paths))
                        and all(word in text for word in words))

            seeds = [node["id"] for node in sorted(graph.nodes.values(), key=lambda node: node["path"] or "")
                     if node["kind"] != "missing" and visible(node["id"]) and not closed(node["id"]) and chosen(node)]
        selection = [2, "relations search", ctx.dataset_id, payload["corpus_digest"], seeds, list(relation_types),
                     list(related_types), detail, depth, view, eff_scope]
        if scoped:
            selection.append(_scope_selection(project_scope))
        selected, next_cursor = page(seeds, selection, limit, cursor)
        options = {"depth": depth, "relation_types": relation_types, "related_types": related_types,
                   "visible": visible, "boundary": closed}
        if view == "graph":
            walk = traverse(graph, selected, **options)
            reached, nodes_truncated = walk.reached, walk.nodes_truncated
            result: dict[str, Any] = {"seeds": selected, "nodes": [], "edges": walk.edges}
            if output == "markdown":
                result["mermaid"] = mermaid_graph(reached, walk.edges)
        else:
            trees, reached_set, nodes_truncated = [], {}, False
            for seed in selected:
                walk = traverse(graph, [seed], **options)
                trees.append(build_tree(seed, walk.discovery))
                reached_set.update(dict.fromkeys(walk.reached))
                nodes_truncated = nodes_truncated or walk.nodes_truncated
            reached = list(reached_set)
            result = {"trees": trees, "nodes": []}
            if output != "json":
                result["tree_outline"] = tree_outline(trees, graph.nodes)
        resolve_reason = _node_disabled_reason(ctx, payload)
        result["nodes"] = [
            project_node(graph.nodes[node_id], detail, disabled_by=resolve_reason(node_id)[1])
            for node_id in reached
        ]
        in_answer = set(reached)
        result["unresolved"] = [item for item in graph.unresolved if item["source"] in in_answer]
        boundary = [{"id": node_id, "project": project_of(graph.nodes[node_id]["path"]), "in_active_scope": False}
                    for node_id in reached if closed(node_id)]
        if boundary:
            result["boundary"] = boundary
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(seeds), returned=len(selected), truncated=next_cursor is not None,
                next_cursor=next_cursor, nodes_truncated=nodes_truncated)
    response = Envelope.result(meta, result)
    if boundary:
        response.next_actions = _closed_project_hint(roots, boundary[0]["project"])
    emit(response, output)


@relations.command("tree", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--from", "from_id", required=True)
@click.option("--entity-type", "type_id", default=None)
@click.option("--type", "type_id_deprecated", default=None, deprecated=True, help="Deprecated: use --entity-type.")
@click.option("--depth", type=click.IntRange(0, 100), default=1, show_default=True)
@click.option("--limit", type=click.IntRange(1, 1000), default=100, show_default=True)
@click.option("--cursor")
def relations_tree(roots: tuple[str, ...], output: str, no_input: bool, from_id: str,
                   type_id: str | None, type_id_deprecated: str | None, depth: int, limit: int, cursor: str | None) -> None:
    """Return a page of relation traversal with ancestor context."""
    type_id = _type_precondition(type_id, type_id_deprecated)
    meta = _collection_meta("relations tree", "tree")
    try:
        resolved = resolve_roots(_effective_roots(roots))
        if len(resolved) != 1:
            raise TodocError("Choose exactly one DATA_ROOT.", EXIT_USAGE, "relations.multiple_roots")
        ctx = DatasetContext(resolved[0])
        payload = ctx.read_index(sections=("relations", "mentions", "records"))
        meta["scope"] = {"dataset_id": ctx.dataset_id, "from": from_id, "depth": depth}
        anchor, relations_rows = _mention_anchor(payload, from_id)
        if anchor != from_id:
            meta["scope"]["from_resolved"] = anchor
            from_id = anchor
        key = selection_key([2, "relations tree", ctx.dataset_id, payload["corpus_digest"], from_id, type_id, depth])
        start = cursor_offset(cursor, key)
        full = build_tree(relations_rows, from_id, type_id, depth, None,
                          mentions=payload.get("mentions"))
        tree, total = slice_relation_tree(full, start, start + limit)
        if cursor is not None and start >= total:
            raise TodocError("Cursor is outside this selection.", EXIT_USAGE, "cursor.invalid")
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    next_cursor = next_page_cursor(key, start + limit, total)
    meta.update(complete=True, total=total, returned=min(limit, total - start),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    result = {"tree": tree}
    if output != "json":
        result["outline"] = relations_tree_text(tree)
    resolve_reason = _node_disabled_reason(ctx, payload)
    disabled_nodes = []
    for node_id in _relation_tree_ids(tree):
        path, reason = resolve_reason(node_id)
        if reason is not None:
            disabled_nodes.append({"id": node_id, "path": path, "disabled": True, "disabled_by": reason})
    if disabled_nodes:
        result["disabled_nodes"] = disabled_nodes
    emit(Envelope.result(meta, result), output)


@cli.group()
@click.pass_context
def types(ctx: click.Context) -> None:
    """Type catalog."""


@types.command("create", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--kind", type=click.Choice(["dir_type", "doc_type", "entity_type", "relation_type"]), required=True)
@click.option("--id", "type_id", required=True, help="1–2 слова в snake_case (<= 40 символов).")
@click.option("--description", default="", help="Краткое описание типа.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-plan-hash")
def types_create(roots: tuple[str, ...], output: str, no_input: bool, kind: str, type_id: str,
                 description: str, preview: bool, apply_: bool, if_plan_hash: str | None) -> None:
    """Создать дескриптор нового типа (строго snake_case, preview по умолчанию)."""
    _check_action_flags(preview, apply_)
    validate_type_id_for_create(type_id)
    ctx = _single_context(roots, "types")
    stores = {"dir_type": ctx.registry_types.dir_types, "doc_type": ctx.registry_types.doc_types,
              "entity_type": ctx.registry_types.entity_types, "relation_type": ctx.registry_types.relation_types}
    base = _type_base(ctx, kind, type_id)
    if type_id in stores[kind] or base.exists():
        raise ConflictError(f"{kind} {type_id!r} already exists.", "types.exists")
    files = build_type_scaffold(ctx.dataset, kind, type_id, description)
    plan_hash = selection_key([ctx.dataset_id, kind, type_id, sorted(files.items())])
    if if_plan_hash is not None and if_plan_hash != plan_hash:
        raise ConflictError("The type creation plan is stale.", "write.hash_mismatch")
    if not apply_:
        _emit_command_result(ctx, {"kind": kind, "type_id": type_id, "files": sorted(files),
                                   "plan_hash": plan_hash, "preview": True, "applied": False}, output)
        return
    for rel_path, content in sorted(files.items()):
        atomic_write(ctx.root / rel_path, content)
    _emit_command_result(ctx, {"kind": kind, "type_id": type_id, "files": sorted(files),
                               "plan_hash": plan_hash, "preview": False, "applied": True}, output)


@types.command("list", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--kind", type=click.Choice(["dir_type", "doc_type", "entity_type", "relation_type"]))
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(1, 1000), default=100)
@click.option("--cursor")
@click.option("--view", default="flat")
def types_list(roots: tuple[str, ...], output: str, no_input: bool, kind: str | None,
               include: str | None, exclude: str | None, limit: int, cursor: str | None, view: str) -> None:
    """List registered types with their kind and descriptor summary."""
    ctx = _single_context(roots, "types")
    registry = ctx.registry_types
    stores = {"dir_type": registry.dir_types, "doc_type": registry.doc_types,
              "entity_type": registry.entity_types, "relation_type": registry.relation_types}
    rows = []
    for name, store in stores.items():
        if kind is None or kind == name:
            for type_id, descriptor in sorted(store.items()):
                rows.append({"kind": name, "type_id": type_id, "version": descriptor.get("version"),
                             "format": descriptor.get("format"), "description": descriptor.get("description")})
    meta = _collection_meta("types list")
    meta["requested_view"] = view
    meta["scope"] = {"dataset_id": ctx.dataset_id, "kind": kind}
    meta["counts"] = {name: len(store) for name, store in stores.items()}
    fields = selected_fields(("kind", "type_id", "version", "format", "description"), include, exclude,
                             structural=("kind", "type_id"))
    _emit_flat_page(meta, rows, [2, "types list", ctx.dataset_id, kind, stores], fields, limit, cursor, output)


def _type_bundle(ctx: DatasetContext, kind: str, descriptor: dict[str, Any]) -> dict[str, Any]:
    """Template + CRUD prompt locations of a type, with existence flags.

    A path the agent cannot open is reported as ``exists: false`` instead of being
    omitted, so a caller can tell "type has no prompts" from "prompts are missing".
    """
    if kind not in ("doc_type", "entity_type"):
        return {"template": None, "prompts": {}, "schema": None}
    kind_dir = type_kind_dir(ctx.dataset, kind)
    type_id = str(descriptor.get("type_id", ""))
    path = template_file(ctx.root, ctx.dataset, kind, descriptor)
    template = None
    if path is not None:
        template = {"path": rel_todoc(ctx.root, path), "exists": path.is_file()}
    prompts = {
        operation: {"path": f".todoc/{kind_dir}/{type_id}/{path.relative_to(_type_base(ctx, kind, type_id)).as_posix()}",
                            "exists": path.is_file()}
        for operation, path in prompt_files(ctx.root, ctx.dataset, kind, descriptor).items()
    }
    schema = schema_file(ctx.root, ctx.dataset, kind, descriptor)
    return {"template": template, "prompts": prompts,
            "schema": ({"path": rel_todoc(ctx.root, schema), "exists": schema.is_file()}
                       if schema is not None else None)}


def _type_base(ctx: DatasetContext, kind: str, type_id: str) -> Path:
    return ctx.root / ".todoc" / type_kind_dir(ctx.dataset, kind) / type_id


@types.command("metadata", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--limit", type=click.IntRange(1, 1000), default=50)
@click.option("--cursor")
def types_metadata(roots: tuple[str, ...], output: str, limit: int, cursor: str | None) -> None:
    """Preview adoption of the common document metadata schema."""
    ctx = _single_context(roots, "types")
    configured = load_metadata_schema(ctx.root)
    schema = configured if configured is not None else default_metadata_schema()
    payload = ctx.read_index(sections=())
    meta = _collection_meta("types metadata")
    meta["scope"] = {"dataset_id": ctx.dataset_id}
    if failures := document_read_failures(payload, "."):
        emit(Envelope.collection(meta, [], diagnostics=failures), output)
        raise click.exceptions.Exit(EXIT_INCOMPLETE)
    all_findings = []
    inspected = 0
    for doc in payload["documents"]:
        if not doc["managed_metadata"]:
            continue
        inspected += 1
        findings = metadata_errors(doc["attributes"], schema, doc["metadata_pointer"])
        if findings:
            all_findings.append({
                "path": doc["path"], "id": doc["document_id"],
                "violations": [{"pointer": pointer, "message": message} for pointer, message in findings],
            })
    rows, next_cursor = page(all_findings, [2, "types metadata", ctx.dataset_id,
                                            payload["corpus_digest"], schema], limit, cursor)
    meta.update(complete=True, total=len(all_findings), returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    emit(Envelope.result(meta, {"items": rows, "inspected": inspected,
                                "installed": configured is not None, "path": SCHEMA_PATH, "schema": schema}), output)


@types.command("show", cls=UnifiedCommand)
@click.argument("type_id")
@click.option("--kind", "requested_kind", type=click.Choice(
    ["dir_type", "doc_type", "entity_type", "relation_type"]))
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def types_show(type_id: str, roots: tuple[str, ...], output: str, no_input: bool,
               requested_kind: str | None) -> None:
    ctx = _single_context(roots, "types")
    for kind, store in (("dir_type", ctx.registry_types.dir_types), ("doc_type", ctx.registry_types.doc_types),
                        ("entity_type", ctx.registry_types.entity_types),
                        ("relation_type", ctx.registry_types.relation_types)):
        if type_id in store and requested_kind in (None, kind):
            bundle = _type_bundle(ctx, kind, store[type_id])
            data = {"dataset_id": ctx.dataset_id, "kind": kind, "type": store[type_id],
                    "template": bundle["template"], "prompts": bundle["prompts"], "schema": bundle["schema"]}
            if kind == "doc_type":
                common = load_metadata_schema(ctx.root)
                typed = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "doc_type", _doc_types_of)
                type_schema = typed.get(type_id, ({}, ""))[0]
                data["document_metadata"] = {
                    "schema_path": SCHEMA_PATH, "enabled": common is not None,
                    "required": sorted(set((common or {}).get("required", [])) | set(type_schema.get("required", []))),
                    "fields": _document_filter_fields(ctx, (type_id,)),
                }
            _emit_command_result(ctx, data, output,
                     next_actions=[{"argv": _root_argv(roots) + ["types", "prompt", type_id, "--op", "create", "--kind", kind],
                                    "purpose": "Взять стартовый промпт создания документа этого типа"}]
                     if bundle["prompts"] else [])
            return
    raise ValidationError(f"Unknown type: {type_id}", "types.unknown")


@types.command("prompt", cls=UnifiedCommand)
@click.argument("type_id")
@click.option("--kind", "requested_kind", type=click.Choice(["doc_type", "entity_type"]))
@click.option("--op", "operation", type=click.Choice(list(PROMPT_OPERATIONS)), default="create", show_default=True)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def types_prompt(type_id: str, operation: str, roots: tuple[str, ...], output: str, no_input: bool,
                 requested_kind: str | None) -> None:
    """Starter prompt of a type for one CRUD operation (read/create/edit/delete)."""
    ctx = _single_context(roots, "types")
    for kind, store in (("doc_type", ctx.registry_types.doc_types), ("entity_type", ctx.registry_types.entity_types)):
        if type_id in store and requested_kind in (None, kind):
            paths = prompt_files(ctx.root, ctx.dataset, kind, store[type_id])
            path = paths.get(operation)
            if path is None or not path.is_file():
                raise ValidationError(
                    f"No {operation!r} prompt for type {type_id!r} "
                    f"(expected {path.name if path is not None else 'prompts/'}",
                    "types.prompt_missing")
            text = path.read_text(encoding="utf-8")
            result = {"type_id": type_id, "kind": kind, "operation": operation,
                      "path": f".todoc/{type_kind_dir(ctx.dataset, kind)}/{type_id}/prompts/{operation}.md",
                      "prompt": text, "chars": len(text)}
            envelope = Envelope.result({"command": "types prompt",
                                        "scope": {"dataset_id": ctx.dataset_id, "root": str(ctx.root)}}, result)
            if operation == "read" and store[type_id].get("flows"):
                _attach_offered_flows(envelope, *_offered_flows(ctx, ctx.read_index(sections=("records",)),
                                                                [(kind, type_id)]))
            emit(envelope, output)
            return
    raise ValidationError(f"Unknown type: {type_id}", "types.unknown")


@types.command("guide", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--format", "fmt", type=click.Choice(["markdown", "json"]), default="markdown")
@click.option("--out", default=None)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def types_guide(roots: tuple[str, ...], output: str, no_input: bool, fmt: str, out: str | None,
                preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Generated type reference (stdout or --out)."""
    _check_action_flags(preview, apply_)
    if apply_ and out is None:
        raise TodocError("--apply requires --out.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "types")
    if fmt == "json":
        text = json.dumps({"dataset_id": ctx.dataset_id,
                           "dir_types": ctx.registry_types.dir_types,
                           "doc_types": ctx.registry_types.doc_types,
                           "entity_types": ctx.registry_types.entity_types,
                           "relation_types": ctx.registry_types.relation_types}, indent=2, ensure_ascii=False)
    else:
        lines = [f"# Type system for {ctx.dataset_id}", ""]
        for kind, store in (("dir_type", ctx.registry_types.dir_types), ("doc_type", ctx.registry_types.doc_types),
                            ("entity_type", ctx.registry_types.entity_types), ("relation_type", ctx.registry_types.relation_types)):
            lines.append(f"## {kind}")
            for type_id in sorted(store):
                lines.append(f"- `{type_id}`: {store[type_id].get('description', '')}")
            lines.append("")
        text = "\n".join(lines)
    if out is None:
        _emit_command_result(ctx, {"guide": text, "format": fmt}, output)
        return
    target = resolve_output_within(ctx.root, out)
    rel = target.relative_to(ctx.root).as_posix()
    expected = file_hash(target) if target.is_file() else None
    content = text + "\n"
    digest = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    plan = WritePlan(dataset_id=ctx.dataset_id, target_path=rel, new_content=content,
                     expected_hash=expected, new_hash=digest, basis="types guide")
    plan_hash = selection_key([ctx.dataset_id, plan.to_dict()])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The guide plan is stale.", "write.hash_mismatch")
    if apply_:
        apply_write_plan(ctx.root, plan, parse_cache=ctx.parse_cache)
    _emit_command_result(ctx, {"guide": text, "format": fmt, "path": rel, "plan_hash": plan_hash,
                               "applied": apply_, "hash": digest}, output)


@cli.command("fix", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--diagnostic", required=True)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonic CAS precondition hash (plan).")
@click.option("--if-plan-hash", "if_plan_hash", deprecated=True, help="Deprecated: use --if-hash.")
def fix(roots: tuple[str, ...], output: str, no_input: bool, diagnostic: str, preview: bool,
        apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Preview/apply a supported fix (review-first)."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "fix")
    _f, _d, _r, _rel, diagnostics = ctx.scan_and_validate(write_cache=False)
    target = next((d for d in diagnostics if d.get("id") == diagnostic), None)
    if target is None:
        raise ValidationError(f"Diagnostic not found: {diagnostic}", "fix.diagnostic_not_found")
    fixes = target.get("suggested_fixes") or []
    if not fixes:
        raise ValidationError(f"Diagnostic {diagnostic} has no suggested fixes", "fix.no_fixes")
    fix0 = fixes[0]
    rel_path = str(target.get("path", ""))
    evidence = str(target.get("evidence", ""))
    # Evidence is rendered by the validator as either ``[text](target)`` for an
    # inline link or ``[[target]]`` for an Obsidian wikilink; both have to yield
    # the target, otherwise a wikilink fix can never be applied.
    if evidence.startswith("[[") and evidence.endswith("]]"):
        old_target = evidence[2:-2]
    else:
        old_target = evidence.split("](")[-1].rstrip(")") if "](" in evidence else ""
    new_target = str(fix0.get("replacement", ""))
    if not old_target or not new_target:
        raise ValidationError("Cannot derive link targets from diagnostic", "fix.cannot_apply")
    source = resolve_output_within(ctx.root, rel_path)
    old_bytes = source.read_bytes()
    source_hash = "sha256:" + hashlib.sha256(old_bytes).hexdigest()
    lines = old_bytes.decode("utf-8").splitlines(keepends=True)
    line = target.get("location", {}).get("line")
    if not isinstance(line, int) or line < 1 or line > len(lines) or lines[line - 1].count(evidence) != 1:
        raise ValidationError("Link evidence is missing or ambiguous on the source line.", "fix.cannot_apply")
    replacement = (f"[[{new_target}]]" if evidence.startswith("[[")
                   else evidence.removesuffix(f"{old_target})") + new_target + ")")
    lines[line - 1] = lines[line - 1].replace(evidence, replacement, 1)
    content = "".join(lines)
    new_hash = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    plan = WritePlan(dataset_id=ctx.dataset_id, target_path=rel_path, new_content=content,
                     expected_hash=source_hash, new_hash=new_hash, basis=f"fix {diagnostic}")
    plan_hash = selection_key([ctx.dataset_id, diagnostic, plan.to_dict()])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The fix plan is stale.", "write.hash_mismatch")
    if apply_:
        apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache,
                         event_kind="doc.fix")
        ctx.ensure_index()
    _emit_command_result(ctx, {"diagnostic": diagnostic, "fix": fix0, "plan": plan.preview_dict() if not apply_ else plan.to_dict(),
                               "plan_hash": plan_hash, "preview": not apply_, "applied": apply_,
                               "new_hash": new_hash}, output)


@cli.command("doctor", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--check", default=None, help="Comma-separated check ids.")
@click.option("--scope", default=None, help="Группа проверок: dataset | environment | all.")
@click.option("--fix", "fix_", is_flag=True, help="Preview rebuilding a missing, stale, or corrupt index.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def doctor(roots: tuple[str, ...], output: str, no_input: bool, check: str | None, scope: str | None,
           fix_: bool, preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Report checks and optionally repair the derived index."""
    _check_action_flags(preview, apply_)
    if (apply_ or if_plan_hash is not None) and not fix_:
        raise TodocError("Repair options require --fix.", EXIT_USAGE, "usage.error")
    if scope is not None and scope not in DOCTOR_SCOPES:
        raise TodocError(f"Unknown check scope: {scope!r}.", EXIT_USAGE, "usage.error")
    wanted = {part.strip() for part in check.split(",")} if check else set(DOCTOR_SCOPES["all"])
    if not wanted.issubset(DOCTOR_SCOPES["all"]):
        raise TodocError("--check expects " + ", ".join(DOCTOR_SCOPES["all"]) + ".",
                         EXIT_USAGE, "usage.error")
    selected = wanted.intersection(DOCTOR_SCOPES[scope or "all"])
    if (apply_ or if_plan_hash is not None) and "index" not in selected:
        raise TodocError("Repair requires selecting the index check.", EXIT_USAGE, "usage.error")
    environment_only = bool(selected) and selected <= set(ENVIRONMENT_CHECKS)
    contexts = [] if environment_only else (
        [_single_context(roots, "doctor")] if apply_ or if_plan_hash is not None else _contexts(roots))
    reports = []
    if environment_only:
        checks = [item for item in _environment_checks(roots) if item[0] in selected]
        checks.sort(key=lambda item: ENVIRONMENT_CHECKS.index(item[0]))
        reports.append({"dataset_id": "", "root": "", "scope": scope or "all",
                        "checks_total": len(checks),
                        "passed": sum(status == "pass" for _, status, _ in checks),
                        "checks": [{"id": cid, "status": status, "message": message}
                                   for cid, status, message in checks],
                        "fix_mode": fix_, "repair": None})
    for ctx in contexts:
        checks: list[tuple[str, str, str]] = []
        if "config" in selected:
            checks.append(("config", "pass", "Dataset config loads."))
        if "python" in selected:
            for cid, status, message in _environment_checks(roots):
                if cid in selected:
                    checks.append((cid, status, message))
        repair = None
        if "index" in selected:
            status = ctx.index_status()
            snapshot = ctx.read_index(sections=()) if fix_ or status.state == "valid" else None
            state = status.state
            if state == "valid" and snapshot["corpus_digest"] != status.meta["corpus_digest"]:
                state = "stale"
            if fix_:
                plan_hash = selection_key(["doctor", str(ctx.root), ctx.dataset_id, state, snapshot["corpus_digest"]])
                if_hash = _cas_precondition(if_hash, if_plan_hash)
                if if_hash is not None and if_hash != plan_hash:
                    raise ConflictError("The repair plan is stale.", "write.hash_mismatch")
                repair = {"operation": "index rebuild" if state != "valid" else None,
                          "index_before": state, "plan_hash": plan_hash, "applied": False}
                if apply_ and state != "valid":
                    ctx.rebuild_index(force=True, observe=False)
                    state = "valid"
                    repair["applied"] = True
            checks.append(("index", "pass" if state == "valid" else "fail",
                           f"Published index state: {state}."))
        checks.sort(key=lambda item: DOCTOR_SCOPES["all"].index(item[0]))
        reports.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root), "scope": scope or "all",
                        "checks_total": len(checks),
                        "passed": sum(status == "pass" for _, status, _ in checks),
                        "checks": [{"id": cid, "status": status, "message": message}
                                   for cid, status, message in checks],
                        "fix_mode": fix_, "repair": repair})
    _emit_result({"datasets": reports}, output, [], False)


@cli.command("status", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def status(roots: tuple[str, ...], output: str, no_input: bool) -> None:
    """Quick state snapshot (distinct from doctor)."""
    reports = []
    for ctx in _contexts(roots):
        ctx.scan()
        snapshot = ctx.index_status()
        valid = snapshot.state == "valid"
        published = snapshot.meta or {}
        counts = published.get("counts", {}) if valid else {}
        reports.append({"dataset_id": ctx.dataset_id, "root": str(ctx.root), "index_built": valid, "index_state": snapshot.state,
                        "generation_id": published.get("generation_id"),
                        "documents": counts.get("documents"), "records": counts.get("records"),
                        "ignored": ctx.last_ignored_count})
    meta = {"command": "status", "scope": {"roots": [report["root"] for report in reports]}}
    response = Envelope.result(meta, {"datasets": reports})
    response.next_actions = [
        {"argv": ["todoc", "index", "rebuild", "--root", report["root"]],
         "purpose": "Посмотреть план пересборки индекса"} for report in reports if not report["index_built"]
    ]
    emit(response, output)


ENVIRONMENT_CHECKS = ("entrypoint", "python", "venv", "encoding", "data_root", "todoc_root")
DOCTOR_SCOPES = {"dataset": ("config", "index"), "environment": ENVIRONMENT_CHECKS,
                 "all": ("config", "index", *ENVIRONMENT_CHECKS)}


def _environment_checks(roots: tuple[str, ...]) -> list[tuple[str, str, str]]:
    """Real environment probes; ``warn`` marks an optional preference, not a failure."""
    import importlib.util

    checks: list[tuple[str, str, str]] = []
    script = shutil.which("todoc")
    module_ok = importlib.util.find_spec("todoc") is not None
    checks.append(("entrypoint", "pass" if script or module_ok else "fail",
                   f"console script: {script}" if script else
                   ("python -m todoc" if module_ok else "todoc is not importable")))
    version = ".".join(str(part) for part in sys.version_info[:3])
    checks.append(("python", "pass" if sys.version_info >= (3, 11) else "fail",
                   f"Python {version} (requires 3.11+)"))
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    checks.append(("venv", "pass" if in_venv else "warn",
                   f"interpreter prefix: {sys.prefix}" + ("" if in_venv else " (system, allowed)")))
    encoding = sys.stdout.encoding or ""
    normalized = encoding.lower().replace("-", "").replace("_", "")
    checks.append(("encoding", "pass" if "utf8" in normalized else "fail",
                   f"stdout encoding: {encoding or 'unknown'} (needs UTF-8)"))
    try:
        resolved = resolve_roots(_effective_roots(roots))
    except TodocError:
        resolved = []
    existing = [path for path in resolved if path.is_dir()]
    if not resolved:
        checks.append(("data_root", "fail", "no --root and TODOC_ROOT is not set"))
    elif len(existing) == len(resolved):
        checks.append(("data_root", "pass", "DATA_ROOT: " + ", ".join(str(p) for p in resolved)))
    else:
        missing = [str(p) for p in resolved if p not in existing]
        checks.append(("data_root", "fail", "DATA_ROOT does not exist: " + ", ".join(missing)))
    if todoc_root_is_used(_effective_roots(roots)):
        checks.append(("todoc_root", "warn",
                       "DATA_ROOT comes from TODOC_ROOT (deprecated): pass --root explicitly"))
    return checks


def _emit_error(code: str, message: str, exit_code: int, output: str = "json",
                command: str | None = None) -> None:
    """Failures are envelopes too: one valid JSON per invocation, plus a human line.

    Callers (agents, scripts, MCP) parse stdout; a bare text line on stderr is
    not a machine-readable result, so the same fact is also emitted as
    ``ok: false`` with a diagnostic carrying the stable ``code``.
    """
    diagnostic = {"dataset_id": "", "id": stable_id(code, message), "code": code, "severity": "error",
                  "path": "", "location": {}, "evidence": "", "message": message, "suggested_fixes": []}
    envelope = Envelope.result({"command": command or "todoc", "scope": None}, {}, diagnostics=[diagnostic])
    envelope.next_actions = [{"argv": ["todoc", *(command.split() if command else ()), "--help"],
                              "purpose": "Показать список команд и опций"}]
    emit(envelope, output)
    sys.stderr.write(f"Error [{code}]: {message}\n")
    sys.exit(exit_code)


@cli.group()
def state() -> None:
    """Агентский стейт сессии (v1): state.json вне данных, XDG_STATE_HOME."""


@state.command("set", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("key")
@click.argument("value")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def state_set(roots: tuple[str, ...], output: str, no_input: bool, key: str, value: str,
              preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Показать или применить изменение переменной стейта."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "state")
    previous = get_var(ctx.dataset_id, key)
    plan_hash = selection_key([ctx.dataset_id, "set", key, previous, value])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The state plan is stale.", "write.hash_mismatch")
    data = set_var(ctx.dataset_id, key, value, apply=apply_)
    _emit_command_result(ctx, {"key": key, "value": data["vars"][key], "previous": previous,
                               "updated_at": data["updated_at"], "plan_hash": plan_hash, "applied": apply_}, output,
                         next_actions=[{"argv": _root_argv(roots) + ["state", "get", key],
                                        "purpose": "Перечитать записанное"}] if apply_ else None)


@state.command("get", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("key")
def state_get(roots: tuple[str, ...], output: str, no_input: bool, key: str) -> None:
    """Прочитать переменную стейта (value: null — не установлена)."""
    ctx = _single_context(roots, "state")
    value = get_var(ctx.dataset_id, key)
    _emit_command_result(ctx, {"key": key, "value": value}, output)


@state.command("list", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--prefix")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(1, 1000), default=100)
@click.option("--cursor")
@click.option("--view", default="flat")
def state_list(roots: tuple[str, ...], output: str, no_input: bool, prefix: str | None,
               include: str | None, exclude: str | None, limit: int, cursor: str | None, view: str) -> None:
    """List dataset-scoped session variables."""
    ctx = _single_context(roots, "state")
    data = load_state(ctx.dataset_id)
    rows = [{"key": key, "value": value} for key, value in sorted(data["vars"].items())
            if prefix is None or key.startswith(prefix)]
    meta = _collection_meta("state list")
    meta["requested_view"] = view
    meta["scope"] = {"dataset_id": ctx.dataset_id, "prefix": prefix}
    fields = selected_fields(("key", "value"), include, exclude, structural=("key",))
    _emit_flat_page(meta, rows, [2, "state list", ctx.dataset_id, prefix, data], fields, limit, cursor, output)


@state.command("unset", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("key")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def state_unset(roots: tuple[str, ...], output: str, no_input: bool, key: str,
                preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Показать или применить удаление переменной стейта."""
    _check_action_flags(preview, apply_)
    ctx = _single_context(roots, "state")
    previous = get_var(ctx.dataset_id, key)
    plan_hash = selection_key([ctx.dataset_id, "unset", key, previous])
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The state plan is stale.", "write.hash_mismatch")
    removed = unset_var(ctx.dataset_id, key) if apply_ else False
    _emit_command_result(ctx, {"key": key, "previous": previous, "removed": removed,
                               "plan_hash": plan_hash, "applied": apply_}, output,
                         next_actions=[{"argv": _root_argv(roots) + ["state", "list"],
                                        "purpose": "Оставшиеся переменные"}] if removed else None)


PROJECT_LIST_FIELDS = ("project", "path", "title", "description", "related_projects", "focus", "active", "core",
                       "documents")


@cli.group()
def project() -> None:
    """Проекты датасета (projects/<slug>/) и окно чтения: фокус, активные проекты, core."""


def _project_context(roots: tuple[str, ...]) -> DatasetContext:
    return _single_context(roots, "project")


def _project_scope(ctx: DatasetContext) -> EffectiveScope:
    return resolve_scope(ctx.root, ctx.dataset_id, dataset=ctx.dataset)


@project.command("list", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json")
@click.option("--no-input", is_flag=True)
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(0, 1000), default=100)
@click.option("--cursor")
def project_list(roots: tuple[str, ...], output: str, no_input: bool, include: str | None, exclude: str | None,
                 limit: int, cursor: str | None) -> None:
    """Проекты из projects/*: паспорт, маркеры focus/active/core, число документов."""
    ctx = _project_context(roots)
    scope = _project_scope(ctx)
    rows = project_inventory(ctx, scope)
    meta = _collection_meta("project list")
    meta["scope"] = {"dataset_id": ctx.dataset_id, "root": str(ctx.root), **scope_meta(scope)}
    fields = selected_fields(PROJECT_LIST_FIELDS, include, exclude, structural=("project",))
    _emit_flat_page(meta, rows, [1, "project list", ctx.dataset_id, rows], fields, limit, cursor, output)


@project.command("show", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
def project_show(roots: tuple[str, ...], output: str, no_input: bool) -> None:
    """Текущее окно чтения: раскладка, фокус, активные проекты и источник (env, state, default)."""
    ctx = _project_context(roots)
    _emit_command_result(ctx, scope_summary(ctx, _project_scope(ctx)), output)


@project.command("init", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.argument("slug")
@click.option("--title", default=None, help="Title in .config.json and HOME.md (default: the slug).")
@click.option("--description", default=None)
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--allow-layout-switch", is_flag=True,
              help="Allow the first project of a flat dataset to switch the layout to projects (bug-project-init-flat-layout-hides-corpus).")
def project_init(roots: tuple[str, ...], output: str, no_input: bool, slug: str, title: str | None,
                 description: str | None, preview: bool, apply_: bool, if_hash: str | None,
                 allow_layout_switch: bool) -> None:
    """Создать каркас projects/<slug>/ (.config.json, HOME.md, harness/, ideas/, plan/, state/, tasks/)."""
    _check_action_flags(preview, apply_)
    ctx = _project_context(roots)
    plan = plan_project_init(ctx, slug, title, description)
    result: dict[str, Any] = {"project": plan.project, "files": [change.path for change in plan.files],
                              "dirs": list(plan.dirs), "plan_hash": plan.plan_hash, "applied": False,
                              "layout_switch": plan.layout_switch}
    if apply_:
        result.update(apply_project_init(ctx, plan, if_hash=if_hash, allow_layout_switch=allow_layout_switch))
    elif if_hash is not None and if_hash != plan.plan_hash:
        raise ConflictError("The project plan is stale: request a new preview.", "write.hash_mismatch")
    argv = _root_argv(roots) + ["project"]
    diagnostics: list[dict[str, Any]] = []
    if apply_:
        next_actions = [{"argv": argv + ["use", plan.project, "--apply"], "purpose": "Сделать проект фокусом"}]
    elif plan.layout_switch is not None:
        switch = plan.layout_switch
        diagnostics.append({
            "dataset_id": ctx.dataset_id, "id": stable_id(".", "project.layout_switch", plan.project),
            "code": "project.layout_switch", "severity": "warning", "path": ".", "location": {},
            "evidence": ", ".join(switch["entries_outside"]),
            "message": (f"Первый проект переключит плоскую раскладку на projects: "
                        f"{switch['documents_outside']} документ(ов) вне projects/ пропадут из окна по умолчанию."),
            "suggested_fixes": []})
        next_actions = [
            {"argv": argv + ["migrate-flat", "--into", plan.project],
             "purpose": "Перенести плоский контент в проект (рекомендуется)"},
            {"argv": argv + ["init", plan.project, "--apply", "--if-hash", plan.plan_hash, "--allow-layout-switch"],
             "purpose": "Создать проект и сменить раскладку осознанно"}]
    else:
        next_actions = [{"argv": argv + ["init", plan.project, "--apply", "--if-hash", plan.plan_hash],
                         "purpose": "Создать проект"}]
    scope = {"dataset_id": ctx.dataset_id, "root": str(ctx.root)}
    envelope = Envelope.result({"command": command_name(click.get_current_context()), "scope": scope},
                               result, diagnostics=diagnostics)
    envelope.next_actions = next_actions
    if diagnostics:
        envelope.guidance = guidance_for(diagnostics, codes=("project.layout_switch",))
    emit(envelope, output)


@project.command("migrate-flat", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--into", "into", required=True, help="Slug of the project receiving the flat content.")
@click.option("--extract-core", is_flag=True,
              help="Move shared harness/guides/glossary/constitution (and skills/, skill/) to projects/core/.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash (required with --apply).")
def project_migrate_flat(roots: tuple[str, ...], output: str, no_input: bool, into: str, extract_core: bool,
                         preview: bool, apply_: bool, if_hash: str | None) -> None:
    """Перенести плоский датасет в projects/<into>/ одной транзакцией (preview → --apply --if-hash)."""
    _check_action_flags(preview, apply_)
    if apply_ and if_hash is None:
        raise TodocError("Review the preview first, then pass its plan_hash with --if-hash.", EXIT_USAGE,
                         "usage.error")
    ctx = _project_context(roots)
    plan = plan_migration(ctx, into, extract_core=extract_core)
    if apply_:
        result: dict[str, Any] = apply_migration(ctx, plan, if_hash=if_hash)
    else:
        if if_hash is not None and if_hash != plan.plan_hash:
            raise ConflictError("The migration plan is stale: request a new preview.", "write.hash_mismatch")
        result = {**plan.report(), "applied": False}
    argv = _root_argv(roots)
    next_actions = ([{"argv": argv + ["project", "use", plan.into, "--apply"], "purpose": "Сделать проект фокусом"},
                     {"argv": argv + ["validate", "--all"], "purpose": "Проверить датасет после миграции"}]
                    if apply_ else
                    [{"argv": argv + ["project", "migrate-flat", "--into", plan.into,
                                      *(["--extract-core"] if extract_core else []),
                                      "--apply", "--if-hash", plan.plan_hash],
                      "purpose": "Применить миграцию после проверки отчёта"}])
    _emit_command_result(ctx, result, output, next_actions=next_actions)


def _project_window_command(action: str, slugs: tuple[str, ...], roots: tuple[str, ...], output: str,
                            apply_: bool, preview: bool, if_hash: str | None, with_related: bool = False) -> None:
    _check_action_flags(preview, apply_)
    ctx = _project_context(roots)
    result = run_window_command(ctx, action, slugs, with_related=with_related, apply=apply_, if_hash=if_hash)
    argv = _root_argv(roots) + ["project"]
    if not apply_:
        next_actions = [{"argv": argv + [action, *slugs, *(["--with-related"] if with_related else []),
                                         "--apply", "--if-hash", result["plan_hash"]],
                         "purpose": "Применить изменение окна"}]
    elif result["not_connected_related"]:
        next_actions = [{"argv": argv + ["add", *result["not_connected_related"], "--apply"],
                         "purpose": "Подключить связанные проекты фокуса (related_projects)"}]
    else:
        next_actions = [{"argv": argv + ["show"], "purpose": "Проверить окно чтения"}]
    _emit_command_result(ctx, result, output, next_actions=next_actions)


def _window_options(func: Any) -> Any:
    for decorator in reversed((
        click.option("--root", "roots", multiple=True),
        click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json",
                     show_default=True),
        click.option("--no-input", is_flag=True),
        click.option("--preview", is_flag=True),
        click.option("--apply", "apply_", is_flag=True),
        click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash."),
    )):
        func = decorator(func)
    return func


@project.command("use", cls=UnifiedCommand)
@_window_options
@click.argument("slugs", nargs=-1, required=True)
@click.option("--with-related", is_flag=True, help="Also connect related_projects of the first project.")
def project_use(roots: tuple[str, ...], output: str, no_input: bool, preview: bool, apply_: bool,
                if_hash: str | None, slugs: tuple[str, ...], with_related: bool) -> None:
    """Заменить окно: первый проект — фокус, остальные — активные (core подключается сам)."""
    _project_window_command("use", slugs, roots, output, apply_, preview, if_hash, with_related)


@project.command("add", cls=UnifiedCommand)
@_window_options
@click.argument("slugs", nargs=-1, required=True)
def project_add(roots: tuple[str, ...], output: str, no_input: bool, preview: bool, apply_: bool,
                if_hash: str | None, slugs: tuple[str, ...]) -> None:
    """Добавить проекты в окно, не меняя фокус (пустой фокус получает первый)."""
    _project_window_command("add", slugs, roots, output, apply_, preview, if_hash)


@project.command("remove", cls=UnifiedCommand)
@_window_options
@click.argument("slugs", nargs=-1, required=True)
def project_remove(roots: tuple[str, ...], output: str, no_input: bool, preview: bool, apply_: bool,
                   if_hash: str | None, slugs: tuple[str, ...]) -> None:
    """Убрать проекты из окна (core защищён; фокус переходит к следующему активному)."""
    _project_window_command("remove", slugs, roots, output, apply_, preview, if_hash)


@project.command("focus", cls=UnifiedCommand)
@_window_options
@click.argument("slug")
def project_focus(roots: tuple[str, ...], output: str, no_input: bool, preview: bool, apply_: bool,
                  if_hash: str | None, slug: str) -> None:
    """Сменить фокус (проект записи по умолчанию) и добавить его в окно."""
    _project_window_command("focus", (slug,), roots, output, apply_, preview, if_hash)


# --- queues (queue plan T9 §4.9) -------------------------------------------------


@cli.group()
def queues() -> None:
    """Очереди работ (work_queue): чтение, превью и применение переходов, история."""


@queues.group("types")
def queues_types() -> None:
    """Пакет типа work_queue в датасете."""


@queues.group("steps")
def queues_steps() -> None:
    """Этапы очереди: чтение, статус, повтор, решения по инцидентам, поздние отчёты."""


def _queue_options(func: Any) -> Any:
    for decorator in reversed((
        click.option("--root", "roots", multiple=True),
        click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json",
                     show_default=True),
        click.option("--no-input", is_flag=True),
    )):
        func = decorator(func)
    return func


def _mutation_options(func: Any) -> Any:
    for decorator in reversed((
        click.option("--input-file", default=None, help="JSON request: request_id, actor, expected_revision, payload."),
        click.option("--preview", is_flag=True),
        click.option("--apply", "apply_", is_flag=True),
        click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash."),
        click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash."),
    )):
        func = decorator(func)
    return scope_options(func)


def _queue_context(roots: tuple[str, ...]) -> DatasetContext:
    return _single_context(roots, "queues")


def _load_queue_request(input_file: str | None) -> dict[str, Any]:
    if input_file is None:
        raise TodocError("This mutation needs --input-file with the JSON request.", EXIT_USAGE, "usage.error")
    try:
        value = json.loads(Path(input_file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValidationError(f"Cannot read the request {input_file}: {exc}", "queue.request_invalid") from exc
    if not isinstance(value, dict):
        raise ValidationError("The request must be a JSON object.", "queue.request_invalid")
    return value


def _queue_failure(exc: QueueFailure, output: str, roots: tuple[str, ...]) -> None:
    """Partial result: the commit state decides the next step (replay/rebuild, never a blind retry)."""
    result = {key: value for key, value in exc.result.items() if key != "next_action"}
    response = Envelope.result({"command": command_name(click.get_current_context()), "scope": None}, result,
                               diagnostics=[{"code": exc.code, "severity": "error", "message": exc.message,
                                             "path": "", "location": {}, "evidence": "", "suggested_fixes": []}])
    response.ok = False
    if result.get("committed"):
        response.next_actions = [{"argv": _root_argv(roots) + ["index", "rebuild", "--apply"],
                                  "purpose": "Пересобрать индекс: переход уже сохранён, не повторяйте его"}]
    elif result.get("recovery_required"):
        response.next_actions = [{"argv": _root_argv(roots) + ["queues", "validate", "--id",
                                                               str(result.get("queue_id", ""))],
                                  "purpose": "Проверить файлы recovery_paths вручную"}]
    emit(response, output)
    raise click.exceptions.Exit(exc.exit_code)


def _place_new_queue(request: dict[str, Any], project: str | None) -> None:
    """Multi-project §4.1 J: a new queue gets the focus project's id prefix and folder.

    The request is rewritten before planning, so preview, apply and a replay of the
    same request agree on the id, the path and the request digest.
    """
    payload = request.get("payload")
    if project is None or not isinstance(payload, dict) or not isinstance(payload.get("record_id"), str):
        return
    payload["record_id"] = namespace_record_id(payload["record_id"], project)
    raw_path = payload.get("path")
    default = "queues/" + payload["record_id"].split(":", 1)[-1] + ".json"
    payload["path"] = place_in_project(raw_path if isinstance(raw_path, str) else default, project)


def _queue_mutation(roots: tuple[str, ...], output: str, *, operation: str, queue_id: str | None,
                    node_id: str | None, input_file: str | None, preview: bool, apply_: bool, if_hash: str | None,
                    if_plan_hash: str | None, argv: list[str], set_status: str | None = None) -> None:
    _check_action_flags(preview, apply_)
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if apply_ and not if_hash:
        raise TodocError("Apply requires --if-hash from preview (a replay too).", EXIT_USAGE, "usage.error")
    ctx = _queue_context(roots)
    request = _load_queue_request(input_file)
    if operation == "create":
        _place_new_queue(request, new_record_project(_scope(ctx)))
    if set_status is not None and isinstance(request.get("payload"), dict):
        current = request["payload"].setdefault("status", set_status)
        if current != set_status:
            raise ValidationError(f"--set {set_status} and payload.status {current!r} disagree.",
                                  "queue.request_invalid")
    base = _root_argv(roots) + ["queues", *argv, "--input-file", str(input_file)]
    if apply_:
        try:
            result = apply_queue_operation(ctx, operation=operation, queue_id=queue_id, request=request,
                                           node_id=node_id, if_plan_hash=if_hash)
        except QueueFailure as exc:
            _queue_failure(exc, output, roots)
        result.pop("index", None)
        target = result["result"].get("queue_id", queue_id)
        next_actions = [{"argv": _root_argv(roots) + ["queues", "next", "--id", str(target)],
                         "purpose": "Следующие готовые этапы"},
                        {"argv": _root_argv(roots) + ["queues", "status", "--id", str(target)],
                         "purpose": "Статус и условия завершения"}]
        if result.get("replayed"):
            next_actions.insert(0, {"argv": _root_argv(roots) + ["index", "status"],
                                    "purpose": "Повтор вернул сохранённый результат; проверить свежесть индекса"})
        _emit_command_result(ctx, result, output, next_actions=next_actions)
        return
    plan = plan_queue_operation(ctx, operation=operation, queue_id=queue_id, request=request, node_id=node_id)
    if if_hash is not None and if_hash != plan.plan_hash:
        raise ConflictError("Preview differs from --if-hash: the queue or its inputs changed.", "queue.plan_stale")
    summary = {**plan.summary(), "applied": False, "preview": True}
    _emit_command_result(ctx, summary, output, next_actions=[
        {"argv": base + ["--apply", "--if-hash", plan.plan_hash],
         "purpose": "Применить тот же запрос (файл не должен измениться: иначе нужен новый превью)"}])


def _queue_collection(ctx: DatasetContext, command: str, rows: list[dict[str, Any]], selection: list[Any],
                      fields: tuple[str, ...], limit: int, cursor: str | None, output: str,
                      extra: dict[str, Any] | None = None) -> None:
    meta = _collection_meta(command)
    meta["scope"] = {"dataset_id": ctx.dataset_id, "root": str(ctx.root), **(extra or {})}
    _emit_flat_page(meta, rows, selection, fields, limit, cursor, output)


@queues_types.command("install", cls=UnifiedCommand)
@_queue_options
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
@click.option("--if-plan-hash", deprecated=True, help="Deprecated: use --if-hash.")
def queues_types_install(roots: tuple[str, ...], output: str, no_input: bool, preview: bool, apply_: bool,
                         if_hash: str | None, if_plan_hash: str | None) -> None:
    """Установить пакет типа work_queue (только отсутствующий; изменённый — конфликт)."""
    _check_action_flags(preview, apply_)
    if_hash = _cas_precondition(if_hash, if_plan_hash)
    if apply_ and not if_hash:
        raise TodocError("Apply requires --if-hash from preview.", EXIT_USAGE, "usage.error")
    ctx = _queue_context(roots)
    if apply_:
        try:
            result = apply_queue_type_install(ctx, if_plan_hash=if_hash)
        except QueueFailure as exc:
            _queue_failure(exc, output, roots)
        result.pop("index", None)
        _emit_command_result(ctx, result, output, next_actions=[
            {"argv": _root_argv(roots) + ["types", "show", "work_queue"],
             "purpose": "Прочитать тип и его подсказки"}])
        return
    plan = plan_queue_type_install(ctx)
    if if_hash is not None and if_hash != plan.plan_hash:
        raise ConflictError("Preview is stale; request a new preview.", "queue.plan_stale")
    result = {"preview": True, "applied": False, "plan_hash": plan.plan_hash,
              "already_installed": plan.already_installed,
              "files": [change.path for change in plan.files if change.before != change.after]}
    _emit_command_result(ctx, result, output, next_actions=None if plan.already_installed else [
        {"argv": _root_argv(roots) + ["queues", "types", "install", "--apply", "--if-hash", plan.plan_hash],
         "purpose": "Установить пакет"}])


@queues.command("list", cls=UnifiedCommand)
@_queue_options
@click.option("--status", default=None, help="Queue status: open|in_progress|paused|done|cancelled.")
@click.option("--actor", default=None, help="Actor id that created the queue or ran an attempt.")
@click.option("--within", default=None, help="Folder relative to DATA_ROOT.")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(0, 1000), default=50)
@click.option("--cursor")
def queues_list(roots: tuple[str, ...], output: str, no_input: bool, status: str | None, actor: str | None,
                within: str | None, include: str | None, exclude: str | None, limit: int,
                cursor: str | None) -> None:
    """Очереди датасета: статус, ревизия, прогресс (без попыток и квитанций)."""
    ctx = _queue_context(roots)
    scope = normalize_scope(within) if within is not None else None
    rows, fingerprint = list_queues(ctx, status=status, actor=actor, within=scope)
    fields = selected_fields(QUEUE_LIST_FIELDS, include, exclude, structural=("record_id",))
    _queue_collection(ctx, "queues list", rows, [1, "queues list", ctx.dataset_id, fingerprint, status, actor,
                                                 scope, list(fields)], fields, limit, cursor, output,
                      {"status": status, "actor": actor, "within": scope})


@queues.command("read", cls=UnifiedCommand)
@_queue_options
@click.option("--id", "queue_id", required=True)
@click.option("--fields", "include", help="Extra: tree, on_error, based_on, conforms_to, incidents, receipts, steps.")
@click.option("--exclude-fields", "exclude")
@click.option("--budget", type=click.IntRange(1, 10000), default=None,
              help="Max newest items of incidents/receipts/steps.")
def queues_read(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, include: str | None,
                exclude: str | None, budget: int | None) -> None:
    """Сводка очереди: статус, прогресс, условия завершения, привязки (без попыток и квитанций)."""
    ctx = _queue_context(roots)
    if include is not None:
        fields = selected_fields(QUEUE_FIELDS + QUEUE_EXTRA_FIELDS, include, exclude, structural=("record_id",))
    else:
        fields = selected_fields(QUEUE_FIELDS, None, exclude, structural=("record_id",))
    _emit_command_result(ctx, queue_read(ctx, queue_id, fields, budget), output)


@queues.command("status", cls=UnifiedCommand)
@_queue_options
@click.option("--id", "queue_id", required=True)
@click.option("--set", "set_status", type=click.Choice(["paused", "in_progress", "done", "cancelled"]),
              default=None, help="Change the queue status (needs --input-file).")
@_mutation_options
def queues_status(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, set_status: str | None,
                  input_file: str | None, preview: bool, apply_: bool, if_hash: str | None,
                  if_plan_hash: str | None) -> None:
    """Без --set — только чтение статуса; с --set — превью/применение смены статуса очереди."""
    if set_status is None:
        if input_file is not None or apply_ or if_hash or if_plan_hash:
            raise TodocError("Without --set, queues status only reads.", EXIT_USAGE, "usage.error")
        ctx = _queue_context(roots)
        view = load_queue_view(ctx, queue_id)
        _emit_command_result(ctx, {key: value for key, value in view.status.items() if key != "steps"}
                             | {"path": view.path}, output)
        return
    _queue_mutation(roots, output, operation="status", queue_id=queue_id, node_id=None, input_file=input_file,
                    preview=preview, apply_=apply_, if_hash=if_hash, if_plan_hash=if_plan_hash,
                    argv=["status", "--id", queue_id, "--set", set_status], set_status=set_status)


@queues.command("next", cls=UnifiedCommand)
@_queue_options
@click.option("--id", "queue_id", required=True)
@click.option("--limit", type=click.IntRange(0, 1000), default=20)
@click.option("--cursor")
def queues_next(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, limit: int,
                cursor: str | None) -> None:
    """Готовые к старту этапы в порядке дерева; пустой ответ объясняет причину."""
    ctx = _queue_context(roots)
    view = load_queue_view(ctx, queue_id)
    rows = [row for row in view.status["steps"] if row["ready"]]
    meta = _collection_meta("queues next")
    meta["scope"] = {"dataset_id": ctx.dataset_id, "root": str(ctx.root), "queue_id": queue_id}
    meta["empty_reason"] = explain_next(view)
    fields = ("id", "type", "effective_status", "activation", "attempt_count")
    _emit_flat_page(meta, rows, [1, "queues next", ctx.dataset_id, view.fingerprint, queue_id], fields, limit,
                    cursor, output)


@queues.command("create", cls=UnifiedCommand)
@_queue_options
@_mutation_options
def queues_create(roots: tuple[str, ...], output: str, no_input: bool, input_file: str | None, preview: bool,
                  apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Создать очередь из черновика (payload: record_id, title, goal, tree, …)."""
    _queue_mutation(roots, output, operation="create", queue_id=None, node_id=None, input_file=input_file,
                    preview=preview, apply_=apply_, if_hash=if_hash, if_plan_hash=if_plan_hash, argv=["create"])


@queues.command("edit", cls=UnifiedCommand)
@_queue_options
@click.option("--id", "queue_id", required=True)
@_mutation_options
def queues_edit(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, input_file: str | None,
                preview: bool, apply_: bool, if_hash: str | None, if_plan_hash: str | None) -> None:
    """Изменить очередь структурированными операциями payload.ops (одна ревизия)."""
    _queue_mutation(roots, output, operation="edit", queue_id=queue_id, node_id=None, input_file=input_file,
                    preview=preview, apply_=apply_, if_hash=if_hash, if_plan_hash=if_plan_hash,
                    argv=["edit", "--id", queue_id])


@queues.command("history", cls=UnifiedCommand)
@_queue_options
@click.option("--id", "queue_id", required=True)
@click.option("--step", default=None, help="Only events of this step (node id).")
@click.option("--limit", type=click.IntRange(0, 1000), default=50)
@click.option("--cursor")
def queues_history(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, step: str | None,
                   limit: int, cursor: str | None) -> None:
    """События очереди: переходы (semantic) и прочие записи её файла (sync, move)."""
    ctx = _queue_context(roots)
    rows, digest = queue_history(ctx, queue_id, step)
    _queue_collection(ctx, "queues history", rows, [1, "queues history", ctx.dataset_id, digest, step],
                      QUEUE_HISTORY_FIELDS, limit, cursor, output, {"queue_id": queue_id, "step": step})


@queues.command("validate", cls=UnifiedCommand)
@_queue_options
@click.option("--id", "queue_id", required=True)
def queues_validate(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str) -> None:
    """Проверить одну очередь: структура, инварианты, привязки (exit 3 при ошибках)."""
    ctx = _queue_context(roots)
    report = validate_one(ctx, queue_id)
    response = Envelope.result({"command": "queues validate", "scope": {"dataset_id": ctx.dataset_id,
                                                                        "root": str(ctx.root)}},
                               {key: value for key, value in report.items() if key != "diagnostics"},
                               diagnostics=report["diagnostics"])
    response.ok = report["valid"]
    emit(response, output)
    if not report["valid"]:
        raise click.exceptions.Exit(EXIT_VALIDATION)


@queues_steps.command("list", cls=UnifiedCommand)
@_queue_options
@click.option("--queue", "queue_id", required=True)
@click.option("--status", default=None, help="Effective step status.")
@click.option("--actor", default=None, help="Actor id of the last attempt.")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(0, 1000), default=50)
@click.option("--cursor")
def queues_steps_list(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, status: str | None,
                      actor: str | None, include: str | None, exclude: str | None, limit: int,
                      cursor: str | None) -> None:
    """Этапы очереди: статус, активация, готовность, actor последней попытки."""
    ctx = _queue_context(roots)
    view = load_queue_view(ctx, queue_id)
    rows = step_rows(view, status=status, actor=actor)
    if include is not None:
        fields = selected_fields(QUEUE_STEP_FIELDS + QUEUE_STEP_EXTRA_FIELDS, include, exclude, structural=("id",))
    else:
        fields = selected_fields(QUEUE_STEP_FIELDS, None, exclude, structural=("id",))
    _queue_collection(ctx, "queues steps list", rows, [1, "queues steps list", ctx.dataset_id, view.fingerprint,
                                                       queue_id, status, actor, list(fields)],
                      fields, limit, cursor, output, {"queue_id": queue_id, "status": status, "actor": actor})


@queues_steps.command("read", cls=UnifiedCommand)
@_queue_options
@click.option("--queue", "queue_id", required=True)
@click.option("--id", "node_id", required=True)
@click.option("--fields", "include", help="Add 'attempts' for the full attempt history of this step.")
@click.option("--exclude-fields", "exclude")
@click.option("--budget", type=click.IntRange(1, 10000), default=None, help="Max newest attempts.")
def queues_steps_read(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, node_id: str,
                      include: str | None, exclude: str | None, budget: int | None) -> None:
    """Этап: определение, вычисленный статус, блокеры, последняя попытка, инциденты."""
    ctx = _queue_context(roots)
    if include is not None:
        fields = selected_fields(QUEUE_STEP_READ_FIELDS + ("attempts",), include, exclude, structural=("id",))
    else:
        fields = selected_fields(QUEUE_STEP_READ_FIELDS, None, exclude, structural=("id",))
    _emit_command_result(ctx, step_read(load_queue_view(ctx, queue_id), node_id, fields, budget), output)


@queues_steps.command("status", cls=UnifiedCommand)
@_queue_options
@click.option("--queue", "queue_id", required=True)
@click.option("--id", "node_id", required=True)
@click.option("--set", "set_status", type=click.Choice(["in_progress", "waiting", "blocked", "done", "failed",
                                                         "cancelled"]), default=None,
              help="Change the step status (needs --input-file).")
@_mutation_options
def queues_steps_status(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, node_id: str,
                        set_status: str | None, input_file: str | None, preview: bool, apply_: bool,
                        if_hash: str | None, if_plan_hash: str | None) -> None:
    """Без --set — чтение этапа; с --set — старт, ожидание, завершение, ошибка или отмена этапа."""
    if set_status is None:
        if input_file is not None or apply_ or if_hash or if_plan_hash:
            raise TodocError("Without --set, queues steps status only reads.", EXIT_USAGE, "usage.error")
        ctx = _queue_context(roots)
        result = step_read(load_queue_view(ctx, queue_id), node_id, ("effective_status", "activation", "ready", "blockers", "attempt_count", "last_attempt"), None)
        _emit_command_result(ctx, result, output)
        return
    _queue_mutation(roots, output, operation="step.status", queue_id=queue_id, node_id=node_id,
                    input_file=input_file, preview=preview, apply_=apply_, if_hash=if_hash,
                    if_plan_hash=if_plan_hash, set_status=set_status,
                    argv=["steps", "status", "--queue", queue_id, "--id", node_id, "--set", set_status])


def _step_mutation_command(name: str, operation: str, doc: str) -> None:
    @queues_steps.command(name, cls=UnifiedCommand, help=doc)
    @_queue_options
    @click.option("--queue", "queue_id", required=True)
    @click.option("--id", "node_id", required=True)
    @_mutation_options
    def command(roots: tuple[str, ...], output: str, no_input: bool, queue_id: str, node_id: str,
                input_file: str | None, preview: bool, apply_: bool, if_hash: str | None,
                if_plan_hash: str | None) -> None:
        _queue_mutation(roots, output, operation=operation, queue_id=queue_id, node_id=node_id,
                        input_file=input_file, preview=preview, apply_=apply_, if_hash=if_hash,
                        if_plan_hash=if_plan_hash, argv=["steps", name, "--queue", queue_id, "--id", node_id])


_step_mutation_command("retry", "step.retry",
                       "Повторить failed/cancelled этап (payload: expected_status, reason, effect_resolution).")
_step_mutation_command("decide", "step.decide",
                       "Решение по инциденту этапа: route | retry | stop (payload: incident_id, decision, reason).")
_step_mutation_command("report", "step.report",
                       "Отчёт факта по попытке, начатой до паузы/отмены (payload: attempt_id, observed_at, result|error).")


def _resolve_trace_target(
    roots: tuple[str, ...], global_scope: bool
) -> tuple[DatasetContext | None, dict[str, Any], Path]:
    click_ctx = click.get_current_context()
    prefs = command_preferences(click_ctx)
    explicit_roots = roots or prefs.get("roots") or ()
    if global_scope and explicit_roots:
        raise ValidationError(
            "Cannot combine --root with --global in trace commands.",
            "trace.invalid_filter",
        )
    active = current_call()
    cli_file = active.cli_file if active is not None else None
    if global_scope:
        cfg = resolve_logging_config(cli_file=cli_file)
        return None, {"dataset_id": "global", "root": None}, log_file_for(None, cfg.log_file)
    ds_ctx = _single_context(roots, "trace")
    cfg = resolve_logging_config(
        cli_file=cli_file,
        dataset_id=ds_ctx.dataset_id,
        dataset_logging=ds_ctx.dataset.get("logging"),
        active_roots=[ds_ctx.root],
    )
    return ds_ctx, {"dataset_id": ds_ctx.dataset_id, "root": str(ds_ctx.root)}, log_file_for(ds_ctx.dataset_id, cfg.log_file)


# --- план agent-flows: агентные флоу (agent_flow) — оглавление, шаг, клон, пакет типа ---


@cli.group()
def flows() -> None:
    """Агентные флоу (agent_flow): оглавление, пошаговый проход с квизом, клон из flow, пакет типа."""


@flows.group("types")
def flows_types() -> None:
    """Пакет типа agent_flow в датасете."""


#: Row fields of ``flows tree`` (plan agent-flows §4.3).
FLOW_TOC_FIELDS = ("id", "title", "description", "path", "enabled", "nodes", "tags", "for_types")


def _flow_records(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["record_id"]: r for r in payload["records"] if r.get("entity_type") == AGENT_FLOW_TYPE}


def _flows_by_type(ctx: DatasetContext) -> dict[str, list[str]]:
    """``agent_flow`` id → type ids whose descriptors offer it (field ``flows``)."""
    registry = ctx.registry_types
    rows = [(kind, "", descriptor) for kind, store in (("dir_type", registry.dir_types),
                                                       ("doc_type", registry.doc_types),
                                                       ("entity_type", registry.entity_types))
            for descriptor in store.values()]
    offered: dict[str, list[str]] = {}
    for _kind, type_id, _path, flow_id in declared_flows(rows):
        offered.setdefault(flow_id, []).append(type_id)
    return {flow_id: list(dict.fromkeys(type_ids)) for flow_id, type_ids in offered.items()}


def _offered_flows(ctx: DatasetContext, payload: dict[str, Any],
                   types: list[tuple[str, str | None]]) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Plan agent-flows §4.4: enabled flows a read object's types offer — a guidance item and step actions.

    ``types`` are ``(kind, type_id)`` pairs (a document passes its doc_type and
    dir_type). Nothing is returned when no type declares ``flows``.
    """
    registry = ctx.registry_types
    stores = {"dir_type": registry.dir_types, "doc_type": registry.doc_types, "entity_type": registry.entity_types}
    wanted = [flow for kind, type_id in types if type_id
              for flow in (stores[kind].get(type_id) or {}).get("flows") or []]
    records = _flow_records(payload) if wanted else {}
    reason_of = _record_disabled_reason(ctx) if records else None
    flows_ = []
    for flow_id in dict.fromkeys(wanted):
        data = (records.get(flow_id) or {}).get("data")
        if data is not None and reason_of is not None and reason_of(records[flow_id]) is None:
            flows_.append({"id": flow_id, "title": data.get("title"), "description": data.get("description")})
    if not flows_:
        return None, []
    item = {**guidance_for([], codes=("flows.available",))["items"][0], "flows": flows_}
    actions = [{"argv": ["todoc", "--root", str(ctx.root), "flows", "step", "--id", row["id"]],
                "purpose": f"Агентный флоу: {row['title']}"} for row in flows_]
    return item, actions


def _attach_offered_flows(envelope: Envelope, item: dict[str, Any] | None, actions: list[dict[str, Any]]) -> None:
    """``Envelope.result`` always carries a guidance block; the offer joins its items."""
    if item is None:
        return
    envelope.guidance["items"].append(item)
    envelope.next_actions = list(envelope.next_actions or []) + actions


@flows_types.command("install", cls=UnifiedCommand)
@_queue_options
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
def flows_types_install(roots: tuple[str, ...], output: str, no_input: bool, preview: bool, apply_: bool,
                        if_hash: str | None) -> None:
    """Установить пакет типа agent_flow (только отсутствующий; изменённый — конфликт)."""
    _check_action_flags(preview, apply_)
    if apply_ and not if_hash:
        raise TodocError("Apply requires --if-hash from preview.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "flows")
    if apply_:
        try:
            result = apply_queue_type_install(ctx, if_plan_hash=if_hash, bundle=AGENT_FLOW_BUNDLE)
        except QueueFailure as exc:
            _queue_failure(exc, output, roots)
        result.pop("index", None)
        _emit_command_result(ctx, result, output, next_actions=[
            {"argv": _root_argv(roots) + ["types", "show", AGENT_FLOW_TYPE], "purpose": "Прочитать тип и его подсказки"}])
        return
    plan = plan_queue_type_install(ctx, AGENT_FLOW_BUNDLE)
    if if_hash is not None and if_hash != plan.plan_hash:
        raise ConflictError("Preview is stale; request a new preview.", "flows.plan_stale")
    result = {"preview": True, "applied": False, "plan_hash": plan.plan_hash,
              "already_installed": plan.already_installed,
              "files": [change.path for change in plan.files if change.before != change.after]}
    _emit_command_result(ctx, result, output, next_actions=None if plan.already_installed else [
        {"argv": _root_argv(roots) + ["flows", "types", "install", "--apply", "--if-hash", plan.plan_hash],
         "purpose": "Установить пакет"}])


@flows.command("tree", cls=UnifiedCommand)
@scope_options
@disabled_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--within", default=None, help="Folder relative to DATA_ROOT.")
@click.option("--query", default=None, help="Every word in id, title, description or tags.")
@click.option("--for-type", "for_type", default=None, help="Only flows a type offers (descriptor field flows).")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(0, 1000), default=100, show_default=True)
@click.option("--cursor")
def flows_tree(roots: tuple[str, ...], output: str, no_input: bool, within: str | None, query: str | None,
               for_type: str | None, include: str | None, exclude: str | None,
               limit: int, cursor: str | None) -> None:
    """Оглавление агентных флоу: что делает каждый и когда применять (по пути)."""
    ctx = _single_context(roots, "flows")
    project_scope = _scope(ctx)
    payload = ctx.read_index(sections=("records",))
    within_paths = _scoped_within(ctx, project_scope, normalize_scopes(within)) if within else None
    offered = _flows_by_type(ctx)
    disabled = _disabled_mode()
    record_reason = _record_disabled_reason(ctx)
    reasons: dict[str, str | None] = {}
    rows = []
    for record in sorted(_flow_records(payload).values(), key=lambda r: r["path"]):
        row = toc_row(record, offered.get(record["record_id"], []))
        reasons[row["path"]] = record_reason(record)
        if not _in_scope(project_scope, record["path"]):
            continue
        if within_paths is not None and not within_any(record["path"], within_paths):
            continue
        if (for_type is not None and for_type not in row["for_types"]) or not matches_query(row, query):
            continue
        rows.append(row)
    rows, hidden = select(rows, disabled, lambda row: reasons[row["path"]])
    fields = selected_fields(FLOW_TOC_FIELDS, include, exclude, structural=("id", "path")) + _MARK_FIELDS
    meta = _collection_meta("flows tree")
    meta["scope"] = {"dataset_id": ctx.dataset_id, "within": within, "query": query, "for_type": for_type,
                     "include_disabled": disabled != "hide", **_scope_meta(project_scope)}
    meta.update(disabled_mode=disabled, hidden_disabled=hidden)
    selection = [1, "flows tree", ctx.dataset_id, payload["corpus_digest"], within, query, for_type,
                 {"hide": False, "include": True}.get(disabled, disabled), _scope_selection(project_scope)]
    _emit_flat_page(meta, rows, selection, fields, limit, cursor, output)


@flows.command("step", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "flow_id", default=None, help="agent_flow record id; omitted — resume the saved cursor.")
@click.option("--at", default=None, help="Node id; default — the start node (or the saved node on resume).")
@click.option("--save-cursor", is_flag=True, help="Save the position to the session state (flow.active).")
def flows_step(roots: tuple[str, ...], output: str, no_input: bool, flow_id: str | None, at: str | None,
               save_cursor: bool) -> None:
    """Один шаг агентного флоу: узел, скил шага, проверка, варианты и готовый квиз на ask-user."""
    ctx = _single_context(roots, "flows")
    payload = ctx.read_index(sections=("records",))
    flows_map = _flow_records(payload)
    stack = parse_cursor(load_state(ctx.dataset_id)["vars"].get("flow.active"))
    if flow_id is None:
        if not stack:
            raise ValidationError("No saved flow cursor: pass --id agent_flow:<slug>.", "flows.no_cursor")
        flow_id, saved_at = stack[-1]
        at = at or saved_at
    record = flows_map.get(flow_id)
    if record is None:
        raise ValidationError(f"Agent flow not found: {flow_id}", "flows.not_found")
    _ensure_in_scope(_scope(ctx), record["path"])
    data = record.get("data") or {}
    if (reason := _record_disabled_reason(ctx)(record)) is not None:
        raise ValidationError(f"Agent flow is disabled ({reason}): {flow_id}", "flows.disabled")
    node_id = at or start_node(data)
    node = find_node(data, str(node_id))
    if node is None:
        raise ValidationError(f"Node not found in {flow_id}: {node_id}", "flows.node_not_found")
    datas = {key: value.get("data") or {} for key, value in flows_map.items()}
    frames = next_stack(stack, flow_id, str(node_id), datas)
    step = build_step(record, node, datas)
    step["return_to"] = None
    saved = frames
    if step["terminal"] and len(frames) > 1:
        parent_id, parent_at = frames[-2]
        parent_node = find_node(datas.get(parent_id) or {}, parent_at) or {}
        step["return_to"] = {"id": parent_id, "at": parent_at,
                             "options": step_options(datas.get(parent_id) or {}, parent_node)}
        saved = frames[:-1]
    step["stack"] = [format_cursor([frame]) for frame in frames]
    step["cursor"] = None
    if save_cursor:
        step["cursor"] = format_cursor(saved)
        set_var(ctx.dataset_id, "flow.active", step["cursor"])
    base = _root_argv(roots) + ["flows", "step"]
    keep = ["--save-cursor"] if save_cursor else []
    actions: list[dict[str, Any]] = []
    if step["subflow"] and step["subflow"]["start"]:
        actions.append({"argv": base + ["--id", step["subflow"]["id"], "--at", step["subflow"]["start"]] + keep,
                        "purpose": "Войти во вложенный флоу"})
    for row in (step["return_to"] or {}).get("options", []) if step["return_to"] else step["options"]:
        target_flow = step["return_to"]["id"] if step["return_to"] else flow_id
        if row["recommended"]:
            actions.append({"argv": base + ["--id", target_flow, "--at", str(row["to"])] + keep,
                            "purpose": "Рекомендуемый следующий шаг"})
    if step["node"]["skill"]:
        actions.append({"argv": _root_argv(roots) + ["skills", "read", "--path", step["node"]["skill"]],
                        "purpose": "Скил этого шага"})
    _emit_command_result(ctx, step, output, next_actions=actions)


@flows.command("clone", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--from", "source_id", required=True, help="flow:<slug> or agent_flow:<slug> to copy.")
@click.option("--to", "target_id", required=True, help="New agent_flow:<slug>.")
@click.option("--path", "target_path", default=None, help="Explicit .json path relative to DATA_ROOT (any folder).")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="Canonical CAS precondition hash.")
def flows_clone(roots: tuple[str, ...], output: str, no_input: bool, source_id: str, target_id: str,
                target_path: str | None, preview: bool, apply_: bool, if_hash: str | None) -> None:
    """Агентный флоу из бизнес-флоу (или копия агентного): граф, состояния, исходы; превью по умолчанию."""
    _check_action_flags(preview, apply_)
    if apply_ and not if_hash:
        raise TodocError("Apply requires --if-hash from preview.", EXIT_USAGE, "usage.error")
    if not FLOW_REF_RE.fullmatch(target_id):
        raise TodocError(f"--to must be agent_flow:<slug>: {target_id}", EXIT_USAGE, "usage.error")
    if target_path is not None and not target_path.endswith(".json"):
        raise TodocError(f"--path must name a .json file: {target_path}", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "flows")
    payload = ctx.read_index(sections=("records",))
    source = next((r for r in payload["records"] if r["record_id"] == source_id
                   and r.get("entity_type") in ("flow", AGENT_FLOW_TYPE)), None)
    if source is None:
        raise ValidationError(f"Flow not found: {source_id}", "flows.not_found")
    tree = (source.get("data") or {}).get("tree")
    if not (isinstance(tree, dict) and tree.get("nodes")):  # аудит process-skills-limits, находка 3
        raise ValidationError(f"Flow {source_id} has no decision tree (tree.nodes): there is no graph to clone. "
                              "Add tree.nodes and tree.edges to the source record first.", "flows.source_no_tree")
    project_scope = _scope(ctx)
    _ensure_in_scope(project_scope, source["path"])
    project = new_record_project(project_scope)
    target = None
    if target_path is not None:
        target = place_in_project(normalize_scope(target_path), project)
        resolve_output_within(ctx.root, target)
    plan = create_record_plan(ctx.dataset, ctx.registry_types.entity_types,
                              clone_record(source.get("data") or {}, target_id),
                              {r["record_id"] for r in payload["records"]}, {d["path"] for d in payload["documents"]},
                              _record_schema(ctx, AGENT_FLOW_TYPE), project=project, target_path=target)
    check_write_paths([plan.target_path])
    _ensure_not_ignored(ctx, plan.target_path)
    plan_hash = selection_key([ctx.dataset_id, payload["corpus_digest"], plan.to_dict()])
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The clone plan is stale.", "write.hash_mismatch")
    if not apply_:
        _emit_command_result(ctx, {"preview": True, "plan": plan.preview_dict(), "plan_hash": plan_hash}, output,
                             next_actions=[{"argv": _root_argv(roots) + [
                                 "flows", "clone", "--from", source_id, "--to", target_id,
                                 *(["--path", target_path] if target_path else []), "--apply", "--if-hash", plan_hash],
                                 "purpose": "Создать флоу"}])
        return
    new_hash = apply_write_plan(ctx.root, plan, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    ctx.ensure_index()
    record_id = json.loads(plan.new_content)["record_id"]
    _emit_command_result(ctx, {"created": plan.target_path, "record_id": record_id, "new_hash": new_hash,
                               "plan_hash": plan_hash}, output,
                         next_actions=[{"argv": _root_argv(roots) + ["flows", "step", "--id", record_id],
                                        "purpose": "Пройти первый шаг"}])


@cli.group("trace", cls=DiscoverableGroup)
def trace() -> None:
    """Просмотр, агрегация и очистка операционного журнала вызовов CLI."""


@trace.command("tail", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--global", "global_scope", is_flag=True, help="Read global.jsonl instead of dataset trace.")
@click.option("--level", default=None, help="Minimum severity filter (error|warning|notice|all).")
@click.option("--command", "commands", multiple=True, help="Filter by command name (repeatable or '|').")
@click.option("--session", "sessions", multiple=True, help="Filter by session_id (repeatable or '|').")
@click.option("--since", default=None, help="Lower ISO-8601 date/time bound.")
@click.option("--until", default=None, help="Upper ISO-8601 date/time bound.")
@click.option("--fields", "include", default=None)
@click.option("--exclude-fields", "exclude", default=None)
@click.option("--fields-help", is_flag=True)
@click.option("--limit", type=click.IntRange(1, 1000), default=50, show_default=True)
@click.option("--cursor", default=None)
@click.option("--view", default="flat", show_default=True)
def trace_tail(
    roots: tuple[str, ...], output: str, no_input: bool, global_scope: bool,
    level: str | None, commands: tuple[str, ...], sessions: tuple[str, ...],
    since: str | None, until: str | None, include: str | None, exclude: str | None,
    fields_help: bool, limit: int, cursor: str | None, view: str,
) -> None:
    """Bounded newest-first tail of operational CLI trace entries."""
    if fields_help:
        suppress_current_file_log()
        emit(Envelope(
            True,
            {"meta": {"command": "trace tail", "scope": None}, "executed": False,
             "result": {"fields": TRACE_ENTRY_FIELDS, "structural": ["call_id"]}},
            schema_version=2, guidance={"profile": "ru", "mode": "compact", "items": []},
        ), output)
        return
    _, scope, log_path = _resolve_trace_target(roots, global_scope)
    wanted_cmds = sorted(split_values(commands))
    wanted_sessions = sorted(split_values(sessions))
    rows, corrupted = read_trace_entries(
        log_path,
        level=level,
        commands=wanted_cmds,
        sessions=wanted_sessions,
        since=since,
        until=until,
    )
    fields = selected_fields(TRACE_ENTRY_FIELDS, include, exclude, structural=("call_id",))
    meta = _collection_meta("trace tail")
    meta["requested_view"] = view
    meta["scope"] = {**scope, "log_file": str(log_path)}
    meta["corrupted_lines"] = corrupted
    suppress_current_file_log()
    _emit_flat_page(
        meta, rows,
        [1, "trace tail", scope["dataset_id"], str(log_path), level, wanted_cmds, wanted_sessions,
         since, until, [row.get("call_id") for row in rows]],
        fields, limit, cursor, output,
    )


@trace.command("stats", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--global", "global_scope", is_flag=True, help="Aggregate global.jsonl instead of dataset trace.")
@click.option("--level", default=None, help="Minimum severity filter (error|warning|notice|all).")
@click.option("--command", "commands", multiple=True, help="Filter by command name (repeatable or '|').")
@click.option("--session", "sessions", multiple=True, help="Filter by session_id (repeatable or '|').")
@click.option("--since", default=None, help="Lower ISO-8601 date/time bound.")
@click.option("--until", default=None, help="Upper ISO-8601 date/time bound.")
@click.option("--top", "top_n", type=click.IntRange(1, 100), default=10, show_default=True)
def trace_stats(
    roots: tuple[str, ...], output: str, no_input: bool, global_scope: bool,
    level: str | None, commands: tuple[str, ...], sessions: tuple[str, ...],
    since: str | None, until: str | None, top_n: int,
) -> None:
    """Aggregate operational trace statistics (errors, truncation, duration, sessions)."""
    _, scope, log_path = _resolve_trace_target(roots, global_scope)
    rows, corrupted = read_trace_entries(
        log_path,
        level=level,
        commands=sorted(split_values(commands)),
        sessions=sorted(split_values(sessions)),
        since=since,
        until=until,
    )
    summary = summarize_trace(rows, top_n=top_n, corrupted_lines=corrupted)
    summary["log_file"] = str(log_path)
    suppress_current_file_log()
    emit(Envelope.result({"command": "trace stats", "scope": scope}, summary), output)


@trace.command("clear", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--global", "global_scope", is_flag=True, help="Clear global.jsonl instead of dataset trace.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-plan-hash", default=None)
def trace_clear(
    roots: tuple[str, ...], output: str, no_input: bool, global_scope: bool,
    preview: bool, apply_: bool, if_plan_hash: str | None,
) -> None:
    """Review-first removal of operational log and rotated backups."""
    _check_action_flags(preview, apply_)
    _, scope, log_path = _resolve_trace_target(roots, global_scope)
    plan = plan_trace_clear(log_path)
    plan_hash = selection_key(["trace.clear", scope["dataset_id"], str(log_path), plan["files"], plan["bytes_total"]])
    if if_plan_hash is not None and if_plan_hash != plan_hash:
        raise ConflictError("The trace clear plan is stale.", "write.hash_mismatch")
    result = apply_trace_clear(log_path) if apply_ else {**plan, "files_removed": 0}
    result["plan_hash"] = plan_hash
    result["applied"] = apply_
    suppress_current_file_log()
    emit(Envelope.result({"command": "trace clear", "scope": scope}, result), output)


def _move_failure(exc: TodocError, command: str, output: str, roots: tuple[str, ...]) -> None:
    result = getattr(exc, 'result', {'applied': False, 'committed': False})
    response = Envelope.result({'command': command, 'scope': None}, result,
                               diagnostics=[{'code': exc.code, 'severity': 'error', 'message': exc.message,
                                             'path': '', 'location': {}, 'evidence': '', 'suggested_fixes': []}])
    if result.get('committed'):
        response.next_actions = [{'argv': _root_argv(roots) + ['index', 'rebuild', '--apply'],
                                  'purpose': 'Пересобрать индекс; данные уже сохранены'}]
    emit(response, output)
    raise click.exceptions.Exit(exc.exit_code)


@docs.command('move', cls=UnifiedCommand)
@scope_options
@click.option('--root', 'roots', multiple=True)
@click.option('--output', type=click.Choice(['json', 'table', 'markdown']), default='json')
@click.option('--no-input', is_flag=True)
@click.option('--from', 'source')
@click.option('--id', 'doc_id')
@click.option('--to', 'target', required=True)
@click.option('--preview', is_flag=True)
@click.option('--apply', 'apply_', is_flag=True)
@click.option('--if-hash', 'if_hash', default=None, help='Canonic CAS precondition hash (plan).')
@click.option('--if-plan-hash', 'if_plan_hash', deprecated=True, help='Deprecated: use --if-hash.')
@click.option('--keep-id', is_flag=True)
@click.option('--pin-type', is_flag=True)
@click.option('--verbose', is_flag=True)
def docs_move(roots, output, no_input, source, doc_id, target, preview, apply_,
              if_hash, if_plan_hash, keep_id, pin_type, verbose):
    """Preview or apply a single Markdown move with automatic link rewrites."""
    from todoc.application.move import plan_move, apply_move, digest
    try:
        _check_action_flags(preview, apply_)
        if_hash = _cas_precondition(if_hash, if_plan_hash)
        if apply_ and not if_hash:
            raise TodocError('Apply requires --if-hash from preview.', EXIT_USAGE, 'usage.error')
        ctx = _single_context(roots, 'docs')
        plan = plan_move(ctx, source=source, doc_id=doc_id, target=target, keep_id=keep_id, pin_type=pin_type)
        result = {'preview': not apply_, 'applied': False, 'plan_hash': plan.plan_hash,
                  'source': plan.source, 'target': plan.target, 'old_id': plan.old_id, 'new_id': plan.new_id,
                  'old_type': plan.old_type, 'new_type': plan.new_type, 'rewrites': plan.rewrites,
                  'files_total': len(plan.files), 'files_returned': min(20, len(plan.files)),
                  'files_truncated': len(plan.files) > 20,
                  'files': [{'path': f.path, 'before_hash': digest(f.before), 'after_hash': digest(f.after)} for f in plan.files[:20]],
                  'new_stale': list(plan.new_stale)}
        if verbose:
            import difflib
            result['diff'] = ''.join(''.join(difflib.unified_diff(
                (f.before or b'').decode('utf-8').splitlines(keepends=True),
                (f.after or b'').decode('utf-8').splitlines(keepends=True),
                fromfile=f.path, tofile=f.path)) for f in plan.files)
        if apply_:
            result.update(apply_move(ctx, plan, if_plan_hash=if_hash))
        response = Envelope.result({'command': 'docs move', 'scope': {'dataset_id': ctx.dataset_id}}, result,
                                   diagnostics=list(plan.diagnostics))
        if (placement_guidance := _placement_guidance(list(plan.diagnostics))) is not None:
            response.guidance = placement_guidance
        if apply_:
            response.next_actions = [
                {'argv': _root_argv(roots) + ['docs', 'read', '--id', plan.new_id], 'purpose': 'Прочитать перенесённый документ'},
                {'argv': _root_argv(roots) + ['revert', '--change', result['change_id']], 'purpose': 'Показать план отката'},
                {'argv': _root_argv(roots) + ['validate', '--all'], 'purpose': 'Проверить весь датасет'}]
        else:
            args = ['docs', 'move', '--from', plan.source, '--to', plan.target, '--apply', '--if-hash', plan.plan_hash]
            args += (['--keep-id'] if keep_id else []) + (['--pin-type'] if pin_type else [])
            response.next_actions = [{'argv': _root_argv(roots) + args, 'purpose': 'Применить проверенный перенос'}]
        emit(response, output)
    except TodocError as exc:
        _move_failure(exc, 'docs move', output, roots)


@cli.command('folderize', cls=UnifiedCommand)
@scope_options
@click.option('--root', 'roots', multiple=True)
@click.option('--output', type=click.Choice(['json', 'table', 'markdown']), default='json')
@click.option('--no-input', is_flag=True)
@click.option('--path', 'source', help='Документ или JSON-запись, путь от DATA_ROOT.')
@click.option('--id', 'entity_id', help='doc_id документа или record_id записи.')
@click.option('--title', default=None, help='Заголовок папки (иначе из title/name/H1/имени файла).')
@click.option('--description', default=None, help='Описание папки (иначе из «Сути» или первого абзаца).')
@click.option('--aliases', default=None, help='Алиасы папки через «|».')
@click.option('--order', type=int, default=None, help='Порядок папки среди соседей.')
@click.option('--keep-id', is_flag=True, help='Сохранить прежний doc_id в front matter (только Markdown).')
@click.option('--preview', is_flag=True)
@click.option('--apply', 'apply_', is_flag=True)
@click.option('--if-hash', 'if_hash', default=None, help='plan_hash из предпросмотра.')
@click.option('--verbose', is_flag=True, help='Показать unified diff всех файлов.')
def folderize_cmd(roots, output, no_input, source, entity_id, title, description, aliases, order, keep_id,
                  preview, apply_, if_hash, verbose):
    """Превратить документ или запись в одноимённую папку с .config.json (preview → --apply)."""
    from todoc.application.folderize import apply_folderize, plan_folderize, plan_summary
    try:
        _check_action_flags(preview, apply_)
        if apply_ and not if_hash:
            raise TodocError('Apply requires --if-hash from preview.', EXIT_USAGE, 'usage.error')
        ctx = _single_context(roots, 'docs')
        plan = plan_folderize(ctx, path=source, entity_id=entity_id, title=title, description=description,
                              aliases=aliases, order=order, keep_id=keep_id)
        result = {'preview': not apply_, 'applied': False, **plan_summary(plan)}
        if verbose:
            import difflib
            result['diff'] = ''.join(''.join(difflib.unified_diff(
                (f.before or b'').decode('utf-8').splitlines(keepends=True),
                (f.after or b'').decode('utf-8').splitlines(keepends=True),
                fromfile=f.path, tofile=f.path)) for f in plan.move.files)
        if apply_:
            applied = apply_folderize(ctx, plan, if_plan_hash=if_hash)
            applied.pop('index', None)
            result.update(applied)
        response = Envelope.result({'command': 'folderize', 'scope': {'dataset_id': ctx.dataset_id}}, result,
                                   diagnostics=list(plan.move.diagnostics))
        if apply_:
            response.next_actions = [
                {'argv': _root_argv(roots) + ['docs', 'tree', '--within', plan.folder],
                 'purpose': 'Посмотреть новую папку'},
                {'argv': _root_argv(roots) + ['docs', 'read', '--id', plan.move.new_id],
                 'purpose': 'Прочитать перенесённую сущность'},
                {'argv': _root_argv(roots) + ['revert', '--change', result['change_id']],
                 'purpose': 'Показать план отката'}]
        else:
            args = ['folderize', '--path', plan.move.source]
            for flag, value in (('--title', title), ('--description', description), ('--aliases', aliases),
                                ('--order', order)):
                if value is not None:
                    args += [flag, str(value)]
            args += (['--keep-id'] if keep_id else []) + ['--apply', '--if-hash', plan.plan_hash]
            response.next_actions = [{'argv': _root_argv(roots) + args, 'purpose': 'Применить проверенный folderize'}]
        emit(response, output)
    except TodocError as exc:
        _move_failure(exc, 'folderize', output, roots)


@cli.command('tree', cls=UnifiedCommand)
@scope_options
@disabled_options
@click.option('--root', 'roots', multiple=True)
@click.option('--output', type=click.Choice(['json', 'table', 'markdown']), default='json')
@click.option('--no-input', is_flag=True)
@click.option('--within', default=None, help='Поддерево (папки через |); по умолчанию весь DATA_ROOT.')
@click.option('--lineage-for', 'lineage_for', default=None,
              help='Цепочка подходящих предков папки от корня до неё (вместо --within).')
@click.option('--dir-type', 'dir_types_opt', multiple=True,
              help='Эффективный тип папки-узла; остальные папки схлопываются (skipped_dirs). Через |.')
@click.option('--doc-type', 'doc_types_opt', multiple=True, help='Тип документа; через |.')
@click.option('--entity-type', 'entity_types_opt', multiple=True,
              help='Тип JSON-записи; вместе с --doc-type — объединение. Через |.')
@click.option('--format', 'formats_opt', multiple=True, help='Формат файла: markdown|json|csv.')
@click.option('--tag-in', multiple=True, help='Хотя бы один тег из списка через |.')
@click.option('--tag-all', multiple=True, help='Все теги из списка через |.')
@click.option('--keep-empty', is_flag=True, help='Показывать подходящие папки без элементов.')
@click.option('--max-depth', type=click.IntRange(min=0), default=None,
              help='Глубина по сжатому дереву (корень — 0).')
@click.option('--limit', type=click.IntRange(1, 1000), default=200, help='Максимум строк: папки + элементы.')
@click.option('--scope', 'archive_scope', type=click.Choice(list(SCOPES)), default=None,
              help='Архив: active (по умолчанию), archive, all.')
def tree_cmd(roots, output, no_input, within, lineage_for, dir_types_opt, doc_types_opt, entity_types_opt,
             formats_opt, tag_in, tag_all, keep_empty, max_depth, limit, archive_scope):
    """Дерево по типам: только папки и файлы нужных типов, промежуточные папки схлопнуты."""
    from todoc.application.tree_projection import (apply_limit, count, cut_depth, lineage_paths,
                                                   project_lineage, project_subtree, render_outline)
    disabled = _disabled_mode()
    meta: dict[str, Any] = {'command': 'tree', 'scope': None, 'complete': False, 'truncated': False}
    try:
        if within is not None and lineage_for is not None:
            raise TodocError('Use either --within or --lineage-for.', EXIT_USAGE, 'usage.error')
        if lineage_for is not None and max_depth is not None:
            raise TodocError('--max-depth applies to --within trees, not to --lineage-for.', EXIT_USAGE,
                             'usage.error')
        mode = 'subtree' if lineage_for is None else 'lineage'
        requested = normalize_scopes(lineage_for or within or '.')
        if mode == 'lineage' and len(requested) != 1:
            raise TodocError('--lineage-for takes exactly one folder.', EXIT_USAGE, 'usage.error')
        ctx = _single_context(roots, 'docs')
        project_scope = _scope(ctx)
        key = 'within' if mode == 'subtree' else 'lineage_for'
        meta['scope'] = {'dataset_id': ctx.dataset_id, key: requested[0] if len(requested) == 1 else list(requested),
                         **_scope_meta(project_scope)}
        paths = _scoped_within(ctx, project_scope, requested, existing_only=True)
        if paths != requested:
            meta['scope']['within_resolved'] = list(paths)
        if mode == 'lineage' and len(paths) != 1:
            raise TodocError('--lineage-for needs one folder: pass projects/<slug>/<path>.', EXIT_USAGE,
                             'usage.error')
        payload = ctx.read_index(sections=('folders', 'documents', 'records'))
        all_folders = [f for f in payload['folders']
                       if f['path'] in ('.', PROJECTS_DIR) or _in_scope(project_scope, f['path'])]
        folder_types = {f['path']: f['dir_type'] for f in all_folders}
        missing = [path for path in paths if path not in folder_types]
        if missing:
            raise TodocError(f"Folder not found: {', '.join(missing)}", EXIT_USAGE, 'usage.path_not_found')
        dir_types = parse_pipe_filter(dir_types_opt, allowed=_known_dir_types(ctx, payload),
                                      unknown_code='usage.unknown_value')
        doc_types = parse_pipe_filter(
            doc_types_opt, allowed=set(ctx.registry_types.doc_types) | {d['doc_type'] for d in payload['documents']},
            unknown_code='usage.unknown_value')
        entity_types = parse_pipe_filter(
            entity_types_opt,
            allowed=set(ctx.registry_types.entity_types) | {r['entity_type'] for r in payload['records']},
            unknown_code='usage.unknown_value')
        formats = parse_pipe_filter(formats_opt, allowed={'markdown', 'json', 'csv'},
                                    unknown_code='usage.unknown_value')
        tag_any = split_values(part.casefold() for part in tag_in)
        tag_every = split_values(part.casefold() for part in tag_all)
        eff_scope = resolve_archive_scope(archive_scope, explicit_scope=archive_scope is not None,
                                          dir_types=dir_types, within_paths=paths, folder_types=folder_types)
        configs, cfg_diags = load_folder_configs(ctx.root)
        chain = set(lineage_paths(paths[0])) if mode == 'lineage' else set()
        folders = []
        for raw in all_folders:
            path = raw['path']
            if not (path in chain if mode == 'lineage' else within_any(path, paths)):
                continue
            archived = is_archived_path(path, folder_types)
            if not matches_scope(archived, eff_scope):
                continue
            dtype = raw['dir_type'] if raw['dir_type'] != 'unknown' else effective_dir_type(path, folder_types)
            config = configs.get(path)
            folders.append({'path': path, 'dir_type': dtype, 'matches': matches_dir_types(dtype, archived, dir_types),
                            'title': config.title if config else None,
                            'description': config.description if config else None,
                            'order': config.order if config else None})
        records = {r['path']: r for r in payload['records']}
        items = []
        for doc in payload['documents']:
            record = records.get(doc['path'])
            entity_type = record['entity_type'] if record else None
            if not (_in_scope(project_scope, doc['path'])
                    and matches_scope(bool(doc.get('archived', False)), eff_scope)
                    and (not (doc_types or entity_types) or doc['doc_type'] in doc_types or entity_type in entity_types)
                    and (not formats or doc['format'] in formats)
                    and tag_matches(doc.get('tags') or [], tag_any, tag_every)):
                continue
            item = {'kind': 'record' if record else 'document',
                    'id': record['record_id'] if record else doc['document_id'], 'document_id': doc['document_id'],
                    'path': doc['path'], 'doc_type': doc['doc_type'], 'format': doc['format'], 'title': doc.get('title')}
            if record:
                item['entity_type'] = entity_type
            items.append(item)
        reason_of = _disabled_reason(ctx)
        items, hidden = select(items, disabled, lambda item: reason_of(item['path']))
        if disabled == 'hide':
            hidden += sum(1 for folder in folders if reason_of(folder['path']))
            folders = [folder for folder in folders if not reason_of(folder['path'])]
        else:
            folders, _ = select(folders, 'include', lambda folder: reason_of(folder['path']))
        nodes = (project_subtree(folders, items, paths, keep_empty=keep_empty) if mode == 'subtree'
                 else project_lineage(folders, items, paths[0], keep_empty=keep_empty))
        total_folders, total_items = count(nodes)
        if max_depth is not None:
            cut_depth(nodes, max_depth)
        truncated = apply_limit(nodes, limit)
        returned_folders, returned_items = count(nodes)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    result: dict[str, Any] = {
        'mode': mode,
        'filters': {'dir_type': list(dir_types), 'doc_type': list(doc_types), 'entity_type': list(entity_types),
                    'format': list(formats), 'tag_in': list(tag_any), 'tag_all': list(tag_every)},
        'nodes': nodes, 'total_folders': total_folders, 'total_items': total_items,
        'returned_folders': returned_folders, 'returned_items': returned_items,
    }
    if output != 'json':
        result['tree_outline'] = render_outline(nodes, mode=mode)
    meta.update(complete=True, truncated=truncated, max_depth=max_depth, limit=limit,
                disabled_mode=disabled, hidden_disabled=hidden)
    response = Envelope.result(meta, result, diagnostics=cfg_diags)
    if truncated:
        response.next_actions = [{'argv': _root_argv(roots) + ['tree', '--help'],
                                  'purpose': 'Ответ обрезан --limit: сузьте --within, фильтры или --max-depth'}]
    emit(response, output)
    if not response.ok:
        raise click.exceptions.Exit(EXIT_INCOMPLETE)


def _revert_move(ctx, change, apply_, if_plan_hash, roots, output):
    from todoc.application.history import plan_revert_event, revert_event
    try:
        if apply_:
            result = revert_event(ctx, change, if_plan_hash=if_plan_hash)
        else:
            result = plan_revert_event(ctx, change)
            result.pop('_files')
        response = Envelope.result({'command': 'revert', 'scope': {'dataset_id': ctx.dataset_id}}, result)
        if not apply_:
            response.next_actions = [{'argv': _root_argv(roots) + ['revert', '--change', change, '--apply',
                                      '--if-hash', result['plan_hash']], 'purpose': 'Применить безопасный откат'}]
        emit(response, output)
    except TodocError as exc:
        _move_failure(exc, 'revert', output, roots)


def _emit_unified_error(ctx: click.Context, code: str, message: str, exit_code: int, *,
                        extra_next_actions: list[dict[str, Any]] | None = None) -> None:
    name = command_name(ctx) or "todoc"
    default = {"docs tree": "tree", "skills tree": "tree", "relations tree": "tree", "relations graph": "graph"}
    meta = _collection_meta(name, default.get(name, "flat"))
    _emit_collection_error(meta, code, message, resolved_output(ctx), next_actions=extra_next_actions)
    sys.exit(exit_code)


def _click_error_output(ctx: click.Context | None) -> str:
    return resolved_output(ctx) if ctx is not None else "json"


@cli.group()
@click.pass_context
def plan(ctx: click.Context) -> None:
    """Plan-first mutations from a saved batch plan (design-q-review-first-cost, Stage 17)."""


@plan.command("apply", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--plan-file", required=True,
              help="Saved preview of a write command (--save-plan) or a todoc.sdk BatchPlan (BatchPlan.to_dict()).")
@click.option("--expected-digest", default=None, help="CAS digest the plan must match.")
@click.option("--idempotency-key", default=None, help="Replay guard: same key re-applies idempotently.")
def plan_apply(roots: tuple[str, ...], output: str, no_input: bool, plan_file: str,
               expected_digest: str | None, idempotency_key: str | None) -> None:
    """Apply a saved plan: a preview saved with --save-plan, or an SDK batch plan.

    A saved preview (design-q-review-first-cost, option b) replays its command line with
    ``--apply --if-hash <hash>``: exactly the previewed change, or ``write.hash_mismatch``
    (exit 5) when the data changed since the preview.
    """
    import json

    from todoc.output.saved_plan import SAVED_PLAN_KIND
    from todoc.sdk import BatchPlan, PlanOperation, TodocSDKError, open_session
    try:
        raw = Path(plan_file).read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise ValidationError(f"Cannot read plan file {plan_file}: {exc}", "plan.unreadable") from exc
    if isinstance(data, dict) and data.get("kind") == SAVED_PLAN_KIND:
        if expected_digest is not None or idempotency_key is not None:
            raise TodocError("--expected-digest/--idempotency-key belong to SDK batch plans; a saved preview "
                             "carries its own hash.", EXIT_USAGE, "usage.error")
        _replay_saved_plan(roots, data)
        return
    if not isinstance(data, dict) or not isinstance(data.get("operations"), list):
        raise ValidationError("Plan file must be a BatchPlan dict with an 'operations' list.",
                              "plan.invalid_shape")
    operations = [
        PlanOperation(op=str(op.get("op", "")), target=str(op.get("target", "")), payload=op.get("payload") or {})
        for op in data["operations"]
    ]
    batch_plan = BatchPlan(operations)
    ctx_sd = _single_context(roots, "plan")
    session = open_session(ctx_sd.root, mode="readwrite")
    try:
        result = session.apply_plan(batch_plan, expected_digest=expected_digest,
                                    idempotency_key=idempotency_key)
    except TodocSDKError as exc:
        raise TodocError(str(exc), exc.exit_code, exc.code) from exc
    _emit_command_result(ctx_sd, {"plan_digest": result.plan_digest, "applied": result.applied,
                                  "skipped": result.skipped,
                                  "generation_id": result.generation_id,
                                  "corpus_digest": result.corpus_digest}, output)


def _replay_saved_plan(roots: tuple[str, ...], data: dict[str, Any]) -> None:
    """Run the saved command line with ``--apply --if-hash``; its own answer is the output."""
    from todoc.output.saved_plan import replay_argv
    try:
        argv, cwd = replay_argv(data)
    except ValueError as exc:
        raise ValidationError(str(exc), "plan.invalid_shape") from exc
    if roots:
        ctx = _single_context(roots, "plan")
        if ctx.dataset_id != data.get("dataset_id"):
            raise ValidationError(f"The saved plan belongs to dataset {data.get('dataset_id')!r}, "
                                  f"not {ctx.dataset_id!r}.", "plan.dataset_mismatch")
    if not Path(cwd).is_dir():
        raise ValidationError(f"Working directory of the saved plan is gone: {cwd}", "plan.invalid_shape")
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        # The replayed command arms its own project write window; plan apply's must not leak in.
        with armed_write_scope(lambda: None):
            cli.main(args=argv, prog_name="todoc", standalone_mode=False)
    except TodocError as exc:
        if exc.exit_code != EXIT_CONFLICT:
            raise
        raise TodocError(f"The saved preview is stale ({exc.message}): the data changed after it. "
                         "Preview again with --save-plan, then apply the new file.",
                         EXIT_CONFLICT, exc.code) from exc
    finally:
        os.chdir(previous)


@plan.command("portfolio", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--doc-type", "types", multiple=True,
              help="Document types, separated by | (default: plan|idea|after_plan).")
@click.option("--phase", "phases", multiple=True,
              help="Keep items in these phases (open|deferred|done|dropped|unknown); coverage is not filtered.")
@click.option("--fields", "include")
@click.option("--exclude-fields", "exclude")
@click.option("--limit", type=click.IntRange(1, 1000), default=200, show_default=True)
@click.option("--cursor")
def plan_portfolio(roots: tuple[str, ...], output: str, no_input: bool, types: tuple[str, ...],
                   phases: tuple[str, ...], include: str | None, exclude: str | None,
                   limit: int, cursor: str | None) -> None:
    """Read-only overview of plans and ideas: comparable phases and plan/idea coverage (bug-no-plans-ideas-implementation-overview)."""
    meta = _collection_meta("plan portfolio")
    try:
        doc_types = split_values(types) or PORTFOLIO_TYPES
        wanted_phases = split_values(phases)
        if unknown := sorted(set(wanted_phases) - set(ALL_PHASES)):
            raise TodocError(f"Unknown phases: {', '.join(unknown)} (allowed: {'|'.join(ALL_PHASES)}).",
                             EXIT_USAGE, "usage.unknown_value")
        fields = selected_fields(PORTFOLIO_FIELDS, include, exclude, structural=("id",))
        if include is None:
            # Titles double the answer; the default stays one cheap call (≤ 16 KB on the demo).
            fields = tuple(field for field in fields if field != "title")
        ctx = _single_context(roots, "plan")
        meta["scope"] = {"dataset_id": ctx.dataset_id}
        payload = ctx.read_index()
        known_types = set(ctx.registry_types.doc_types) | {doc["doc_type"] for doc in payload["documents"]}
        if unknown := sorted(set(doc_types) - known_types):
            raise TodocError(f"Unknown document types: {', '.join(unknown)}. See types list.",
                             EXIT_USAGE, "docs.unknown_type")
        result = build_portfolio(payload["documents"], ctx.registry_types.doc_types, types=doc_types)
        waves = wave_report(payload["documents"], ctx.registry_types.doc_types,
                            _read_texts(ctx.root, wave_candidates(payload["documents"],
                                                                  ctx.registry_types.doc_types,
                                                                  phases=("open", "done"))))
        items = [item for item in result["items"] if not wanted_phases or item["phase"] in wanted_phases]
        selection = [1, "plan portfolio", payload["dataset_id"], payload["corpus_digest"],
                     doc_types, sorted(set(wanted_phases))]
        rows, next_cursor = page(items, selection, limit, cursor)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(items), returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    envelope = Envelope.result(meta, {
        "types": result["types"], "counts": result["counts"],
        "items": [project_fields(item, fields) for item in rows], "coverage": result["coverage"],
        "file_collisions": waves["file_collisions"], "done_collisions": waves["done_collisions"],
        "wave_cards_lint": waves["wave_cards_lint"], "ready_waves": waves["ready_waves"],
    }, diagnostics=[*result["warnings"], *waves["warnings"]])
    if wave_cards_failing(waves["wave_cards_lint"]):
        # Поведенческая эскалация (план bmad §4.2): карточка волны не прошла — работать по образцу.
        envelope.next_actions.append({
            "argv": ["todoc", "skills", "read", "--root", str(ctx.root), "--path", "process/bmad/bmad-wave-plan",
                     "--mode", "guided"],
            "purpose": "Карточка волны неполна или с техжаргоном: перечитать скил плана волны с образцом",
        })
    if not coverage_is_empty(result["coverage"]):
        envelope.next_actions.append({
            "argv": ["todoc", "skills", "read", "--root", str(ctx.root), "--path", "process/todoc-transitions"],
            "purpose": "Сверить статусы планов и идей по скилу переходов",
        })
    emit(envelope, output)



@plan.command("audit", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "plan_id", required=True, help="Plan or roadmap document id or path.")
@click.option("--depth", type=click.IntRange(0, 10), default=2, show_default=True)
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default="all", show_default=True,
              help="Archive: active, archive, all. The audit sees shipped plans by default.")
@click.option("--limit", type=click.IntRange(1, 500), default=100, show_default=True)
@click.option("--cursor")
def plan_audit(roots: tuple[str, ...], output: str, no_input: bool, plan_id: str, depth: int,
               archive_scope: str, limit: int, cursor: str | None) -> None:
    """Read-only audit of a plan: related plans and ideas, sections, collisions, stale anchors."""
    del no_input, archive_scope
    from todoc.application.plan_audit import build_plan_audit
    from todoc.application.staleness import check_all

    meta = _collection_meta("plan audit")
    try:
        ctx = _single_context(roots, "plan")
        meta["scope"] = {"dataset_id": ctx.dataset_id}
        payload = ctx.read_index(sections=("folders", "relations", "mentions", "records"))
        document = next((doc for doc in payload["documents"]
                         if doc["document_id"] == plan_id or doc["path"] == plan_id), None)
        if document is None:
            raise TodocError(f"Unknown plan: {plan_id}", EXIT_USAGE, "plan.audit_unknown")
        if document["doc_type"] not in ("plan", "roadmap"):
            raise TodocError(f"Not a plan document: {plan_id}", EXIT_USAGE, "plan.audit_not_plan")
        candidates = [doc for doc in payload["documents"] if doc.get("format") == "markdown"
                      and doc.get("doc_type") in ("plan", "roadmap", "idea", "after_plan")]
        texts = _read_texts(ctx.root, candidates)
        stale = [diag.to_dict() for diag in check_all(ctx.dataset_id, ctx.root, payload)]
        result = build_plan_audit(payload["documents"], payload["records"], payload["relations"],
                                  payload.get("mentions") or [], ctx.registry_types.doc_types,
                                  texts, plan_id=plan_id, depth=depth, stale=stale)
        selection = [2, "plan audit", ctx.dataset_id, payload["corpus_digest"], result["plan"]["id"], depth]
        related_total = len(result["related"]["items"])
        rows, next_cursor = page(result["related"]["items"], selection, limit, cursor)
        result["related"]["items"] = rows
        diagnostics = [*result["stale"],
                       *({"code": "plan.audit_unresolved", "severity": "warning",
                          "path": result["plan"]["path"],
                          "message": f"{item['field']}: {item['value']}",
                          "evidence": item["value"]} for item in result["unresolved"]),
                       *({"code": item["code"], "severity": "warning",
                          "path": result["plan"]["path"],
                          "message": f"{item['id']} is {item['status']}",
                          "evidence": item["id"]} for item in result["business"]["warnings"])]
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=related_total, returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    envelope = Envelope.result(meta, result, diagnostics=diagnostics)
    if result["unresolved"]:
        envelope.next_actions.append({"argv": _root_argv(roots) + [
            "relations", "search", "--from", result["plan"]["id"], "--scope", "all"],
            "purpose": "Разобрать битые и неоднозначные ссылки окрестности плана"})
    if result["collisions"]["done"]:
        envelope.next_actions.append({"argv": _root_argv(roots) + [
            "plan", "portfolio", "--doc-type", "plan", "--phase", "done"],
            "purpose": "Сверить файловую карту с реализованными планами"})
    if stale:
        envelope.next_actions.append({"argv": _root_argv(roots) + [
            "stale", "--path", result["plan"]["path"]],
            "purpose": "Перепривязать дрейфующие якоря derived_from"})
    emit(envelope, output)

@plan.command("report", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--doc-type", "types", multiple=True,
              help="Document types, separated by | (default: plan|idea|after_plan).")
@click.option("--phase", "phases", multiple=True,
              help="Phases to report (open|deferred|done|dropped|unknown); default: open|deferred|unknown.")
@click.option("--limit", type=click.IntRange(1, 1000), default=200, show_default=True)
@click.option("--cursor")
def plan_report(roots: tuple[str, ...], output: str, no_input: bool, types: tuple[str, ...],
                phases: tuple[str, ...], limit: int, cursor: str | None) -> None:
    """Read-only plan report: checkbox progress, next step, grouped by project."""
    del no_input
    meta = _collection_meta("plan report")
    try:
        doc_types = split_values(types) or PORTFOLIO_TYPES
        wanted_phases = split_values(phases) or REPORT_PHASES
        if unknown := sorted(set(wanted_phases) - set(ALL_PHASES)):
            raise TodocError(f"Unknown phases: {', '.join(unknown)} (allowed: {'|'.join(ALL_PHASES)}).",
                             EXIT_USAGE, "usage.unknown_value")
        ctx = _single_context(roots, "plan")
        scope = _scope(ctx)
        meta["scope"] = {"dataset_id": ctx.dataset_id, **_scope_meta(scope)}
        payload = ctx.read_index()
        known_types = set(ctx.registry_types.doc_types) | {doc["doc_type"] for doc in payload["documents"]}
        if unknown := sorted(set(doc_types) - known_types):
            raise TodocError(f"Unknown document types: {', '.join(unknown)}. See types list.",
                             EXIT_USAGE, "docs.unknown_type")
        allowed = None if scope.layout != "projects" or scope.all_projects else set(scope.active_projects)
        candidates = plan_report_candidates(payload["documents"], ctx.registry_types.doc_types,
                                            types=doc_types, phases=wanted_phases, projects=allowed)
        result = build_plan_report(payload["documents"], ctx.registry_types.doc_types,
                                   _read_texts(ctx.root, candidates), types=doc_types,
                                   phases=wanted_phases, projects=allowed)
        selection: list[Any] = [1, "plan report", payload["dataset_id"], payload["corpus_digest"],
                                doc_types, sorted(set(wanted_phases))]
        if scope.layout == "projects":
            selection.append(_scope_selection(scope))
        rows, next_cursor = page(result["items"], selection, limit, cursor)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(result["items"]), returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    rendered: dict[str, Any] = {"types": result["types"], "phases": result["phases"],
                                "counts": result["counts"], "items": rows}
    if scope.layout == "projects":
        totals: dict[str | None, int] = {}
        for item in result["items"]:
            slug = project_of(item["path"])
            totals[slug] = totals.get(slug, 0) + 1
        rendered["groups"] = group_by_project(rows, scope, totals)
    emit(Envelope.result(meta, rendered, diagnostics=result["warnings"]), output)


@plan.command("bind", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--plan", "plan_id", required=True, help="Plan or roadmap document id.")
@click.option("--idea", "idea_ids", required=True, multiple=True, help="Idea document id (repeatable).")
@click.option("--section", default=None, help="Anchor this idea section instead of the whole file.")
@click.option("--set-status", "set_status", default=None, help="Also set this status on every idea.")
@click.option("--preview", is_flag=True)
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", "if_hash", default=None, help="plan_hash from the preview (required with --apply).")
def plan_bind(roots: tuple[str, ...], output: str, no_input: bool, plan_id: str, idea_ids: tuple[str, ...],
              section: str | None, set_status: str | None, preview: bool, apply_: bool, if_hash: str | None) -> None:
    """Bind ideas to a plan: covers, derived_from anchors and optional idea status (preview by default)."""
    del no_input
    _check_action_flags(preview, apply_)
    if len(set(idea_ids)) != len(idea_ids):
        raise TodocError("--idea повторяется: каждая идея указывается один раз.", EXIT_USAGE, "usage.error")
    ctx = _single_context(roots, "plan")
    payload = ctx.read_index(sections=())
    plan_doc = _status_document(payload, plan_id)
    ideas = [_status_document(payload, idea_id) for idea_id in idea_ids]
    binding = plan_binding(ctx.root, plan_doc, ideas, section)
    writes: list[WritePlan] = []
    if binding["new_text"] is not None:
        writes.append(WritePlan(dataset_id=ctx.dataset_id, target_path=plan_doc["path"],
                                new_content=binding["new_text"], expected_hash=file_hash(ctx.root / plan_doc["path"]),
                                new_hash="sha256:" + hashlib.sha256(binding["new_text"].encode("utf-8")).hexdigest(),
                                basis=f"plan bind {plan_id}"))
    status_changes = []
    if set_status is not None:
        for idea in ideas:
            if _current_status(ctx, idea) != set_status:
                writes.append(_status_write(ctx, idea, set_status))
                status_changes.append(idea["document_id"])
    result: dict[str, Any] = {"plan": plan_id, "ideas": list(idea_ids), "section": section,
                              "covers_added": binding["covers_added"], "anchors_added": binding["anchors_added"],
                              "anchors_replaced": binding["anchors_replaced"], "status": set_status,
                              "status_changed": status_changes, "files": [w.target_path for w in writes]}
    if not writes:
        envelope = Envelope.result({"command": "plan bind", "scope": {"dataset_id": ctx.dataset_id}},
                                   {**result, "applied": False})
        envelope.guidance = guidance_for([], codes=("plan.bind_nothing",))
        emit(envelope, output)
        return
    plan_hash = selection_key([ctx.dataset_id, [w.to_dict() for w in writes]])
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The bind preview is stale.", "write.hash_mismatch")
    if not apply_:
        args = _root_argv(roots) + ["plan", "bind", "--root", str(ctx.root), "--plan", plan_id]
        for idea_id in idea_ids:
            args += ["--idea", idea_id]
        args += [*(["--section", section] if section else []), *(["--set-status", set_status] if set_status else []),
                 "--apply", "--if-hash", plan_hash]
        _emit_command_result(ctx, {**result, "plan_hash": plan_hash, "applied": False}, output,
                             next_actions=[{"argv": args, "purpose": "Применить привязку после проверки preview"}])
        return
    if if_hash is None:
        raise TodocError("Pass the preview plan_hash with --if-hash.", EXIT_USAGE, "usage.error")
    for write in writes:
        apply_write_plan(ctx.root, write, history=ctx.history_recorder(), parse_cache=ctx.parse_cache)
    ctx.ensure_index()
    _emit_command_result(ctx, {**result, "applied": True}, output,
                         next_actions=[{"argv": _root_argv(roots) + ["plan", "portfolio", "--root", str(ctx.root)],
                                        "purpose": "Сверить покрытие идей и карточки волн"}])


def _read_texts(root: Path, documents: list[dict[str, Any]]) -> dict[str, str]:
    """Texts of the given documents; an unreadable file is skipped (validate reports it)."""
    texts: dict[str, str] = {}
    for doc in documents:
        try:
            texts[doc["path"]] = (root / doc["path"]).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
    return texts


@cli.group()
@click.pass_context
def tags(ctx: click.Context) -> None:
    """Tag catalog and tag writes for documents, records and folders (bug-no-tag-listing-or-record-filter)."""


@tags.command("list", cls=UnifiedCommand)
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--kind", "kinds", multiple=True, help="Entity kinds, separated by | (document|record|folder).")
@click.option("--within", default=".", help="Only entities under this path.")
@click.option("--match", default=None, help="Keep tags containing this substring (case-insensitive).")
@click.option("--sort", type=click.Choice(["count", "tag"]), default="count", show_default=True)
@click.option("--limit", type=click.IntRange(1, 1000), default=200, show_default=True)
@click.option("--cursor")
def tags_list(roots: tuple[str, ...], output: str, no_input: bool, kinds: tuple[str, ...], within: str,
              match: str | None, sort: str, limit: int, cursor: str | None) -> None:
    """Tag catalog: each tag with counts of documents, records, folders and JSON mirrors (read-only)."""
    meta = _collection_meta("tags list")
    try:
        wanted = split_values(kinds) or TAG_KINDS
        if unknown := sorted(set(wanted) - set(TAG_KINDS)):
            raise TodocError(f"Unknown kinds: {', '.join(unknown)} (allowed: {'|'.join(TAG_KINDS)}).",
                             EXIT_USAGE, "usage.unknown_value")
        scope = normalize_scope(within)
        ctx = _single_context(roots, "tags")
        meta["scope"] = {"dataset_id": ctx.dataset_id, "within": scope}
        payload = ctx.read_index(sections=("records",))
        folders, _diagnostics = load_folder_configs(ctx.root)
        items = tag_catalog(payload["documents"], payload["records"], folders,
                            kinds=wanted, within=scope, match=match, sort=sort)
        selection = [1, "tags list", payload["dataset_id"], payload["corpus_digest"],
                     wanted, scope, match or "", sort]
        rows, next_cursor = page(items, selection, limit, cursor)
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(items), returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    envelope = Envelope.collection(meta, rows)
    if rows:
        envelope.next_actions = [{
            "argv": ["todoc", "docs", "list", "--root", str(ctx.root), "--tag-in", rows[0]["tag"],
                     "--fields", "id,path,tags"],
            "purpose": "Документы с самым частым тегом; поставить тег — tags set --id <цель> --tags <тег> --mode add",
        }]
    emit(envelope, output)


def _tag_schemas(ctx: DatasetContext, target: TagTarget) -> list[tuple[dict[str, Any], str]]:
    if target.kind == "record":
        descriptor = ctx.registry_types.entity_types.get(target.entry["entity_type"], {})
        schemas: list[tuple[dict[str, Any], str]] = [
            ({"required": descriptor.get("required_fields") or []}, "record descriptor")]
        schema = _record_schema(ctx, target.entry["entity_type"])
        return schemas + ([(schema, "record schema")] if schema is not None else [])
    if target.kind == "document":
        common = load_metadata_schema(ctx.root)
        schemas = [(common, SCHEMA_PATH)] if common is not None and target.entry["managed_metadata"] else []
        typed = _load_schemas(ctx.root, ctx.registry_types, ctx.dataset, "doc_type", _doc_types_of)
        return schemas + ([typed[target.entry["doc_type"]]] if target.entry["doc_type"] in typed else [])
    return []


@tags.command("set", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "target_id", required=True, help="doc:<id or path> | <record_id> | folder:<path>.")
@click.option("--tags", "tags_opt", multiple=True, help="Tags, separated by |.")
@click.option("--mode", type=click.Choice(list(TAG_MODES)), default="replace", show_default=True)
@click.option("--preview", is_flag=True, help="Show the change without writing (default).")
@click.option("--apply", "apply_", is_flag=True)
@click.option("--if-hash", default=None, help="Canonical CAS precondition hash from the preview.")
def tags_set(roots: tuple[str, ...], output: str, no_input: bool, target_id: str, tags_opt: tuple[str, ...],
             mode: str, preview: bool, apply_: bool, if_hash: str | None) -> None:
    """Set, add or remove tags of a document, record or folder (preview by default)."""
    meta: dict[str, Any] = {"command": "tags set", "scope": None}
    try:
        given = [part for value in tags_opt for part in value.split("|")]
        if preview and apply_:
            raise TodocError("Choose --preview or --apply.", EXIT_USAGE, "usage.error")
        if mode != "replace" and not any(part.strip() for part in given):
            raise TodocError(f"--mode {mode} needs --tags.", EXIT_USAGE, "usage.error")
        ctx = _single_context(roots, "tags")
        meta["scope"] = {"dataset_id": ctx.dataset_id, "root": str(ctx.root)}
        payload = ctx.read_index(sections=("records",))
        folders, _diagnostics = load_folder_configs(ctx.root)
        target = resolve_tag_target(target_id, payload["documents"], payload["records"], folders)
        proposed = plan_tags(target.tags, given, mode)
        if (problem := validate_tag_list(proposed)) is not None:
            raise ValidationError(f"{problem} Получено: {proposed}.", "tags.invalid")
        known = {row["tag"] for row in tag_catalog(payload["documents"], payload["records"], folders)}
        plan = plan_tag_write(ctx.root, ctx.dataset_id, target, proposed, _tag_schemas(ctx, target))
        if if_hash is not None and if_hash != plan.expected_hash:
            raise ConflictError("The tags preview is stale.", "write.hash_mismatch")
        if apply_ and if_hash is None:
            raise TodocError("Pass the preview hash with --if-hash.", EXIT_USAGE, "usage.error")
        changed = plan.expected_hash != plan.new_hash
        if apply_ and changed:
            apply_write_plan(ctx.root, plan, expected_hash=if_hash, history=ctx.history_recorder(),
                             parse_cache=ctx.parse_cache)
            ctx.ensure_index()
    except MirrorRecordError as exc:
        envelope = Envelope.result(meta, {}, diagnostics=[
            {"code": exc.code, "severity": "error", "message": exc.message, "path": ""}])
        envelope.next_actions = [{
            "argv": ["todoc", "tags", "set", "--root", str(ctx.root), "--id", exc.source_id,
                     *(arg for value in tags_opt for arg in ("--tags", value)), "--mode", mode],
            "purpose": "Поставить теги на исходный документ зеркала",
        }]
        emit(envelope, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    new_tags = [tag for tag in proposed if tag not in known]
    result = {"id": target_id, "kind": target.kind, "path": target.path, "mode": mode,
              "tags_before": target.tags, "tags": proposed, "new_tags": new_tags, "changed": changed,
              "preview": not apply_, "applied": apply_ and changed,
              "expected_hash": plan.expected_hash, "new_hash": plan.new_hash}
    envelope = Envelope.result(meta, result)
    if new_tags:
        envelope.guidance = guidance_for([], codes=("tags.new_tag",))
    if not apply_ and changed:
        envelope.next_actions = [{
            "argv": ["todoc", "tags", "set", "--root", str(ctx.root), "--id", target_id,
                     *(arg for value in tags_opt for arg in ("--tags", value)), "--mode", mode,
                     "--apply", "--if-hash", plan.expected_hash],
            "purpose": "Применить изменение тегов",
        }]
    emit(envelope, output)


def _configure_utf8_stdio() -> None:
    """Force UTF-8 on stdout/stderr so output never depends on the host locale.

    Non-UTF-8 environments (Windows consoles, ``PYTHONIOENCODING=cp1251``) would
    otherwise fail or mangle Cyrillic on write. Reconfiguring to UTF-8 keeps the
    machine-readable contract stable; in an already-UTF-8 environment this is a
    no-op for content.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError, AttributeError):
            # Stream not reconfigurable (e.g. replaced/redirected): leave as-is.
            continue


def main() -> None:
    _configure_utf8_stdio()
    raw_argv = sys.argv[1:]
    trace, token = begin_call(raw_argv, default_level="notice", **preparse_log_flags(raw_argv))
    exit_code = 0
    try:
        try:
            result = cli(standalone_mode=False)
            if isinstance(result, int):
                sys.exit(result)
        except TodocError as exc:
            ctx = getattr(exc, "cli_context", None)
            extra_actions = getattr(exc, "next_actions", None)
            if ctx is not None:
                _emit_unified_error(ctx, exc.code, exc.message, exc.exit_code, extra_next_actions=extra_actions)
            _emit_error(exc.code, exc.message, exc.exit_code)
        except click.ClickException as exc:
            ctx = getattr(exc, "ctx", None)
            if (isinstance(exc, click.UsageError) and ctx is not None
                    and isinstance(ctx.command, (UnifiedCommand, DiscoverableGroup))):
                _emit_unified_error(ctx, "usage.error", exc.format_message(), EXIT_USAGE)
            _emit_error("usage.error", exc.format_message(), EXIT_USAGE, _click_error_output(ctx),
                        command_name(ctx) if ctx is not None else None)
    except SystemExit as exc:
        exit_code = exc.code if isinstance(exc.code, int) else 1
        raise
    finally:
        finalize_call(trace, token, exit_code=exit_code)


if __name__ == "__main__":
    main()
