<?php
/** Стаб CLI todoc для php-тестов моста: поведение через переменную STUB_MODE. */

declare(strict_types=1);

$mode = getenv('STUB_MODE') ?: 'ok';
/** @var list<string> $argv */
$argvRaw = $argv ?? [];
$tokens = array_slice($argvRaw, 1);
$command = [];
$positional = ['show', 'diff', 'revert', 'explain-path'];
if (in_array($tokens[0] ?? null, $positional, true)) {
    $command[] = (string) $tokens[0];
} else {
    foreach ($tokens as $token) {
        if ($token !== '' && $token[0] === '-') {
            break;
        }
        $command[] = $token;
    }
}
$commandName = $command === [] ? 'todoc' : implode(' ', $command);

if ($mode === 'echo') {
    echo json_encode([
        'ok' => true,
        'data' => ['meta' => ['command' => $commandName, 'argv' => $tokens], 'result' => []],
    ]);
    exit(0);
}
if ($mode === 'nonjson') {
    echo 'это точно не JSON';
    exit(0);
}
if ($mode === 'slow') {
    sleep(10);
    exit(0);
}
if ($mode === 'counter') {
    $file = getenv('STUB_COUNTER') ?: (sys_get_temp_dir() . '/stub-counter');
    $n = (int) @file_get_contents($file) + 1;
    file_put_contents($file, (string) $n);
    if ($commandName === 'index status') {
        echo json_encode([
            'ok' => true,
            'data' => [
                'meta' => ['command' => 'index status'],
                'result' => ['datasets' => [
                    ['current' => true, 'corpus_digest' => getenv('STUB_DIGEST') ?: 'd1'],
                ]],
            ],
        ]);
        exit(0);
    }
    echo json_encode([
        'ok' => true,
        'data' => ['meta' => ['command' => $commandName], 'result' => ['n' => $n]],
    ]);
    exit(0);
}
if ($mode === 'fail') {
    echo json_encode([
        'ok' => false,
        'data' => null,
        'diagnostics' => [['code' => 'stub.no', 'message' => 'нет']],
    ]);
    exit(5);
}
if ($mode === 'wrongcmd') {
    echo json_encode([
        'ok' => true,
        'data' => ['meta' => ['command' => 'other'], 'result' => []],
    ]);
    exit(0);
}
if ($mode === 'diag') {
    if ($commandName === 'validate') {
        echo json_encode([
            'ok' => true,
            'data' => ['meta' => ['command' => 'validate'], 'result' => []],
            'diagnostics' => [
                ['code' => 'markdown.link.target_missing', 'severity' => 'error', 'message' => 'цель не найдена', 'path' => 'projects/todoc/HOME.md'],
            ],
        ]);
        exit(0);
    }
    if ($commandName === 'stale') {
        echo json_encode([
            'ok' => true,
            'data' => ['meta' => ['command' => 'stale'], 'result' => ['items' => [
                ['owner' => 'projects/todoc/HOME.md', 'severity' => 'warning', 'reason' => 'дрейф зависимости'],
            ]]],
        ]);
        exit(0);
    }
    echo json_encode(['ok' => true, 'data' => ['meta' => ['command' => $commandName], 'result' => []]]);
    exit(0);
}
if ($mode === 'inspector') {
    if ($commandName === 'docs read') {
        echo json_encode([
            'ok' => true,
            'data' => ['meta' => ['command' => 'docs read'], 'result' => [
                'id' => 'doc:home', 'title' => 'HOME', 'doc_type' => 'moc',
                'hash' => 'sha256:ih1', 'path' => 'projects/todoc/HOME.md',
                'updated' => '2026-12-07', 'tags' => ['moc'], 'truncated' => false,
            ]],
            'next_actions' => [['command' => 'docs list', 'reason' => 'смежные документы']],
        ]);
        exit(0);
    }
    if ($commandName === 'relations graph') {
        echo json_encode([
            'ok' => true,
            'data' => ['meta' => ['command' => 'relations graph'], 'result' => [
                'nodes' => ['doc:home', 'projects/todoc/exports/rasa.md', 'doc:adr:0002'],
                'edges' => [
                    ['type_id' => 'mention', 'from' => 'projects/todoc/exports/rasa.md', 'to' => 'doc:home', 'via' => 'mention'],
                    ['type_id' => 'depends_on', 'from' => 'doc:home', 'to' => 'doc:adr:0002', 'via' => 'relation'],
                ],
            ]],
        ]);
        exit(0);
    }
    if ($commandName === 'stale') {
        echo json_encode([
            'ok' => true,
            'data' => ['meta' => ['command' => 'stale'], 'result' => ['items' => [
                ['owner' => 'projects/todoc/HOME.md', 'severity' => 'warning', 'reason' => 'зависимость изменилась'],
            ]]],
        ]);
        exit(0);
    }
    echo json_encode(['ok' => true, 'data' => ['meta' => ['command' => $commandName], 'result' => []]]);
    exit(0);
}
if ($mode === 'graph') {
    if ($commandName === 'types list') {
        echo json_encode([
            'ok' => true,
            'data' => ['meta' => ['command' => 'types list'], 'result' => ['items' => [
                ['type_id' => 'mention', 'kind' => 'relation_type'],
                ['type_id' => 'depends_on', 'kind' => 'relation_type', 'ui' => ['color' => '#ff5252', 'icon' => '⛓']],
            ]]],
        ]);
        exit(0);
    }
    $big = getenv('STUB_GRAPH_BIG') === '1';
    $nodes = $big
        ? array_map(static fn (int $i): string => 'doc:big-' . $i, range(1, 350))
        : ['term:data-root', 'projects/core/glossary/data-root.md', 'doc:home', 'rec:one', 'folder:specs'];
    $edges = $big
        ? array_map(static fn (int $i): array => [
            'type_id' => 'mention', 'from' => 'doc:big-' . $i, 'to' => 'doc:big-' . (($i % 350) + 1),
            'via' => 'mention',
        ], range(1, 350))
        : [
            ['type_id' => 'mention', 'from' => 'projects/core/glossary/data-root.md', 'to' => 'term:data-root', 'via' => 'mention'],
            ['type_id' => 'depends_on', 'from' => 'doc:home', 'to' => 'term:data-root', 'via' => 'relation'],
            ['type_id' => 'depends_on', 'from' => 'rec:one', 'to' => 'folder:specs', 'via' => 'relation'],
            ['type_id' => 'или-мусор-без-to'],
        ];
    echo json_encode([
        'ok' => true,
        'data' => ['meta' => ['command' => 'relations graph'], 'result' => ['nodes' => $nodes, 'edges' => $edges]],
    ]);
    exit(0);
}
if ($mode === 'plan') {
    $idx = array_search('--save-plan', $tokens, true);
    $path = is_int($idx) ? ($tokens[$idx + 1] ?? '') : '';
    if ($path !== '') {
        file_put_contents($path, json_encode(['plan' => true]));
    }
    echo json_encode([
        'ok' => true,
        'data' => [
            'meta' => ['command' => $commandName],
            'result' => ['plan_hash' => 'abc123', 'saved_plan' => $path],
        ],
    ]);
    exit(0);
}
if ($mode === 'cas') {
    if (in_array('--save-plan', $tokens, true)) {
        $idx = array_search('--save-plan', $tokens, true);
        $path = $tokens[$idx + 1] ?? '';
        if ($path !== '') {
            // Как настоящий CLI: сохраняем argv без --save-plan и команду повторa.
            $replay = [];
            $skip = false;
            foreach ($tokens as $token) {
                if ($skip) { $skip = false; continue; }
                if ($token === '--save-plan') { $skip = true; continue; }
                $replay[] = $token;
            }
            file_put_contents($path, json_encode(['kind' => 'todoc.saved_plan', 'command' => $commandName, 'argv' => $replay]));
        }
        echo json_encode(['ok' => true, 'data' => ['meta' => ['command' => $commandName],
            'result' => ['plan_hash' => 'abc123', 'saved_plan' => $path]]]);
        exit(0);
    }
    if (in_array('--plan-file', $tokens, true)) {
        $idx = array_search('--plan-file', $tokens, true);
        $path = $tokens[$idx + 1] ?? '';
        $exists = $path !== '' && is_file($path);
        // Как настоящий CLI: конверт несёт meta.command повторённой команды.
        $replayed = 'plan apply';
        if ($exists) {
            $plan = json_decode((string) file_get_contents($path), true);
            if (is_string($plan['command'] ?? null) && $plan['command'] !== '') {
                $replayed = $plan['command'];
            }
        }
        echo json_encode(['ok' => $exists,
            'data' => ['meta' => ['command' => $replayed], 'result' => ['applied' => $exists]]]);
        exit(0);
    }
    if ($commandName === 'docs read') {
        $hash = getenv('STUB_HASH') ?: 'sha256:ih1';
        echo json_encode(['ok' => true, 'data' => ['meta' => ['command' => 'docs read'],
            'result' => ['id' => 'doc:home', 'hash' => $hash]]]);
        exit(0);
    }
    echo json_encode(['ok' => true, 'data' => ['meta' => ['command' => $commandName], 'result' => []]]);
    exit(0);
}
if ($mode === 'planapply') {
    $idx = array_search('--plan-file', $tokens, true);
    $path = is_int($idx) ? ($tokens[$idx + 1] ?? '') : '';
    $exists = $path !== '' && is_file($path);
    echo json_encode([
        'ok' => $exists,
        'data' => ['meta' => ['command' => 'plan apply'], 'result' => ['applied' => $exists]],
        'diagnostics' => [],
    ]);
    exit($exists ? 0 : 5);
}
echo json_encode([
    'ok' => true,
    'data' => ['meta' => ['command' => $commandName], 'result' => []],
]);
