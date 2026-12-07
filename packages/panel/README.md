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

## Статус (W3)

- [x] `run.py`: selfcheck, probe/auto-port, spawn `php -S`, `PANEL_URL`,
      `.panel-session.json`, SIGTERM/Ctrl+C, UTF-8 end-to-end, python-тесты (100%).
- [x] PHP-скелет: `router.php` (`/api/meta`, статика, честные 404), Autoload,
      Http\Request/Response.
- [x] Дизайн-токены §4.4 в `assets/css/panel.css`, каркас `index.html`.
- [x] **W2** — мост к CLI: `Api/CliBridge.php` (proc_open argv-массивом, таймаут,
      guard `meta.command`, окно D13, readonly до exec), `Api/Cache.php` (ключ
      root|digest|argv, digest по `index status` с мемо по mtime `CURRENT.json`),
      `Api/PanelException.php`; двухфазные мутации D14 (`mutatePreview` c
      `--save-plan` + одноразовый `panel.token` → `mutateApply` через
      `plan apply --plan-file`); php-раннер `tests/php/run.php` с
      Reflection-гейтом 100% классов/методов + статический гейт деклараций
      `tests/python/static_php_gate.py` (исполняется везде).
- [x] **W3** — плагинный движок: `Api/TabManifest.php` (скан `tabs/<слот>/tab.*/`,
      валидация, сортировка, изоляция ошибок в `manifest.errors`, дети-папки),
      `Api/Controller.php` (`/api/manifest`, `/api/types` ×4 + курсор + счётчики,
      `/api/projects`, `/api/documents|document|records|record`, единый
      `POST /api/rpc` — read-операции вкладок и preview→apply мутации);
      фронтенд: ES-модули `assets/js/` (`api.js`, `bus.js`, `engine/tabs.js`,
      `engine/accordion.js` — общий аккордеон D9, `layout/topbar.js` — заголовок
      D10 + окно проектов D13, `layout/boot.js`, `views/fallback.js` — честная
      заглушка D15); IDE-лейаут 5 слотов; стартовые вкладки `tabs/` (22 conf.json:
      top.header, left.entities + 12 детей, 4 центральных, inspector, 3 нижних);
      гейт вкладок `tests/python/tab_confs_gate.py`.
- [x] **W4** — обзор и редактор (D14): `selection.js` (хук selection.changed,
      D8), `views/overview.js` (bounded read --budget 2000, честный truncated +
      «показать целиком», markdown-lite, кликабельные связи), `views/editor.js`
      (textarea → LCS-дифф → patch-ops → preview `--save-plan` → Apply
      `plan apply`, CAS по hash; записи — {metadata:[…]} через records edit;
      теги отдельной формой; честные read-only причины), `views/list.js` /
      `views/types.js`, `difftool.js` (LCS → ops CLI, round-trip верифицирован
      реальным CLI); центральные табы с underline; rpc принимает `patch` →
      временный `--patch-file` вне датасета (путь от клиента не trust).
- [x] **W5** — граф связей: vendored vis-network 9.1.9 (UMD standalone из
      npm-тарбола, dual Apache-2.0/MIT — `assets/vendor/vis-network.LICENSE`);
      `/api/relations/graph` (конверт CLI-строк-узлов в vis-узлы/рёбра,
      clamp глубины 1–3, D15: ui-метаданные relation_type → палитра,
      лимит 300 узлов с честным предупреждением); `views/graph.js` (фильтры
      relation_type со свотчами, направление, глубина; клик по узлу →
      selection.changed; fallback-список без canvas).
- [x] **W6** — история: `/api/log|show|diff` (без окна — BUG-097; show/diff —
      позиционные REV), revert через rpc с позиционным `{'_': [rev]}` и CAS
      `--if-hash`; `views/history.js` (лента, show ревизии, diff A/B, BUG-100
      range_conflict — крупное предупреждение + danger-подтверждение);
      стаб php-тестов получил режим echo (meta.argv) — починен латентный баг.
- [x] **W7** — инспектор: правый слот — таб-контейнер движка; `/api/inspector`
      (агрегат 3 вызовов: docs read без text → мета/теги, relations graph
      depth 1 → упоминания/соседи, stale --path → дрейф; next_actions со всех
      конвертов); `views/inspector.js` (клики → selection D8; next_actions —
      подсветка + action.suggested, без auto-execution D16).
- [x] **W8** — нижние табы: **router.php подключён к Controller** (пробел
      интеграции W2–W7 починен: config.json+env → CliBridge/TabManifest);
      кольцевой журнал вызовов моста (200, JSONL в .cache, exec-точка) →
      `/api/calls`; `/api/diagnostics` (validate --all + stale +
      manifest.errors); нижний слот — таб-контейнер (грид: между сайдбарами);
      `views/output.js` (таблица/фильтр ошибок/раскрытие конверта),
      `views/diagnostics.js` (кликабельные пути), `views/terminal.js`
      (история ↑/↓, action.suggested без исполнения — v1.5).
- [x] **W9** — командный пульт: `tools/gen-descriptors.py` → 108 сид-JSON
      (`descriptors/commands/`, D12; seed-описания — docstring, кураторство
      по-русски вручную); `/api/descriptors|descriptor|exec` (exec только
      read, мутаторы → `panel.mutator_forbidden`, D14); `views/command.js`
      (вертикальный аккордеон D9, ленивые формы, группы+поиск); терминал
      подсвечивает JSON; гейт `descriptor_gate.py` в run.sh.
- [ ] Дальше — по плану §11: W10 портативность + документация → финальный
      чеклист §9.

## Тесты

```bash
packages/panel/tests/run.sh
```

Python-часть (лаунчер) — unittest + coverage, гейт 100% строк и веток; статический
гейт PHP-деклараций и гейт вкладок — исполняются в любом окружении (PHP не
требуется). PHP-часть (модульные тесты + Reflection-гейт 100% классов/методов) —
при доступном PHP; без него раннер честно печатает SKIP.
