<?php
/**
 * Диспетчер маршрутов /api/*: реестр маршрутов (per-route окно, D13/BUG-097),
 * трансляция в argv CliBridge, /api/rpc — единая точка операций вкладок.
 */

declare(strict_types=1);

namespace Panel\Api;

use Panel\Http\Request;
use Panel\Http\Response;

final class Controller
{
    /**
     * Реестр маршрутов: окно проектов per-route (реверифицировано прогонами CLI
     * 2026-12-07: у log/show/diff/types list/validate/index status --project НЕТ).
     *
     * @var array<string, array{method: string, window: bool}>
     */
    private const ROUTES = [
        '/api/meta' => ['method' => 'GET', 'window' => false],
        '/api/manifest' => ['method' => 'GET', 'window' => false],
        '/api/projects' => ['method' => 'GET', 'window' => false],
        '/api/types' => ['method' => 'GET', 'window' => false],
        '/api/documents' => ['method' => 'GET', 'window' => true],
        '/api/document' => ['method' => 'GET', 'window' => true],
        '/api/records' => ['method' => 'GET', 'window' => true],
        '/api/record' => ['method' => 'GET', 'window' => true],
        '/api/relations/graph' => ['method' => 'GET', 'window' => true],
        '/api/calls' => ['method' => 'GET', 'window' => false],
        '/api/descriptors' => ['method' => 'GET', 'window' => false],
        '/api/descriptor' => ['method' => 'GET', 'window' => false],
        '/api/diagnostics' => ['method' => 'GET', 'window' => false],
        '/api/inspector' => ['method' => 'GET', 'window' => true],
        '/api/log' => ['method' => 'GET', 'window' => false],
        '/api/show' => ['method' => 'GET', 'window' => false],
        '/api/diff' => ['method' => 'GET', 'window' => false],
    ];

    /** fresh=1 в query — обход кэша чтений этого запроса (план cli-freshness, B1). */
    private bool $fresh = false;

    public function __construct(
        private readonly CliBridge $bridge,
        private readonly TabManifest $manifest,
        private readonly string $descriptorsDir = '',
    ) {
    }

    /** Обёртка моста: fresh=1 отключает кэш чтений на этот запрос. */
    private function run(array $argv, array $opts = []): array
    {
        if ($this->fresh) {
            $opts['cache'] = false;
        }
        return $this->bridge->run($argv, $opts);
    }

    public function dispatch(Request $request): void
    {
        try {
            $this->fresh = in_array((string) $request->queryParam('fresh'), ['1', 'true'], true);
            if ($request->path === '/api/rpc' && $request->method === 'POST') {
                $this->rpcEnvelope($request);
                return;
            }
            if ($request->path === '/api/exec' && $request->method === 'POST') {
                $this->execEnvelope($request);
                return;
            }
            $route = self::ROUTES[$request->path] ?? null;
            if ($route === null || $route['method'] !== $request->method) {
                Response::error('panel.not_found', 'Маршрут не найден: ' . $request->path, 404);
                return;
            }
            $envelope = $this->buildEnvelope($request, (bool) $route['window']);
            Response::json($envelope);
        } catch (PanelException $exception) {
            Response::error(
                $exception->errorCode,
                $exception->getMessage(),
                $exception->status,
                $exception->hint,
            );
        }
    }

    /** @return array<string, mixed> */
    private function buildEnvelope(Request $request, bool $window): array
    {
        return match ($request->path) {
            '/api/meta' => $this->metaEnvelope(),
            '/api/manifest' => $this->manifestEnvelope(),
            '/api/projects' => $this->projectsEnvelope(),
            '/api/types' => $this->typesEnvelope($request),
            '/api/documents' => $this->documentsEnvelope($request, $window),
            '/api/document' => $this->documentEnvelope($request, $window),
            '/api/records' => $this->recordsEnvelope($request, $window),
            '/api/record' => $this->recordEnvelope($request, $window),
            '/api/relations/graph' => $this->relationsGraphEnvelope($request, $window),
            '/api/calls' => $this->callsEnvelope(),
            '/api/descriptors' => $this->descriptorsEnvelope(),
            '/api/descriptor' => $this->descriptorEnvelope($request),
            '/api/diagnostics' => $this->diagnosticsEnvelope($window),
            '/api/inspector' => $this->inspectorEnvelope($request, $window),
            '/api/log' => $this->logEnvelope($request, $window),
            '/api/show' => $this->showEnvelope($request, $window),
            '/api/diff' => $this->diffEnvelope($request, $window),
            default => throw new PanelException('panel.not_found', 'Маршрут не найден', 404),
        };
    }

    /** @return array<string, mixed> */
    private function metaEnvelope(): array
    {
        $status = $this->run(['index', 'status'], ['window' => false]);
        $datasets = $status['data']['result']['datasets'] ?? null;
        $digest = null;
        if (is_array($datasets)) {
            foreach ($datasets as $dataset) {
                if (is_array($dataset) && ($dataset['current'] ?? false) === true
                    && is_string($dataset['corpus_digest'] ?? null)) {
                    $digest = $dataset['corpus_digest'];
                    break;
                }
            }
            if ($digest === null && is_array($datasets[0] ?? null)
                && is_string($datasets[0]['corpus_digest'] ?? null)) {
                $digest = $datasets[0]['corpus_digest'];
            }
        }
        return $this->wrap([
            'command' => 'panel.meta',
            'php' => PHP_VERSION,
            'root' => $this->bridge->root(),
            'project' => $this->bridge->project(),
            'readonly' => $this->bridge->readonly(),
            'todoc_version' => null,
            'corpus_digest' => is_string($digest) ? $digest : null,
            'cache' => $this->bridge->cacheStatus(),
        ]);
    }

    /** @return array<string, mixed> */
    private function manifestEnvelope(): array
    {
        $manifest = $this->manifest->build();
        return $this->wrap([
            'command' => 'panel.manifest',
            'slots' => $manifest['slots'],
            'errors' => $manifest['errors'],
        ]);
    }

    /** @return array<string, mixed> */
    private function projectsEnvelope(): array
    {
        $envelope = $this->run(['project', 'list'], ['window' => false]);
        $items = $envelope['data']['result']['items'] ?? [];
        return $this->wrap(['command' => 'panel.projects', 'items' => is_array($items) ? $items : []]);
    }

    /** @return array<string, mixed> */
    private function typesEnvelope(Request $request): array
    {
        $kinds = ['dir_type', 'doc_type', 'entity_type', 'relation_type'];
        $cursor = $request->queryParam('cursor');
        $lists = [];
        foreach ($kinds as $kind) {
            $argv = ['types', 'list', '--kind', $kind, '--limit', '1000'];
            if (is_string($cursor) && $cursor !== '') {
                $argv[] = '--cursor';
                $argv[] = $cursor;
            }
            $envelope = $this->run($argv, ['window' => false]);
            $items = $envelope['data']['result']['items'] ?? [];
            $lists[$kind] = is_array($items) ? $items : [];
        }
        // Счётчики документов/записей по типам (шаг 1 T3): один list + группировка
        // --origin document (JSON-зеркала records/documents не задваивают счётчики).
        $counts = [
            'doc_type' => $this->countByType(['docs', 'list', '--origin', 'document'], 'doc_type'),
            'entity_type' => $this->countByType(['records', 'list'], 'entity_type'),
        ];
        return $this->wrap(['command' => 'panel.types', 'types' => $lists, 'counts' => $counts]);
    }

    /**
     * Реестр дескрипторов по группам (первый токен argv) — T10 шаг 2.
     *
     * @return array<string, mixed>
     */
    private function descriptorsEnvelope(): array
    {
        $descriptors = $this->loadDescriptors();
        ksort($descriptors);
        /** @var array<string, list<array<string, mixed>>> $groups */
        $groups = [];
        foreach ($descriptors as $descriptor) {
            $group = (string) ($descriptor['argv'][0] ?? 'прочее');
            $groups[$group][] = [
                'id' => $descriptor['id'],
                'title' => $descriptor['title'],
                'kind' => $descriptor['kind'],
            ];
        }
        return $this->wrap([
            'command' => 'panel.descriptors',
            'total' => count($descriptors),
            'groups' => $groups,
        ]);
    }

    /** GET /api/descriptor?id — полный дескриптор команды (форма пульта). */
    private function descriptorEnvelope(Request $request): array
    {
        $id = $this->requireParam($request, 'id');
        $descriptor = $this->loadDescriptors()[$id] ?? null;
        if ($descriptor === null) {
            throw new PanelException('panel.descriptor_unknown', 'Дескриптор не найден: ' . $id, 404);
        }
        return $this->wrap(['command' => 'panel.descriptor'] + $descriptor);
    }

    /**
     * POST /api/exec {id, args} — пульт (T10): мост выполняет только kind=read;
     * kind=mutate → panel.mutator_forbidden (мутатор идёт через preview→Apply с
     * CAS-токеном, D14); защитный guard: args с --apply/--ack тоже отказ.
     * Опции моста (--root/--output/--project…) дескриптору не передаются.
     */
    private function execEnvelope(Request $request): void
    {
        $body = $request->body ?? [];
        $id = is_string($body['id'] ?? null) ? $body['id'] : '';
        if ($id === '') {
            Response::error('panel.rpc_invalid', 'Ожидается поле id', 400);
            return;
        }
        $descriptor = $this->loadDescriptors()[$id] ?? null;
        if ($descriptor === null) {
            Response::error('panel.descriptor_unknown', 'Дескриптор не найден: ' . $id, 404);
            return;
        }
        $args = is_array($body['args'] ?? null) ? $body['args'] : [];
        foreach ($args as $name => $value) {
            if (in_array((string) $name, ['--apply', '--ack'], true) && $value !== null && $value !== false) {
                Response::error(
                    'panel.mutator_forbidden',
                    sprintf('%s — мутатор: выполняйте через preview→Apply с CAS-токеном (D14)', $id),
                    403,
                    'Формы мутаторов — в редакторе/истории; пульт исполняет только чтения.',
                );
                return;
            }
        }
        if (($descriptor['kind'] ?? 'read') !== 'read') {
            Response::error(
                'panel.mutator_forbidden',
                sprintf('%s — мутатор: выполняйте через preview→Apply с CAS-токеном (D14)', $id),
                403,
                'Формы мутаторов — в редакторе/истории; пульт исполняет только чтения.',
            );
            return;
        }
        /** @var array<string, mixed> $args */
        // Окно per-command (bug-scope-flags-inconsistent): дескриптор несёт window=true, если команда
        // принимает --project (генератор парсит help); иначе окно не передаётся.
        $window = ($descriptor['window'] ?? false) === true && $this->bridge->project() !== '';
        $argv = $this->buildOpArgv(['argv' => $descriptor['argv']], $args);
        $result = $this->run($argv, ['window' => $window]);
        Response::json($result);
    }

    /**
     * Дескрипторы из descriptors/commands/*.json (D12: файлы коммитятся, число
     * не хардкодится); без каталога — честно пусто.
     *
     * @return array<string, array<string, mixed>>
     */
    private function loadDescriptors(): array
    {
        if ($this->descriptorsDir === '' || !is_dir($this->descriptorsDir)) {
            return [];
        }
        /** @var list<string>|false $files */
        $files = glob($this->descriptorsDir . '/*.json') ?: [];
        sort($files);
        /** @var array<string, array<string, mixed>> $descriptors */
        $descriptors = [];
        foreach ($files as $file) {
            $raw = @file_get_contents($file);
            $descriptor = is_string($raw) ? json_decode($raw, true) : null;
            if (is_array($descriptor) && isset($descriptor['id'], $descriptor['argv'], $descriptor['kind'])) {
                $descriptors[(string) $descriptor['id']] = $descriptor;
            }
        }
        return $descriptors;
    }

    /** GET /api/calls — кольцевой журнал вызовов моста (T8, последние 200, новые сверху). */
    private function callsEnvelope(): array
    {
        return $this->wrap([
            'command' => 'panel.calls',
            'items' => $this->bridge->callJournal(200),
        ]);
    }

    /**
     * GET /api/diagnostics — сводка нижней вкладки «Диагностики» (T8): validate --all
     * (без окна), stale (с окном), manifest.errors сбойных вкладок. Диагностики здесь
     * — ДАННЫЕ (ok:true, списки внутри), не отказ RPC.
     *
     * @return array<string, mixed>
     */
    private function diagnosticsEnvelope(bool $window): array
    {
        $validate = $this->run(['validate', '--all'], ['window' => false, 'cache' => false]);
        $stale = $this->run(['stale', '--limit', '500'], ['window' => $window]);
        $manifest = $this->manifest->build();
        return $this->wrap([
            'command' => 'panel.diagnostics',
            'validate' => [
                'ok' => (bool) ($validate['ok'] ?? false),
                'diagnostics' => is_array($validate['diagnostics'] ?? null) ? $validate['diagnostics'] : [],
            ],
            'stale' => is_array($stale['data']['result']['items'] ?? null) ? $stale['data']['result']['items'] : [],
            'manifest_errors' => $manifest['errors'],
        ]);
    }

    /**
     * GET /api/inspector?id=<id> — агрегат правой панели (T7): одним пакетом
     * 3 вызова CLI с кэшем по digest (шаг 2): docs read (--fields без text —
     * дёшево) → meta/теги/путь, relations graph --depth 1 → упоминания и
     * соседи, stale --path → дрейф пути. next_actions собираются со всех
     * конвертов (D16: только подсказки, без auto-execution).
     *
     * @return array<string, mixed>
     */
    private function inspectorEnvelope(Request $request, bool $window): array
    {
        $id = $this->requireParam($request, 'id');
        $meta = $this->run(
            ['docs', 'read', '--id', $id, '--fields', 'id,title,doc_type,hash,path,updated,tags,truncated'],
            ['window' => $window],
        );
        $metaResult = $meta['data']['result'] ?? [];
        $path = is_string($metaResult['path'] ?? null) ? $metaResult['path'] : '';
        $graph = $this->run(
            ['relations', 'graph', '--from', $id, '--depth', '1', '--limit', '1000'],
            ['window' => $window],
        );
        $graphResult = $graph['data']['result'] ?? [];
        /** @var list<array<string, mixed>> $mentions */
        $mentions = [];
        /** @var list<array<string, mixed>> $neighbors */
        $neighbors = [];
        foreach (is_array($graphResult['edges'] ?? null) ? $graphResult['edges'] : [] as $edge) {
            if (!is_array($edge) || !isset($edge['from'], $edge['to'], $edge['type_id'])) {
                continue;
            }
            $typeId = (string) $edge['type_id'];
            $peer = (string) $edge['to'] === $id ? (string) $edge['from'] : (string) $edge['to'];
            $entry = ['peer' => $peer, 'type' => $typeId, 'via' => (string) ($edge['via'] ?? '')];
            if ($typeId === 'mention' || (string) ($edge['via'] ?? '') === 'mention') {
                $mentions[] = $entry;
            } else {
                $neighbors[] = $entry;
            }
        }
        $drifts = [];
        if ($path !== '') {
            $stale = $this->run(['stale', '--path', $path, '--limit', '100'], ['window' => $window]);
            $items = $stale['data']['result']['items'] ?? [];
            if (is_array($items)) {
                $drifts = array_values(array_filter($items, static fn ($item): bool => is_array($item)));
            }
        }
        /** @var list<array<string, mixed>> $nextActions */
        $nextActions = [];
        foreach ([$meta, $graph] as $envelope) {
            foreach ($envelope['next_actions'] ?? [] as $action) {
                if (is_array($action)) {
                    $nextActions[] = $action;
                }
            }
        }
        return $this->wrap([
            'command' => 'panel.inspector',
            'id' => $id,
            'meta' => is_array($metaResult) ? $metaResult : [],
            'mentions' => $mentions,
            'neighbors' => $neighbors,
            'drifts' => $drifts,
            'next_actions' => $nextActions,
        ]);
    }

    /** GET /api/log — лента истории (опционально по пути); log БЕЗ --project (bug-scope-flags-inconsistent). */
    private function logEnvelope(Request $request, bool $window): array
    {
        $argv = ['log'];
        $path = $request->queryParam('path');
        if (is_string($path) && $path !== '') {
            $argv[] = '--path';
            $argv[] = $path;
        }
        $kind = $request->queryParam('kind');
        if (is_string($kind) && $kind !== '') {
            $argv[] = '--kind';
            $argv[] = $kind;
        }
        $envelope = $this->listEnvelope($argv, $request, $window, 'panel.log');
        return $envelope;
    }

    /** GET /api/show?path&rev — содержимое файла на ревизии (REV — позиционный). */
    private function showEnvelope(Request $request, bool $window): array
    {
        $path = $this->requireParam($request, 'path');
        $rev = $request->queryParam('rev');
        $argv = ['show'];
        if (is_string($rev) && $rev !== '') {
            $argv[] = $rev;
        }
        $argv[] = '--path';
        $argv[] = $path;
        $envelope = $this->run($argv, ['window' => $window]);
        return $this->wrap(['command' => 'panel.show'] + ($envelope['data'] ?? []));
    }

    /** GET /api/diff?path&rev_a[&rev_b] — разница ревизий; без rev_b — с текущим. */
    private function diffEnvelope(Request $request, bool $window): array
    {
        $path = $this->requireParam($request, 'path');
        $revA = $request->queryParam('rev_a');
        $revB = $request->queryParam('rev_b');
        $argv = ['diff'];
        if (is_string($revA) && $revA !== '') {
            $argv[] = $revA;
            if (is_string($revB) && $revB !== '') {
                $argv[] = $revB;
            }
        }
        $argv[] = '--path';
        $argv[] = $path;
        $envelope = $this->run($argv, ['window' => $window]);
        return $this->wrap(['command' => 'panel.diff'] + ($envelope['data'] ?? []));
    }

    /** Лимит узлов графа (шаг 4 T5: ≤300, при превышении — предупреждение). */
    private const GRAPH_NODE_LIMIT = 300;

    /**
     * GET /api/relations/graph?from=<id>&depth=N: конверт CLI (nodes — строки,
     * edges — {type_id,from,to,via,...}) в узлы/рёбра vis-network (шаг 2 T5):
     * цвет узла — по выведенному виду id (D15: палитра по умолчанию, ui-метаданные
     * дескриптора relation_type перекрывают, если заданы); лимит 300 узлов —
     * честное предупреждение и подсказка сузить фильтр/глубину (шаг 4 T5).
     *
     * @return array<string, mixed>
     */
    private function relationsGraphEnvelope(Request $request, bool $window): array
    {
        $from = $this->requireParam($request, 'from');
        $depthRaw = $request->queryParam('depth');
        $depth = is_numeric($depthRaw) ? max(1, min(3, (int) $depthRaw)) : 2;
        $argv = ['relations', 'graph', '--from', $from, '--depth', (string) $depth, '--limit', '1000'];
        $envelope = $this->run($argv, ['window' => $window]);
        $result = $envelope['data']['result'] ?? [];
        $rawNodes = is_array($result['nodes'] ?? null) ? $result['nodes'] : [];
        $rawEdges = is_array($result['edges'] ?? null) ? $result['edges'] : [];
        $relationUi = $this->relationTypeUi();
        $edgeLimit = self::GRAPH_NODE_LIMIT * 3;
        /** @var list<array<string, mixed>> $edges */
        $edges = [];
        $relationTypes = [];
        foreach ($rawEdges as $edge) {
            if (!is_array($edge) || !isset($edge['from'], $edge['to'], $edge['type_id'])) {
                continue;
            }
            if (count($edges) >= $edgeLimit) {
                break;
            }
            $typeId = (string) $edge['type_id'];
            $relationTypes[$typeId] = true;
            $color = $relationUi[$typeId]['color'] ?? $this->paletteColor($typeId);
            $edges[] = [
                'id' => $typeId . ':' . (string) $edge['from'] . '->' . (string) $edge['to'],
                'from' => (string) $edge['from'],
                'to' => (string) $edge['to'],
                'label' => $typeId,
                'color' => ['color' => $color],
                'via' => (string) ($edge['via'] ?? ''),
            ];
        }
        /** @var list<string> $nodeIds */
        $nodeIds = [];
        foreach ($rawNodes as $node) {
            if (is_string($node) && $node !== '') {
                $nodeIds[] = $node;
            }
        }
        foreach ($edges as $edge) {
            foreach ([$edge['from'], $edge['to']] as $endpoint) {
                if (!in_array($endpoint, $nodeIds, true)) {
                    $nodeIds[] = $endpoint;
                }
            }
        }
        $truncated = count($nodeIds) > self::GRAPH_NODE_LIMIT;
        if ($truncated) {
            $nodeIds = array_slice($nodeIds, 0, self::GRAPH_NODE_LIMIT);
            $keep = array_fill_keys($nodeIds, true);
            $edges = array_values(array_filter(
                $edges,
                static fn (array $edge): bool => isset($keep[$edge['from']], $keep[$edge['to']]),
            ));
        }
        /** @var list<array<string, mixed>> $nodes */
        $nodes = [];
        foreach ($nodeIds as $id) {
            $kind = $this->nodeKindFromId($id);
            $isRoot = $id === $from;
            $nodes[] = [
                'id' => $id,
                'label' => mb_strlen($id) > 34 ? mb_substr($id, 0, 32) . '…' : $id,
                'kind' => $kind,
                'shape' => $isRoot ? 'dot' : 'ellipse',
                'color' => ['background' => $this->paletteColor($kind), 'border' => $isRoot ? '#1a1a1a' : 'transparent'],
                'font' => ['size' => $isRoot ? 16 : 11],
            ];
        }
        $result = [
            'command' => 'panel.graph',
            'from' => $from,
            'depth' => $depth,
            'nodes' => $nodes,
            'edges' => $edges,
            'relation_types' => array_keys($relationTypes),
            'truncated' => $truncated,
        ];
        if ($truncated) {
            $result['warning'] = sprintf(
                'Граф обрезан до %d узлов — сузьте фильтр или уменьшите глубину',
                self::GRAPH_NODE_LIMIT,
            );
        }
        return $this->wrap($result);
    }

    /**
     * ui-метаданные relation_type (FR-3.6/D15): {type_id: {color, icon}} — только
     * если дескриптор задаёт ui; иначе пусто (используется палитра по умолчанию).
     *
     * @return array<string, array<string, string>>
     */
    private function relationTypeUi(): array
    {
        $envelope = $this->run(['types', 'list', '--kind', 'relation_type', '--limit', '1000'], ['window' => false]);
        $items = $envelope['data']['result']['items'] ?? [];
        if (!is_array($items)) {
            return [];
        }
        /** @var array<string, array<string, string>> $ui */
        $ui = [];
        foreach ($items as $item) {
            if (!is_array($item) || !isset($item['type_id']) || !isset($item['ui']) || !is_array($item['ui'])) {
                continue;
            }
            $color = is_string($item['ui']['color'] ?? null) ? $item['ui']['color'] : null;
            $icon = is_string($item['ui']['icon'] ?? null) ? $item['ui']['icon'] : null;
            if ($color !== null || $icon !== null) {
                $ui[(string) $item['type_id']] = array_filter([
                    'color' => $color ?? '',
                    'icon' => $icon ?? '',
                ], static fn (string $value): bool => $value !== '');
            }
        }
        return $ui;
    }

    /** Вид сущности по id: doc:/rec:/term:/folder:/путь → ключ палитры (D15). */
    private function nodeKindFromId(string $id): string
    {
        if (str_starts_with($id, 'doc:')) {
            return 'doc';
        }
        if (str_starts_with($id, 'rec:')) {
            return 'record';
        }
        if (str_starts_with($id, 'term:')) {
            return 'term';
        }
        if (str_starts_with($id, 'folder:')) {
            return 'folder';
        }
        if (str_ends_with($id, '.md') || str_ends_with($id, '.json')) {
            return 'doc';
        }
        return 'other';
    }

    /**
     * Стабильный цвет из палитры по хэшу seed (sha1 → индекс) — палитра D15
     * по умолчанию, когда ui-метаданные не заданы.
     */
    private function paletteColor(string $seed): string
    {
        $palette = [
            '#4e79a7', '#f28e2b', '#59a14f', '#e15759', '#76b7b2',
            '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac',
        ];
        $index = (int) (hexdec(substr(sha1($seed), 0, 6)) % count($palette));
        return $palette[$index];
    }

    /**
     * Группировка списка по полю типа: {тип: число} (для бейджей аккордеона).
     *
     * @param list<string> $argv
     * @return array<string, int>
     */
    private function countByType(array $argv, string $field): array
    {
        $envelope = $this->run([...$argv, '--limit', '1000'], ['window' => true]);
        $items = $envelope['data']['result']['items'] ?? [];
        if (!is_array($items)) {
            return [];
        }
        /** @var array<string, int> $counts */
        $counts = [];
        foreach ($items as $item) {
            if (!is_array($item)) {
                continue;
            }
            $type = $item[$field] ?? null;
            if (is_string($type) && $type !== '') {
                $counts[$type] = ($counts[$type] ?? 0) + 1;
            }
        }
        return $counts;
    }

    /** @return array<string, mixed> */
    private function documentsEnvelope(Request $request, bool $window): array
    {
        $argv = ['docs', 'list'];
        $docType = $request->queryParam('doc_type');
        if (is_string($docType) && $docType !== '') {
            $argv[] = '--doc-type';
            $argv[] = $docType;
        }
        $query = $request->queryParam('query');
        if (is_string($query) && $query !== '') {
            $argv[] = '--query';
            $argv[] = $query;
        }
        $argv[] = '--origin';
        $argv[] = 'document';
        return $this->listEnvelope($argv, $request, $window, 'panel.documents');
    }

    /** @return array<string, mixed> */
    private function documentEnvelope(Request $request, bool $window): array
    {
        $id = $this->requireParam($request, 'id');
        $envelope = $this->run(
            ['docs', 'read', '--id', $id],
            ['window' => $window],
        );
        return $this->wrap(['command' => 'panel.document'] + ($envelope['data'] ?? []));
    }

    /** @return array<string, mixed> */
    private function recordsEnvelope(Request $request, bool $window): array
    {
        $argv = ['records', 'list'];
        $entityType = $request->queryParam('entity_type');
        if (is_string($entityType) && $entityType !== '') {
            $argv[] = '--entity-type';
            $argv[] = $entityType;
        }
        return $this->listEnvelope($argv, $request, $window, 'panel.records');
    }

    /** @return array<string, mixed> */
    private function recordEnvelope(Request $request, bool $window): array
    {
        $id = $this->requireParam($request, 'id');
        $envelope = $this->run(
            ['records', 'read', '--id', $id],
            ['window' => $window],
        );
        return $this->wrap(['command' => 'panel.record'] + ($envelope['data'] ?? []));
    }

    /**
     * Общий список: limit/cursor/fields поверх готовых argv (обе стороны окна).
     *
     * @param list<string> $argv
     * @return array<string, mixed>
     */
    private function listEnvelope(array $argv, Request $request, bool $window, string $command): array
    {
        $limit = $request->queryParam('limit');
        $argv[] = '--limit';
        $argv[] = is_numeric($limit) ? (string) (int) $limit : '50';
        $cursor = $request->queryParam('cursor');
        if (is_string($cursor) && $cursor !== '') {
            $argv[] = '--cursor';
            $argv[] = $cursor;
        }
        $envelope = $this->run($argv, ['window' => $window]);
        return $this->wrap(['command' => $command] + ($envelope['data'] ?? []));
    }

    /**
     * POST /api/rpc {tab, op, params?, token?}: единая точка операций вкладок (§4.1).
     * kind=read → bridge.run; kind=mutate без token → mutatePreview (одноразовый
     * panel.token в ответе); с token → mutateApply (D14).
     */
    private function rpcEnvelope(Request $request): void
    {
        $body = $request->body ?? [];
        $tabId = is_string($body['tab'] ?? null) ? $body['tab'] : '';
        $opName = is_string($body['op'] ?? null) ? $body['op'] : '';
        if ($tabId === '' || $opName === '') {
            Response::error('panel.rpc_invalid', 'Ожидаются поля tab и op', 400);
            return;
        }
        $manifest = $this->manifest->build();
        $node = $this->manifest->findNode($manifest['slots'], $tabId);
        if ($node === null) {
            Response::error('panel.tab_unknown', 'Вкладка не найдена: ' . $tabId, 404);
            return;
        }
        $op = $node['ops'][$opName] ?? null;
        if (!is_array($op)) {
            Response::error('panel.op_unknown', 'Операция не объявлена: ' . $opName, 404);
            return;
        }
        $params = is_array($body['params'] ?? null) ? $body['params'] : [];
        $token = is_string($body['token'] ?? null) ? $body['token'] : null;
        // Тело патча (D14): {ops:[...]} для line-правок, {metadata:[...]} для
        // полей записи; сервер пишет его во временный файл вне датасета и
        // подставляет --patch-file (мутации никогда не принимают путь от клиента).
        $patch = $body['patch'] ?? null;
        // CAS (D14): --if-hash не совместим с --save-plan на стороне CLI —
        // изымаем и сверяем на мосту (preview + apply).
        $expectedHash = null;
        if (isset($params['--if-hash']) && is_string($params['--if-hash']) && $params['--if-hash'] !== '') {
            $expectedHash = $params['--if-hash'];
        }
        unset($params['--if-hash']);
        if (is_array($patch) && $op['kind'] === 'mutate') {
            $patchFile = $this->writePatchFile($patch);
            unset($params['--patch-file'], $params['patch-file']);
            $params['--patch-file'] = $patchFile;
        }

        if ($op['kind'] === 'mutate') {
            // Патч-файл НЕ удаляется после preview: сохранённый план повторяет
            // argv с --patch-file, apply перечитывает его. Удалит mutateApply.
            try {
                $envelope = $this->mutateEnvelope($op, $params, $token, $expectedHash);
            } catch (PanelException) {
                if (isset($patchFile) && is_string($patchFile) && is_file($patchFile)) {
                    @unlink($patchFile);
                }
                throw;
            }
            Response::json($envelope);
            return;
        }
        $argv = $this->buildOpArgv($op, $params);
        $result = $this->run($argv, ['window' => $op['window']]);
        Response::json($result);
    }

    /**
     * Патч во временный файл вне датасета (sys-темп); возвращает путь.
     *
     * @param array<string, mixed> $patch
     */
    private function writePatchFile(array $patch): string
    {
        $raw = json_encode($patch, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        if (!is_string($raw)) {
            throw new PanelException('panel.patch_invalid', 'Патч не сериализуется в JSON', 400);
        }
        $file = (string) tempnam(sys_get_temp_dir(), 'panel-patch-');
        if (@file_put_contents($file, $raw) === false) {
            throw new PanelException('panel.patch_unwritable', 'Временный файл патча не записан', 500);
        }
        return $file;
    }

    /**
     * @param array<string, mixed> $op
     * @param array<string, mixed> $params
     * @return array<string, mixed>
     */
    private function mutateEnvelope(array $op, array $params, ?string $token, ?string $expectedHash = null): array
    {
        if (is_string($token) && $token !== '') {
            return $this->bridge->mutateApply($token);
        }
        $envelope = $this->bridge->mutatePreview($this->buildOpArgv($op, $params), $expectedHash);
        return $envelope;
    }

    /**
     * argv операции + параметры: {name: value} → [name, value] после фиксированного
     * префикса argv; имя параметра с префиксом '--' передаётся как флаг.
     *
     * @param array<string, mixed> $op
     * @param array<string, mixed> $params
     * @return list<string>
     */
    private function buildOpArgv(array $op, array $params): array
    {
        /** @var list<string> $argv */
        $argv = $op['argv'];
        foreach ($params as $name => $value) {
            // Позиционные аргументы (например, REV у show/diff/revert): {'_': [..]}.
            if ($name === '_') {
                $positionals = is_array($value) ? $value : [$value];
                foreach ($positionals as $positional) {
                    if (is_scalar($positional) && (string) $positional !== '') {
                        $argv[] = (string) $positional;
                    }
                }
                continue;
            }
            if ($value === null || $value === false || $value === '') {
                continue;
            }
            if ($value === true) {
                $argv[] = str_starts_with((string) $name, '--') ? (string) $name : '--' . $name;
                continue;
            }
            if (is_array($value)) {
                $value = implode(',', array_map('strval', $value));
            }
            $argv[] = str_starts_with((string) $name, '--') ? (string) $name : '--' . $name;
            $argv[] = (string) $value;
        }
        return $argv;
    }

    /** @return array<string, mixed> */
    private function wrap(array $result): array
    {
        return [
            'schema_version' => 2,
            'ok' => true,
            'data' => [
                'meta' => ['command' => $result['command']],
                'result' => $result,
            ],
            'panel' => ['cache' => $this->bridge->cacheStatus()],
            'diagnostics' => [],
            'next_actions' => [],
            'guidance' => ['profile' => 'ru', 'mode' => 'compact', 'items' => []],
        ];
    }

    private function requireParam(Request $request, string $name): string
    {
        $value = $request->queryParam($name);
        if (!is_string($value) || $value === '') {
            throw new PanelException(
                'panel.param_required',
                sprintf('Обязательный query-параметр %s отсутствует', $name),
                400,
            );
        }
        return $value;
    }
}
