<?php
/** Кэш ответов чтения: ключ (root, corpus_digest, argv); digest по mtime CURRENT.json. */

declare(strict_types=1);

namespace Panel\Api;

final class Cache
{
    public function __construct(
        private readonly string $root,
        private readonly string $dir,
    ) {
        if (!is_dir($dir)) {
            @mkdir($dir, 0777, true);
        }
    }

    /** Каталог кэша (для журнала вызовов моста — .cache панели, вне датасета). */
    public function dir(): string
    {
        return $this->dir;
    }

    /**
     * corpus_digest через $fetchStatus() (CLI `index status`); сам вызов кэшируется
     * по mtime `CURRENT.json` — пока файл не менялся, CLI не вызывается повторно.
     */
    public function digest(callable $fetchStatus): ?string
    {
        $current = $this->root . '/.todoc/index/CURRENT.json';
        $mtime = @filemtime($current);
        if ($mtime === false) {
            return null;
        }
        // Одиночный fetch index status при параллельных запросах после смены
        // датасета: flock + повторная проверка memo под замком.
        $lock = @fopen($this->dir . '/digest.lock', 'c');
        if (is_resource($lock)) {
            @flock($lock, LOCK_EX);
        }
        try {
            $raw = @file_get_contents($this->dir . '/digest.json');
            $memo = $raw === false ? null : json_decode($raw, true);
            if (is_array($memo)
                && ($memo['mtime'] ?? null) === $mtime
                && is_string($memo['digest'] ?? null)) {
                return $memo['digest'];
            }
            $digest = $fetchStatus();
            if (is_string($digest) && $digest !== '') {
                @file_put_contents($this->dir . '/digest.json', json_encode([
                    'mtime' => $mtime,
                    'digest' => $digest,
                ]));
            }
            return $digest;
        } finally {
            if (is_resource($lock)) {
                @flock($lock, LOCK_UN);
                fclose($lock);
            }
        }
    }

    private function path(string $key): string
    {
        return $this->dir . '/' . sha1($key) . '.json';
    }

    /** @return array<string, mixed>|null */
    public function get(string $key): ?array
    {
        $raw = @file_get_contents($this->path($key));
        if ($raw === false) {
            return null;
        }
        $data = json_decode($raw, true);
        return is_array($data) ? $data : null;
    }

    /** @param array<string, mixed> $envelope */
    public function set(string $key, array $envelope): void
    {
        @file_put_contents($this->path($key), json_encode(
            $envelope,
            JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES,
        ));
    }

    public function clear(): void
    {
        /** @var list<string>|false $files */
        $files = glob($this->dir . '/*.json') ?: [];
        foreach ($files as $file) {
            // digest.json — маркер mtime CURRENT.json, он не данных-кэш:
            // валидируется сам по mtime и переживает мутации
            if (basename($file) !== 'digest.json') {
                @unlink($file);
            }
        }
    }
}
