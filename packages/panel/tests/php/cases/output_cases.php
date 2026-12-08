<?php
/** Тесты W8: кольцевой журнал моста, /api/calls, /api/diagnostics. */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;

function bridgeWithCacheDir(string $root, string $cacheDir, string $mode = 'ok'): CliBridge
{
    putenv('STUB_MODE=' . $mode);
    putenv('STUB_DIGEST=d1');
    return new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, $cacheDir));
}

test('CliBridge: журнал вызовов — JSONL с argv/ok/длительностью, envelope внутри', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::recordCall', 'Panel\Api\CliBridge::callJournal',
        'Panel\Api\CliBridge::doExec', 'Panel\Api\Cache::dir');
    $root = tmpDir('panel-out-root');
    $cacheDir = tmpDir('panel-out-cache');
    $bridge = bridgeWithCacheDir($root, $cacheDir, 'echo');
    $bridge->run(['docs', 'list'], ['window' => true]);
    $bridge->run(['index', 'status'], ['window' => false]);
    $file = $cacheDir . '/calls.jsonl';
    $t->ok(is_file($file), 'calls.jsonl создан');
    $lines = file($file, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    $t->ok(count($lines) === 2, 'две записи');
    $first = json_decode($lines[0], true);
    $t->ok(in_array('docs', $first['argv'] ?? [], true), 'argv в записи');
    $t->ok(($first['window'] ?? null) === true || ($first['argv'][0] ?? '') === 'docs', 'окно в записи');
    $t->ok(is_int($first['duration_ms'] ?? null), 'длительность в записи');
    $t->ok(($first['envelope']['data']['meta']['command'] ?? null) === 'docs list', 'конверт внутри записи');

    $journal = $bridge->callJournal(200);
    $t->ok(count($journal) === 2, 'callJournal: 2 записи');
    $t->ok(($journal[0]['argv'][0] ?? '') === 'index', 'новые сверху (реверс)');
});

test('CliBridge: ошибка попадает в журнал; кольцо 200 на чтении, файл ужимается', function (T $t): void {
    $root = tmpDir('panel-out-root2');
    $cacheDir = tmpDir('panel-out-cache2');
    $bridge = bridgeWithCacheDir($root, $cacheDir, 'nonjson');
    try {
        $bridge->run(['docs', 'read']);
        $t->ok(false, 'nonjson должен бросить');
    } catch (\Panel\Api\PanelException $e) {
        $t->ok($e->errorCode === 'cli.unparseable', 'ошибка как ожидается');
    }
    $journal = $bridge->callJournal();
    $t->ok(($journal[0]['ok'] ?? null) === false, 'ошибка в журнале');
    $t->ok(($journal[0]['error']['code'] ?? '') === 'cli.unparseable', 'код ошибки в записи');

    // Кольцо: предзаполняем 260 строк, ещё вызов — файл ужат до ≤200+новая
    for ($i = 0; $i < 260; $i += 1) {
        file_put_contents($cacheDir . '/calls.jsonl', json_encode(['at' => 'x', 'argv' => ['old-' . $i], 'ok' => true, 'duration_ms' => 0]) . "\n", FILE_APPEND);
    }
    putenv('STUB_MODE=ok');
    $bridge2 = bridgeWithCacheDir($root, $cacheDir, 'ok');
    $bridge2->run(['index', 'status']);
    $lines = file($cacheDir . '/calls.jsonl', FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    $t->ok(count($lines) <= 201, 'файл ужат до ≤201 строк (200 кольцо + новая)');
    $last = json_decode((string) end($lines), true);
    $t->ok(($last['argv'][0] ?? '') === 'index', 'свежая запись выжила');
    $journal2 = $bridge2->callJournal(200);
    $t->ok(count($journal2) === 200, 'callJournal отдаёт ровно 200');
});

test('Controller: /api/calls и /api/diagnostics (validate/stale/manifest.errors)', function (T $t): void {
    $t->covers('Panel\Api\Controller::callsEnvelope', 'Panel\Api\Controller::diagnosticsEnvelope');
    $root = tmpDir('panel-out-root3');
    $cacheDir = tmpDir('panel-out-cache3');
    $tabs = makeTabsDir('panel-out-tabs', [
        'left/tab.good/conf.json' => ['id' => 'g', 'title' => 'G', 'kind' => 'list'],
        'left/tab.broken/conf.json' => '{битый',
    ]);
    $bridge = bridgeWithCacheDir($root, $cacheDir, 'diag');
    $c = new Controller($bridge, new TabManifest($tabs));
    // прогрев журнала одним вызовом
    $bridge->run(['index', 'status'], ['window' => false]);

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/calls', [], null)));
    $items = $envelope['data']['result']['items'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'calls ok');
    $t->ok(count($items) === 1, 'calls: запись от прогрева');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/diagnostics', [], null)));
    $result = $envelope['data']['result'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'diagnostics ok');
    $t->ok(($result['validate']['ok'] ?? null) === true, 'validate ok:true (диагностики — данные)');
    $t->ok((($result['validate']['diagnostics'][0]['code'] ?? '')) === 'markdown.link.target_missing', 'validate: код проблемы');
    $t->ok((($result['stale'][0]['owner'] ?? '')) === 'projects/todoc/HOME.md', 'stale: дрейф');
    $t->ok(count($result['manifest_errors'] ?? []) === 1, 'manifest.errors из TabManifest');
});
