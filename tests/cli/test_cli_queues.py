"""CLI group ``todoc queues`` and the generic-write guard (queue plan T9, §4.9–4.10)."""
import json
import shutil
import sys

import pytest
from click.testing import CliRunner

from todoc import cli as cli_module
from todoc.application.queue_reads import QueueView, explain_next
from todoc.application.queues import QueueFailure, read_queue
from todoc.application.write_guard import (guard_source_changes, guard_text_write, refuse_owned_record,
                                           semantic_entity_type)
from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError
from todoc.service import DatasetContext

AGENT = {'kind': 'agent', 'id': 'worker-1'}
HUMAN = {'kind': 'human', 'id': 'owner'}
PROOF = {'kind': 'file', 'path': 'proof.txt'}
CLI_ERROR = {'source': 'cli', 'code': 'record.schema_invalid', 'exit_code': 3, 'message': 'схема',
             'effect_state': 'not_applied'}
QID = 'work_queue:demo'


def action(id, **extra):
    return {'id': id, 'type': 'action', 'prompt': 'Сделать ' + id,
            'props': {'required': True, 'acceptance': 'Есть evidence'}, **extra}


def draft(**extra):
    return {'record_id': QID, 'title': 'Демо', 'goal': 'Проверить',
            'tree': {'nodes': [action('build', entry='normal'), action('ship')],
                     'edges': [{'id': 'build-ship', 'from': 'build', 'to': 'ship', 'kind': 'requires'}]}, **extra}


class Q:
    """Drives the real argv: request file → preview → apply with the preview's hash."""

    def __init__(self, root, tmp_path):
        self.root, self.tmp, self.n = root, tmp_path, 0
        (root / 'proof.txt').write_text('proof', encoding='utf-8')

    def run(self, *args):
        return CliRunner().invoke(cli, ['--root', str(self.root), *args])

    def ok(self, *args):
        result = self.run(*args)
        assert result.exit_code == 0, (result.output, result.exception)
        return json.loads(result.output)

    def code(self, *args):
        result = self.run(*args)
        assert result.exit_code != 0, result.output
        if isinstance(result.exception, TodocError):
            return result.exception.code
        return json.loads(result.output)['diagnostics'][0]['code']

    def value(self):
        return read_queue(DatasetContext(self.root), QID)[0]

    def request_file(self, payload, actor=AGENT, revision=None, request_id=None):
        self.n += 1
        if revision is None:
            try:
                revision = self.value()['revision']
            except TodocError:
                revision = 0
        path = self.tmp / f'request-{self.n}.json'
        path.write_text(json.dumps({'request_id': request_id or f'r{self.n}', 'actor': actor,
                                    'expected_revision': revision, 'payload': payload}), encoding='utf-8')
        return str(path)

    def mutate(self, argv, payload, actor=AGENT, **kw):
        request = self.request_file(payload, actor, **kw)
        preview = self.ok(*argv, '--input-file', request)
        action_argv = preview['next_actions'][0]['argv']
        assert action_argv[:3] == ['todoc', '--root', str(self.root)]
        applied = self.ok(*action_argv[3:])          # argv roundtrip: next_actions are runnable as is
        assert applied['data']['result']['applied'] is True
        return applied['data']['result'], request

    def create(self, **extra):
        return self.mutate(['queues', 'create'], draft(**extra), revision=0)[0]

    def step(self, node, status, actor=AGENT, **payload):
        value = self.value()
        execution = next(n for n in value['tree']['nodes'] if n['id'] == node)['execution']
        body = {'status': status, 'expected_status': execution['status'], **payload}
        if execution['attempts'] and execution['attempts'][-1]['outcome'] == 'in_progress':
            body.setdefault('attempt_id', execution['attempts'][-1]['attempt_id'])
        return self.mutate(['queues', 'steps', 'status', '--queue', QID, '--id', node, '--set', status], body,
                           actor)[0]

    def items(self, *args):
        return self.ok(*args)['data']['result']['items']


@pytest.fixture()
def q(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    root = tmp_path / 'kb'
    root.mkdir()
    init_dataset(root, dataset_id='dataset-queues')
    return Q(root, tmp_path)


def _main(monkeypatch, capsys, argv):
    monkeypatch.setattr(sys, 'argv', ['todoc', *argv])
    with pytest.raises(SystemExit) as info:
        cli_module.main()
        raise SystemExit(0)
    return info.value.code, capsys.readouterr().out


# --- argv, preview/apply, roundtrip ---------------------------------------------


def test_queue_argv_roundtrip(q):
    created = q.create()
    assert created['revision'] == 1 and created['path'] == 'queues/demo.json' and 'index' not in created
    assert q.items('queues', 'list')[0]['record_id'] == QID
    read = q.ok('queues', 'read', '--id', QID)['data']['result']
    assert read['queue']['ready_count'] == 1 and 'receipts' not in read['queue'] and read['complete']
    assert [row['id'] for row in q.items('queues', 'next', '--id', QID)] == ['build']
    started = q.step('build', 'in_progress')
    assert started['result']['attempt_id']
    assert q.items('queues', 'steps', 'list', '--queue', QID, '--actor', 'worker-1')[0]['id'] == 'build'
    q.step('build', 'done', result={'summary': 'готово', 'evidence_refs': [PROOF]})
    q.step('ship', 'in_progress')
    q.step('ship', 'done', result={'summary': 'готово', 'evidence_refs': [PROOF]})
    status = q.ok('queues', 'status', '--id', QID)['data']['result']
    assert status['can_finish'] and status['path'] == 'queues/demo.json' and 'steps' not in status
    q.mutate(['queues', 'status', '--id', QID, '--set', 'done'], {'expected_status': 'in_progress',
             'confirmation': {'actor': HUMAN, 'reason': 'Готово'}}, HUMAN)
    assert q.value()['status'] == 'done'
    (q.root / 'other.md').write_text('---\ntitle: Other\n---\n\n# Other\n', encoding='utf-8')
    q.ok('sync', 'other.md', '--apply')                          # foreign events stay out of queue history
    kinds = [row['kind'] for row in q.items('queues', 'history', '--id', QID)]
    assert kinds[0] == 'queue.create' and kinds[-1] == 'queue.status' and kinds.count('queue.step.status') == 4
    assert q.items('queues', 'history', '--id', QID, '--step', 'ship')[0]['node_id'] == 'ship'
    assert q.items('queues', 'list', '--status', 'done')[0]['status'] == 'done'
    assert q.items('queues', 'list', '--status', 'open') == []
    assert q.ok('queues', 'validate', '--id', QID)['data']['result']['valid'] is True


def test_edit_retry_decide_report_commands(q):
    q.create()
    q.step('build', 'in_progress')
    failed = q.step('build', 'failed', error=CLI_ERROR)
    incident = failed['result']['incident_id']
    empty = q.ok('queues', 'next', '--id', QID)['data']
    assert empty['result']['items'] == [] and empty['meta']['empty_reason']['reason'] == 'awaiting_user'
    assert empty['meta']['empty_reason']['incidents'][0]['incident_id'] == incident
    read = q.ok('queues', 'read', '--id', QID)['data']['result']['queue']
    assert read['open_incidents'][0]['incident_id'] == incident
    q.mutate(['queues', 'steps', 'decide', '--queue', QID, '--id', 'build'],
             {'incident_id': incident, 'decision': 'stop', 'reason': 'Остановить'}, HUMAN)
    q.mutate(['queues', 'steps', 'retry', '--queue', QID, '--id', 'build'],
             {'expected_status': 'failed', 'reason': 'Повторить'}, HUMAN)
    q.mutate(['queues', 'edit', '--id', QID], {'reason': 'Ещё этап', 'ops': [
        {'op': 'add_node', 'node': action('docs', entry='normal')}]}, HUMAN)
    assert [row['id'] for row in q.items('queues', 'next', '--id', QID)] == ['build', 'docs']
    q.step('docs', 'in_progress')
    attempt = q.value()['tree']['nodes'][-1]['execution']['attempts'][-1]['attempt_id']
    q.mutate(['queues', 'status', '--id', QID, '--set', 'paused'], {'expected_status': 'in_progress',
                                                                     'reason': {'code': 'wait', 'message': 'Пауза'}},
             HUMAN)
    assert q.ok('queues', 'next', '--id', QID)['data']['meta']['empty_reason']['reason'] == 'paused'
    q.mutate(['queues', 'steps', 'report', '--queue', QID, '--id', 'docs'],
             {'attempt_id': attempt, 'observed_at': '2999-01-01T00:00:00Z',
              'result': {'summary': 'поздно', 'evidence_refs': [PROOF]}})
    steps = q.ok('queues', 'steps', 'read', '--queue', QID, '--id', 'docs', '--fields', 'id,attempts,last_attempt',
                 '--budget', '1')['data']['result']
    assert len(steps['step']['attempts']) == 1 and steps['step']['last_attempt']['attempt_id'] == attempt
    build = q.ok('queues', 'steps', 'read', '--queue', QID, '--id', 'build')['data']['result']['step']
    assert build['attempt_count'] == 1 and build['incidents'][0]['status'] == 'resolved' and 'attempts' not in build


def test_replay_requires_hash_and_reports_replayed(q):
    q.create()
    request = q.request_file({'status': 'in_progress', 'expected_status': 'pending'})
    argv = ['queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--set', 'in_progress',
            '--input-file', request]
    plan_hash = q.ok(*argv)['data']['result']['plan_hash']
    assert q.code(*argv, '--apply') == 'usage.error'                 # --apply never without --if-hash
    q.ok(*argv, '--apply', '--if-hash', plan_hash)
    replay = q.ok(*argv, '--apply', '--if-hash', plan_hash)
    assert replay['data']['result']['replayed'] is True
    assert replay['next_actions'][0]['argv'][-2:] == ['index', 'status']
    assert q.code(*argv, '--apply', '--if-plan-hash', 'sha256:other') == 'queue.request_conflict'


def test_mutation_usage_and_request_errors(q, tmp_path):
    q.create()
    assert q.code('queues', 'status', '--id', QID, '--set', 'paused') == 'usage.error'
    assert q.code('queues', 'status', '--id', QID, '--input-file', 'x.json') == 'usage.error'
    assert q.code('queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--apply') == 'usage.error'
    assert q.code('queues', 'create', '--preview', '--apply', '--input-file', 'x') == 'usage.error'
    assert q.code('queues', 'create', '--input-file', str(tmp_path / 'missing.json')) == 'queue.request_invalid'
    (tmp_path / 'list.json').write_text('[]', encoding='utf-8')
    assert q.code('queues', 'create', '--input-file', str(tmp_path / 'list.json')) == 'queue.request_invalid'
    mismatch = q.request_file({'status': 'done', 'expected_status': 'open'})
    assert q.code('queues', 'status', '--id', QID, '--set', 'paused', '--input-file', mismatch) == 'queue.request_invalid'
    request = q.request_file({'status': 'in_progress', 'expected_status': 'pending'})
    argv = ['queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--set', 'in_progress',
            '--input-file', request]
    assert q.code(*argv, '--if-hash', 'stale') == 'queue.plan_stale'
    assert q.code('queues', 'steps', 'read', '--queue', QID, '--id', 'nope') == 'queue.not_found'
    assert q.code('queues', 'read', '--id', 'work_queue:missing') == 'queue.not_found'
    assert q.code('queues', 'read', '--id', QID, '--fields', 'secret') == 'fields.unknown'


def test_invalid_queue_mutation_does_not_route(q):
    q.create()
    path = q.root / 'queues/demo.json'
    value = json.loads(path.read_text(encoding='utf-8'))
    value['tree']['nodes'][0]['execution']['status'] = 'done'      # done without an attempt: invariant broken
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    before = path.read_bytes()
    request = q.request_file({'status': 'in_progress', 'expected_status': 'pending'}, revision=1)
    code = q.code('queues', 'steps', 'status', '--queue', QID, '--id', 'ship', '--set', 'in_progress',
                  '--input-file', request)
    assert code.startswith('queue.') and path.read_bytes() == before
    assert q.code('queues', 'next', '--id', QID).startswith('queue.')
    report = q.run('queues', 'validate', '--id', QID)
    assert report.exit_code == 3 and json.loads(report.output)['data']['result']['valid'] is False


def test_queue_failure_envelopes(q, monkeypatch):
    q.create()
    request = q.request_file({'status': 'in_progress', 'expected_status': 'pending'})
    argv = ['queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--set', 'in_progress',
            '--input-file', request]
    plan_hash = q.ok(*argv)['data']['result']['plan_hash']
    for result, purpose in (({'committed': True, 'next_action': {}}, 'index'),
                            ({'committed': False, 'recovery_required': True, 'queue_id': QID}, 'queues'),
                            ({'committed': False}, None)):
        def boom(*args, _result=result, **kwargs):
            raise QueueFailure('queue.index_failed', dict(_result), 'boom')
        monkeypatch.setattr(cli_module, 'apply_queue_operation', boom)
        out = q.run(*argv, '--apply', '--if-hash', plan_hash)
        payload = json.loads(out.output)
        assert out.exit_code == 6 and payload['ok'] is False and 'next_action' not in payload['data']['result']
        actions = payload['next_actions']
        assert (actions[0]['argv'][3] if actions else None) == purpose


def test_json_table_markdown_success_failure_partial(q, monkeypatch, capsys):
    q.create()
    for output in ('json', 'table', 'markdown'):
        ok = q.run('queues', 'read', '--id', QID, '--output', output)
        assert ok.exit_code == 0 and 'work_queue:demo' in ok.output
        code, text = _main(monkeypatch, capsys, ['--root', str(q.root), 'queues', 'read', '--id', 'work_queue:x',
                                                 '--output', output])
        assert code == 3 and 'queue.not_found' in text
    request = q.request_file({'status': 'in_progress', 'expected_status': 'pending'})
    argv = ['queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--set', 'in_progress',
            '--input-file', request]
    plan_hash = q.ok(*argv)['data']['result']['plan_hash']
    monkeypatch.setattr(cli_module, 'apply_queue_operation', lambda *a, **k: (_ for _ in ()).throw(
        QueueFailure('queue.index_failed', {'committed': True}, 'index')))
    for output in ('json', 'table', 'markdown'):
        partial = q.run(*argv, '--apply', '--if-hash', plan_hash, '--output', output)
        assert partial.exit_code == 6 and 'queue.index_failed' in partial.output


def test_collection_cursor_binds_source_snapshot(q):
    q.create()
    q.mutate(['queues', 'edit', '--id', QID], {'reason': 'Больше', 'ops': [
        {'op': 'add_node', 'node': action(f'n{i}', entry='normal')} for i in range(3)]}, HUMAN)
    first = q.ok('queues', 'steps', 'list', '--queue', QID, '--limit', '2')['data']['meta']
    assert first['truncated'] and first['next_cursor']
    second = q.ok('queues', 'steps', 'list', '--queue', QID, '--limit', '2', '--cursor', first['next_cursor'])
    assert second['data']['meta']['returned'] == 2
    page = q.ok('queues', 'next', '--id', QID, '--limit', '1')['data']['meta']['next_cursor']
    q.step('n0', 'in_progress')                                       # source changes between pages
    assert q.code('queues', 'steps', 'list', '--queue', QID, '--limit', '2', '--cursor',
                  first['next_cursor']) == 'cursor.invalid'
    assert q.code('queues', 'next', '--id', QID, '--limit', '1', '--cursor', page) == 'cursor.invalid'
    hist = q.ok('queues', 'history', '--id', QID, '--limit', '1')['data']['meta']['next_cursor']
    q.step('n1', 'in_progress')
    assert q.code('queues', 'history', '--id', QID, '--limit', '1', '--cursor', hist) == 'cursor.invalid'
    listed = q.ok('queues', 'list', '--limit', '1')['data']
    assert listed['meta']['complete'] and listed['meta']['scope']['dataset_id'] == 'dataset-queues'


def test_next_readonly(q):
    q.create()
    index = q.root / '.todoc'
    before = {p: p.read_bytes() for p in index.rglob('*') if p.is_file()}
    source = (q.root / 'queues/demo.json').read_bytes()
    for argv in (('queues', 'next', '--id', QID), ('queues', 'read', '--id', QID), ('queues', 'status', '--id', QID),
                 ('queues', 'validate', '--id', QID), ('queues', 'list'), ('queues', 'history', '--id', QID),
                 ('queues', 'steps', 'list', '--queue', QID), ('queues', 'steps', 'status', '--queue', QID,
                                                               '--id', 'ship')):
        q.ok(*argv)
    after = {p: p.read_bytes() for p in index.rglob('*') if p.is_file()}
    assert after == before and (q.root / 'queues/demo.json').read_bytes() == source


def test_read_fields_budget_and_filters(q):
    q.create()
    q.step('build', 'in_progress', actor={'kind': 'agent', 'id': 'worker-2'})
    read = q.ok('queues', 'read', '--id', QID, '--fields', 'receipts,steps,incidents', '--budget', '1')['data']['result']
    assert read['complete'] is False and read['truncated_fields'] == ['receipts', 'steps']
    assert set(read['queue']) == {'record_id', 'receipts', 'steps', 'incidents'} and len(read['queue']['receipts']) == 1
    slim = q.ok('queues', 'read', '--id', QID, '--exclude-fields', 'bindings,conformance')['data']['result']
    assert 'bindings' not in slim['queue'] and 'goal' in slim['queue']
    rows = q.items('queues', 'steps', 'list', '--queue', QID, '--status', 'in_progress', '--fields', 'blockers')
    assert rows == [{'id': 'build', 'blockers': [{'code': 'queue.step_not_pending', 'node_id': 'build',
                                                'status': 'in_progress'}]}]
    assert q.items('queues', 'steps', 'list', '--queue', QID, '--exclude-fields', 'actor')[1].get('actor') is None
    assert q.items('queues', 'list', '--actor', 'worker-1')[0]['record_id'] == QID
    assert q.items('queues', 'list', '--actor', 'worker-2')[0]['record_id'] == QID   # attempt actor
    assert q.items('queues', 'list', '--actor', 'nobody') == []
    assert q.items('queues', 'list', '--within', 'queues')[0]['record_id'] == QID
    assert q.items('queues', 'list', '--within', 'other') == []
    status = q.ok('queues', 'steps', 'status', '--queue', QID, '--id', 'build')['data']['result']['step']
    assert status['effective_status'] == 'in_progress' and status['last_attempt']['actor']['id'] == 'worker-2'
    assert q.code('queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--input-file', 'x') == 'usage.error'


def test_list_reports_invalid_queue_rows(q):
    q.create()
    other = q.root / 'queues/broken.json'
    value = q.value()
    value.update(record_id='work_queue:broken', revision=0)
    other.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    rows = q.items('queues', 'list')
    assert [row.get('invalid') for row in rows] == ['queue.schema_invalid', None]
    assert [row['record_id'] for row in q.items('queues', 'list', '--actor', 'worker-1')] == [QID]


def test_types_install_preview_apply_and_failure(q, monkeypatch):
    preview = q.ok('queues', 'types', 'install')
    assert preview['data']['result']['already_installed'] is True and preview['next_actions'] == []
    shutil.rmtree(q.root / '.todoc/entity_types/work_queue')
    preview = q.ok('queues', 'types', 'install', '--preview')
    plan_hash = preview['data']['result']['plan_hash']
    assert preview['data']['result']['files'] and preview['next_actions'][0]['argv'][-1] == plan_hash
    assert q.code('queues', 'types', 'install', '--if-hash', 'stale') == 'queue.plan_stale'
    assert q.code('queues', 'types', 'install', '--apply') == 'usage.error'
    applied = q.ok('queues', 'types', 'install', '--apply', '--if-hash', plan_hash)['data']['result']
    assert applied['committed'] and 'index' not in applied
    monkeypatch.setattr(cli_module, 'apply_queue_type_install', lambda *a, **k: (_ for _ in ()).throw(
        QueueFailure('queue.install_failed', {'committed': False}, 'boom')))
    assert q.run('queues', 'types', 'install', '--apply', '--if-hash', plan_hash).exit_code == 6


def test_validate_reports_bindings_and_conformance(q):
    bindings = dict(based_on=[{'ref': {'kind': 'file', 'path': 'gone.md'}, 'hash': 'sha256:' + '1' * 64}],
                    conforms_to=[{'ref': {'kind': 'file', 'path': 'gone.md'}, 'hash': 'sha256:' + '2' * 64,
                                  'mandatory': True}])
    preview = q.ok('queues', 'create', '--input-file', q.request_file(draft(**bindings), revision=0))
    found = {d['code']: d.get('reason') for d in preview['data']['result']['diagnostics']}
    assert found == {'queue.binding_missing': None, 'queue.conformance_unverified': 'reference_missing'}
    q.create(based_on=[{'ref': {'kind': 'file', 'path': 'gone.md'}, 'hash': 'sha256:' + '1' * 64}],
             conforms_to=[{'ref': {'kind': 'file', 'path': 'gone.md'}, 'hash': 'sha256:' + '2' * 64,
                           'mandatory': True}])
    report = q.run('queues', 'validate', '--id', QID)
    payload = json.loads(report.output)
    codes = {d['code']: d['severity'] for d in payload['diagnostics']}
    assert report.exit_code == 0 and payload['data']['result']['valid'] is True
    assert codes['queue.binding_missing'] == 'warning' and codes['queue.conformance_unverified'] == 'warning'


def test_explain_next_reasons():
    def view(status='in_progress', incidents=(), steps=(), can_finish=False, ready=0):
        value = {'record_id': QID, 'status': status, 'status_reason': None, 'incidents': list(incidents)}
        state = {'ready_count': ready, 'steps': list(steps), 'can_finish': can_finish,
                 'finish_blockers': [{'code': 'queue.required_incomplete'}]}
        return QueueView(value, 'q.json', {}, state, 'fp')

    def row(state, blockers=()):
        return {'id': 'a', 'effective_status': state, 'activation': 'active', 'reason': None,
                'blockers': list(blockers)}
    assert explain_next(view(ready=1)) is None
    assert explain_next(view('cancelled'))['reason'] == 'terminal'
    assert explain_next(view(incidents=[{'incident_id': 'i', 'node_id': 'a', 'status': 'awaiting_retry'}])) == {
        'reason': 'awaiting_retry', 'incidents': [{'incident_id': 'i', 'node_id': 'a'}]}
    for state in ('in_progress', 'waiting', 'blocked'):
        assert explain_next(view(steps=[row(state)]))['reason'] == state
    branch = {'code': 'queue.branch_unresolved', 'node_id': 'b', 'source_id': 'ask'}
    assert explain_next(view(steps=[row('pending', [branch, {'code': 'queue.branch_unresolved'}])]))['blockers'] == [
        branch]
    assert explain_next(view(can_finish=True))['reason'] == 'can_finish'
    assert explain_next(view())['reason'] == 'blocked_by_conditions'


# --- generic routes cannot bypass the semantic CLI (§4.10) ----------------------


def test_generic_record_routes_cannot_bypass_transition(q, tmp_path):
    q.create()
    path = q.root / 'queues/demo.json'
    before = path.read_bytes()
    patch = tmp_path / 'patch.json'
    patch.write_text(json.dumps({'metadata': [{'op': 'set', 'path': '/title', 'value': 'Взлом'}]}), encoding='utf-8')
    assert q.code('records', 'edit', '--id', QID, '--patch-file', str(patch)) == 'queue.semantic_write_required'
    assert q.code('records', 'status', '--id', QID, '--set', 'done') == 'queue.semantic_write_required'
    assert q.ok('records', 'status', '--id', QID)['data']['result']['status'] == 'open'   # reads stay allowed
    record = tmp_path / 'new.json'
    record.write_text(json.dumps({**draft(record_id='work_queue:other'), 'entity_type': 'work_queue'}), encoding='utf-8')
    assert q.code('records', 'create', '--entity-type', 'work_queue', '--input-file',
                  str(record)) == 'queue.semantic_write_required'
    assert path.read_bytes() == before and not (q.root / 'queues/other.json').exists()


def _docs_edit(q, tmp_path, doc_id, line, text):
    patch = tmp_path / 'line.json'
    patch.write_text(json.dumps({'ops': [{'line': line, 'text': text}]}), encoding='utf-8')
    return q.run('docs', 'edit', '--id', doc_id, '--patch-file', str(patch), '--apply')


def test_docs_json_edit_cannot_bypass(q, tmp_path):
    q.create()
    path = q.root / 'queues/demo.json'
    before = path.read_bytes()
    lines = before.decode('utf-8').splitlines()
    number = next(i for i, line in enumerate(lines, 1) if '"title"' in line)
    result = _docs_edit(q, tmp_path, 'doc:queues/demo.json', number, '  "title": "Взлом",')
    assert result.exception.code == 'queue.semantic_write_required' and path.read_bytes() == before


def test_entity_type_change_cannot_bypass(q, tmp_path):
    q.create()
    path = q.root / 'queues/demo.json'
    lines = path.read_text(encoding='utf-8').splitlines()
    number = next(i for i, line in enumerate(lines, 1) if '"entity_type"' in line)
    out = _docs_edit(q, tmp_path, 'doc:queues/demo.json', number, '  "entity_type": "note",')
    assert out.exception.code == 'queue.semantic_write_required'                     # out of work_queue
    (q.root / 'notes').mkdir()
    plain = q.root / 'notes/plain.json'
    plain.write_text('{\n  "record_id": "note:plain",\n  "entity_type": "note",\n  "title": "N"\n}\n', encoding='utf-8')
    q.ok('sync', 'notes/plain.json', '--apply')
    into = _docs_edit(q, tmp_path, 'doc:notes/plain.json', 3, '  "entity_type": "work_queue",')
    assert into.exception.code == 'queue.semantic_write_required'                    # into work_queue
    assert '"note"' in plain.read_text(encoding='utf-8')


def test_queue_delete_revert_guidance(q):
    q.create()
    q.step('build', 'in_progress')
    rev = q.items('queues', 'history', '--id', QID)[-1]['rev']
    result = q.run('revert', rev, '--path', 'queues/demo.json')
    assert result.exception.code == 'queue.semantic_write_required'
    assert 'queues history' in result.exception.message
    with pytest.raises(TodocError) as info:
        guard_source_changes([('queues/demo.json', (q.root / 'queues/demo.json').read_bytes(), None)], route='move')
    assert 'cancelled' in info.value.message
    guidance = json.loads((cli_module.Path(cli_module.__file__).parent / 'data/guidance/ru.json').read_text('utf-8'))
    assert 'cancelled' in guidance['queue.semantic_write_required']


def test_guard_unit_cases(q):
    q.create()
    data = (q.root / 'queues/demo.json').read_bytes()
    assert semantic_entity_type('a.md', data) is None and semantic_entity_type('a.json', None) is None
    assert semantic_entity_type('a.json', b'{bad') is None and semantic_entity_type('a.json', b'[1]') is None
    assert semantic_entity_type('a.json', data) == 'work_queue'
    guard_source_changes([('a.json', data, None), ('b.json', None, data)], route='move')        # pure move
    guard_source_changes([('a.json', data, data)], route='edit')                                   # no change
    guard_source_changes([('a.json', data, data + b' ')], route='queue.edit', owner='work_queue')  # owner
    guard_text_write('a.md', b'x', 'y', route='fix')
    with pytest.raises(TodocError) as info:
        guard_text_write('a.json', data, data.replace(b'Demo', b'X') + b'\n', route='change.apply')
    assert info.value.code == 'queue.semantic_write_required'
    with pytest.raises(TodocError):
        guard_source_changes([('h.json', data, data + b'\n')], route='doc.move.revert')
    refuse_owned_record('note', 'note:x', route='edit')
    with pytest.raises(TodocError):
        refuse_owned_record('work_queue', QID, route='delete')


def test_move_keeps_queue_bytes(q):
    from todoc.application.move import commit_files, MoveFile
    q.create()
    data = (q.root / 'queues/demo.json').read_bytes()
    ctx = DatasetContext(q.root)
    files = (MoveFile('queues/demo.json', data, None), MoveFile('archive/demo.json', None, data))
    commit_files(ctx, files, kind='doc.move', change_id='move:test')
    assert (q.root / 'archive/demo.json').read_bytes() == data
    changed = (MoveFile('archive/demo.json', data, None), MoveFile('queues/demo.json', None, data + b'\n'))
    with pytest.raises(TodocError) as info:
        commit_files(DatasetContext(q.root), changed, kind='doc.move', change_id='move:test2')
    assert info.value.code == 'queue.semantic_write_required'


def test_sync_reports_invalid_external_state(q):
    q.create()
    path = q.root / 'queues/demo.json'
    value = json.loads(path.read_text(encoding='utf-8'))
    value['revision'] = 0
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    edited = path.read_bytes()
    out = q.run('sync', 'queues/demo.json', '--apply')
    payload = json.loads(out.output)
    assert out.exit_code == 3 and 'queue.schema_invalid' in {d['code'] for d in payload['diagnostics']}
    assert path.read_bytes() == edited                                  # no rollback of the editor's change
    history = q.items('queues', 'history', '--id', QID)                # readable on an invalid snapshot
    assert history[-1]['kind'] == 'record.sync' and history[-1]['semantic'] is False
    assert q.code('queues', 'read', '--id', QID) == 'queue.schema_invalid'


def test_guidance_for_every_queue_code():
    import re
    from pathlib import Path
    import todoc
    package = Path(todoc.__file__).parent
    guidance = json.loads((package / 'data/guidance/ru.json').read_text(encoding='utf-8'))
    names = ('queues.py', 'queue_execution.py', 'queue_model.py', 'queue_bindings.py', 'queue_reads.py',
             'write_guard.py')
    source = ''.join((package / 'application' / name).read_text(encoding='utf-8') for name in names)
    source += (package / 'cli.py').read_text(encoding='utf-8')
    codes = {c for c in re.findall(r"['\"](queue\.[a-z_]+)['\"]", source) if not c.endswith('_')}
    codes |= {'queue.' + kind + s for kind in ('binding_', 'reference_') for s in ('missing', 'changed', 'unsupported')}
    codes |= {'queue.' + c for c in ('write_failed', 'history_failed', 'rollback_failed', 'index_failed')}
    assert 'queue.semantic_write_required' in codes
    assert sorted(codes - set(guidance)) == []
    assert all(isinstance(guidance[code], str) and guidance[code] for code in codes)

