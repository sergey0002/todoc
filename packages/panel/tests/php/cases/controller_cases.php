<?php
/** Тесты Controller (W3): реестр маршрутов, envelopes, /api/rpc. */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;

function controllerFor(string $tmpRoot, string $tabsDir, string $mode, bool $readonly = false): Controller
{
    putenv('STUB_MODE=' . $mode);
    putenv('STUB_DIGEST=d1');
    return new Controller(
        new CliBridge(stubCli(), $tmpRoot, 'todoc', $readonly, 20, new Cache($tmpRoot, tmpDir('panel-ctrl-cache'))),
        new TabManifest($tabsDir),
    );
}

function capture(callable $fn): array
{
    ob_start();
    $fn();
    $raw = (string) ob_get_clean();
    $decoded = json_decode($raw, true);
    return is_array($decoded) ? $decoded : [];
}

test('Controller: fresh=1 — обход кэша чтений (panel.cache=bypassed), без fresh — miss', function (T $t): void {
    $t->covers('Panel\Api\Controller::run', 'Panel\Api\Controller::metaEnvelope', 'Panel\Api\Controller::wrap');
    $root = tmpDir('panel-ctrl-fresh');
    @mkdir($root . '/.todoc/index', 0777, true);
    file_put_contents($root . '/.todoc/index/CURRENT.json', '{}');
    $c = controllerFor($root, tmpDir('panel-ctrl-fresh-tabs'), 'counter');
    $plain = capture(fn () => $c->dispatch(new Request('GET', '/api/meta', [], null)));
    $t->ok((($plain['data']['result']['cache'] ?? '') === 'miss'), 'без fresh: meta cache=miss');
    $fresh = capture(fn () => $c->dispatch(new Request('GET', '/api/meta', ['fresh' => '1'], null)));
    $t->ok((($fresh['data']['result']['cache'] ?? '') === 'bypassed'), 'fresh=1: meta cache=bypassed');
    $t->ok((($fresh['data']['result']['corpus_digest'] ?? null) !== null), 'fresh не ломает digest');
});

test('Controller: /api/meta — php, root, project, readonly, digest', function (T $t): void {
    $t->covers('Panel\Api\Controller', 'Panel\Api\Controller::__construct', 'Panel\Api\Controller::dispatch',
        'Panel\Api\Controller::metaEnvelope', 'Panel\Api\Controller::wrap');
    $root = tmpDir('panel-ctrl-root');
    @mkdir($root . '/.todoc/index', 0777, true);
    file_put_contents($root . '/.todoc/index/CURRENT.json', '{}');
    $c = controllerFor($root, tmpDir('panel-ctrl-tabs'), 'counter');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/meta', [], null)));
    $t->ok(($envelope['ok'] ?? null) === true, 'meta ok');
    $result = $envelope['data']['result'] ?? [];
    $t->ok(($result['root'] ?? '') === $root, 'meta root');
    $t->ok(($result['project'] ?? '') === 'todoc', 'meta project');
    $t->ok(($result['readonly'] ?? null) === false, 'meta readonly');
    $t->ok(($result['corpus_digest'] ?? '') === 'd1', 'meta digest из index status');
    $t->ok(($result['php'] ?? '') === PHP_VERSION, 'meta php');
});

test('Controller: unknown маршрут и метод — panel.not_found; routeConfig', function (T $t): void {
    $c = controllerFor(tmpDir('panel-x'), tmpDir('panel-x'), 'ok');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/nope', [], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.not_found', 'неизвестный маршрут');
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/meta', [], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.not_found', 'метод не совпал');
});

test('Controller: /api/types — 4 списка + курсор + счётчики; /api/documents — --origin document', function (T $t): void {
    $t->covers('Panel\Api\Controller::typesEnvelope', 'Panel\Api\Controller::countByType',
        'Panel\Api\Controller::documentsEnvelope', 'Panel\Api\Controller::listEnvelope');
    $root = tmpDir('panel-ctrl-root2');
    $c = controllerFor($root, tmpDir('panel-ctrl-tabs2'), 'echo');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/types', ['cursor' => 'c9'], null)));
    $types = $envelope['data']['result']['types'] ?? [];
    $t->ok(array_keys($types) === ['dir_type', 'doc_type', 'entity_type', 'relation_type'], 'четыре списка типов');
    $t->ok(($envelope['data']['result']['counts'] ?? null) !== null, 'счётчики присутствуют');
    $t->ok(array_key_exists('dir_type', $envelope['data']['result']['counts'] ?? []), 'счётчики dir_type присутствуют');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/types', [], null)));
    $types = $envelope['data']['result']['types'] ?? [];
    $t->ok(array_keys($types) === ['dir_type', 'doc_type', 'entity_type', 'relation_type'], 'без курсора тоже четыре списка');

    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/documents',
        ['doc_type' => 'plan', 'limit' => '7', 'cursor' => 'abc'], null)));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(in_array('--doc-type', $argv, true) && in_array('plan', $argv, true), 'documents: --doc-type');
    $t->ok(in_array('--origin', $argv, true) && in_array('document', $argv, true), 'documents: --origin document (анти-дубль зеркал)');
    $t->ok(in_array('--limit', $argv, true) && in_array('7', $argv, true), 'documents: limit');
    $t->ok(in_array('--cursor', $argv, true) && in_array('abc', $argv, true), 'documents: cursor');
    $t->ok(in_array('--project', $argv, true) && in_array('todoc', $argv, true), 'documents: окно (per-route)');
});

test('Controller: /api/resolve — explain-path по пути узла графа', function (T $t): void {
    $t->covers('Panel\Api\Controller::resolveEnvelope');
    $c = controllerFor(tmpDir('panel-resolve'), tmpDir('panel-resolve-tabs'), 'echo');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/resolve',
        ['path' => 'projects/todoc/HOME.md'], null)));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'resolve ok');
    $t->ok(in_array('explain-path', $argv, true) && in_array('projects/todoc/HOME.md', $argv, true),
        'resolve: explain-path с позиционным путём');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/resolve', [], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.param_required', 'resolve без path → param_required');
});

test('Controller: /api/document и /api/records; обязательный id', function (T $t): void {
    $t->covers('Panel\Api\Controller::documentEnvelope', 'Panel\Api\Controller::recordsEnvelope',
        'Panel\Api\Controller::recordEnvelope', 'Panel\Api\Controller::requireParam',
        'Panel\Api\Controller::projectsEnvelope');
    $c = controllerFor(tmpDir('panel-x2'), tmpDir('panel-x2'), 'echo');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/document', ['id' => 'doc:home'], null)));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(in_array('doc:home', $argv, true), 'document: id в argv');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/document', [], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.param_required', 'document без id → panel.param_required');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/records', ['entity_type' => 'term'], null)));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(in_array('--entity-type', $argv, true), 'records: entity-type в argv');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/projects', [], null)));
    $t->ok(($envelope['ok'] ?? null) === true, 'projects ok');
});

test('Controller: /api/manifest — слоты, errors из TabManifest', function (T $t): void {
    $t->covers('Panel\Api\Controller::buildEnvelope', 'Panel\Api\Controller::manifestEnvelope');
    $tabs = makeTabsDir('panel-ctrl-tabs5', [
        'left/tab.good/conf.json' => ['id' => 'g', 'title' => 'G', 'kind' => 'list'],
        'left/tab.broken/conf.json' => '{no json',
    ]);
    $c = controllerFor(tmpDir('panel-x7'), $tabs, 'ok');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/manifest', [], null)));
    $t->ok(($envelope['ok'] ?? null) === true, 'manifest ok');
    $result = $envelope['data']['result'] ?? [];
    $t->ok(array_keys($result['slots'] ?? []) === ['top', 'left', 'center', 'right', 'bottom'], 'manifest: пять слотов');
    $t->ok(array_map(static fn ($n) => $n['id'], $result['slots']['left'] ?? []) === ['g'], 'manifest: валидная вкладка на месте');
    $t->ok(count($result['errors'] ?? []) === 1, 'manifest: ошибка битого conf пробрасывается');
});

test('Controller: /api/tree — нормализованное дерево вкладок (canHaveChildren/childCount)', function (T $t): void {
    $t->covers('Panel\Api\Controller::treeEnvelope');
    $tabs = makeTabsDir('panel-ctrl-tabs-tree', [
        'left/tab.parent/conf.json' => ['id' => 'p', 'title' => 'P', 'kind' => 'accordion'],
        'left/tab.parent/tab.child/conf.json' => ['id' => 'c', 'title' => 'C', 'kind' => 'list'],
    ]);
    $c = controllerFor(tmpDir('panel-ctrl-tree-root'), $tabs, 'ok');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/tree', [], null)));
    $t->ok(($envelope['ok'] ?? null) === true, 'tree ok');
    $result = $envelope['data']['result'] ?? [];
    $left = $result['slots']['left'] ?? [];
    $t->ok(count($left) === 1 && ($left[0]['id'] ?? '') === 'p', 'tree: родитель в left');
    $t->ok(($left[0]['canHaveChildren'] ?? null) === true, 'tree: родитель canHaveChildren=true');
    $t->ok(($left[0]['childCount'] ?? null) === 1, 'tree: родитель childCount=1');
    $child = $left[0]['children'][0] ?? [];
    $t->ok(($child['id'] ?? '') === 'c', 'tree: дочерний узел');
    $t->ok(($child['canHaveChildren'] ?? null) === false, 'tree: лист canHaveChildren=false');
    $t->ok(($child['childCount'] ?? null) === 0, 'tree: лист childCount=0');
});

test('Controller: /api/rpc — read op, unknown tab/op, invalid body', function (T $t): void {
    $t->covers('Panel\Api\Controller::rpcEnvelope', 'Panel\Api\Controller::buildOpArgv');
    $tabs = makeTabsDir('panel-ctrl-tabs3', [
        'center/tab.ov/conf.json' => [
            'id' => 'ov', 'title' => 'O', 'kind' => 'custom',
            'ops' => [['op' => 'overview', 'argv' => ['docs', 'read'], 'window' => true]],
        ],
    ]);
    $c = controllerFor(tmpDir('panel-x3'), $tabs, 'echo');
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [],
        ['tab' => 'ov', 'op' => 'overview', 'params' => ['--id' => 'doc:home']])));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(in_array('--id', $argv, true) && in_array('doc:home', $argv, true), 'rpc: параметры после argv');
    $t->ok(in_array('--project', $argv, true), 'rpc: окно из op.window');

    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [],
        ['tab' => 'missing', 'op' => 'overview'])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.tab_unknown', 'rpc: неизвестная вкладка');
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [], ['tab' => 'ov', 'op' => 'nope'])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.op_unknown', 'rpc: неизвестная операция');
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [], ['tab' => 'ov'])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.rpc_invalid', 'rpc: без op');

    $c = controllerFor(tmpDir('panel-x4'), $tabs, 'ok', true);
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [],
        ['tab' => 'ov', 'op' => 'overview'])));
    $t->ok(($envelope['ok'] ?? null) === true, 'rpc read работает и в readonly');
});

test('Controller: rpc mutate с patch — временный --patch-file, контент, удаление после', function (T $t): void {
    $t->covers('Panel\Api\Controller::writePatchFile');
    $tabs = makeTabsDir('panel-ctrl-tabs6', [
        'center/tab.ed2/conf.json' => [
            'id' => 'ed2', 'title' => 'E2', 'kind' => 'custom',
            'ops' => [['op' => 'save', 'argv' => ['docs', 'edit'], 'kind' => 'mutate']],
        ],
    ]);
    putenv('STUB_MODE=echo');
    putenv('STUB_DIGEST=d1');
    $root = tmpDir('panel-x8');
    $patch = ['ops' => [['line' => 3, 'text' => 'новая строка', 'expect' => 'старая'], ['op' => 'insert_after', 'line' => 0, 'text' => ['первая']]]];
    $c = new Controller(
        new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, tmpDir('panel-ctrl-cache2'))),
        new TabManifest($tabs),
    );
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [],
        ['tab' => 'ed2', 'op' => 'save', 'params' => ['--id' => 'doc:home'], 'patch' => $patch])));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'rpc с patch ok');
    $patchIdx = array_search('--patch-file', $argv, true);
    $t->ok($patchIdx !== false, 'argv содержит --patch-file');
    $patchPath = $patchIdx !== false ? ($argv[$patchIdx + 1] ?? '') : '';
    $t->ok(is_string($patchPath) && str_starts_with($patchPath, sys_get_temp_dir()), 'патч во временном каталоге вне датасета');
    // W11: патч живёт до Apply (сохранённый план повторяет --patch-file).
    $t->ok(is_string($patchPath) && is_file($patchPath), 'патч сохранён до apply');
    if (is_string($patchPath) && is_file($patchPath)) unlink($patchPath);
    // путь от клиента игнорируется: params --patch-file перетирается
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [],
        ['tab' => 'ed2', 'op' => 'save', 'params' => ['--patch-file' => '/etc/passwd'], 'patch' => $patch])));
    $argv = $envelope['data']['meta']['argv'] ?? [];
    $idx = array_search('--patch-file', $argv, true);
    $path2 = $idx !== false ? ($argv[$idx + 1] ?? '') : '';
    $t->ok($path2 !== '/etc/passwd', 'путь патча от клиента отброшен (не trust client)');
    if (is_string($path2) && $path2 !== '' && is_file($path2)) unlink($path2);
});

test('Controller: /api/rpc mutate — preview с токеном, apply по токену, readonly', function (T $t): void {
    $t->covers('Panel\Api\Controller::mutateEnvelope');
    $tabs = makeTabsDir('panel-ctrl-tabs4', [
        'center/tab.ed/conf.json' => [
            'id' => 'ed', 'title' => 'E', 'kind' => 'custom',
            'ops' => [['op' => 'save', 'argv' => ['docs', 'edit', '--patch-file', '/tmp/x.patch.json'], 'kind' => 'mutate']],
        ],
    ]);
    $c = controllerFor(tmpDir('panel-x5'), $tabs, 'plan');
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [], ['tab' => 'ed', 'op' => 'save'])));
    $t->ok(($envelope['ok'] ?? null) === true, 'preview ok');
    $t->ok(is_string($envelope['panel']['token'] ?? null) && $envelope['panel']['token'] !== '', 'rpc: panel.token в preview');

    putenv('STUB_MODE=planapply');
    $token = $envelope['panel']['token'];
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [],
        ['tab' => 'ed', 'op' => 'save', 'token' => $token])));
    $t->ok(($envelope['data']['meta']['command'] ?? '') === 'plan apply', 'rpc: apply через plan apply');

    $c = controllerFor(tmpDir('panel-x6'), $tabs, 'plan', true);
    $envelope = capture(fn () => $c->dispatch(new Request('POST', '/api/rpc', [], ['tab' => 'ed', 'op' => 'save'])));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.readonly', 'rpc mutate в readonly → panel.readonly');
});
