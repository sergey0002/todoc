# packages/panel — веб-панель todoc

Локальная веб-панель поверх CLI todoc: обзор сущностей, редактор (CAS),
граф связей, командный пульт. Панель — **клиент CLI** и ничего не знает о файлах
датасета (план: `demo/projects/todoc/plan/web-panel-php-js-over-cli.md`).

## Запуск

```bash
python3 packages/panel/run.py --root /path/to/dataset
```

Лаунчер найдёт PHP (цепочка `PANEL_PHP` → системный `php` ≥ 8.5 → bundled
`packages/panel/runtime/<os>-<arch>/php`), проверит свободный порт (по умолчанию
8765; занятый → подсказка `--auto-port`), напечатает `PANEL_URL=…` и запишет
`packages/panel/.panel-session.json`.

Проверка окружения без запуска:

```bash
python3 packages/panel/run.py --selfcheck
```

## Конфигурация

Приоритет: **CLI-флаг > env `PANEL_*` > `config.json` > дефолт** (§4.2 плана).
`PANEL_PORT`, `PANEL_HOST`, `PANEL_ROOT`, `PANEL_PROJECT`, `PANEL_READONLY`,
`PANEL_PHP`. В `config.json` ключ `project` задаёт фокус-проект по умолчанию (D13).

## Статус (W1)

- [x] `run.py`: selfcheck, probe/auto-port, spawn `php -S`, `PANEL_URL`,
      `.panel-session.json`, SIGTERM/Ctrl+C, UTF-8 end-to-end, python-тесты (100%).
- [x] PHP-скелет: `router.php` (`/api/meta`, статика, честные 404), Autoload,
      Http\Request/Response.
- [x] Дизайн-токены §4.4 в `assets/css/panel.css`, каркас `index.html`.
- [ ] Дальше — по плану §11: W2 CliBridge → W3 движок вкладок → …

## Тесты

```bash
packages/panel/tests/run.sh
```

Python-часть (лаунчер) — unittest + coverage, гейт 100% строк и веток; исполняется
в любом окружении с Python 3.11+ (PHP не требуется — стабы). PHP-часть — при
доступном PHP; без него раннер честно печатает SKIP.
