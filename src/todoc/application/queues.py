"""Queue application orchestration: type install, reads, planner and apply.

Planning is deterministic and side-effect free (no locks, cache, index or
history writes). Apply recomputes the plan under the queue lock, assigns one
UTC time to the listed slots and commits one source change with one history
event. This is local idempotency through receipts, not exactly-once external
effects; CLI wiring arrives with plan task T9.
"""
from __future__ import annotations

import hashlib
import json
import ntpath
import uuid
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from jsonschema import Draft202012Validator

from todoc.adapters.filesystem.locks import directory_lock
from todoc.application.fingerprint import source_fingerprint
from todoc.application.paging import selection_key
from todoc.application.agent_flows import agent_flow_assets
from todoc.application.queue_assets import queue_assets
from todoc.application.queue_bindings import collect_refs, resolve_queue_context
from todoc.application.queue_execution import fill_slots, latest_timestamp, transition_queue, validation_copy
from todoc.application.queue_model import _time, validate_queue
from todoc.application.source_commit import (
    SourceChange, SourceCommitFailure, checked_source_path, commit_sources, publish_sources,
)
from todoc.config import load_dataset
from todoc.errors import AccessError, ConflictError, TodocError, ValidationError
from todoc.service import DatasetContext


class QueueFailure(TodocError):
    """Queue failure with explicit local commit state for recovery/replay."""

    def __init__(self, code: str, result: dict, message: str):
        super().__init__(message, 6, code)
        self.result = result


@dataclass(frozen=True)
class TypeBundle:
    """A packaged entity type installed as one immutable set of files (work_queue, agent_flow)."""

    type_id: str
    assets: Callable[[], dict[str, bytes]]
    version: str
    code: str               # diagnostic prefix: ``queue.bundle_conflict``, ``flows.bundle_conflict``
    owner: str | None       # semantic owner of the bundle files (owned record types only)


QUEUE_BUNDLE = TypeBundle('work_queue', queue_assets, '1.0', 'queue', 'work_queue')
#: Plan agent-flows §3: agent flows are ordinary records, so the bundle has no semantic owner.
AGENT_FLOW_BUNDLE = TypeBundle('agent_flow', agent_flow_assets, '1.0', 'flows', None)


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


def _bundle_base(root: Path, dataset: dict, bundle: TypeBundle = QUEUE_BUNDLE) -> str:
    directory = dataset.get('entity_types', 'entity_types')
    # Refuse control storage as type storage, even with an exact path capability.
    if (not isinstance(directory, str) or not directory or ntpath.splitdrive(directory)[0]
            or directory.split('/')[0] in {'history', 'index', 'cache', 'generated', 'locks', 'rules'}):
        raise AccessError('Unsafe entity type directory.', bundle.code + '.bundle_path_invalid')
    base = '.todoc/' + directory + '/' + bundle.type_id
    checked_source_path(root, base, control_paths=frozenset([base]))
    return base


def _fresh_context(ctx: DatasetContext, bundle: TypeBundle = QUEUE_BUNDLE) -> DatasetContext:
    # Validate the configured path before registry loading can read that path.
    _bundle_base(ctx.root, load_dataset(ctx.root), bundle)
    return DatasetContext(ctx.root, index_store=ctx.store, parse_cache=ctx.parse_cache,
                          history_store=ctx.history_store)


def plan_queue_type_install(ctx: DatasetContext, bundle: TypeBundle = QUEUE_BUNDLE) -> QueueInstallPlan:
    """Read-only full-bundle preview using a freshly loaded registry."""
    return _plan_type_install(_fresh_context(ctx, bundle), bundle)


def _plan_type_install(ctx: DatasetContext, spec: TypeBundle = QUEUE_BUNDLE) -> QueueInstallPlan:
    """Caller has reloaded config/registry without publishing any derivatives."""
    dataset = load_dataset(ctx.root)
    base = _bundle_base(ctx.root, dataset, spec)
    bundle = spec.assets()
    conflict = spec.code + '.bundle_conflict'
    allowed = frozenset(base + '/' + path for path in bundle)
    base_path = ctx.root / base
    existing = set()
    if base_path.exists() and not base_path.is_dir():
        raise ConflictError('Bundle path is not a directory: ' + base, conflict)
    if base_path.exists():
        # rglob does not traverse symlink directories. Any symlink, including a
        # dangling extra entry, is still detected and never silently ignored.
        for path in base_path.rglob('*'):
            if path.is_symlink() or path.is_file():
                existing.add(path.relative_to(ctx.root).as_posix())
    if not existing and spec.type_id in ctx.registry_types.entity_types:
        raise ConflictError(spec.type_id + ' is already declared outside the canonical bundle path.', conflict)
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
        raise ConflictError(f'Partial or modified {spec.type_id} bundle: ' + ', '.join(sorted(set(different))),
                            conflict)
    folders, files = ctx.scan()
    return QueueInstallPlan(dataset['dataset_id'], source_fingerprint(
        ctx.root, folders, files, ignore_files=ctx.ignore_matcher.ignore_files), tuple(changes))


def apply_queue_type_install(ctx: DatasetContext, *, if_plan_hash: str,
                             bundle: TypeBundle = QUEUE_BUNDLE) -> dict:
    """Install absent bundle, exact-match no-op, never overwrite a user bundle."""
    if not if_plan_hash:
        raise TodocError('Apply requires --if-plan-hash from preview.', 2, 'usage.error')
    code = bundle.code
    result = {'applied': False, 'committed': False, 'index_published': False}
    try:
        with directory_lock(ctx.root / f'.todoc/locks/{code}-types.lock'):
            live = _fresh_context(ctx, bundle)
            plan = _plan_type_install(live, bundle)
            if plan.plan_hash != if_plan_hash:
                raise ConflictError('Preview is stale; request a new preview.', code + '.plan_stale')
            if plan.already_installed:
                return {**result, 'already_installed': True, 'plan_hash': plan.plan_hash}
            result = commit_sources(live, plan.files, kind=code + '.types.install',
                                    change_id=f'{code}-install:' + uuid.uuid4().hex,
                                    metadata={'bundle': bundle.type_id, 'version': bundle.version},
                                    control_paths=frozenset(change.path for change in plan.files),
                                    semantic_owner=bundle.owner)
            # The old registry cannot publish the newly installed control assets.
            live = _fresh_context(live, bundle)
            result = {**result, **publish_sources(live, plan.files), 'already_installed': False,
                      'plan_hash': plan.plan_hash}
        return result
    except SourceCommitFailure as exc:
        raise QueueFailure(exc.code.replace('source.', code + '.', 1),
                           {**result, **exc.result}, str(exc)) from exc
    except (OSError, TodocError) as exc:
        if result['committed'] or isinstance(exc, OSError):
            failed = code + ('.index_failed' if result['committed'] else '.install_failed')
            raise QueueFailure(failed, result, str(exc)) from exc
        raise


# --- queue operations: planner (T7) and apply (T8) -------------------------------

QUEUE_LOCK = '.todoc/locks/queues.lock'
PLAN_VERSION = 1
PLAN_HASH_PLACEHOLDER = '0' * 64
_DEFS = json.loads(queue_assets()['schema.json'])['$defs']
_ENVELOPE = Draft202012Validator({
    '$defs': _DEFS, 'type': 'object', 'additionalProperties': False,
    'required': ['request_id', 'actor', 'expected_revision', 'payload'],
    'properties': {'request_id': _DEFS['receipt']['properties']['request_id'], 'actor': {'$ref': '#/$defs/actor'},
                   'expected_revision': {'type': 'integer', 'minimum': 0}, 'payload': {'type': 'object'}}})


def serialize_queue(value: dict) -> bytes:
    """Canonical file bytes; fixed-width timestamps make preview size exact (§4.12 I)."""
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


def request_digest(dataset_id: str, operation: str, queue_id: str, node_id: str | None, request: dict) -> str:
    basis = [1, dataset_id, operation, queue_id, node_id, request['request_id'], request['actor'],
             request['expected_revision'], request['payload']]
    return 'sha256:' + hashlib.sha256(json.dumps(basis, sort_keys=True, ensure_ascii=False,
                                                  separators=(',', ':')).encode('utf-8')).hexdigest()


def queue_change_id(dataset_id: str, queue_id: str, request_id: str, digest: str) -> str:
    basis = json.dumps([dataset_id, queue_id, request_id, digest], ensure_ascii=False, separators=(',', ':'))
    return 'queue:' + hashlib.sha256(basis.encode('utf-8')).hexdigest()[:32]


@dataclass(frozen=True)
class QueuePlan:
    dataset_id: str
    operation: str
    queue_id: str
    node_id: str | None
    path: str
    request: dict
    request_digest: str
    before: bytes | None
    proposed_revision: int
    semantic_after: dict | None
    slots: tuple[str, ...]
    readset_digest: str
    outcome: dict
    replay: dict | None
    plan_hash: str
    diagnostics: tuple[dict, ...] = ()

    def summary(self) -> dict:
        """Preview payload: time is assigned on apply, final bytes do not exist yet."""
        return {'operation': self.operation, 'queue_id': self.queue_id, 'node_id': self.node_id, 'path': self.path,
                'request_id': self.request['request_id'], 'request_digest': self.request_digest,
                'plan_hash': self.plan_hash, 'proposed_revision': self.proposed_revision,
                'apply_time_pointers': list(self.slots), 'outcome': self.outcome,
                'replay': self.replay is not None, 'time_assigned_on_apply': True,
                'diagnostics': list(self.diagnostics)}


def _records(ctx: DatasetContext, scanned) -> list[dict]:
    # Read-only validation pass: no cache writes, no history observation, no index.
    return ctx.scan_and_validate(scanned, write_cache=False)[2]


def read_queue(ctx: DatasetContext, queue_id: str, records: list[dict] | None = None) -> tuple[dict, dict]:
    """Current queue value and source identity, read from bytes rather than the index."""
    if records is None:
        records = _records(ctx, ctx.scan())
    found = [r for r in records if r.get('record_id') == queue_id and r.get('entity_type') == 'work_queue']
    if not found:
        raise ValidationError('Queue not found: ' + queue_id, 'queue.not_found')
    path = found[0]['path']
    data = checked_source_path(ctx.root, path).read_bytes()
    return json.loads(data), {'path': path, 'bytes': data, 'hash': _digest(data)}


def _bundle_hashes(ctx: DatasetContext) -> list[tuple[str, str | None]]:
    base = _bundle_base(ctx.root, load_dataset(ctx.root))
    rows = []
    for name in sorted(queue_assets()):
        path = ctx.root / base / name
        rows.append((base + '/' + name, _digest(path.read_bytes()) if path.is_file() else None))
    return rows


def _create_path(ctx: DatasetContext, payload: dict) -> str:
    path = payload.get('path') or 'queues/' + payload['record_id'].split(':', 1)[1] + '.json'
    if not path.endswith('.json'):
        raise ValidationError('A queue file must be JSON.', 'queue.request_invalid')
    try:
        checked_source_path(ctx.root, path)
    except TodocError as exc:
        raise AccessError(f'{exc} ({exc.code})', 'queue.path_invalid') from exc
    return path


def _final_bytes(after: dict, slots: tuple[str, ...], now: str, receipt: dict) -> tuple[dict, bytes]:
    final = fill_slots(after, slots, now)
    final['receipts'] = final['receipts'] + [receipt]
    return final, serialize_queue(final)


def _check_size(ctx: DatasetContext, data: bytes) -> None:
    limit = int((ctx.dataset.get('limits') or {}).get('max_file_bytes', 10485760))
    if len(data) > limit:
        raise ValidationError(f'Queue file would be {len(data)} bytes, above max_file_bytes={limit}; '
                              'nothing was written and nothing is evicted.', 'queue.file_too_large')


def plan_queue_operation(ctx: DatasetContext, *, operation: str, queue_id: str | None, request: dict,
                         node_id: str | None = None) -> QueuePlan:
    """Deterministic, side-effect-free plan of one queue request (§4.7, §4.12 I)."""
    errors = sorted(_ENVELOPE.iter_errors(request), key=lambda e: list(e.absolute_path))
    if errors:
        raise ValidationError(f'Request: {errors[0].message}', 'queue.request_invalid')
    if 'work_queue' not in ctx.registry_types.entity_types:
        raise ValidationError('work_queue type is not installed; run queues types install.', 'queue.type_missing')
    payload = request['payload']
    if operation == 'create':
        record_id = payload.get('record_id')
        if queue_id not in (None, record_id):
            raise ValidationError('--id and payload.record_id disagree.', 'queue.request_invalid')
        queue_id = record_id
    if not isinstance(queue_id, str):
        raise ValidationError('A queue id is required.', 'queue.request_invalid')
    dataset_id = ctx.dataset_id
    digest = request_digest(dataset_id, operation, queue_id, node_id, request)
    scanned = ctx.scan()
    records = _records(ctx, scanned)
    try:
        value, source = read_queue(ctx, queue_id, records)
    except ValidationError:
        if operation != 'create':
            raise
        value, source = None, None
    if value is not None:
        receipt = next((r for r in value.get('receipts', []) if r.get('request_id') == request['request_id']), None)
        if receipt is not None:
            if receipt['request_digest'] != digest:
                raise ConflictError('request_id was already used with a different request.', 'queue.request_conflict')
            return QueuePlan(dataset_id, operation, queue_id, node_id, source['path'], request, digest,
                             source['bytes'], receipt['revision'], None, (), '', deepcopy(receipt['result']),
                             deepcopy(receipt), receipt['plan_hash'])
        if operation == 'create':
            raise ConflictError('Queue already exists: ' + queue_id, 'queue.request_conflict')
    expected = 0 if value is None else value['revision']
    if request['expected_revision'] != expected:
        raise ConflictError(f'Queue revision is {expected}, request expects {request["expected_revision"]}.',
                            'queue.plan_stale')
    path = source['path'] if source else _create_path(ctx, payload)
    if value is None and (ctx.root / path).exists():
        raise ConflictError('Target file already exists: ' + path, 'queue.request_conflict')
    context = (resolve_queue_context(ctx.root, value, records, extra_refs=collect_refs(payload))
               if value is not None else {'tasks': {}, 'references': {}, 'readset': {}, 'advisory': [],
                                          'conformance': []})
    pure = {'operation': operation, 'request_id': request['request_id'], 'actor': request['actor'],
            'payload': payload}
    if node_id is not None:
        pure['node_id'] = node_id
    transition = transition_queue(value, pure, context=context, now=None)
    if value is None:
        # A new queue has no context before the transition; its bindings are read from
        # the candidate, so create previews report advisory/conformance and bind the readset.
        context = resolve_queue_context(ctx.root, transition.after, records)
    check = validation_copy(transition.after, transition.slots)
    diagnostics = validate_queue(check, path=path)
    if diagnostics:
        raise ValidationError('Resulting queue is invalid: ' + diagnostics[0]['message'], diagnostics[0]['code'])
    receipt = {'request_id': request['request_id'], 'request_digest': digest, 'plan_hash': PLAN_HASH_PLACEHOLDER,
               'revision': transition.after['revision'],
               'change_id': queue_change_id(dataset_id, queue_id, request['request_id'], digest),
               'result': transition.outcome}
    _, sized = _final_bytes(transition.after, transition.slots, check['updated'], receipt)
    _check_size(ctx, sized)
    shared = [d for d in ctx.scan_and_validate(scanned, write_cache=False, overlay={path: sized})[4]
              if d.get('path') == path and d.get('severity') == 'error']
    if shared:
        raise ValidationError('Shared validation rejected the candidate: ' + shared[0]['message'], shared[0]['code'])
    readset = selection_key([source_fingerprint(ctx.root, *scanned, ignore_files=ctx.ignore_matcher.ignore_files),
                             _bundle_hashes(ctx), sorted(context['readset'].items())])
    before = source['bytes'] if source else None
    plan_hash = selection_key([PLAN_VERSION, dataset_id, operation, queue_id, node_id, path, digest, _digest(before),
                               transition.after['revision'], transition.after, list(transition.slots), readset])
    advisory = tuple({'code': 'queue.binding_' + row['status'], 'severity': 'warning', 'pointer': row['pointer']}
                     for row in context['advisory'] if row['status'] != 'resolved')
    advisory += tuple({'code': 'queue.conformance_unverified', 'severity': 'warning' if not row['mandatory'] else 'error',
                       'pointer': row['pointer'], 'reason': row['reason']} for row in context['conformance'])
    return QueuePlan(dataset_id, operation, queue_id, node_id, path, request, digest, before,
                     transition.after['revision'], transition.after, transition.slots, readset,
                     transition.outcome, None, plan_hash, advisory)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def apply_queue_operation(ctx: DatasetContext, *, operation: str, queue_id: str | None, request: dict,
                          if_plan_hash: str, node_id: str | None = None, clock=_utc_now) -> dict:
    """Recompute the plan under the queue lock, then commit one source change + one event (§4.8)."""
    if not if_plan_hash:
        raise TodocError('Apply requires --if-hash from preview (also for a replay).', 2, 'usage.error')
    result = {'applied': False, 'committed': False, 'index_published': False}
    try:
        with directory_lock(ctx.root / QUEUE_LOCK):
            live = DatasetContext(ctx.root, index_store=ctx.store, parse_cache=ctx.parse_cache,
                                  history_store=ctx.history_store)
            plan = plan_queue_operation(live, operation=operation, queue_id=queue_id, request=request,
                                        node_id=node_id)
            if plan.replay is not None:
                if plan.replay['plan_hash'] != if_plan_hash:
                    raise ConflictError('request_id was already applied with another plan.', 'queue.request_conflict')
                return {'applied': False, 'committed': True, 'replayed': True, 'index_published': None,
                        'original_change_id': plan.replay['change_id'], 'revision': plan.replay['revision'],
                        'result': plan.outcome, 'plan_hash': plan.plan_hash, 'path': plan.path}
            if plan.plan_hash != if_plan_hash:
                raise ConflictError('Preview is stale; request a new preview with the same payload.', 'queue.plan_stale')
            now = clock()
            latest = latest_timestamp(plan.semantic_after)
            if latest is not None and _time(now) < _time(latest):
                raise ConflictError(f'Clock {now} precedes stored time {latest}.', 'queue.precondition_failed')
            change_id = queue_change_id(plan.dataset_id, plan.queue_id, request['request_id'], plan.request_digest)
            receipt = {'request_id': request['request_id'], 'request_digest': plan.request_digest,
                       'plan_hash': plan.plan_hash, 'revision': plan.proposed_revision, 'change_id': change_id,
                       'result': plan.outcome}
            final, data = _final_bytes(plan.semantic_after, plan.slots, now, receipt)
            diagnostics = validate_queue(final, path=plan.path)
            if diagnostics:
                raise ValidationError('Final queue is invalid: ' + diagnostics[0]['message'], diagnostics[0]['code'])
            _check_size(live, data)
            change = SourceChange(plan.path, plan.before, data)
            metadata = {'queue_id': plan.queue_id, 'request_id': request['request_id'],
                        'request_digest': plan.request_digest, 'operation': operation}
            if node_id is not None:
                metadata['node_id'] = node_id
            for field in ('attempt_id', 'incident_id'):
                found = plan.outcome.get(field, request['payload'].get(field))
                if found is not None:
                    metadata[field] = found
            result = {**result, **commit_sources(live, (change,), kind='queue.' + operation, change_id=change_id,
                                                 metadata=metadata, semantic_owner='work_queue')}
            result.update(replayed=False, revision=plan.proposed_revision, result=plan.outcome,
                          plan_hash=plan.plan_hash, path=plan.path)
            result.update(publish_sources(live, (change,)))
            return result
    except SourceCommitFailure as exc:
        code = exc.code.replace('source.', 'queue.', 1)
        merged = {**result, **exc.result}
        if code == 'queue.index_failed':
            # Sources and the event are committed: rebuild the index, never re-run the transition.
            merged['next_action'] = {'argv': ['index', 'rebuild', '--root', str(ctx.root), '--apply'],
                                     'change_id': merged.get('change_id')}
        raise QueueFailure(code, merged, str(exc)) from exc
    except ConflictError as exc:
        # A concurrent writer changed the file between plan and commit (CAS).
        mapped = {'source.hash_mismatch': 'queue.plan_stale', 'source.target_exists': 'queue.request_conflict'}
        if exc.code in mapped:
            raise ConflictError(str(exc), mapped[exc.code]) from exc
        raise
