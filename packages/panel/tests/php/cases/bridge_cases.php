<?php
/** Тесты CliBridge (W2): argv, guard, readonly, timeout, кэш, preview→apply. */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\PanelException;

function stubCli(): array
{
    return [PHP_BINARY, dirname(__DIR__) . '/fixtures/stub-cli.php'];
}

function tmpDir(string $prefix): string
{
    $dir = sys_get_temp_dir() . '/' . $prefix . '-' . bin2hex(random_bytes(4));
    mkdir($dir, 0777, true);
    return $dir;
}

function counterRead(string $file): int
{
    $raw = @file_get_contents($file);
    return $raw === false ? 0 : (int) $raw;
}

test('CliBridge::run строит argv: root/output в конец, project только с окном', function (T $t): void {
    $t->covers('Panel\Api\CliBridge', 'Panel\Api\CliBridge::__construct', 'Panel\Api\CliBridge::run',
        'Panel\Api\CliBridge::buildArgv', 'Panel\Api\CliBridge::exec', 'Panel\Api\CliBridge::expectedCommand',
        'Panel\Api\CliBridge::childEnv', 'Panel\Api\CliBridge::cwd', 'Panel\Api\CliBridge::root',
        'Panel\Api\CliBridge::project', 'Panel\Api\CliBridge::readonly', 'Panel\Api\CliBridge::allProjects');
    $bridge = new CliBridge(stubCli(), '/data/root', 'todoc', false, 20);
    $t->ok($bridge->root() === '/data/root', 'акцессор root()');
    $t->ok($bridge->project() === 'todoc', 'акцессор project()');
    $t->ok($bridge->readonly() === false, 'акцессор readonly()');
    putenv('STUB_MODE=echo');
    $withWindow = $bridge->run(['docs', 'read'], ['window' => true]);
    $t->ok(($withWindow['ok'] ?? null) === true, 'окно: конверт ok');
    $t->ok(($withWindow['data']['meta']['command'] ?? '') === 'docs read', 'окно: meta.command');
    $t->ok(($withWindow['data']['meta']['argv'] ?? []) === [
        'docs', 'read', '--root', '/data/root', '--output', 'json', '--project', 'todoc',
    ], 'окно: argv с --project в конце');
    $t->ok($bridge->allProjects() === false, 'allProjects()=false по умолчанию');
    $all = new CliBridge(stubCli(), '/data/root', '', true, 20, null, true);
    $allEnv = $all->run(['docs', 'list'], ['window' => true]);
    $allArgv = $allEnv['data']['meta']['argv'] ?? [];
    $t->ok($all->allProjects() === true && in_array('--all-projects', $allArgv, true), 'все проекты: --all-projects');
    $t->ok(!in_array('--project', $allArgv, true), 'все проекты: без --project');
    $t->ok(($withWindow['panel']['window'] ?? null) === true, 'panel.window=true');

    $noWindow = $bridge->run(['docs', 'read'], ['window' => false]);
    $argv = $noWindow['data']['meta']['argv'] ?? [];
    $t->ok(!in_array('--project', $argv, true), 'без окна: --project отсутствует');
    $t->ok(($noWindow['panel']['window'] ?? null) === false, 'panel.window=false');

    $nested = $bridge->run(['docs', 'flow', 'render', '--id', 'agent_flow:x'], ['window' => true]);
    $t->ok(($nested['data']['meta']['command'] ?? '') === 'docs flow render', 'вложенная команда в meta.command');
    $empty = $bridge->run([], ['window' => false]);
    $t->ok(($empty['data']['meta']['command'] ?? '') === 'todoc', 'пустой argv → todoc');
});

test('CliBridge: python -m маршрут — cwd/PYTHONPATH ветки исполняются', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::cwd', 'Panel\Api\CliBridge::childEnv');
    $bridge = new CliBridge([PHP_BINARY, '-m', 'definitely_not_a_module_xyz'], '/data/root');
    putenv('STUB_MODE=ok');
    $t->throws(
        fn () => $bridge->run(['x']),
        'cli.unparseable',
        'python -m с несуществующим модулем → cli.unparseable',
    );
});

test('CliBridge: guard meta.command (анти-BUG-086) на ok:true', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::expectedCommand');
    $bridge = new CliBridge(stubCli(), '/data/root');
    putenv('STUB_MODE=wrongcmd');
    $t->throws(fn () => $bridge->run(['docs', 'read']), 'cli.unparseable', 'чужой meta.command');
});

test('CliBridge: не-JSON ответ → cli.unparseable с фрагментом', function (T $t): void {
    $bridge = new CliBridge(stubCli(), '/data/root');
    putenv('STUB_MODE=nonjson');
    $t->throws(fn () => $bridge->run(['docs', 'read']), 'cli.unparseable', 'не JSON');
});

test('CliBridge: ok:false проходит сквозь с panel.exit_code', function (T $t): void {
    $bridge = new CliBridge(stubCli(), '/data/root');
    putenv('STUB_MODE=fail');
    $envelope = $bridge->run(['validate'], ['window' => false]);
    $t->ok(($envelope['ok'] ?? null) === false, 'ok=false без исключения');
    $t->ok(($envelope['panel']['exit_code'] ?? null) === 5, 'panel.exit_code=5');
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'stub.no', 'диагностика сохранена');
});

test('CliBridge: readonly блокирует мутацию до exec', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::isMutationArgv');
    $counterFile = tmpDir('panel-counter') . '/counter';
    putenv('STUB_MODE=counter');
    putenv('STUB_COUNTER=' . $counterFile);
    $bridge = new CliBridge(stubCli(), '/data/root', '', true, 20);
    $t->throws(fn () => $bridge->run(['docs', 'edit', '--apply']), 'panel.readonly', 'run --apply в readonly');
    $t->throws(fn () => $bridge->run(['docs', 'edit', '--preview']), 'panel.readonly', 'run --preview в readonly');
    $t->throws(fn () => $bridge->mutatePreview(['docs', 'edit']), 'panel.readonly', 'mutatePreview в readonly');
    $t->throws(fn () => $bridge->mutateApply('mut-1-x'), 'panel.readonly', 'mutateApply в readonly');
    $t->ok(counterRead($counterFile) === 0, 'CLI не выполнялся (счётчик стаба пуст)');
});

test('CliBridge: таймаут → cli.timeout', function (T $t): void {
    $bridge = new CliBridge(stubCli(), '/data/root', '', false, 1);
    putenv('STUB_MODE=slow');
    $started = microtime(true);
    $t->throws(fn () => $bridge->run(['docs', 'read']), 'cli.timeout', 'медленный CLI');
    $elapsed = microtime(true) - $started;
    $t->ok($elapsed < 5, 'таймаут сработал раньше sleep(10) стаба');
});

test('CliBridge+Cache: повторное чтение из кэша, digest по mtime', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::cacheKey');
    $tmpRoot = tmpDir('panel-root');
    $cacheDir = tmpDir('panel-cache');
    @mkdir($tmpRoot . '/.todoc/index', 0777, true);
    $current = $tmpRoot . '/.todoc/index/CURRENT.json';
    file_put_contents($current, '{"generation":1}');
    $counterFile = tmpDir('panel-counter2') . '/counter';
    putenv('STUB_MODE=counter');
    putenv('STUB_COUNTER=' . $counterFile);
    putenv('STUB_DIGEST=d1');
    $bridge = new CliBridge(stubCli(), $tmpRoot, '', false, 20, new Cache($tmpRoot, $cacheDir));
    $first = $bridge->run(['docs', 'read']);
    $second = $bridge->run(['docs', 'read']);
    $t->ok(($first['data']['result']['n'] ?? 0) === 2, 'первый вызов: index status + docs read');
    $t->ok(($second['data']['result']['n'] ?? 0) === 2, 'второй вызов — из кэша (счётчик не растёт)');
    $t->ok(is_file($cacheDir . '/digest.json'), 'digest-маркер записан');

    touch($current, time() + 10);
    putenv('STUB_DIGEST=d2');
    $third = $bridge->run(['docs', 'read']);
    $t->ok(($third['data']['result']['n'] ?? 0) === 4, 'смена digest → пересборка (index status + docs read)');
});

test('CliBridge: панельный CAS — hash_mismatch на preview и на apply (D14, аудит 2026-12-08)', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::assertFreshHash', 'Panel\Api\CliBridge::currentEntityHash',
        'Panel\Api\CliBridge::mutatePreview', 'Panel\Api\CliBridge::mutateApply');
    $tmpRoot = tmpDir('panel-cas-root');
    @mkdir($tmpRoot . '/.todoc/index', 0777, true);
    file_put_contents($tmpRoot . '/.todoc/index/CURRENT.json', '{}');
    putenv('STUB_MODE=cas');
    putenv('STUB_HASH=sha256:current1');
    $bridge = new CliBridge(stubCli(), $tmpRoot, 'todoc', false, 20);
    // Совпадающий хэш: preview проходит, apply применяет.
    $preview = $bridge->mutatePreview(['docs', 'edit', '--id', 'doc:home', '--patch-file', $tmpRoot . '/x.patch.json'], 'sha256:current1');
    $token = $preview['panel']['token'] ?? '';
    $t->ok($token !== '', 'preview при совпадающем хэше: токен выдан');
    $applied = $bridge->mutateApply($token);
    $t->ok(($applied['data']['result']['applied'] ?? false) === true, 'apply при совпадающем хэче применён');
    // Стало несовпадающим на preview: честный 409.
    putenv('STUB_HASH=sha256:changed2');
    $t->throws(fn () => $bridge->mutatePreview(['docs', 'edit', '--id', 'doc:home', '--patch-file', $tmpRoot . '/x.patch.json'], 'sha256:stale'),
        'panel.hash_mismatch', 'preview при расхождении хэша отклонён');
    // Расхождение МЕЖДУ preview и apply: токен одноразовый, правка не применена.
    putenv('STUB_HASH=sha256:current1');
    $preview2 = $bridge->mutatePreview(['docs', 'edit', '--id', 'doc:home', '--patch-file', $tmpRoot . '/x.patch.json'], 'sha256:current1');
    putenv('STUB_HASH=sha256:changed2');
    $t->throws(fn () => $bridge->mutateApply($preview2['panel']['token'] ?? ''), 'panel.hash_mismatch', 'apply при дрейфе хэша отклонён');
    // Без --id в argv CAS невозможен — честная деградация (проверка не блокирует).
    putenv('STUB_HASH=sha256:whatever');
    $preview3 = $bridge->mutatePreview(['docs', 'edit', '--patch-file', $tmpRoot . '/x.patch.json'], 'sha256:any');
    $t->ok(($preview3['panel']['token'] ?? '') !== '', 'без --id: CAS деградирует честно');
});

test('CliBridge: статусы кэша panel.cache (off/bypassed/miss/hit) и cacheStatus()', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::cacheStatus');
    $tmpRoot = tmpDir('panel-root3');
    $cacheDir = tmpDir('panel-cache3');
    @mkdir($tmpRoot . '/.todoc/index', 0777, true);
    file_put_contents($tmpRoot . '/.todoc/index/CURRENT.json', '{"generation":1}');
    $counterFile = tmpDir('panel-counter3') . '/counter';
    putenv('STUB_MODE=counter');
    putenv('STUB_COUNTER=' . $counterFile);
    putenv('STUB_DIGEST=d1');
    // Без Cache → off
    $bare = new CliBridge(stubCli(), $tmpRoot, '', false, 20);
    $bareRun = $bare->run(['docs', 'read']);
    $t->ok(($bareRun['panel']['cache'] ?? '') === 'off', 'без Cache: panel.cache=off');
    $t->ok($bare->cacheStatus() === 'off', 'cacheStatus()=off');
    // С Cache: miss → hit → bypassed
    $bridge = new CliBridge(stubCli(), $tmpRoot, '', false, 20, new Cache($tmpRoot, $cacheDir));
    $first = $bridge->run(['docs', 'read']);
    $t->ok(($first['panel']['cache'] ?? '') === 'miss', 'первый вызов: panel.cache=miss');
    $second = $bridge->run(['docs', 'read']);
    $t->ok(($second['panel']['cache'] ?? '') === 'hit', 'второй вызов: panel.cache=hit (переопределён в кэш-копии)');
    $t->ok($bridge->cacheStatus() === 'hit', 'cacheStatus()=hit');
    $t->ok(counterRead($counterFile) === 3, 'после miss+hit: 3 exec-а (status+read; digest мемоизён по mtime — hit без exec)');
    $fresh = $bridge->run(['docs', 'read'], ['cache' => false]);
    $t->ok(($fresh['panel']['cache'] ?? '') === 'bypassed', 'cache=false: panel.cache=bypassed');
    $t->ok(counterRead($counterFile) === 4, 'bypass: без key-статуса, только read=4');
    $t->ok($bridge->cacheStatus() === 'bypassed', 'cacheStatus()=bypassed');
});

test('CliBridge: мутация минует кэш и сбрасывает его', function (T $t): void {
    $tmpRoot = tmpDir('panel-root2');
    $cacheDir = tmpDir('panel-cache2');
    @mkdir($tmpRoot . '/.todoc/index', 0777, true);
    file_put_contents($tmpRoot . '/.todoc/index/CURRENT.json', '{}');
    $counterFile = tmpDir('panel-counter3') . '/counter';
    putenv('STUB_MODE=counter');
    putenv('STUB_COUNTER=' . $counterFile);
    putenv('STUB_DIGEST=d1');
    $bridge = new CliBridge(stubCli(), $tmpRoot, '', false, 20, new Cache($tmpRoot, $cacheDir));
    $bridge->run(['docs', 'read']);
    $cachedCount = counterRead($counterFile);
    $bridge->run(['docs', 'edit', '--apply', '--patch-file', 'x']);
    $t->ok(counterRead($counterFile) === $cachedCount + 1, 'мутация выполнилась мимо кэша');
    $bridge->run(['docs', 'read']);
    $t->ok(counterRead($counterFile) === $cachedCount + 2, 'кэш сброшен — чтение перезапущено');
});

test('CliBridge: mutatePreview→mutateApply — одноразовый токен и файл плана', function (T $t): void {
    $t->covers('Panel\Api\CliBridge::mutatePreview', 'Panel\Api\CliBridge::mutateApply',
        'Panel\Api\CliBridge::storePending');
    $tmpRoot = tmpDir('panel-root3');
    $cacheDir = tmpDir('panel-cache3');
    @mkdir($tmpRoot . '/.todoc/index', 0777, true);
    file_put_contents($tmpRoot . '/.todoc/index/CURRENT.json', '{}');
    file_put_contents($tmpRoot . '/x.patch.json', '{"ops":[]}');
    putenv('STUB_MODE=plan');
    putenv('STUB_DIGEST=d1');
    $bridge = new CliBridge(stubCli(), $tmpRoot, 'todoc', false, 20, new Cache($tmpRoot, $cacheDir));
    $bridge->run(['docs', 'read']); // прогреть кэш, чтобы проверить сброс после apply

    $preview = $bridge->mutatePreview(['docs', 'edit', '--patch-file', $tmpRoot . '/x.patch.json']);
    $t->ok(($preview['ok'] ?? null) === true, 'preview ok');
    $token = $preview['panel']['token'] ?? '';
    $t->ok($token !== '', 'panel.token выдан');
    $t->ok(($preview['data']['result']['plan_hash'] ?? '') === 'abc123', 'plan_hash в preview');
    $savedPlan = $preview['data']['result']['saved_plan'] ?? '';
    $t->ok($savedPlan !== '' && is_file($savedPlan), 'план сохранён вне датасета');
    $t->ok(str_starts_with($savedPlan, sys_get_temp_dir()), 'план во временном каталоге');

    $t->throws(fn () => $bridge->mutateApply('mut-nope'), 'panel.token_unknown', 'неизвестный токен');

    putenv('STUB_MODE=planapply');
    // Apply приходит отдельным HTTP-запросом (новый CliBridge): токен должен
    // переживать запрос через файл .cache/mutations, а не память объекта.
    $bridgeRequest2 = new CliBridge(stubCli(), $tmpRoot, 'todoc', false, 20, new Cache($tmpRoot, $cacheDir));
    $applied = $bridgeRequest2->mutateApply($token);
    $t->ok(($applied['ok'] ?? null) === true, 'apply ok (план существовал)');
    $t->ok(($applied['data']['meta']['command'] ?? '') === 'plan apply', 'apply идёт через plan apply');
    $t->ok(!is_file($savedPlan), 'файл плана удалён после apply');
    $t->throws(fn () => $bridge->mutateApply($token), 'panel.token_unknown', 'токен одноразовый');
    $leftovers = glob($cacheDir . '/*.json') ?: [];
    $t->ok($leftovers === [], 'кэш сброшен после успешного apply');
});
