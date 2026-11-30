"""Pure queue transitions: attempts, policies, incidents, decisions and edits (plan T5)."""
from copy import deepcopy

import pytest

from todoc.application.queue_execution import (
    BUILTIN_PROMPT, derived_id, fill_slots, latest_timestamp, policy_hash, select_policy, transition_queue,
    validation_copy,
)
from todoc.application.queue_model import queue_status, reference_key, validate_queue
from todoc.errors import TodocError

AGENT = {'kind': 'agent', 'id': 'worker-1'}
OTHER = {'kind': 'agent', 'id': 'worker-2'}
HUMAN = {'kind': 'human', 'id': 'owner'}
PROOF = {'kind': 'file', 'path': 'proof.txt'}
CHECK = {'kind': 'file', 'path': 'check.txt'}
CTX = {'references': {reference_key(PROOF): {'status': 'resolved'}, reference_key(CHECK): {'status': 'resolved'}}}
CLI_ERROR = {'source': 'cli', 'code': 'record.schema_invalid', 'exit_code': 3,
             'message': 'Входная запись не прошла схему', 'effect_state': 'not_applied'}
POLICY = {'rules': [{'id': 'cli-validation', 'match': {'source': 'cli', 'code': 'record.schema_invalid'},
                     'action': {'kind': 'route', 'target': 'repair'}}],
          'default': {'kind': 'ask_user', 'prompt': 'Что делать?'}}


def action(id, **extra):
    return {'id': id, 'type': 'action', 'prompt': 'Сделать ' + id,
            'props': {'required': True, 'acceptance': 'Есть evidence'}, **extra}


def edge(id, src, dst, kind='requires'):
    return {'id': id, 'from': src, 'to': dst, 'kind': kind}


class Q:
    """Drives transitions with increasing clock and request ids; asserts validity."""

    def __init__(self, nodes=None, edges=None, **draft):
        self.n = 0
        self.value = None
        nodes = nodes or [action('build', entry='normal'), action('ship')]
        edges = [edge('build-ship', 'build', 'ship')] if edges is None else edges
        self.run('create', payload={'record_id': 'work_queue:demo', 'title': 'Демо', 'goal': 'Проверить',
                                    'tree': {'nodes': nodes, 'edges': edges}, **draft})

    def now(self):
        return f'2001-01-01T00:00:{self.n:02d}Z'

    def request(self, operation, node=None, actor=AGENT, payload=None):
        self.n += 1
        request = {'operation': operation, 'request_id': f'r{self.n}', 'actor': actor, 'payload': payload or {}}
        if node is not None:
            request['node_id'] = node
        return request

    def run(self, operation, node=None, actor=AGENT, payload=None, context=CTX):
        result = transition_queue(self.value, self.request(operation, node, actor, payload),
                                  context=context, now=self.now())
        assert validate_queue(result.after, path='') == []
        assert result.slots == ()
        self.value = result.after
        return result.outcome

    def fails(self, code, operation, node=None, actor=AGENT, payload=None, context=CTX):
        before = deepcopy(self.value)
        with pytest.raises(TodocError) as info:
            transition_queue(self.value, self.request(operation, node, actor, payload), context=context,
                             now=self.now())
        assert info.value.code == code, info.value.message
        assert self.value == before
        return info.value

    def step(self, node, status, actor=AGENT, **payload):
        current = self.node(node)['execution']['status']
        attempts = self.node(node)['execution']['attempts']
        body = {'status': status, 'expected_status': current, **payload}
        if attempts and attempts[-1]['outcome'] == 'in_progress':
            body.setdefault('attempt_id', attempts[-1]['attempt_id'])
        return self.run('step.status', node, actor, body)

    def done(self, node, actor=AGENT, **result):
        return self.step(node, 'done', actor, result={'summary': 'готово', 'evidence_refs': [PROOF], **result})

    def fail(self, node, error=CLI_ERROR, actor=AGENT):
        return self.step(node, 'failed', actor, error=error)

    def node(self, node_id):
        return next(n for n in self.value['tree']['nodes'] if n['id'] == node_id)

    def incident(self, index=-1):
        return self.value['incidents'][index]

    def status(self, context=CTX):
        return {row['id']: row for row in queue_status(self.value, context)['steps']}


def with_repair(**draft):
    nodes = [action('build', entry='normal', on_error=POLICY), action('ship'),
             action('repair', entry='on_error'), action('repair-check')]
    edges = [edge('build-ship', 'build', 'ship'), edge('repair-check', 'repair', 'repair-check')]
    return Q(nodes, edges, **draft)


def test_attempt_lifecycle_preserves_actor_time_error():
    q = Q()
    started = q.step('build', 'in_progress')
    attempt_id = started['attempt_id']
    assert attempt_id == derived_id('att-', 'work_queue:demo', 'build', 'r2')
    assert q.value['status'] == 'in_progress' and q.value['revision'] == 2
    q.step('build', 'waiting', reason={'code': 'external', 'message': 'Ждём ответ'})
    q.step('build', 'in_progress')
    q.fail('build', actor=OTHER)
    first = q.node('build')['execution']['attempts'][0]
    assert first['actor'] == AGENT and first['finished_by'] == OTHER
    assert first['started_at'] == '2001-01-01T00:00:02Z' and first['finished_at'] == '2001-01-01T00:00:05Z'
    assert first['error'] == CLI_ERROR and q.incident()['attempt_id'] == attempt_id
    q.run('step.retry', 'build', HUMAN, {'expected_status': 'failed', 'reason': 'Повторить'})
    q.step('build', 'in_progress')
    q.done('build')
    attempts = q.node('build')['execution']['attempts']
    assert [a['outcome'] for a in attempts] == ['failed', 'done']
    assert attempts[0] == first and q.value['revision'] == 8
    assert q.status()['ship']['ready'] is True


def test_cli_error_routes_to_recovery():
    q = with_repair()
    q.step('build', 'in_progress')
    outcome = q.fail('build')
    incident = q.incident()
    assert outcome['incident_status'] == 'routed' and incident['matched_rule_id'] == 'node:cli-validation'
    assert incident['selected_action'] == {'kind': 'route', 'target': 'repair'}
    assert incident['policy_hash'] == policy_hash(q.node('build'), q.value)
    assert [row['id'] for row in q.status().values() if row['ready']] == ['repair']
    # The failed transition itself never executed or completed the handler.
    assert q.node('repair')['execution'] == {'status': 'pending', 'attempts': []}


def test_error_rule_order_and_exact_match():
    node = {'on_error': {'rules': [
        {'id': 'a', 'match': {'code': 'x', 'exit_code': 2}, 'action': {'kind': 'stop', 'reason': 'a'}},
        {'id': 'b', 'match': {'code': 'x'}, 'action': {'kind': 'retry'}}], 'default': {'kind': 'retry'}}}
    queue = {'on_error': {'rules': [{'id': 'b', 'match': {'source': 'cli'}, 'action': {'kind': 'stop', 'reason': 'q'}}],
                          'default': {'kind': 'stop', 'reason': 'qd'}}}
    err = {'source': 'cli', 'code': 'x', 'message': 'm', 'effect_state': 'unknown'}
    assert select_policy(node, queue, {**err, 'exit_code': 2}) == ('node:a', {'kind': 'stop', 'reason': 'a'})
    assert select_policy(node, queue, err) == ('node:b', {'kind': 'retry'})          # missing exit_code ≠ match
    assert select_policy(node, queue, {**err, 'code': 'X'}) == ('queue:b', {'kind': 'stop', 'reason': 'q'})
    other = {**err, 'source': 'external', 'code': 'y'}
    assert select_policy(node, queue, other) == ('node:default', {'kind': 'retry'})  # after both rule lists
    assert select_policy({}, queue, other) == ('queue:default', {'kind': 'stop', 'reason': 'qd'})
    assert select_policy({}, {}, other) == ('builtin:ask_user', {'kind': 'ask_user', 'prompt': BUILTIN_PROMPT})
    assert select_policy({}, {'on_error': {'rules': []}}, other)[0] == 'builtin:ask_user'


def test_error_falls_back_to_user():
    q = Q()
    q.step('build', 'in_progress')
    q.fail('build', error={**CLI_ERROR, 'code': 'other'})
    incident = q.incident()
    assert incident['status'] == 'awaiting_user' and incident['matched_rule_id'] == 'builtin:ask_user'
    assert incident['selected_action']['prompt'] == BUILTIN_PROMPT
    assert queue_status(q.value, CTX)['can_finish'] is False
    q.fails('queue.human_required', 'step.decide', 'build', AGENT,
            {'incident_id': incident['incident_id'], 'decision': 'stop', 'reason': 'Сам решу'})
    q.run('step.decide', 'build', HUMAN, {'incident_id': incident['incident_id'], 'decision': 'stop',
                                          'reason': 'Остановить'})
    assert q.incident()['status'] == 'stopped' and q.node('build')['execution']['status'] == 'failed'


def test_used_handler_falls_back_without_losing_error():
    q = with_repair()
    q.step('build', 'in_progress')
    q.fail('build')
    first = q.incident()
    q.step('repair', 'in_progress')
    q.done('repair')
    q.step('repair-check', 'in_progress')
    q.done('repair-check')
    q.run('step.decide', 'build', AGENT, {'incident_id': first['incident_id'], 'decision': 'retry',
                                          'reason': 'Исправлено'})
    q.step('build', 'in_progress')
    q.fail('build')
    second = q.incident()
    assert second['status'] == 'awaiting_user' and second['reason']['code'] == 'handler_unavailable'
    assert second['selected_action'] == {'kind': 'route', 'target': 'repair'} and second['error'] == CLI_ERROR
    assert q.node('repair')['execution']['status'] == 'done'      # never reset or reused
    q.fails('queue.handler_unavailable', 'step.decide', 'build', HUMAN,
            {'incident_id': second['incident_id'], 'decision': 'route', 'target': 'repair', 'reason': 'снова'})
    q.run('edit', None, HUMAN, {'reason': 'Новый обработчик', 'ops': [
        {'op': 'add_node', 'node': action('repair-2', entry='on_error', repeat_of='repair')}]})
    q.run('step.decide', 'build', HUMAN, {'incident_id': second['incident_id'], 'decision': 'route',
                                          'target': 'repair-2', 'reason': 'Новый обработчик'})
    assert q.incident()['status'] == 'routed' and q.status()['repair-2']['ready'] is True


def test_human_answer_needs_no_fake_file():
    nodes = [{'id': 'ask', 'type': 'question', 'mode': 'ask_user', 'prompt': 'Какой вариант?', 'entry': 'normal',
              'props': {'required': True, 'acceptance': 'Выбран вариант'}}, action('a'), action('b')]
    q = Q(nodes, [edge('ask-a', 'ask', 'a', 'branch'), edge('ask-b', 'ask', 'b', 'branch')])
    q.step('ask', 'in_progress')
    answer = {'summary': 'Выбран a', 'evidence_refs': [], 'answer': 'a', 'selected_edge_id': 'ask-a'}
    q.fails('queue.human_required', 'step.status', 'ask', AGENT,
            {'status': 'done', 'expected_status': 'in_progress', 'attempt_id': q.node('ask')['execution']['attempts'][0]['attempt_id'],
             'result': answer})
    q.step('ask', 'done', HUMAN, result=answer)
    attempt = q.node('ask')['execution']['attempts'][0]
    assert attempt['actor'] == AGENT and attempt['finished_by'] == HUMAN and attempt['result']['evidence_refs'] == []
    rows = q.status()
    assert rows['a']['ready'] and rows['b']['activation'] == 'inactive'


@pytest.mark.parametrize('result, code', [
    ({'summary': 's', 'evidence_refs': [], 'answer': ' '}, 'queue.evidence_missing'),
    ({'summary': 's', 'evidence_refs': [], 'answer': 'a'}, 'queue.evidence_missing'),
    ({'summary': 's', 'evidence_refs': [], 'answer': 'a', 'selected_edge_id': 'nope'}, 'queue.evidence_missing'),
    ({'summary': 's', 'evidence_refs': [{'kind': 'skill', 'vault': 'v', 'path': 'S/SKILL.md', 'hash': 'sha256:' + 'a' * 64}],
      'answer': 'a', 'selected_edge_id': 'ask-a'}, 'queue.evidence_missing'),
])
def test_question_answer_contract(result, code):
    nodes = [{'id': 'ask', 'type': 'question', 'mode': 'auto', 'prompt': 'Что?', 'entry': 'normal',
              'props': {'required': True, 'acceptance': 'Выбор'}}, action('a'), action('b')]
    q = Q(nodes, [edge('ask-a', 'ask', 'a', 'branch'), edge('ask-b', 'ask', 'b', 'branch')])
    q.step('ask', 'in_progress')
    q.fails(code, 'step.status', 'ask', AGENT, {'status': 'done', 'expected_status': 'in_progress',
                                               'attempt_id': q.node('ask')['execution']['attempts'][0]['attempt_id'],
                                               'result': result})


def test_question_without_branches_rejects_selection():
    q = Q([{'id': 'ask', 'type': 'question', 'mode': 'auto', 'prompt': 'Что?', 'entry': 'normal',
            'props': {'required': True, 'acceptance': 'Ответ'}}], [])
    q.step('ask', 'in_progress')
    aid = q.node('ask')['execution']['attempts'][0]['attempt_id']
    q.fails('queue.evidence_missing', 'step.status', 'ask', AGENT, {
        'status': 'done', 'expected_status': 'in_progress', 'attempt_id': aid,
        'result': {'summary': 's', 'evidence_refs': [], 'answer': 'a', 'selected_edge_id': 'x'}})
    q.done('ask', evidence_refs=[], answer='да')


def test_action_done_requires_resolved_local_evidence():
    q = Q()
    q.step('build', 'in_progress')
    aid = q.node('build')['execution']['attempts'][0]['attempt_id']
    base = {'status': 'done', 'expected_status': 'in_progress', 'attempt_id': aid}
    q.fails('queue.evidence_missing', 'step.status', 'build', payload={**base, 'result': {'summary': 's', 'evidence_refs': []}})
    q.fails('queue.evidence_missing', 'step.status', 'build',
            payload={**base, 'result': {'summary': 's', 'evidence_refs': [PROOF], 'answer': 'a'}})
    q.fails('queue.evidence_missing', 'step.status', 'build', payload={**base, 'result': {'summary': 's', 'evidence_refs': [PROOF]}},
            context={})
    q.fails('queue.request_invalid', 'step.status', 'build', payload=base)
    q.fails('queue.request_invalid', 'step.status', 'build', payload={**base, 'status': 'failed'})
    q.fails('queue.precondition_failed', 'step.status', 'build', payload={**base, 'attempt_id': 'other',
                                                                          'result': {'summary': 's', 'evidence_refs': [PROOF]}})


def test_repair_does_not_complete_required_source():
    q = with_repair()
    q.step('build', 'in_progress')
    q.fail('build')
    incident = q.incident()
    q.step('repair', 'in_progress')
    q.done('repair')
    q.fails('queue.precondition_failed', 'step.decide', 'build', AGENT,
            {'incident_id': incident['incident_id'], 'decision': 'retry', 'reason': 'рано'})
    q.step('repair-check', 'in_progress')
    q.done('repair-check')
    status = queue_status(q.value, CTX)
    assert q.node('build')['execution']['status'] == 'failed' and q.incident()['status'] == 'routed'
    assert {'code': 'queue.required_incomplete', 'node_id': 'build'} in status['finish_blockers']
    assert {'code': 'queue.incident_unresolved', 'incident_id': incident['incident_id']} in status['finish_blockers']
    q.run('step.decide', 'build', AGENT, {'incident_id': incident['incident_id'], 'decision': 'stop',
                                          'reason': 'Обработчик не помог'})
    assert q.node('build')['execution']['status'] == 'failed'
    assert not queue_status(q.value, CTX)['can_finish']


def test_unknown_effect_requires_resolution():
    unknown = {**CLI_ERROR, 'effect_state': 'unknown', 'code': 'timeout'}
    q = Q(on_error={'rules': [{'id': 'r', 'match': {'code': 'timeout'}, 'action': {'kind': 'retry'}}]})
    q.step('build', 'in_progress')
    q.fail('build', error=unknown)
    incident = q.incident()
    assert incident['status'] == 'awaiting_retry' and incident['matched_rule_id'] == 'queue:r'
    base = {'incident_id': incident['incident_id'], 'decision': 'retry', 'reason': 'повтор'}
    q.fails('queue.effect_unknown', 'step.decide', 'build', AGENT, base)
    q.fails('queue.effect_unknown', 'step.decide', 'build', AGENT, {**base, 'effect_resolution': {
        'decision': 'not_applied', 'reason': 'нет следов', 'evidence_refs': [], 'actor': AGENT}})
    q.fails('queue.effect_unknown', 'step.decide', 'build', AGENT, {**base, 'effect_resolution': {
        'decision': 'not_applied', 'reason': 'нет следов', 'evidence_refs': [{'kind': 'file', 'path': 'x'}], 'actor': AGENT}})
    q.fails('queue.human_required', 'step.decide', 'build', AGENT, {**base, 'effect_resolution': {
        'decision': 'repeat_authorized', 'reason': 'можно', 'evidence_refs': [], 'actor': AGENT}})
    q.fails('queue.effect_unknown', 'step.retry', 'build', AGENT, {'expected_status': 'failed', 'reason': 'обход'})
    resolution = {'decision': 'not_applied', 'reason': 'Проверено', 'evidence_refs': [CHECK], 'actor': AGENT}
    q.run('step.decide', 'build', AGENT, {**base, 'effect_resolution': resolution})
    assert q.incident()['decisions'][-1]['effect_resolution'] == resolution
    assert q.incident()['status'] == 'resolved' and q.node('build')['execution']['status'] == 'pending'


def test_applied_effect_with_human_authorization():
    q = Q(on_error={'rules': [], 'default': {'kind': 'retry'}})
    q.step('build', 'in_progress')
    q.fail('build', error={**CLI_ERROR, 'effect_state': 'applied'})
    q.run('step.retry', 'build', AGENT, {'expected_status': 'failed', 'reason': 'повторить',
                                         'effect_resolution': {'decision': 'repeat_authorized', 'reason': 'да',
                                                               'evidence_refs': [], 'actor': HUMAN}})
    assert q.incident()['status'] == 'resolved'


def test_retry_cannot_bypass_awaiting_user_or_stop():
    q = Q(on_error={'rules': [], 'default': {'kind': 'stop', 'reason': 'Нужен человек'}})
    q.step('build', 'in_progress')
    q.fail('build')
    assert q.incident()['status'] == 'stopped'
    retry = {'expected_status': 'failed', 'reason': 'обход'}
    q.fails('queue.human_required', 'step.retry', 'build', AGENT, retry)
    q.run('step.retry', 'build', HUMAN, retry)
    assert [d['decision'] for d in q.incident()['decisions']] == ['retry']
    q.step('build', 'in_progress')
    q.fail('build', error={**CLI_ERROR, 'code': 'other'})
    q.fails('queue.human_required', 'step.retry', 'build', AGENT, retry)
    q.fails('queue.transition_invalid', 'step.decide', 'build', HUMAN,
            {'incident_id': q.incident(0)['incident_id'], 'decision': 'stop', 'reason': 'старый'})


def test_retry_creates_attempt_only_on_start():
    q = Q(on_error={'rules': [], 'default': {'kind': 'retry'}})
    q.step('build', 'in_progress')
    q.fail('build')
    q.run('step.retry', 'build', AGENT, {'expected_status': 'failed', 'reason': 'ещё раз'})
    execution = q.node('build')['execution']
    assert execution['status'] == 'pending' and len(execution['attempts']) == 1
    outcome = q.step('build', 'in_progress')
    assert len(q.node('build')['execution']['attempts']) == 2
    assert outcome['attempt_id'] == derived_id('att-', 'work_queue:demo', 'build', f'r{q.n}')


def test_retry_does_not_reopen_success():
    q = Q()
    q.step('build', 'in_progress')
    q.done('build')
    q.fails('queue.request_invalid', 'step.retry', 'build', HUMAN, {'expected_status': 'done', 'reason': 'x'})
    q.fails('queue.precondition_failed', 'step.retry', 'build', HUMAN, {'expected_status': 'failed', 'reason': 'x'})
    q.fails('queue.transition_invalid', 'step.status', 'build', payload={'status': 'in_progress', 'expected_status': 'done'})
    q.run('edit', None, AGENT, {'reason': 'Перепроверить', 'ops': [
        {'op': 'add_node', 'node': action('build-again', repeat_of='build')},
        {'op': 'add_edge', 'edge': edge('build-again-dep', 'build', 'build-again')}]})
    assert q.node('build')['execution']['attempts'][0]['outcome'] == 'done'
    assert q.status()['build-again']['ready']


def test_retry_cancelled_step_and_replan_required():
    q = Q()
    q.step('build', 'cancelled', reason={'code': 'skip', 'message': 'Не нужно'})
    q.run('step.retry', 'build', AGENT, {'expected_status': 'cancelled', 'reason': 'Нужно'})
    assert q.node('build')['execution'] == {'status': 'pending', 'attempts': []}
    q.step('build', 'in_progress')
    q.done('build')
    q.step('ship', 'in_progress')
    q.step('ship', 'cancelled', reason={'code': 'stop', 'message': 'Отмена'})
    out = q.run('step.retry', 'ship', OTHER, {'expected_status': 'cancelled', 'reason': 'Снова'})
    assert out['reason'] == 'Снова' and out['actor'] == OTHER
    # A failed step may be reopened while appended later steps are still untouched.
    q2 = Q([action('a', entry='normal'), action('b')], [edge('ab', 'a', 'b')],
           on_error={'rules': [], 'default': {'kind': 'retry'}})
    q2.step('a', 'in_progress')
    q2.done('a')
    q2.step('b', 'in_progress')
    q2.fail('b')
    q2.run('edit', None, AGENT, {'reason': 'зависимый', 'ops': [
        {'op': 'add_node', 'node': action('c')}, {'op': 'add_edge', 'edge': edge('bc', 'b', 'c')}]})
    q2.run('step.retry', 'b', AGENT, {'expected_status': 'failed', 'reason': 'ок'})
    assert q2.node('b')['execution']['status'] == 'pending'


def test_replan_required_when_descendant_started_via_task():
    nodes = [action('a', entry='normal', on_error={'rules': [], 'default': {'kind': 'retry'}}),
             {**action('t'), 'task_ref': {'record_id': 'task:x'}}]
    tasks = {'tasks': {'task:x': {'status': 'done'}}, **CTX}
    q = Q(nodes, [edge('at', 'a', 't')])
    q.step('a', 'in_progress')
    q.fail('a')
    q.fails('queue.replan_required', 'step.retry', 'a', AGENT, {'expected_status': 'failed', 'reason': 'x'},
            context=tasks)
    q.fails('queue.task_readonly', 'step.status', 't', payload={'status': 'in_progress', 'expected_status': 'pending'})


def test_late_report_preserves_cancelled_outcome():
    q = Q()
    q.step('build', 'in_progress')
    aid = q.node('build')['execution']['attempts'][0]['attempt_id']
    q.run('status', None, HUMAN, {'status': 'cancelled', 'expected_status': 'in_progress',
                                  'confirmation': {'actor': HUMAN, 'reason': 'Больше не нужно'}})
    attempt = deepcopy(q.node('build')['execution']['attempts'][0])
    assert attempt['outcome'] == 'cancelled' and q.node('ship')['execution']['status'] == 'cancelled'
    q.run('step.report', 'build', AGENT, {'attempt_id': aid, 'observed_at': attempt['started_at'],
                                          'error': {**CLI_ERROR, 'effect_state': 'applied'}})
    reported = q.node('build')['execution']['attempts'][0]
    assert reported['outcome'] == 'cancelled' and reported['late_reports'][0]['error']['effect_state'] == 'applied'
    assert {k: v for k, v in reported.items() if k != 'late_reports'} == attempt
    assert q.value['status'] == 'cancelled' and q.value['incidents'] == []
    q.fails('queue.request_invalid', 'step.report', 'build', AGENT,
            {'attempt_id': aid, 'observed_at': '2000-01-01T00:00:00Z', 'result': {'summary': 's', 'evidence_refs': []}})
    q.fails('queue.not_found', 'step.report', 'build', AGENT,
            {'attempt_id': 'nope', 'observed_at': '2001-01-01T00:00:09Z', 'result': {'summary': 's', 'evidence_refs': []}})


def test_report_closes_open_attempt_while_paused():
    q = with_repair()
    q.step('build', 'in_progress')
    aid = q.node('build')['execution']['attempts'][0]['attempt_id']
    q.run('status', None, HUMAN, {'status': 'paused', 'expected_status': 'in_progress',
                                  'reason': {'code': 'night', 'message': 'Пауза'}})
    q.fails('queue.transition_invalid', 'step.status', 'build',
            payload={'status': 'failed', 'expected_status': 'in_progress', 'attempt_id': aid, 'error': CLI_ERROR})
    started = q.node('build')['execution']['attempts'][0]['started_at']
    q.run('step.report', 'build', AGENT, {'attempt_id': aid, 'observed_at': started, 'error': CLI_ERROR})
    assert q.node('build')['execution']['status'] == 'failed' and q.incident()['status'] == 'routed'
    q.run('status', None, HUMAN, {'status': 'in_progress', 'expected_status': 'paused',
                                  'reason': {'code': 'day', 'message': 'Продолжаем'}})
    assert q.value['status'] == 'in_progress'
    # A report on a closed (failed) attempt or while running is not a transition.
    q.fails('queue.transition_invalid', 'step.report', 'build', AGENT,
            {'attempt_id': aid, 'observed_at': '2001-01-01T00:00:09Z', 'result': {'summary': 's', 'evidence_refs': [PROOF]}})


def test_paused_report_done_and_resume_to_open():
    q = Q()
    q.run('status', None, HUMAN, {'status': 'paused', 'expected_status': 'open',
                                  'reason': {'code': 'wait', 'message': 'Ждём'}})
    q.fails('queue.transition_invalid', 'step.status', 'build', payload={'status': 'in_progress', 'expected_status': 'pending'})
    q.fails('queue.request_invalid', 'status', None, HUMAN, {'status': 'in_progress', 'expected_status': 'paused'})
    q.run('status', None, HUMAN, {'status': 'in_progress', 'expected_status': 'paused',
                                  'reason': {'code': 'go', 'message': 'Дальше'}})
    assert q.value['status'] == 'open'
    q.step('build', 'in_progress')
    aid = q.node('build')['execution']['attempts'][0]['attempt_id']
    q.run('status', None, HUMAN, {'status': 'paused', 'expected_status': 'in_progress',
                                  'reason': {'code': 'wait', 'message': 'Ждём'}})
    started = q.node('build')['execution']['attempts'][0]['started_at']
    q.run('step.report', 'build', OTHER, {'attempt_id': aid, 'observed_at': started,
                                          'result': {'summary': 'готово', 'evidence_refs': [PROOF]}})
    assert q.node('build')['execution']['attempts'][0]['finished_by'] == OTHER


def test_queue_done_requires_confirmation_and_conditions():
    q = Q()
    q.fails('queue.confirmation_required', 'status', None, HUMAN, {'status': 'done', 'expected_status': 'open'})
    q.fails('queue.human_required', 'status', None, AGENT, {
        'status': 'done', 'expected_status': 'open', 'confirmation': {'actor': AGENT, 'reason': 'готово'}})
    q.fails('queue.request_invalid', 'status', None, HUMAN, {
        'status': 'done', 'expected_status': 'open', 'confirmation': {'actor': HUMAN, 'reason': ' '}})
    q.fails('queue.required_incomplete', 'status', None, HUMAN, {
        'status': 'done', 'expected_status': 'open', 'confirmation': {'actor': HUMAN, 'reason': 'готово'}})
    q.fails('queue.precondition_failed', 'status', None, HUMAN, {
        'status': 'done', 'expected_status': 'in_progress', 'confirmation': {'actor': HUMAN, 'reason': 'готово'}})
    for node in ('build', 'ship'):
        q.step(node, 'in_progress')
        q.done(node)
    q.run('status', None, AGENT, {'status': 'done', 'expected_status': 'in_progress',
                                  'confirmation': {'actor': HUMAN, 'reason': 'Принято'}})
    assert q.value['status'] == 'done' and q.value['confirmation']['actor'] == HUMAN
    q.fails('queue.transition_invalid', 'status', None, HUMAN, {
        'status': 'cancelled', 'expected_status': 'done', 'confirmation': {'actor': HUMAN, 'reason': 'нет'}})
    aid = q.node('build')['execution']['attempts'][0]['attempt_id']
    q.fails('queue.transition_invalid', 'step.report', 'build', AGENT, {
        'attempt_id': aid, 'observed_at': '2001-01-01T00:00:09Z', 'result': {'summary': 's', 'evidence_refs': [PROOF]}})


def test_cancel_queue_stops_incidents_and_keeps_inactive_branches():
    nodes = [action('build', entry='normal'), action('ship'), action('repair', entry='on_error')]
    q = Q(nodes, [edge('build-ship', 'build', 'ship')])
    q.step('build', 'in_progress')
    q.fail('build')
    q.run('status', None, HUMAN, {'status': 'cancelled', 'expected_status': 'in_progress',
                                  'confirmation': {'actor': HUMAN, 'reason': 'Стоп'}})
    assert q.incident()['status'] == 'stopped' and q.incident()['decisions'][0]['reason'] == 'Стоп'
    assert q.node('build')['execution']['status'] == 'failed'
    assert q.node('ship')['execution']['status'] == 'cancelled'
    assert q.node('repair')['execution']['status'] == 'pending'


def test_cancel_step_closes_attempt_and_stops_incident():
    q = Q([action('build', entry='normal'), action('repair', entry='on_error')], [])
    q.step('build', 'in_progress')
    q.fails('queue.request_invalid', 'step.status', 'build', payload={
        'status': 'cancelled', 'expected_status': 'in_progress',
        'attempt_id': q.node('build')['execution']['attempts'][0]['attempt_id']})
    q.step('build', 'cancelled', reason={'code': 'drop', 'message': 'Отмена'})
    attempt = q.node('build')['execution']['attempts'][0]
    assert attempt['outcome'] == 'cancelled' and q.node('build')['execution']['reason']['code'] == 'drop'
    q.fails('queue.transition_invalid', 'step.status', 'build',
            payload={'status': 'cancelled', 'expected_status': 'cancelled', 'reason': {'code': 'x', 'message': 'y'}})
    q.run('step.retry', 'build', AGENT, {'expected_status': 'cancelled', 'reason': 'Вернуть'})
    q.step('build', 'in_progress')
    q.fail('build')
    q.step('build', 'cancelled', reason={'code': 'drop', 'message': 'Хватит'})
    assert q.incident()['status'] == 'stopped' and q.incident()['decisions'][0]['decision'] == 'stop'
    q.fails('queue.human_required', 'step.retry', 'build', AGENT, {'expected_status': 'cancelled', 'reason': 'x'})
    q.fails('queue.transition_invalid', 'step.decide', 'build', HUMAN,
            {'incident_id': q.incident()['incident_id'], 'decision': 'route', 'target': 'repair', 'reason': 'x'})


def test_hold_resume_and_dependency_recheck():
    q = Q()
    q.step('build', 'in_progress')
    q.fails('queue.request_invalid', 'step.status', 'build', payload={
        'status': 'blocked', 'expected_status': 'in_progress',
        'attempt_id': q.node('build')['execution']['attempts'][0]['attempt_id']})
    q.step('build', 'blocked', reason={'code': 'dep', 'message': 'Ждём доступ'})
    q.step('build', 'waiting', reason={'code': 'ext', 'message': 'Ответ'})
    q.step('build', 'in_progress')
    q.fails('queue.transition_invalid', 'step.status', 'build', payload={
        'status': 'in_progress', 'expected_status': 'in_progress',
        'attempt_id': q.node('build')['execution']['attempts'][0]['attempt_id']})
    q.fails('queue.dependency_incomplete', 'step.status', 'ship',
            payload={'status': 'in_progress', 'expected_status': 'pending'})
    # Resume re-checks inputs: a referenced input vanished while waiting.
    q2 = Q([action('a', entry='normal', input_refs=[CHECK])], [])
    q2.step('a', 'in_progress')
    q2.step('a', 'waiting', reason={'code': 'w', 'message': 'ждём'})
    aid = q2.node('a')['execution']['attempts'][0]['attempt_id']
    q2.fails('queue.reference_missing', 'step.status', 'a',
             payload={'status': 'in_progress', 'expected_status': 'waiting', 'attempt_id': aid}, context={})
    q2.fails('queue.not_found', 'step.status', 'zzz', payload={'status': 'in_progress', 'expected_status': 'pending'})


def test_edit_preserves_attempts_receipts_and_gates():
    q = with_repair(conforms_to=[{'ref': {'kind': 'record', 'record_id': 'flow:x'}, 'hash': 'sha256:' + 'b' * 64,
                                  'mandatory': True}])
    q.step('build', 'in_progress')
    q.done('build')
    q.value['receipts'].append({'request_id': 'r0', 'request_digest': 'sha256:' + 'c' * 64,
                                'plan_hash': 'd' * 64, 'revision': 1, 'change_id': 'queue:x', 'result': {}})
    before = deepcopy(q.value)
    q.run('edit', None, AGENT, {'reason': 'Новые этапы', 'ops': [
        {'op': 'add_node', 'node': action('doc')},
        {'op': 'add_edge', 'edge': edge('ship-doc', 'ship', 'doc')},
        {'op': 'edit_pending_node', 'id': 'ship', 'set': {'prompt': 'Выпустить', 'props': {'acceptance': 'Релиз'},
                                                          'procedure': {'ref': PROOF, 'hash': 'sha256:' + 'e' * 64}}},
        {'op': 'edit_pending_node', 'id': 'ship', 'set': {'procedure': None, 'on_error': POLICY}},
        {'op': 'set_policy', 'target': 'queue', 'on_error': {'rules': [], 'default': {'kind': 'retry'}}},
        {'op': 'set_policy', 'target': 'ship', 'on_error': None},
        {'op': 'set_bindings', 'based_on': [{'ref': CHECK, 'hash': 'sha256:' + 'f' * 64}]},
        {'op': 'add_edge', 'edge': edge('build-doc', 'build', 'doc')},
        {'op': 'remove_edge', 'id': 'build-doc'},
    ]})
    assert q.node('build') == before['tree']['nodes'][0] and q.value['receipts'] == before['receipts']
    assert q.node('ship')['prompt'] == 'Выпустить' and 'on_error' not in q.node('ship')
    assert q.value['conforms_to'] == before['conforms_to'] and len(q.value['based_on']) == 1
    gates = [
        ({'op': 'edit_pending_node', 'id': 'build', 'set': {'prompt': 'x'}}, 'queue.replan_required'),
        ({'op': 'edit_pending_node', 'id': 'ship', 'set': {'props': {'required': False}}}, 'queue.transition_invalid'),
        ({'op': 'remove_edge', 'id': 'build-ship'}, 'queue.graph_component_invalid'),
        ({'op': 'remove_edge', 'id': 'nope'}, 'queue.not_found'),
        ({'op': 'add_edge', 'edge': edge('x', 'doc', 'build')}, 'queue.replan_required'),
        ({'op': 'add_edge', 'edge': edge('x', 'nope', 'doc')}, 'queue.not_found'),
        ({'op': 'set_bindings', 'conforms_to': [{'ref': {'kind': 'record', 'record_id': 'flow:x'},
                                                 'hash': 'sha256:' + 'b' * 64, 'mandatory': False}]},
         'queue.transition_invalid'),
        ({'op': 'add_node', 'node': {**action('y'), 'execution': {'status': 'done', 'attempts': []}}},
         'queue.request_invalid'),
        ({'op': 'set_policy', 'target': 'queue', 'on_error': {'rules': [], 'default': {'kind': 'route', 'target': 'ship'}}},
         'queue.policy_invalid'),
    ]
    for op, code in gates:
        q.fails(code, 'edit', None, AGENT, {'reason': 'попытка', 'ops': [op]})
    q.fails('queue.request_invalid', 'edit', None, AGENT, {'reason': ' ', 'ops': [{'op': 'remove_edge', 'id': 'x'}]})
    q.fails('queue.request_invalid', 'edit', None, AGENT, {'reason': 'x', 'ops': [{'op': 'set_bindings'}]})


def test_edit_branch_edges_and_required_upgrade():
    nodes = [{'id': 'ask', 'type': 'question', 'mode': 'auto', 'prompt': 'Что?', 'entry': 'normal',
              'props': {'required': True, 'acceptance': 'Выбор'}}, action('a'), action('b'),
             {**action('opt'), 'props': {'required': False, 'acceptance': 'необязательно'}, 'entry': 'normal'}]
    q = Q(nodes, [edge('ask-a', 'ask', 'a', 'branch'), edge('ask-b', 'ask', 'b', 'branch')])
    q.run('edit', None, AGENT, {'reason': 'ветка', 'ops': [
        {'op': 'add_node', 'node': action('c')}, {'op': 'add_edge', 'edge': edge('ask-c', 'ask', 'c', 'branch')},
        {'op': 'edit_pending_node', 'id': 'opt', 'set': {'props': {'required': True}}}]})
    assert q.node('opt')['props']['required'] is True
    q.step('ask', 'in_progress')
    q.fails('queue.replan_required', 'edit', None, AGENT, {'reason': 'x', 'ops': [
        {'op': 'add_node', 'node': action('d')}, {'op': 'add_edge', 'edge': edge('ask-d', 'ask', 'd', 'branch')}]})
    q.fails('queue.replan_required', 'edit', None, AGENT, {'reason': 'x', 'ops': [
        {'op': 'edit_pending_node', 'id': 'ask', 'set': {'prompt': 'y'}}]})


def test_create_validation_and_preview_slots():
    draft = {'record_id': 'work_queue:p', 'title': 'P', 'goal': 'G', 'path': 'queues/p.json',
             'tree': {'nodes': [action('a', entry='normal')], 'edges': []}}
    request = {'operation': 'create', 'request_id': 'c1', 'actor': AGENT, 'payload': draft}
    preview = transition_queue(None, request, context={}, now=None)
    assert preview.slots == ('/created', '/updated') and preview.after['created'] is None
    assert preview.outcome == {'operation': 'create', 'queue_id': 'work_queue:p', 'status': 'open',
                               'revision': 1, 'queue_status': 'open'}
    copy = validation_copy(preview.after, preview.slots)
    assert copy['created'] == '1970-01-01T00:00:00Z' and validate_queue(copy, path='') == []
    applied = transition_queue(None, request, context={}, now='2001-01-01T00:00:00Z')
    assert fill_slots(preview.after, preview.slots, '2001-01-01T00:00:00Z') == applied.after
    assert 'path' not in applied.after
    for bad, code in [({**draft, 'record_id': 'Bad'}, 'queue.request_invalid'),
                      ({**draft, 'tree': {'nodes': [{**action('a', entry='normal'), 'execution': {}}], 'edges': []}},
                       'queue.request_invalid'),
                      ({**draft, 'tree': {'nodes': [action('a')], 'edges': []}}, 'queue.graph_component_invalid')]:
        with pytest.raises(TodocError) as info:
            transition_queue(None, {**request, 'payload': bad}, context={}, now='2001-01-01T00:00:00Z')
        assert info.value.code == code
    with pytest.raises(TodocError) as info:
        transition_queue(applied.after, request, context={}, now=None)
    assert info.value.code == 'queue.request_invalid'


def test_preview_slots_for_step_transitions_match_apply():
    q = with_repair(on_error={'rules': [], 'default': {'kind': 'stop', 'reason': 'стоп'}})
    q.step('build', 'in_progress')
    aid = q.node('build')['execution']['attempts'][0]['attempt_id']
    request = q.request('step.status', 'build', AGENT, {'status': 'failed', 'expected_status': 'in_progress',
                                                         'attempt_id': aid, 'error': CLI_ERROR})
    preview = transition_queue(q.value, request, context=CTX, now=None)
    assert preview.slots == ('/tree/nodes/0/execution/attempts/0/finished_at', '/incidents/0/created_at', '/updated')
    assert latest_timestamp(preview.after) == q.value['updated']
    later = '2001-01-01T00:01:00Z'
    assert fill_slots(preview.after, preview.slots, later) == transition_queue(
        q.value, request, context=CTX, now=later).after
    assert latest_timestamp({'tree': {'nodes': []}, 'receipts': [{'result': {'at': '2999-01-01T00:00:00Z'}}]}) is None


def test_invalid_snapshot_and_requests_are_rejected():
    q = Q()
    broken = deepcopy(q.value)
    broken['tree']['edges'].append(edge('loop', 'ship', 'build'))
    with pytest.raises(TodocError) as info:
        transition_queue(broken, q.request('edit', None, AGENT, {'reason': 'x', 'ops': [{'op': 'remove_edge', 'id': 'loop'}]}),
                         context=CTX, now=q.now())
    assert info.value.code == 'queue.graph_cycle'
    q.fails('queue.request_invalid', 'step.status', None, AGENT, {'status': 'in_progress', 'expected_status': 'pending'})
    q.fails('queue.request_invalid', 'status', 'build', HUMAN, {'status': 'paused', 'expected_status': 'open'})
    q.fails('queue.request_invalid', 'step.report', 'build', AGENT, {
        'attempt_id': 'a', 'observed_at': '2001-01-01T00:00:00Z', 'result': {'summary': 's', 'evidence_refs': []},
        'error': CLI_ERROR})
    q.fails('queue.request_invalid', 'nope', None, AGENT, {})
    q.fails('queue.not_found', 'step.decide', 'build', HUMAN, {'incident_id': 'x', 'decision': 'stop', 'reason': 'r'})
    with pytest.raises(TodocError) as info:
        transition_queue(q.value, q.request('step.status', 'build', AGENT, {'status': 'in_progress', 'expected_status': 'pending'}),
                         context=CTX, now='1999-01-01T00:00:00Z')
    assert info.value.code == 'queue.time_invalid'


def test_decide_route_rules_and_handler_progress():
    q = Q([action('build', entry='normal'), action('repair', entry='on_error'), action('fix2', entry='on_error')], [])
    q.step('build', 'in_progress')
    q.fail('build')
    inc = q.incident()['incident_id']
    q.fails('queue.request_invalid', 'step.decide', 'build', HUMAN, {'incident_id': inc, 'decision': 'route', 'reason': 'x'})
    q.fails('queue.request_invalid', 'step.decide', 'build', HUMAN,
            {'incident_id': inc, 'decision': 'route', 'target': 'build', 'reason': 'x'})
    q.run('step.decide', 'build', HUMAN, {'incident_id': inc, 'decision': 'route', 'target': 'repair', 'reason': 'чинить'})
    q.fails('queue.precondition_failed', 'step.decide', 'build', AGENT,
            {'incident_id': inc, 'decision': 'route', 'target': 'fix2', 'reason': 'ещё'})
    q.step('repair', 'in_progress')
    q.done('repair')
    q.run('step.decide', 'build', AGENT, {'incident_id': inc, 'decision': 'route', 'target': 'fix2', 'reason': 'ещё'})
    q.fails('queue.precondition_failed', 'step.decide', 'build', AGENT,
            {'incident_id': inc, 'decision': 'retry', 'reason': 'рано'})
    q.run('status', None, HUMAN, {'status': 'paused', 'expected_status': 'in_progress',
                                  'reason': {'code': 'p', 'message': 'пауза'}})
    q.fails('queue.transition_invalid', 'step.decide', 'build', AGENT,
            {'incident_id': inc, 'decision': 'retry', 'reason': 'в паузе'})
    q.fails('queue.transition_invalid', 'step.retry', 'build', HUMAN, {'expected_status': 'failed', 'reason': 'в паузе'})
    q.run('status', None, HUMAN, {'status': 'in_progress', 'expected_status': 'paused',
                                  'reason': {'code': 'g', 'message': 'дальше'}})
    q.step('fix2', 'in_progress')
    q.done('fix2')
    q.run('step.decide', 'build', AGENT, {'incident_id': inc, 'decision': 'retry', 'reason': 'исправлено'})
    q.fails('queue.transition_invalid', 'step.decide', 'build', HUMAN, {'incident_id': inc, 'decision': 'stop', 'reason': 'x'})
    q.fails('queue.not_found', 'step.decide', 'repair', HUMAN, {'incident_id': inc, 'decision': 'stop', 'reason': 'x'})


@pytest.mark.parametrize('before, target', [
    ('pending', 'waiting'), ('pending', 'blocked'), ('pending', 'done'), ('pending', 'failed'),
    ('done', 'in_progress'), ('done', 'cancelled'), ('done', 'failed'), ('done', 'waiting'),
    ('failed', 'in_progress'), ('failed', 'done'), ('failed', 'waiting'),
    ('cancelled', 'in_progress'), ('cancelled', 'done'), ('cancelled', 'cancelled'),
])
def test_forbidden_step_transition_matrix(before, target):
    q = Q(on_error={'rules': [], 'default': {'kind': 'stop', 'reason': 'стоп'}})
    if before != 'pending':
        q.step('build', 'in_progress')
        if before == 'done':
            q.done('build')
        elif before == 'failed':
            q.fail('build')
        else:
            q.step('build', 'cancelled', reason={'code': 'c', 'message': 'отмена'})
    payload = {'status': target, 'expected_status': before, 'reason': {'code': 'r', 'message': 'm'},
               'result': {'summary': 's', 'evidence_refs': [PROOF]}, 'error': CLI_ERROR}
    q.fails('queue.transition_invalid', 'step.status', 'build', payload=payload)


@pytest.mark.parametrize('before, target', [
    ('open', 'in_progress'), ('in_progress', 'in_progress'), ('paused', 'paused'),
])
def test_forbidden_queue_transition_matrix(before, target):
    q = Q()
    if before != 'open':
        q.step('build', 'in_progress')
    if before == 'paused':
        q.run('status', None, HUMAN, {'status': 'paused', 'expected_status': 'in_progress',
                                      'reason': {'code': 'p', 'message': 'p'}})
    q.fails('queue.transition_invalid', 'status', None, HUMAN,
            {'status': target, 'expected_status': before, 'reason': {'code': 'r', 'message': 'm'}})


def test_old_incidents_diamond_descendants_and_single_binding_kind():
    retry = {'rules': [], 'default': {'kind': 'retry'}}
    q = Q([action('a', entry='normal', on_error=retry), action('b'), action('c'), action('d')],
          [edge('ab', 'a', 'b'), edge('ac', 'a', 'c'), edge('bd', 'b', 'd'), edge('cd', 'c', 'd')])
    q.step('a', 'in_progress')
    q.fail('a')
    q.run('step.retry', 'a', AGENT, {'expected_status': 'failed', 'reason': 'снова'})   # diamond walk
    q.step('a', 'in_progress')
    q.fail('a')
    q.step('a', 'cancelled', reason={'code': 'c', 'message': 'хватит'})                 # skips resolved incident
    assert [i['status'] for i in q.value['incidents']] == ['resolved', 'stopped']
    q.run('edit', None, AGENT, {'reason': 'обязательство', 'ops': [{'op': 'set_bindings', 'conforms_to': [
        {'ref': CHECK, 'hash': 'sha256:' + 'a' * 64, 'mandatory': False}]}]})
    assert 'based_on' not in q.value and len(q.value['conforms_to']) == 1
    q.run('status', None, HUMAN, {'status': 'cancelled', 'expected_status': 'in_progress',
                                  'confirmation': {'actor': HUMAN, 'reason': 'конец'}})            # skips closed incidents
    assert [len(i['decisions']) for i in q.value['incidents']] == [1, 1]
