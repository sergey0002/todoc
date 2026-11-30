"""Queue planner, receipts/replay and apply through the shared source commit (plan T7–T8)."""
import json

import pytest

from todoc.application import queues as queues_module
from todoc.application import source_commit
from todoc.application.queues import (
    QueueFailure, apply_queue_operation, plan_queue_operation, queue_change_id, read_queue, serialize_queue,
)
from todoc.errors import TodocError
from todoc.service import DatasetContext

AGENT = {'kind': 'agent', 'id': 'worker-1'}
HUMAN = {'kind': 'human', 'id': 'owner'}
PROOF = {'kind': 'file', 'path': 'proof.txt'}
CLI_ERROR = {'source': 'cli', 'code': 'record.schema_invalid', 'exit_code': 3, 'message': 'схема',
             'effect_state': 'not_applied'}


def action(id, **extra):
    return {'id': id, 'type': 'action', 'prompt': 'Сделать ' + id,
            'props': {'required': True, 'acceptance': 'Есть evidence'}, **extra}


def draft(**extra):
    return {'record_id': 'work_queue:demo', 'title': 'Демо', 'goal': 'Проверить',
            'tree': {'nodes': [action('build', entry='normal'), action('ship')],
                     'edges': [{'id': 'build-ship', 'from': 'build', 'to': 'ship', 'kind': 'requires'}]}, **extra}


class Clock:
    def __init__(self):
        self.n = 0

    def __call__(self):
        self.n += 1
        return f'2001-01-01T00:00:{self.n:02d}Z'


class Driver:
    def __init__(self, root):
        self.root = root
        self.clock = Clock()
        (root / 'proof.txt').write_text('proof', encoding='utf-8')

    def ctx(self):
        return DatasetContext(self.root)

    def value(self):
        return read_queue(self.ctx(), 'work_queue:demo')[0]

    def request(self, request_id, payload, revision=None, actor=AGENT):
        if revision is None:
            try:
                revision = self.value()['revision']
            except TodocError:
                revision = 0
        return {'request_id': request_id, 'actor': actor, 'expected_revision': revision, 'payload': payload}

    def preview(self, operation, request, node_id=None, queue_id='work_queue:demo'):
        return plan_queue_operation(self.ctx(), operation=operation, queue_id=queue_id, request=request,
                                    node_id=node_id)

    def apply(self, operation, request, node_id=None, queue_id='work_queue:demo', plan_hash=None):
        plan_hash = plan_hash or self.preview(operation, request, node_id, queue_id).plan_hash
        return apply_queue_operation(self.ctx(), operation=operation, queue_id=queue_id, request=request,
                                     if_plan_hash=plan_hash, node_id=node_id, clock=self.clock)

    def create(self, **extra):
        return self.apply('create', self.request('create-1', draft(**extra), 0), queue_id=None)

    def start(self, node, request_id):
        return self.apply('step.status', self.request(request_id, {'status': 'in_progress', 'expected_status': 'pending'}),
                          node_id=node)

    def attempt(self, node):
        return next(n for n in self.value()['tree']['nodes'] if n['id'] == node)['execution']['attempts'][-1]['attempt_id']

    def events(self):
        return self.ctx().history_store.read_events()


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


@pytest.fixture
def q(root):
    return Driver(root)


def test_preview_has_no_side_effects(q):
    request = q.request('create-1', draft(), 0)
    before = snapshot(q.root)
    plan = q.preview('create', request, queue_id=None)
    assert snapshot(q.root) == before and not (q.root / '.todoc/locks/queues.lock').exists()
    summary = plan.summary()
    assert summary['apply_time_pointers'] == ['/created', '/updated'] and summary['time_assigned_on_apply']
    assert summary['path'] == 'queues/demo.json' and summary['replay'] is False
    q.create()
    before = snapshot(q.root)
    q.preview('step.status', q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'}), 'build')
    assert snapshot(q.root) == before


def test_preview_clock_independent(q, monkeypatch):
    request = q.request('create-1', draft(), 0)
    first = q.preview('create', request, queue_id=None).plan_hash
    monkeypatch.setattr(queues_module, '_utc_now', lambda: '2999-01-01T00:00:00Z')
    assert q.preview('create', request, queue_id=None).plan_hash == first
    assert q.preview('create', {**request, 'request_id': 'create-2'}, queue_id=None).plan_hash != first


def test_apply_clock_only_allowed_pointers(q):
    q.create()
    q.start('build', 's1')
    request = q.request('f1', {'status': 'failed', 'expected_status': 'in_progress', 'attempt_id': q.attempt('build'),
                               'error': CLI_ERROR}, actor=AGENT)
    plan = q.preview('step.status', request, 'build')
    assert plan.slots == ('/tree/nodes/0/execution/attempts/0/finished_at', '/incidents/0/created_at', '/updated')
    q.apply('step.status', request, 'build', plan_hash=plan.plan_hash)
    after = q.value()
    expected = json.loads(json.dumps(plan.semantic_after))
    now = after['updated']
    expected['tree']['nodes'][0]['execution']['attempts'][0]['finished_at'] = now
    expected['incidents'][0]['created_at'] = now
    expected['updated'] = now
    expected['receipts'].append(after['receipts'][-1])
    assert after == expected
    assert (q.root / 'queues/demo.json').read_bytes() == serialize_queue(after)


def test_payload_changed_blocks_apply(q):
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    stale = q.preview('step.status', request, 'build').plan_hash
    other = q.request('s1b', {'status': 'in_progress', 'expected_status': 'pending'})
    with pytest.raises(TodocError) as info:
        q.apply('step.status', other, 'build', plan_hash=stale)
    assert info.value.code == 'queue.plan_stale'
    with pytest.raises(TodocError) as info:
        apply_queue_operation(q.ctx(), operation='step.status', queue_id='work_queue:demo', request=request,
                              if_plan_hash='', node_id='build')
    assert info.value.exit_code == 2


def test_task_evidence_control_change_stales_plan(q):
    q.create()
    q.start('build', 's1')
    done = q.request('d1', {'status': 'done', 'expected_status': 'in_progress', 'attempt_id': q.attempt('build'),
                            'result': {'summary': 'ok', 'evidence_refs': [PROOF]}})
    for mutate in (lambda: (q.root / 'proof.txt').write_text('changed', encoding='utf-8'),
                   lambda: (q.root / '.todoc/entity_types/work_queue/prompts/read.md').write_text('x', encoding='utf-8'),
                   lambda: (q.root / 'unrelated.md').write_text('# x\n', encoding='utf-8')):
        plan = q.preview('step.status', done, 'build')
        mutate()
        with pytest.raises(TodocError) as info:
            q.apply('step.status', done, 'build', plan_hash=plan.plan_hash)
        assert info.value.code == 'queue.plan_stale'
    # Evidence ignored by the scan is still bound through the resolver read-set.
    (q.root / '.todocignore').write_text('hidden/\n', encoding='utf-8')
    (q.root / 'hidden').mkdir()
    (q.root / 'hidden/proof.txt').write_text('a', encoding='utf-8')
    hidden = {**done, 'payload': {**done['payload'], 'result': {'summary': 'ok', 'evidence_refs': [
        {'kind': 'file', 'path': 'hidden/proof.txt'}]}}}
    plan = q.preview('step.status', hidden, 'build')
    (q.root / 'hidden/proof.txt').write_text('b', encoding='utf-8')
    with pytest.raises(TodocError) as info:
        q.apply('step.status', hidden, 'build', plan_hash=plan.plan_hash)
    assert info.value.code == 'queue.plan_stale'
    q.apply('step.status', hidden, 'build')


def test_replay_uses_original_hash(q):
    created = q.create()
    request = q.request('create-1', draft(), 0)
    preview = q.preview('create', request, queue_id=None)
    assert preview.replay is not None and preview.summary()['replay'] is True
    original = q.value()['receipts'][0]['plan_hash']
    assert preview.plan_hash == original
    events = len(q.events())
    replay = q.apply('create', request, queue_id=None, plan_hash=original)
    assert replay['replayed'] is True and replay['committed'] is True and replay['index_published'] is None
    assert replay['original_change_id'] == created['change_id'] and len(q.events()) == events
    with pytest.raises(TodocError) as info:
        q.apply('create', request, queue_id=None, plan_hash='f' * 64)
    assert info.value.code == 'queue.request_conflict'
    q.start('build', 's1')               # the queue moved on; the old request still replays
    assert q.apply('create', request, queue_id=None, plan_hash=original)['replayed'] is True


def test_changed_payload_conflicts_before_replay(q):
    q.create()
    with pytest.raises(TodocError) as info:
        q.preview('create', q.request('create-1', draft(title='Другое'), 0), queue_id=None)
    assert info.value.code == 'queue.request_conflict'
    with pytest.raises(TodocError) as info:
        q.preview('create', q.request('create-2', draft(), 0), queue_id=None)
    assert info.value.code == 'queue.request_conflict'
    q.start('build', 's1')
    # A replay is found before the (now stale) expected_revision is checked.
    with pytest.raises(TodocError) as info:
        q.preview('step.status', q.request('s1', {'status': 'in_progress', 'expected_status': 'waiting'}, 1), 'build')
    assert info.value.code == 'queue.request_conflict'
    with pytest.raises(TodocError) as info:
        q.preview('step.status', q.request('s2', {'status': 'in_progress', 'expected_status': 'pending'}, 1), 'build')
    assert info.value.code == 'queue.plan_stale'


def test_history_gc_does_not_repeat_operation(q):
    from todoc.application.history import gc
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash
    q.apply('step.status', request, 'build', plan_hash=plan_hash)
    gc(q.root, purge_before='2999-01-01T00:00:00Z')
    events = len(q.events())
    replay = q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert replay['replayed'] and len(q.events()) == events
    assert len(next(n for n in q.value()['tree']['nodes'] if n['id'] == 'build')['execution']['attempts']) == 1


def test_receipt_size_limit_is_prewrite_error(q):
    q.create()
    config = q.root / '.todoc/dataset.json'
    dataset = json.loads(config.read_text(encoding='utf-8'))
    size = len((q.root / 'queues/demo.json').read_bytes())
    dataset.setdefault('limits', {})['max_file_bytes'] = size + 10
    config.write_text(json.dumps(dataset), encoding='utf-8')
    before = snapshot(q.root)
    with pytest.raises(TodocError) as info:
        q.preview('step.status', q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'}), 'build')
    assert info.value.code == 'queue.file_too_large' and snapshot(q.root) == before


def test_request_envelope_and_lookup_errors(q):
    for request, code in [({'request_id': 'x'}, 'queue.request_invalid'),
                          (q.request('x', {}, 0) | {'extra': 1}, 'queue.request_invalid')]:
        with pytest.raises(TodocError) as info:
            q.preview('create', request, queue_id=None)
        assert info.value.code == code
    with pytest.raises(TodocError) as info:
        q.preview('create', q.request('c', draft(), 0), queue_id='work_queue:other')
    assert info.value.code == 'queue.request_invalid'
    with pytest.raises(TodocError) as info:
        q.preview('edit', q.request('e', {'reason': 'x', 'ops': []}, 1), queue_id=None)
    assert info.value.code == 'queue.request_invalid'
    with pytest.raises(TodocError) as info:
        q.preview('edit', q.request('e', {'reason': 'x', 'ops': []}, 1))
    assert info.value.code == 'queue.not_found'
    with pytest.raises(TodocError) as info:
        q.preview('create', q.request('c', draft(path='queues/demo.txt'), 0), queue_id=None)
    assert info.value.code == 'queue.request_invalid'
    (q.root / 'queues').mkdir()
    (q.root / 'queues/taken.json').write_text('{}', encoding='utf-8')
    with pytest.raises(TodocError) as info:
        q.preview('create', q.request('c', draft(path='queues/taken.json'), 0), queue_id=None)
    assert info.value.code == 'queue.request_conflict'


def test_type_missing_and_shared_validation(q):
    import shutil
    q.create()
    assert q.preview('create', q.request('c2', draft(record_id='work_queue:custom', path='work/custom.json'), 0),
                     queue_id=None).path == 'work/custom.json'
    shutil.rmtree(q.root / '.todoc/entity_types/work_queue')
    with pytest.raises(TodocError) as info:
        q.preview('create', q.request('c3', draft(record_id='work_queue:x'), 0), queue_id=None)
    assert info.value.code == 'queue.type_missing'


def test_shared_validator_rejects_candidate(q, monkeypatch):
    q.create()
    original = DatasetContext.scan_and_validate

    def fake(self, scanned=None, **kwargs):
        result = original(self, scanned, **kwargs)
        if kwargs.get('overlay'):
            path = next(iter(kwargs['overlay']))
            result[4].append({'path': path, 'severity': 'error', 'code': 'record.schema_invalid', 'message': 'no'})
        return result

    monkeypatch.setattr(DatasetContext, 'scan_and_validate', fake)
    with pytest.raises(TodocError) as info:
        q.preview('step.status', q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'}), 'build')
    assert info.value.code == 'record.schema_invalid'


def test_plan_reports_advisory_and_conformance(q):
    flow = {'kind': 'file', 'path': 'proof.txt'}
    plan = q.preview('create', q.request('c', draft(), 0), queue_id=None)
    assert plan.diagnostics == ()
    q.create(based_on=[{'ref': {'kind': 'file', 'path': 'gone.txt'}, 'hash': 'sha256:' + '1' * 64}],
             conforms_to=[{'ref': flow, 'hash': 'sha256:' + '2' * 64, 'mandatory': True},
                          {'ref': {'kind': 'file', 'path': 'x.txt'}, 'hash': 'sha256:' + '3' * 64, 'mandatory': False}])
    plan = q.preview('step.status', q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'}), 'build')
    codes = [(d['code'], d['severity']) for d in plan.diagnostics]
    assert codes == [('queue.binding_missing', 'warning'), ('queue.conformance_unverified', 'error'),
                     ('queue.conformance_unverified', 'warning')]


def test_two_writers_one_revision_wins(q):
    q.create()
    first = q.request('w1', {'status': 'in_progress', 'expected_status': 'pending'})
    second = q.request('w2', {'status': 'cancelled', 'expected_status': 'pending',
                              'reason': {'code': 'dup', 'message': 'другой агент'}})
    h1, h2 = q.preview('step.status', first, 'build').plan_hash, q.preview('step.status', second, 'build').plan_hash
    q.apply('step.status', first, 'build', plan_hash=h1)
    with pytest.raises(TodocError) as info:
        q.apply('step.status', second, 'build', plan_hash=h2)
    assert info.value.code == 'queue.plan_stale' and q.value()['revision'] == 2


def test_concurrent_edit_between_plan_and_commit(q, monkeypatch):
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash
    original = source_commit.commit_sources

    def racing(ctx, changes, **kwargs):
        (q.root / changes[0].path).write_bytes(changes[0].before + b' ')
        return original(ctx, changes, **kwargs)

    monkeypatch.setattr(queues_module, 'commit_sources', racing)
    with pytest.raises(TodocError) as info:
        q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert info.value.code == 'queue.plan_stale'


def test_history_failure_rolls_back_queue(q, monkeypatch):
    from todoc.application import history
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash
    before = (q.root / 'queues/demo.json').read_bytes()
    events = len(q.events())

    def boom(*args, **kwargs):
        raise OSError('disk full')

    monkeypatch.setattr(history, '_record_event_locked', boom)
    with pytest.raises(QueueFailure) as info:
        q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert info.value.code == 'queue.history_failed' and info.value.result['committed'] is False
    assert (q.root / 'queues/demo.json').read_bytes() == before and len(q.events()) == events


def test_queue_rollback_failure_reports_paths(q, monkeypatch):
    from todoc.application import history
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash

    def foreign_edit_then_fail(*args, **kwargs):
        (q.root / 'queues/demo.json').write_text('{"foreign": true}', encoding='utf-8')
        raise OSError('append failed')

    monkeypatch.setattr(history, '_record_event_locked', foreign_edit_then_fail)
    with pytest.raises(QueueFailure) as info:
        q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert info.value.code == 'queue.rollback_failed' and info.value.exit_code == 6
    assert info.value.result['recovery_paths'] == ['queues/demo.json'] and info.value.result['applied'] is None
    assert (q.root / 'queues/demo.json').read_text(encoding='utf-8') == '{"foreign": true}'


def test_queue_postcommit_failure_and_replay(q, monkeypatch):
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash

    def broken(self, *args, **kwargs):
        raise OSError('index offline')

    with monkeypatch.context() as patch:
        patch.setattr(DatasetContext, 'rebuild_index', broken)
        with pytest.raises(QueueFailure) as info:
            q.apply('step.status', request, 'build', plan_hash=plan_hash)
    failure = info.value
    assert failure.code == 'queue.index_failed' and failure.exit_code == 6
    assert failure.result['committed'] is True and failure.result['index_published'] is False
    assert failure.result['next_action'] == {'argv': ['index', 'rebuild', '--root', str(q.root), '--apply'],
                                             'change_id': failure.result['change_id']}
    events = len(q.events())
    replay = q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert replay['replayed'] and replay['original_change_id'] == failure.result['change_id']
    assert len(q.events()) == events


def test_cancel_never_changes_task(q):
    (q.root / 'tasks').mkdir()
    task = q.root / 'tasks/side.json'
    task.write_text(json.dumps({'record_id': 'task:side', 'entity_type': 'task', 'title': 'Отдельная задача',
                                'status': 'in_progress'}), encoding='utf-8')
    nodes = [action('build', entry='normal'), {**action('side', entry='normal'), 'task_ref': {'record_id': 'task:side'}}]
    q.apply('create', q.request('create-1', {**draft(), 'tree': {'nodes': nodes, 'edges': []}}, 0), queue_id=None)
    q.start('build', 's1')
    before = task.read_bytes()
    q.apply('status', q.request('c1', {'status': 'cancelled', 'expected_status': 'in_progress',
                                       'confirmation': {'actor': HUMAN, 'reason': 'Не нужно'}}, actor=HUMAN))
    assert task.read_bytes() == before and q.value()['status'] == 'cancelled'


def test_create_replay_after_response_loss(q):
    request = q.request('create-1', draft(), 0)
    plan_hash = q.preview('create', request, queue_id=None).plan_hash
    first = q.apply('create', request, queue_id=None, plan_hash=plan_hash)
    assert first['committed'] and first['index_published'] and first['revision'] == 1
    assert first['change_id'] == queue_change_id(q.ctx().dataset_id, 'work_queue:demo', 'create-1',
                                                 q.value()['receipts'][0]['request_digest'])
    lost = q.apply('create', request, queue_id=None, plan_hash=plan_hash)
    assert lost['replayed'] and lost['original_change_id'] == first['change_id']
    assert [e['kind'] for e in q.events()].count('queue.create') == 1


def test_error_and_incident_commit_together(q):
    q.create()
    q.start('build', 's1')
    events = len(q.events())
    out = q.apply('step.status', q.request('f1', {'status': 'failed', 'expected_status': 'in_progress',
                                                  'attempt_id': q.attempt('build'), 'error': CLI_ERROR}), node_id='build')
    value = q.value()
    assert len(q.events()) == events + 1
    event = q.events()[-1]
    assert event['kind'] == 'queue.step.status' and event['metadata']['incident_id'] == out['result']['incident_id']
    assert event['metadata']['attempt_id'] == q.attempt('build')
    assert value['incidents'][0]['attempt_id'] == q.attempt('build')
    assert value['receipts'][-1]['result']['incident_id'] == value['incidents'][0]['incident_id']


def test_clock_regression_refused(q):
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash
    with pytest.raises(TodocError) as info:
        apply_queue_operation(q.ctx(), operation='step.status', queue_id='work_queue:demo', request=request,
                              if_plan_hash=plan_hash, node_id='build', clock=lambda: '2000-01-01T00:00:00Z')
    assert info.value.code == 'queue.precondition_failed'


def test_default_clock_and_final_validation(q, monkeypatch):
    stamp = queues_module._utc_now()
    assert len(stamp) == 20 and stamp.endswith('Z')
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash
    calls = []

    def second_call_fails(value, path):
        # Call 1 is the in-lock re-plan; call 2 validates the final bytes with real time.
        calls.append(value)
        return [{'code': 'queue.time_invalid', 'message': 'bad'}] if len(calls) == 2 else []

    monkeypatch.setattr(queues_module, 'validate_queue', second_call_fails)
    with pytest.raises(TodocError) as info:
        q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert info.value.code == 'queue.time_invalid' and len(calls) == 2
    assert calls[1]['receipts'][-1]['plan_hash'] == plan_hash and q.value()['revision'] == 1


def test_unmapped_conflict_is_reraised(q, monkeypatch):
    from todoc.errors import ConflictError
    q.create()
    request = q.request('s1', {'status': 'in_progress', 'expected_status': 'pending'})
    plan_hash = q.preview('step.status', request, 'build').plan_hash

    def busy(*args, **kwargs):
        raise ConflictError('busy', 'lock.busy')

    monkeypatch.setattr(queues_module, 'commit_sources', busy)
    with pytest.raises(TodocError) as info:
        q.apply('step.status', request, 'build', plan_hash=plan_hash)
    assert info.value.code == 'lock.busy'


def test_invalid_candidate_graph_is_refused_before_write(q):
    before = snapshot(q.root)
    cycle = {'nodes': [action('a', entry='normal'), action('b')],
             'edges': [{'id': 'ab', 'from': 'a', 'to': 'b', 'kind': 'requires'},
                       {'id': 'ba', 'from': 'b', 'to': 'a', 'kind': 'requires'}]}
    for tree, code in [(cycle, 'queue.graph_cycle'),
                       ({'nodes': [action('a', entry='normal'), action('a')], 'edges': []}, 'queue.duplicate_id')]:
        with pytest.raises(TodocError) as info:
            q.preview('create', q.request('c', draft(tree=tree), 0), queue_id=None)
        assert info.value.code == code
    assert snapshot(q.root) == before


def test_unsafe_create_path_has_queue_code(q):
    for path in ('../outside.json', '.todoc/queue.json'):
        with pytest.raises(TodocError) as info:
            q.preview('create', q.request('c', draft(path=path), 0), queue_id=None)
        assert info.value.code == 'queue.path_invalid'


def test_every_raised_queue_code_has_guidance():
    import re
    from pathlib import Path
    import todoc
    package = Path(todoc.__file__).parent
    guidance = json.loads((package / 'data/guidance/ru.json').read_text(encoding='utf-8'))
    source = ''.join((package / 'application' / name).read_text(encoding='utf-8') for name in
                     ('queues.py', 'queue_execution.py', 'queue_model.py', 'queue_bindings.py'))
    codes = {c for c in re.findall(r"['\"](queue\.[a-z_]+)['\"]", source) if not c.endswith('_')}
    codes |= {'queue.' + c for c in re.findall(r"emit\('([a-z_]+)'", source)}
    codes |= {'queue.' + kind + s for kind in ('binding_', 'reference_') for s in ('missing', 'changed', 'unsupported')}
    codes |= {'queue.' + c for c in ('write_failed', 'history_failed', 'rollback_failed', 'index_failed')}
    assert sorted(codes - set(guidance)) == []
