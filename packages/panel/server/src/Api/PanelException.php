<?php
/** Ошибка панели поверх конверта CLI: код, сообщение, HTTP-статус, подсказка. */

declare(strict_types=1);

namespace Panel\Api;

final class PanelException extends \RuntimeException
{
    public function __construct(
        public readonly string $errorCode,
        string $message,
        public readonly int $status = 500,
        public readonly string $hint = '',
    ) {
        parent::__construct($message);
    }

    public static function readonly(): self
    {
        return new self(
            'panel.readonly',
            'Панель запущена в режиме только чтения: мутации запрещены',
            403,
            'Запустите без --readonly или снимите readonly в config.json',
        );
    }

    /** @return array{code: string, severity: string, message: string, hint: string} */
    public function toDiagnostic(): array
    {
        return [
            'code' => $this->errorCode,
            'severity' => 'error',
            'message' => $this->getMessage(),
            'hint' => $this->hint,
        ];
    }
}
