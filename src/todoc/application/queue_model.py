"""Pure work_queue invariants and deterministic DAG readiness.

No file reads, source mutation, reference resolution or command execution occur
inside these functions. Context is supplied by the resolver/use-case. Local
paths are data, never evaluated here. The packaged schema is loaded once when
this module is imported, not from a dataset's mutable type directory.
"""
from __future__ import annotations

from collections import Counter, deque
from copy import deepcopy
from datetime import datetime
import json
import ntpath

from jsonschema import Draft202012Validator, FormatChecker

from todoc.application.queue_assets import queue_assets
from todoc.errors import ValidationError

_FORMATS = FormatChecker()


@_FORMATS.checks('date-time', raises=ValueError)
def _valid_time(value):
    # jsonschema's built-in date-time check otherwise depends on an optional
    # rfc3339 extra. UTC syntax is separately constrained by the queue schema.
    return not isinstance(value, str) or bool(datetime.fromisoformat(value.replace('Z', '+00:00')))


_SCHEMA = Draft202012Validator(json.loads(queue_assets()['schema.json']), format_checker=_FORMATS)
OPEN_STATES = frozenset({'in_progress', 'waiting', 'blocked'})
TASK_STATES = {'open': 'pending', 'in_progress': 'in_progress', 'done': 'done', 'cancelled': 'cancelled'}


def reference_key(ref: dict) -> str:
    """Canonical key for context.references; includes an optional pinned hash."""
    return json.dumps(ref, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def _pointer(parts) -> str:
    return ''.join('/' + str(part).replace('~', '~0').replace('/', '~1') for part in parts)


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def _graph(value: dict, emit) -> tuple[list[str], dict, dict]:
    nodes = {n['id']: n for n in value['tree']['nodes']}
    incoming = {id: [] for id in nodes}
    outgoing = {id: [] for id in nodes}
    for i, edge in enumerate(value['tree']['edges']):
        if edge['from'] not in nodes or edge['to'] not in nodes:
            emit('graph_dangling', f'/tree/edges/{i}', 'Edge endpoint does not exist.')
        else:
            incoming[edge['to']].append(edge)
            outgoing[edge['from']].append(edge)
    degree = {id: len(edges) for id, edges in incoming.items()}
    ready = deque(id for id in nodes if not degree[id])
    order = []
    while ready:
        id = ready.popleft()
        order.append(id)
        for edge in outgoing[id]:
            degree[edge['to']] -= 1
            if not degree[edge['to']]:
                ready.append(edge['to'])
    if len(order) != len(nodes):
        emit('graph_cycle', '/tree/edges', 'Dependency/branch edges must form a DAG.')
    return order, incoming, outgoing


def _routed_targets(value: dict) -> list[tuple[str, str]]:
    targets = []
    for i, incident in enumerate(value['incidents']):
        action = incident['selected_action']
        if action['kind'] == 'route' and incident.get('reason', {}).get('code') != 'handler_unavailable':
            targets.append((action['target'], f'/incidents/{i}/selected_action/target'))
        for j, decision in enumerate(incident['decisions']):
            if decision['decision'] == 'route' and 'target' in decision:
                targets.append((decision['target'], f'/incidents/{i}/decisions/{j}/target'))
    return targets


def _unique(items, field, pointer, emit):
    seen = set()
    for i, item in enumerate(items):
        if item[field] in seen:
            emit('duplicate_id', f'{pointer}/{i}/{field}', 'Duplicate ' + field + '.')
        seen.add(item[field])


def _validate_components(value, incoming, outgoing, emit):
    nodes = {n['id']: n for n in value['tree']['nodes']}
    indices = {n['id']: i for i, n in enumerate(value['tree']['nodes'])}
    remaining = set(nodes)
    while remaining:
        todo = [min(remaining)]
        component = set()
        while todo:
            id = todo.pop()
            if id in component:
                continue
            component.add(id)
            todo.extend(e['from'] for e in incoming[id])
            todo.extend(e['to'] for e in outgoing[id])
        remaining -= component
        roots = [nodes[id] for id in component if not incoming[id]]
        errors = [n for n in roots if n.get('entry') == 'on_error']
        if errors and (len(roots) != 1 or len(errors) != 1):
            emit('graph_component_invalid', '/tree', 'An error component must have exactly one error root.')
    for id, n in nodes.items():
        p = f'/tree/nodes/{indices[id]}'
        if bool(incoming[id]) == ('entry' in n):
            emit('graph_component_invalid', p + '/entry', 'Only roots must declare entry normal/on_error.')
        branches = [e for e in outgoing[id] if e['kind'] == 'branch']
        if branches and (n['type'] != 'question' or len(branches) < 2):
            emit('graph_branch_invalid', p, 'Branch edges require a question with at least two choices.')
        if (n['type'] == 'question') != ('mode' in n):
            emit('graph_branch_invalid', p + '/mode', 'Only questions must declare a question mode.')
        if 'task_ref' in n and (n['type'] != 'action' or branches or 'on_error' in n):
            emit('task_readonly', p, 'A task reference is an action without branch or error policy.')
        if 'repeat_of' in n and (n['repeat_of'] not in nodes or n['repeat_of'] == id):
            emit('reference_missing', p + '/repeat_of', 'repeat_of must name another existing step.')


def _validate_policy(policy, pointer, nodes, emit):
    _unique(policy['rules'], 'id', pointer + '/rules', emit)
    actions = [(r['action'], f'{pointer}/rules/{i}/action') for i, r in enumerate(policy['rules'])]
    if 'default' in policy:
        actions.append((policy['default'], pointer + '/default'))
    for action, p in actions:
        if action['kind'] == 'route' and nodes.get(action['target'], {}).get('entry') != 'on_error':
            emit('policy_invalid', p + '/target', 'Route target must be an error entry.')


def _validate_result(node, attempt, pointer, outgoing, emit):
    result = attempt.get('result')
    if not result:
        emit('evidence_missing', pointer + '/result', 'Done requires a result.')
        return
    if node['type'] == 'question':
        branches = {e['id'] for e in outgoing if e['kind'] == 'branch'}
        if (not result.get('answer', '').strip()
                or (branches and result.get('selected_edge_id') not in branches)
                or (not branches and 'selected_edge_id' in result)
                or (node['mode'] == 'ask_user' and attempt.get('finished_by', {}).get('kind') != 'human')):
            emit('evidence_missing', pointer + '/result', 'Question requires an explicit answer/valid choice and decision actor.')
    elif not result['evidence_refs'] or 'answer' in result or 'selected_edge_id' in result:
        emit('evidence_missing', pointer + '/result', 'An action/terminal requires evidence, not a question answer.')
    for i, ref in enumerate(result['evidence_refs']):
        if ref['kind'] not in ('file', 'record'):
            emit('evidence_missing', f'{pointer}/result/evidence_refs/{i}', 'Evidence must be a local file or record.')


def _validate_execution(value, outgoing, emit):
    attempts = {}
    for i, node in enumerate(value['tree']['nodes']):
        if 'execution' not in node:
            continue
        execution = node['execution']
        p = f'/tree/nodes/{i}/execution'
        previous = _time(value['created'])
        open_indices = []
        for j, attempt in enumerate(execution['attempts']):
            ap = f'{p}/attempts/{j}'
            aid = attempt['attempt_id']
            if aid in attempts:
                emit('duplicate_id', ap + '/attempt_id', 'Attempt ids must be globally unique.')
            attempts[aid] = (node['id'], attempt)
            start = _time(attempt['started_at'])
            finish = _time(attempt.get('finished_at', attempt['started_at']))
            if not previous <= start <= finish <= _time(value['updated']):
                emit('time_invalid', ap, 'Attempt timestamps are out of order or outside queue lifetime.')
            previous = finish
            is_open = attempt['outcome'] == 'in_progress'
            if is_open:
                open_indices.append(j)
            if is_open == ('finished_at' in attempt) or is_open == ('finished_by' in attempt):
                emit('execution_invalid', ap, 'Closed attempts need finished_at/finished_by; open attempts must omit them.')
            outcome = attempt['outcome']
            if ('result' in attempt) != (outcome == 'done') or ('error' in attempt) != (outcome == 'failed'):
                emit('execution_invalid', ap, 'Result/error must agree with attempt outcome.')
            if outcome == 'done':
                _validate_result(node, attempt, ap, outgoing[node['id']], emit)
            reports = attempt.get('late_reports', [])
            _unique(reports, 'request_id', ap + '/late_reports', emit)
            for k, report in enumerate(reports):
                if (outcome != 'cancelled' or not start <= _time(report['observed_at'])
                        <= _time(report['recorded_at']) <= _time(value['updated'])):
                    emit('time_invalid', f'{ap}/late_reports/{k}', 'Late reports belong to cancelled attempts and valid observed/recorded times.')
        state = execution['status']
        if state in OPEN_STATES:
            if open_indices != [len(execution['attempts']) - 1]:
                emit('execution_invalid', p, 'An active step must have exactly one final open attempt.')
        elif open_indices:
            emit('execution_invalid', p, 'A non-active step cannot have an open attempt.')
        last = execution['attempts'][-1]['outcome'] if execution['attempts'] else None
        allowed = {'pending': {None, 'failed', 'cancelled'}, 'done': {'done'}, 'failed': {'failed'},
                   'cancelled': {None, 'failed', 'cancelled'}}
        if state in allowed and last not in allowed[state]:
            emit('execution_invalid', p, 'Step status disagrees with the last attempt.')
        if state in {'waiting', 'blocked', 'cancelled'} and 'reason' not in execution:
            emit('execution_invalid', p + '/reason', 'This state requires a structured reason.')
    return attempts


def _validate_incidents(value, attempts, nodes, emit):
    _unique(value['incidents'], 'incident_id', '/incidents', emit)
    seen_attempts = set()
    for i, incident in enumerate(value['incidents']):
        p = f'/incidents/{i}'
        aid = incident['attempt_id']
        source = attempts.get(aid)
        if (not source or source[0] != incident['node_id'] or source[1]['outcome'] != 'failed'
                or source[1].get('error') != incident['error'] or aid in seen_attempts):
            emit('incident_invalid', p, 'Incident must uniquely preserve its failed attempt and error.')
        seen_attempts.add(aid)
        if incident['status'] == 'resolved':
            if not incident['decisions'] or incident['decisions'][-1]['decision'] != 'retry':
                emit('incident_invalid', p + '/status', 'Resolved requires an explicit retry decision.')
        elif source:
            execution = nodes[source[0]]['execution']
            allowed_states = {'failed', 'cancelled'} if incident['status'] == 'stopped' else {'failed'}
            if execution['attempts'][-1]['attempt_id'] != aid or execution['status'] not in allowed_states:
                emit('incident_invalid', p + '/status', 'An unresolved/stopped incident cannot be bypassed by a new attempt.')
        prior = _time(incident['created_at'])
        if (not _time(value['created']) <= prior <= _time(value['updated'])
                or (source and _time(source[1].get('finished_at', source[1]['started_at'])) > prior)):
            emit('time_invalid', p + '/created_at', 'Incident time does not follow its attempt.')
        _unique(incident['decisions'], 'request_id', p + '/decisions', emit)
        for j, decision in enumerate(incident['decisions']):
            at = _time(decision['at'])
            if not prior <= at <= _time(value['updated']):
                emit('time_invalid', f'{p}/decisions/{j}/at', 'Decision time is out of order.')
            prior = at
            if (decision['decision'] == 'route') != ('target' in decision):
                emit('incident_invalid', f'{p}/decisions/{j}', 'Only route decisions require a target.')
    for aid, (_, attempt) in attempts.items():
        if attempt['outcome'] == 'failed' and aid not in seen_attempts:
            emit('incident_invalid', '/incidents', 'Every failed attempt requires an incident.')
    targets = _routed_targets(value)
    seen_targets = set()
    for target, pointer in targets:
        if nodes.get(target, {}).get('entry') != 'on_error' or target in seen_targets:
            emit('incident_invalid', pointer, 'Handlers must exist and cannot be reused.')
        seen_targets.add(target)


def validate_queue(value: dict, *, path: str) -> list[dict]:
    """Schema and snapshot invariants; no claim of authenticating past actions."""
    diagnostics = []
    def emit(code, pointer, message):
        diagnostics.append({'code': 'queue.' + code, 'severity': 'error', 'path': path,
                            'location': {'pointer': pointer}, 'message': message})
    errors = sorted(_SCHEMA.iter_errors(value), key=lambda error: _pointer(error.absolute_path))
    for error in errors:
        emit('schema_invalid', _pointer(error.absolute_path), error.message)
    if errors:
        return diagnostics
    # JSON Schema minLength does not reject whitespace-only managing strings.
    def strings(item, parts):
        if isinstance(item, dict):
            if item.get('kind') in ('file', 'skill') and 'path' in item:
                raw = item['path']
                if (ntpath.splitdrive(raw)[0] or raw.startswith('/') or '\\' in raw
                        or any(p in ('', '.', '..', '.git', '.todoc') for p in raw.split('/'))):
                    emit('reference_invalid', _pointer(parts + ['path']), 'Reference path must be safe and relative.')
            for key, child in item.items():
                if key != 'extensions' and not (parts[:1] == ['receipts'] and key == 'result'):
                    strings(child, parts + [key])
        elif isinstance(item, list):
            for i, child in enumerate(item):
                strings(child, parts + [i])
        elif isinstance(item, str) and not item.strip():
            emit('schema_invalid', _pointer(parts), 'Managing strings must not be blank.')
    strings(value, [])
    _unique(value['tree']['nodes'], 'id', '/tree/nodes', emit)
    _unique(value['tree']['edges'], 'id', '/tree/edges', emit)
    order, incoming, outgoing = _graph(value, emit)
    if diagnostics:
        return diagnostics
    nodes = {n['id']: n for n in value['tree']['nodes']}
    _validate_components(value, incoming, outgoing, emit)
    if _time(value['created']) > _time(value['updated']):
        emit('time_invalid', '/updated', 'updated precedes created.')
    for policy, pointer in [(value.get('on_error'), '/on_error')] + [
            (n.get('on_error'), f'/tree/nodes/{i}/on_error') for i, n in enumerate(value['tree']['nodes'])]:
        if policy is not None:
            _validate_policy(policy, pointer, nodes, emit)
    # Component/mode errors must be reported before typed attempt validation.
    if diagnostics:
        return diagnostics
    attempts = _validate_execution(value, outgoing, emit)
    _validate_incidents(value, attempts, nodes, emit)
    for field in ('request_id', 'change_id', 'revision'):
        _unique(value['receipts'], field, '/receipts', emit)
    prior = 0
    for i, receipt in enumerate(value['receipts']):
        if not prior < receipt['revision'] <= value['revision']:
            emit('receipt_invalid', f'/receipts/{i}/revision', 'Receipt revisions must be increasing and within the queue revision.')
        prior = receipt['revision']
    if not diagnostics:
        _validate_queue_state(value, attempts, emit)
    return diagnostics


def _validate_queue_state(value, attempts, emit):
    state = value['status']
    if state == 'open' and attempts:
        emit('execution_invalid', '/status', 'A queue with local attempts is no longer open.')
    if state == 'paused' and 'status_reason' not in value:
        emit('execution_invalid', '/status_reason', 'Pause requires a structured reason.')
    if state not in ('done', 'cancelled'):
        return
    confirmation = value.get('confirmation', {})
    if confirmation.get('actor', {}).get('kind') != 'human':
        emit('confirmation_required', '/confirmation', 'A terminal queue requires explicit human confirmation.')
    # External task/evidence truth cannot be inferred from this snapshot. Assume
    # task completion here ONLY to check intrinsic state; queue_status/use-cases
    # still require actual supplied resolver context before authorizing done.
    context = {'tasks': {n['task_ref']['record_id']: {'status': 'done'}
                         for n in value['tree']['nodes'] if 'task_ref' in n}}
    status = _queue_status(value, context)
    if state == 'done':
        for blocker in status['finish_blockers']:
            if blocker['code'] != 'queue.terminal' and not blocker['code'].startswith('queue.reference_'):
                emit(blocker['code'][6:], '/status', 'Terminal snapshot has an unsatisfied intrinsic finish condition.')
    else:
        for n, row in zip(value['tree']['nodes'], status['steps']):
            if ('execution' in n and row['activation'] == 'active'
                    and n['execution']['status'] in OPEN_STATES | {'pending'}):
                emit('execution_invalid', '/status', 'Cancelled queues must close active local work.')
        if any(i['status'] not in ('stopped', 'resolved') for i in value['incidents']):
            emit('incident_invalid', '/incidents', 'Cancellation must resolve outstanding incidents.')


def _effective(node, context):
    if 'task_ref' not in node:
        return node['execution']['status'], {}, []
    task = context.get('tasks', {}).get(node['task_ref']['record_id'])
    if task is None:
        return 'blocked', {}, [{'code': 'queue.reference_missing'}]
    if task.get('resolution', 'resolved') != 'resolved':
        return 'blocked', task, [{'code': 'queue.reference_' + task['resolution']}]
    state = TASK_STATES.get(task.get('status'))
    return state or 'blocked', task, [] if state else [{'code': 'queue.task_status_unknown'}]


def _reference_blockers(refs, context):
    blockers = []
    for ref in refs:
        resolution = context.get('references', {}).get(reference_key(ref), {}).get('status', 'missing')
        if resolution != 'resolved':
            blockers.append({'code': 'queue.reference_' + resolution, 'ref': deepcopy(ref)})
    return blockers


def queue_status(value: dict, context: dict) -> dict:
    """Explain all step activation/readiness and independent finish conditions.

    Context: tasks maps record_id to source data + optional resolution; references
    maps reference_key(ref) to {status: resolved|missing|changed|unsupported}.
    Missing context is conservatively unresolved. Conformance is never verified
    by this module: this release deliberately has no checking capability.
    """
    diagnostics = validate_queue(value, path='')
    if diagnostics:
        raise ValidationError(diagnostics[0]['message'], diagnostics[0]['code'])
    return _queue_status(value, context)


def _queue_status(value: dict, context: dict) -> dict:
    order, incoming, outgoing = _graph(value, lambda *args: None)
    nodes = {n['id']: n for n in value['tree']['nodes']}
    rows = {}
    routed = {target for target, _ in _routed_targets(value)}
    finish_blockers = []
    for id in order:
        node = nodes[id]
        status, source, errors = _effective(node, context)
        blockers = [{'node_id': id, **error} for error in errors]
        edge_states = []
        for edge in incoming[id]:
            parent = rows[edge['from']]
            state = parent['activation']
            if edge['kind'] == 'branch' and state == 'active':
                if parent['effective_status'] != 'done':
                    state = 'unresolved'
                else:
                    choice = nodes[edge['from']]['execution']['attempts'][-1]['result']['selected_edge_id']
                    state = 'active' if choice == edge['id'] else 'inactive'
            edge_states.append(state)
            if state == 'unresolved' or (state == 'active' and parent['effective_status'] != 'done'):
                blockers.append({'code': 'queue.branch_unresolved' if state == 'unresolved' else 'queue.dependency_incomplete',
                                 'node_id': id, 'source_id': edge['from'], 'edge_id': edge['id']})
        if edge_states:
            active = 'active' if 'active' in edge_states else ('unresolved' if 'unresolved' in edge_states else 'inactive')
        else:
            active = 'active' if node['entry'] == 'normal' or id in routed else 'inactive'
        refs = list(node.get('input_refs', []))
        execution = node.get('execution', {})
        attempts = execution.get('attempts', [])
        if status == 'done' and attempts:
            refs += attempts[-1]['result']['evidence_refs']
        ref_errors = [{'node_id': id, **error} for error in _reference_blockers(refs, context)]
        blockers.extend(ref_errors)
        if active != 'active':
            blockers.append({'code': 'queue.branch_unresolved' if active == 'unresolved' else 'queue.step_inactive', 'node_id': id})
        if value['status'] not in ('open', 'in_progress'):
            blockers.append({'code': 'queue.' + ('paused' if value['status'] == 'paused' else 'terminal'), 'node_id': id})
        if status != 'pending':
            blockers.append({'code': 'queue.step_not_pending', 'node_id': id, 'status': status})
        if 'task_ref' in node:
            blockers.append({'code': 'queue.task_readonly', 'node_id': id})
        row = {'id': id, 'type': node['type'], 'effective_status': status, 'activation': active,
               'ready': not blockers, 'blockers': blockers, 'attempt_count': len(attempts)}
        detail = attempts[-1] if attempts else source
        for field in ('actor', 'started_at', 'finished_at', 'finished_by', 'result', 'error', 'late_reports'):
            if field in detail:
                row[field] = deepcopy(detail[field])
        if 'reason' in execution:
            row['reason'] = deepcopy(execution['reason'])
        rows[id] = row
        if active != 'inactive' and node['props'].get('required', True):
            if active == 'unresolved' or status != 'done':
                finish_blockers.append({'code': 'queue.required_incomplete', 'node_id': id})
            finish_blockers.extend(ref_errors + [{'node_id': id, **e} for e in errors])
        if status in OPEN_STATES and attempts:
            finish_blockers.append({'code': 'queue.attempt_open', 'node_id': id})
    for incident in value['incidents']:
        if incident['status'] not in ('stopped', 'resolved'):
            finish_blockers.append({'code': 'queue.incident_unresolved', 'incident_id': incident['incident_id']})
    for obligation in value.get('conforms_to', []):
        if obligation['mandatory']:
            finish_blockers.append({'code': 'queue.conformance_unverified', 'reason': 'checker_unavailable'})
    if value['status'] in ('done', 'cancelled'):
        finish_blockers.append({'code': 'queue.terminal'})
    ordered = [rows[n['id']] for n in value['tree']['nodes']]
    return {'record_id': value['record_id'], 'revision': value['revision'],
            'status': value['status'], 'status_reason': deepcopy(value.get('status_reason')), 'steps': ordered, 'counts': dict(Counter(r['effective_status'] for r in ordered)),
            'ready_count': sum(r['ready'] for r in ordered), 'can_finish': not finish_blockers,
            'finish_blockers': finish_blockers}


def ready_steps(value: dict, context: dict) -> list[dict]:
    return [row for row in queue_status(value, context)['steps'] if row['ready']]
