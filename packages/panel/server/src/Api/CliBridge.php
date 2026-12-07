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
    private int $tokenSeq = 0;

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
        $full = $this->buildArgv($argv, $window);
        $key = ($useCache && !$isMutation) ? $this->cacheKey($full) : null;
        if ($key !== null) {
            $hit = $this->cache?->get($key);
            if ($hit !== null) {
                return $hit;
            }
        }
        $envelope = $this->exec($full);
        $envelope['panel'] = ($envelope['panel'] ?? []) + ['window' => $window];
        if ($isMutation && $this->cache !== null) {
            $this->cache->clear();
        } elseif ($key !== null && ($envelope['ok'] ?? false)) {
            $this->cache?->set($key, $envelope);
        }
        return $envelope;
    }

    /**
     * Фаза 1 мутации (D14): выполняет команду с `--save-plan` во временный файл
     * вне датасета и возвращает конверт preview с одноразовым `panel.token`.
     *
     * @param list<string> $argv команда без --apply/--preview
     * @return array<string, mixed>
     */
    public function mutatePreview(array $argv): array
    {
        if ($this->readonly) {
            throw PanelException::readonly();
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
        $this->tokenSeq += 1;
        $token = 'mut-' . $this->tokenSeq . '-' . bin2hex(random_bytes(4));
        $this->pendingMutations[$token] = ['argv' => $argv, 'planFile' => $planFile];
        $envelope['panel'] = ($envelope['panel'] ?? []) + ['token' => $token];
        return $envelope;
    }

    /**
     * Фаза 2 мутации (D14, DESIGN-Q02): `plan apply --plan-file` применяет ровно
     * сохранённый preview (CAS бесплатно). Токен одноразовый; кэш сбрасывается.
     */
    public function mutateApply(string $token): array
    {
        if ($this->readonly) {
            throw PanelException::readonly();
        }
        $pending = $this->pendingMutations[$token] ?? null;
        if ($pending === null) {
            throw new PanelException(
                'panel.token_unknown',
                'Токен preview не найден или уже использован',
                409,
                'Создайте preview заново — данные могли измениться',
            );
        }
        unset($this->pendingMutations[$token]);
        $envelope = $this->run(
            ['plan', 'apply', '--plan-file', $pending['planFile']],
            ['window' => false, 'cache' => false],
        );
        if (($envelope['ok'] ?? false) && $this->cache !== null) {
            $this->cache->clear();
        }
        @unlink($pending['planFile']);
        return $envelope;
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
        if ($window && $this->project !== '') {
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
        $digest = $this->cache->digest(
            fn (): array => $this->exec($this->buildArgv(['index', 'status'], false)),
        );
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
    private function exec(array $full): array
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
        stream_set_timeout($pipes[1], $this->timeoutS);
        $stdout = (string) stream_get_contents($pipes[1]);
        $meta = stream_get_meta_data($pipes[1]);
        $stderr = (string) stream_get_contents($pipes[2]);
        fclose($pipes[1]);
        fclose($pipes[2]);
        if (!empty($meta['timed_out'])) {
            proc_terminate($process);
            proc_close($process);
            throw new PanelException(
                'cli.timeout',
                sprintf('CLI не ответил за %d с', $this->timeoutS),
                504,
                'Увеличьте cli_timeout_s в config.json или проверьте корень датасета',
            );
        }
        $exit = proc_close($process);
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
                    'Защита от BUG-086: сверка meta.command с запрошенной командой',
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
