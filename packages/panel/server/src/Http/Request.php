<?php
/** HTTP-запрос: метод, путь, query, JSON-body. План §4 (W1, контракт W2). */

declare(strict_types=1);

namespace Panel\Http;

final class Request
{
    public function __construct(
        public readonly string $method,
        public readonly string $path,
        /** @var array<string, string> */
        public readonly array $query,
        /** @var array<string, mixed>|null */
        public readonly ?array $body,
    ) {
    }

    public static function fromGlobals(): self
    {
        /** @var string $uri */
        $uri = $_SERVER['REQUEST_URI'] ?? '/';
        $path = (string) (parse_url($uri, PHP_URL_PATH) ?: '/');
        parse_str((string) (parse_url($uri, PHP_URL_QUERY) ?? ''), $query);
        $raw = file_get_contents('php://input') ?: '';
        return new self(
            strtoupper((string) ($_SERVER['REQUEST_METHOD'] ?? 'GET')),
            '/' . trim($path, '/'),
            is_array($query) ? $query : [],
            self::parseBody($raw),
        );
    }

    /**
     * JSON-body запроса: объект → массив; пусто/не-JSON → null (честно, без исключения).
     *
     * @return array<string, mixed>|null
     */
    public static function parseBody(string $raw): ?array
    {
        if ($raw === '') {
            return null;
        }
        $decoded = json_decode($raw, true);
        if (!is_array($decoded)) {
            return null;
        }
        // Верхнеуровневый JSON-массив ([1,2]) — не объект запроса.
        if ($decoded !== [] && array_is_list($decoded)) {
            return null;
        }
        return $decoded;
    }

    /** @return mixed */
    public function queryParam(string $name)
    {
        return $this->query[$name] ?? null;
    }
}
