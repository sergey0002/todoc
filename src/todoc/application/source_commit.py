"""Exact source commits shared by use-cases, independent of their CLI contracts.

The caller owns its operation lock; this module acquires only the history
transaction, once. History append is the commit point. Cache/index publication
is separate, so a caller can reload configuration before publishing control
assets. This is handled-error rollback, not crash atomicity or isolation from
arbitrary external editors.
"""
from __future__ import annotations

import ntpath
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from todoc.adapters.filesystem.scanner import HARD_EXCLUDE_DIRS
from todoc.application.write_guard import guard_source_changes
from todoc.errors import AccessError, ConflictError, TodocError, ValidationError

if TYPE_CHECKING:
    from todoc.service import DatasetContext


@dataclass(frozen=True)
class SourceChange:
    path: str
    before: bytes | None
    after: bytes | None


class SourceCommitFailure(TodocError):
    """A handled failure carrying source-of-truth commit/recovery state."""

    def __init__(self, code: str, result: dict, message: str):
        super().__init__(message, 6, code)
        self.result = result


def checked_source_path(root: Path, raw: str, *,
                        control_paths: frozenset[str] = frozenset()) -> Path:
    """Lexical and component checks, including dangling parent symlinks.

    Only an exact caller-owned allowlist can exempt a top-level .todoc path.
    It never exempts other hard-excludes, lexical checks or symlink checks.
    The allowlist is an application capability, not user request input.
    """
    parts = raw.split('/')
    if (not raw or '\\' in raw or ntpath.splitdrive(raw)[0] or raw.startswith('/')
            or any(part in ('', '.', '..') for part in parts)):
        raise AccessError('Use a DATA_ROOT-relative POSIX path without dot segments.', 'source.path_invalid')
    current = root
    for index, part in enumerate(parts):
        if part in HARD_EXCLUDE_DIRS and not (
                index == 0 and part == '.todoc' and raw in control_paths):
            raise AccessError('Reserved path component.', 'source.target_reserved')
        current = current / part
        if current.is_symlink():
            raise AccessError('Symlink path component.', 'source.target_symlink')
    return current


def _current(path: Path) -> bytes | None:
    return path.read_bytes() if path.exists() else None


def commit_sources(ctx: DatasetContext, changes: tuple[SourceChange, ...], *, kind: str,
                   change_id: str, metadata: dict | None = None,
                   reverts_rev: str | None = None,
                   control_paths: frozenset[str] = frozenset(),
                   semantic_owner: str | None = None,
                   primary: tuple[str, ...] | None = None) -> dict:
    """Publish exact bytes and one event, with rollback before event publication.

    Paths are compared to their before bytes before the first source write.
    Rollback restores only files still equal to our after bytes, never a third
    party's replacement. A concurrent exclusive creation is not ours to undo.
    Source parent directories may remain after rollback, as with atomic_write.
    Snapshots may remain unreferenced after an unsuccessful event append.
    """
    from todoc.adapters.filesystem.scanner import atomic_write
    from todoc.application.history import _record_event_locked, _event_metadata

    # Invalid metadata must never fail JSON serialization after sources changed.
    metadata = _event_metadata(metadata)
    if len({change.path for change in changes}) != len(changes):
        raise ValidationError('Duplicate source path in one commit.', 'source.duplicate_path')
    for change in changes:
        checked_source_path(ctx.root, change.path, control_paths=control_paths)
    # Only an owning use-case (an application capability, never request input) may
    # change owned records; everything else is a generic writer (§4.10).
    guard_source_changes(((change.path, change.before, change.after) for change in changes),
                         route=kind, owner=semantic_owner, primary=primary)
    result = {'applied': False, 'committed': False, 'index_published': False, 'change_id': change_id}
    touched: list[SourceChange] = []
    phase = 'history'
    try:
        with ctx.history_store.transaction():
            try:
                ctx.history_store.read_events(strict=True)
                phase = 'write'
                for change in changes:
                    path = checked_source_path(ctx.root, change.path, control_paths=control_paths)
                    if _current(path) != change.before:
                        raise ConflictError('Affected path changed.', 'source.hash_mismatch')
                # Publish destinations before removing sources (also for move/revert).
                ordered = ([change for change in changes if change.after is not None]
                           + [change for change in changes if change.after is None])
                for change in ordered:
                    path = checked_source_path(ctx.root, change.path, control_paths=control_paths)
                    try:
                        if change.after is None:
                            path.unlink()
                        else:
                            atomic_write(path, change.after, exclusive=change.before is None)
                    except FileExistsError as exc:
                        raise ConflictError('Target created concurrently.', 'source.target_exists') from exc
                    except BaseException:
                        touched.append(change)
                        raise
                    touched.append(change)
                phase = 'history'
                entries = [{'path': change.path, 'before': change.before, 'after': change.after}
                           for change in changes]
                rev = _record_event_locked(ctx.root, entries, kind=kind, change_id=change_id,
                                           backend=ctx.history_recorder().backend, store=ctx.history_store,
                                           metadata=metadata, reverts_rev=reverts_rev)
            except (OSError, TodocError) as exc:
                failed = []
                for change in reversed(touched):
                    try:
                        path = checked_source_path(ctx.root, change.path, control_paths=control_paths)
                        current = _current(path)
                        if current == change.before:
                            continue
                        if current != change.after:
                            failed.append(change.path)
                            continue
                        if change.before is None:
                            path.unlink()
                        else:
                            atomic_write(path, change.before, exclusive=current is None)
                    except (OSError, TodocError):
                        failed.append(change.path)
                if failed:
                    raise SourceCommitFailure('source.rollback_failed', {
                        **result, 'applied': None, 'recovery_required': True, 'recovery_paths': failed,
                    }, str(exc)) from exc
                if isinstance(exc, (ConflictError, AccessError, ValidationError)):
                    raise
                raise SourceCommitFailure('source.history_failed' if phase == 'history' else 'source.write_failed',
                                          result, str(exc)) from exc
            result.update(applied=True, committed=True, rev=rev)
    except (OSError, TodocError) as exc:
        # A lock-release failure after append is still a committed operation.
        if result['committed']:
            raise SourceCommitFailure('source.history_failed', result, str(exc)) from exc
        if isinstance(exc, OSError):
            raise SourceCommitFailure('source.history_failed', result, str(exc)) from exc
        raise
    return result


def publish_sources(ctx: DatasetContext, changes: tuple[SourceChange, ...]) -> dict:
    """Publish derivatives of an already committed operation; never roll it back."""
    try:
        for change in changes:
            ctx.parse_cache.invalidate(change.path)
        index = ctx.rebuild_index(observe=False)
    except (OSError, TodocError) as exc:
        raise SourceCommitFailure('source.index_failed', {
            'applied': True, 'committed': True, 'index_published': False,
        }, str(exc)) from exc
    return {'index_published': True, 'index': index}
