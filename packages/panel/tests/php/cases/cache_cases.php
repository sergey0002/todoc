<?php
/** Тесты Cache (W2): get/set/clear, битые записи, digest по mtime CURRENT.json. */

declare(strict_types=1);

use Panel\Api\Cache;

test('Cache: get/set/clear и битые записи', function (T $t): void {
    $t->covers(
        'Panel\Api\Cache',
        'Panel\Api\Cache::__construct',
        'Panel\Api\Cache::get',
        'Panel\Api\Cache::set',
        'Panel\Api\Cache::clear',
        'Panel\Api\Cache::path',
    );
    $dir = tmpDir('panel-cache-unit');
    $cache = new Cache('/data/root', $dir);
    $t->ok(is_dir($dir), 'каталог кэша создан');
    $t->ok($cache->get('k1') === null, 'промах по отсутствующему ключу');

    $cache->set('k1', ['ok' => true, 'data' => ['meta' => ['command' => 'docs read']]]);
    $hit = $cache->get('k1');
    $t->ok(($hit['ok'] ?? null) === true, 'попадание после set');

    file_put_contents($dir . '/' . sha1('bad') . '.json', '{битый json');
    $t->ok($cache->get('bad') === null, 'битая запись → null (не исключение)');

    $cache->set('k2', ['ok' => true]);
    $cache->clear();
    $t->ok($cache->get('k1') === null, 'clear удаляет записи');
    $t->ok($cache->get('k2') === null, 'clear удаляет все записи');
});

test('Cache: нет CURRENT.json → digest null без вызова fetchStatus', function (T $t): void {
    $dir = tmpDir('panel-cache-digest');
    $cache = new Cache(tmpDir('panel-root-empty'), $dir);
    $called = false;
    $digest = $cache->digest(function () use (&$called): ?string {
        $called = true;
        return 'never';
    });
    $t->ok($digest === null, 'digest null без индекса');
    $t->ok(!$called, 'CLI не вызывался');
});

test('Cache: digest мемоизируется по mtime и пересчитывается при смене', function (T $t): void {
    $t->covers('Panel\Api\Cache::digest');
    $root = tmpDir('panel-root-digest');
    @mkdir($root . '/.todoc/index', 0777, true);
    $current = $root . '/.todoc/index/CURRENT.json';
    file_put_contents($current, '{"generation":1}');
    $dir = tmpDir('panel-cache-digest2');
    $cache = new Cache($root, $dir);

    $calls = 0;
    $fetch = function () use (&$calls): string {
        $calls += 1;
        return 'd' . $calls;
    };
    $t->ok($cache->digest($fetch) === 'd1', 'первый digest');
    $t->ok($cache->digest($fetch) === 'd1', 'второй вызов — из мемо (mtime тот же)');
    $t->ok($calls === 1, 'CLI вызван один раз');

    touch($current, time() + 10);
    $t->ok($cache->digest($fetch) === 'd2', 'после смены mtime — пересчёт');
    $t->ok($calls === 2, 'CLI вызван второй раз');

    file_put_contents($dir . '/digest.json', '{битый json');
    $t->ok($cache->digest($fetch) === 'd3', 'битый маркер → пересчёт без исключения');
});
