<?php
/** Тесты /api/relations/graph (W5): конверт в vis-network, D15-палитра, лимит 300. */

declare(strict_types=1);

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;

function graphController(string $root): Controller
{
    putenv('STUB_MODE=graph');
    putenv('STUB_DIGEST=d1');
    return new Controller(
        new CliBridge(stubCli(), $root, 'todoc', false, 20, new Cache($root, tmpDir('panel-graph-cache'))),
        new TabManifest(tmpDir('panel-graph-tabs')),
    );
}

test('Controller: /api/relations/graph — конверт в vis-узлы/рёбра, kind/palette', function (T $t): void {
    $t->covers('Panel\Api\Controller::relationsGraphEnvelope', 'Panel\Api\Controller::nodeKindFromId',
        'Panel\Api\Controller::paletteColor', 'Panel\Api\Controller::relationTypeUi',
        'Panel\Api\Controller::GRAPH_NODE_LIMIT');
    $root = tmpDir('panel-graph-root');
    $c = graphController($root);
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/relations/graph',
        ['from' => 'term:data-root', 'depth' => '2'], null)));
    $result = $envelope['data']['result'] ?? [];
    $t->ok(($envelope['ok'] ?? null) === true, 'graph ok');
    $t->ok(($result['from'] ?? '') === 'term:data-root', 'graph from');
    $t->ok(($result['depth'] ?? 0) === 2, 'graph depth=2');
    $t->ok(($result['truncated'] ?? null) === false, 'graph без обрезки');

    $nodesById = [];
    foreach ($result['nodes'] ?? [] as $node) {
        $nodesById[$node['id']] = $node;
    }
    $t->ok(count($nodesById) === 5, 'узлов 5 (4 валидных + рёберные эндпоинты)');
    $t->ok(($nodesById['term:data-root']['kind'] ?? '') === 'term', 'kind term из префикса');
    $t->ok(($nodesById['projects/core/glossary/data-root.md']['kind'] ?? '') === 'doc', 'путь .md → doc');
    $t->ok(($nodesById['term:data-root']['shape'] ?? '') === 'dot', 'корень — dot');
    $t->ok(($nodesById['term:data-root']['color']['border'] ?? '') === '#1a1a1a', 'корень с рамкой');
    $t->ok(str_starts_with((string) $nodesById['doc:home']['color']['background'], '#'), 'палитра по kind (hex)');

    $edges = $result['edges'] ?? [];
    $t->ok(count($edges) === 3, 'рёбер 3 (мусор без to отброшен)');
    $byType = [];
    foreach ($edges as $edge) {
        $byType[$edge['label']][] = $edge;
    }
    $t->ok(array_keys($byType) === ['mention', 'depends_on'], 'типы связей собраны');
    $t->ok(($byType['depends_on'][0]['color']['color'] ?? '') === '#ff5252', 'ui-метаданные дескриптора перекрывают палитру (D15)');
    $mentionColor = (string) $byType['mention'][0]['color']['color'];
    $t->ok(str_starts_with($mentionColor, '#') && $mentionColor !== '#ff5252', 'mention — палитра по умолчанию');
    $t->ok(array_values($result['relation_types'] ?? []) === ['mention', 'depends_on'], 'relation_types для фильтра');

    // Стабильность палитры: два вызова — тот же цвет для того же kind/type
    $envelope2 = capture(fn () => $c->dispatch(new Request('GET', '/api/relations/graph',
        ['from' => 'term:data-root', 'depth' => '2'], null)));
    $nodesFirst = $result['nodes'][0]['color']['background'];
    $nodesSecond = $envelope2['data']['result']['nodes'][0]['color']['background'];
    $t->ok($nodesFirst === $nodesSecond, 'цвет узла стабилен между вызовами');
});

test('Controller: depth clamp 1–3 и обязательный from', function (T $t): void {
    $root = tmpDir('panel-graph-root2');
    $c = graphController($root);
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/relations/graph',
        ['from' => 'x', 'depth' => '99'], null)));
    $t->ok(($envelope['data']['result']['depth'] ?? 0) === 3, 'depth clamp до 3');
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/relations/graph', [], null)));
    $t->ok(($envelope['diagnostics'][0]['code'] ?? '') === 'panel.param_required', 'без from → param_required');
});

test('Controller: лимит 300 узлов — обрезка, фильтр рёбер, предупреждение', function (T $t): void {
    $root = tmpDir('panel-graph-root3');
    putenv('STUB_GRAPH_BIG=1');
    $c = graphController($root);
    $envelope = capture(fn () => $c->dispatch(new Request('GET', '/api/relations/graph',
        ['from' => 'doc:big-1', 'depth' => '2'], null)));
    putenv('STUB_GRAPH_BIG=');
    $result = $envelope['data']['result'] ?? [];
    $t->ok(($result['truncated'] ?? null) === true, 'truncated=true при 350 узлах');
    $t->ok(count($result['nodes'] ?? []) === 300, 'узлов ровно 300');
    $t->ok(count($result['edges'] ?? []) <= 900, 'рёбра отфильтрованы по узлам');
    $t->ok(str_contains((string) ($result['warning'] ?? ''), 'сузьте фильтр'), 'честное предупреждение с подсказкой');
});
