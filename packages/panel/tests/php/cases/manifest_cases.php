<?php
/** Тесты TabManifest (W3): скан, валидация, сортировка, изоляция ошибок, дети. */

declare(strict_types=1);

use Panel\Api\TabManifest;

function makeTabsDir(string $prefix, array $tree): string
{
    $dir = tmpDir($prefix);
    foreach ($tree as $path => $content) {
        $file = $dir . '/' . $path;
        @mkdir(dirname($file), 0777, true);
        file_put_contents($file, is_string($content) ? $content : json_encode($content));
    }
    return $dir;
}

test('TabManifest: сборка слотов, сортировка по order', function (T $t): void {
    $t->covers('Panel\Api\TabManifest', 'Panel\Api\TabManifest::__construct', 'Panel\Api\TabManifest::build',
        'Panel\Api\TabManifest::scanSlotDirs', 'Panel\Api\TabManifest::loadConf', 'Panel\Api\TabManifest::validateConf',
        'Panel\Api\TabManifest::normalizeOps');
    $dir = makeTabsDir('panel-tabs1', [
        'left/tab.b/conf.json' => ['id' => 'left.b', 'title' => 'B', 'kind' => 'list', 'order' => 2],
        'left/tab.a/conf.json' => ['id' => 'left.a', 'title' => 'A', 'kind' => 'accordion', 'order' => 1],
        'bottom/tab.term/conf.json' => ['id' => 'bottom.term', 'title' => 'T', 'kind' => 'terminal'],
        'top/tab.x/conf.json' => ['id' => 'top.x', 'title' => 'X', 'kind' => 'header'],
    ]);
    $manifest = (new TabManifest($dir))->build();
    $t->ok(array_keys($manifest['slots']) === ['top', 'left', 'center', 'right', 'bottom'], 'все пять слотов присутствуют');
    $t->ok(array_map(static fn ($n) => $n['id'], $manifest['slots']['left']) === ['left.a', 'left.b'], 'сортировка по order');
    $t->ok($manifest['slots']['bottom'][0]['order'] === 100, 'order по умолчанию 100');
    $t->ok($manifest['errors'] === [], 'валидные conf — ошибок нет');
});

test('TabManifest: изоляция ошибок — битый json, нет id, чужой slot, лишний каталог', function (T $t): void {
    $dir = makeTabsDir('panel-tabs2', [
        'left/tab.bad/conf.json' => '{битый',
        'left/tab.noid/conf.json' => ['title' => 'нет id', 'kind' => 'list'],
        'right/tab.wrongslot/conf.json' => ['id' => 'w', 'title' => 'W', 'kind' => 'list', 'slot' => 'left'],
        'unknown/tab.z/conf.json' => ['id' => 'z', 'title' => 'Z', 'kind' => 'list'],
    ]);
    $manifest = (new TabManifest($dir))->build();
    $t->ok(count($manifest['errors']) === 3, 'три ошибки (чужой каталог слотов игнорируется)');
    $t->ok($manifest['slots']['left'] === [], 'сбойные вкладки не попали в слот');
    $badPaths = array_filter(array_map(static fn ($e) => $e['path'], $manifest['errors']),
        static fn ($path) => str_ends_with($path, '/left/tab.bad/conf.json'));
    $t->ok(count($badPaths) === 1, 'ошибка ссылается на путь');
});

test('TabManifest: ops нормализуются, мусор отбрасывается', function (T $t): void {
    $dir = makeTabsDir('panel-tabs3', [
        'center/tab.o/conf.json' => [
            'id' => 'c.o', 'title' => 'O', 'kind' => 'custom',
            'ops' => [
                ['op' => 'read', 'argv' => ['docs', 'read'], 'window' => true],
                ['argv' => ['без-op']],
                ['op' => 'badargv'],
            ],
        ],
    ]);
    $node = (new TabManifest($dir))->build()['slots']['center'][0];
    $t->ok(array_keys($node['ops']) === ['read'], 'только валидные ops');
    $t->ok($node['ops']['read']['window'] === true, 'window передан');
});

test('TabManifest: дети tab.* внутри вкладки и findNode по id', function (T $t): void {
    $t->covers('Panel\Api\TabManifest::collectChildren', 'Panel\Api\TabManifest::findNode');
    $dir = makeTabsDir('panel-tabs4', [
        'left/tab.parent/conf.json' => ['id' => 'p', 'title' => 'P', 'kind' => 'accordion'],
        'left/tab.parent/tab.child/conf.json' => ['id' => 'c', 'title' => 'C', 'kind' => 'list'],
    ]);
    $manifest = (new TabManifest($dir))->build();
    $parent = $manifest['slots']['left'][0];
    $t->ok(array_map(static fn ($n) => $n['id'], $parent['children']) === ['c'], 'ребёнок собран');
    $manifestApi = new TabManifest($dir);
    $t->ok(($manifestApi->findNode($manifest['slots'], 'c') ?? [])['id'] === 'c', 'findNode находит ребёнка');
    $t->ok($manifestApi->findNode($manifest['slots'], 'missing') === null, 'findNode промах → null');
});
