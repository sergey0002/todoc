<?php
/** Стаб CLI todoc для php-тестов моста: поведение через переменную STUB_MODE. */

declare(strict_types=1);

$mode = getenv('STUB_MODE') ?: 'ok';
/** @var list<string> $argv */
$argvRaw = $argv ?? [];
$tokens = array_slice($argvRaw, 1);
$command = [];
foreach ($tokens as $token) {
    if ($token !== '' && $token[0] === '-') {
        break;
    }
    $command[] = $token;
}
$commandName = $command === [] ? 'todoc' : implode(' ', $command);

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
                'result' => ['corpus_digest' => getenv('STUB_DIGEST') ?: 'd1'],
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
