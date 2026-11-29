"""Queue application orchestration.

The first implementation slice provides explicit type installation. Queue
execution/planning is added by subsequent plan tasks; installing assets alone
must not be mistaken for a running queue engine.
"""
from __future__ import annotations

import hashlib
import ntpath
import uuid
from dataclasses import dataclass
from pathlib import Path

from todoc.adapters.filesystem.locks import directory_lock
from todoc.application.fingerprint import source_fingerprint
from todoc.application.paging import selection_key
from todoc.application.queue_assets import queue_assets
from todoc.application.source_commit import (
    SourceChange, SourceCommitFailure, checked_source_path, commit_sources, publish_sources,
)
from todoc.config import load_dataset
from todoc.errors import AccessError, ConflictError, TodocError
from todoc.service import DatasetContext


class QueueFailure(TodocError):
    """Queue failure with explicit local commit state for recovery/replay."""

    def __init__(self, code: str, result: dict, message: str):
        super().__init__(message, 6, code)
        self.result = result


@dataclass(frozen=True)
class QueueInstallPlan:
    dataset_id: str
    readset_digest: str
    files: tuple[SourceChange, ...]

    @property
    def already_installed(self) -> bool:
        return all(change.before == change.after for change in self.files)

    @property
    def plan_hash(self) -> str:
        return selection_key([1, self.dataset_id, self.readset_digest,
                              [(change.path, _digest(change.before), _digest(change.after))
                               for change in self.files]])


def _digest(data: bytes | None) -> str | None:
    return None if data is None else 'sha256:' + hashlib.sha256(data).hexdigest()


def _bundle_base(root: Path, dataset: dict) -> str:
    directory = dataset.get('entity_types', 'entity_types')
    # Refuse control storage as type storage, even with an exact path capability.
    if (not isinstance(directory, str) or not directory or ntpath.splitdrive(directory)[0]
            or directory.split('/')[0] in {'history', 'index', 'cache', 'generated', 'locks', 'rules'}):
        raise AccessError('Unsafe entity type directory.', 'queue.bundle_path_invalid')
    base = '.todoc/' + directory + '/work_queue'
    checked_source_path(root, base, control_paths=frozenset([base]))
    return base


def _fresh_context(ctx: DatasetContext) -> DatasetContext:
    # Validate the configured path before registry loading can read that path.
    _bundle_base(ctx.root, load_dataset(ctx.root))
    return DatasetContext(ctx.root, index_store=ctx.store, parse_cache=ctx.parse_cache,
                          history_store=ctx.history_store)


def plan_queue_type_install(ctx: DatasetContext) -> QueueInstallPlan:
    """Read-only full-bundle preview using a freshly loaded registry."""
    return _plan_type_install(_fresh_context(ctx))


def _plan_type_install(ctx: DatasetContext) -> QueueInstallPlan:
    """Caller has reloaded config/registry without publishing any derivatives."""
    dataset = load_dataset(ctx.root)
    base = _bundle_base(ctx.root, dataset)
    bundle = queue_assets()
    allowed = frozenset(base + '/' + path for path in bundle)
    base_path = ctx.root / base
    existing = set()
    if base_path.exists() and not base_path.is_dir():
        raise ConflictError('Bundle path is not a directory: ' + base, 'queue.bundle_conflict')
    if base_path.exists():
        # rglob does not traverse symlink directories. Any symlink, including a
        # dangling extra entry, is still detected and never silently ignored.
        for path in base_path.rglob('*'):
            if path.is_symlink() or path.is_file():
                existing.add(path.relative_to(ctx.root).as_posix())
    if not existing and 'work_queue' in ctx.registry_types.entity_types:
        raise ConflictError('work_queue is already declared outside the canonical bundle path.',
                            'queue.bundle_conflict')
    changes = []
    different = sorted(existing - allowed)
    for name, after in bundle.items():
        rel = base + '/' + name
        path = checked_source_path(ctx.root, rel, control_paths=allowed)
        before = path.read_bytes() if path.exists() else None
        changes.append(SourceChange(rel, before, after))
        if before is not None and before != after:
            different.append(rel)
    if existing and existing != allowed:
        different.extend(sorted(allowed - existing))
    if different:
        raise ConflictError('Partial or modified work_queue bundle: ' + ', '.join(sorted(set(different))),
                            'queue.bundle_conflict')
    folders, files = ctx.scan()
    return QueueInstallPlan(dataset['dataset_id'], source_fingerprint(
        ctx.root, folders, files, ignore_files=ctx.ignore_matcher.ignore_files), tuple(changes))


def apply_queue_type_install(ctx: DatasetContext, *, if_plan_hash: str) -> dict:
    """Install absent bundle, exact-match no-op, never overwrite a user bundle."""
    if not if_plan_hash:
        raise TodocError('Apply requires --if-plan-hash from preview.', 2, 'usage.error')
    result = {'applied': False, 'committed': False, 'index_published': False}
    try:
        with directory_lock(ctx.root / '.todoc/locks/queue-types.lock'):
            live = _fresh_context(ctx)
            plan = _plan_type_install(live)
            if plan.plan_hash != if_plan_hash:
                raise ConflictError('Preview is stale; request a new preview.', 'queue.plan_stale')
            if plan.already_installed:
                return {**result, 'already_installed': True, 'plan_hash': plan.plan_hash}
            result = commit_sources(live, plan.files, kind='queue.types.install',
                                    change_id='queue-install:' + uuid.uuid4().hex,
                                    metadata={'bundle': 'work_queue', 'version': '1.0'},
                                    control_paths=frozenset(change.path for change in plan.files))
            # The old registry cannot publish the newly installed control assets.
            live = _fresh_context(live)
            result = {**result, **publish_sources(live, plan.files), 'already_installed': False,
                      'plan_hash': plan.plan_hash}
        return result
    except SourceCommitFailure as exc:
        raise QueueFailure(exc.code.replace('source.', 'queue.', 1),
                           {**result, **exc.result}, str(exc)) from exc
    except (OSError, TodocError) as exc:
        if result['committed'] or isinstance(exc, OSError):
            code = 'queue.index_failed' if result['committed'] else 'queue.install_failed'
            raise QueueFailure(code, result, str(exc)) from exc
        raise
