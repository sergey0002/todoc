<?php
/** Тесты пульта (W9): реестр дескрипторов, /api/descriptor, /api/exec (только read). */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;

function makeDescriptorsDir(string $prefix, array $descriptors): string
{
    $dir = tmpDir($prefix);
    foreach ($descriptors as $slug => $descriptor) {
        file_put_contents($dir . '/' . $slug . '.json', json_encode($descriptor, JSON_UNESCAPED_UNICODE));
    }
    return $dir;
}

function commandController(string $descriptorsDir, string $mode = 'echo'): Controller
{
    putenv('STUB_MODE=' . $mode);
    putenv('STUB_DIGEST=d1');
    $root = tmpDir('panel-cmd-root');
    return new Controller(
        new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, tmpDir('panel-cmd-cache'))),
        new TabManifest(tmpDir('panel-cmd-tabs')),
        $descriptorsDir,
    );
}

const CMD_DOCS_READ = ['id' => 'docs read', 'argv' => ['docs', 'read'], 'title' => 'docs read',
    'description' => 'Чтение', 'kind' => 'read', 'options' => [['name' => '--id', 'label' => 'id', 'type' => 'text', 'required' => false, 'default' => null, 'choices' => null, 'choices_from' => null]]];
const CMD_DOCS_EDIT = ['id' => 'docs edit', 'argv' => ['docs', 'edit'], 'title' => 'docs edit',
    'description' => 'Правка', 'kind' => 'mutate', 'options' => []];

test('Controller: /api/descriptors — группы по первому токену; /api/descriptor?id', function (T $t): void {
    $t->covers('Panel\Api\Controller::descriptorsEnvelope', 'Panel\Api\Controller::descriptorEnvelope',
        'Panel\Api\Controller::loadDescriptors');
    $dir = makeDescriptorsDir('panel-cmd-desc', ['docs-read' => CMD_DOCS_READ, 'docs-edit' => CMD_DOCS_EDIT]);
    $c = commandController($dir);
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/descriptors', [], null)));
    $result = $envelope['data']['result'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'descriptors ok');
    $t->ok(($result['total'] ?? 0) === 2, 'descriptors: total=2');
    $t->ok(array_keys($result['groups'] ?? []) === ['docs'], 'группа docs');
    $t->ok(in_array('docs read', array_column($result['groups']['docs'] ?? [], 'id'), true), 'команда в группе');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/descriptor', ['id' => 'docs read'], null)));
    $t->ok(($envelope['data']['result']['id'] ?? '') === 'docs read', 'descriptor?id отдаёт полный дескриптор');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/descriptor', ['id' => 'нет'], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.descriptor_unknown', 'неизвестный → panel.descriptor_unknown');

    $c = commandController(tmpDir('panel-cmd-empty'));
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/descriptors', [], null)));
    $t->ok(($envelope['data']['result']['total'] ?? 1) === 0, 'без каталога — честно пусто');
});

test('Controller: /api/exec — read исполняется, mutate → panel.mutator_forbidden', function (T $t): void {
    $t->covers('Panel\Api\Controller::execEnvelope');
    $dir = makeDescriptorsDir('panel-cmd-desc2', ['docs-read' => CMD_DOCS_READ, 'docs-edit' => CMD_DOCS_EDIT]);
    $c = commandController($dir, 'echo');

    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/exec', [],
        ['id' => 'docs read', 'args' => ['--id' => 'doc:home']])));
    $t->ok(($envelope['ok'] ?? null) === true, 'exec read ok');
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(in_array('docs', $argv, true) && in_array('read', $argv, true), 'exec: argv из дескриптора');
    $t->ok(in_array('--id', $argv, true) && in_array('doc:home', $argv, true), 'exec: args подставлены');
    $t->ok(!in_array('--project', $argv, true), 'exec: пульт без окна (честно)');
    $rootIdx = array_search('--root', $argv, true);
    $t->ok($rootIdx !== false && ($argv[$rootIdx + 1] ?? '') !== '', 'exec: мост сам ставит --root');

    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/exec', [], ['id' => 'docs edit'])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.mutator_forbidden', 'mutate → panel.mutator_forbidden');

    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/exec', [],
        ['id' => 'docs read', 'args' => ['--apply' => true]])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.mutator_forbidden', 'guard --apply в args');

    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/exec', [], ['id' => 'нет'])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.descriptor_unknown', 'exec неизвестного id');
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/exec', [], [])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.rpc_invalid', 'exec без id');
});
