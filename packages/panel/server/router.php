<?php
/**
 * Front controller панели todoc: статика + все /api/* через Controller (W2+).
 * Конфигурация — приоритет §4.2: env PANEL_* (от run.py) > config.json.
 */

declare(strict_types=1);

require __DIR__ . '/src/Autoload.php';

use Panel\Api\Cache;
use Panel\Api\CliBridge;
use Panel\Api\Controller;
use Panel\Api\TabManifest;
use Panel\Http\Request;
use Panel\Http\Response;

$request = Request::fromGlobals();

if ($request->path === '/' || $request->path === '/index.html') {
    Response::static(dirname(__DIR__) . '/assets', 'index.html');
    return;
}

if (str_starts_with($request->path, '/assets/')) {
    Response::static(dirname(__DIR__) . '/assets', substr($request->path, strlen('/assets/')));
    return;
}

if (str_starts_with($request->path, '/api/')) {
    $configFile = dirname(__DIR__) . '/config.json';
    /** @var array<string, mixed> $config */
    $config = is_file($configFile) ? (json_decode((string) file_get_contents($configFile), true) ?: []) : [];

    $root = getenv('PANEL_ROOT') ?: (string) ($config['root'] ?? '');
    $project = getenv('PANEL_PROJECT') ?: (string) ($config['project'] ?? '');
    $readonly = getenv('PANEL_READONLY') === '1' || (bool) ($config['readonly'] ?? false);
    $timeoutS = (int) ($config['cli_timeout_s'] ?? 60);
    // D13: фокус окна переключается из топбара без перезагрузки — фронтенд шлёт
    // заголовок X-Panel-Project ('*' = все проекты, только чтение).
    $focusHeader = $_SERVER['HTTP_X_PANEL_PROJECT'] ?? null;
    $allProjects = false;
    if (is_string($focusHeader) && $focusHeader !== '') {
        if ($focusHeader === '*') {
            $project = '';
            $allProjects = true;
            $readonly = true;
        } else {
            $project = $focusHeader;
        }
    }

    // todoc_cli — строка или массив токенов; относительный путь — от packages/panel/.
    $cliRaw = $config['todoc_cli'] ?? 'tools/todoc';
    if (is_array($cliRaw)) {
        /** @var list<string> $cliCommand */
        $cliCommand = array_map('strval', $cliRaw);
    } else {
        $cliValue = (string) $cliRaw;
        $cliCommand = [str_starts_with($cliValue, '/')
            ? $cliValue
            : dirname(__DIR__) . '/' . $cliValue];
    }

    // Журнал вызовов и кэш — в .cache панели (вне датасета, вне git).
    $cacheDir = dirname(__DIR__) . '/.cache';
    $bridge = new CliBridge(
        $cliCommand,
        $root,
        $project,
        $readonly,
        $timeoutS,
        new Cache($root, $cacheDir),
        $allProjects,
    );
    $controller = new Controller(
        $bridge,
        new TabManifest(dirname(__DIR__) . '/tabs'),
        dirname(__DIR__) . '/descriptors/commands',
    );
    $controller->dispatch($request);
    return;
}

Response::error('panel.not_found', 'Маршрут не найден: ' . $request->path, 404);
