<?php
/**
 * Мост к CLI todoc: argv → конверт; таймаут; окно проектов; readonly-фильтр;
 * guard meta.command (анти-BUG-086); two-phase мутации preview→apply с токеном.
 */

declare(strict_types=1);

namespace Panel\Api;

final class CliBridge
{
    /** @var array<string, array{argv: list<string>, planFile: string}> */
    private array $pendingMutations = [];

    /** Статус кэша последнего run(): off | bypassed | miss | hit (план cli-freshness). */
    private string $lastCacheStatus = 'off';

    /**
     * @param list<string> $cliCommand путь к CLI (tools/todoc или python -m todoc)
     * @param string $root корень датасета
     * @param string $project фокус-проект окна (D13); флаг ставится только командам,
     *        у которых он есть — реестр маршрутов на стороне контроллера (W3)
     * @param bool $readonly мост блокирует мутации (panel.readonly)
     * @param int $timeoutS таймаут одного вызова CLI
     * @param Cache|null $cache кэш ответов чтения по (root, digest, argv)
     */
    public function __construct(
        private readonly array $cliCommand,
        private readonly string $root,
        private readonly string $project = '',
        private readonly bool $readonly = false,
        private readonly int $timeoutS = 60,
        private readonly ?Cache $cache = null,
        private readonly bool $allProjects = false,
    ) {
    }

    /**
     * Выполняет команду CLI и возвращает конверт (+ `panel`-блок моста).
     *
     * @param list<string> $argv токены команды (например, ['docs', 'read', '--id', 'doc:home'])
     * @param array{window?: bool, cache?: bool} $opts window — добавить флаги окна;
     *        cache — использовать кэш чтений (мутации никогда не кэшируются)
     * @return array<string, mixed>
     */
    public function run(array $argv, array $opts = []): array
    {
        $window = (bool) ($opts['window'] ?? false);
        $useCache = (bool) ($opts['cache'] ?? true);
        $isMutation = $this->isMutationArgv($argv);
        if ($isMutation && $this->readonly) {
            throw PanelException::readonly();
        }
        // Статус кэша этого вызова: off (кэш не настроен) / bypassed (fresh или
        // мутация) / miss / hit — попадает в panel.cache конверта.
        if ($this->cache === null) {
            $this->lastCacheStatus = 'off';
        } elseif (!$useCache || $isMutation) {
            $this->lastCacheStatus = 'bypassed';
        } else {
            $this->lastCacheStatus = 'miss';
        }
        $full = $this->buildArgv($argv, $window);
        $key = ($useCache && !$isMutation) ? $this->cacheKey($full) : null;
        $lock = null;
        if ($key !== null) {
            $hit = $this->cache?->get($key);
            if ($hit !== null) {
                $this->lastCacheStatus = 'hit';
                // Не array-union: в кэше лежит cache=miss с прошлого вызова,
                // union сохранил бы его и hit маскировался под miss.
                $hit['panel'] = is_array($hit['panel'] ?? null) ? $hit['panel'] : [];
                $hit['panel']['cache'] = 'hit';
                return $hit;
            }
            // Single-flight: параллельные запросы панели часто просят один и
            // тот же CLI-вызов (обзор + инспектор, несколько секций аккордеона).
            // Второй ждёт на flock, затем читает кэш первого вместо запуска
            // второго тяжёлого процесса.
            if ($this->cache !== null) {
                $handle = @fopen($this->cache->dir() . '/lock-' . sha1($key) . '.lock', 'c');
                if (is_resource($handle)) {
                    if (@flock($handle, LOCK_EX)) {
                        $lock = $handle;
                        $hit = $this->cache->get($key);
                        if ($hit !== null) {
                            @flock($lock, LOCK_UN);
                            fclose($lock);
                            $this->lastCacheStatus = 'hit';
                            $hit['panel'] = is_array($hit['panel'] ?? null) ? $hit['panel'] : [];
                            $hit['panel']['cache'] = 'hit';
                            return $hit;
                        }
                    } else {
                        fclose($handle);
                    }
                }
            }
        }
        try {
            $envelope = $this->exec($full);
            $envelope['panel'] = ($envelope['panel'] ?? []) + ['window' => $window, 'cache' => $this->lastCacheStatus];
            if ($isMutation && $this->cache !== null) {
                $this->cache->clear();
            } elseif ($key !== null && ($envelope['ok'] ?? false)) {
                $this->cache?->set($key, $envelope);
            }
            return $envelope;
        } finally {
            if (is_resource($lock)) {
                @flock($lock, LOCK_UN);
                fclose($lock);
            }
        }
    }

    /** Статус кэша последнего run(): off | bypassed | miss | hit. */
    public function cacheStatus(): string
    {
        return $this->lastCacheStatus;
    }

    /**
     * Фаза 1 мутации (D14): выполняет команду с `--save-plan` во временный файл
     * вне датасета и возвращает конверт preview с одноразовым `panel.token`.
     *
     * @param list<string> $argv команда без --apply/--preview
     * @return array<string, mixed>
     */
    public function mutatePreview(array $argv, ?string $expectedHash = null): array
    {
        if ($this->readonly) {
            throw PanelException::readonly();
        }
        $isRevert = ($argv[0] ?? '') === 'revert';
        if ($isRevert) {
            // revert не принимает --save-plan: его preview — сам вызов без --apply
            // (конверт с current_hash/new_hash); apply — тот же argv + --apply
            // --if-hash <current_hash из preview> (нативный двухфазный CAS CLI).
            $previewArgv = $argv;
            if ($expectedHash !== null) {
                $previewArgv[] = '--if-hash';
                $previewArgv[] = $expectedHash;
            }
            $envelope = $this->run($previewArgv, ['window' => true, 'cache' => false]);
            if (!($envelope['ok'] ?? false)) {
                return $envelope;
            }
            $previewResult = $envelope['data']['result'] ?? [];
            $currentHash = is_array($previewResult) && is_string($previewResult['current_hash'] ?? null)
                ? $previewResult['current_hash'] : $expectedHash;
            $token = 'mut-' . bin2hex(random_bytes(8));
            $pending = ['argv' => $argv, 'planFile' => '', 'expectedHash' => $currentHash, 'patchFile' => null, 'revert' => true];
            $this->storePending($token, $pending);
            $envelope['panel'] = ($envelope['panel'] ?? []) + ['token' => $token];
            return $envelope;
        }
        // CAS (D14): CLI не принимает --if-hash вместе с --save-plan, поэтому
        // хэш проверяется на стороне панели — на preview и на apply (аудит 2026-12-08).
        if ($expectedHash !== null && !$this->assertFreshHash($argv, $expectedHash)) {
            throw new PanelException(
                'panel.hash_mismatch',
                'Хэш сущности изменился — перечитайте документ и повторите правку',
                409,
                'Обзор/редактор покажут актуальный текст; создайте preview заново',
            );
        }
        $planFile = (string) tempnam(sys_get_temp_dir(), 'panel-plan-');
        $envelope = $this->run(
            [...$argv, '--save-plan', $planFile],
            ['window' => true, 'cache' => false],
        );
        if (!($envelope['ok'] ?? false)) {
            @unlink($planFile);
            return $envelope;
        }
        $token = 'mut-' . bin2hex(random_bytes(8));
        $patchIndex = array_search('--patch-file', $argv, true);
        $patchFile = is_int($patchIndex) ? ($argv[$patchIndex + 1] ?? null) : null;
        $pending = ['argv' => $argv, 'planFile' => $planFile, 'expectedHash' => $expectedHash, 'patchFile' => $patchFile];
        // PHP-запросы не разделяют память (router.php создаёт новый CliBridge
        // на каждый запрос, к тому же php -S с воркерами): токен preview обязан
        // пережить запрос до Apply — храним его файлом в .cache/mutations/.
        $this->storePending($token, $pending);
        $envelope['panel'] = ($envelope['panel'] ?? []) + ['token' => $token];
        return $envelope;
    }

    /**
     * Сохраняет pending-мутацию: файлом в .cache/mutations (переживает запросы
     * PHP) или в памяти, если Cache не передан (юнит-тесты без кэша).
     *
     * @param array<string, mixed> $pending
     */
    private function storePending(string $token, array $pending): void
    {
        $dir = $this->cache?->dir();
        if ($dir !== null) {
            $mutationsDir = $dir . '/mutations';
            if (!is_dir($mutationsDir)) {
                @mkdir($mutationsDir, 0777, true);
            }
            @file_put_contents($mutationsDir . '/' . $token . '.json', json_encode($pending, JSON_UNESCAPED_UNICODE));
        } else {
            $this->pendingMutations[$token] = $pending;
        }
    }

    /**
     * Фаза 2 мутации (D14, design-q-review-first-cost): `plan apply --plan-file` применяет ровно
     * сохранённый preview (CAS бесплатно). Токен одноразовый; кэш сбрасывается.
     */
    public function mutateApply(string $token): array
    {
        if ($this->readonly) {
            throw PanelException::readonly();
        }
        $pending = null;
        $dir = $this->cache?->dir();
        if ($dir !== null) {
            if (preg_match('/^[A-Za-z0-9_-]+$/', $token) === 1) {
                $tokenFile = $dir . '/mutations/' . $token . '.json';
                $raw = @file_get_contents($tokenFile);
                if (is_string($raw)) {
                    @unlink($tokenFile); // одноразовый: второй Apply не найдёт
                    $decoded = json_decode($raw, true);
                    if (is_array($decoded)) {
                        $pending = $decoded;
                    }
                }
            }
        } else {
            $pending = $this->pendingMutations[$token] ?? null;
            unset($this->pendingMutations[$token]);
        }
        if ($pending === null) {
            throw new PanelException(
                'panel.token_unknown',
                'Токен preview не найден или уже использован',
                409,
                'Создайте preview заново — данные могли измениться',
            );
        }
        $expectedHash = $pending['expectedHash'] ?? null;
        if (($pending['revert'] ?? false) === true) {
            $applyArgv = [...$pending['argv'], '--apply'];
            if (is_string($expectedHash) && $expectedHash !== '') {
                $applyArgv[] = '--if-hash';
                $applyArgv[] = $expectedHash;
            }
            $envelope = $this->run($applyArgv, ['window' => true, 'cache' => false]);
            if (($envelope['ok'] ?? false) && $this->cache !== null) {
                $this->cache->clear();
            }
            return $envelope;
        }
        if ($expectedHash !== null && !$this->assertFreshHash($pending['argv'], $expectedHash)) {
            @unlink($pending['planFile']);
            throw new PanelException(
                'panel.hash_mismatch',
                'Хэш сущности изменился между preview и apply — правка не применена',
                409,
                'Перечитайте документ, повторите правку и preview',
            );
        }
        $envelope = $this->run(
            ['plan', 'apply', '--plan-file', $pending['planFile']],
            ['window' => false, 'cache' => false],
        );
        if (($envelope['ok'] ?? false) && $this->cache !== null) {
            $this->cache->clear();
        }
        if (is_string($pending['patchFile'] ?? null) && is_file($pending['patchFile'])) {
            @unlink($pending['patchFile']);
        }
        @unlink($pending['planFile']);
        return $envelope;
    }

    /** CAS-проверка: текущий хэш сущности по --id из argv (null → нет данных,
     *  проверка не блокирует — честная деградация). */
    private function assertFreshHash(array $argv, string $expectedHash): bool
    {
        $current = $this->currentEntityHash($argv);
        return $current === null || hash_equals($expectedHash, $current);
    }

    private function currentEntityHash(array $argv): ?string
    {
        $idIndex = array_search('--id', $argv, true);
        $id = is_int($idIndex) ? ($argv[$idIndex + 1] ?? null) : null;
        if (!is_string($id) || $id === '') {
            return null;
        }
        $readArgv = ($argv[0] ?? '') === 'records'
            ? ['records', 'read', '--id', $id]
            : ['docs', 'read', '--id', $id, '--fields', 'hash'];
        try {
            $envelope = $this->run($readArgv, ['window' => true, 'cache' => false]);
        } catch (PanelException) {
            return null;
        }
        $hash = $envelope['data']['result']['hash'] ?? null;
        return is_string($hash) && $hash !== '' ? $hash : null;
    }

    public function root(): string
    {
        return $this->root;
    }

    public function project(): string
    {
        return $this->project;
    }

    public function readonly(): bool
    {
        return $this->readonly;
    }

    public function allProjects(): bool
    {
        return $this->allProjects;
    }

    /**
     * Запись вызова в кольцевой журнал: JSONL, при превышении 250 строк файл
     * ужимается до последних 200 (честное «кольцо» на файлах).
     *
     * @param list<string> $full
     */
    private function recordCall(array $full, bool $ok, float $durationMs, ?PanelException $exception, ?array $envelope = null): void
    {
        $dir = $this->cache?->dir();
        if ($dir === null) {
            return;
        }
        // В журнал — argv команды без пути к бинарнику CLI (для UI «Вывод»);
        // полный argv с --root/--output остаётся в meta.argv конверта.
        $commandArgv = array_values(array_slice($full, count($this->cliCommand)));
        $entry = [
            'at' => gmdate('Y-m-d\TH:i:s\Z'),
            'argv' => $commandArgv,
            'ok' => $ok,
            'duration_ms' => (int) round($durationMs),
        ];
        if ($exception !== null) {
            $entry['error'] = [
                'code' => $exception->errorCode,
                'message' => $exception->getMessage(),
                'status' => $exception->status,
            ];
        }
        $diagnostics = $envelope['diagnostics'] ?? [];
        if (is_array($diagnostics) && $diagnostics !== []) {
            $entry['diagnostic_codes'] = array_values(array_filter(
                array_map(static fn ($d) => is_array($d) ? (string) ($d['code'] ?? '') : '', $diagnostics),
                static fn (string $code): bool => $code !== '',
            ));
        }
        if ($envelope !== null) {
            $encoded = json_encode($envelope, JSON_UNESCAPED_UNICODE);
            $entry['envelope'] = is_string($encoded) && strlen($encoded) <= 6000 ? $envelope : null;
        }
        $file = $dir . '/calls.jsonl';
        @file_put_contents($file, json_encode($entry, JSON_UNESCAPED_UNICODE) . "\n", FILE_APPEND | LOCK_EX);
        $lines = @file($file, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
        if (is_array($lines) && count($lines) > 250) {
            @file_put_contents($file, implode("\n", array_slice($lines, -200)) . "\n", LOCK_EX);
        }
    }

    /** Последние вызовы моста, новые сверху (для «Вывода», T8). */
    public function callJournal(int $limit = 200): array
    {
        $dir = $this->cache?->dir();
        if ($dir === null) {
            return [];
        }
        $lines = @file($dir . '/calls.jsonl', FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
        if (!is_array($lines)) {
            return [];
        }
        /** @var list<array<string, mixed>> $items */
        $items = [];
        foreach (array_slice(array_reverse($lines), 0, $limit) as $line) {
            $entry = json_decode($line, true);
            if (is_array($entry)) {
                $items[] = $entry;
            }
        }
        return $items;
    }

    /** @param list<string> $argv */
    private function isMutationArgv(array $argv): bool
    {
        return in_array('--apply', $argv, true)
            || in_array('--preview', $argv, true);
    }

    /** @param list<string> $argv @return list<string> */
    private function buildArgv(array $argv, bool $window): array
    {
        $full = [...$this->cliCommand, ...$argv, '--root', $this->root, '--output', 'json'];
        if ($window && $this->allProjects) {
            $full[] = '--all-projects';
        } elseif ($window && $this->project !== '') {
            $full[] = '--project';
            $full[] = $this->project;
        }
        return $full;
    }

    /** Ключ кэша: sha1(root|corpus_digest|argv); без digest кэш не используется. */
    private function cacheKey(array $full): ?string
    {
        if ($this->cache === null) {
            return null;
        }
        $digest = $this->cache->digest(function (): ?string {
            $status = $this->exec($this->buildArgv(['index', 'status'], false));
            // Настоящий CLI: corpus_digest в result.datasets[*] (current:true).
            $datasets = $status['data']['result']['datasets'] ?? null;
            if (!is_array($datasets)) {
                return null;
            }
            foreach ($datasets as $dataset) {
                if (is_array($dataset) && ($dataset['current'] ?? false) === true
                    && is_string($dataset['corpus_digest'] ?? null)) {
                    return $dataset['corpus_digest'];
                }
            }
            return is_array($datasets[0] ?? null) && is_string($datasets[0]['corpus_digest'] ?? null)
                ? $datasets[0]['corpus_digest'] : null;
        });
        if (!is_string($digest) || $digest === '') {
            return null;
        }
        return sha1($this->root . '|' . $digest . '|' . json_encode($full));
    }

    /**
     * proc_open без shell (argv-массив, escapeshellarg не нужен); таймаут через
     * stream_set_timeout; не-JSON ответ → cli.unparseable с фрагментом вывода.
     *
     * @param list<string> $full
     * @return array<string, mixed>
     */
    /**
     * exec с кольцевым журналом вызовов (T8, 200 записей): каждая попытка
     * exec (успех и PanelException) попадает в .cache/panel/calls.jsonl
     * (только если есть Cache — честная деградация без журнала).
     */
    private function exec(array $full): array
    {
        $startedAt = hrtime(true);
        try {
            $envelope = $this->doExec($full);
        } catch (PanelException $exception) {
            $this->recordCall($full, false, (hrtime(true) - $startedAt) / 1e6, $exception);
            throw $exception;
        }
        $this->recordCall($full, (bool) ($envelope['ok'] ?? false), (hrtime(true) - $startedAt) / 1e6, null, $envelope);
        return $envelope;
    }

    private function doExec(array $full): array
    {
        $process = proc_open(
            $full,
            [1 => ['pipe', 'w'], 2 => ['pipe', 'w']],
            $pipes,
            $this->cwd(),
            $this->childEnv(),
        );
        if (!is_resource($process)) {
            throw new PanelException('cli.spawn', 'Не удалось запустить процесс CLI', 500);
        }
        // Таймаут: неблокирующий цикл чтения stdout/stderr с дедлайном.
        // stream_set_timeout не прерывает stream_get_contents на pipe — без
        // цикла повисший CLI блокировал PHP-воркер до собственного выхода.
        stream_set_blocking($pipes[1], false);
        stream_set_blocking($pipes[2], false);
        $stdout = '';
        $stderr = '';
        $deadline = microtime(true) + max(1, $this->timeoutS);
        $exit = null;
        $timedOut = false;
        while (true) {
            $read = [$pipes[1], $pipes[2]];
            $write = null;
            $except = null;
            $changed = @stream_select($read, $write, $except, 0, 200000);
            if (is_int($changed) && $changed > 0) {
                foreach ($read as $stream) {
                    $chunk = stream_get_contents($stream);
                    if (!is_string($chunk) || $chunk === '') {
                        continue;
                    }
                    if ($stream === $pipes[1]) {
                        $stdout .= $chunk;
                    } else {
                        $stderr .= $chunk;
                    }
                }
            }
            $status = proc_get_status($process);
            if (!($status['running'] ?? false)) {
                $exit = is_int($status['exitcode'] ?? null) ? $status['exitcode'] : null;
                // Дочитываем буферы после выхода процесса.
                $stdout .= (string) stream_get_contents($pipes[1]);
                $stderr .= (string) stream_get_contents($pipes[2]);
                break;
            }
            if (microtime(true) >= $deadline) {
                $timedOut = true;
                proc_terminate($process);
                break;
            }
        }
        fclose($pipes[1]);
        fclose($pipes[2]);
        $closed = proc_close($process);
        if ($timedOut) {
            throw new PanelException(
                'cli.timeout',
                sprintf('CLI не ответил за %d с', $this->timeoutS),
                504,
                'Увеличьте cli_timeout_s в config.json или проверьте корень датасета',
            );
        }
        if (!is_int($exit)) {
            $exit = $closed;
        } elseif ($closed !== -1 && $exit === -1) {
            $exit = $closed;
        }
        $data = json_decode($stdout, true);
        if (!is_array($data) || !array_key_exists('ok', $data)) {
            $fragment = $stdout !== '' ? $stdout : $stderr;
            throw new PanelException(
                'cli.unparseable',
                'CLI вернул не JSON-конверт (exit ' . $exit . ')',
                502,
                mb_substr($fragment, 0, 300),
            );
        }
        if (($data['ok'] ?? false) === true) {
            $expected = $this->expectedCommand($full);
            $actual = $data['data']['meta']['command'] ?? null;
            if (!is_string($actual) || $actual !== $expected) {
                throw new PanelException(
                    'cli.unparseable',
                    sprintf(
                        'meta.command=%s, ожидалось %s — конверт не соответствует запросу',
                        is_string($actual) ? $actual : '(нет)',
                        $expected,
                    ),
                    502,
                    'Защита от bug-incomplete-command-call-returns-descriptor: сверка meta.command с запрошенной командой',
                );
            }
        } else {
            $data['panel'] = ($data['panel'] ?? []) + ['exit_code' => $exit];
        }
        return $data;
    }

    /**
     * Ожидаемая meta.command: токены команды от конца cliCommand до первой опции
     * (`docs flow render --id …` → `docs flow render`; пусто → `todoc`).
     *
     * @param list<string> $full
     */
    private function expectedCommand(array $full): string
    {
        $tokens = array_slice($full, count($this->cliCommand));
        // plan apply повторяет команду из сохранённого плана (D14): конверт несёт
        // meta.command повторённой команды — сверяем с планом, а не с «plan apply».
        if (($tokens[0] ?? null) === 'plan' && ($tokens[1] ?? null) === 'apply') {
            $planIndex = array_search('--plan-file', $tokens, true);
            $planFile = is_int($planIndex) ? ($tokens[$planIndex + 1] ?? null) : null;
            if (is_string($planFile) && $planFile !== '' && is_file($planFile)) {
                $plan = json_decode((string) file_get_contents($planFile), true);
                if (is_array($plan)) {
                    $replay = is_array($plan['argv'] ?? null) ? $plan['argv'] : [];
                    $command = [];
                    foreach ($replay as $token) {
                        if (!is_string($token) || ($token !== '' && $token[0] === '-')) {
                            break;
                        }
                        $command[] = $token;
                    }
                    if ($command !== []) {
                        return implode(' ', $command);
                    }
                    if (is_string($plan['command'] ?? null) && $plan['command'] !== '') {
                        return $plan['command'];
                    }
                }
            }
        }
        // Команды с позиционными аргументами (REV/PATH/TYPE_ID/…): CLI кладёт
        // в meta.command только путь команды, позиционные значения в него не
        // входят — поэтому отрезаем их по известным путям из Click-дерева.
        $positionalTwo = ['change apply', 'change archive', 'change revert', 'change show',
            'change validate', 'change verify', 'ignore check', 'project add', 'project focus',
            'project init', 'project remove', 'project use', 'state get', 'state set',
            'state unset', 'types prompt', 'types show'];
        $positionalOne = ['diff', 'explain-path', 'revert', 'show', 'sync', 'tag'];
        $pair = ($tokens[0] ?? '') . ' ' . ($tokens[1] ?? '');
        if (in_array($pair, $positionalTwo, true)) {
            return $pair;
        }
        if (in_array($tokens[0] ?? null, $positionalOne, true)) {
            return (string) $tokens[0];
        }
        $command = [];
        foreach ($tokens as $token) {
            if ($token !== '' && $token[0] === '-') {
                break;
            }
            $command[] = $token;
        }
        return $command === [] ? 'todoc' : implode(' ', $command);
    }

    /**
     * cwd для `python -m todoc`: репозиторий (ищется вверх по маркеру tools/todoc);
     * для прямого бинарника cwd не задаётся.
     */
    private function cwd(): ?string
    {
        if (count($this->cliCommand) > 1 && $this->cliCommand[1] === '-m') {
            $dir = dirname(__DIR__, 3);
            while ($dir !== '/' && !is_file($dir . '/tools/todoc')) {
                $dir = dirname($dir);
            }
            return is_file($dir . '/tools/todoc') ? $dir : null;
        }
        return null;
    }

    /** @return array<string, string> */
    private function childEnv(): array
    {
        /** @var array<string, string> $env */
        $env = getenv();
        $env['TODOC_SESSION_ID'] = 'panel';
        $env['PYTHONIOENCODING'] = 'utf-8';
        if (count($this->cliCommand) > 1 && $this->cliCommand[1] === '-m') {
            $repo = $this->cwd();
            if ($repo !== null) {
                $env['PYTHONPATH'] = implode(':', [
                    $repo . '/src',
                    $repo . '/packages/skill-manager/src',
                    $repo . '/packages/session-mining/src',
                ]);
            }
        }
        return $env;
    }
}
