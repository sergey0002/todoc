"""Flow-runner skill and demo pilots: real argv only, routing present, pilots wired (agent-flows plan T4)."""
from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

import click

from todoc.application import agent_flows
from todoc.cli import cli

REPO = Path(__file__).resolve().parents[2]
DEMO = REPO / 'demo'
SKILL = DEMO / 'projects' / 'core' / 'harness' / 'skills' / 'process' / 'flow-runner' / 'SKILL.md'
_SPAN = re.compile(r'`([^`\n]+)`')
_PLACEHOLDER = re.compile(r'<[^>]*>|\[[^\]]*\]')


def _front_matter(text: str) -> dict[str, str]:
    block = text.split('---\n')[1]
    return {key.strip(): value.strip().strip('"') for key, _, value in
            (line.partition(':') for line in block.splitlines()) if key}


def _commands(text: str) -> list[list[str]]:
    return [shlex.split(_PLACEHOLDER.sub('X', span))[1:] for span in _SPAN.findall(text)
            if span.startswith('todoc ') and len(span.split()) > 2]


def _check(tokens: list[str]) -> None:
    command: click.Command = cli
    rest = list(tokens)
    while isinstance(command, click.Group) and rest and not rest[0].startswith('-'):
        assert rest[0] in command.commands, f'unknown command {rest[0]!r} in {tokens}'
        command = command.commands[rest.pop(0)]
    assert not isinstance(command, click.Group), f'group, not a command: {tokens}'
    options = {name for param in command.params if isinstance(param, click.Option) for name in param.opts}
    options |= {name for param in cli.params for name in getattr(param, 'opts', [])}
    for token in rest:
        assert not token.startswith('--') or token in options, f'unknown option {token} in {tokens}'


def test_skill_front_matter_and_argv() -> None:
    text = SKILL.read_text(encoding='utf-8')
    meta = _front_matter(text)
    assert meta['name'] == 'flow-runner' and meta['doc_type'] == 'agent_skill'
    assert len(meta['description']) <= 1024
    commands = _commands(text)
    assert {tuple(tokens[:2]) for tokens in commands} >= {('flows', 'tree'), ('flows', 'step'), ('flows', 'clone'),
                                                          ('skills', 'read'), ('state', 'get'), ('state', 'unset')}
    for tokens in commands:
        _check(tokens)
    for needle in ('[Рекомендуется]', 'return_to', 'subflow', 'check', 'ask-user', 'auto'):
        assert needle in text, needle


def test_routing_sections_name_the_runner() -> None:
    for path in (REPO / 'SKILL.md', DEMO / 'projects' / 'core' / 'harness' / 'skill' / 'SKILL.md',
                 REPO / 'src' / 'todoc' / 'data' / 'agent-skill' / 'todoc' / 'SKILL.md'):
        text = path.read_text(encoding='utf-8')
        start = text.index('## Agent Flows routing')
        section = text[start:]
        assert 'process/flow-runner' in section and 'flows.available' in section, path
        for tokens in _commands(section.split('\n## ')[0]):
            _check(tokens)


def test_demo_pilots_are_wired() -> None:
    flows = {}
    stems = {}
    for path in sorted((DEMO / 'projects' / 'todoc' / 'records' / 'agent_flows').glob('*.json')):
        record = json.loads(path.read_text(encoding='utf-8'))
        flows[record['record_id']] = record
        stems[record['record_id']] = path.stem  # view name = record file name (ids may carry a project prefix)
        assert agent_flows.graph_findings(record) == [], path
        for node in record['tree']['nodes']:
            skill = (node.get('props') or {}).get('skill')
            # A step skill lives in the shared core vault or in a project layer (focus → others → core).
            assert skill is None or any((DEMO / 'projects' / layer / 'harness' / 'skills' / skill / 'SKILL.md').is_file()
                                        for layer in ('core', 'todoc')), skill
    assert set(flows) == {'agent_flow:idea-prep', 'agent_flow:triz', 'agent_flow:brainstorm',
                          'agent_flow:deep-research', 'agent_flow:karpathy-wiki',
                          'agent_flow:plan-audit', 'agent_flow:task-exec', 'agent_flow:dev-lifecycle',
                          'agent_flow:todoc-doc-sync', 'agent_flow:team-task'}
    subflows = [node['props']['flow_id'] for node in flows['agent_flow:idea-prep']['tree']['nodes']
                if node['type'] == 'subflow']
    assert subflows == ['agent_flow:triz']
    idea = json.loads((DEMO / '.todoc' / 'doc_types' / 'idea' / 'type.json').read_text(encoding='utf-8'))
    assert idea['flows'] == ['agent_flow:idea-prep', 'agent_flow:brainstorm', 'agent_flow:dev-lifecycle']
    plan = json.loads((DEMO / '.todoc' / 'doc_types' / 'plan' / 'type.json').read_text(encoding='utf-8'))
    assert plan['flows'] == ['agent_flow:plan-audit', 'agent_flow:task-exec']
    task = json.loads((DEMO / '.todoc' / 'entity_types' / 'task' / 'type.json').read_text(encoding='utf-8'))
    assert task['flows'] == ['agent_flow:task-exec']
    report = json.loads((DEMO / '.todoc' / 'doc_types' / 'research_report' / 'type.json').read_text(encoding='utf-8'))
    assert report['flows'] == ['agent_flow:deep-research', 'agent_flow:karpathy-wiki']
    for flow_id in ('agent_flow:plan-audit', 'agent_flow:task-exec', 'agent_flow:dev-lifecycle'):
        nodes = flows[flow_id]['tree']['nodes']
        for node in nodes:  # dev-lifecycle-flow plan §4.2: every quiz offers a recommended default
            if node['type'] == 'question' and node['props']['mode'] == 'ask-user':
                assert node['props'].get('default_branch'), (flow_id, node['id'])
            if node['type'] == 'subflow':
                assert node['props']['flow_id'] in flows, (flow_id, node['id'])
    lifecycle = {node['id']: node for node in flows['agent_flow:dev-lifecycle']['tree']['nodes']}
    assert [lifecycle[n]['props']['flow_id'] for n in ('micro', 'idea', 'audit', 'exec')] == \
        ['agent_flow:task-exec', 'agent_flow:idea-prep', 'agent_flow:plan-audit', 'agent_flow:task-exec']
    assert '--basis' in lifecycle['close']['prompt'] and lifecycle['q-close']['props']['mode'] == 'ask-user'
    for flow_id in flows:
        view = (DEMO / 'projects' / 'todoc' / 'flows' / 'agent' / (stems[flow_id] + '.md')).read_text(encoding='utf-8')
        assert 'doc_type: agentflow_doc' in view and 'derived_from:' in view


def test_every_core_vault_skill_uses_real_argv() -> None:
    """Аудит process-skills-limits, находка 10: каждый `todoc …` в скилах хранилища — реальная команда и флаги."""
    vault = DEMO / 'projects' / 'core' / 'harness' / 'skills'
    skills = sorted(vault.rglob('SKILL.md'))
    assert len(skills) > 40
    for path in skills:
        for tokens in _commands(path.read_text(encoding='utf-8')):
            try:
                _check(tokens)
            except AssertionError as exc:
                raise AssertionError(f'{path.relative_to(vault)}: {exc}') from exc
