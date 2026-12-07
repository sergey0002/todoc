<?php
/** Тесты PanelException (W2). */

declare(strict_types=1);

use Panel\Api\PanelException;

test('PanelException: поля, toDiagnostic, factory readonly', function (T $t): void {
    $t->covers(
        'Panel\Api\PanelException',
        'Panel\Api\PanelException::__construct',
        'Panel\Api\PanelException::toDiagnostic',
        'Panel\Api\PanelException::readonly',
    );
    $e = new PanelException('x.y', 'сообщение', 418, 'подсказка');
    $t->ok($e->errorCode === 'x.y', 'errorCode');
    $t->ok($e->getMessage() === 'сообщение', 'message');
    $t->ok($e->status === 418, 'status');
    $t->ok($e->hint === 'подсказка', 'hint');
    $t->ok($e instanceof \RuntimeException, 'наследник RuntimeException');
    $diagnostic = $e->toDiagnostic();
    $t->ok($diagnostic === [
        'code' => 'x.y',
        'severity' => 'error',
        'message' => 'сообщение',
        'hint' => 'подсказка',
    ], 'toDiagnostic — форма');
    $readonly = PanelException::readonly();
    $t->ok($readonly->errorCode === 'panel.readonly', 'readonly: код');
    $t->ok($readonly->status === 403, 'readonly: статус 403');
    $t->ok($readonly->hint !== '', 'readonly: подсказка');
    $t->ok(PanelException::readonly()->status === 403, 'readonly: детерминирован');
});
