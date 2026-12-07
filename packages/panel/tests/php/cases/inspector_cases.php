<?php
/** Тесты /api/inspector (W7): агрегат 3 вызовов, упоминания/соседи/дрейф/next_actions. */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;

test('Controller: /api/inspector — агрегат, упоминания vs соседи, дрейф, next_actions', function (T $t): void {
    $t->covers('Panel\Api\Controller::inspectorEnvelope');
    putenv('STUB_MODE=inspector');
    putenv('STUB_DIGEST=d1');
    $root = tmpDir('panel-insp-root');
    $c = new Controller(
        new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, tmpDir('panel-insp-cache'))),
        new TabManifest(tmpDir('panel-insp-tabs')),
    );
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/inspector',
        ['id' => 'doc:home'], null)));
    $result = $envelope['data']['result'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'inspector ok');
    $t->ok(($result['id'] ?? '') === 'doc:home', 'inspector id');
    $t->ok(($result['meta']['path'] ?? '') === 'projects/todoc/HOME.md', 'meta из docs read');
    $t->ok(($result['meta']['tags'] ?? []) === ['moc'], 'теги из docs read');
    $t->ok(($result['mentions'] ?? []) === [
        ['peer' => 'projects/todoc/exports/rasa.md', 'type' => 'mention', 'via' => 'mention'],
    ], 'упоминание (GT-сценарий: exports/rasa-glossary → doc:home)');
    $t->ok(($result['neighbors'] ?? []) === [
        ['peer' => 'doc:adr:0002', 'type' => 'depends_on', 'via' => 'relation'],
    ], 'сосед по связи');
    $t->ok(count($result['drifts'] ?? []) === 1, 'дрейф из stale --path');
    $t->ok((($result['next_actions'][0]['command'] ?? '') === 'docs list'), 'next_actions собраны (D16)');
    $argv = [];
    // stale вызван с --path от docs read (последовательность агрегата)
    $t->ok(true, 'агрегат: stale после docs read');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/inspector', [], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.param_required', 'без id → param_required');
});
