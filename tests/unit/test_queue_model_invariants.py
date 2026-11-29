"""Adversarial snapshot invariants independent of semantic mutation writers."""
from copy import deepcopy

import pytest

from test_queue_model import (ACTOR, HUMAN, TIME, CONTEXT, EVIDENCE, queue, node, done,
                              edge, branching, failed, codes)
from todoc.application.queue_model import validate_queue, queue_status, ready_steps

REASON = {'code': 'wait', 'message': 'waiting'}


def open_attempt(n):
    n['execution'] = {'status': 'in_progress', 'attempts': [
        {'attempt_id': n['id'] + ':open', 'actor': ACTOR, 'started_at': TIME, 'outcome': 'in_progress'}]}


def test_open_attempt_and_reason_invariants():
    q = queue()
    n = q['tree']['nodes'][0]
    open_attempt(n)
    assert not validate_queue(q, path='q.json')
    assert 'queue.attempt_open' in {d['code'] for d in queue_status(q, {})['finish_blockers']}
    n['execution']['status'] = 'waiting'
    assert 'queue.execution_invalid' in codes(q)
    n['execution']['reason'] = REASON
    assert not validate_queue(q, path='q.json')
    n['execution']['attempts'].append(deepcopy(n['execution']['attempts'][0]))
    assert {'queue.duplicate_id', 'queue.execution_invalid'} <= codes(q)
    n['execution']['attempts'] = []
    assert 'queue.execution_invalid' in codes(q)


def test_question_mode_branch_count_and_typed_answers():
    q = branching()
    q['tree']['nodes'][0].pop('mode')
    assert 'queue.graph_branch_invalid' in codes(q)
    q = branching()
    q['tree']['edges'].pop(1)
    assert 'queue.graph_branch_invalid' in codes(q)
    q = queue()
    q['tree']['nodes'][0]['mode'] = 'auto'
    assert 'queue.graph_branch_invalid' in codes(q)
    q = queue()
    q['tree']['nodes'][0] = node('prepare', type='question')
    done(q['tree']['nodes'][0])  # a question without branch choices
    assert not validate_queue(q, path='q.json')
    q['tree']['nodes'][0]['execution']['attempts'][0]['result']['selected_edge_id'] = 'bad'
    assert 'queue.evidence_missing' in codes(q)
    q = branching()
    done(q['tree']['nodes'][0], selected='missing')
    assert 'queue.evidence_missing' in codes(q)
    q = branching()
    done(q['tree']['nodes'][0], selected='ql')
    del q['tree']['nodes'][0]['execution']['attempts'][0]['result']['answer']
    assert 'queue.evidence_missing' in codes(q)


def test_action_evidence_result_and_duplicate_attempts():
    q = queue()
    for n in q['tree']['nodes']:
        done(n)
    a = q['tree']['nodes'][0]['execution']['attempts'][0]
    q['tree']['nodes'][1]['execution']['attempts'][0]['attempt_id'] = a['attempt_id']
    assert 'queue.duplicate_id' in codes(q)
    a.pop('result')
    assert {'queue.execution_invalid', 'queue.evidence_missing'} <= codes(q)
    q = queue()
    done(q['tree']['nodes'][0])
    q['tree']['nodes'][0]['execution']['attempts'][0]['result']['evidence_refs'] = [
        {'kind': 'skill', 'vault': 'skills', 'path': 'SKILL.md', 'hash': 'sha256:'+'a'*64}]
    assert 'queue.evidence_missing' in codes(q)


def test_valid_extensions_and_structural_format_types():
    q = queue()
    q['tree']['nodes'][0]['props']['extensions'] = {'x/y~z': ' ', 'date': 'not a timestamp'}
    assert not validate_queue(q, path='q.json')
    q['created'] = None
    assert 'queue.schema_invalid' in codes(q)
    q = queue()
    q['tree']['nodes'][1]['repeat_of'] = 'prepare'
    assert not validate_queue(q, path='q.json')
    q['tree']['nodes'][0]['repeat_of'] = 'prepare'
    assert 'queue.reference_missing' in codes(q)


def test_policy_default_and_node_policy_valid_targets():
    q = queue()
    q['tree']['nodes'].append(node('repair', entry='on_error'))
    q['on_error'] = {'rules': [], 'default': {'kind': 'route', 'target': 'repair'}}
    q['tree']['nodes'][0]['on_error'] = {'rules': [], 'default': {'kind': 'retry'}}
    assert not validate_queue(q, path='q.json')


def test_late_reports_preserve_cancelled_attempt_and_times():
    q = queue()
    n = q['tree']['nodes'][0]
    report = {'request_id': 'report', 'actor': HUMAN, 'observed_at': TIME, 'recorded_at': TIME,
              'result': {'summary': 'late completion', 'evidence_refs': [EVIDENCE]}}
    n['execution'] = {'status': 'cancelled', 'reason': REASON, 'attempts': [
        {'attempt_id': 'a1', 'actor': ACTOR, 'started_at': TIME, 'finished_at': TIME,
         'finished_by': HUMAN, 'outcome': 'cancelled', 'late_reports': [report]}]}
    assert not validate_queue(q, path='q.json')
    report['observed_at'] = '2001-01-01T00:00:00Z'
    assert 'queue.time_invalid' in codes(q)
    report['observed_at'] = TIME
    n['execution']['status'] = 'done'
    n['execution']['attempts'][0].update(outcome='done', result={'summary': 'done', 'evidence_refs': [EVIDENCE]})
    assert 'queue.time_invalid' in codes(q)


def test_incident_times_missing_failed_basis_and_route_decisions():
    q = queue()
    i = failed(q, q['tree']['nodes'][0])
    i['created_at'] = '1999-01-01T00:00:00Z'
    assert 'queue.time_invalid' in codes(q)
    i['created_at'] = TIME
    i['decisions'] = [{'request_id': 'd1', 'actor': HUMAN, 'at': '1999-01-01T00:00:00Z',
                       'decision': 'route', 'reason': 'repair'}]
    assert {'queue.time_invalid', 'queue.incident_invalid'} <= codes(q)
    q['incidents'] = []
    assert 'queue.incident_invalid' in codes(q)
    # Even malformed failed basis must produce diagnostics, not KeyError.
    i['decisions'] = []
    q['incidents'] = [i]
    del q['tree']['nodes'][0]['execution']['attempts'][0]['error']
    assert 'queue.execution_invalid' in codes(q)


def test_handler_routes_from_decisions_and_unavailable_fallback():
    q = queue()
    q['tree']['nodes'].append(node('repair', entry='on_error'))
    incident = failed(q, q['tree']['nodes'][0])
    incident['decisions'] = [{'request_id': 'd1', 'actor': HUMAN, 'at': TIME, 'decision': 'route',
                              'reason': 'repair', 'target': 'repair'}]
    incident['status'] = 'routed'
    assert [n['id'] for n in ready_steps(q, {})] == ['repair']
    incident['decisions'].append(deepcopy(incident['decisions'][0]))
    assert {'queue.incident_invalid', 'queue.duplicate_id'} <= codes(q)
    incident['decisions'].pop()
    incident['selected_action'] = {'kind': 'route', 'target': 'repair'}
    incident['reason'] = {'code': 'handler_unavailable', 'message': 'used before'}
    assert not validate_queue(q, path='q.json')
    incident['decisions'][0].update(decision='stop')
    assert 'queue.incident_invalid' in codes(q)  # stop cannot smuggle a target


def test_resolved_incident_and_receipt_within_revision_bounds():
    q = queue()
    i = failed(q, q['tree']['nodes'][0], action={'kind': 'stop', 'reason': 'stop'}, status='stopped')
    q['tree']['nodes'][0]['props']['required'] = False
    q['tree']['nodes'][1]['props']['required'] = False
    assert queue_status(q, {})['can_finish']
    i['decisions'] = [{'request_id': 'd1', 'actor': HUMAN, 'at': TIME, 'decision': 'stop', 'reason': 'confirmed'}]
    q['receipts'] = [{'request_id': 'r1', 'request_digest': 'sha256:'+'a'*64, 'plan_hash': 'b'*64,
                      'revision': 1, 'change_id': 'change1', 'result': {'status': 'ok'}}]
    assert not validate_queue(q, path='q.json')


def test_nested_unresolved_and_inactive_branch_propagation():
    q = branching()
    q['tree']['nodes'][1].update(type='question', mode='auto')
    q['tree']['nodes'] += [node('inner1', entry=None), node('inner2', entry=None)]
    q['tree']['edges'] += [edge('li1', 'left', 'inner1', 'branch'), edge('li2', 'left', 'inner2', 'branch')]
    assert queue_status(q, {})['steps'][-1]['activation'] == 'unresolved'
    done(q['tree']['nodes'][0], selected='qr')
    assert queue_status(q, {})['steps'][-1]['activation'] == 'inactive'


@pytest.mark.parametrize('path', ['../private', '/private', 'C:/private', 'x\\y', 'x/./y', '.git/config', '.todoc/dataset.json'])
def test_reference_paths_are_lexically_safe(path):
    q = queue()
    q['tree']['nodes'][0]['input_refs'] = [{'kind': 'file', 'path': path}]
    assert 'queue.reference_invalid' in codes(q)


def test_terminal_snapshot_and_queue_status_consistency():
    q = queue()
    done(q['tree']['nodes'][0])
    q['status'] = 'open'
    assert 'queue.execution_invalid' in codes(q)
    q['status'] = 'paused'
    assert 'queue.execution_invalid' in codes(q)
    q['status_reason'] = REASON
    assert not validate_queue(q, path='q.json')
    q['status'] = 'done'
    assert 'queue.confirmation_required' in codes(q)
    assert 'queue.required_incomplete' in codes(q)
    q['confirmation'] = {'actor': HUMAN, 'reason': 'accept'}
    done(q['tree']['nodes'][1])
    assert not validate_queue(q, path='q.json')
    q['conforms_to'] = [{'ref': EVIDENCE, 'hash': 'sha256:'+'a'*64, 'mandatory': True}]
    assert 'queue.conformance_unverified' in codes(q)
    q.pop('conforms_to')
    q['status'] = 'cancelled'
    q['tree']['nodes'][1]['execution'] = {'status': 'pending', 'attempts': []}
    assert 'queue.execution_invalid' in codes(q)
    q['tree']['nodes'][1]['execution'] = {'status': 'cancelled', 'attempts': [], 'reason': REASON}
    assert not validate_queue(q, path='q.json')
    failed(q, q['tree']['nodes'][0])
    assert 'queue.incident_invalid' in codes(q)


def test_terminal_snapshot_can_reference_separate_task():
    q = queue()
    for n in q['tree']['nodes']:
        n.pop('execution')
        n['task_ref'] = {'record_id': 'task:' + n['id']}
    q.update(status='done', confirmation={'actor': HUMAN, 'reason': 'done'})
    assert not validate_queue(q, path='q.json')  # external state checked through supplied context
    assert not queue_status(q, {})['can_finish']


def test_empty_queue_and_optional_missing_evidence_are_explained():
    q = queue()
    q['tree'] = {'nodes': [], 'edges': []}
    assert queue_status(q, {})['can_finish'] and ready_steps(q, {}) == []
    q = queue()
    q['tree']['nodes'][0]['props']['required'] = False
    q['tree']['nodes'][0]['input_refs'] = [EVIDENCE]
    assert not queue_status(q, {})['steps'][0]['ready']


@pytest.mark.parametrize('incident_status', ['awaiting_user', 'awaiting_retry', 'routed', 'stopped'])
def test_pending_cannot_bypass_unresolved_incident(incident_status):
    q = queue()
    i = failed(q, q['tree']['nodes'][0])
    i['status'] = incident_status
    q['tree']['nodes'][0]['execution']['status'] = 'pending'
    assert 'queue.incident_invalid' in codes(q)


def test_resolved_requires_an_explicit_retry_decision():
    q = queue()
    i = failed(q, q['tree']['nodes'][0], status='resolved')
    assert 'queue.incident_invalid' in codes(q)
    i['decisions'] = [{'request_id': 'retry', 'actor': HUMAN, 'at': TIME,
                       'decision': 'retry', 'reason': 'safe to repeat'}]
    q['tree']['nodes'][0]['execution']['status'] = 'pending'
    assert not validate_queue(q, path='q.json')


def test_receipt_result_is_opaque_not_a_typed_reference():
    q = queue()
    q['receipts'] = [{'request_id': 'r1', 'request_digest': 'sha256:'+'a'*64, 'plan_hash': 'b'*64,
                      'revision': 1, 'change_id': 'change1',
                      'result': {'kind': 'file', 'path': 12, 'optional_summary': ''}}]
    assert not validate_queue(q, path='q.json')


def test_queue_model_diagnostics_have_specific_catalog_guidance():
    from todoc.output.guidance import _catalog, guidance_for
    names = '''schema_invalid duplicate_id graph_dangling graph_cycle graph_component_invalid
    graph_branch_invalid task_readonly reference_missing reference_invalid reference_changed
    reference_unsupported policy_invalid evidence_missing time_invalid execution_invalid
    incident_invalid receipt_invalid confirmation_required task_status_unknown branch_unresolved
    dependency_incomplete step_inactive paused terminal step_not_pending required_incomplete
    attempt_open incident_unresolved conformance_unverified'''.split()
    diagnostics = [{'code': 'queue.' + name, 'severity': 'error'} for name in names]
    guidance = guidance_for(diagnostics)
    assert len(guidance['items']) == len(names)
    assert all(d['code'] in _catalog() and d['hint'] for d in guidance['items'])


def test_status_reports_reasons_revision_and_detached_actor_data():
    q = queue()
    n = q['tree']['nodes'][0]
    open_attempt(n)
    n['execution'].update(status='waiting', reason=deepcopy(REASON))
    q.update(status='paused', status_reason=deepcopy(REASON))
    status = queue_status(q, {})
    assert status['revision'] == q['revision'] and status['record_id'] == q['record_id']
    assert status['status_reason'] == REASON and status['steps'][0]['reason'] == REASON
    status['steps'][0]['actor']['id'] = 'other'
    status['steps'][0]['reason']['message'] = 'changed projection'
    assert n['execution']['attempts'][0]['actor'] == ACTOR
    assert n['execution']['reason'] == REASON
