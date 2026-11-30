"""Pure, deterministic work_queue transitions (plan §4.3–4.5, §4.12 C–H).

``transition_queue`` never reads files, clocks or random sources and never
executes commands or policies: an error policy only changes data and step
availability. Apply-time timestamps are injected through ``now``; with
``now=None`` they are left ``null`` and listed in ``Transition.slots`` as JSON
Pointers so a planner can hash the semantic result independently of the clock.
Receipts, CAS and storage belong to the planner/apply layer (T7/T8).
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json

from jsonschema import Draft202012Validator

from todoc.application.queue_assets import queue_assets
from todoc.application.queue_model import (
    OPEN_STATES, _graph, _pointer, _queue_status, _routed_targets, _time, reference_key, validate_queue,
)
from todoc.errors import AccessError, ConflictError, ValidationError

BUILTIN_PROMPT = 'Ошибка не сопоставлена политике: направить в обработчик (route), повторить (retry) или остановить (stop)?'
TIME_FIELDS = frozenset({'created', 'updated', 'started_at', 'finished_at', 'created_at', 'at',
                         'observed_at', 'recorded_at'})
OPERATIONS = ('create', 'edit', 'status', 'step.status', 'step.retry', 'step.decide', 'step.report')
_UNRESOLVED_INCIDENT = frozenset({'awaiting_user', 'awaiting_retry', 'routed'})
_ACTIVE_QUEUE = frozenset({'open', 'in_progress'})
_LIVE_QUEUE = _ACTIVE_QUEUE | {'paused'}


@dataclass(frozen=True)
class Transition:
    after: dict
    slots: tuple[str, ...]
    outcome: dict


# --- request schemas ---------------------------------------------------------

_BASE = json.loads(queue_assets()['schema.json'])
_TIME = {'type': 'string', 'pattern': _BASE['$defs']['attempt']['properties']['started_at']['pattern'],
         'format': 'date-time'}
_TEXT = {'type': 'string', 'minLength': 1}
_STEP_STATES = _BASE['$defs']['execution']['properties']['status']['enum']


def _object(properties: dict, required: list[str], **extra) -> dict:
    return {'type': 'object', 'properties': properties, 'required': required,
            'additionalProperties': False, **extra}


def _ref(name: str) -> dict:
    return {'$ref': '#/$defs/' + name}


_NEW_NODE = {'type': 'object'}  # completed and validated as a whole after the transition
_EDIT_OPS = [
    _object({'op': {'const': 'add_node'}, 'node': {'type': 'object'}}, ['op', 'node']),
    _object({'op': {'const': 'edit_pending_node'}, 'id': _TEXT, 'set': _object({
        'prompt': _TEXT, 'props': _object({'acceptance': _TEXT, 'required': {'type': 'boolean'},
                                           'extensions': {'type': 'object'}}, [], minProperties=1),
        'input_refs': {'type': ['array', 'null'], 'items': _ref('local_ref')},
        'procedure': {'oneOf': [_ref('pinned'), {'type': 'null'}]},
        'origin': {'oneOf': [_ref('origin'), {'type': 'null'}]},
        'on_error': {'oneOf': [_ref('error_policy'), {'type': 'null'}]},
    }, [], minProperties=1)}, ['op', 'id', 'set']),
    _object({'op': {'const': 'add_edge'}, 'edge': _ref('edge')}, ['op', 'edge']),
    _object({'op': {'const': 'remove_edge'}, 'id': _TEXT}, ['op', 'id']),
    _object({'op': {'const': 'set_policy'}, 'target': _TEXT,
             'on_error': {'oneOf': [_ref('error_policy'), {'type': 'null'}]}}, ['op', 'target', 'on_error']),
    _object({'op': {'const': 'set_bindings'}, 'based_on': {'type': 'array', 'items': _ref('pinned'), 'minItems': 1},
             'conforms_to': {'type': 'array', 'items': _ref('conformance'), 'minItems': 1}},
            ['op'], minProperties=2),
]
_PAYLOADS = {
    'create': _object({
        'record_id': _BASE['properties']['record_id'], 'title': _TEXT, 'goal': _TEXT,
        'tree': _object({'nodes': {'type': 'array', 'items': _NEW_NODE}, 'edges': {'type': 'array'}},
                        ['nodes', 'edges']),
        'based_on': _BASE['properties']['based_on'], 'conforms_to': _BASE['properties']['conforms_to'],
        'on_error': _ref('error_policy'), 'path': _TEXT,
    }, ['record_id', 'title', 'goal', 'tree']),
    'edit': _object({'reason': _TEXT, 'ops': {'type': 'array', 'minItems': 1, 'items': {'oneOf': _EDIT_OPS}}},
                    ['reason', 'ops']),
    'status': _object({'status': {'enum': ['paused', 'in_progress', 'done', 'cancelled']},
                       'expected_status': _BASE['properties']['status'], 'reason': _ref('reason'),
                       'confirmation': _BASE['properties']['confirmation']}, ['status', 'expected_status']),
    'step.status': _object({'status': {'enum': [s for s in _STEP_STATES if s != 'pending']},
                            'expected_status': {'enum': _STEP_STATES}, 'attempt_id': _TEXT,
                            'reason': _ref('reason'), 'result': _ref('result'), 'error': _ref('error')},
                           ['status', 'expected_status']),
    'step.retry': _object({'expected_status': {'enum': ['failed', 'cancelled']}, 'reason': _TEXT,
                           'effect_resolution': _ref('effect_resolution')}, ['expected_status', 'reason']),
    'step.decide': _object({'incident_id': _TEXT, 'decision': {'enum': ['route', 'retry', 'stop']},
                            'reason': _TEXT, 'target': _TEXT, 'effect_resolution': _ref('effect_resolution')},
                           ['incident_id', 'decision', 'reason']),
    'step.report': _object({'attempt_id': _TEXT, 'observed_at': _TIME, 'result': _ref('result'),
                            'error': _ref('error')}, ['attempt_id', 'observed_at'],
                           oneOf=[{'required': ['result']}, {'required': ['error']}]),
}
_REQUEST = Draft202012Validator({
    '$defs': _BASE['$defs'], **_object({
        'operation': {'enum': list(OPERATIONS)}, 'request_id': _BASE['$defs']['receipt']['properties']['request_id'],
        'actor': _ref('actor'), 'node_id': _TEXT, 'payload': {'type': 'object'},
    }, ['operation', 'request_id', 'actor', 'payload']),
})
_PAYLOAD_VALIDATORS = {name: Draft202012Validator({'$defs': _BASE['$defs'], **schema})
                       for name, schema in _PAYLOADS.items()}


def _first_error(validator: Draft202012Validator, target: dict, prefix: str) -> None:
    errors = sorted(validator.iter_errors(target), key=lambda e: _pointer(e.absolute_path))
    if errors:
        raise ValidationError(f'{prefix}{_pointer(errors[0].absolute_path)}: {errors[0].message}',
                              'queue.request_invalid')


def _check_request(request: dict) -> None:
    _first_error(_REQUEST, request, '')
    _first_error(_PAYLOAD_VALIDATORS[request['operation']], request['payload'], '/payload')
    if request['operation'].startswith('step.') != ('node_id' in request):
        raise ValidationError('node_id is required exactly for step operations.', 'queue.request_invalid')


# --- helpers -------------------------------------------------------------------

def derived_id(prefix: str, *parts: str, size: int = 16) -> str:
    """Deterministic id from canonical parts; array positions never participate."""
    digest = hashlib.sha256(json.dumps(list(parts), ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    return prefix + digest[:size]


def policy_hash(node: dict, value: dict) -> str:
    basis = {'node': node.get('on_error'), 'queue': value.get('on_error')}
    return 'sha256:' + hashlib.sha256(json.dumps(basis, sort_keys=True, ensure_ascii=False,
                                                 separators=(',', ':')).encode()).hexdigest()


def select_policy(node: dict, value: dict, error: dict) -> tuple[str, dict]:
    """Ordered exact match: node rules, queue rules, node default, queue default, builtin."""
    scopes = (('node', node.get('on_error')), ('queue', value.get('on_error')))
    for scope, policy in scopes:
        for rule in (policy or {}).get('rules', []):
            if all(key in error and error[key] == expected for key, expected in rule['match'].items()):
                return f'{scope}:{rule["id"]}', deepcopy(rule['action'])
    for scope, policy in scopes:
        if policy and 'default' in policy:
            return f'{scope}:default', deepcopy(policy['default'])
    return 'builtin:ask_user', {'kind': 'ask_user', 'prompt': BUILTIN_PROMPT}


def _text(value: str, field: str) -> str:
    if not value.strip():
        raise ValidationError(field + ' must not be blank.', 'queue.request_invalid')
    return value


def _invalid(message: str) -> ConflictError:
    return ConflictError(message, 'queue.transition_invalid')


def _precondition(message: str) -> ConflictError:
    return ConflictError(message, 'queue.precondition_failed')


def _human(actor: dict, what: str) -> None:
    if actor['kind'] != 'human':
        raise AccessError(what + ' requires a human actor.', 'queue.human_required')


class _Run:
    """Mutable state of one transition: the candidate value and its time slots."""

    def __init__(self, value: dict, request: dict, context: dict, now: str | None):
        self.value = value
        self.request = request
        self.payload = request['payload']
        self.actor = deepcopy(request['actor'])
        self.context = context
        self.now = now
        self.slots: list[str] = []
        self.outcome: dict = {'operation': request['operation']}

    def stamp(self, *parts) -> str | None:
        if self.now is None:
            self.slots.append(_pointer(parts))
        return self.now

    def index(self, node_id: str) -> int:
        for i, node in enumerate(self.value['tree']['nodes']):
            if node['id'] == node_id:
                return i
        raise ValidationError('Step not found: ' + node_id, 'queue.not_found')

    def queue_in(self, allowed: frozenset[str] | set[str], action: str) -> None:
        if self.value['status'] not in allowed:
            raise _invalid(f'{action} is not allowed while the queue is {self.value["status"]}.')

    def step(self) -> tuple[int, dict]:
        i = self.index(self.request['node_id'])
        node = self.value['tree']['nodes'][i]
        if 'task_ref' in node:
            raise AccessError('This step reads a separate task; change the task through its own commands.',
                              'queue.task_readonly')
        return i, node

    def expect(self, node: dict) -> None:
        if node['execution']['status'] != self.payload['expected_status']:
            raise _precondition(f'Step is {node["execution"]["status"]}, expected {self.payload["expected_status"]}.')

    def open_attempt(self, node: dict) -> int:
        attempts = node['execution']['attempts']
        if self.payload.get('attempt_id') != attempts[-1]['attempt_id']:
            raise _precondition('attempt_id does not name the open attempt.')
        return len(attempts) - 1

    def resolved(self, refs: list[dict], code: str) -> None:
        for ref in refs:
            status = self.context.get('references', {}).get(reference_key(ref), {}).get('status', 'missing')
            if status != 'resolved':
                raise ValidationError(f'Reference is {status}: {reference_key(ref)}', code)

    def close(self, i: int, node: dict, j: int, outcome: str) -> dict:
        attempt = node['execution']['attempts'][j]
        attempt.update(outcome=outcome, finished_by=deepcopy(self.actor))
        attempt['finished_at'] = self.stamp('tree', 'nodes', i, 'execution', 'attempts', j, 'finished_at')
        return attempt


# --- step transitions ----------------------------------------------------------

def _start(run: _Run, i: int, node: dict) -> None:
    run.queue_in(_ACTIVE_QUEUE, 'Start')
    if node['execution']['status'] != 'pending':
        raise _invalid('Only a pending step can start.')
    row = _queue_status(run.value, run.context)['steps'][i]
    if not row['ready']:
        blocker = row['blockers'][0]
        raise ConflictError('Step is not ready: ' + ', '.join(b['code'] for b in row['blockers']), blocker['code'])
    attempt_id = derived_id('att-', run.value['record_id'], node['id'], run.request['request_id'])
    attempts = node['execution']['attempts']
    attempts.append({'attempt_id': attempt_id, 'actor': deepcopy(run.actor),
                     'started_at': run.stamp('tree', 'nodes', i, 'execution', 'attempts', len(attempts), 'started_at'),
                     'outcome': 'in_progress'})
    node['execution'] = {'status': 'in_progress', 'attempts': attempts}
    if run.value['status'] == 'open':
        run.value['status'] = 'in_progress'
    run.outcome['attempt_id'] = attempt_id


def _resume(run: _Run, i: int, node: dict) -> None:
    run.queue_in({'in_progress'}, 'Resume')
    run.open_attempt(node)
    row = _queue_status(run.value, run.context)['steps'][i]
    blockers = [b for b in row['blockers'] if b['code'] != 'queue.step_not_pending']
    if blockers:
        raise ConflictError('Dependencies changed: ' + ', '.join(b['code'] for b in blockers), blockers[0]['code'])
    node['execution'].pop('reason', None)
    node['execution']['status'] = 'in_progress'


def _hold(run: _Run, node: dict, state: str) -> None:
    run.queue_in({'in_progress'}, 'Waiting/blocked')
    run.open_attempt(node)
    if 'reason' not in run.payload:
        raise ValidationError(state + ' requires a structured reason.', 'queue.request_invalid')
    node['execution'].update(status=state, reason=deepcopy(run.payload['reason']))


def _check_result(run: _Run, node: dict, result: dict) -> None:
    outgoing = [e for e in run.value['tree']['edges'] if e['from'] == node['id'] and e['kind'] == 'branch']
    if node['type'] == 'question':
        branches = {e['id'] for e in outgoing}
        if not result.get('answer', '').strip():
            raise ValidationError('A question requires a non-empty answer.', 'queue.evidence_missing')
        if ('selected_edge_id' in result) != bool(branches) or result.get('selected_edge_id', '') not in branches | {''}:
            raise ValidationError('Select exactly one existing branch edge.', 'queue.evidence_missing')
        if node['mode'] == 'ask_user':
            _human(run.actor, 'Answering an ask_user question')
    elif not result['evidence_refs'] or 'answer' in result or 'selected_edge_id' in result:
        raise ValidationError('An action/terminal requires local evidence, not an answer.', 'queue.evidence_missing')
    if any(ref['kind'] not in ('file', 'record') for ref in result['evidence_refs']):
        raise ValidationError('Evidence must be a local file or record.', 'queue.evidence_missing')
    run.resolved(result['evidence_refs'], 'queue.evidence_missing')


def _finish(run: _Run, i: int, node: dict, j: int, *, result: dict | None, error: dict | None) -> None:
    if result is not None:
        _check_result(run, node, result)
        attempt = run.close(i, node, j, 'done')
        attempt['result'] = deepcopy(result)
        node['execution'] = {'status': 'done', 'attempts': node['execution']['attempts']}
        return
    attempt = run.close(i, node, j, 'failed')
    attempt['error'] = deepcopy(error)
    node['execution'] = {'status': 'failed', 'attempts': node['execution']['attempts']}
    _open_incident(run, node, attempt)


def _open_incident(run: _Run, node: dict, attempt: dict) -> None:
    rule_id, action = select_policy(node, run.value, attempt['error'])
    incident_id = derived_id('inc-', run.value['record_id'], run.request['request_id'])
    incident = {'incident_id': incident_id, 'node_id': node['id'], 'attempt_id': attempt['attempt_id'],
                'error': deepcopy(attempt['error']), 'matched_rule_id': rule_id,
                'policy_hash': policy_hash(node, run.value), 'selected_action': action,
                'created_at': run.stamp('incidents', len(run.value['incidents']), 'created_at'),
                'status': {'route': 'routed', 'ask_user': 'awaiting_user', 'retry': 'awaiting_retry',
                           'stop': 'stopped'}[action['kind']], 'decisions': []}
    if action['kind'] == 'route' and not _handler_available(run.value, action['target']):
        # Keep the observed error; a used handler is never silently reset.
        incident.update(status='awaiting_user', reason={
            'code': 'handler_unavailable', 'message': 'Handler already used: ' + action['target']})
    run.value['incidents'].append(incident)
    run.outcome.update(incident_id=incident_id, incident_status=incident['status'])


def _handler_available(value: dict, target: str) -> bool:
    return target not in {used for used, _ in _routed_targets(value)}


def _step_status(run: _Run) -> None:
    i, node = run.step()
    run.expect(node)
    state, current = run.payload['status'], node['execution']['status']
    if state == 'cancelled':
        _cancel_step(run, i, node)
    elif current not in OPEN_STATES:
        if state != 'in_progress':
            raise _invalid(f'{current} → {state} is not a step transition.')
        _start(run, i, node)
    elif state == 'in_progress':
        if current == 'in_progress':
            raise _invalid('Step is already in progress.')
        _resume(run, i, node)
    elif state in ('waiting', 'blocked'):
        _hold(run, node, state)
    else:
        run.queue_in({'in_progress'}, 'Finishing a step (use report while paused)')
        j = run.open_attempt(node)
        field = 'result' if state == 'done' else 'error'
        if field not in run.payload:
            raise ValidationError(state + ' requires ' + field + '.', 'queue.request_invalid')
        _finish(run, i, node, j, result=run.payload.get('result'), error=run.payload.get('error'))
    run.outcome.update(node_id=node['id'], status=node['execution']['status'])


def _cancel_step(run: _Run, i: int, node: dict) -> None:
    run.queue_in(_LIVE_QUEUE, 'Cancelling a step')
    execution = node['execution']
    if execution['status'] not in OPEN_STATES | {'pending', 'failed'}:
        raise _invalid(f'{execution["status"]} → cancelled is not a step transition.')
    if 'reason' not in run.payload:
        raise ValidationError('Cancellation requires a structured reason.', 'queue.request_invalid')
    if execution['status'] in OPEN_STATES:
        run.close(i, node, run.open_attempt(node), 'cancelled')
    for k, incident in enumerate(run.value['incidents']):
        if incident['node_id'] == node['id'] and incident['status'] in _UNRESOLVED_INCIDENT:
            _decide(run, k, incident, 'stop', run.payload['reason']['message'])
    node['execution'] = {'status': 'cancelled', 'attempts': execution['attempts'],
                         'reason': deepcopy(run.payload['reason'])}


def _descendants(value: dict, node_id: str) -> set[str]:
    _, _, outgoing = _graph(value, lambda *args: None)
    seen, todo = set(), [node_id]
    while todo:
        for edge in outgoing[todo.pop()]:
            if edge['to'] not in seen:
                seen.add(edge['to'])
                todo.append(edge['to'])
    return seen


def _started(value: dict, context: dict, node_id: str) -> bool:
    node = next(n for n in value['tree']['nodes'] if n['id'] == node_id)
    if 'task_ref' in node:
        return context.get('tasks', {}).get(node['task_ref']['record_id'], {}).get('status') == 'done'
    return bool(node['execution']['attempts'])


def _reopen(run: _Run, node: dict) -> None:
    if any(_started(run.value, run.context, d) for d in _descendants(run.value, node['id'])):
        raise ConflictError('Later steps already used this outcome; append new steps with repeat_of.',
                            'queue.replan_required')
    node['execution'] = {'status': 'pending', 'attempts': node['execution']['attempts']}


def _retry(run: _Run) -> None:
    i, node = run.step()
    run.expect(node)
    attempts = node['execution']['attempts']
    if attempts and attempts[-1]['outcome'] == 'failed':
        k, incident = next((k, x) for k, x in enumerate(run.value['incidents'])
                           if x['attempt_id'] == attempts[-1]['attempt_id'])
        run.payload = {**run.payload, 'incident_id': incident['incident_id'], 'decision': 'retry'}
        _step_decide(run)
        return
    run.queue_in(_ACTIVE_QUEUE, 'Retry')
    _reopen(run, node)
    run.outcome.update(node_id=node['id'], status='pending', reason=_text(run.payload['reason'], 'reason'),
                       actor=deepcopy(run.actor))


def _effect_safe(run: _Run, incident: dict) -> None:
    resolution = run.payload.get('effect_resolution')
    if incident['error']['effect_state'] == 'not_applied' and resolution is None:
        return
    if resolution is None:
        raise ValidationError('The external effect is ' + incident['error']['effect_state']
                              + '; record effect_resolution before retrying.', 'queue.effect_unknown')
    if resolution['decision'] == 'repeat_authorized':
        _human(resolution['actor'], 'Authorizing a repeat')
    elif not resolution['evidence_refs']:
        raise ValidationError('not_applied requires evidence.', 'queue.effect_unknown')
    run.resolved(resolution['evidence_refs'], 'queue.effect_unknown')


def _handler_done(run: _Run, incident: dict) -> None:
    targets = [d['target'] for d in incident['decisions'] if d['decision'] == 'route']
    if incident['selected_action']['kind'] == 'route' and 'reason' not in incident:
        targets.insert(0, incident['selected_action']['target'])
    status = _queue_status(run.value, run.context)
    rows = {row['id']: row for row in status['steps']}
    nodes = {n['id']: n for n in run.value['tree']['nodes']}
    for target in targets:
        for member in {target} | _descendants(run.value, target):
            row = rows[member]
            if (row['activation'] != 'inactive' and nodes[member]['props'].get('required', True)
                    and row['effective_status'] != 'done'):
                raise _precondition('Handler step is not done yet: ' + member)


def _decide(run: _Run, k: int, incident: dict, decision: str, reason: str, extra: dict | None = None) -> None:
    entry = {'request_id': run.request['request_id'], 'actor': deepcopy(run.actor),
             'at': run.stamp('incidents', k, 'decisions', len(incident['decisions']), 'at'),
             'decision': decision, 'reason': _text(reason, 'reason'), **deepcopy(extra or {})}
    incident['decisions'].append(entry)
    incident['status'] = {'route': 'routed', 'retry': 'resolved', 'stop': 'stopped'}[decision]


def _step_decide(run: _Run) -> None:
    i, node = run.step()
    found = [(k, x) for k, x in enumerate(run.value['incidents']) if x['incident_id'] == run.payload['incident_id']]
    if not found or found[0][1]['node_id'] != node['id']:
        raise ValidationError('Incident not found for this step.', 'queue.not_found')
    k, incident = found[0]
    decision = run.payload['decision']
    run.queue_in(_ACTIVE_QUEUE if decision == 'retry' else _LIVE_QUEUE, 'Decision ' + decision)
    if incident['status'] == 'resolved':
        raise _invalid('Incident is already resolved.')
    if incident['status'] in ('awaiting_user', 'stopped'):
        _human(run.actor, 'Deciding an incident awaiting a person')
    if incident['status'] == 'routed':
        _handler_done(run, incident)
    extra = {}
    if decision == 'route':
        target = run.payload.get('target')
        nodes = {n['id']: n for n in run.value['tree']['nodes']}
        if target is None or nodes.get(target, {}).get('entry') != 'on_error':
            raise ValidationError('route requires a target error-entry step.', 'queue.request_invalid')
        if not _handler_available(run.value, target):
            raise ConflictError('Handler already used; add a new handler with repeat_of.', 'queue.handler_unavailable')
        if node['execution']['status'] != 'failed':
            raise _invalid('Only a failed step can be routed to a handler.')
        extra['target'] = target
    elif decision == 'retry':
        _effect_safe(run, incident)
        if 'effect_resolution' in run.payload:
            extra['effect_resolution'] = run.payload['effect_resolution']
        _reopen(run, node)
    _decide(run, k, incident, decision, run.payload['reason'], extra)
    run.outcome.update(node_id=node['id'], incident_id=incident['incident_id'], incident_status=incident['status'],
                       status=node['execution']['status'])


def _report(run: _Run) -> None:
    i, node = run.step()
    attempts = node['execution']['attempts']
    found = [j for j, a in enumerate(attempts) if a['attempt_id'] == run.payload['attempt_id']]
    if not found:
        raise ValidationError('Attempt not found for this step.', 'queue.not_found')
    j = found[0]
    attempt = attempts[j]
    if _time(run.payload['observed_at']) < _time(attempt['started_at']):
        raise ValidationError('observed_at precedes the attempt start.', 'queue.request_invalid')
    run.queue_in(_LIVE_QUEUE | {'cancelled'}, 'Reporting')
    if attempt['outcome'] == 'in_progress' and run.value['status'] == 'paused':
        _finish(run, i, node, j, result=run.payload.get('result'), error=run.payload.get('error'))
    elif attempt['outcome'] == 'cancelled':
        report = {'request_id': run.request['request_id'], 'actor': deepcopy(run.actor),
                  'observed_at': run.payload['observed_at']}
        reports = attempt.setdefault('late_reports', [])
        report['recorded_at'] = run.stamp('tree', 'nodes', i, 'execution', 'attempts', j, 'late_reports',
                                          len(reports), 'recorded_at')
        for field in ('result', 'error'):
            if field in run.payload:
                report[field] = deepcopy(run.payload[field])
        reports.append(report)
    else:
        raise _invalid('Report closes an open attempt while paused or annotates a cancelled one; use step status.')
    run.outcome.update(node_id=node['id'], attempt_id=attempt['attempt_id'], status=node['execution']['status'])


# --- queue-level transitions -----------------------------------------------------

def _queue_status_change(run: _Run) -> None:
    value, state = run.value, run.payload['status']
    if value['status'] != run.payload['expected_status']:
        raise _precondition(f'Queue is {value["status"]}, expected {run.payload["expected_status"]}.')
    if state in ('paused', 'in_progress'):
        run.queue_in(_ACTIVE_QUEUE if state == 'paused' else {'paused'}, 'Status ' + state)
        if 'reason' not in run.payload:
            raise ValidationError('Pause/resume requires a structured reason.', 'queue.request_invalid')
        value['status_reason'] = deepcopy(run.payload['reason'])
        has_attempts = any(n.get('execution', {}).get('attempts') for n in value['tree']['nodes'])
        value['status'] = 'paused' if state == 'paused' else ('in_progress' if has_attempts else 'open')
    else:
        run.queue_in(_LIVE_QUEUE, 'Status ' + state)
        confirmation = run.payload.get('confirmation')
        if confirmation is None:
            raise AccessError('Closing a queue requires explicit human confirmation.', 'queue.confirmation_required')
        _human(confirmation['actor'], 'Closing a queue')
        _text(confirmation['reason'], 'confirmation.reason')
        if state == 'done':
            blockers = _queue_status(value, run.context)['finish_blockers']
            if blockers:
                raise ConflictError('Queue cannot finish: ' + ', '.join(b['code'] for b in blockers),
                                    blockers[0]['code'])
        else:
            _cancel_queue(run, confirmation['reason'])
        value.update(status=state, confirmation=deepcopy(confirmation))
    run.outcome['status'] = value['status']


def _cancel_queue(run: _Run, reason: str) -> None:
    rows = _queue_status(run.value, run.context)['steps']
    for i, (node, row) in enumerate(zip(run.value['tree']['nodes'], rows)):
        if ('execution' in node and row['activation'] == 'active'
                and node['execution']['status'] in OPEN_STATES | {'pending'}):
            if node['execution']['status'] in OPEN_STATES:
                run.close(i, node, len(node['execution']['attempts']) - 1, 'cancelled')
            node['execution'] = {'status': 'cancelled', 'attempts': node['execution']['attempts'],
                                 'reason': {'code': 'queue_cancelled', 'message': reason}}
    for k, incident in enumerate(run.value['incidents']):
        if incident['status'] in _UNRESOLVED_INCIDENT:
            _decide(run, k, incident, 'stop', reason)


# --- edit and create -------------------------------------------------------------

def _new_node(raw: dict) -> dict:
    node = deepcopy(raw)
    if 'execution' in node:
        raise ValidationError('New steps start pending; execution is engine-owned.', 'queue.request_invalid')
    if 'task_ref' not in node:
        node['execution'] = {'status': 'pending', 'attempts': []}
    return node


def _untouched(run: _Run, node_id: str) -> None:
    for member in {node_id} | _descendants(run.value, node_id):
        if _started(run.value, run.context, member):
            raise ConflictError('Step or a later step already started: ' + member, 'queue.replan_required')


def _edge_change(run: _Run, edge: dict) -> None:
    run.index(edge['to'])
    _untouched(run, edge['to'])
    if edge['kind'] == 'branch' and _started(run.value, run.context, edge['from']):
        raise ConflictError('A started question keeps its branches.', 'queue.replan_required')


def _edit(run: _Run) -> None:
    run.queue_in(_LIVE_QUEUE, 'Edit')
    _text(run.payload['reason'], 'reason')
    value = run.value
    for op in run.payload['ops']:
        kind = op['op']
        if kind == 'add_node':
            value['tree']['nodes'].append(_new_node(op['node']))
        elif kind == 'edit_pending_node':
            node = value['tree']['nodes'][run.index(op['id'])]
            if node.get('execution', {}).get('attempts', [None]) or node['execution']['status'] != 'pending':
                raise ConflictError('Only a pending step without attempts can be edited.', 'queue.replan_required')
            changes = deepcopy(op['set'])
            props = changes.pop('props', {})
            if props.get('required') is False and node['props'].get('required', True):
                raise ConflictError('A required step cannot become optional.', 'queue.transition_invalid')
            node['props'].update(props)
            for field, new in changes.items():
                if new is None:
                    node.pop(field, None)
                else:
                    node[field] = new
        elif kind == 'add_edge':
            run.index(op['edge']['from'])
            _edge_change(run, op['edge'])
            value['tree']['edges'].append(deepcopy(op['edge']))
        elif kind == 'remove_edge':
            found = [e for e in value['tree']['edges'] if e['id'] == op['id']]
            if not found:
                raise ValidationError('Edge not found: ' + op['id'], 'queue.not_found')
            _edge_change(run, found[0])
            value['tree']['edges'].remove(found[0])
        elif kind == 'set_policy':
            owner = value if op['target'] == 'queue' else value['tree']['nodes'][run.index(op['target'])]
            if op['on_error'] is None:
                owner.pop('on_error', None)
            else:
                owner['on_error'] = deepcopy(op['on_error'])
        else:
            for field in ('based_on', 'conforms_to'):
                existing = value.setdefault(field, [])
                keys = {reference_key(item['ref']) for item in existing}
                for item in op.get(field, []):
                    if reference_key(item['ref']) in keys:
                        raise ConflictError('Binding already declared; bindings are append-only.',
                                            'queue.transition_invalid')
                    keys.add(reference_key(item['ref']))
                    existing.append(deepcopy(item))
                if not existing:
                    value.pop(field)
    run.outcome.update(reason=run.payload['reason'], ops=len(run.payload['ops']))


def _create(request: dict, run: _Run) -> dict:
    draft = request['payload']
    value = {'schema_version': 1, 'record_id': draft['record_id'], 'entity_type': 'work_queue',
             'title': draft['title'], 'goal': draft['goal'], 'status': 'open', 'revision': 1,
             'created': run.stamp('created'), 'updated': None, 'created_by': deepcopy(run.actor),
             'tree': {'nodes': [_new_node(n) for n in draft['tree']['nodes']],
                      'edges': deepcopy(draft['tree']['edges'])},
             'receipts': [], 'incidents': []}
    for field in ('based_on', 'conforms_to', 'on_error'):
        if field in draft:
            value[field] = deepcopy(draft[field])
    run.value = value
    run.outcome.update(queue_id=value['record_id'], status='open')
    return value


_HANDLERS = {'edit': _edit, 'status': _queue_status_change, 'step.status': _step_status,
             'step.retry': _retry, 'step.decide': _step_decide, 'step.report': _report}


def transition_queue(value: dict | None, request: dict, *, context: dict, now: str | None) -> Transition:
    """Apply one request to a valid snapshot and return the candidate (§4.12 C).

    ``value`` is ``None`` only for ``create``. The input is never mutated. The
    result with a concrete ``now`` is fully validated; with ``now=None`` the
    caller validates ``validation_copy`` of it. Receipts are added by the caller.
    """
    _check_request(request)
    if (value is None) != (request['operation'] == 'create'):
        raise ValidationError('create needs no snapshot; other operations need one.', 'queue.request_invalid')
    if value is not None:
        diagnostics = validate_queue(value, path='')
        if diagnostics:
            raise ValidationError('Current queue snapshot is invalid: ' + diagnostics[0]['message'],
                                  diagnostics[0]['code'])
    run = _Run(deepcopy(value), request, context, now)
    if value is None:
        after = _create(request, run)
    else:
        _HANDLERS[request['operation']](run)
        after = run.value
        after['revision'] += 1
    after['updated'] = run.stamp('updated')
    run.outcome.setdefault('queue_id', after['record_id'])
    run.outcome.update(revision=after['revision'], queue_status=after['status'])
    if now is not None:
        diagnostics = validate_queue(after, path='')
        if diagnostics:
            raise ValidationError('Resulting queue is invalid: ' + diagnostics[0]['message'], diagnostics[0]['code'])
    return Transition(after, tuple(run.slots), run.outcome)


def _timestamps(item) -> list[str]:
    found = []
    if isinstance(item, dict):
        for key, child in item.items():
            if key in TIME_FIELDS and isinstance(child, str):
                found.append(child)
            elif key not in ('receipts', 'extensions'):
                found.extend(_timestamps(child))
    elif isinstance(item, list):
        for child in item:
            found.extend(_timestamps(child))
    return found


def latest_timestamp(value: dict) -> str | None:
    """Maximum stored timestamp; apply-time ``now`` must not precede it (§4.12 J)."""
    stamps = _timestamps(value)
    return max(stamps, key=_time) if stamps else None


def fill_slots(value: dict, slots: tuple[str, ...], now: str) -> dict:
    """Copy of ``value`` with every apply-time slot set to ``now``."""
    filled = deepcopy(value)
    for pointer in slots:
        parts = [p.replace('~1', '/').replace('~0', '~') for p in pointer.split('/')[1:]]
        target = filled
        for part in parts[:-1]:
            target = target[int(part)] if isinstance(target, list) else target[part]
        target[parts[-1]] = now
    return filled


def validation_copy(value: dict, slots: tuple[str, ...], *, floor: str = '1970-01-01T00:00:00Z') -> dict:
    """Deterministic schema-valid copy for preview; never written or hashed."""
    return fill_slots(value, slots, latest_timestamp(value) or floor)
