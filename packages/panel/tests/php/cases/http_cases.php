<?php
/** Тесты Http\Request / Http\Response (W1-скелет, покрываются с W2-гейта). */

declare(strict_types=1);

use Panel\Http\Request;
use Panel\Http\Response;

test('Request::parseBody — json, пусто, не-json', function (T $t): void {
    $t->covers(
        'Panel\Http\Request',
        'Panel\Http\Request::__construct',
        'Panel\Http\Request::fromGlobals',
        'Panel\Http\Request::parseBody',
        'Panel\Http\Request::queryParam',
    );
    $t->ok(Request::parseBody('') === null, 'пустое тело → null');
    $t->ok(Request::parseBody('не json') === null, 'не JSON → null');
    $t->ok(Request::parseBody('[1,2]') === null, 'JSON-массив верхнего уровня → null');
    $body = Request::parseBody('{"tab":"overview","params":{"id":"doc:home"}}');
    $t->ok($body !== null && $body['tab'] === 'overview', 'JSON-объект → массив');
});

test('Request::fromGlobals — метод, путь, query; queryParam', function (T $t): void {
    $_SERVER['REQUEST_METHOD'] = 'post';
    $_SERVER['REQUEST_URI'] = '/api/manifest?slot=left&order=2';
    $request = Request::fromGlobals();
    $t->ok($request->method === 'POST', 'метод в верхнем регистре');
    $t->ok($request->path === '/api/manifest', 'путь без слэшей по краям');
    $t->ok($request->queryParam('slot') === 'left', 'queryParam читает');
    $t->ok($request->queryParam('missing') === null, 'queryParam промах → null');
    $t->ok($request->body === null, 'в CLI php://input пуст → body null');

    $_SERVER['REQUEST_URI'] = '/';
    $root = Request::fromGlobals();
    $t->ok($root->path === '/', 'корень → /');
});

test('Response::json и error — конверты в stdout', function (T $t): void {
    $t->covers(
        'Panel\Http\Response',
        'Panel\Http\Response::__construct',
        'Panel\Http\Response::json',
        'Panel\Http\Response::error',
        'Panel\Http\Response::static',
    );
    ob_start();
    Response::json(['ok' => true, 'data' => ['x' => 'кириллица']]);
    $raw = (string) ob_get_clean();
    $decoded = json_decode($raw, true);
    $t->ok(is_array($decoded) && ($decoded['ok'] ?? null) === true, 'json — валидный JSON в stdout');
    $t->ok(str_contains($raw, 'кириллица'), 'json — UTF-8 без экранирования');

    ob_start();
    Response::error('panel.not_found', 'нет маршрута', 404);
    $raw = (string) ob_get_clean();
    $decoded = json_decode($raw, true);
    $t->ok(($decoded['ok'] ?? null) === false, 'error — ok=false');
    $t->ok(($decoded['diagnostics'][0]['code'] ?? '') === 'panel.not_found', 'error — код диагностики');
    $t->ok(($decoded['diagnostics'][0]['message'] ?? '') === 'нет маршрута', 'error — сообщение');
    $t->ok(array_key_exists('guidance', $decoded) && array_key_exists('panel', $decoded), 'error — форма конверта');
});

test('Response::static — mime, containment, честный 404', function (T $t): void {
    $root = tmpDir('panel-static');
    file_put_contents($root . '/app.css', 'body{color:red}');
    mkdir($root . '/sub');
    file_put_contents($root . '/sub/data.json', '{"a":1}');
    file_put_contents($root . '/secret.txt', 'топ-секрет');

    ob_start();
    Response::static($root, 'app.css');
    $raw = (string) ob_get_clean();
    $t->ok($raw === 'body{color:red}', 'css отдаётся по содержимому');

    ob_start();
    Response::static($root, 'sub/data.json');
    $raw = (string) ob_get_clean();
    $t->ok($raw === '{"a":1}', 'json из подкаталога отдаётся');

    ob_start();
    Response::static($root, '../server/router.php');
    $raw = (string) ob_get_clean();
    $decoded = json_decode($raw, true);
    $t->ok(($decoded['ok'] ?? null) === false, 'выход за корень → конверт ошибки');
    $t->ok(($decoded['diagnostics'][0]['code'] ?? '') === 'panel.static_not_found', 'containment код');

    ob_start();
    Response::static($root, 'missing.js');
    $raw = (string) ob_get_clean();
    $decoded = json_decode($raw, true);
    $t->ok(($decoded['diagnostics'][0]['code'] ?? '') === 'panel.static_not_found', 'нет файла → 404-конверт');

    ob_start();
    Response::static($root, 'secret.txt');
    $raw = (string) ob_get_clean();
    $t->ok($raw === 'топ-секрет', 'неизвестное расширение отдаётся как octet-stream');
});
