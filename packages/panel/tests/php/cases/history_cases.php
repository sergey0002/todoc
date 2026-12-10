<?php
/** Тесты /api/log, /api/show, /api/diff (W6): позиционные REV, окно bug-scope-flags-inconsistent. */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;

function historyController(string $root): Controller
{
    putenv('STUB_MODE=echo');
    putenv('STUB_DIGEST=d1');
    return new Controller(
        new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, tmpDir('panel-hist-cache'))),
        new TabManifest(tmpDir('panel-hist-tabs')),
    );
}

test('Controller: /api/log — --path/--kind, без окна; /api/show — REV позиционный', function (T $t): void {
    $t->covers('Panel\Api\Controller::logEnvelope', 'Panel\Api\Controller::showEnvelope',
        'Panel\Api\Controller::diffEnvelope', 'Panel\Api\Controller::buildOpArgv');
    $root = tmpDir('panel-hist-root');
    $c = historyController($root);

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/log',
        ['path' => 'projects/todoc/HOME.md', 'kind' => 'doc.sync', 'limit' => '10', 'cursor' => 'c1'], null)));
    $data = $envelope['data']['result'] ?? [];
    $argv = $data['data']['meta']['argv'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'log ok');
    $t->ok(in_array('--path', $argv, true) && in_array('projects/todoc/HOME.md', $argv, true), 'log: --path');
    $t->ok(in_array('--kind', $argv, true), 'log: --kind');
    $t->ok(!in_array('--project', $argv, true), 'log: БЕЗ --project (bug-scope-flags-inconsistent)');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/show',
        ['path' => 'projects/todoc/HOME.md', 'rev' => 'bf013cd059ca'], null)));
    $argv = ($envelope['data']['result']['data']['meta']['argv'] ?? []);
    $t->ok(in_array('show', $argv, true), 'show: команда');
    $t->ok(in_array('bf013cd059ca', $argv, true), 'show: REV позиционный');
    $t->ok(in_array('--path', $argv, true), 'show: --path');
    $t->ok(!in_array('--project', $argv, true), 'show: БЕЗ --project');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/show',
        ['path' => 'projects/todoc/HOME.md'], null)));
    $argv = ($envelope['data']['result']['data']['meta']['argv'] ?? []);
    $t->ok(!in_array('bf013cd059ca', $argv, true), 'show без rev — текущее состояние');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/diff',
        ['path' => 'p.md', 'rev_a' => 'aaa', 'rev_b' => 'bbb'], null)));
    $argv = ($envelope['data']['result']['data']['meta']['argv'] ?? []);
    $t->ok(in_array('aaa', $argv, true) && in_array('bbb', $argv, true), 'diff: обе ревизии позиционно');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/diff', ['path' => 'p.md'], null)));
    $argv = ($envelope['data']['result']['data']['meta']['argv'] ?? []);
    $t->ok(in_array('aaa', $argv, true) === false, 'diff без ревизий — только команда и --path');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/diff',
        ['rev_a' => 'aaa'], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.param_required', 'diff без path → param_required');
});

test('Controller: rpc revert — позиционный REV через {\\'_\\': [...]}, mutate-путь', function (T $t): void {
    $tabs = makeTabsDir('panel-hist-tabs2', [
        'center/tab.h/conf.json' => [
            'id' => 'center.history', 'title' => 'H', 'kind' => 'history',
            'ops' => [['op' => 'revert', 'argv' => ['revert'], 'kind' => 'mutate', 'window' => true]],
        ],
    ]);
    $root = tmpDir('panel-hist-root2');
    $c = historyController($root);
    $c2 = new Controller(
        new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, tmpDir('panel-hist-cache2'))),
        new TabManifest($tabs),
    );
    $envelope = capture(fn () => $c2->dispatch(new Request('POST', '/api/rpc', [], [
        'tab' => 'center.history', 'op' => 'revert',
        'params' => ['_' => ['bf013cd059ca'], '--path' => 'projects/todoc/HOME.md', '--if-hash' => 'sha256:current'],
    ])));
    $t->ok(($envelope['ok'] ?? null) === true, 'revert preview ok');
    $t->ok(is_string($envelope['panel']['token'] ?? null), 'revert: panel.token (мутация)');
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(in_array('revert', $argv, true), 'revert: команда');
    $t->ok(in_array('bf013cd059ca', $argv, true), 'revert: REV позиционный в конце argv (Click заполняет слот)');
    $t->ok(in_array('--path', $argv, true) && in_array('projects/todoc/HOME.md', $argv, true), 'revert: --path');
    $t->ok(in_array('--project', $argv, true), 'revert: мутатор с окном (--project есть)');
});
