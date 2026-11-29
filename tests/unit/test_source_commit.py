"""Shared source publication: exact bytes, commit point and failure ownership."""
from contextlib import contextmanager
from pathlib import Path

import pytest

from todoc.application.source_commit import (
    SourceChange, SourceCommitFailure, checked_source_path, commit_sources, publish_sources,
)
from todoc.application.history import record_event
from todoc.errors import AccessError, ConflictError, TodocError, ValidationError
from todoc.service import DatasetContext


def test_queue_metadata_roundtrip(root):
    ctx = DatasetContext(root)
    metadata = {'queue_id': 'work_queue:a', 'node_id': 'build', 'request_id': 'r1',
                'request_digest': 'sha256:example', 'operation': 'start'}
    rev = record_event(root, [], kind='queue.start', change_id='queue:r1',
                       store=ctx.history_store, metadata=metadata)
    legacy = record_event(root, [], kind='baseline', store=ctx.history_store)
    events = ctx.history_store.read_events(strict=True)
    assert events[0]['metadata'] == metadata
    assert events[0]['rev'] == rev and events[0]['actor'] == 'cli'
    assert events[1]['rev'] == legacy and 'metadata' not in events[1]
    assert ctx.history_store.read_events() == events


@pytest.mark.parametrize('metadata', [[], {'bad': object()}, {'bad': float('nan')}, {1: 'not a string key'}])
def test_metadata_invalid_before_sources_or_snapshots(root, metadata):
    ctx = DatasetContext(root)
    with pytest.raises(ValidationError, match='metadata'):
        commit_sources(ctx, (SourceChange('new.json', None, b'{}'),), kind='queue.create',
                       change_id='r1', metadata=metadata)
    assert not (root / 'new.json').exists()
    assert not ctx.history_store.read_events(strict=True)
    assert not ctx.history_store.list_snapshots()
    with pytest.raises(ValidationError):
        record_event(root, [], kind='test', store=ctx.history_store, metadata=metadata)


def test_commit_append_is_commit_point(root, monkeypatch):
    import todoc.adapters.filesystem.scanner as scanner
    ctx = DatasetContext(root)
    (root / 'old.json').write_bytes(b'old')
    changes = (SourceChange('old.json', b'old', None), SourceChange('new.json', None, b'new'))
    real = scanner.atomic_write
    def write(path, *args, **kwargs):
        if path == root / 'new.json':
            assert (root / 'old.json').exists()  # destinations precede deletions
        return real(path, *args, **kwargs)
    monkeypatch.setattr(scanner, 'atomic_write', write)
    result = commit_sources(ctx, changes, kind='queue.edit', change_id='queue:r1',
                            metadata={'queue_id': 'work_queue:a'}, reverts_rev='old-rev')
    assert result['committed'] and result['applied'] and not result['index_published']
    assert not (root / 'old.json').exists() and (root / 'new.json').read_bytes() == b'new'
    event, = ctx.history_store.read_events(strict=True)
    assert event['reverts_rev'] == 'old-rev'
    assert ctx.history_store.read_snapshot(event['paths'][0]['before']) == b'old'
    assert event['metadata'] == {'queue_id': 'work_queue:a'}
    assert event['change_id'] == result['change_id']
    assert not (root / '.todoc/index/manifest.json').exists()
    published = publish_sources(ctx, changes)
    assert published['index_published'] and 'index' in published


def test_commit_lock_order(root, monkeypatch):
    import todoc.application.history as history
    ctx = DatasetContext(root)
    real_transaction = ctx.history_store.transaction
    real_record = history._record_event_locked
    calls = []
    @contextmanager
    def transaction():
        calls.append('history-lock')
        with real_transaction():
            yield
        calls.append('history-unlock')
    def record(*args, **kwargs):
        assert calls == ['operation-lock', 'history-lock']
        calls.append('event')
        return real_record(*args, **kwargs)
    monkeypatch.setattr(ctx.history_store, 'transaction', transaction)
    monkeypatch.setattr(history, '_record_event_locked', record)
    calls.append('operation-lock')  # operation lock is explicitly caller-owned
    commit_sources(ctx, (SourceChange('new.json', None, b'{}'),), kind='test', change_id='r1')
    assert calls == ['operation-lock', 'history-lock', 'event', 'history-unlock']


@pytest.mark.parametrize('raw', ['', '../a', '/a', 'C:/a', 'a\\b', 'a//b', 'a/./b',
                                  '.git/config', 'x/.git/config', '.todoc/private', 'x/.todoc/a'])
def test_shared_path_guards(root, raw):
    with pytest.raises(AccessError):
        checked_source_path(root, raw)


def test_control_allowlist_is_exact_and_never_bypasses_symlink(root):
    path = '.todoc/entity_types/work_queue/type.json'
    assert checked_source_path(root, path, control_paths=frozenset([path])) == root / path
    with pytest.raises(AccessError):
        checked_source_path(root, '.todoc/other', control_paths=frozenset([path]))
    with pytest.raises(AccessError):
        checked_source_path(root, '.git/config', control_paths=frozenset(['.git/config']))
    (root / 'link').symlink_to(root / 'missing', target_is_directory=True)
    with pytest.raises(AccessError):
        checked_source_path(root, 'link/a')


def test_control_commit_and_rollback(root, monkeypatch):
    import todoc.application.history as history
    ctx = DatasetContext(root)
    path = '.todoc/entity_types/new_type/type.json'
    allowed = frozenset([path])
    def fail(*args, **kwargs):
        raise OSError('append failed')
    monkeypatch.setattr(history, '_record_event_locked', fail)
    with pytest.raises(SourceCommitFailure) as exc:
        commit_sources(ctx, (SourceChange(path, None, b'{}'),), kind='queue.install',
                       change_id='install', control_paths=allowed)
    assert exc.value.code == 'source.history_failed'
    assert not (root / path).exists()


def test_cas_and_duplicate_paths_are_prewrite(root):
    ctx = DatasetContext(root)
    (root / 'a.json').write_bytes(b'other')
    with pytest.raises(ConflictError) as exc:
        commit_sources(ctx, (SourceChange('a.json', b'before', b'after'),), kind='test', change_id='r1')
    assert exc.value.code == 'source.hash_mismatch'
    with pytest.raises(ValidationError):
        commit_sources(ctx, (SourceChange('a', None, b'a'), SourceChange('a', None, b'b')),
                       kind='test', change_id='r1')
    assert not ctx.history_store.read_events(strict=True)


@pytest.mark.parametrize('failure', ['write', 'snapshot', 'append', 'strict_read', 'source_read'])
def test_precommit_failure_rolls_back(root, monkeypatch, failure):
    import todoc.adapters.filesystem.scanner as scanner
    ctx = DatasetContext(root)
    path = root / 'a.json'
    path.write_bytes(b'before')
    def fail(*args, **kwargs):
        raise OSError('injected')
    if failure == 'write':
        real = scanner.atomic_write
        def write(target, content, **kwargs):
            if target == path and content == b'after':
                raise OSError('write')
            return real(target, content, **kwargs)
        monkeypatch.setattr(scanner, 'atomic_write', write)
    elif failure in ('snapshot', 'append', 'strict_read'):
        method = {'snapshot': 'write_snapshot', 'append': 'append_event', 'strict_read': 'read_events'}[failure]
        monkeypatch.setattr(ctx.history_store, method, fail)
    else:
        real_read = Path.read_bytes
        def read(target):
            if target == path:
                raise OSError('source read')
            return real_read(target)
        monkeypatch.setattr(Path, 'read_bytes', read)
    with pytest.raises(SourceCommitFailure) as exc:
        commit_sources(ctx, (SourceChange('a.json', b'before', b'after'),), kind='test', change_id='r1')
    assert not exc.value.result['committed']
    assert exc.value.code == ('source.history_failed' if failure in ('snapshot', 'append', 'strict_read')
                              else 'source.write_failed')
    monkeypatch.undo()
    assert path.read_bytes() == b'before'
    assert not ctx.history_store.read_events(strict=True)


def test_exclusive_race_does_not_claim_foreign_creation(root, monkeypatch):
    import todoc.adapters.filesystem.scanner as scanner
    ctx = DatasetContext(root)
    def write(path, *args, **kwargs):
        path.write_bytes(b'other writer')
        raise FileExistsError('raced')
    monkeypatch.setattr(scanner, 'atomic_write', write)
    with pytest.raises(ConflictError) as exc:
        commit_sources(ctx, (SourceChange('a', None, b'ours'),), kind='test', change_id='r1')
    assert exc.value.code == 'source.target_exists'
    assert (root / 'a').read_bytes() == b'other writer'


@pytest.mark.parametrize('mode', ['foreign', 'unlink_error', 'restore_error', 'absent_before', 'restore_delete'])
def test_commit_rollback_does_not_clobber_foreign_bytes(root, monkeypatch, mode):
    import todoc.application.history as history
    import todoc.adapters.filesystem.scanner as scanner
    ctx = DatasetContext(root)
    path = root / 'a'
    before = b'old' if mode in ('restore_error', 'restore_delete') else None
    if before is not None:
        path.write_bytes(before)
    after = None if mode == 'restore_delete' else b'ours'
    def fail(*args, **kwargs):
        if mode == 'foreign':
            path.write_bytes(b'other writer')
        if mode == 'absent_before':
            path.unlink()
        raise OSError('append failed')
    monkeypatch.setattr(history, '_record_event_locked', fail)
    if mode == 'unlink_error':
        real = Path.unlink
        def unlink(target, *args, **kwargs):
            if target == path:
                raise OSError('rollback unlink')
            return real(target, *args, **kwargs)
        monkeypatch.setattr(Path, 'unlink', unlink)
    elif mode == 'restore_error':
        real = scanner.atomic_write
        def write(target, data, **kwargs):
            if target == path and data == before:
                raise OSError('rollback write')
            return real(target, data, **kwargs)
        monkeypatch.setattr(scanner, 'atomic_write', write)
    with pytest.raises(SourceCommitFailure) as exc:
        commit_sources(ctx, (SourceChange('a', before, after),), kind='test', change_id='r1')
    if mode in ('foreign', 'unlink_error', 'restore_error'):
        assert exc.value.code == 'source.rollback_failed'
        assert exc.value.result['applied'] is None
        assert exc.value.result['recovery_paths'] == ['a']
    else:
        assert exc.value.code == 'source.history_failed'
        assert (path.read_bytes() if path.exists() else None) == before
    if mode == 'foreign':
        assert path.read_bytes() == b'other writer'


@pytest.mark.parametrize('phase', ['cache', 'index'])
def test_publish_failure_is_committed(root, monkeypatch, phase):
    ctx = DatasetContext(root)
    changes = (SourceChange('a.json', None, b'{}'),)
    commit_sources(ctx, changes, kind='test', change_id='r1')
    def fail(*args, **kwargs):
        raise OSError('injected')
    monkeypatch.setattr(ctx.parse_cache if phase == 'cache' else ctx,
                        'invalidate' if phase == 'cache' else 'rebuild_index', fail)
    with pytest.raises(SourceCommitFailure) as exc:
        publish_sources(ctx, changes)
    assert exc.value.code == 'source.index_failed'
    assert exc.value.result['committed'] and not exc.value.result['index_published']
    assert (root / 'a.json').read_bytes() == b'{}'
    assert len(ctx.history_store.read_events(strict=True)) == 1


@pytest.mark.parametrize('phase', ['acquire', 'release'])
def test_history_lock_failure_preserves_commit_state(root, monkeypatch, phase):
    ctx = DatasetContext(root)
    real_transaction = ctx.history_store.transaction
    @contextmanager
    def transaction():
        if phase == 'acquire':
            raise OSError('lock acquire')
        with real_transaction():
            yield
        raise OSError('lock release')
    monkeypatch.setattr(ctx.history_store, 'transaction', transaction)
    with pytest.raises(SourceCommitFailure) as exc:
        commit_sources(ctx, (SourceChange('a', None, b'new'),), kind='test', change_id='r1')
    assert exc.value.result['committed'] == (phase == 'release')
    assert len(ctx.history_store.read_events(strict=True)) == (1 if phase == 'release' else 0)


def test_move_error_contract_unchanged(root, monkeypatch):
    import todoc.application.source_commit as shared
    from todoc.application.move import MoveFile, MoveFailure, commit_files
    ctx = DatasetContext(root)
    def committed(*args, **kwargs):
        return {'applied': True, 'committed': True, 'index_published': False,
                'change_id': 'move:one', 'rev': 'abc'}
    def failed(*args, **kwargs):
        raise shared.SourceCommitFailure('source.index_failed', {
            'applied': True, 'committed': True, 'index_published': False,
        }, 'index failed')
    monkeypatch.setattr(shared, 'commit_sources', committed)
    monkeypatch.setattr(shared, 'publish_sources', failed)
    with pytest.raises(MoveFailure) as exc:
        commit_files(ctx, (MoveFile('a', None, b'a'),), kind='doc.move', change_id='move:one')
    assert exc.value.code == 'move.index_failed' and exc.value.exit_code == 6
    assert exc.value.result == {'applied': True, 'committed': True, 'index_published': False,
                                'change_id': 'move:one', 'rev': 'abc'}
