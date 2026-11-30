"""Work queue end to end through the real CLI (queue plan T11, acceptance §1).

The lifecycle test runs every step as a separate ``python -m todoc`` process: no
state survives between calls except the dataset files, as in a new agent session.
The scenario tests use the in-process runner for speed; the contract is the same.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.errors import TodocError
from todoc.service import DatasetContext

SRC = str(Path(__file__).resolve().parents[2] / 'src')
QID = 'work_queue:release'
AGENT = {'kind': 'agent', 'id': 'builder', 'session_id': 's-1'}
WORKER = {'kind': 'agent', 'id': 'fixer', 'session_id': 's-2'}
HUMAN = {'kind': 'human', 'id': 'owner'}
PROOF = {'kind': 'file', 'path': 'proof.txt'}
SCHEMA_ERROR = {'source': 'cli', 'code': 'record.schema_invalid', 'exit_code': 3, 'message': 'схема',
                'effect_state': 'not_applied'}
TIMEOUT = {'source': 'external', 'code': 'timeout', 'message': 'обрыв', 'effect_state': 'not_applied'}


def action(id, **extra):
    return {'id': id, 'type': 'action', 'prompt': 'Сделать ' + id,
            'props': {'required': True, 'acceptance': 'Есть evidence'}, **extra}


def edge(id, source, target, kind='requires'):
    return {'id': id, 'from': source, 'to': target, 'kind': kind}


class Driver:
    """One CLI call per step; ``process=True`` starts a new interpreter every time."""

    def __init__(self, root: Path, tmp: Path, *, process: bool = False):
        self.root, self.tmp, self.process, self.n = root, tmp, process, 0
        (root / 'proof.txt').write_text('proof', encoding='utf-8')

    def call(self, *argv: str) -> tuple[int, dict, str | None]:
        args = ['--root', str(self.root), *argv]
        if self.process:
            env = dict(os.environ, PYTHONPATH=SRC, TODOC_SESSION_ID=f'session-{self.n}')
            done = subprocess.run([sys.executable, '-m', 'todoc', *args], capture_output=True, text=True, env=env,
                                  timeout=120, stdin=subprocess.DEVNULL)
            payload = json.loads(done.stdout)
            code = done.returncode
        else:
            result = CliRunner().invoke(cli, args)
            if isinstance(result.exception, TodocError):
                return result.exception.exit_code, {}, result.exception.code
            payload, code = json.loads(result.output), result.exit_code
        first = payload['diagnostics'][0]['code'] if payload.get('diagnostics') and code else None
        return code, payload, first

    def ok(self, *argv: str) -> dict:
        code, payload, first = self.call(*argv)
        assert code == 0, (argv, first, payload)
        return payload

    def value(self) -> dict:
        return json.loads((self.root / 'queues' / 'release.json').read_text(encoding='utf-8'))

    def revision(self) -> int:
        return self.ok('queues', 'read', '--id', QID, '--fields', 'revision')['data']['result']['queue']['revision']

    def request(self, payload: dict, actor: dict, revision: int | None = None) -> str:
        self.n += 1
        path = self.tmp / f'request-{self.n}.json'
        path.write_text(json.dumps({'request_id': f'req-{self.n}', 'actor': actor,
                                    'expected_revision': self.revision() if revision is None else revision,
                                    'payload': payload}, ensure_ascii=False), encoding='utf-8')
        return str(path)

    def preview(self, argv: list[str], payload: dict, actor: dict = AGENT, revision: int | None = None):
        return self.call(*argv, '--input-file', self.request(payload, actor, revision))

    def mutate(self, argv: list[str], payload: dict, actor: dict = AGENT, revision: int | None = None) -> dict:
        code, preview, first = self.preview(argv, payload, actor, revision)
        assert code == 0, (argv, first, preview)
        applied = self.ok(*preview['next_actions'][0]['argv'][3:])
        return applied['data']['result']

    def refused(self, argv: list[str], payload: dict, actor: dict = AGENT) -> str:
        code, _payload, first = self.preview(argv, payload, actor)
        assert code != 0
        return first

    def create(self, nodes, edges, **extra) -> dict:
        draft = {'record_id': QID, 'title': 'Выпуск', 'goal': 'Выпустить заметки', 'tree': {'nodes': nodes,
                                                                                         'edges': edges}, **extra}
        return self.mutate(['queues', 'create'], draft, revision=0)

    def step(self, node: str, status: str, actor: dict = AGENT, **payload) -> dict:
        execution = next(n for n in self.value()['tree']['nodes'] if n['id'] == node)['execution']
        body = {'status': status, 'expected_status': execution['status'], **payload}
        if execution['attempts'] and execution['attempts'][-1]['outcome'] == 'in_progress':
            body.setdefault('attempt_id', execution['attempts'][-1]['attempt_id'])
        return self.mutate(['queues', 'steps', 'status', '--queue', QID, '--id', node, '--set', status], body, actor)

    def done(self, node: str, actor: dict = AGENT, **result) -> dict:
        return self.step(node, 'done', actor, result={'summary': 'готово', 'evidence_refs': [PROOF], **result})

    def run(self, node: str, actor: dict = AGENT) -> None:
        self.step(node, 'in_progress', actor)
        self.done(node, actor)

    def decide(self, node: str, incident: str, decision: str, actor: dict = AGENT, **extra) -> dict:
        return self.mutate(['queues', 'steps', 'decide', '--queue', QID, '--id', node],
                           {'incident_id': incident, 'decision': decision, 'reason': 'Решение', **extra}, actor)

    def next(self) -> tuple[list[str], dict | None]:
        data = self.ok('queues', 'next', '--id', QID)['data']
        return [row['id'] for row in data['result']['items']], data['meta']['empty_reason']

    def status(self) -> dict:
        return self.ok('queues', 'status', '--id', QID)['data']['result']

    def node(self, node_id: str) -> dict:
        return next(n for n in self.value()['tree']['nodes'] if n['id'] == node_id)

    def close(self, actor: dict = HUMAN) -> dict:
        return self.mutate(['queues', 'status', '--id', QID, '--set', 'done'],
                           {'expected_status': 'in_progress', 'confirmation': {'actor': HUMAN, 'reason': 'Проверено'}},
                           actor)


def _dataset(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    root = tmp_path / 'kb'
    root.mkdir()
    init_dataset(root, dataset_id='dataset-lifecycle')
    return root


@pytest.fixture()
def q(tmp_path, monkeypatch) -> Driver:
    return Driver(_dataset(tmp_path, monkeypatch), tmp_path)


def test_queue_lifecycle_new_session(tmp_path, monkeypatch):
    q = Driver(_dataset(tmp_path, monkeypatch), tmp_path, process=True)
    shutil.rmtree(q.root / '.todoc' / 'entity_types' / 'work_queue')
    install = q.ok('queues', 'types', 'install')
    q.ok(*install['next_actions'][0]['argv'][3:])
    policy = {'rules': [{'id': 'schema', 'match': {'source': 'cli', 'code': 'record.schema_invalid'},
                         'action': {'kind': 'route', 'target': 'fix'}}]}
    question = {'id': 'ask', 'type': 'question', 'mode': 'ask_user', 'prompt': 'Какой канал?',
                'props': {'required': True, 'acceptance': 'Канал выбран'}}
    created = q.create([action('build', entry='normal', on_error=policy),
                        action('fix', entry='on_error', props={'required': False, 'acceptance': 'Исправлено'}),
                        question, action('blog'), action('mail')],
                       [edge('build-ask', 'build', 'ask'), edge('ask-blog', 'ask', 'blog', 'branch'),
                        edge('ask-mail', 'ask', 'mail', 'branch')])
    assert created['revision'] == 1 and 'origin' not in json.dumps(q.value()['tree'])        # no flow needed
    assert q.next() == (['build'], None)
    q.step('build', 'in_progress')
    failed = q.step('build', 'failed', error=SCHEMA_ERROR)                                  # failed from the CLI
    assert failed['result']['incident_status'] == 'routed' and q.next()[0] == ['fix']
    q.run('fix', WORKER)                                                                     # handler work
    q.decide('build', failed['result']['incident_id'], 'retry')                              # explicit retry
    q.step('build', 'in_progress')                                                           # new attempt
    q.done('build')
    q.step('ask', 'in_progress')
    answer = {'summary': 'Канал выбран', 'evidence_refs': [], 'answer': 'блог', 'selected_edge_id': 'ask-blog'}
    assert q.refused(['queues', 'steps', 'status', '--queue', QID, '--id', 'ask', '--set', 'done'],
                     {'status': 'done', 'expected_status': 'in_progress',
                      'attempt_id': q.node('ask')['execution']['attempts'][0]['attempt_id'],
                      'result': answer}) == 'queue.human_required'
    q.step('ask', 'done', HUMAN, result=answer)                                             # branch choice
    rows = {row['id']: row for row in q.ok('queues', 'steps', 'list', '--queue', QID)['data']['result']['items']}
    assert rows['blog']['ready'] and rows['mail']['activation'] == 'inactive'
    q.mutate(['queues', 'edit', '--id', QID], {'reason': 'Анонс после публикации', 'ops': [
        {'op': 'add_node', 'node': action('announce')}, {'op': 'add_edge', 'edge': edge('blog-announce', 'blog',
                                                                                         'announce')}]}, HUMAN)
    q.run('blog')
    q.run('announce')
    assert q.status()['can_finish'] is True
    assert q.refused(['queues', 'status', '--id', QID, '--set', 'done'],
                     {'expected_status': 'in_progress'}) == 'queue.confirmation_required'
    closed = q.close()
    assert closed['result']['queue_status'] == 'done'

    value = q.value()
    build = q.node('build')['execution']['attempts']
    assert [a['outcome'] for a in build] == ['failed', 'done'] and build[0]['error'] == SCHEMA_ERROR
    assert build[0]['actor'] == AGENT and q.node('fix')['execution']['attempts'][0]['actor'] == WORKER
    assert q.node('ask')['execution']['attempts'][0]['finished_by'] == HUMAN
    for node in value['tree']['nodes']:
        for attempt in node.get('execution', {}).get('attempts', []):
            assert attempt['started_at'] <= attempt['finished_at']
    receipts = value['receipts']
    assert [r['revision'] for r in receipts] == list(range(1, value['revision'] + 1))
    assert len({r['request_id'] for r in receipts}) == len(receipts)
    events = DatasetContext(q.root).history_store.read_events()
    queue_events = [e for e in events if (e.get('metadata') or {}).get('queue_id') == QID]
    assert len(queue_events) == value['revision'] and [e['change_id'] for e in queue_events] == \
        [r['change_id'] for r in receipts]
    assert value['created'] <= value['updated'] and value['status'] == 'done'
    # Bounded output: summaries hide attempts/receipts, pages and budgets say so.
    summary = q.ok('queues', 'read', '--id', QID)['data']['result']['queue']
    assert 'receipts' not in summary and 'steps' not in summary
    page = q.ok('queues', 'history', '--id', QID, '--limit', '3')['data']['meta']
    assert page['returned'] == 3 and page['truncated'] and page['next_cursor']
    attempts = q.ok('queues', 'steps', 'read', '--queue', QID, '--id', 'build', '--fields', 'attempts',
                    '--budget', '1')['data']['result']
    assert attempts['complete'] is False and len(attempts['step']['attempts']) == 1
    assert q.ok('validate', '--all')['ok'] is True


def test_queue_based_on_not_tied_to_template(q):
    (q.root / 'flows').mkdir()
    template = q.root / 'flows' / 'release-template.md'
    template.write_text('---\ntitle: Шаблон выпуска\n---\n\n# Шаблон\n\nСобрать, выпустить.\n', encoding='utf-8')
    q.ok('sync', 'flows/release-template.md', '--apply')
    digest = q.ok('docs', 'read', '--id', 'doc:flows/release-template.md')['data']['result']['hash']
    q.create([action('build', entry='normal'), action('extra', entry='normal')], [],
             based_on=[{'ref': {'kind': 'file', 'path': 'flows/release-template.md'}, 'hash': digest}])
    read = q.ok('queues', 'read', '--id', QID)['data']['result']['queue']
    assert read['conformance'] == []                                         # a source, not an obligation
    assert [(row['kind'], row['status']) for row in read['bindings']] == [('based_on', 'resolved')]
    template.write_text(template.read_text(encoding='utf-8') + '\nНовый шаг шаблона.\n', encoding='utf-8')
    q.ok('sync', 'flows/release-template.md', '--apply')
    drift = q.ok('queues', 'read', '--id', QID)['data']['result']['queue']['bindings']
    assert [(row['kind'], row['status']) for row in drift] == [('based_on', 'changed')]
    assert q.next()[0] == ['build', 'extra']                                 # drift never blocks the work
    q.run('build')
    q.run('extra')
    assert q.status()['can_finish'] is True and q.close()['result']['queue_status'] == 'done'
    assert len(q.value()['tree']['nodes']) == 2                              # the template's new step is not imported


def test_queue_conformance_never_claimed_without_checker(q):
    (q.root / 'rules').mkdir()
    for name in ('style', 'security'):
        (q.root / 'rules' / f'{name}.md').write_text(f'---\ntitle: {name}\n---\n\n# {name}\n', encoding='utf-8')
        q.ok('sync', f'rules/{name}.md', '--apply')
    pins = {name: q.ok('docs', 'read', '--id', f'doc:rules/{name}.md')['data']['result']['hash']
            for name in ('style', 'security')}
    q.create([action('build', entry='normal')], [], conforms_to=[
        {'ref': {'kind': 'file', 'path': 'rules/style.md'}, 'hash': pins['style'], 'mandatory': False}])
    q.run('build')
    rows = q.ok('queues', 'read', '--id', QID)['data']['result']['queue']['conformance']
    assert [(row['status'], row['reason'], row['mandatory']) for row in rows] == \
        [('unverified', 'checker_unavailable', False)]
    assert q.status()['can_finish'] is True                                  # advisory obligation never blocks
    q.mutate(['queues', 'edit', '--id', QID], {'reason': 'Обязательная проверка', 'ops': [
        {'op': 'set_bindings', 'conforms_to': [{'ref': {'kind': 'file', 'path': 'rules/security.md'},
                                                'hash': pins['security'], 'mandatory': True}]}]}, HUMAN)
    status = q.status()
    assert status['can_finish'] is False
    assert {b['code'] for b in status['finish_blockers']} == {'queue.conformance_unverified'}
    assert q.refused(['queues', 'status', '--id', QID, '--set', 'done'],
                     {'expected_status': 'in_progress', 'confirmation': {'actor': HUMAN, 'reason': 'Хочу'}},
                     HUMAN) == 'queue.conformance_unverified'
    report = q.ok('queues', 'validate', '--id', QID)
    assert report['data']['result']['valid'] is True
    assert {d['code'] for d in report['diagnostics']} == {'queue.conformance_unverified'}
    assert 'verified' not in {row['status'] for row in
                              q.ok('queues', 'read', '--id', QID)['data']['result']['queue']['conformance']}
    assert '"verified"' not in json.dumps(q.value())


def test_queue_cancel_preserves_completed_attempts(q):
    q.create([action('build', entry='normal'), action('ship')], [edge('build-ship', 'build', 'ship')])
    q.run('build')
    q.step('ship', 'in_progress')
    build_before = q.node('build')
    attempt = q.node('ship')['execution']['attempts'][0]
    q.mutate(['queues', 'status', '--id', QID, '--set', 'cancelled'],
             {'expected_status': 'in_progress', 'confirmation': {'actor': HUMAN, 'reason': 'Отменено'}}, HUMAN)
    assert q.node('build') == build_before                                   # completed work is kept verbatim
    ship = q.node('ship')['execution']
    assert ship['status'] == 'cancelled' and ship['attempts'][0]['outcome'] == 'cancelled'
    assert q.next() == ([], {'reason': 'terminal', 'queue_status': 'cancelled'})
    late = {'source': 'external', 'code': 'deployed', 'message': 'выкатка всё же прошла', 'effect_state': 'applied'}
    q.mutate(['queues', 'steps', 'report', '--queue', QID, '--id', 'ship'],
             {'attempt_id': attempt['attempt_id'], 'observed_at': attempt['started_at'], 'error': late})
    reported = q.node('ship')['execution']['attempts'][0]
    assert reported['outcome'] == 'cancelled' and reported['late_reports'][0]['error'] == late
    assert q.node('build') == build_before
    kinds = [row['kind'] for row in q.ok('queues', 'history', '--id', QID)['data']['result']['items']]
    assert kinds[-2:] == ['queue.status', 'queue.step.report']


def test_queue_no_available_step_explains_block(q):
    repair = {'rules': [{'id': 'schema', 'match': {'code': 'record.schema_invalid'},
                         'action': {'kind': 'route', 'target': 'repair'}}]}
    q.create([action('build', entry='normal', on_error=repair), action('ship'),
              action('repair', entry='on_error', props={'required': False, 'acceptance': 'Починено'})],
             [edge('build-ship', 'build', 'ship')])
    q.step('build', 'in_progress')
    assert q.next() == ([], {'reason': 'in_progress', 'steps': [{'node_id': 'build', 'reason': None}]})
    unmatched = q.step('build', 'failed', error=TIMEOUT)                     # no rule matches → ask the user
    names, why = q.next()
    assert names == [] and why['reason'] == 'awaiting_user'
    assert why['incidents'][0]['incident_id'] == unmatched['result']['incident_id']
    q.decide('build', unmatched['result']['incident_id'], 'retry', HUMAN)
    q.step('build', 'in_progress')
    first = q.step('build', 'failed', error=SCHEMA_ERROR)                    # matched → handler
    assert first['result']['incident_status'] == 'routed' and q.next()[0] == ['repair']
    q.run('repair')
    q.decide('build', first['result']['incident_id'], 'retry')
    q.step('build', 'in_progress')
    second = q.step('build', 'failed', error=SCHEMA_ERROR)                   # handler already used
    names, why = q.next()
    assert names == [] and why['reason'] == 'awaiting_user'
    incident = next(i for i in q.value()['incidents'] if i['incident_id'] == second['result']['incident_id'])
    assert incident['reason']['code'] == 'handler_unavailable'
    q.mutate(['queues', 'edit', '--id', QID], {'reason': 'Новый обработчик', 'ops': [
        {'op': 'add_node', 'node': action('repair-2', entry='on_error', repeat_of='repair',
                                          props={'required': False, 'acceptance': 'Починено'})}]}, HUMAN)
    q.decide('build', incident['incident_id'], 'route', HUMAN, target='repair-2')
    assert q.next()[0] == ['repair-2'] and q.node('repair')['execution']['status'] == 'done'
    q.mutate(['queues', 'status', '--id', QID, '--set', 'paused'],
             {'expected_status': 'in_progress', 'reason': {'code': 'wait', 'message': 'Ждём ревью'}}, HUMAN)
    assert q.next() == ([], {'reason': 'paused', 'status_reason': {'code': 'wait', 'message': 'Ждём ревью'}})


def test_queue_task_read_through(q):
    (q.root / 'tasks').mkdir()
    task = q.root / 'tasks' / 'migrate.json'
    task.write_text(json.dumps({'record_id': 'task:migrate', 'entity_type': 'task', 'title': 'Миграция',
                                'status': 'in_progress'}, ensure_ascii=False), encoding='utf-8')
    q.ok('sync', 'tasks/migrate.json', '--apply')
    q.create([{**action('migrate', entry='normal'), 'task_ref': {'record_id': 'task:migrate'}}, action('ship')],
             [edge('migrate-ship', 'migrate', 'ship')])
    queue_bytes = (q.root / 'queues' / 'release.json').read_bytes()
    row = q.ok('queues', 'steps', 'read', '--queue', QID, '--id', 'migrate')['data']['result']['step']
    assert row['effective_status'] == 'in_progress' and q.next()[0] == []
    task.write_text(task.read_text(encoding='utf-8').replace('in_progress', 'done'), encoding='utf-8')
    q.ok('sync', 'tasks/migrate.json', '--apply')
    assert q.next()[0] == ['ship']                                            # read-through, no queue write
    assert (q.root / 'queues' / 'release.json').read_bytes() == queue_bytes


def test_queue_index_failure_replay(q, monkeypatch):
    q.create([action('build', entry='normal')], [])
    code, preview, _ = q.preview(['queues', 'steps', 'status', '--queue', QID, '--id', 'build', '--set',
                                  'in_progress'], {'status': 'in_progress', 'expected_status': 'pending'})
    argv = preview['next_actions'][0]['argv'][3:]

    def offline(self, *args, **kwargs):
        raise OSError('index offline')
    with monkeypatch.context() as patch:
        patch.setattr(DatasetContext, 'rebuild_index', offline)
        result = CliRunner().invoke(cli, ['--root', str(q.root), *argv])
    payload = json.loads(result.output)
    assert result.exit_code == 6 and payload['data']['result']['committed'] is True
    assert payload['next_actions'][0]['argv'][3:5] == ['index', 'rebuild']
    events = len(DatasetContext(q.root).history_store.read_events())
    replay = q.ok(*argv)['data']['result']                                   # same argv: replay, not a new attempt
    assert replay['replayed'] is True and len(q.node('build')['execution']['attempts']) == 1
    assert len(DatasetContext(q.root).history_store.read_events()) == events
    q.ok('index', 'rebuild', '--apply')
    assert q.ok('records', 'read', '--id', QID)['data']['result']['record_id'] == QID
