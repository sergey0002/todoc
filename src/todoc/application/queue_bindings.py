"""Read-only resolver for work_queue references and honest bindings (plan §4.6, T6).

The resolver turns local refs into the ``context`` consumed by the pure model
and transitions: ``tasks`` (read-through task status) and ``references``
(``resolved|missing|changed|unsupported``). It reads only files inside the data
root, never fetches the network, never runs a procedure and never claims that a
queue conforms to anything: without a checker, conformance is ``unverified``.
Every file it reads is reported in ``readset`` so a planner can bind a preview
to those exact bytes, including evidence outside the scanned corpus.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Iterable

from todoc.application.queue_model import reference_key
from todoc.application.skills import scan_skills
from todoc.application.source_commit import checked_source_path
from todoc.errors import TodocError

REF_KINDS = frozenset({'file', 'record', 'skill', 'agent_flow'})
TASK_TYPE = 'task'


def collect_refs(item: Any) -> list[dict]:
    """All local refs inside a queue/request value; opaque extensions/receipts are skipped."""
    found: list[dict] = []
    if isinstance(item, dict):
        if item.get('kind') in REF_KINDS:
            found.append(item)
        for key, child in item.items():
            if key not in ('extensions', 'receipts'):
                found.extend(collect_refs(child))
    elif isinstance(item, list):
        for child in item:
            found.extend(collect_refs(child))
    return found


class _Resolver:
    def __init__(self, root: Path, records: list[dict]):
        self.root = root
        self.records = {r['record_id']: r for r in records if 'record_id' in r}
        self.readset: dict[str, str] = {}
        self.skill_cache: dict[str, set[str] | None] = {}

    def _read(self, rel: str) -> str | None:
        try:
            path = checked_source_path(self.root, rel)
        except TodocError:
            return None
        if not path.is_file():
            return 'missing'
        digest = 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
        self.readset[rel] = digest
        return digest

    def _skills(self, vault: str) -> set[str] | None:
        if vault not in self.skill_cache:
            try:
                vault_root = checked_source_path(self.root, vault)
            except TodocError:
                self.skill_cache[vault] = None
            else:
                skills, _ = scan_skills(vault_root) if vault_root.is_dir() else ([], [])
                self.skill_cache[vault] = {skill.skill_md for skill in skills}
        return self.skill_cache[vault]

    def resolve(self, ref: dict, pinned: str | None = None) -> dict:
        expected = ref.get('hash')
        if pinned is not None and expected is not None and pinned != expected:
            return {'status': 'changed', 'expected': pinned, 'actual': expected, 'reason': 'pin_mismatch'}
        expected = pinned or expected
        kind = ref['kind']
        if kind in ('record', 'agent_flow'):
            # Plan agent-flows §4.4: an agent_flow ref is a record of that type, pinned by hash.
            record = self.records.get(ref['record_id'])
            if record is None or (kind == 'agent_flow' and record.get('entity_type') != 'agent_flow'):
                return {'status': 'missing'}
            actual = self._read(record['path'])
            rel = record['path']
        else:
            rel = ref['path'] if kind == 'file' else f'{ref["vault"]}/{ref["path"]}'
            if kind == 'skill':
                skills = self._skills(ref['vault'])
                if skills is None or ref['path'].split('/')[-1] != 'SKILL.md':
                    return {'status': 'unsupported', 'reason': 'not_a_skill_path'}
                if ref['path'] not in skills:
                    return {'status': 'missing', 'reason': 'skill_not_found'}
            actual = self._read(rel)
        if actual is None:
            return {'status': 'unsupported', 'reason': 'unsafe_path'}
        if actual == 'missing':
            return {'status': 'missing'}
        row = {'status': 'resolved', 'actual': actual, 'path': rel}
        if expected is not None and expected != actual:
            row.update(status='changed', expected=expected)
        return row


def _bindings(value: dict, resolver: _Resolver) -> tuple[list[dict], list[dict]]:
    advisory = []
    for i, item in enumerate(value.get('based_on', [])):
        advisory.append({'pointer': f'/based_on/{i}', 'kind': 'based_on', **resolver.resolve(item['ref'], item['hash'])})
    for i, node in enumerate(value['tree']['nodes']):
        for field in ('procedure', 'origin'):
            if field in node:
                row = resolver.resolve(node[field]['ref'], node[field]['hash'])
                if field == 'origin':
                    row['node_id'] = node[field]['node_id']   # explicit mapping, never a name match
                advisory.append({'pointer': f'/tree/nodes/{i}/{field}', 'kind': field, **row})
    conformance = []
    for i, item in enumerate(value.get('conforms_to', [])):
        resolution = resolver.resolve(item['ref'], item['hash'])
        conformance.append({'pointer': f'/conforms_to/{i}', 'mandatory': item['mandatory'], 'status': 'unverified',
                            'reason': ('checker_unavailable' if resolution['status'] == 'resolved'
                                       else 'reference_' + resolution['status']),
                            'reference': resolution, 'capability': False})
    return advisory, conformance


def resolve_queue_context(root: Path, value: dict, records: list[dict], *,
                          extra_refs: Iterable[dict] = ()) -> dict:
    """Context for queue_status/transition_queue plus advisory/conformance reports.

    ``extra_refs`` are refs carried by a pending request (evidence of a done
    step, effect resolution evidence) that the transition must also check.
    """
    resolver = _Resolver(root, records)
    references = {}
    for ref in list(collect_refs(value)) + list(extra_refs):
        key = reference_key(ref)
        if key not in references:
            references[key] = resolver.resolve(ref)
    tasks = {}
    for node in value['tree']['nodes']:
        if 'task_ref' not in node:
            continue
        ref = node['task_ref']
        if tasks.get(ref['record_id'], {}).get('resolution', 'resolved') != 'resolved':
            continue            # one stale pin among several refs to a task keeps it unresolved
        record = resolver.records.get(ref['record_id'])
        if record is None:
            tasks[ref['record_id']] = {'resolution': 'missing'}
            continue
        resolution = resolver.resolve({'kind': 'record', **ref})
        status = resolution['status']
        if record.get('entity_type') != TASK_TYPE:
            status = 'unsupported'
        data = record.get('data') or {}
        task = {'resolution': status, 'status': data.get('status')}
        for field in ('actor', 'started_at', 'finished_at', 'result'):
            if field in data:
                task[field] = data[field]
        tasks[ref['record_id']] = task
    advisory, conformance = _bindings(value, resolver)
    return {'tasks': tasks, 'references': references, 'advisory': advisory, 'conformance': conformance,
            'readset': dict(sorted(resolver.readset.items()))}
