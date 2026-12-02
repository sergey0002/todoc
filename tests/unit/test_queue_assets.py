"""Packaged queue type and explicit transactional install into existing roots."""
import json
import shutil
from copy import deepcopy
from pathlib import Path

import jsonschema
import pytest

from todoc.application.queue_assets import QUEUE_ASSET_PATHS, queue_assets
from todoc.application.queues import (
    QueueFailure, apply_queue_type_install, plan_queue_type_install,
)
from todoc.errors import AccessError, ConflictError, TodocError
from todoc.service import DatasetContext
from todoc.typing_system.descriptors import descriptor_diagnostics


def remove_bundle(root):
    shutil.rmtree(root / '.todoc/entity_types/work_queue')


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def test_fresh_init_has_queue_assets(root):
    bundle = queue_assets()
    assert set(bundle) == set(QUEUE_ASSET_PATHS)
    for path, expected in bundle.items():
        assert (root / '.todoc/entity_types/work_queue' / path).read_bytes() == expected
    ctx = DatasetContext(root)
    assert 'work_queue' in ctx.registry_types.entity_types
    assert not descriptor_diagnostics(root, ctx.dataset, 'entity_type',
                                      ctx.registry_types.entity_types['work_queue'],
                                      '.todoc/entity_types/work_queue/type.json')


def test_template_validates():
    bundle = queue_assets()
    schema = json.loads(bundle['schema.json'])
    jsonschema.Draft202012Validator.check_schema(schema)
    template = json.loads(bundle['template.json'])
    jsonschema.validate(template, schema, format_checker=jsonschema.FormatChecker())
    assert len(template['tree']['nodes']) == 2 and len(template['tree']['edges']) == 1
    for path in QUEUE_ASSET_PATHS:
        if path.startswith('prompts/'):
            assert 'queues' in bundle[path].decode()
    for pointer, value in [('unexpected', True), ('revision', -1), ('created', 'not-time')]:
        bad = deepcopy(template)
        bad[pointer] = value
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema, format_checker=jsonschema.FormatChecker())


def test_existing_root_install_is_explicit(root):
    remove_bundle(root)
    ctx = DatasetContext(root)
    before = snapshot(root)
    plan = plan_queue_type_install(ctx)
    assert snapshot(root) == before and len(plan.files) == len(QUEUE_ASSET_PATHS)
    assert not plan.already_installed
    assert plan.plan_hash == plan_queue_type_install(ctx).plan_hash
    result = apply_queue_type_install(ctx, if_plan_hash=plan.plan_hash)
    assert result['applied'] and result['committed'] and result['index_published']
    assert len(ctx.history_store.read_events(strict=True)) == 1
    event, = ctx.history_store.read_events(strict=True)
    assert event['metadata'] == {'bundle': 'work_queue', 'version': '1.0'}
    assert event['kind'] == 'queue.types.install'
    assert DatasetContext(root).registry_types.entity_types['work_queue']['schema'] == 'schema.json'
    current = snapshot(root)
    noop = plan_queue_type_install(ctx)
    assert noop.already_installed
    again = apply_queue_type_install(ctx, if_plan_hash=noop.plan_hash)
    assert again['already_installed'] and not again['applied'] and not again['committed']
    assert snapshot(root) == current


@pytest.mark.parametrize('mode', ['partial', 'modified', 'schema', 'extra'])
def test_modified_or_partial_bundle_refused(root, mode):
    base = root / '.todoc/entity_types/work_queue'
    if mode == 'partial':
        (base / 'template.json').unlink()
    elif mode == 'modified':
        (base / 'prompts/read.md').write_text('my instructions')
    elif mode == 'schema':
        path = base / 'schema.json'
        path.write_bytes(path.read_bytes() + b'\n')
    else:
        (base / 'custom.md').write_text('user content')
    ctx = DatasetContext(root)
    before = snapshot(root)
    with pytest.raises(ConflictError) as exc:
        plan_queue_type_install(ctx)
    assert exc.value.code == 'queue.bundle_conflict'
    assert snapshot(root) == before


def test_custom_entity_type_directory_install(root):
    remove_bundle(root)
    config = root / '.todoc/dataset.json'
    data = json.loads(config.read_text())
    data['entity_types'] = 'custom/entities'
    config.write_text(json.dumps(data))
    ctx = DatasetContext(root)
    plan = plan_queue_type_install(ctx)
    assert all(f.path.startswith('.todoc/custom/entities/work_queue/') for f in plan.files)
    apply_queue_type_install(ctx, if_plan_hash=plan.plan_hash)
    assert (root / '.todoc/custom/entities/work_queue/type.json').is_file()
    assert not (root / '.todoc/entity_types/work_queue').exists()
    assert json.loads(config.read_text()) == data


@pytest.mark.parametrize('directory', ['../outside', '/absolute', 'history', 'index/sub', 'cache',
                                        'locks', 'generated', 'rules', 'custom/../a', 'C:/x', 'a\\b'])
def test_install_rejects_unsafe_config_before_read(root, directory):
    ctx = DatasetContext(root)
    config = root / '.todoc/dataset.json'
    data = json.loads(config.read_text())
    data['entity_types'] = directory
    config.write_text(json.dumps(data))
    before = snapshot(root)
    with pytest.raises(AccessError):
        plan_queue_type_install(ctx)
    assert snapshot(root) == before


@pytest.mark.parametrize('location', ['parent', 'asset', 'dangling_extra'])
def test_bundle_symlink_is_refused(root, tmp_path, location):
    ctx = DatasetContext(root)
    base = root / '.todoc/entity_types/work_queue'
    if location == 'parent':
        remove_bundle(root)
        base.symlink_to(tmp_path / 'outside', target_is_directory=True)
    elif location == 'asset':
        path = base / 'type.json'
        path.unlink()
        path.symlink_to(tmp_path / 'outside.json')
    else:
        (base / 'extra').symlink_to(tmp_path / 'missing')
    with pytest.raises((AccessError, ConflictError)):
        plan_queue_type_install(ctx)


def test_install_requires_hash_and_current_preview(root):
    remove_bundle(root)
    ctx = DatasetContext(root)
    plan = plan_queue_type_install(ctx)
    with pytest.raises(TodocError) as exc:
        apply_queue_type_install(ctx, if_plan_hash='')
    assert exc.value.exit_code == 2
    (root / 'new.md').write_text('# New')
    with pytest.raises(ConflictError) as exc:
        apply_queue_type_install(ctx, if_plan_hash=plan.plan_hash)
    assert exc.value.code == 'queue.plan_stale'
    assert not ctx.history_store.read_events(strict=True)


def test_control_install_reloads_context(root, monkeypatch):
    import todoc.application.queues as queues
    remove_bundle(root)
    ctx = DatasetContext(root)
    plan = plan_queue_type_install(ctx)
    real = queues.publish_sources
    def publish(fresh, changes):
        assert fresh is not ctx
        assert 'work_queue' in fresh.registry_types.entity_types
        return real(fresh, changes)
    monkeypatch.setattr(queues, 'publish_sources', publish)
    apply_queue_type_install(ctx, if_plan_hash=plan.plan_hash)


@pytest.mark.parametrize('phase', ['append', 'index', 'reload'])
def test_install_failure_state(root, monkeypatch, phase):
    import todoc.application.queues as queues
    remove_bundle(root)
    ctx = DatasetContext(root)
    plan = plan_queue_type_install(ctx)
    def fail(*args, **kwargs):
        raise OSError('injected')
    if phase == 'append':
        monkeypatch.setattr(ctx.history_store, 'append_event', fail)
    elif phase == 'index':
        monkeypatch.setattr(ctx.parse_cache, 'invalidate', fail)
    else:
        real = queues._fresh_context
        def reload(ctx, bundle=queues.QUEUE_BUNDLE):
            if (ctx.root / '.todoc/entity_types/work_queue/type.json').exists():
                raise OSError('reload after commit')
            return real(ctx, bundle)
        monkeypatch.setattr(queues, '_fresh_context', reload)
    with pytest.raises(QueueFailure) as exc:
        apply_queue_type_install(ctx, if_plan_hash=plan.plan_hash)
    committed = phase != 'append'
    assert exc.value.result['committed'] == committed
    assert (root / '.todoc/entity_types/work_queue/type.json').exists() == committed
    assert len(ctx.history_store.read_events(strict=True)) == int(committed)


def test_assets_in_wheel(tmp_path):
    # Build offline with installed setuptools, without build isolation or network.
    import subprocess
    import sys
    import zipfile
    subprocess.run([sys.executable, '-c',
                    'from setuptools.build_meta import build_wheel; build_wheel('+repr(str(tmp_path))+')'],
                   check=True, capture_output=True, text=True)
    wheel, = tmp_path.glob('*.whl')
    with zipfile.ZipFile(wheel) as archive:
        for name, content in queue_assets().items():
            assert archive.read('todoc/data/queue/' + name) == content


def test_bundle_directory_replaced_by_file_is_conflict(root):
    remove_bundle(root)
    (root / '.todoc/entity_types/work_queue').write_bytes(b'user data')
    ctx = DatasetContext(root)
    before = snapshot(root)
    with pytest.raises(ConflictError) as exc:
        plan_queue_type_install(ctx)
    assert exc.value.code == 'queue.bundle_conflict'
    assert snapshot(root) == before


def test_existing_type_under_other_folder_never_creates_duplicate(root):
    ctx = DatasetContext(root)
    base = root / '.todoc/entity_types'
    (base / 'work_queue').rename(base / 'user_queue')
    before = snapshot(root)
    with pytest.raises(ConflictError) as exc:
        plan_queue_type_install(ctx)  # even a stale ctx must use the fresh registry
    assert exc.value.code == 'queue.bundle_conflict'
    assert snapshot(root) == before
    assert not (base / 'work_queue').exists()


def test_install_preview_binds_ignore_rules_even_when_visible_files_match(root):
    remove_bundle(root)
    ctx = DatasetContext(root)
    plan = plan_queue_type_install(ctx)
    (root / '.todocignore').write_text('# new configuration, same visible source files\n')
    with pytest.raises(ConflictError) as exc:
        apply_queue_type_install(ctx, if_plan_hash=plan.plan_hash)
    assert exc.value.code == 'queue.plan_stale'
    assert not ctx.history_store.read_events(strict=True)
