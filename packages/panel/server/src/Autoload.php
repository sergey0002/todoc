<?php
/** Мини-автолоадер Panel\ (PSR-4 по src/). Ноль composer-зависимостей. */

declare(strict_types=1);

spl_autoload_register(static function (string $class): void {
    $prefix = 'Panel\\';
    if (!str_starts_with($class, $prefix)) {
        return;
    }
    $relative = substr($class, strlen($prefix));
    $file = __DIR__ . '/' . str_replace('\\', '/', $relative) . '.php';
    if (is_file($file)) {
        require $file;
    }
});
