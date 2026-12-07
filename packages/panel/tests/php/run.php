<?php
/**
 * Мини-раннер php-тестов панели (без composer) + Reflection-гейт:
 * каждый класс и каждый метод server/src обязан быть покрыт тестом
 * (тест регистрирует покрытие через $t->covers(...), §4.3 плана).
 */

declare(strict_types=1);

error_reporting(E_ALL);

$base = dirname(__DIR__, 2); // tests/php → packages/panel
require $base . '/server/src/Autoload.php';

$srcDir = $base . '/server/src';
/** @var list<string> $srcFiles */
$srcFiles = [];
$iterator = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($srcDir));
foreach ($iterator as $file) {
    if ($file->isFile() && str_ends_with($file->getFilename(), '.php')) {
        $srcFiles[] = $file->getPathname();
    }
}
sort($srcFiles);
foreach ($srcFiles as $file) {
    require $file;
}

$passCount = 0;
$failCount = 0;
/** @var list<string> $failures */
$failures = [];
/** @var list<string> $covered */
$covered = [];

final class T
{
    public function covers(string ...$refs): void
    {
        global $covered;
        foreach ($refs as $ref) {
            $covered[] = $ref;
        }
    }

    public function ok(bool $condition, string $name): void
    {
        global $passCount, $failCount, $failures;
        if ($condition) {
            $passCount += 1;
            return;
        }
        $failCount += 1;
        $failures[] = $name;
        echo "  FAIL: $name\n";
    }

    public function throws(callable $fn, string $expectedCode, string $name): void
    {
        try {
            $fn();
            $this->ok(false, $name . ' (исключение не выброшено)');
        } catch (\Panel\Api\PanelException $e) {
            $this->ok(
                $e->errorCode === $expectedCode,
                $name . " [ожидался $expectedCode, получен {$e->errorCode}]",
            );
        } catch (\Throwable $e) {
            $this->ok(false, $name . ' (не PanelException: ' . get_class($e) . ')');
        }
    }
}

/** @var array<string, \Closure> $tests */
$tests = [];
function test(string $name, \Closure $fn): void
{
    global $tests;
    $tests[$name] = $fn;
}

/** @var list<string>|false $caseFiles */
$caseFiles = glob(__DIR__ . '/cases/*.php') ?: [];
sort($caseFiles);
foreach ($caseFiles as $caseFile) {
    require $caseFile;
}

foreach ($tests as $name => $fn) {
    echo "• $name\n";
    $fn(new T());
}

// Reflection-гейт: 100% классов и методов src покрыты тестами
$required = [];
$classes = array_values(array_filter(
    get_declared_classes(),
    static fn (string $cls): bool => str_starts_with($cls, 'Panel\\'),
));
sort($classes);
foreach ($classes as $class) {
    $required[] = $class;
    foreach ((new ReflectionClass($class))->getMethods() as $method) {
        if ($method->getDeclaringClass()->getName() !== $class) {
            continue;
        }
        $required[] = $class . '::' . $method->getName();
    }
}
$missing = array_values(array_diff($required, $covered));

echo "\nПроверок: $passCount ok, $failCount fail\n";
echo 'Reflection-гейт: требуются ' . count($required)
    . ', покрыто ' . (count($required) - count($missing)) . "\n";
if ($missing !== []) {
    echo "НЕ покрыто:\n  - " . implode("\n  - ", $missing) . "\n";
}
exit(($failCount === 0 && $missing === []) ? 0 : 1);
