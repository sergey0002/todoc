"""Queue resolver: typed refs, read-through tasks, advisory bindings, honest conformance (plan T6)."""
import hashlib
import json
import subprocess

import pytest

from todoc.application.queue_assets import queue_assets
from todoc.application.queue_bindings import collect_refs, resolve_queue_context
from todoc.application.queue_model import queue_status, reference_key


def sha(data: bytes) -> str:
    return 'sha256:' + hashlib.sha256(data).hexdigest()


@pytest.fixture
def root(tmp_path):
    (tmp_path / 'proof.txt').write_bytes(b'proof')
    (tmp_path / 'tasks').mkdir()
    (tmp_path / 'tasks' / 't.json').write_bytes(b'{"status": "done"}')
    (tmp_path / 'flows').mkdir()
    (tmp_path / 'flows' / 'f.json').write_bytes(b'{"tree": {"nodes": [{"id": "build"}]}}')
    skill = tmp_path / 'skills' / 'ops' / 'deploy'
    skill.mkdir(parents=True)
    (skill / 'SKILL.md').write_text('---\nname: deploy\ndescription: Выкатка\n---\n# Deploy\n', encoding='utf-8')
    (tmp_path / 'skills' / 'notes.md').write_text('# не скил\n', encoding='utf-8')
    return tmp_path


RECORDS = [
    {'record_id': 'task:t', 'entity_type': 'task', 'path': 'tasks/t.json',
     'data': {'status': 'done', 'actor': {'kind': 'agent', 'id': 'a'}}},
    {'record_id': 'flow:f', 'entity_type': 'flow', 'path': 'flows/f.json', 'data': {}},
]


def queue(**extra):
    q = json.loads(queue_assets()['template.json'])
    q.update(extra)
    return q


def done_all(q):
    for n in q['tree']['nodes']:
        n['execution'] = {'status': 'done', 'attempts': [{
            'attempt_id': n['id'] + '-1', 'actor': {'kind': 'agent', 'id': 'a'}, 'finished_by': {'kind': 'agent', 'id': 'a'},
            'started_at': q['created'], 'finished_at': q['created'], 'outcome': 'done',
            'result': {'summary': 'ok', 'evidence_refs': [{'kind': 'file', 'path': 'proof.txt'}]}}]}
    q['status'] = 'in_progress'
    return q


def test_based_on_never_implies_conformance(root):
    flow = {'kind': 'record', 'record_id': 'flow:f'}
    pin = sha((root / 'flows' / 'f.json').read_bytes())
    q = done_all(queue(based_on=[{'ref': flow, 'hash': pin}], conforms_to=[{'ref': flow, 'hash': pin, 'mandatory': True}]))
    ctx = resolve_queue_context(root, q, RECORDS)
    assert ctx['advisory'][0]['status'] == 'resolved' and ctx['advisory'][0]['kind'] == 'based_on'
    row = ctx['conformance'][0]
    assert (row['status'], row['reason'], row['mandatory'], row['capability']) == (
        'unverified', 'checker_unavailable', True, False)
    assert row['reference']['status'] == 'resolved'          # resolving the ref is not a conformance check
    status = queue_status(q, ctx)
    assert {'code': 'queue.conformance_unverified', 'reason': 'checker_unavailable'} in status['finish_blockers']
    assert not status['can_finish']


def test_unverified_required_blocks_done(root):
    flow = {'kind': 'record', 'record_id': 'flow:f'}
    pin = sha((root / 'flows' / 'f.json').read_bytes())
    advisory = done_all(queue(conforms_to=[{'ref': flow, 'hash': pin, 'mandatory': False}]))
    ctx = resolve_queue_context(root, advisory, RECORDS)
    assert ctx['conformance'][0]['status'] == 'unverified' and queue_status(advisory, ctx)['can_finish']
    advisory['conforms_to'][0]['mandatory'] = True
    assert not queue_status(advisory, resolve_queue_context(root, advisory, RECORDS))['can_finish']
    missing = done_all(queue(conforms_to=[{'ref': {'kind': 'record', 'record_id': 'flow:gone'}, 'hash': pin,
                                           'mandatory': True}]))
    assert resolve_queue_context(root, missing, RECORDS)['conformance'][0]['reason'] == 'reference_missing'


def test_no_obligation_queue_can_finish(root):
    q = done_all(queue())
    ctx = resolve_queue_context(root, q, RECORDS)
    assert ctx['conformance'] == [] and ctx['advisory'] == []
    assert ctx['readset'] == {'proof.txt': sha(b'proof')}
    assert queue_status(q, ctx)['can_finish'] is True


def test_procedure_does_not_execute(root, monkeypatch):
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: pytest.fail('procedure executed'))
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('procedure executed'))
    q = queue()
    skill = {'kind': 'skill', 'vault': 'skills', 'path': 'ops/deploy/SKILL.md', 'hash': 'sha256:' + '0' * 64}
    q['tree']['nodes'][0]['procedure'] = {'ref': skill, 'hash': 'sha256:' + '0' * 64}
    ctx = resolve_queue_context(root, q, RECORDS)
    assert ctx['advisory'][0]['kind'] == 'procedure' and ctx['advisory'][0]['status'] == 'changed'
    # Advisory problems never block readiness.
    assert queue_status(q, ctx)['steps'][0]['ready'] is True


def test_origin_is_not_name_match(root):
    q = queue()
    pin = sha((root / 'flows' / 'f.json').read_bytes())
    q['tree']['nodes'][0]['origin'] = {'ref': {'kind': 'record', 'record_id': 'flow:f'}, 'hash': pin, 'node_id': 'build'}
    ctx = resolve_queue_context(root, q, RECORDS)
    origins = [row for row in ctx['advisory'] if row['kind'] == 'origin']
    # Only the explicit mapping exists; "review" is not matched to anything by its name.
    assert origins == [{'pointer': '/tree/nodes/0/origin', 'kind': 'origin', 'status': 'resolved', 'actual': pin,
                        'path': 'flows/f.json', 'node_id': 'build'}]


def test_binding_missing_changed_unsupported(root):
    q = queue()
    refs = [{'kind': 'file', 'path': 'proof.txt'}, {'kind': 'file', 'path': 'proof.txt', 'hash': 'sha256:' + '1' * 64},
            {'kind': 'file', 'path': 'absent.txt'}, {'kind': 'file', 'path': 'tasks'},
            {'kind': 'agent_flow', 'record_id': 'agent_flow:x', 'hash': 'sha256:' + '2' * 64},
            {'kind': 'record', 'record_id': 'flow:f'}, {'kind': 'record', 'record_id': 'flow:none'}]
    not_a_skill = {'kind': 'skill', 'vault': 'skills', 'path': 'ops/deploy/README.md', 'hash': 'sha256:' + '5' * 64}
    q['tree']['nodes'][0]['input_refs'] = refs + [not_a_skill]
    unsafe = {'kind': 'file', 'path': '../escape.txt'}
    ctx = resolve_queue_context(root, q, RECORDS, extra_refs=[unsafe, refs[0]])
    statuses = [ctx['references'][reference_key(ref)]['status'] for ref in refs + [unsafe]]
    assert statuses == ['resolved', 'changed', 'missing', 'missing', 'missing', 'resolved', 'missing', 'unsupported']
    blockers = {b['code'] for b in queue_status(q, ctx)['steps'][0]['blockers']}
    assert {'queue.reference_changed', 'queue.reference_missing', 'queue.reference_unsupported'} <= blockers
    pinned = queue(based_on=[{'ref': refs[1], 'hash': 'sha256:' + '3' * 64}])
    assert resolve_queue_context(root, pinned, RECORDS)['advisory'][0]['reason'] == 'pin_mismatch'


def test_skill_vault_hash_and_containment(root):
    body = (root / 'skills' / 'ops' / 'deploy' / 'SKILL.md').read_bytes()
    good = {'kind': 'skill', 'vault': 'skills', 'path': 'ops/deploy/SKILL.md', 'hash': sha(body)}
    cases = [
        (good, 'resolved'),
        ({**good, 'hash': 'sha256:' + '4' * 64}, 'changed'),
        ({**good, 'path': 'notes.md'}, 'unsupported'),
        ({**good, 'path': 'ops/other/SKILL.md'}, 'missing'),
        ({**good, 'vault': '../outside'}, 'unsupported'),
        ({**good, 'vault': 'nowhere'}, 'missing'),
    ]
    q = queue()
    q['tree']['nodes'][0]['input_refs'] = [ref for ref, _ in cases]
    ctx = resolve_queue_context(root, q, RECORDS)
    assert [ctx['references'][reference_key(ref)]['status'] for ref, _ in cases] == [s for _, s in cases]
    assert ctx['readset']['skills/ops/deploy/SKILL.md'] == sha(body)


def test_task_read_through_resolution(root):
    q = queue()
    q['tree']['nodes'][1].pop('execution')
    q['tree']['nodes'][1]['task_ref'] = {'record_id': 'task:t'}
    q['tree']['nodes'].append({'id': 'x', 'type': 'action', 'prompt': 'p', 'entry': 'normal',
                               'props': {'required': False, 'acceptance': 'a'}, 'task_ref': {'record_id': 'flow:f'}})
    q['tree']['nodes'].append({'id': 'y', 'type': 'action', 'prompt': 'p', 'entry': 'normal',
                               'props': {'required': False, 'acceptance': 'a'}, 'task_ref': {'record_id': 'task:gone'}})
    q['tree']['nodes'].append({'id': 'z', 'type': 'action', 'prompt': 'p', 'entry': 'normal',
                               'props': {'required': False, 'acceptance': 'a'},
                               'task_ref': {'record_id': 'task:t', 'hash': 'sha256:' + '5' * 64}})
    ctx = resolve_queue_context(root, q, RECORDS)
    task = ctx['tasks']['task:t']
    # Two refs to one task: a stale pin on either makes the read-through conservative.
    assert task == {'resolution': 'changed', 'status': 'done', 'actor': {'kind': 'agent', 'id': 'a'}}
    q['tree']['nodes'].reverse()
    assert resolve_queue_context(root, q, RECORDS)['tasks']['task:t']['resolution'] == 'changed'
    assert ctx['tasks']['flow:f']['resolution'] == 'unsupported'
    assert ctx['tasks']['task:gone'] == {'resolution': 'missing'}
    plain = queue()
    plain['tree']['nodes'][1].pop('execution')
    plain['tree']['nodes'][1]['task_ref'] = {'record_id': 'task:t'}
    ctx = resolve_queue_context(root, plain, RECORDS + [{'no_id': True}])
    assert ctx['tasks']['task:t'] == {'resolution': 'resolved', 'status': 'done', 'actor': {'kind': 'agent', 'id': 'a'}}
    rows = {row['id']: row for row in queue_status(plain, ctx)['steps']}
    assert rows['review']['effective_status'] == 'done'


def test_collect_refs_skips_opaque_parts():
    ref = {'kind': 'file', 'path': 'a'}
    value = {'tree': {'nodes': [{'props': {'extensions': {'x': ref}}, 'input_refs': [ref]}]},
             'receipts': [{'result': ref}], 'actor': {'kind': 'agent', 'id': 'a'}}
    assert collect_refs(value) == [ref]


def test_agent_flow_refs_resolve_as_records(root):
    """Plan agent-flows §4.4: kind agent_flow is a record of that type, pinned by hash."""
    path = root / 'harness/a.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"record_id": "agent_flow:a"}\n', encoding='utf-8')
    digest = 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
    records = RECORDS + [{'record_id': 'agent_flow:a', 'entity_type': 'agent_flow', 'path': 'harness/a.json',
                          'data': {}}]
    refs = [{'kind': 'agent_flow', 'record_id': 'agent_flow:a', 'hash': digest},
            {'kind': 'agent_flow', 'record_id': 'agent_flow:a', 'hash': 'sha256:' + '4' * 64},
            {'kind': 'agent_flow', 'record_id': 'flow:f', 'hash': digest}]
    q = queue()
    q['tree']['nodes'][0]['input_refs'] = refs
    ctx = resolve_queue_context(root, q, records)
    assert [ctx['references'][reference_key(ref)]['status'] for ref in refs] == ['resolved', 'changed', 'missing']
    assert ctx['readset']['harness/a.json'] == digest
