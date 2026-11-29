"""Pure queue semantics, activation-scoped DAG joins and shared overlay validation."""
from copy import deepcopy
import json

import pytest

from todoc.application.queue_assets import queue_assets
from todoc.application.queue_model import validate_queue, ready_steps, queue_status, reference_key
from todoc.errors import ValidationError
from todoc.service import DatasetContext

ACTOR = {'kind': 'agent', 'id': 'worker'}
HUMAN = {'kind': 'human', 'id': 'owner'}
TIME = '2000-01-01T00:00:00Z'
EVIDENCE = {'kind': 'file', 'path': 'proof.txt'}
CONTEXT = {'references': {reference_key(EVIDENCE): {'status': 'resolved'}}}


def queue():
    q = json.loads(queue_assets()['template.json'])
    q['status'] = 'in_progress'
    return q


def node(id, *, type='action', entry='normal', status='pending'):
    n = deepcopy(queue()['tree']['nodes'][0])
    n.update(id=id, type=type)
    if entry is None:
        n.pop('entry')
    else:
        n['entry'] = entry
    if type == 'question':
        n['mode'] = 'ask_user'
    n['execution']['status'] = status
    return n


def done(n, *, answer='yes', selected=None):
    result = {'summary': 'complete', 'evidence_refs': [deepcopy(EVIDENCE)]}
    if n['type'] == 'question':
        result.update(answer=answer, evidence_refs=[])
    if selected is not None:
        result['selected_edge_id'] = selected
    attempt = {'attempt_id': n['id'] + ':a1', 'actor': ACTOR, 'finished_by': HUMAN,
               'started_at': TIME, 'finished_at': TIME, 'outcome': 'done', 'result': result}
    n['execution'] = {'status': 'done', 'attempts': [attempt]}


def edge(id, src, dst, kind='requires'):
    return {'id': id, 'from': src, 'to': dst, 'kind': kind}


def branching():
    q = queue()
    q['tree'] = {'nodes': [node('q', type='question'), node('left', entry=None),
                           node('right', entry=None), node('join', entry=None)],
                 'edges': [edge('ql', 'q', 'left', 'branch'), edge('qr', 'q', 'right', 'branch'),
                           edge('lj', 'left', 'join'), edge('rj', 'right', 'join')]}
    return q


def failed(q, n, *, action=None, status='awaiting_user'):
    err = {'source': 'cli', 'code': 'validation.failed', 'message': 'failed', 'effect_state': 'unknown'}
    attempt = {'attempt_id': n['id'] + ':failed', 'actor': ACTOR, 'finished_by': ACTOR,
               'started_at': TIME, 'finished_at': TIME, 'outcome': 'failed', 'error': err}
    n['execution'] = {'status': 'failed', 'attempts': [attempt]}
    incident = {'incident_id': n['id'] + ':incident', 'node_id': n['id'],
                'attempt_id': attempt['attempt_id'], 'error': deepcopy(err), 'matched_rule_id': 'default',
                'policy_hash': 'sha256:' + 'a' * 64, 'selected_action': action or {'kind': 'ask_user', 'prompt': 'What next?'},
                'created_at': TIME, 'status': status, 'decisions': []}
    q['incidents'].append(incident)
    return incident


def codes(q):
    return {d['code'] for d in validate_queue(q, path='queues/a.json')}


def test_template_and_pure_readiness_no_mutation(monkeypatch):
    q = queue()
    before = deepcopy(q)
    # All package I/O happened at module import, never inside pure model calls.
    from pathlib import Path
    monkeypatch.setattr(Path, 'read_bytes', lambda *a: pytest.fail('hidden filesystem read'))
    assert validate_queue(q, path='q.json') == []
    assert [n['id'] for n in ready_steps(q, {})] == ['prepare']
    assert q == before
    status = queue_status(q, {})
    assert status['counts']['pending'] == 2 and not status['can_finish']
    assert status['steps'][1]['blockers'][0]['edge_id'] == 'prepare-review'


def test_duplicate_and_dangling_ids_have_pointer():
    q = queue()
    q['tree']['nodes'].append(deepcopy(q['tree']['nodes'][0]))
    q['tree']['edges'].append(edge('bad', 'prepare', 'missing'))
    ds = validate_queue(q, path='queues/a.json')
    assert {'queue.duplicate_id', 'queue.graph_dangling'} <= {d['code'] for d in ds}
    assert all(d['path'] == 'queues/a.json' and d['location']['pointer'].startswith('/tree') for d in ds)


def test_cycles_entry_components_and_branch_contract():
    q = queue()
    q['tree']['edges'].append(edge('back', 'review', 'prepare'))
    assert 'queue.graph_cycle' in codes(q)
    q = queue()
    q['tree']['nodes'][1]['entry'] = 'normal'
    assert 'queue.graph_component_invalid' in codes(q)
    q = queue()
    q['tree']['nodes'].append(node('handler', entry='on_error'))
    q['tree']['edges'].append(edge('mixed', 'handler', 'review'))
    assert 'queue.graph_component_invalid' in codes(q)
    q = queue()
    q['tree']['edges'][0]['kind'] = 'branch'
    assert 'queue.graph_branch_invalid' in codes(q)


def test_task_ref_has_no_shadow_status():
    q = queue()
    n = q['tree']['nodes'][0]
    n['task_ref'] = {'record_id': 'task:shared'}
    assert 'queue.schema_invalid' in codes(q)
    del n['execution']
    assert validate_queue(q, path='q.json') == []
    assert ready_steps(q, {}) == []
    for source, expected in [('open', 'pending'), ('in_progress', 'in_progress'), ('done', 'done'),
                             ('cancelled', 'cancelled'), ('future', 'blocked')]:
        row = queue_status(q, {'tasks': {'task:shared': {'status': source, 'actor': HUMAN}}})['steps'][0]
        assert row['effective_status'] == expected and row['actor'] == HUMAN
        assert not row['ready'] and 'execution' not in row
    rows = queue_status(q, {'tasks': {'task:shared': {'status': 'done', 'resolution': 'changed'}}})['steps']
    assert rows[0]['effective_status'] == 'blocked'
    n['on_error'] = {'rules': []}
    assert 'queue.task_readonly' in codes(q)


def test_unresolved_branch_is_not_inactive():
    q = branching()
    status = queue_status(q, {})
    assert [r['activation'] for r in status['steps']] == ['active', 'unresolved', 'unresolved', 'unresolved']
    assert not status['can_finish']
    assert [n['id'] for n in ready_steps(q, {})] == ['q']


def test_selected_branch_join():
    q = branching()
    done(q['tree']['nodes'][0], selected='ql')
    assert [n['id'] for n in ready_steps(q, CONTEXT)] == ['left']
    done(q['tree']['nodes'][1])
    assert [n['id'] for n in ready_steps(q, CONTEXT)] == ['join']
    done(q['tree']['nodes'][3])
    assert queue_status(q, CONTEXT)['can_finish']
    assert queue_status(q, CONTEXT)['steps'][2]['activation'] == 'inactive'


def test_failed_required_source_blocks_done():
    q = queue()
    failed(q, q['tree']['nodes'][0])
    status = queue_status(q, {})
    assert not status['can_finish'] and not ready_steps(q, {})
    assert status['steps'][1]['activation'] == 'active'
    assert {'queue.required_incomplete', 'queue.incident_unresolved'} <= {b['code'] for b in status['finish_blockers']}


def test_dormant_handlers_do_not_block_done():
    q = queue()
    for n in q['tree']['nodes']:
        done(n)
    q['tree']['nodes'].append(node('repair', entry='on_error'))
    assert queue_status(q, CONTEXT)['can_finish']
    q['tree']['nodes'][0]['execution'] = {'status': 'pending', 'attempts': []}
    failed(q, q['tree']['nodes'][0], action={'kind': 'route', 'target': 'repair'}, status='routed')
    assert [n['id'] for n in ready_steps(q, CONTEXT)] == ['repair']
    assert not queue_status(q, CONTEXT)['can_finish']


def test_all_success_diamond_and_active_join_with_unresolved_input():
    q = queue()
    q['tree'] = {'nodes': [node('a'), node('b'), node('c', entry=None)],
                 'edges': [edge('ac', 'a', 'c'), edge('bc', 'b', 'c')]}
    done(q['tree']['nodes'][0])
    assert [n['id'] for n in ready_steps(q, CONTEXT)] == ['b']
    done(q['tree']['nodes'][1])
    assert [n['id'] for n in ready_steps(q, CONTEXT)] == ['c']
    q = branching()
    q['tree']['nodes'].append(node('a'))
    q['tree']['edges'].append(edge('aj', 'a', 'join'))
    done(q['tree']['nodes'][-1])
    join = queue_status(q, CONTEXT)['steps'][3]
    assert join['activation'] == 'active' and not join['ready']
    assert 'queue.branch_unresolved' in {b['code'] for b in join['blockers']}


def test_policy_targets_repeat_refs_and_duplicate_edges():
    q = queue()
    q['on_error'] = {'rules': [{'id': 'r', 'match': {'code': 'x'}, 'action': {'kind': 'route', 'target': 'review'}},
                               {'id': 'r', 'match': {'code': 'y'}, 'action': {'kind': 'retry'}}]}
    q['tree']['nodes'][0]['repeat_of'] = 'missing'
    q['tree']['edges'].append(deepcopy(q['tree']['edges'][0]))
    assert 'queue.duplicate_id' in codes(q)
    q['tree']['edges'].pop()
    assert {'queue.duplicate_id', 'queue.reference_missing', 'queue.policy_invalid'} <= codes(q)


def test_unknown_field_invalid_date_and_whitespace_have_pointer():
    q = queue()
    q['tree']['nodes'][0]['execution']['undocumented'] = True
    assert 'queue.schema_invalid' in codes(q)
    q = queue()
    q['created'] = '2000-02-31T00:00:00Z'
    assert 'queue.schema_invalid' in codes(q)
    q = queue()
    q['title'] = '  '
    assert 'queue.schema_invalid' in codes(q)
    q = queue()
    q['updated'] = '1999-01-01T00:00:00Z'
    assert 'queue.time_invalid' in codes(q)


def test_attempt_invariants_and_decision_evidence():
    q = branching()
    n = q['tree']['nodes'][0]
    done(n, selected='ql')
    assert not validate_queue(q, path='q.json')  # human answer needs no fake file
    n['execution']['attempts'][0]['finished_by'] = ACTOR
    assert 'queue.evidence_missing' in codes(q)
    q = queue()
    done(q['tree']['nodes'][0])
    a = q['tree']['nodes'][0]['execution']['attempts'][0]
    a['finished_at'] = '1999-01-01T00:00:00Z'
    assert 'queue.time_invalid' in codes(q)
    a['finished_at'] = TIME
    a['result']['evidence_refs'] = []
    assert 'queue.evidence_missing' in codes(q)
    a['outcome'] = 'in_progress'
    assert 'queue.execution_invalid' in codes(q)


def test_receipt_bounds_uniqueness_and_incident_basis():
    q = queue()
    receipt = {'request_id': 'r1', 'request_digest': 'sha256:'+'b'*64, 'plan_hash': 'c'*64,
               'revision': 2, 'change_id': 'queue:r1', 'result': {}}
    q['receipts'] = [receipt, deepcopy(receipt)]
    assert {'queue.duplicate_id', 'queue.receipt_invalid'} <= codes(q)
    q = queue()
    i = failed(q, q['tree']['nodes'][0])
    i['error']['message'] = 'altered basis'
    assert 'queue.incident_invalid' in codes(q)
    i['attempt_id'] = 'unknown'
    assert 'queue.incident_invalid' in codes(q)


def test_inputs_conformance_pause_and_terminal_blockers():
    q = queue()
    q['tree']['nodes'][0]['input_refs'] = [EVIDENCE]
    assert not ready_steps(q, {})
    assert [n['id'] for n in ready_steps(q, CONTEXT)] == ['prepare']
    q['status'] = 'paused'
    q['status_reason'] = {'code': 'pause', 'message': 'waiting'}
    assert not ready_steps(q, CONTEXT)
    for status in ['done', 'cancelled']:
        closed = queue()
        for n in closed['tree']['nodes']:
            done(n)
        closed['status'] = status
        closed['confirmation'] = {'actor': HUMAN, 'reason': 'confirmed'}
        assert not ready_steps(closed, CONTEXT)
    q = queue()
    for n in q['tree']['nodes']:
        done(n)
    q['conforms_to'] = [{'ref': EVIDENCE, 'hash': 'sha256:'+'d'*64, 'mandatory': True}]
    status = queue_status(q, CONTEXT)
    assert not status['can_finish']
    assert 'queue.conformance_unverified' in {b['code'] for b in status['finish_blockers']}
    q['conforms_to'][0]['mandatory'] = False
    assert queue_status(q, CONTEXT)['can_finish']


def test_common_validate_matches_queue_validate_and_overlay(root):
    path = root / 'q.json'
    value = queue()
    value['tree']['edges'][0]['to'] = 'missing'
    path.write_text(json.dumps(value))
    ctx = DatasetContext(root)
    diagnostics = ctx.scan_and_validate(write_cache=False)[-1]
    expected = {d['code'] for d in validate_queue(value, path='q.json')}
    assert expected <= {d['code'] for d in diagnostics}
    # The overlay is authoritative in both directions, regardless of disk bytes.
    good = json.dumps(queue()).encode()
    assert not ctx.scan_and_validate(write_cache=False, overlay={'q.json': good})[-1]
    path.write_bytes(good)
    diagnostics = ctx.scan_and_validate(write_cache=False, overlay={'q.json': json.dumps(value).encode()})[-1]
    assert expected <= {d['code'] for d in diagnostics}


def test_invalid_graph_read_fails_conservatively():
    q = queue()
    q['tree']['edges'][0]['to'] = 'missing'
    with pytest.raises(ValidationError):
        ready_steps(q, {})
