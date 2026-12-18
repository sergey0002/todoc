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
- [x] **W6** — история: `/api/log|show|diff` (без окна — [[bug-scope-flags-inconsistent]]; show/diff —
      позиционные REV), revert через rpc с позиционным `{'_': [rev]}` и CAS
      `--if-hash`; `views/history.js` (лента, show ревизии, diff A/B, [[bug-next-actions-drop-project-scope]]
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
- [x] **W9** — командный пульт: `tools/gen-descriptors.py` → 111 сид-JSON
      (`descriptors/commands/`, D12; seed-описания — docstring, кураторство
      по-русски вручную); `/api/descriptors|descriptor|exec` (exec только
      read, мутаторы → `panel.mutator_forbidden`, D14); `views/command.js`
      (вертикальный аккордеон D9, ленивые формы, группы+поиск); терминал
      подсвечивает JSON; гейт `descriptor_gate.py` в run.sh.
- [x] **W10** — портативность: run.py соответствует шагу 1 (pathlib, UTF-8
      везде, reconfigure, PYTHONIOENCODING, CLI-поиск с fallback
      `python -m todoc`); `tools/fetch-runtime.py` — опциональный скачачик
      portable PHP (static-php-cli / pmmp, в git не хранится, офлайн-путь и
      лицензии в README); README: требования/конфиг/**безопасность**
      (localhost-only, без авторизации)/Windows ([[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]]); датасет:
      секция «Веб-панель» в HOME + абзац в references/agent-contract.md;
      selfcheck на Linux: cli/port/UTF-8 OK, отсутствие PHP честно отмечается
      (exit 1 в песочнице без PHP; зелёный при установленном PHP — машина
      владельца, T9 шаг 4).
- [x] **W12 (аудит 2026-12-16, PHP 8.5 + реальный браузер):** починены скрытые
      интеграционные дефекты master — синтаксическая ошибка `Controller.php` (500 на
      всех `/api/*`), дочерние вкладки `TabManifest`, относительный `--root` в `php -S`,
      файловый токен preview→apply (раньше `panel.token_unknown` в PHP), revert без
      `--save-plan`, позиционные REV/PATH в guard `meta.command`, кэш-хит
      (`panel.cache=hit`), граф через `/api/relations/graph` без ошибок `focus`,
      полный текст редактора/обзора, `stale` без `--limit`, pass-through REST-чтений,
      буфер терминала, динамические `choices_from`, поиск/курсор списков, переключатель
      проекта D13 (`X-Panel-Project` + `--all-projects` read-only), гейт покрытия
      `--rcfile=/dev/null` в `tests/run.sh`; `tests/run.sh` зелёный (Python 100%,
      PHP 248 ok, Reflection 89/89), сценарий §1.3 проверен на копии demo, см. план §13.
- [ ] Дальше — остаточные приёмки из плана §13.2 (T3 `types create` live, T7 GT-дрейф,
      T10 MD-рендер пульта, bundled PHP runtime, Windows, полный pytest гейт).

## API панелей: вертикальный аккордеон (D9, T3.5)

Вкладка-контейнер (`kind: "accordion"`) в **любом слоте** рендерится общим
видом `assets/js/views/accordion.js`: клик по пункту раскрывает инлайн-спойлер
с его содержимым, одновременно открыта одна секция, контент ленивый
(монтируется при первом раскрытии и кэшируется). Движок `engine/accordion.js`
доступен кастомным видам напрямую:

```js
import { Accordion } from '../engine/accordion.js';
new Accordion(host, [
  { id, title, badge, content },                       // готовый узел
  { id, title, load: () => nodeOrPromiseOfNode },      // ленивая секция
], { multiple: false });
```

Единый шаблон ветки дерева — `engine/tree.js` (`createTreeNode`): одна карточка
для родителя с детьми (стрелка + число детей + тело) и листа без детей (`—` без
стрелки детей; тело-детали — у команд/скилов/флоу/`relation_type` та же карточка
со стрелкой, но счётчик `—`). На нём собраны аккордеон секций, типы и их сущности,
списки, очереди, теги и fallback-дети вкладок. Серверный каркас дерева —
`GET /api/tree` (нормализованные слоты вкладок с `canHaveChildren`/`childCount`).

Дети-списки дополнительно гнездятся «по типам»: секции «Все» + типы из
`/api/types` (бейджи — счётчики), секция типа лениво монтирует список,
отфильтрованный по типу (поиск/курсор даёт listView). Клик по сущности —
`selection.changed` (D8) → Обзор в центре.

## Размеры панелей и виды левой панели (W11)

- **Ресайз:** границы панелей перетаскиваются (`layout/split.js`): 3 хэндла —
  вертикальные (лево/право) и горизонтальный (низ); pointer capture, min 160/180px,
  нижний ряд ≤55%; положение сохраняется в `localStorage.panel.splits.v1` и
  восстанавливается при загрузке. Грид-инвариант (4 колонки, css_gate) сохраняется:
  центр делится поровну на два трека.
- **Левая панель — никаких плейсхолдеров:** каждый пункт аккордеона показывает
  реальный контент. kinds: `list`/`types`/`command` (ранее), плюс `skills`
  (дерево по секциям + инлайн `skills read`), `flows` (записи agent_flow + `flows
  step`), `queues` (`queues list`, честная пустота), `tags` (счётчики, клик —
  подсказка `docs list --tag …` в терминал, D16), `history` (лента log),
  `diagnostics` (validate/stale/manifest). Виды — обычные ES-модули в `views/`.
- **CAS мутаций (D14, панельный):** CLI не принимает `--if-hash` вместе с
  `--save-plan`, поэтому клиентский `--if-hash` изымается контроллером и сверяется
  мостом на preview **и** на apply — расхождение даёт честный `panel.hash_mismatch`
  (409). `plan apply` возвращает meta.command повторённой команды — guard
  `expectedCommand` план-aware (иначе apply мутаций падал panel.mismatch).
  Патч-файл, на который ссылается сохранённый план, живёт до apply.

## Preview-сервер без PHP (dev)

```bash
PANEL_ROOT=/path/to/dataset PANEL_PROJECT=todoc PANEL_READONLY=1 \
  node packages/panel/tools/preview-server.mjs
```

Точное повторение API-контракта `router.php` + `Api\Controller` на Node без
зависимостей — для окружений без PHP (CI, песочницы). Фронтенд и CLI здесь
настоящие; продакшн-рантайм панели — PHP. Использует те же env `PANEL_*`;
`PANEL_READONLY=1` recommended для любого публичного доступа.

## Портативный PHP (bundled runtime, опционально)

```bash
python3 packages/panel/tools/fetch-runtime.py
```

Кладёт статический CLI-бинарник PHP (≈3–9 МБ) в
`packages/panel/runtime/<os>-<arch>/php` — лаунчер найдёт его автоматически
после системного `php`. В git не хранится. Офлайн-путь: скачайте prebuilt
вручную (см. сообщения инструмента) и положите бинарник по напечатанному пути.

Лицензии: PHP — PHP License v3.01 (php.net/license); сборки static-php-cli
и pmmp/PHP-Binaries распространяются на условиях PHP License; vendored
vis-network — Apache-2.0/MIT (`assets/vendor/vis-network.LICENSE`).

## Безопасность

Панель слушает **localhost** (по умолчанию 127.0.0.1:8765), авторизации нет
(локальный инструмент, CLI-мутации идут через preview→Apply). **Не выставляйте
панель наружу** (не меняйте `PANEL_HOST` на 0.0.0.0 в недоверенной сети): любой
с localhost может выполнять read-команды датасета и мутации через двухфазный
конверт. Кэш и журнал вызовов лежат в `packages/panel/.cache/` (вне датасета,
вне git).

## Windows

Полноценная приёмка Windows — после [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] (UTF-8 консоли и stdout
потомков; блокеры зафиксированы в плане §0). Лаунчер уже: пути через
`pathlib` без POSIX-предположений, `encoding="utf-8"` на всех I/O и
subprocess, `reconfigure` stdout/stderr, `PYTHONIOENCODING=utf-8` потомку,
CLI-поиск `tools/todoc` либо `python -m todoc`; selfcheck предупреждает о
не-UTF-8 консоли. Portable PHP для Windows кладётся fetch-runtime.py.

## Тесты

```bash
packages/panel/tests/run.sh
```

Python-часть (лаунчер) — unittest + coverage, гейт 100% строк и веток; статический
гейт PHP-деклараций и гейт вкладок — исполняются в любом окружении (PHP не
требуется). PHP-часть (модульные тесты + Reflection-гейт 100% классов/методов) —
при доступном PHP; без него раннер честно печатает SKIP.
