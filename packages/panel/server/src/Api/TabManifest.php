<?php
/**
 * Сканер вкладок-плагинов: tabs/<слот>/tab.<имя>/conf.json → manifest.
 * Изоляция ошибок: сбойный conf не валит панель — вкладка скрыта, ошибка
 * в manifest.errors (§4.1 плана).
 */

declare(strict_types=1);

namespace Panel\Api;

final class TabManifest
{
    public const SLOTS = ['top', 'left', 'center', 'right', 'bottom'];

    public function __construct(private readonly string $tabsDir)
    {
    }

    /** @return array{slots: array<string, list<array<string, mixed>>>, errors: list<array<string, string>>} */
    public function build(): array
    {
        /** @var array<string, list<array<string, mixed>>> $slots */
        $slots = array_fill_keys(self::SLOTS, []);
        /** @var list<array<string, string>> $errors */
        $errors = [];
        foreach ($this->scanSlotDirs() as $slot => $directories) {
            foreach ($directories as $dir) {
                $node = $this->loadConf($slot, $dir, $errors);
                if ($node !== null) {
                    $slots[$slot][] = $node;
                }
            }
            usort($slots[$slot], static fn (array $a, array $b): int => $a['order'] <=> $b['order']);
        }
        return ['slots' => $slots, 'errors' => $errors];
    }

    /** @return array<string, list<string>> */
    private function scanSlotDirs(): array
    {
        /** @var array<string, list<string>> $map */
        $map = array_fill_keys(self::SLOTS, []);
        /** @var list<string>|false $entries */
        $entries = glob($this->tabsDir . '/*/') ?: [];
        foreach ($entries as $slotDir) {
            $slot = basename(rtrim($slotDir, '/'));
            if (!in_array($slot, self::SLOTS, true)) {
                continue;
            }
            /** @var list<string>|false $tabDirs */
            $tabDirs = glob($slotDir . 'tab.*/') ?: [];
            foreach ($tabDirs as $tabDir) {
                $map[$slot][] = rtrim($tabDir, '/');
            }
        }
        return $map;
    }

    /**
     * Читает и валидирует conf.json; сбой → запись в $errors и null.
     *
     * @param list<array<string, string>> $errors
     * @return array<string, mixed>|null
     */
    private function loadConf(string $slot, string $dir, array &$errors): ?array
    {
        $file = $dir . '/conf.json';
        $raw = @file_get_contents($file);
        if ($raw === false) {
            $errors[] = ['path' => $file, 'message' => 'conf.json не читается'];
            return null;
        }
        $conf = json_decode($raw, true);
        if (!is_array($conf)) {
            $errors[] = ['path' => $file, 'message' => 'conf.json не является JSON-объектом'];
            return null;
        }
        $problem = $this->validateConf($slot, $conf);
        if ($problem !== null) {
            $errors[] = ['path' => $file, 'message' => $problem];
            return null;
        }
        /** @var array<string, mixed> $conf */
        return [
            'id' => (string) $conf['id'],
            'slot' => $slot,
            'title' => (string) $conf['title'],
            'description' => (string) ($conf['description'] ?? ''),
            'icon' => (string) ($conf['icon'] ?? ''),
            'order' => (int) ($conf['order'] ?? 100),
            'kind' => (string) $conf['kind'],
            'view' => $conf['view'] ?? null,
            'ops' => $this->normalizeOps($conf['ops'] ?? []),
            'entity' => isset($conf['entity']) && is_string($conf['entity']) ? $conf['entity'] : null,
            'flags' => is_array($conf['flags'] ?? null) ? $conf['flags'] : [],
            'params' => is_array($conf['params'] ?? null) ? $conf['params'] : [],
            'children' => $this->collectChildren($slot, $dir, $errors),
        ];
    }

    /** @param array<string, mixed> $conf */
    private function validateConf(string $slot, array $conf): ?string
    {
        foreach (['id', 'title', 'kind'] as $field) {
            if (!isset($conf[$field]) || !is_string($conf[$field]) || $conf[$field] === '') {
                return "обязательное поле $field отсутствует или не строка";
            }
        }
        if (isset($conf['slot']) && $conf['slot'] !== $slot) {
            return sprintf('conf.slot=%s не совпадает со слотом папки %s', (string) $conf['slot'], $slot);
        }
        return null;
    }

    /**
     * @param mixed $ops
     * @return array<string, array<string, mixed>>
     */
    private function normalizeOps(mixed $ops): array
    {
        if (!is_array($ops)) {
            return [];
        }
        $normalized = [];
        foreach ($ops as $op) {
            if (!is_array($op) || !isset($op['op']) || !isset($op['argv']) || !is_array($op['argv'])) {
                continue;
            }
            $normalized[(string) $op['op']] = [
                'argv' => array_values(array_map('strval', $op['argv'])),
                'kind' => (string) ($op['kind'] ?? 'read'),
                'window' => (bool) ($op['window'] ?? false),
            ];
        }
        return $normalized;
    }

    /**
     * Вложенные вкладки: папки tab.* внутри вкладки (рекурсивно, §4.1 children).
     *
     * @param list<array<string, string>> $errors
     * @return list<array<string, mixed>>
     */
    private function collectChildren(string $slot, string $dir, array &$errors): array
    {
        /** @var list<array<string, mixed>> $children */
        $children = [];
        /** @var list<string>|false $entries */
        $entries = glob($dir . '/tab.*/') ?: [];
        foreach ($entries as $childDir) {
            $child = $this->loadConf($slot, rtrim($childDir, '/'), $errors);
            if ($child !== null) {
                $children[] = $child;
            }
        }
        usort($children, static fn (array $a, array $b): int => $a['order'] <=> $b['order']);
        return $children;
    }

    /**
     * Поиск вкладки по id в дереве manifest (для /api/rpc).
     *
     * @param array<string, mixed> $node
     * @return array<string, mixed>|null
     */
    public function findNode(array $slots, string $id): ?array
    {
        foreach ($slots as $nodes) {
            foreach ($nodes as $node) {
                if (($node['id'] ?? null) === $id) {
                    return $node;
                }
                $children = $node['children'] ?? [];
                if (is_array($children)) {
                    $found = $this->findNode(['children' => $children], $id);
                    if ($found !== null) {
                        return $found;
                    }
                }
            }
        }
        return null;
    }
}
