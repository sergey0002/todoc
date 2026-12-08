<?php
/** HTTP-ответ: JSON-конверт и статика assets/ с mime. План §4 (W1). */

declare(strict_types=1);

namespace Panel\Http;

final class Response
{
    /** @param array<string, mixed> $envelope */
    public static function json(array $envelope, int $status = 200): void
    {
        http_response_code($status);
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode($envelope, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    }

    /** @param array<int, array<string, mixed>> $diagnostics */
    public static function error(string $code, string $message, int $status = 400): void
    {
        self::json([
            'schema_version' => 2,
            'ok' => false,
            'data' => null,
            'diagnostics' => [['code' => $code, 'severity' => 'error', 'message' => $message]],
            'next_actions' => [],
            'guidance' => ['profile' => 'ru', 'mode' => 'on_error', 'items' => []],
            'panel' => null,
        ], $status);
    }

    public static function static(string $rootDir, string $relative): void
    {
        $path = realpath($rootDir . '/' . ltrim($relative, '/'));
        $root = realpath($rootDir);
        if ($path === false || $root === false || !str_starts_with($path, $root . DIRECTORY_SEPARATOR)
            || !is_file($path)) {
            self::error('panel.static_not_found', 'Файл не найден: ' . $relative, 404);
            return;
        }
        $extension = strtolower(pathinfo($path, PATHINFO_EXTENSION));
        $mimeMap = [
            'html' => 'text/html; charset=utf-8',
            'css' => 'text/css; charset=utf-8',
            'js' => 'text/javascript; charset=utf-8',
            'json' => 'application/json',
            'svg' => 'image/svg+xml',
            'png' => 'image/png',
            'ico' => 'image/x-icon',
        ];
        $mime = $mimeMap[$extension] ?? 'application/octet-stream';
        header('Content-Type: ' . $mime);
        header('Content-Length: ' . (string) (filesize($path) ?: 0));
        // ES-модули и CSS кэшируются браузером агрессивно; панель разворачивается
        // из git — no-cache гарантирует свежую оболочку после pull (аудит 2026-12-08).
        header('Cache-Control: no-cache, must-revalidate');
        readfile($path);
    }
}
