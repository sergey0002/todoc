<?php
/** Front controller панели todoc (скелет W1; маршруты W2+ по плану §5). */

declare(strict_types=1);

require __DIR__ . '/src/Autoload.php';

use Panel\Http\Request;
use Panel\Http\Response;

$request = Request::fromGlobals();

if ($request->path === '/api/meta') {
    $phpVersion = PHP_VERSION;
    $root = getenv('PANEL_ROOT') ?: '';
    Response::json([
        'schema_version' => 2,
        'ok' => true,
        'data' => [
            'meta' => ['command' => 'panel.meta'],
            'result' => [
                'php' => $phpVersion,
                'root' => $root,
                'project' => getenv('PANEL_PROJECT') ?: null,
                'readonly' => getenv('PANEL_READONLY') === '1',
                'todoc_version' => null,
                'corpus_digest' => null,
                'stage' => 'W1-skeleton',
            ],
        ],
        'diagnostics' => [],
        'next_actions' => [],
        'guidance' => ['profile' => 'ru', 'mode' => 'compact', 'items' => []],
        'panel' => ['version' => '0.1.0-w1'],
    ]);
    return;
}

if ($request->path === '/' || $request->path === '/index.html') {
    Response::static(dirname(__DIR__) . '/assets', 'index.html');
    return;
}

if (str_starts_with($request->path, '/assets/')) {
    Response::static(dirname(__DIR__) . '/assets', substr($request->path, strlen('/assets/')));
    return;
}

Response::error('panel.not_found', 'Маршрут не найден: ' . $request->path, 404);
