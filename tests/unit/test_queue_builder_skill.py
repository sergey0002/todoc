"""Queue-builder skill: discoverable, flow-free, real argv only, honest about gates (queue plan T10)."""
from __future__ import annotations

import json
import re
import shlex
import shutil
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / 'demo' / 'projects' / 'core' / 'harness' / 'skills' / 'process' / 'queue-builder'
SKILL = SKILL_DIR / 'SKILL.md'
REFERENCE = SKILL_DIR / 'references' / 'requests.md'
_SPAN = re.compile(r'`([^`\n]+)`')
_PLACEHOLDER = re.compile(r'<[^>]*>')


def _text(path: Path = SKILL) -> str:
    return path.read_text(encoding='utf-8')


def _front_matter(text: str) -> dict[str, str]:
    block = text.split('---\n')[1]
    return {key.strip(): value.strip().strip('"') for key, _, value in
            (line.partition(':') for line in block.splitlines()) if key}


def _commands(text: str) -> list[list[str]]:
    """Every inline command: ``todoc …`` and table rows that start with ``queues …``."""
    out = []
    for span in _SPAN.findall(text):
        span = span.strip()
        if span.startswith('todoc '):
            tokens = shlex.split(_PLACEHOLDER.sub('X', span))[1:]
        elif span.startswith('queues '):
            tokens = shlex.split(_PLACEHOLDER.sub('X', span))
        else:
            continue
        if len(tokens) > 1:                     # a bare `todoc queues` names the group, not a command
            out.append(tokens)
    return out


def _resolve(tokens: list[str]) -> tuple[click.Command, list[str]]:
    command: click.Command = cli
    rest = list(tokens)
    while isinstance(command, click.Group) and rest and not rest[0].startswith('-'):
        assert rest[0] in command.commands, f'unknown command {rest[0]!r} in {tokens}'
        command = command.commands[rest.pop(0)]
    assert not isinstance(command, click.Group), f'group, not a command: {tokens}'
    return command, rest


def _check_options(command: click.Command, rest: list[str], tokens: list[str]) -> None:
    options = {name: param for param in command.params if isinstance(param, click.Option) for name in param.opts}
    root_options = {name for param in cli.params for name in getattr(param, 'opts', [])}
    for index, token in enumerate(rest):
        if not token.startswith('--'):
            continue
        assert token in options or token in root_options, f'unknown option {token} in {tokens}'
        param = options.get(token)
        if param is not None and isinstance(param.type, click.Choice) and index + 1 < len(rest):
            for value in re.split(r'[|/]', rest[index + 1]):
                if value != 'X':
                    assert value in param.type.choices, f'{token} {value} not allowed in {tokens}'


@pytest.fixture()
def vault(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    root = tmp_path / 'kb'
    root.mkdir()
    init_dataset(root, dataset_id='dataset-builder')
    (root / 'skills' / 'process').mkdir(parents=True)
    shutil.copy(REPO / 'demo' / 'projects' / 'core' / 'harness' / 'skills' / 'process' / '.config.json', root / 'skills' / 'process')
    shutil.copytree(SKILL_DIR, root / 'skills' / 'process' / 'queue-builder')
    return root


def _ok(root: Path, *args: str) -> dict:
    result = CliRunner().invoke(cli, ['--root', str(root), *args])
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.output)['data']['result']


def test_builder_skill_is_discoverable(vault):
    meta = _front_matter(_text())
    assert meta['name'] == 'queue-builder' == SKILL_DIR.name and meta['doc_type'] == 'agent_skill'
    assert len(meta['name']) <= 64 and len(meta['description']) <= 1024
    assert 'work queue' in meta['description'] and 'Not for' in meta['description']
    for query in ('queue', 'очередь'):
        tree = _ok(vault, 'skills', 'tree', '--query', query)
        assert [skill['path'] for skill in tree['skills']] == ['process/queue-builder'] and not tree['truncated']
    body = _ok(vault, 'skills', 'read', '--path', 'process/queue-builder/SKILL.md')
    assert body['truncated'] is False and body['hash'].startswith('sha256:')
    reference = _ok(vault, 'docs', 'read', '--id', _front_matter(REFERENCE.read_text(encoding='utf-8'))['id'],
                    '--budget', '8000')
    assert reference['truncated'] is False
    assert 'process/queue-builder' in _text(REPO / 'SKILL.md')               # routing from the root skill


def test_builder_has_no_flow_requirement(vault):
    text = _text()
    assert 'Flow не обязателен' in text and '**с нуля**' in text and '**по flow**' in text
    assert 'agent_flow' not in text
    draft = json.loads(re.search(r'```json\n(.*?)```', _text(REFERENCE), re.S).group(1)
                       .replace('<slug>', 'demo').replace('<agent>', 'builder'))
    assert not any('origin' in node for node in draft['payload']['tree']['nodes'])
    request = vault.parent / 'draft.json'
    request.write_text(json.dumps(draft, ensure_ascii=False), encoding='utf-8')
    preview = _ok(vault, 'queues', 'create', '--input-file', str(request))   # the documented draft is valid as is
    assert preview['outcome']['status'] == 'open' and preview['diagnostics'] == []


def test_builder_uses_only_available_cli():
    commands = _commands(_text()) + _commands(_text(REFERENCE))
    assert len(commands) >= 20
    leaves = set()
    for tokens in commands:
        command, rest = _resolve(tokens)
        _check_options(command, rest, tokens)
        leaves.add(command.name)
    assert {'install', 'create', 'edit', 'retry', 'decide', 'status', 'validate', 'next', 'history'} <= leaves
    assert '--if-plan-hash' not in _text() and '--type ' not in _text()       # no deprecated spellings
    with pytest.raises(AssertionError):
        _resolve(['queues', 'delete'])
    with pytest.raises(AssertionError):
        _resolve(['queues', 'steps'])
    command, rest = _resolve(['queues', 'status', '--set', 'archived'])
    with pytest.raises(AssertionError):
        _check_options(command, rest, ['queues', 'status', '--set', 'archived'])
    with pytest.raises(AssertionError):
        _check_options(command, ['--bypass'], ['queues', 'status', '--bypass'])


def test_builder_cannot_remove_required_gate_silently(vault):
    text = _text()
    assert 'Обязательный гейт не снимать молча' in text and 'причина в `reason`' in text
    assert 'remove_node' not in text + _text(REFERENCE)
    draft = json.loads(re.search(r'```json\n(.*?)```', _text(REFERENCE), re.S).group(1)
                       .replace('<slug>', 'demo').replace('<agent>', 'builder'))
    request = vault.parent / 'draft.json'
    request.write_text(json.dumps(draft, ensure_ascii=False), encoding='utf-8')
    plan = _ok(vault, 'queues', 'create', '--input-file', str(request))['plan_hash']
    _ok(vault, 'queues', 'create', '--input-file', str(request), '--apply', '--if-hash', plan)

    calls = iter(range(10))

    def refused(ops, reason='Упростить'):
        edit = vault.parent / 'edit.json'
        payload = {'ops': ops} if reason is None else {'reason': reason, 'ops': ops}
        edit.write_text(json.dumps({'request_id': f'edit-{next(calls)}', 'actor': {'kind': 'agent',
                                    'id': 'builder'}, 'expected_revision': 1, 'payload': payload}), encoding='utf-8')
        result = CliRunner().invoke(cli, ['--root', str(vault), 'queues', 'edit', '--id', 'work_queue:demo',
                                          '--input-file', str(edit)])
        assert result.exit_code != 0
        return result.exception.code
    assert refused([{'op': 'edit_pending_node', 'id': 'build', 'set': {'props': {'required': False}}}]) \
        == 'queue.transition_invalid'
    assert refused([{'op': 'remove_node', 'id': 'build'}]) == 'queue.request_invalid'
    assert refused([{'op': 'remove_edge', 'id': 'build-ship'}], reason=None) == 'queue.request_invalid'
