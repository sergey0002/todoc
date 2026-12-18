---
id: "doc:projects/todoc/plan/web-panel-php-js-over-cli.md"
title: "Веб-панель todoc: отдельный проект packages/panel/ на PHP 8.5 + JS поверх CLI — обзор, редактор, граф связей"
doc_type: plan
lang: ru
created: 2026-12-07
updated: 2026-12-18
status: in_progress
tags: [plan, web-panel, php, javascript, cli, graph, editor, ide]
related: ["[[agent-contract]]", "[[constitution]]", "[[docs-move-implementation]]"]
---

# Веб-панель todoc: отдельный проект `packages/panel/` на PHP 8.5 + JS поверх CLI

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Отклонения — в §8, открытое с пользователем — в §9 (DESIGN-вопросы).

**Цель:** отдельный проект `packages/panel/` в корне репозитория — веб-панель поверх CLI todoc
(обзор всех сущностей датасета, текстовый редактор, граф связей), которая запускается
одной командой на любой машине с PHP 8.5 CLI и Python 3.11+ и не является
обязательной для работы todoc.

**Спека:** этот план (проект новый, спеки-идеи в датасете нет; конституция
[constitution.md](../constitution/constitution.md), контракт CLI [../references/agent-contract.md](../references/agent-contract.md),
справочник CLI и контракт конверта [../state/03-cli-reference.md](../state/03-cli-reference.md)).
После ресёрча 2026-12-07 канон согласован с [AFTER-планом веб-интерфейса](after/web-ui.after.md)
(инварианты §8): панель — **adapter, не истина** (P1: удаление панели не теряет данные);
пишет только через валидированные CLI-операции с CAS (P11); не хранит вторую копию данных
и собственный индекс (чтения — через CLI/снапшоты, кэш панели — производный и чистится по
digest); не Obsidian-клон (дерево/граф/фильтры — поверх файлов, не приложение); публикация
(статический экспорт/visualize) — вне скоупа v1 (v2+); multi-user/sync — вне скоупа
(sync-collab-export.after.md). Панель необязательна для работы todoc (P14).

**Стек:** backend PHP 8.5 CLI SAPI (встроенный сервер `php -S`, **ноль** composer-зависимостей:
ext-json, ext-mbstring, ext-iconv — всё штатное); лаунчер `packages/panel/run.py` на Python 3.11+
(только stdlib: находит PHP, поднимает сервер, печатает URL); frontend — vanilla JS
(ES-модули, без npm/сборки), единственная внешняя JS-библиотека — **vis-network**
(vendored одним файлом в `packages/panel/assets/vendor/`) для графа связей. Подсветка JSON/Markdown
в терминале — собственный мини-хайлайтер (без внешних зависимостей). Опционально — bundled portable PHP (StaticPHP, `packages/panel/runtime/`) для
самодостаточного режима без установленного PHP.

**Суть простыми словами:** открыть датасет todoc в браузере как IDE: слева дерево всех
сущностей по типам, в центре вкладки — обзор, редактор и граф связей выбранной сущности,
справа инспектор контекста, снизу вывод CLI и диагностики. Панель ничего не знает о
файлах датасета — она вызывает CLI todoc и рисует его JSON-конверты.

**Зачем сейчас:** CLI-аудит завершён (130/130 команд проверены, [[bug-migrate-flat-term-schema-glossary-path]], [[bug-project-init-flat-layout-hides-corpus]], [[bug-sync-preview-default-agents-md]], [[bug-template-h1-placeholder]], [[bug-skills-tree-project-layers-depth]], [[bug-pytest-addopts-q-hides-summary]], [[bug-demo-skill-copy-drift]], [[bug-move-rewrites-source-provenance]], [[bug-move-preview-ignores-write-scope]], [[bug-move-rejects-dot-directories]], [[bug-docs-move-slow-no-batch]], [[bug-scope-flags-inconsistent]], [[bug-docs-new-integer-attribute-rejected]], [[bug-record-mirrors-in-projects-counted-as-documents]], [[bug-next-actions-drop-project-scope]], [[bug-docs-tree-depth-counts-from-dataset-root]], [[bug-records-create-skips-relation-targets]] зафиксированы),
поверхность стабильна и документирована — самое время строить потребителя этой поверхности.
Панель = «вторая витрина» датасета для человека, CLI остаётся витриной агента.

**На выходе:** команда `python3 packages/panel/run.py --root /path/to/dataset` поднимает локальную
панель; полный просмотр всех типов сущностей; безопасное редактирование через
preview→apply с CAS; граф связей с фильтром по типам; readonly-режим; командный пульт —
каждая CLI-команда отдельным JSON-дескриптором → форма атрибутов → живой терминал.

**Не делаем:** прямые чтения/записи файлов датасета мимо CLI; авторизацию/мультипользователя;
npm/webpack-сборку; серверные шаблоны и рендеринг HTML на PHP (только JSON API + статика);
мобильную вёрстку (desktop-first); изменение кода ядра `src/todoc`; замену CLI для агентов;
SQLite/БД.

## 0. Ресёрч: лучшие практики (2026-12-07)

Выводы применительно к этому плану; источники — внешние ссылки (не являются
требованиями датасета).

**UI локальных панелей (vanilla, без сборки):**
- ES-модули нативно + EventBus (pub/sub) для связи модулей без прямых зависимостей;
  CSS-переменные как design tokens; слои CSS (base→layout→components); debounce 250 мс
  на поисковые вводы; ARIA-роли/стейты, клавиатурная навигация, хоткей поиска
  (Ctrl+K), focus trap в модалках — берём в панель (a11y как практика, не религия):
  [admin-dashboard](https://github.com/DiovannyMartins/admin-dashboard).
- Прогресс: не «одна полоса на всё», а **per-item статусы** (pending/running/done/failed)
  + общий бар, **получаемый как производное** от per-item (не два источника правды);
  ограниченный параллелизм — worker-pool с очередью (3 воркера), а не неограниченный
  залп запросов: [batch-progress](https://webdevpuneet.com/ui-snippets/batch-operation-progress-packages/panel/).
  → Наш ajax.js: per-call статусы в истории вызовов + общий бар как сумма.
- Живые логи/прогресс — **SSE** (EventSource, односторонний поток) вместо WebSocket,
  где достаточно однонаправленного канала; reconnect автоматический, `Last-Event-ID`
  для добора пропущенного, keep-alive комментарии; POST — для действий, SSE — для
  стрима: [SSE-Driven Apps](https://dev.to/appexuk/sse-driven-dynamic-apps-spa-feel-zero-heavy-framework-5b4b),
  [Streaming UI](https://dev.to/vimaltwit/build-a-streaming-ui-without-overcomplicating-it-1m3f).
  → В v1 SSE не обязателен: терминал обновляется по завершению AJAX-вызова; SSE-стрим
  `GET /api/events` (выполнение >2 с, диагностики) — в T11/v1.5. **Нюанс:** встроенный
  сервер PHP по умолчанию однопоточный — долгоживущий SSE коннект блокирует остальные
  запросы; лечится env `PHP_CLI_SERVER_WORKERS=4` при запуске (поддерживается с PHP 7.4)
  — лаунчер ставит его всегда.

**Конфигурация и порты (прецеденты dev-серверов):**
- Приоритет источника: **CLI-флаг > env (PORT/PANEL_*) > config.json > дефолт**
  (паттерн `Number(process.env.PORT) || 3000`): [AgentFront dev-server](https://docs.agentfront.dev/frontmcp/v/1.3/deployment/local-dev-server).
- **Pre-flight TCP probe** до старта: если порт занят — человекочитаемое сообщение и
  подсказки (`--port N`, `--auto-port`), а не EADDRINUSE стек: там же.
- `port: 'auto'` — идти вверх до свободного (webpack-dev-server); `strictPort` —
  выйти с ошибкой вместо тихого сдвига (Vite: дефолт 5173, `--port`, `--strictPort`):
  [webpack-dev-server](https://deepwiki.com/webpack/webpack-dev-server/4.1-server-options),
  [Vite](https://localxpose.io/blog/localhost-5173-explained).
  → Наша схема: дефолт 8765, `port_mode: fixed|auto` + `--auto-port`, probe до spawn,
  `PANEL_URL` в stdout, порт и URL дублируются в `packages/panel/.panel-session.json` (pid, порт).

**Портативный PHP (в составе панели):**
- [StaticPHP (static-php-cli)](https://github.com/crazywhalecc/static-php-cli):
  однофайловые статические бинарники PHP CLI **без зависимостей** для Linux/macOS/Windows,
  PHP 8.1–8.5; готовые прекомпилированные сборки (spc-min ≈3 МБ, spc-max ≈9 МБ, UPX);
  build через CI по списку расширений; SAPI cli/micro/fpm/embed.
- [phpmicro](https://micro.static-php.dev/en/build-micro.html) — `micro:combine` склеивает
  PHP-интерпретатор и код в один исполняемый файл (на будущее: «панель одним exe»).
- PHP License/MIT у инструментов сборки; бинарники — PHP License (отметить в README).
- → **Стратегия «в составе всё нужно»:** `run.py` ищет PHP в порядке: (1) `PANEL_PHP`
  env, (2) системный `php` ≥ 8.5, (3) **bundled** `packages/panel/runtime/<os>-<arch>/php*`
  (static-php-cli сборки с mbstring/iconv/json/phar; в git не хранятся —
  `packages/panel/tools/fetch-runtime.py` скачивает один раз в `runtime/`, README описывает
  офлайн-путь: положить файл руками). Это делает панель самодостаточной на чистой
  машине без установки PHP — скачал/скопировал папку panel + запустил.

**Windows/кодировки (класс [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]]):**
- Современный PHP на Windows по умолчанию внутренняя кодировка UTF-8 (default_charset
  65001); для I/O с не-UTF-8 путями задавать ini явно; `sapi_windows_cp_*` для ручного
  контроля; предпочтительный способ — php.ini: [php.net Windows support](https://www.php.net/manual/en/migration71.windows-support.php).
- Питоновская сторона (наш `run.py` и мост): **явно** `encoding="utf-8"` в каждом
  `open/read_text/write_text` и `text=True` subprocess; `sys.stdout.reconfigure
  (encoding="utf-8", errors="replace")` в точках входа; тест при `PYTHONUTF8=0` и
  cp1252-локали; иначе — UnicodeEncodeError, mojibake, битые не-ASCII пути
  [реальный кейс](https://github.com/cobeo2004/sstack/issues/48) — ровно наш [[bug-unicode-encode-error-windows-stdout]].
  → Правило панели: UTF-8 задан явно везде; selfcheck проверяет кодовую страницу
  консоли и предупреждает; lаунчер передаёт потомку `PYTHONIOENCODING=utf-8` и
  `PHP_CLI_SERVER_WORKERS`.

## 1. Критерии успеха

1. `python3 packages/panel/run.py --root <DATASET>` на чистой машине (PHP 8.5 CLI + Python 3.11+)
   поднимает панель на `127.0.0.1:<port>`; `run.py --selfcheck` проверяет окружение
   и выводит отчёт (php версии, cli доступен, root валиден, порт свободен).
2. В левом аккордеоне видны **все** типы из датасета динамически (`types list`):
   doc_type (39), dir_type (30), entity_type (33), relation_type (21) — срез
   2026-12-07; панель показывает факт из `types list`, а не константы — плюс
   разделы флоу/очереди/скилы/журнал/диагностики; создание нового типа через
   `types create` сразу появляется в панели без изменения кода панели.
3. Центральные табы на выбранной сущности: «Обзор», «Граф связей» (все связи с
   фильтром по relation_type; клик по узлу выбирает соседа — хук
   `selection.changed`, D8),
   «Редактор» (textarea; сохранение = preview конверт → кнопка Apply с CAS `--if-hash`),
   «История» (log/show/diff по пути). Сквозной сценарий: открыть `doc:home` →
   отредактировать → preview → apply → прочитать → история содержит событие →
   revert через панель — и `validate --root demo --all` остаётся 0 диагностик.
4. Все записи панели — только через мутаторы CLI с превью; `readonly: true` в
   `packages/panel/config.json` скрывает Apply; попытка mutate в readonly — честная ошибка.
5. Раздел «Команды» в левом аккордеоне: каждая листовая CLI-команда (111 по Click-дереву на 2026-12-18; 108 на 2026-12-07) описана отдельным
   JSON-дескриптором; клик по команде → форма атрибутов в теле аккордеона; «Выполнить»
   → результат в нижнем терминале (pretty JSON или отрендеренный Markdown с подсветкой);
   история команд скроллится и навигируется стрелками; всё на AJAX без перезагрузок.
6. Плагинная сборка панелей (drop-in): каждая вкладка каждой панели — папка
   `tab.<имя>/` с `conf.json` (+ опционально `view.js`) в `packages/panel/tabs/<слот>/`;
   движок автособирает слоты top/left/center/right/bottom из файловой системы;
   копирование папки добавляет вкладку без изменения кода, удаление — убирает;
   кривой conf.json не валит панель — вкладка скрыта, ошибка видна в «Диагностиках».
7. Портативность: панель запускается на Linux и Windows/WSL; при отсутствии
   установленного PHP работает через bundled `packages/panel/runtime/` (fetch-runtime.py);
   занятый порт обрабатывается человекочитаемо (`--auto-port`); конфиг разрешается
   по приоритету CLI-флаг > env PANEL_* > config.json > дефолт.

## 2. Вне скоупа

- Любой доступ к файлам датасета напрямую (PHP fopen/сканирование demo/) — только CLI.
- Правки ядра todoc (`src/`, `packages/`) ради панели; если CLI-поверхности не хватает —
  фиксировать ограничение в §8, не патчить ядро в этом плане.
- Авторизация, HTTPS, сетевой режим (только 127.0.0.1), несколько датасетов одновременно.
- Сборка JS (npm/webpack/vite), TypeScript, server-side rendering.
- Мобильная/планшетная вёрстка; drag-n-drop файлов; загрузка картинок.
- Переписывание журнала/истории мимо `log`/`show`/`revert`; пакетные мутации (SDK batch
  plan) в v1 — отдельное расширение после v1.
- Windows-харнесс в v1: панель должна **запускаться** на Windows/WSL, но full-приёмка
  Windows отложена до закрытия [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] (UnicodeEncodeError, backslash-пути) —
  см. риски.

## 3. Глобальные ограничения

- PHP **8.5** (пользовательское требование), только CLI SAPI + встроенный сервер `php -S`.
- Python **3.11+**, только stdlib в `run.py`.
- Ноль composer/npm-зависимостей; vendored vis-network — единственный внешний JS-файл.
- Клиентские вызовы CLI — argv-массивом через `proc_open` без shell (escapeshellarg не
  нужен: нет интерполяции строки).
- Тонкие слои: router.php ≤ ~200 строк; контроллеры без бизнес-логики; вся «умность» — в
  CliBridge и во фронтенде.
- Правила датасета не нарушаются: панель не пишет в `demo/` и не меняет `created/updated`
  руками — только CLI-мутаторы.
- Кодировка UTF-8 end-to-end; пути в JSON — POSIX-слэши.
- Тесты todoc после задач не ломаются (панель не трогает `src/`), гейты репозитория
  (validate 0, linkcheck, pytest 100%) остаются зелёными — панель живёт в `packages/panel/`.

## 4. Архитектура и файловая карта

Подход: панель — **клиент CLI**, а не второй движок. PHP-сервер принимает REST-вызовы
фронтенда, транслирует их в argv `tools/todoc` (или `python3 -m todoc`), парсит JSON-конверт
и отдаёт его как есть (плюс служебные поля панели). Кэш ответов чтения ключом
`corpus_digest` (из `index status`) — панель не отстаёт от датасета и не пересканирует без нужды.
Фронтенд — одностраничник на ES-модулях: CSS-grid layout «IDE», hash-роутер, компоненты
без фреймворка. Layout: верхняя полоса на всю ширину; **левая и правая панели — на всю
высоту**; нижняя панель занимает только расстояние между ними. **Правая и нижняя панели —
с табами** (решение владельца 2026-12-07): справа — «Инспектор» и будущие drop-in табы,
снизу — «Вывод», «Диагностики», «Терминал». **Все панели собираются плагинно**: вкладка =
папка `tab.<имя>/` с `conf.json` (+ `view.js` для кастомного вида), движок автособирает
слоты из файловой системы (см. §4.1). Единая точка AJAX (`/api/rpc`) с общим
прогресс-баром, параллельными командами и историей по вкладкам; перегрузка страницы
не предусмотрена.

```
packages/panel/
  run.py                      # лаунчер: selfcheck, PANEL_PHP→system→runtime, probe/auto-port, php -S, URL/PID, сессия
  config.json                 # схема §4.2; project=null по умолчанию (окно — --project/PANEL_PROJECT/config)
  runtime/                    # (опционально, не в git) portable PHP runtime/<os>-<arch>/php*
  .panel-session.json         # runtime-артефакт {pid, port, url, root, project, readonly}
  .cache/                     # runtime-кэш чтений, calls.jsonl, mutations/<token>.json (gitignored)
  descriptors/
    commands/*.json           # 111 сид-дескрипторов CLI-команд (argv, title, description, kind, options, positionals, window)
  tabs/                       # плагинные вкладки: <slot>/tab.<имя>/conf.json (+ вложенные tab.*)
    top/tab.header/conf.json
    left/tab.entities/conf.json                 # kind=accordion, 13 дочерних секций
    left/tab.entities/tab.*/conf.json           # docs, records, dirTypes, docTypes, entityTypes, relationTypes, commands, flows, queues, skills, log, diagnostics, tags
    center/tab.{overview,editor,graph,history}/conf.json
    right/tab.inspector/conf.json
    bottom/tab.{output,diagnostics,terminal}/conf.json
  tools/
    gen-descriptors.py        # генератор дескрипторов из `todoc <cmd> --help` (options/positionals/default/window)
    fetch-runtime.py          # опц. скачачик StaticPHP runtime/ (вне git)
    preview-server.mjs        # dev-зеркало PHP API на Node (без PHP; не продакшн-рантайм)
  tests/
    run.sh                    # python(unittest+coverage run.py) + static/tab/css/descriptor gates + php-раннер
    python/                   # test_run.py (run.py), helpers.py, static_php_gate.py, tab_confs_gate.py, css_gate.py, descriptor_gate.py
    php/                      # run.php (мини-раннер), cases/*.php, fixtures/stub-cli.php
  server/
    router.php                # front controller: /api/* → Controller, статика assets/
    src/
      Autoload.php            # PSR-4 Panel      Http/{Request,Response}.php
      Api/Controller.php      # все /api/* маршруты, /api/rpc, /api/exec, /api/tree
      Api/TabManifest.php     # сканер tabs/<slot>/tab.*/conf.json, children, manifest.errors, findNode
      Api/CliBridge.php       # argv→конверт, timeout, окно D13, readonly, кэш/single-flight, preview/apply токены
      Api/Cache.php           # key=sha1(root|digest|argv), lock, digest по index status
      Api/PanelException.php  # {code,message,status,hint}
  assets/
    index.html                # каркас 5 слотов top/left/center/right/bottom
    css/panel.css             # grid, токены, тема, дерево/аккордеон, табы, формы, таблицы
    js/
      api.js                  # GET/rpc/exec через ajax-диспетчер, getCached, prefetchEntity
      bus.js                  # EventBus on/off/emit
      selection.js            # selection.changed (D8)
      catalog.js              # общий кэш каталога документов
      childCount.js           # единый бейдж числа детей/листа (—)
      difftool.js             # LCS-дифф → patch-ops
      engine/{ajax,accordion,tabs,tree}.js
      layout/{boot,split,topbar}.js
      views/{overview,editor,graph,history,inspector,output,diagnostics,terminal,command,accordion,types,list,flows,queues,skills,tags,common,fallback}.js
      vendor/vis-network.min.js + README.md   # фактически импортируемый vis-network@10.1.5 ESM
    vendor/vis-network.min.js + vis-network.LICENSE  # legacy-копия 9.1.9 UMD (не импортируется; см. §14)
  README.md                   # запуск, API, конфиг, безопасность, портативный PHP, как добавить вкладку
```


### 4.1. Система вкладок-плагинов (drop-in) — «как LEGO»

- **Слоты:** `top`, `left`, `center`, `right`, `bottom`. Вкладка — папка
  `packages/panel/tabs/<слот>/tab.<имя>/` с `conf.json`; вложенные вкладки — папки `tab.*` внутри.
- **Discovery:** сервер на `GET /api/manifest` сканирует `tabs/`, валидирует conf.json,
  сортирует по `order`; сбойный conf изолируется: вкладка не рендерится, ошибка в
  `manifest.errors` видна в «Диагностиках», панель работает. `GET /api/tree` отдаёт
  нормализованный каркас дерева вкладок (`canHaveChildren`, `childCount`).
- **conf.json:** `{id, slot, title, description, icon, order, kind, view?, ops?, flags?, params?, entity?}`.
  Фактически поддержанные `kind` (модули `assets/js/views/<kind>.js`): `accordion`, `header`,
  `list`, `types`, `command`, `flows`, `queues`, `skills`, `history`, `diagnostics`, `tags`,
  `overview`, `editor`, `graph`, `inspector`, `output`, `terminal`. Поле `view` возвращается
  манифестом, но загрузка произвольного `view.js`/`ctx = {mount,unmount}` пока **не
  реализована** (renderView импортирует только builtin `views/<kind>.js`; для нового вида
  нужен модуль вида или доработка движка — §14.4). `ops` — декларации операций для `/api/rpc`
  (argv строит сервер). `flags` реально использует только `allow_parallel` (`false`
  сериализует операции вкладки); `history`/`readonly_only` не реализованы.
  `children` — вложенные `tab.*`; аккордеон D9 — общий `engine/tree.js` + `Accordion`
  + `views/accordion.js`.
- **Единый AJAX:** `POST /api/rpc {tab, op, params, token?}`; диспетчер `js/engine/ajax.js` —
  worker-pool 3 воркера, per-item статусы, общий прогресс-бар topbar (скрыт при `active=0`),
  отмена (`cancelAll`/`cancelGroup`), сериализация вкладки по `allow_parallel=false`,
  кольцевой журнал истории (200) по global/tab/slot.
- **События (EventBus, D8):** фактически модуль `assets/js/bus.js` (`on/off/emit`), без
  `ctx.hooks` в `renderView`: `selection.changed` (selection.js) → boot перерисовывает
  центр/инспектор; `tab.activated`; `project.changed`; `terminal.append`/`action.suggested`
  (терминал/подсказки); `ajax.update` (topbar). Кастомные `view.js` API не подключены.
- **CLI-команды как плагины:** `packages/panel/descriptors/commands/*.json` (111 файлов на
  2026-12-18; генератор `tools/gen-descriptors.py`, число не хардкодится): положил JSON —
  команда появилась в «Командах», удалил — исчезла. `/api/exec` исполняет только `kind=read`;
  мутаторы → `panel.mutator_forbidden` (preview→apply с CAS-токеном — через `/api/rpc`).

### 4.2. Конфигурация и порт

- **Приоритет:** CLI-флаг > `PANEL_*` env > `packages/panel/config.json` > дефолт. Финально
  разрешённая конфигурация видна в `GET /api/meta` и печатается лаунчером.
- **Схема config.json (факт):** `{"todoc_cli": "../../tools/todoc", "root": null,
  "project": null, "host": "127.0.0.1", "port": 8765, "port_mode": "fixed", "readonly": false,
  "cli_timeout_s": 60, "workers": 4, "open_browser": true, "locale": "ru"}`. `project: null`
  по умолчанию = окно `core`; рабочий фокус задаётся `--project todoc`, `PANEL_PROJECT` или
  config (приоритет CLI > env > config; селектор в UI шлёт `X-Panel-Project`); `root` в
  конфиге по умолчанию null и обязателен при запуске (`--root`/`PANEL_ROOT`/config).
  `open_browser`/`locale`/`cli_timeout_s`/`workers` читаются лаунчером, `cli_timeout_s`
  уходит PHP через env/router. Правило окна — D13.
- **Порт:** дефолт 8765; `--port N` / `PANEL_PORT` задают явно; `port_mode: "auto"`
  (или `--auto-port`) — идти вверх до свободного; `port_mode: "fixed"` (по умолчанию)
  — поведение «strictPort»: занят → человекочитаемое сообщение + подсказка `--auto-port`.
- **Pre-flight probe** до spawn: TCP-подключение к host:port; занято → отчёт (кто
  слушает — по pid-файлу `.panel-session.json`), варианты запуска. Свободен → spawn
  `php -S host:port router.php` c env `PHP_CLI_SERVER_WORKERS=<workers>`,
  `PYTHONIOENCODING=utf-8`.
- **Хост:** по умолчанию 127.0.0.1 (D5), но фактически `--host`/`PANEL_HOST`/config
  может задать `0.0.0.0` (используется для проброса из контейнера/на хост через socat).
  Авторизации нет: при внешнем хосте панель доступна всем, кто видит порт — не выставлять
  наружу без внешнего ограничения доступа. Selfcheck проверяет занятость порта и кодировку
  stdout, но не запрещает host.
- **Портабельность:** `run.py` без зависимостей кроме Python 3.11+ stdlib; PHP — по
  цепочке `PANEL_PHP` → системный ≥ 8.5 → `packages/panel/runtime/<os>-<arch>/php*` (StaticPHP,
  fetch-runtime.py). Пути — `pathlib`/`os.path`, никаких `/`-предположений; все I/O
  и subprocess — `encoding="utf-8"`; stdout/stderr reconfigure UTF-8; CRLF/LF не
  трогаем (файлы датасета как есть). Тест-профиль: `PYTHONUTF8=0` + cp1252-локаль
  в selfcheck --strict (Windows-фаза после [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]]).


### 4.3. Тестирование (D11: фактическое состояние на 2026-12-18)

- **Python:** `tests/run.sh` запускает `coverage run --rcfile=/dev/null --branch
  --include="*/packages/panel/run.py" -m unittest discover -s tests/python` и гейт 100%
  строк/веток **только для `run.py`** (на 2026-12-18: 85 тестов, 315 statements /
  96 branches, 100%). `fetch-runtime.py` и `gen-descriptors.py` тестами/покрытием **не
  покрыты** (генератор проверяется косвенно `descriptor_gate.py`; это остаток D11 — §14.4).
- **Статические гейты (исполняются всегда):** `static_php_gate.py` (100% деклараций
  классов/методов PHP упомянуты в тестах), `tab_confs_gate.py` (23 conf.json и слоты),
  `css_gate.py` (grid-template-areas 4 колонки и index.html ↔ boot.js слоты),
  `descriptor_gate.py` (111 JSON, id/argv/slug/bridge-опции).
- **PHP:** `tests/php/run.php` — мини-раннер без composer: 256 проверок, Reflection-гейт
  90/90; line-coverage через phpdbg/pcov не собирается (в окружении нет phpdbg/pcov).
- **Чего нет в репозитории:** `tools/smoke.sh` отсутствует (упоминания в ранних разделах —
  исторические), автоматического JS/jsdom-набора тестов нет (jsdom-смоуки §8 в текущем
  дереве отсутствуют). Живые проверки браузера — вручную через `playwright-cli`
  (`§13`, `§14`); `tools/preview-server.mjs` — dev-зеркало API на Node без PHP.
### 4.4. Дизайн-система и качество UI («отлично и красиво») — статус на 2026-12-18

**Реализовано в коде:** CSS custom properties (`--bg/surface/border/text/accent/ok/warn/err`,
`--sp-1…6`, радиусы, тени, `--fast/--slow`); светлая тема по умолчанию + тёмная через
`@media (prefers-color-scheme: dark)`; 5-слотовая grid-раскладка с ресайзом
(`layout/split.js`, localStorage, ResizeObserver); единый TreeNode (`.tree-node`:
рамка/радиус/ховер/стрелка/число детей/тело, пунктирные связи уровней); табы
(underline активной); кнопки primary/danger; формы с label сверху и focus-ring 2px;
таблицы structured CSV с sticky-шапкой и скроллом; прогресс-бар topbar как производное
per-item (скрывается при `active=0`); базовые ARIA-атрибуты (`role=tablist/tab`,
`aria-expanded`, `aria-label` у полей, `:focus-visible`); состояния loading/empty/error/
readonly в видах (текстовые заглушки/диагностики/guidance, без shimmer-скелетонов).

**Не реализовано (цель/беклог §14.4):** `assets/icons.svg` и сводка иконок — файла нет;
палитра `--graph-1…12` — цвета задаются в `graph.js`/на сервере; скелетоны/shimmer и
спиннеры; клавиатурная навигация табов/дерева стрелками/Home/End, `Ctrl+K`, `Esc` и
focus-trap; бейджи статусов по `status_phases`; `max-width: 75ch` для обзоров;
скриншот-прогон 5 видов как артефакт PR; UI-метаданные `ui` используются только для
`relation_type` в графе (дерево/аккордеон их не рисуют).

**API контракты (факт, все ответы — JSON-конверт v2 + `panel`-блок моста; `window` — per-route).**
Движковые/служебные: `GET /api/meta` (без окна), `GET /api/manifest` (без окна,
вкладки+errors), `GET /api/tree` (без окна, нормализованные слоты `canHaveChildren/childCount`),
`GET /api/projects` (без окна), `POST /api/rpc {tab, op, params?, token?, patch?}`,
`POST /api/exec {id, args}` (только read; мутаторы → `panel.mutator_forbidden`).
Данные/чтения: `GET /api/types?counts=0|&cursor=` (без окна; `counts` doc_type/dir_type/
entity_type, один `types list`), `GET /api/documents?doc_type&dir_type&query&limit&cursor`
(окно; `--origin document`), `GET /api/document?id` (окно), `GET /api/records?entity_type&
limit&cursor` (окно), `GET /api/record?id` (окно), `GET /api/relations/graph?from&depth`
(окно, лимит 300), `GET /api/inspector?id&meta=0|links=0` (окно, 2 параллельных запроса,
structured-fallback), `GET /api/log?path&kind&limit&cursor` (без окна),
`GET /api/show?path&rev` (без окна), `GET /api/diff?path&rev_a&rev_b` (без окна),
`GET /api/resolve?path` (explain-path, без окна), `GET /api/calls` (без окна, журнал 200),
`GET /api/descriptors` / `GET /api/descriptor?id` (без окна), `GET /api/diagnostics`
(окно; validate --all + stale + manifest.errors, `cache:false` у validate).
**Мутаций отдельными REST-маршрутами нет:** `docs edit`/`records edit`/`tags set`/`revert`
идут через `POST /api/rpc` как ops вкладок (preview `panel.token` → apply `plan apply`);
несуществующие в коде маршруты из ранней версии плана (`/api/document.save`,
`/api/record.save`, `/api/revert`, `/api/validate`, `/api/stale`, `/api/flows`,
`/api/queues`, `/api/skills`, `/api/search`, `/api/relations`) удалены из контракта.

## 5. Задачи

### Задача 1: Каркас проекта и лаунчер `run.py`

**Файлы:**
- Create: `packages/panel/run.py`, `packages/panel/config.json`, `packages/panel/README.md`, `packages/panel/server/router.php`, `packages/panel/server/src/Autoload.php`

**Интерфейсы:**
- Produces: `python3 packages/panel/run.py --root R [--port P] [--no-browser]` — печатает
  `PANEL_URL=http://127.0.0.1:P`; `--selfcheck` — отчёт окружения (exit 0/1).

- [x] **Шаг 1:** `run.py --selfcheck` печатает: версию Python; PHP по цепочке `PANEL_PHP`
  → системный ≥ 8.5 → bundled `packages/panel/runtime/<os>-<arch>/php*` (StaticPHP; отчёт «не
  найден — как добавить»), доступность CLI todoc (`tools/todoc --version`), валидность
  `--root` (через `todoc status --root R`), свободный порт и кодовую страницу консоли
  (Windows: предупреждение при не-UTF-8). Ошибки — понятным текстом, exit 1.
- [x] **Шаг 2:** лаунчер поднимает `php -S host:port packages/panel/server/router.php` (argv-массив,
  без shell; env `PHP_CLI_SERVER_WORKERS`, `PYTHONIOENCODING=utf-8`), ждёт готовности
  (TCP probe **до** spawn: занято → человекочитаемое сообщение + подсказки `--port`/
  `--auto-port`), печатает PANEL_URL, пишет `.panel-session.json` {pid,port,url,root},
  корректно завершается по Ctrl+C (SIGTERM потомку). Конфиг: CLI-флаг > env > config.json
  > дефолт; `--auto-port` идёт вверх до свободного.
- [x] **Шаг 3:** router.php отдаёт `GET /api/meta` → конверт с `{php, todoc_version, root,
  corpus_digest, readonly}`; `GET /` → заглушка index.html.
- [x] **Шаг 4:** приёмка: `--selfcheck` exit 0 на этой машине; панель открывается в браузере;
  Ctrl+C гасит сервер (не оставляет осиротевший процесс).

### Задача 2: CliBridge — мост к CLI с кэшем и readonly

**Файлы:**
- Create: `packages/panel/server/src/Api/CliBridge.php`, `Api/Cache.php`, `Api/PanelException.php`

**Интерфейсы:**
- Produces: `CliBridge::run(array $argv): array` — конверт CLI; `::mutatePreview/::mutateApply`
  с токеном; `Cache::get/set(root,digest,argv)`.

- [x] **Шаг 1:** `run()` собирает `['tools/todoc', ...argv, '--root', root, '--output', 'json']`,
  `proc_open` без shell, таймаут из конфига, парсинг JSON, при не-JSON stdout —
  PanelException `cli.unparseable` с фрагментом вывода (защита от [[bug-migrate-flat-term-schema-glossary-path]]-подобных
  дескрипторов: `meta.command` в ответе обязано соответствовать запрошенному —
  иначе трактуем как ошибку моста).
- [x] **Шаг 2:** readonly: если `config.readonly` — любой argv мутатора (`--apply`) отвергается
  на мосту (`panel.readonly`) ещё до exec.
- [x] **Шаг 2b (D13/D16):** окно и семантика отказов: мост держит фокус-проект сессии; флаги окна — по
  **реестру маршрутов контроллера** (эмпирически реверифицировано прогонами 2026-12-07:
  `--project` есть не у всех команд и это опция уровня команды, не корня): С флагом —
  `docs read|list|search|tree`, `records list|query|read`, `relations graph`, `skills tree`,
  `stale`, `flows step`, `queues read`, `sync`/мутаторы; БЕЗ флага — `log`, `show`, `diff`,
  `docs flow render`, `relations tree`, `queues list`, `types list`, `validate --all`,
  `tags list`, `plan portfolio`, `index status` ([[bug-scope-flags-inconsistent]]); `--root`/`--output` — корневые,
  ставятся в конец argv; режим «все проекты» — `--all-projects` + мост блокирует запись.
  Каждый spawn получает `TODOC_SESSION_ID=panel` (вызовы различимы в `trace`). Exit-коды
  маппятся на отказ конверта моста с подсказкой поведения: 2 — ошибка вызова, 3 — данные,
  4 — сменить окно (`project.out_of_scope`), 5 — пересоздать preview, 6 — предложить
  `index rebuild --apply`.
- [x] **Шаг 3:** кэш: перед чтением — `index status` (кэшируется по mtime `CURRENT.json`);
  если digest не сменился — отдаём кэш; любая мутация сбрасывает кэш целиком.
- [x] **Шаг 4:** приёмка: 10 повторных `GET /api/documents` быстрее первого (кэш работает);
  правка файла + `sync` меняет digest → кэш пересобирается; readonly блокирует apply.

### Задача 3: Плагинный движок (manifest/slots/ajax/прогресс) + левый аккордеон

**Файлы:**
- Create: `packages/panel/server/src/Api/TabManifest.php`, `assets/js/engine/{manifest,slots,ajax,builtins}.js`, стартовые папки `packages/panel/tabs/{top,left,center,right,bottom}/tab.*/conf.json` (перечень — §4), `assets/index.html`, `assets/css/panel.css`, `assets/js/main.js`, `assets/js/api.js`, `assets/js/layout/topbar.js`, `assets/js/views/accordion.js`
- Create: `packages/panel/server/src/Api/Controller.php` (диспетчер; маршруты manifest/rpc/types/documents/records)

**Интерфейсы:**
- Consumes: Задача 2 (CliBridge, Cache). Produces: `GET /api/manifest`, `POST /api/rpc`,
  builtin-виды (accordion/list/…), левый аккордеон `tab.entities` из `/api/types`.

- [x] **Шаг 1:** `GET /api/types` = `types list` ×4 (dir_type/doc_type/entity_type/relation_type,
  `--limit 1000` + курсор) + счётчики документов/записей по типам.
- [x] **Шаг 2:** `TabManifest.php`: скан `packages/panel/tabs/<слот>/tab.*` → валидация conf.json →
  сортировка по order → `manifest.errors` для сбойных (изоляция); `GET /api/manifest`.
- [x] **Шаг 3:** движок фронтенда: `slots.js` рендерит слоты из manifest (вкл. children —
  вложенные табы/аккордеоны), `builtins.js` — реестр видов; layout: левая/правая панели
  на всю высоту, нижняя — между ними; таб `top/tab.header` (kind=header) —
  статический заголовок (D10); в топбаре — селектор проекта (фокус | «все проекты —
  чтение», D13) и бейдж readonly; всё через ES-модули.
- [x] **Шаг 4:** `ajax.js`: единая очередь `/api/rpc`, общий прогресс-бар topbar
  (pending/total, отмена), `allow_parallel` из flags вкладки, per-tab/per-slot история
  (кольцевой буфер 200); при `ok:false` рендерится `guidance.items` с кликабельными
  ссылками на скилы/доки (P15, [[adr-guidance-p15]]) и `next_actions` как подсказки без
  auto-execution (D16).
- [x] **Шаг 5:** левый аккордеон `tab.entities` (kind=accordion): секции Документы по типам,
  Записи по типам, Типы папок, Типы связей, Команды (T10), Флоу, Очереди, Скилы, Журнал,
  Диагностики, Теги; клик по типу — ленивый список с курсором и поиском.
- [ ] **Шаг 6: приёмка.** Частично подтверждено: demo-набор (23 conf.json) собирается
  автоматически; drop-in conf-вкладки (`left/tab.entities/tab.commands` и др.) и изоляция
  битого conf проверены (§13.4); счётчики doc_type из `types list` с `--origin document`
  не задваиваются (43+43/524 на 2026-12-16). Не подтверждено live: `types create` → появление
  типа после refresh; визуальный замер двух параллельных запросов на прогресс-баре. Custom
  `view.js` не реализован (см. §14.4).

### Задача 4: Центральные табы: «Обзор» и «Редактор» с preview→apply (CAS)

**Файлы:**
- Create: `assets/js/views/overview.js`, `assets/js/views/editor.js`
- Modify: `packages/panel/server/src/Api/Controller.php` (маршруты document/record read+save), `assets/js/api.js`

> Вкладки центральной панели — не отдельный код: их рендерит движок `slots.js` (T3) из
> manifest; T4 добавляет builtin-виды overview/editor в реестр `builtins.js`.

**Интерфейсы:**
- Consumes: Задача 2/3. Produces: ops вкладок editor/record через `/api/rpc`
  (op.preview → `panel.token` → op.apply).

- [x] **Шаг 1:** выбор сущности в левой панели → хук `selection.changed` (D8): вкладки
  Обзор/Редактор/История переключаются на выбранную сущность; активная вкладка —
  underline; повторный выбор той же сущности — обновление контента.
- [x] **Шаг 2:** «Обзор»: конверт `docs read --id` (title/status/tags/headings/related/mentions,
  контент с подсветкой markdown-разметки простым рендером, ссылки-соседи кликабельны).
  Чтение по умолчанию bounded (`--budget 2000`, D16): длинный документ показан фрагментом
  с честным `truncated`, «показать целиком» — явная кнопка (перечитывает без бюджета).
- [x] **Шаг 3:** «Редактор» (D14): textarea с полным текстом файла (`show --path`/контент из
  read); «Сохранить» = дифф textarea → patch-ops для `docs edit --patch-file` (замены строк
  с `expect`, `insert_after`; крупные переписывания — `replace_section` по заголовкам) →
  preview c `--save-plan` (вне датасета) → показать конверт (plan_hash, план) и diff →
  кнопка «Apply» = `plan apply --plan-file` (CAS бесплатно, [[design-q-review-first-cost]]); при
  `write.hash_mismatch`/`plan.dataset_mismatch` — предложение пересоздать preview. Теги —
  отдельной формой (`tags set` preview/apply).
- [x] **Шаг 4:** записи (entity_type): «Обзор» показывает JSON записи, «Редактор» — патч-режим
  (поля записи) через `records edit --patch-file`; JSON.pretty-просмотр. Read-only виды
  редактора с объяснением: `generated: true` (references/, code/ — правятся генератором),
  `work_queue` (только `queues*`, `queue.semantic_write_required`), `core` без явного фокуса.
- [x] **Шаг 5:** приёмка: сквозной сценарий из §1.3 выполняется в браузере end-to-end;
  `validate --all` = 0; в `log --path` появилось ровно одно событие; CAS-конфликт
  (второй вкладкой) даёт честную ошибку без порчи.

### Задача 5: Таб «Граф связей» (vis-network, фильтр по типам связей)

**Файлы:**
- Create: `assets/js/views/graph.js`, `assets/vendor/vis-network.min.js` (vendored)
- Modify: `packages/panel/server/src/Api/Controller.php` (`/api/relations/graph`)

**Интерфейсы:**
- Consumes: `relations graph --from --depth`, `relations tree`, `types list --kind relation_type`.

- [x] **Шаг 1:** положить в `packages/panel/assets/vendor/` однофайловый билд vis-network
  (UMD standalone из npm-тарбола `registry.npmjs.org` → `dist/vis-network.min.js` — сеть
  до npmjs разрешена, CDN не требуется); лицензия MIT — отметить в README.
- [x] **Шаг 2:** `GET /api/relations/graph?from=<id>&depth=N&types=<filter>`: конверт CLI в
  узлы/рёбра vis-network: узлы — сущности (иконка/цвет по типу: сначала `ui`-метаданные
  дескриптора типа, если заданы — FR-3.6/D15, иначе встроенная палитра по id типа),
  рёбра — relation_type (label + цвет из палитры по типу связи).
- [x] **Шаг 3:** таб «Граф»: панель фильтров сверху (чекбоксы relation_type, глубина 1–3,
  «входящие/исходящие/оба»), клик по узлу — выбрать сущность (selection.changed,
  D8), hover —
  подсказка (title/path), зум/перетаскивание штатные.
- [x] **Шаг 4:** приёмка: граф `term:data-root` (глубина 2) содержит витрину glossary и
  связанные документы; фильтр по одному relation_type оставляет только его рёбра;
  клик по узлу открывает корректную сущность; на `doc:home` (много mentions) граф
  не подвисает (лимит ≤300 узлов; при превышении — предупреждение и подсказка
  сузить фильтр/глубину).

### Задача 6: Таб «История» — log/show/diff/revert

**Файлы:**
- Create: `assets/js/views/history.js`
- Modify: `packages/panel/server/src/Api/Controller.php` (`GET /api/log`, `GET /api/show`;
  revert — op вкладки history через `/api/rpc`)

**Интерфейсы:**
- Consumes: `log --path`, `show --path <rev>`, `diff`, `revert --path <REV> --apply --if-hash`.

- [x] **Шаг 1:** лента событий по пути (kind/actor/at/rev), выбор ревизии → show контент;
  diff между двумя ревизиями (A/B селекторы).
- [x] **Шаг 2:** revert: кнопка «Откатить к этой ревизии» — превью плана (кто knows [[bug-next-actions-drop-project-scope]]:
  при range_conflict предупреждение показывается крупно и требует подтверждения),
  apply с CAS; после revert — перезагрузка вкладок сущности и кэша.
- [x] **Шаг 3:** приёмка: откат правки из Задачи 4 через панель возвращает байты файла
  (проверка sha256 через CLI `show`); известные ограничения [[bug-demo-skill-copy-drift]], [[bug-move-rewrites-source-provenance]] видны в UI
  как подсказки «для файлов вне git-бэкенда откат может быть недоступен».

### Задача 7: Правая панель (на всю высоту) — табы; таб «Инспектор» (D1 ✅)

**Файлы:**
- Create: `packages/panel/tabs/right/tab.inspector/conf.json`, `assets/js/views/inspector.js`
- Modify: `packages/panel/server/src/Api/Controller.php` (`/api/inspector?id` — агрегат)

**Интерфейсы:**
- Consumes: движок T3 (tab-плагины), агрегат `/api/inspector`. Produces: правая панель
  с табами; инспектор — первый таб; новые табы правой панели добавляются drop-in.

- [x] **Шаг 1:** правый слот рендерится движком как таб-контейнер; `tab.inspector`
  (kind=inspector): упоминания, соседи по связям, теги, дрейф пути, next_actions.
- [x] **Шаг 2:** агрегат одним пакетом CLI (3–4 вызова) с кэшем по digest.
- [x] **Шаг 3:** клик по next_actions подсвечивает действие и заполняет им форму/терминал —
  без auto-execution (D16); клик по упоминанию/соседу выбирает сущность в центре
  (selection.changed, D8).
- [ ] **Шаг 4: приёмка.** Упоминания `term:data-root`/`doc:home`, соседи, next_actions,
  дрейф по кнопке и второй правый drop-in tab проверены (§13.4); не перезапускался live
  GT-дрейф `code/application/interop.md` после правки `code_module` (остаётся на приёмку).

### Задача 8: Нижняя панель (между левой и правой) — табы «Вывод»/«Диагностики»/«Терминал» (D2 ✅)

**Файлы:**
- Create: `packages/panel/tabs/bottom/tab.output/conf.json`, `packages/panel/tabs/bottom/tab.diagnostics/conf.json`, `packages/panel/tabs/bottom/tab.terminal/conf.json`, `assets/js/views/output.js`, `assets/js/views/diagnostics.js`, `assets/js/views/terminal.js`
- Modify: `packages/panel/server/src/Api/Controller.php` (кольцевой журнал вызовов моста `panel.calls`; validate/stale сводки)

**Интерфейсы:**
- Produces: «Вывод» — все CLI-вызовы панели (argv → статус → длительность → диагностики,
  фильтр ошибок, раскрытие конверта); «Диагностики» — validate --all + stale, клик по
  строке открывает сущность; «Терминал» — вывод пульта T10 (подсветка JSON/MD,
  история ↑/↓; свободный read-only ввод — v1.5).

- [x] **Шаг 1:** мост пишет кольцевой журнал вызовов (200) в `panel.calls`; `output.js`
  рисует таблицу с фильтрами и раскрытием конверта.
- [x] **Шаг 2:** `diagnostics.js`: validate/stale таблицы, клик по пути — открыть вкладку
  сущности; сюда же попадают `manifest.errors` (сбойные conf вкладок).
- [x] **Шаг 3:** `terminal.js`: приём вывода пульта T10 (AJAX, подсветка, история ↑/↓).
- [x] **Шаг 4: приёмка.** CAS-конфликт виден во «Выводе» как error-конверт; «Диагностики»
  повторяют validate с кликабельными путями; результат команды из пульта появляется во
  вкладке «Терминал»; нижняя панель занимает только расстояние между левой и правой.

### Задача 9: Запуск везде + документация

**Файлы:**
- Modify: `packages/panel/run.py` (Windows-совместимость), `packages/panel/README.md`, `demo/projects/todoc/HOME.md`, `demo/projects/todoc/references/agent-contract.md`

**Интерфейсы:**
- Consumes: всё выше.

- [x] **Шаг 1:** run.py: пути через `pathlib`/`os.path` без POSIX-предположений; UTF-8
  задан явно везде (`encoding="utf-8"` на всех I/O и subprocess, reconfigure
  stdout/stderr, `PYTHONIOENCODING=utf-8` потомку — класс [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] из §0); поиск
  CLI: `tools/todoc` в репо либо `python3 -m todoc` fallback.
- [x] **Шаг 1b:** `packages/panel/tools/fetch-runtime.py` — опциональный скачачик portable PHP
  (StaticPHP pre-built, ~3–9 МБ) в `packages/panel/runtime/<os>-<arch>/php*` для самодостаточного
  режима без установленного PHP; в git не хранится; README: офлайн-путь (положить файл
  вручную) и лицензии (PHP License).
- [x] **Шаг 2:** README: требования, установка, конфиг, безопасность (localhost-only,
  без авторизации — не выставлять наружу), ограничение Windows (см. риски).
- [x] **Шаг 3:** датасет: ссылка на панель в HOME (секция «Записи и данные» или новая
  «Веб-панель»), абзац в references/agent-contract.md: панель — человеческая витрина,
  агенты продолжают работать CLI.
- [x] **Шаг 4:** приёмка: selfcheck на Linux (эта машина) — зелёный; сценарий §1.3
  повторно на свежем порту; `validate --all`=0; linkcheck демо не тронут (новые ссылки
  из HOME — в гейтах коммита).

### Задача 10: Командный пульт — JSON-дескрипторы команд, формы, живой терминал

**Файлы:**
- Create: `packages/panel/descriptors/commands/*.json` (по листовым командам Click-дерева — 108 на 2026-12-07), `packages/panel/tools/gen-descriptors.py`, `assets/js/views/command.js` (перевод терминала/пульта из v1.5 в v1 — решение владельца 2026-12-07)
- Modify: `packages/panel/server/src/Api/Controller.php` (`/api/descriptors`, `/api/descriptor`, `/api/exec`), `assets/js/views/accordion.js` (секция «Команды»), `assets/js/views/terminal.js` (вывод пульта)

**Интерфейсы:**
- Produces: дескриптор `{id, argv[], title, description, kind: read|mutate, options[]}`; опция
  `{name, label, type: text|integer|choice|multi|flag, required, default, choices_from?}`;
  `choices_from: "types.doc_type"` — динамический enum из `/api/types`.

- [x] **Шаг 1: схема дескриптора + генератор.** `gen-descriptors.py` создаёт сид-файлы по листовым командам Click-дерева (108 на
  2026-12-07; число не хардкодится)
  из `tools/todoc <cmd> --help` + `demo/projects/todoc/state/03-cli-reference.md` (заголовок и описание —
  по-русски, кураторство вручную; один файл на команду — требование владельца).
- [x] **Шаг 2: маршруты.** `GET /api/descriptors` (реестр по группам), `GET /api/descriptor?id`,
  `POST /api/exec {id, args}` — мост выполняет только kind=read; для kind=mutate exec →
  `panel.mutator_forbidden` (мутатор идёт через preview→Apply с CAS-токеном).
- [x] **Шаг 3: аккордеон «Команды».** Вертикальный, **одна развернутая вкладка за раз**;
  заголовок и описание команды — из JSON; в теле вкладки — форма атрибутов по options.
- [x] **Шаг 4: форма-билдер.** Типы полей: text/integer/choice/multi/flag; динамические
  choices (типы/статусы/теги из /api/types); клиентская валидация required/min/max;
  «Выполнить» собирает argv (порядок опций = дескриптор).
- [x] **Шаг 5: вкладка «Терминал» нижней панели (между левой и правой).** AJAX-выполнение;
  JSON-конверт → pretty-print с подсветкой (свой мини-хайлайтер); MD-вывод (например
  `docs flow render`) → рендер с подсветкой; история команд скроллится, навигация
  стрелками ↑/↓ по прошлым командам (как в shell).
- [ ] **Шаг 6: приёмка.** Частично подтверждено (§13.4, §14): формы `blame`, `types prompt`,
  `skills tree`, `context`, `docs read`, `docs flow render`, `tags set` forbidden проверены;
  read-команда `validate --root demo --all` выполнена через `/api/exec` (ok); MD-рендер
  `result.markdown` реализован в форме/терминале. Не зафиксирован один цельный браузерный
  прогон `validate` + MD из формы с историей терминала; оставить на финальную приёмку.

### Задача 11 (v1.5, за скоупом первой волны): очереди/флоу-виды

- [ ] Вид work_queue: дерево steps/попыток, статусы, `queues next` (кнопка «что брать»).
- [ ] Вид agent_flow: пошаговый проход `flows step` с квизом из GUI.
- [ ] Явно вне задачи v1.5: экспорт/импорт, очереди/флоу-мутации; тёмная тема уже
  реализована через `prefers-color-scheme` (без JS-переключателя).

## 6. Definition of Done

- [ ] Все задачи 1–10 отмечены (T11 — v1.5): T3 шаг 6 и T7 шаг 4 остаются открытыми
  приёмочными пунктами (см. §14.4); T10 шаг 6 — частично (см. §14.4).
- [x] `python3 packages/panel/run.py --selfcheck` exit 0; панель работает против копии demo.
- [x] Конфиг/порт: приоритет CLI > env > config > дефолт реализован; занятый порт даёт
  человекочитаемое сообщение + `--auto-port` работает; `.panel-session.json` пишется.
- [ ] Портативность: панель работает на копии без установленного PHP при наличии
  `packages/panel/runtime/` (fetch-runtime.py); UTF-8 задан явно во всех I/O; selfcheck
  предупреждает о не-UTF-8 консоли.
- [x] Сквозной сценарий §1.3 в браузере end-to-end без ошибок в консоли.
- [x] `validate --root demo --all` = 0; `tools/linkcheck.py` 0 битых (4272/0, 2026-12-18).
- [ ] Полный pytest+coverage репозитория 100% (панель не влияет, но гейт обязателен;
  этим циклом (2026-12-18) не перезапускался — см. §14.4).
- [ ] Тесты панели (D11): фактически `run.sh` зелёный (85 тестов; coverage 100% **только
  `run.py`** — 315 stmt/96 branch; статические гейты; PHP 256 ok, Reflection 90/90).
  Не закрыто: покрытие `fetch-runtime.py`, `gen-descriptors.py`, автоматических JS-тестов
  нет; PHP line-100% недоступен без phpdbg/pcov; `smoke.sh` отсутствует (см. §14.4).
- [x] Хуки (D8): выбор в левой панели переключает Обзор/Историю/Граф и центр без
  перезагрузки через `bus.js` (`selection.changed`); drop-in проверен для conf-вкладок
  builtin-kind (произвольный `view.js`/`ctx.hooks` не реализован — §14.4).
- [x] Окно (D13): селектор переключает фокус без перезагрузки; чтения идут с флагом окна,
  в режиме «все проекты» запись заблокирована мостом; счётчики аккордеона не задвоены
  (`--origin document`).
- [x] Редактор (D14): «Сохранить» строит patch-ops и идёт preview(`--save-plan`)→
  `plan apply`; при чужой правке между фазами — честный отказ и предложение пересоздать
  preview; `work_queue`/`generated`-файлы — read-only с объяснением.
- [x] Рендер (D15/D16): граф берёт цвет/icon `relation_type` из `ui` (при отсутствии —
  палитра); дерево/аккордеон `ui` не использует; `next_actions` нигде не исполняются сами;
  `guidance` ошибок кликабелен; длинные чтения bounded с кнопкой «показать целиком»;
  structured CSV/JSON читаются отдельным fallback в таблицу.
- [x] packages/panel/README.md полный; в demo/projects/todoc/HOME.md есть раздел панели; [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] упомянуты
  как блокеры Windows-приёмки.
- [x] Командный пульт: форма из дескриптора (options/positionals/defaults/prefill) →
  «Выполнить» → результат в форме и терминале; read-only даёт pretty JSON; MD-команда
  рендерится в форме; мутатору прямой exec запрещён (`panel.mutator_forbidden`);
  история терминала ↑/↓ работает (read-команды проверены §13.4/§14).
- [x] Layout: левая и правая панели на всю высоту; нижняя панель — только между ними;
  ни одной перезагрузки страницы в сценариях §1.
- [ ] Drop-in проверен для conf-вкладок с builtin `kind` (копирование/удаление/битый conf,
  §13.4); загрузка произвольного `view.js` и `ctx.hooks` не реализована — см. §14.4.
- [x] Правая и нижняя панели табифицированы (D1/D2): правая — «Инспектор» + drop-in,
  нижняя — «Вывод»/«Диагностики»/«Терминал»; единый AJAX с прогресс-баром и историей.
- [x] Ноль composer/npm-зависимостей подтверждён (нет vendor-манифестов, только vendored vis-network).

## 7. Риски и митигации

| Риск | В×В | Митигация |
|---|---|---|
| [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] (Windows Unicode/backslash) ломают панель на Windows | С×В | v1: Linux/macOS/WSL-приёмка; на Windows — честное предупреждение selfcheck; фиксы репортов — предусловие Windows-фазы |
| [[bug-migrate-flat-term-schema-glossary-path]] (неполный вызов → ok:true дескриптор) маскирует ошибки моста | С×В | Мост сверяет `meta.command` конверта с запрошенным; несоответствие → `cli.unparseable` |
| [[bug-move-rewrites-source-provenance]], [[bug-next-actions-drop-project-scope]] (revert-ловушки) через GUI | С×С | История: крупное подтверждение, показ range_conflict, подсказки об ограничениях; рекомендация git-бэкенда |
| Производительность чтений на 566+ доков (validate/scan) | С×С | Кэш по corpus_digest; тяжёлые агрегаты — по кнопке «обновить», не на каждый рендер |
| Кириллические slug-пути (сложные URL) | В×Н | Клиент/сервер обмениваются `doc:<path>` id; URL — base64url/hash-часть |
| Дрейф CLI-контракта сломает панель | Н×В | Панель зависит только от документированной поверхности (справочник + конверт); smoke-скрипт `packages/panel/tools/smoke.sh` по критичным маршрутам после обновления todoc |
| Осиротевшие php-процессы после падения лаунчера | Н×С | run.py пишет pid-файл, при старте предлагает убить прошлый; selfcheck проверяет занятый порт |
| Форма-пульт позволяет выполнить произвольную (в т.ч. разрушительную) команду | С×В | `/api/exec` выполняет только kind=read; мутаторам exec запрещён на мосту; путь мутатора — preview→Apply с CAS-токеном; readonly-конфиг блокирует всё |
| Кривой conf.json вкладки валит сборку панели | С×В | TabManifest изолирует ошибки: сбойный таб скрыт, ошибка в manifest.errors → «Диагностики»; панель продолжает работать |
| Встроенный `php -S` однопоточен — SSE/долгие запросы блокируют остальные | С×В | Лаунчер всегда ставит `PHP_CLI_SERVER_WORKERS=4`; SSE только в v1.5 и с воркерами; тяжёлое — через AJAX-очередь |
| На машине нет PHP ≥ 8.5 | С×С | Цепочка PANEL_PHP → системный → bundled StaticPHP runtime (~3–9 МБ, fetch-runtime.py); selfcheck печатает инструкцию |
| Windows-консоль не UTF-8 (cp1252) → UnicodeEncodeError/кракозябры | В×С | Явный UTF-8 во всех I/O/subprocess; reconfigure stdout; предупреждение selfcheck; Windows-приёмка после [[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] |

## 8. Прогресс и отклонения

- План создан 2026-12-07 (аудит CLI завершён, PR #180–182 влиты). Задачи 1–11 не начаты.
- 2026-12-07, владелец: обогатить план ресёрчем и стратегией портативности/конфига.
  Добавлен §0 (лучшие практики: ES-модули+EventBus, per-item прогресс с bounded
  concurrency, SSE-vs-polling и нюанс однопоточности php -S (PHP_CLI_SERVER_WORKERS),
  прецеденты конфигурации портов), §4.2 (приоритет конфига, схема, probe, auto-port,
  .panel-session.json), цепочка PHP PANEL_PHP→системный→bundled StaticPHP runtime
  (fetch-runtime.py, не в git), правила UTF-8 для Windows-фазы, T1/T9/DoD/риски расширены.
- 2026-12-07, владелец (уточнение архитектуры): правая и нижняя панели — **с табами**
  (D1/D2 закрыты окончательно); введена подсистема drop-in вкладок-плагинов — папка
  `tab.<имя>/` с conf.json (+view.js) на слот, автосборка движком, изоляция ошибок conf,
  вложенные табы/аккордеоны через children; единый AJAX-эндпоинт /api/rpc с общим
  прогресс-баром, параллельными командами и историей; CLI-команды — плагины-дескрипторы
  (JSON). План переработан: §4.1, файловая карта, T3/T7/T8, критерий 6, DoD, риски.
- 2026-12-07, владелец: решены D2 (нижняя панель = живой терминал) и D4 (полный охват
  меню), добавлено D7 — командный пульт: каждая CLI-команда отдельным JSON-дескриптором,
  форма атрибутов в теле аккордеона, выполнение в терминал; layout — левая/правая на всю
  высоту, терминал только между ними; терминал перенесён из v1.5 в v1 (T8/T10); план
  переработан (T3, T8, T10, T11, DoD, риски).
- 2026-12-07, аудит плана перед реализацией: исправлены дефекты редактуры и
  консистентности и расположения (см. §10.1); добавлен §10. Открытым DESIGN-вопросов не осталось:
  D3/D5/D6 приняты по умолчанию с окном возражений до соответствующих приёмок.
- 2026-12-07, решения владельца по структуре (обсуждение дерева файлов): D8 хуки
  (EventBus, `selection.changed`), D9 единый аккордеон (секции = children), D10 top —
  резерв со статическим заголовком (kind=header), D11 тесты панели со 100% покрытием
  кода (§4.3), D12 — все ~130 дескрипторов коммитятся. Нарезка на коммиты — при разборе
  на задачи.
- 2026-12-07, ресёрч по системе (CLI): разобраны AFTER-план web-ui.after.md (инварианты
  adapter — внесены в §1; ui-метаданные FR-3.6; bounded read; next_actions без auto-exec;
  публикация вне скоупа), SHALL-правила окна specs/projects, [[adr-guidance-p15]] (guidance); факты:
  в демо 0/39 типов с `ui` (fallback-палитра), листовых команд 108 по Click-дереву
  (пересчитано), открытые идеи UI не касаются. Внесены D13–D16, счётчики дескрипторов
  исправлены (108, не хардкодится), редактор переведён на patch-ops+save-plan (D14).
- 2026-12-07, решение владельца (дословно: «положи панель рядом со skill-manager и
  анализатором сессий»): проект панели живёт в **`packages/panel/`** —
  рядом с `packages/skill-manager/` и `packages/session-mining/`; всё панельное — в одной
  папке. Пути плана обновлены (59 упоминаний), `todoc_cli` из packages/panel —
  `../../tools/todoc`.
- 2026-12-07, финальный аудит плана перед реализацией: целостность — 66 чекбоксов задач
  (все открыты), D1–D16 все определены, секции 0–11 последовательно, 10.1–10.5 в порядке;
  12 маршрутов реверифицированы прогонами (все ок; `queues read` на несуществующем id —
  честный `queue.not_found`); уточнён реестр флагов окна (per-route: `relations graph`
  имеет `--project`, `relations tree` — нет; `queues read` — да, `queues list` — нет);
  порт 8765 свободен; листовых команд 108. Отклонений нет.
- 2026-12-07, реализация W1 (задача 1): проект `packages/panel/` создан — `run.py`
  (selfcheck, probe/auto-port, spawn `php -S`, PANEL_URL/PANEL_PID, `.panel-session.json`,
  SIGTERM/Ctrl+C, UTF-8 end-to-end), `config.json` (+`project`, D13), PHP-скелет
  (`router.php` с `/api/meta` и статикой, Autoload, Http\Request/Response), каркас
  `index.html` + дизайн-токены §4.4 в `panel.css`, `tests/run.sh`. Отмечены шаги 1–3
  задачи 1; python-гейт D11: 85 тестов, 100% строк и веток run.py (стабы php/CLI,
  интеграция SIGTERM). Примечания: `selfcheck` в песочнице exit 1 — PHP отсутствует,
  деградация честная (§10.3), приёмка шага 4 остаётся на машине владельца; поля
  `todoc_version`/`corpus_digest` в `/api/meta` заполнены `null` до W2 (CliBridge).
- 2026-12-07, **T3.5 — вертикальный аккордеон слотов (доделано честно)**.
  Поправка: в PR #206 шаг 5 был отмечен выполненным преждевременно — слот слева
  оставался плоским списком детей с переходом в центр; владелец вернул его на
  скриншоте с точной формулировкой (клик по пункту → инлайн-спойлер с детьми,
  одновременно открыт один). Теперь: `views/accordion.js` — общий вид
  вкладок-контейнеров ЛЮБОГО слота (children = секции, single-open, ленивый
  контент через `Accordion` `load` — узел или Promise, кэшируется); дети
  kind=list гнездятся «по типам» — секции «Все» + типы из /api/types с
  бейджами-счётчиками (выбор параметра и ключа счётчиков из choices_from
  ребёнка), секция типа лениво монтирует список по типу (поиск/курсор —
  listView, синтетическая вкладка через params[].default); прочие дети
  (types/command) монтируются инлайн своими видами; клик по сущности —
  selection.changed (D8) → Обзор в центре. Движок `engine/accordion.js`
  документирован как API для кастомных видов (README). Верификация: смоук —
  13 закрытых секций, по-типам с бейджами (adr_doc=12), single-open
  (Документы закрывается при открытии Типов документов), инлайн-типы,
  пульт инлайн в секции; **живой boot против preview**: типы (41 строка),
  бейджи реальных типов, список документов инлайн, single-open. run.sh 0
  (85 тестов, static 79/0, css_gate, tab_confs 23/0, descriptors 108/0).
- 2026-12-07, **T3.4 — единый AJAX-диспетчер** (последний крупный хвост
  реализации v1): `assets/js/engine/ajax.js` — worker-pool из 3 воркеров,
  per-item статусы (pending/running/done/failed/cancelled), общий
  прогресс-бар в topbar как производное от per-item (pending/total, отмена
  через AbortController), per-tab/per-slot история (кольцевой буфер 200,
  newest first, `historyFor(scope)`/`activeJobs()`); `flags.allow_parallel:
  false` вкладки сериализует её операции (лок в диспетчере; манифест-скан
  превью научен пропускать flags-объект — PHP assoc-array проходил и так).
  `api.js` переведён на диспетчер (форма результата для видов не изменилась).
  Guidance (P15/ADR-0007): при `ok:false` рендерятся `guidance.items` — hint,
  кликабельные скилы (инлайн `skills read`, сворачивается) и доки
  (`selection.changed` → Обзор, D8); `next_actions` — код-подсказки без
  auto-execution (D16). `renderDiagnostics` принял третий параметр envelope —
  обновлены все 22 сайта в 11 видах. Верификация: jsdom-суит расширен до 13
  сценариев (мутатор+guidance, параллелизм running=2, cancelAll → cancelled,
  история newest first, сериализация вкладки) — SMOKE OK; **живая загрузка
  boot.js против реального preview-сервера** — топбар/аккордеон/центр/обзор
  работают; живой пульт против реального CLI: `docs list --doc-type bogus` →
  `docs.unknown_type` → guidance с реальным скилом `docs/todoc-docs`
  (инлайн-чтение SKILL.md) и доком `doc:state-cli`, next_actions
  `todoc docs list --help` как код. Найдено по ходу: run не сохранялся в job
  (поймано смоуком сразу), история не показывала running (добавлен
  activeJobs()). Гейты: 85 тестов 100/100, static 77/0, descriptors 108/0,
  tab_confs 23/0, sync 0, validate 0, linkcheck 3766/0.
- 2026-12-07, **живой запуск панели в песочнице (без PHP)** и починка
  найденных багов: PHP в песочнице недоступен (apt без root; GitHub-release
  бинари за блокированным redirect-доменом), поэтому поднят preview-сервер
  tools/preview-server.mjs — точное повторение API-контракта router.php +
  Controller на Node без зависимостей против НАСТОЯЩЕГО CLI и датасета
  (продакшн-рантайм остаётся PHP). Суит 18/18: meta (digest), manifest
  (22 вкладки, 0 errors), documents (397, --origin document), document,
  graph term:data-root d2 (5 узлов/4 ребра), inspector (365 упоминаний),
  types ×4 + счётчики, log, diagnostics (validate 0), descriptors 108/38
  групп, exec read по дескриптору, mutator_forbidden, rpc mutate → readonly,
  журнал вызовов. **Найдено и починено три реальных бага**, невидимых в
  стаб-тестах: (1) CliBridge→Cache: замыкание digest отдавало целый конверт
  вместо строки — кэш на реальном CLI был мёртв с W2 (счётчик-тест был бы
  красным на машине владельца); (2) corpus_digest лежит в
  result.datasets[*] (current:true), а не в result — Controller.meta и
  Cache-замыкание читали null; (3) countByType без --limit ловил дефолт 50 —
  счётчики типов считали по первым 50. Дескрипторы получили флаг window
  (команда принимает --project — детект по help, 41/108): пульт exec
  передаёт окно per-command ([[bug-scope-flags-inconsistent]]), PHP execEnvelope так же. Drop-in
  верифицирован на живом сервере: копия conf.json → вкладка появилась;
  сбойный conf → скрыта, ошибка в manifest.errors, панель жива; удаление →
  исчезла (DoD 720 conf-часть; view.js из папки вкладки — остаётся хвостом,
  с ним же DoD 702-вторая-половина и T3.4 ajax-очередь). Отмечены T9 1/1b/2/3
  (пропущенные при W10), DoD конфиг/порт, layout, ноль-зависимостей,
  README/HOME/BUG-030/032.
- 2026-12-07, реализация W10 (задача 9, шаги 1–4): run.py соответствует
  шагу 1 уже с W1 (pathlib без POSIX-предположений, encoding=utf-8 на всех
  I/O и subprocess, reconfigure stdout/stderr, PYTHONIOENCODING потомку,
  поиск CLI tools/todoc → fallback `python -m todoc`) — реверифицировано
  чтением кода; tools/fetch-runtime.py — опциональный скачачик portable PHP
  (static-php-cli prebuilt → pmmp fallback, runtime/<os>-<arch>/php, в git
  не хранится (.gitignore с W1), verify через `php -v`, честный офлайн-путь
  и PHP License в README); README: разделы Портативный PHP (лицензии:
  PHP License + vis-network Apache-2.0/MIT), Безопасность (localhost-only,
  без авторизации, не выставлять наружу; .cache вне датасета/git), Windows
  ([[bug-unicode-encode-error-windows-stdout]], [[bug-cli-returns-windows-paths-with-backslash]] — блокеры приёмки, готовность лаунчера); датасет: секция
  «Веб-панель» в HOME (ссылка на README панели — code-span, валидатор
  ограничен датасетом), абзац в references/agent-contract.md (панель —
  человеческая витрина, агентам CLI). Selfcheck: cli/port/UTF-8 OK,
  отсутствие PHP честно даёт exit 1 (§10.3); зелёный — машина владельца.
  Отмечены шаги 1, 1b, 2, 3 задачи 9 (шаг 4 приёмка — машина владельца,
  кроме выполненной локальной части selfcheck).
- 2026-12-07, реализация W9 (задача 10, шаги 1–5): генератор
  tools/gen-descriptors.py — ход по Click-дереву через `<cmd> --help` (число
  не хардкодится): 108 листовых дескрипторов, один JSON на команду
  (требование владельца), опции с типами text/integer/choice/flag +
  choices_from (--doc-type/--entity-type/--relation-type); мостовые опции
  (--root/--output/--project/--log-*/--session-id…) в форму не попадают —
  их ставит мост; классификация kind: маркеры записи + наличие --apply/--ack
  (review-first CLI: 56 read / 52 mutate; seed-описания — docstring,
  кураторство по-русски вручную, отмечено в README). Маршруты: /api/descriptors
  (реестр по группам), /api/descriptor?id, POST /api/exec {id,args} — только
  kind=read, mutate → panel.mutator_forbidden 403 с подсказкой preview→Apply
  (D14) + защитный guard на --apply/--ack в args; exec без окна (честно).
  Пульт views/command.js: вертикальный аккордеон команд (общий D9, одна
  раскрыта), ленивая форма по дескриптору при раскрытии, фильтр группы+поиск,
  результат pretty JSON в теле + строка/JSON в терминал (terminal.append);
  терминал подсвечивает JSON-блоки. Вкладка left.entities/Команды (kind=
  command). Гейт tests/python/descriptor_gate.py (валидность, id==argv-join,
  slug-файл, уникальность, отсутствие мостовых опций, число не хардкодится)
  подключён в run.sh. Тесты: command_cases (реестр/дескриптор/exec read/
  mutate-отказ/guard); статический гейт 77/0; jsdom-smoke W9-сценарий зелёный.
  Отмечены шаги 1–5 задачи 10 (приёмка шага 6 — машина владельца).
- 2026-12-07, реализация W8 (задача 8, шаги 1–3): **починен пробел интеграции
  W2–W7** — router.php оставался W1-скелетом с жёстким /api/meta, Controller
  не был подключён (все новые маршруты не работали бы в реальном сервере);
  теперь router строит CliBridge(+Cache в .cache панели, gitignored) и
  TabManifest из config.json+env PANEL_* (приоритет §4.2) и пропускает через
  Controller всё /api/*; статика и 404 сохранены. Кольцевой журнал вызовов:
  CliBridge::exec — единая точка (успех и PanelException) → JSONL
  .cache/panel/calls.jsonl {at, argv, window, duration_ms, ok, error?,
  diagnostic_codes?, envelope ≤6КБ}; файл ужимается до 200 при >250;
  GET /api/calls — последние 200, новые сверху. GET /api/diagnostics —
  validate --all (без окна, cache:false) + stale (с окном) + manifest.errors;
  диагностики — ДАННЫЕ конверта (ok:true), не отказ. Нижний слот — таб-
  контейнер (3 таба), грид: bottom только между сайдбарами («. bottom .»).
  output.js: таблица вызовов, фильтр «только ошибки», раскрытие конверта;
  diagnostics.js: чипы validate/stale/вкладки, строки кликабельны →
  setSelection doc:<путь> (CLI принимает id-или-путь); terminal.js: input с
  историей ↑/↓, приём action.suggested из инспектора (подстановка БЕЗ
  исполнения — честная заметка v1.5) и terminal.append (пульт W9). Тесты:
  output_cases (журнал JSONL/кольцо/ошибки, calls/diagnostics, manifest
  errors); статический гейт 73/0; jsdom-smoke W8-сценарий зелёный. Отмечены
  шаги 1–3 задачи 8 (приёмка шага 4 — машина владельца).
- 2026-12-07, реализация W7 (задача 7, шаги 1–3): правый слот — таб-контейнер
  движка (slot-tabs: мини-таббар + body, состояние активного таба в registry,
  перерисовка на selection.changed — инспектор следует за выбором); новый таб
  правой панели добавляется drop-in папкой (движок уже это делает — W3).
  GET /api/inspector?id — агрегат 3 вызовов с кэшем моста по digest (шаг 2):
  docs read --fields без text (мета/теги/путь/hash — дёшево), relations graph
  --depth 1 (упоминания: type/via mention, GT-сценарий code/application/interop;
  соседи — остальные связи), stale --path (дрейф пути, path берётся из docs
  read); next_actions собираются со всех конвертов. inspector.js: секции
  Упоминания/Соседи/Дрейф/Дальше; клик по упоминанию/соседу → selection
  (D8); next_action клик — подсветка + emit action.suggested, БЕЗ
  auto-execution (D16; терминал W8 подставит команду). Тесты: inspector_cases
  (агрегат, GT-упоминание, сосед, дрейф, next_actions, param_required);
  статический гейт 67/0; jsdom-smoke W7-сценарий зелёный. Отмечены шаги 1–3
  задачи 7 (приёмка шага 4 — машина владельца).
- 2026-12-07, реализация W6 (задача 6, шаги 1–2): маршруты /api/log (—path/—kind/
  limit/cursor, БЕЗ —project по [[bug-scope-flags-inconsistent]]), /api/show?path&rev (REV позиционный,
  без rev — текущее), /api/diff?path&rev_a[&rev_b] (без rev_b — с текущим) —
  все три без окна (эмпирика [[bug-scope-flags-inconsistent]]); revert — op вкладки center.history через
  /api/rpc (мутатор С окном — у revert есть --project). Позиционные аргументы
  rpc: params {'_': [rev]} → buildOpArgv append verbatim в конец argv (Click
  заполняет слот [REV] независимо от позиции). history.js: лента log
  (rev/kind/actor/at/basis, раскрытие события → show контент ревизии в pre +
  diff с текущим + revert-bar), A/B селекторы ревизий → diff (пустое B — с
  текущим), revert: preview с --if-hash из selection.hash (CAS), [[bug-next-actions-drop-project-scope]] —
  range_conflict в warning → КРУПНОЕ предупреждение с рамкой + кнопка Apply с
  danger-классом (явное подтверждение), apply = plan apply (токен), после
  apply — setSelection того же id → перечитывание вкладок (шаг 2 T6). Лента
  без выбора пути — глобальная (честная подпись). **Найден и починен латентный
  баг php-тестов:** стаб CLI не имел режима echo — тесты bridge/controller
  ожидали meta.argv, которого стаб не отдавал (упали бы на машине владельца);
  добавлен явный STUB_MODE=echo с meta.argv. selection теперь несёт path/hash
  (list rows). Тесты: history_cases (argv log/show/diff, позиционные, окна,
  rpc revert с '_'); статический гейт 66/0; jsdom-smoke W6-сценарий зелёный.
  Отмечены шаги 1–2 задачи 6 (приёмка шага 3 — машина владельца).
- 2026-12-07, реализация W5 (задача 5, шаги 1–3): вендор vis-network 9.1.9
  (npm-тарбол registry.npmjs.org, UMD standalone dist/vis-network.min.js 476 КБ,
  dual-лицензия Apache-2.0/MIT — vis-network.LICENSE + README); CLI-факты:
  relations graph → {nodes: строки-id, edges: {type_id, from, to, via,
  provenance}}; doc:home depth 2 = 456 узлов / 1000 рёбер (лимит по умолчанию).
  GET /api/relations/graph?from&depth (clamp 1–3): строки-узлы → vis-узлы
  (label ≤34, kind по префиксу id doc:/rec:/term:/folder:/.md, корень dot с
  рамкой), рёбра → vis-рёбра (label=type_id, цвет); D15: ui.color/ui.icon
  дескриптора relation_type перекрывают палитру (types list с кэшем моста),
  иначе стабильная 10-цветная палитра sha1(seed); лимит 300 узлов — обрезка,
  фильтр рёбер по оставшимся узлам, честное предупреждение «сузьте фильтр или
  уменьшите глубину» (шаг 4 T5); мусорные рёбра без to отбрасываются; relación
  types собираются для фильтра UI. Вид graph.js: контролы (глубина select 1–3,
  направление оба/исходящие/входящие — client-side по от/к from), чекбоксы
  relation_type со свотчами цвета, клик по узлу/ребру → selection.changed (D8),
  зум/драг штатные; canvas недоступен (jsdom/старый браузер) → честный
  fallback-список связей с теми же фильтрами. Тесты: graph_cases (конверт,
  kind/palette, ui-override, clamp, 300-лимит) — статический гейт 63/0;
  jsdom-smoke W5-сценарий зелёный. Отмечены шаги 1–3 задачи 5 (приёмка шага 4 —
  машина владельца).
- 2026-12-07, реализация W4 (задача 4, шаги 1–4): выбор сущности — модуль
  selection.js (клиентский хук selection.changed, D8); выбор открывает «Обзор» в
  центре, повторный выбор — обновление контента; после apply редактор перечитывает
  себя на месте (без переключения на обзор). Вид «Обзор» (overview.js): docs read
  --budget 2000 --fields <whitelist-с-text> (D16 — честный truncated + кнопка
  «показать целиком» перечитывает без бюджета), markdown-lite (заголовки/списки/
  код/wiki-ссылки двойными скобками/инлайн-код/жирный), связи и mentions кликабельны (→selection),
  toc из headings; записи — JSON.pretty. Вид «Редактор» (editor.js, D14): textarea
  с полным текстом, LCS-дифф → patch-ops ({line,text,expect}/insert_after/delete,
  >60% изменений или >4000 строк — replace_section по первому заголовку);
  round-trip верифицирован реальным CLI (3 ops → docs edit --patch-file --preview
  ok, diff совпал); preview через rpc patch → сервер пишет патч во temp вне
  датасета и подставляет --patch-file (путь от клиента всегда отбрасывается),
  --if-hash от read.hash (CAS), конверт preview с panel.token → Apply =
  plan apply (мост); write.hash_mismatch/plan.dataset_mismatch → подсказка
  пересоздать preview; теги — отдельная форма (tags set --mode replace).
  Записи: поля → {metadata:[{op:set|remove,field,value}]} через records edit.
  Read-only причины честно: panel readonly, generated:true, work_queue
  (queue.semantic_write_required), core без фокуса, references//code/.
  Центр: таб-бар (Обзор/Редактор/Граф/История, underline активной), выбор списка
  в левом слоте открывает его view в центре; новый вид списка (ленивый, поиск
  Enter, курсор «Ещё») и вид «типы» (списки ×4 + счётчики). TabManifest
  пропускает entity-поле conf (doc|record) — список знает, что выбирает.
  Тесты: jsdom-smoke полного сценария (список → выбор → обзор → редактор
  preview→apply→re-read → read-only work_queue); controller_cases + writePatchFile
  (патч во temp, удаление после, не-trust клиентского пути); static gate 59/0.
  Отмечены шаги 1–4 задачи 4 (приёмка шага 5 — машина владельца, браузер).
- 2026-12-07, реализация W3 (задача 3, шаги 1–3): `TabManifest` — скан
  tabs/<слот>/tab.*/conf.json (дети — вложенные папки tab.*, не массив в conf —
  §4.1 «вкладка = папка»), валидация, сортировка по order, изоляция ошибок
  (manifest.errors), findNode для rpc; `Controller` — реестр маршрутов с per-route
  окном (D13): /api/manifest, /api/types (×4 + --cursor + счётчики по типам через
  группировку docs list --origin document / records list), /api/projects,
  /api/documents|document|records|record (limit/cursor/--origin document),
  единый POST /api/rpc {tab,op,params,token} — read-операции по conf вкладки и
  двухфазные мутации через мост (preview → panel.token → apply). Фронтенд —
  ES-модули (имена отличаются от плановых slots.js/builtins.js по сути движка:
  engine/tabs.js — реестр, engine/accordion.js — общий аккордеон D9,
  layout/topbar.js — заголовок D10 + попап окна проектов D13, layout/boot.js —
  сборка слотов, views/fallback.js — честная заглушка D15; вид по kind =
  ленивый import views/<kind>.js). IDE-лейаут 5 слотов в index.html + css.
  Стартовые вкладки: 22 conf.json (top.header, left.entities + 12 детей
  Документы/Записи/4×Типы/Флоу/Очереди/Скилы/Журнал/Диагностики/Теги,
  center: обзор/редактор/граф/история, right.inspector, bottom: вывод/
  диагностики/терминал). Тесты: manifest_cases + controller_cases (17 тестов);
  статический гейт 58 деклараций 0 пропусков; новый tab_confs_gate.py —
  файловая половина контракта вкладок в песочнице; **jsdom-smoke** — реальный
  boot.js против mock-API из реальных tabs/: поймал и починил 2 бага
  (BASE в api.js резолвился в /assets/ → /assets/api/* 404 — заменён на
  абсолютный /api; bottom-слот не рендерился) и доделан fallback
  (ERR_MODULE_NOT_FOUND в node/jsdom). Тодoc_version в meta остаётся null —
  план шага 4 W2. Отмечены шаги 1, 2, 3 задачи 3.
- 2026-12-07, реализация W2 (задача 2): `CliBridge` — proc_open argv-массивом без shell,
  таймаут через stream_set_timeout (cli.timeout), guard `meta.command` только на ok:true
  (анти-BUG-086; usage-ошибки с обобщённым command проходят), не-JSON → cli.unparseable
  с фрагментом, ok:false — сквозь с `panel.exit_code`; окно D13 — флаги по opts
  (реестр маршрутов — в контроллере W3), `TODOC_SESSION_ID=panel`, exit-коды в panel-блоке;
  `python -m todoc` — cwd ищется вверх по маркеру tools/todoc + PYTHONPATH (все три пакета);
  readonly — panel.readonly до exec; кэш `Cache` — key=sha1(root|digest|argv), digest
  через `index status` с файловым мемо по mtime CURRENT.json (переживает мутации),
  мутации минуют кэш и сбрасывают его; two-phase мутации D14: `mutatePreview` с
  `--save-plan` во temp вне датасета + одноразовый `panel.token` → `mutateApply` через
  `plan apply --plan-file` (CAS бесплатно, файл плана удаляется, кэш сбрасывается).
  `PanelException` — {code,message,status,hint}. Тесты: мини-раннер `tests/php/run.php`
  без composer + Reflection-гейт 100% классов/методов (cases: exception/bridge/cache/http);
  php-тесты исполняются на машине владельца (в песочнице PHP нет — §10.3); **статический
  гейт** `tests/python/static_php_gate.py` — 32 декларации, 0 непокрытых — зелёный здесь.
  Отмечены шаги 1, 2, 2b, 3 задачи 2 (шаг 4 — приёмка Controller в W3).
- 2026-12-08, **W11 — цикл аудита по заявке владельца** (3 скриншота: «размеры панелей
  должны меняться», «часть пунктов не работает», «редактор не редактирует, граф не
  работает»). Пройден весь план (§12 — таблица «отмечено vs сделано»); найдены и
  починены 4 реальных дефекта: (1) ресайз панелей отсутствовал как фича —
  `layout/split.js`: 3 хэндла (left/center/right, bottom), pointer capture, инлайн
  `grid-template` у `.ide` (4 трека — инвариант css_gate сохранён), min 160/180px,
  bottom ≤55%, сохранение в `localStorage.panel.splits.v1`, CSS в panel.css;
  (2) редактор: CLI не принимает `--if-hash` вместе с `--save-plan` (usage.error) —
  CAS перенесён на панель: контроллер изымает `--if-hash` из params, мост сверяет хэш
  (`docs/records read`) на preview и на apply, `panel.hash_mismatch` 409; плюс
  `plan apply` возвращает meta.command повторённой команды, а мост требовал «plan
  apply» → **apply мутаций никогда не работал против живого CLI** (panel.mismatch 502)
  — expectedCommand теперь план-aware (обе реализации, PHP и preview-зеркало); плюс
  патч-файл удалялся после preview, а сохранённый план повторяет argv с
  `--patch-file` — патч живёт до apply, удаляется в mutateApply/при сбое preview;
  полный цикл верифицирован живьём (preview→apply→файл изменился→delete-op→откат);
  (3) граф: вендор vis-network **отсутствовал** (import 404 → вечный табличный
  fallback) — вендорен `vis-network@10.1.5` ESM (самодостаточный бандл, лицензия и
  происхождение в vendor/README.md), graph.js импортирует неймспейс; rpc
  `center.graph` живьём 89 узлов/100 рёбер; (4) 7 плейсхолдер-пунктов аккордеона
  (flows/queues/skills/tags/log/diagnostics) заменены реальными rpc-видами —
  skills: дерево по секциям с инлайн `skills read`; flows: записи agent_flow +
  `flows step`; queues: честная пустота demo; tags: счётчики + подсказка в терминал
  (D16); log/diagnostics переиспользуют готовые kinds; next_actions в инспекторе
  с argv-формой показываются читаемо (не raw JSON). Кэш статики — no-cache
  (ранее в этом цикле): «мёртвый» UI на скриншотах владельца = старый JS из кэша.
  Гейты: run.py зелёный; smokes 16 шагов (+ресайзеры, +новые секции);
  php-тест CAS — на машине владельца (в песочнице PHP нет).
- Отклонений нет.

- 2026-12-16, аудит на PHP 8.5 + реальном браузере: панель в master не работала (синтаксическая
  ошибка `Controller.php` → 500 на всех `/api/*`; левое меню пустое; apply падал
  `panel.token_unknown`). Найдено и починено 14+ дефектов интеграции PHP/JS/CLI, см. §13.
  После починки: `packages/panel/tests/run.sh` зелёный (Python 100% coverage, PHP 248 ok,
  Reflection 89/89), браузерный сценарий на копии demo идёт end-to-end, `validate` 0.

## 9. Открытые DESIGN-вопросы (обсуждение с владельцем)

- **D1 Правая панель.** ✅ Решено (владелец, 2026-12-07): правая панель — **с табами**
  (на всю высоту); первый таб — инспектор выбранной сущности (упоминания/связи/теги/
  дрейф/next_actions); альтернатива-кандидат (WYSIWYG-предпросмотр markdown) — отдельным
  drop-in табом позже, без изменения движка.
- **D2 Нижняя панель.** ✅ Решено (владелец, 2026-12-07, уточнение): нижняя панель тоже
  **с табами** — «Вывод» (argv→статус→диагностики всех вызовов панели), «Диагностики»
  (validate/stale, клик → открыть сущность), «Терминал» (вывод пульта T10 с подсветкой
  JSON/MD и историей; свободный read-only ввод команд — v1.5); занимает расстояние
  между левой и правой панелями.
- **D3 Граф-либа.** ✅ Принято по умолчанию (2026-12-07, возражений нет): vis-network
  (один файл, простое API, достаточно для ≤200 узлов), адаптер оставляет замену на
  cytoscape дешёвой; финальное подтверждение — при приёмке T5.
- **D4 Полный охват левого меню.** ✅ Решено (владелец, 2026-12-07): все сущности +
  сервисные секции + раздел «Команды» (D7) — динамический реестр, ничего не хардкодим.
- **D5 Доступ.** ✅ Принято по умолчанию (2026-12-07, возражений нет): только 127.0.0.1,
  без авторизации; порт 8765 по умолчанию, конфигурируемый.
- **D6 Правка записей.** ✅ Принято по умолчанию (2026-12-07, возражений нет):
  патч-режим (как `records edit`) вместо свободного JSON-редактирования — безопаснее
  при схемах entity.
- **D7 Командный пульт.** ✅ Решено (владелец, 2026-12-07): каждая CLI-команда описана
  отдельным JSON-файлом-дескриптором (понятный заголовок, описание, описание атрибутов);
  в левом аккордеоне вертикальная секция «Команды» с одной развернутой вкладкой; клик по
  команде → форма атрибутов в теле вкладки; «Выполнить» → результат в нижнем терминале:
  JSON — форматированный, MD — отрендеренный с подсветкой; история команд скроллится и
  навигируется стрелками; всё на AJAX. Безопасность: мутаторам прямой exec запрещён —
  только preview→Apply с CAS-токеном (риск-строка в §7).

- **D8 Хуки выбора.** ✅ Решено (владелец, 2026-12-07): система хуков (EventBus) —
  движок передаёт вкладкам `ctx.hooks`; выбор элемента в левой/правой панели публикует
  `selection.changed`, вкладка реагирует, не зная о панели-источнике; набор событий и
  контракт — §4.1.
- **D9 Аккордеон.** ✅ Решено (владелец, 2026-12-07): аккордеон — единый общий
  builtin-компонент (`views/accordion.js`); секции — children-вкладки контейнера
  (декларативно); один код для левой панели, секции «Команды» (T10) и любых drop-in
  аккордеонов.
- **D10 Слот top.** ✅ Решено (владелец, 2026-12-07): пока резерв — та же плагинная
  логика (папка `tab.*` → manifest); один таб `top/tab.header` (kind=header) —
  статический заголовок панели.
- **D11 Тесты панели.** ✅ Решено (владелец, 2026-12-07): полное покрытие — **100% кода
  панели**: Python (unittest + coverage.py, 100% строк/веток) и PHP (мини-раннер без
  composer, Reflection-гейт 100% деклараций, line-100% при доступном phpdbg/pcov) — §4.3.
- **D12 Дескрипторы в git.** ✅ Решено (владелец, 2026-12-07): все JSON-дескрипторы
  коммитятся (генератор — сид, описания кураторством вручную; число — по факту Click-дерева,
  108 листовых на 2026-12-07, не хардкодится).

- **D13 Окно проектов.** ✅ Решено (владелец, 2026-12-07; ресёрч: specs/projects SHALL,
  agent-contract «Старт сессии»): панель уважает окно мульти-проектного датасета. Фокус —
  селектор топбара (по умолчанию из config.project/TODOC_PROJECT); режим «все проекты» —
  только чтение (мост блокирует запись). CliBridge добавляет флаги окна только командам,
  у которых они есть (перечень в T2/2b; у `validate --all`, `types list`, `tags list`,
  `plan portfolio` флагов нет — [[bug-scope-flags-inconsistent]]); выдачи с `result.groups` рендерятся по проектам;
  закрытые проекты не читаются (`project.out_of_scope`); `core` — только с явным фокусом.
- **D14 Сохранение редактора.** ✅ Решено (ресёрч, 2026-12-07): полного «записать контент»
  у CLI нет (и не нужно — P6/P11): save = дифф → patch-ops `docs edit --patch-file`
  (строки с `expect`, `insert_after`, `replace_section`); записи — metadata-патч
  `records edit`; создание — `docs new`/`records create`. Двухфазность — через
  `--save-plan` (вне датасета) → `plan apply --plan-file` (применяется ровно показанное,
  CAS бесплатно, [[design-q-review-first-cost]]/вариант «б»); токен панели = путь к сохранённому плану.
- **D15 `ui`-метаданные типов.** ✅ Решено (ресёрч 2026-12-07: AFTER web-ui FR-3.6;
  в демо 0/39 типов с `ui`): `/api/types` прокидывает `ui` (цвет/иконка/вид) из
  дескрипторов, когда поле задано; builtins (граф, аккордеон, бейджи) используют их,
  иначе встроенную палитру по id типа. Задание `ui` — дело типов (данные, versioned),
  не админки панели.
- **D16 Рендер-политика (P15/AFTER).** ✅ Решено (ресёрч 2026-12-07): `next_actions` —
  только кликабельные подсказки (заполняют форму/терминал пульта), без auto-execution;
  чтения по умолчанию bounded (`--budget`), полное чтение — явно; `guidance.items` при
  ошибках рендерится с кликабельными ссылками ([[adr-guidance-p15]]); exit-коды CLI маппятся на
  поведение UI (2 — ошибка вызова, 3 — данные, 4 — сменить окно, 5 — пересоздать preview,
  6 — предложить `index rebuild --apply`).

## 10. Аудит готовности к реализации (2026-12-07)

### 10.1. Найденные и исправленные дефекты плана

1. **Стек-абзац** — несбалансированные скобки после вставки про bundled PHP (редактура) — исправлено.
2. **Спека** — дублирующая ссылка «контракт конверта» на тот же 03-cli-reference.md — объединено.
3. **`proc_open/escapeshellarg`** — escapeshellarg избыточен при argv-массиве без shell — уточнено.
4. **T3** — `Controller.php` нигде не создавался (только Modify) — теперь Create в T3.
5. **T4** — `layout/tabs.js` противоречил §4.1 (табы центра рендерит движок slots.js); `api.js`
   помечена Create при создании в T3 — T4 теперь Create только views, Modify api.js.
6. **T8/T10** — terminal.js создавался дважды (layout/terminal.js в T10 и views/terminal.js в
   T8) — единый `views/terminal.js` (T8 Create, T10 Modify); `layout/accordion.js` из T10
   заменён на `views/accordion.js` (аккордеон — builtin-вид).
7. **API-контракты** — REST-мутации (document.save/record.save/mutate.preview/revert)
   противоречили единой точке `/api/rpc` — мутации гармонизированы как ops вкладок
   (preview→apply с одноразовым токеном в `panel.token`, CAS из сохранённого preview).
8. **DoD** — «задачи 1–9» при задачах 1–10 в v1 — исправлено на 1–10 (T11 — v1.5).
9. **T5** — vis-network: в песочнице сеть разрешена только к npmjs — vendor из npm-тарбола.
10. **Расположение** — план был создан на устаревшем пути `demo/plan/` (до-реструктуризационная
   схема корпуса, после merge #183 все документы живут в `demo/projects/<project>/`); перемещён
   в `demo/projects/todoc/plan/`, относительные ссылки и prose-пути (HOME, справочник CLI,
   agent-contract) обновлены — иначе `layout.outside_projects` и 3 битых ссылки.

### 10.2. Верификация маршрутов по реальному CLI (прогоны 2026-12-07)

Каждому запланированному маршруту соответствует проверенная команда (все ok:true на demo):
`docs read --id --fields` · `relations graph --from --depth` · `log --path` · `show --path` ·
`diff --path` · `docs flow render --id` · `types list --kind` · `queues read --id` (честный
`queue.not_found` на отсутствующем) · `skills tree` · `stale` · `validate --all` ·
`index status` (corpus_digest для кэша). Гвард [[bug-migrate-flat-term-schema-glossary-path]] (сверка `meta.command`) подтверждён
аудитом CLI; CAS-механика preview→apply подтверждена ([[bug-skills-tree-project-layers-depth]] карта, GT-батарея).

### 10.3. Матрица среды реализации (эта песочница)

| Компонент | Состояние | Следствие для плана |
|---|---|---|
| Python 3.11.2 | ✅ есть | run.py/selfcheck реализуемы и тестируемы здесь |
| PHP 8.5 CLI | ❌ отсутствует (`php: command not found`) | PHP-часть пишется по плану; приёмка в браузере — на машине владельца (WSL/PHP) либо после появления runtime; самопроверка деградирует честно («PHP не найден — как добавить») |
| Сеть: dl.static-php.dev | ❌ вне allowlist | fetch-runtime.py не проверяем в песочнице (код пишется, выполнение — вне); bundled-режим помечен «не проверен здесь» |
| Сеть: registry.npmjs.org | ✅ доступен | vis-network vendor из npm-тарбола реализуем в песочнице (T5 шаг 1) |
| Порт 8765 | ✅ свободен | probe/auto-port тестируемы на Python-уровне до появления PHP |
| Гейты датасета | ✅ validate 0, linkcheck 1832/0 | План не ломает корпус; packages/panel/ не влияет на гейты |

**Стратегия по PHP-пробелу:** задачи T1–T10 выполняются полноценно (все файлы, дескрипторы,
движок, вкладки); шаги приёмки, требующие живого `php -S`, выполняются частично через
Python-эмуляцию? — нет: честно помечаются в §8 «ожидает PHP» и выполняются владельцем
(WSL: `apt install php-cli` или StaticPHP runtime). Код моста Router/CliBridge проверяется
владельцем тем же чек-листом приёмки. Это зафиксированное отклонение среды, не плана.

### 10.4. Порядок реализации (подтверждён)

T1 (каркас+лаунчер+selfcheck) → T2 (CliBridge/Cache) → T3 (движок вкладок+аккордеон,
drop-in приёмка) → T4 (обзор/редактор, CAS) → T5 (граф, vis-network из npm) → T6 (история)
→ T7 (правые табы) → T8 (нижние табы) → T10 (пульт+дескрипторы) → T9 (портативность+README,
fetch-runtime) → T11 (v1.5). Каждый шаг — коммит с отмеченным чекбоксом; гейты датасета в
каждом коммите.

### 10.5. Вердикт

План готов к реализации: внутренние противоречия устранены, маршруты верифицированы по
CLI, DESIGN-вопросов не осталось (D1–D7 решены/приняты), среда зафиксирована с честной
стратегией по PHP-пробелу. Старт — T1, первый неотмеченный чекбокс.

## 11. Пакеты работ и границы PR (п.6, делегировано владельцем 2026-12-07)

Каждый пакет — один PR (commit → push → `gh pr merge --merge` → ff-sync ветки из master),
внутри PR отмечаются чекбоксы соответствующей задачи §5. Порядок подтверждает §10.4.

| Пакет | Задача | Состав | Критерий приёмки пакета |
|---|---|---|---|
| W1 | T1 | `run.py` (selfcheck/probe/сессия), `config.json` (+`project`), router.php-скелет, Autoload, Http/, заглушка index.html + базовые токены §4.4, python-тесты лаунчера | `--selfcheck` честный отчёт (в песочнице: «PHP не найден — как добавить»), probe/auto-port тестируются |
| W2 | T2 | CliBridge (argv, таймаут, guard `meta.command`, окно D13, `TODOC_SESSION_ID=panel`, exit-маппинг), Cache, PanelException; стаб-CLI для тестов | php-раннер с Reflection-гейтом зелёный на машине владельца; python-статический гейт зелёный здесь |
| W3 | T3 | TabManifest, Controller (manifest/rpc/meta/types), engine (manifest/slots/ajax/builtins), topbar (селектор проекта D13, прогресс), accordion (D9), `tabs/` стартовые папки, `tab.header` (D10) | drop-in приёмка шага 6 T3; «все doc_type из types list»; layout по D1/D2 |
| W4 | T4 | overview.js, editor.js (D14: patch-ops + `--save-plan`→`plan apply`), bounded read (D16), readonly-виды | сквозной сценарий §1.3 в браузере; CAS-конфликт честен |
| W5 | T5 | vendor vis-network (npm-тарбол), graph.js, `/api/relations/graph`, цвета из `ui`/палитры (D15), лимит ≤300 | приёмка шага 4 T5; 60fps на 300 узлах |
| W6 | T6 | history.js (log/show/diff/revert через rpc-ops), предупреждения [[bug-move-rewrites-source-provenance]], [[bug-next-actions-drop-project-scope]] | откат возвращает байты (sha256 через `show`) |
| W7 | T7 | inspector.js + `tab.inspector`, агрегат `/api/inspector`, drop-in демо второй правой вкладки | GT-сценарий `term:data-root`; next_actions не исполняются сами |
| W8 | T8 | output.js/diagnostics.js/terminal.js, кольцевой журнал `panel.calls`, manifest.errors в «Диагностиках» | CAS-конфликт виден во «Выводе»; нижняя панель между левой и правой |
| W9 | T10 | gen-descriptors.py + 111 дескрипторов на 2026-12-18 (108 на 2026-12-07; курирование описаний), command.js, `/api/exec` (только read), секция «Команды» аккордеона, терминал с подсветкой и историей | приёмка шага 6 T10; `panel.mutator_forbidden` на мутаторе |
| W10 | T9 | портативность run.py, fetch-runtime.py, README, HOME + agent-contract, smoke.sh | selfcheck зелёный; linkcheck с новыми ссылками HOME; DoD финальный прогон |

**Гейты каждого PR:** `validate --root demo --all` = 0; `tools/linkcheck.py` broken 0;
python-тесты панели зелёные; pytest/coverage репозитория не тронуты (панель в `packages/panel/`).
**Финал (после W10):** DoD §6 целиком, скриншот-прогон §4.4, запись в §8.
## 12. Аудит реализации по заявке владельца (2026-12-08)

Владелец: «пройдись по плану, сделай аудит, убедись что всё реализовано». Аудит — по
каждому пакету §11: что отмечено done, что реально сделано, что починено этим циклом.

| Пункт | Пакет/задача | Отмечено | Реально | Аудит и починка этого цикла |
|---|---|---|---|---|
| A1 | W1 лаунчер/скелет (T1) | done | да | `run.py` selfcheck/probe/сессия работают; в песочнице честная деградация без PHP (§10.3) |
| A2 | W2 мост/кэш (T2) | done | да | php-тесты — на машине владельца; статический гейт 81 декларация зелёный |
| A3 | W3 вкладки/аккордеон (T3) | done | да | 23 вкладки, top/left/center/right/bottom; T3.4 ajax — реально (прогресс/история/отмена); T3.5 аккордеон — в #206 отмечен преждевременно, доделан в #212 (поправка честная) |
| A4 | W4 обзор/редактор (T4) | done | **нет — 3 бага** | apply мутаций против живого CLI падал: (а) CLI не принимает `--if-hash` с `--save-plan` → CAS на панель (`panel.hash_mismatch`); (б) мост требовал meta.command «plan apply», а план возвращает повторённую команду → panel.mismatch 502 — **редактор не мог сохранить**; (в) патч-файл умирал до apply. Починено, полный цикл живьём (сохранение + delete-ops + откат) |
| A5 | W5 граф (T5) | done | **нет — вендор** | `vendor/vis-network.min.js` не существовал — import 404, вечный fallback. Вендорен vis-network@10.1.5 ESM; rpc живьём 89 узлов/100 рёбер; фильтры/глубина работают |
| A6 | W6 история (T6) | done | да | лента/show/diff/revert; [[bug-next-actions-drop-project-scope]] предупреждение; выбор сущности фильтрует |
| A7 | W7 инспектор (T7) | done | да | next_actions честные (emit, без авто-исполнения — D16); argv-форма теперь читаемая |
| A8 | W8 вывод/диагностики/терминал (T8) | done | да | кольцевой журнал panel.calls, manifest.errors, fresh-статусы (PR #211) |
| A9 | W9 дескрипторы/команды (T10) | done | да | 108 дескрипторов на 2026-12-08 (111 на 2026-12-18), форма в аккордеоне, терминал с историей |
| A10 | W10 портативность (T9) | done | да | fetch-runtime не в git; linkcheck 3844/0 |
| A11 | W3 left-плейсхолдеры | **не было в §5** | плейсхолдеры | 7 пунктов (flows/queues/skills/tags/log/diagnostics) были «в разработке» — теперь реальные rpc-виды (§8, W11) |
| A12 | ресайз панелей | **не было в §5** | отсутствовал | перетаскивание за кромки любых панелей — split.js (§8, W11); просьба владельца закрыта |
| A13 | статика/кэш браузера | — | stale-UI | `Cache-Control: no-cache` на статику (PHP + preview); владельцу — Ctrl+F5 |

**Вывод:** заявки владельца закрыты; расхождения «отмечено vs сделано» — A4/A5 (найдены
и починены этим циклом), A11/A12 (не были запланированы — добавлены W11). Приёмки
на машине владельца (§10.3) остаются: php-тесты, скриншот-прогон, редактор в браузере.

## 13. Аудит 2026-12-16: реальный запуск на PHP 8.5 и в браузере

Аудит по заявке владельца («что сделано, что нет по коду; поднять панель, посмотреть в
браузере; доработать план»). Среда: PHP 8.5.13 CLI (появился, в отличие от песочницы
2026-12-07), Python 3.11.2, браузер Chromium через playwright-cli. Проверялись не только
чекбоксы, но и реальные ответы `/api/*`, консоль браузера и полный цикл мутации на копии
`demo` (оригинал не менялся).

### 13.1. Найдено и починено (W12)

| # | Дефект в master | Проявление | Починка |
|---|---|---|---|
| B1 | `Controller.php:774` — `throw;` (нет rethrow в PHP) | PHP Parse error: **500 на всех `/api/*`**, панель открывалась пустой | `catch (PanelException $e) { … throw $e; }` |
| B2 | `tests/php/cases/history_cases.php:64` — неэкранированные кавычки в имени теста | PHP-раннер вообще не запускался (parse error) | Корректное экранирование |
| B3 | Python-тесты ждали `/home/user/todoc` и отсутствие PHP | 5 падений на машине владельца | `DEMO_ROOT` от `__file__`; `test_php_missing` мокает `shutil.which` |
| B4 | `run.py` передавал относительный `--root demo` в `php -S` (cwd = `server/`) | Все CLI-вызовы: `config.missing_dataset`, пустые types/списки | Абсолютный `root` в `resolve_config` |
| B5 | `TabManifest::collectChildren($dir)` подставлял путь как слот | Все 13 дочерних вкладок слева отброшены (`manifest.errors`), левое меню пустое | Передаётся имя слота |
| B6 | Токен preview→apply хранился в памяти объекта `CliBridge` | В реальном PHP каждый запрос — новый объект → **`panel.token_unknown` на Apply** (работало только в Node preview-сервере) | Токен и параметры мутации — файл `.cache/mutations/<token>.json` (одноразовый) |
| B7 | `revert` не поддерживает `--save-plan` | История → откат: `usage.error: No such option '--save-plan'` | Для revert preview — нативный вызов без `--apply` (`current_hash`), apply — `--apply --if-hash current_hash`; токен тот же файловый |
| B8 | `CliBridge::expectedCommand()` считал позиционные REV/PATH частью команды | `show`/`diff`/`revert`/`explain-path` отклонялись как `cli.unparseable` | Позиционные команды сверяются по имени; добавлен `GET /api/resolve?path` (explain-path) для клика по узлу графа |
| B9 | Кэш-хит возвращал `panel.cache=miss` (array-union сохранял старое значение) | UI/диагностика не видели hit | Явная установка `cache=hit`; проверено: повторный запрос ~2 мс |
| B10 | Граф ходил в `rpc center.graph` (сырой конверт CLI) вместо `/api/relations/graph` | Узлы-строки/без палитры; `network.focus` сыпал ошибками в консоль | Переход на `/api/relations/graph`, убран лишний `focus`, нормализация id узла через `/api/resolve` |
| B11 | Редактор читал `docs read` без бюджета — 4000 символов (truncated) | Хвост документа не виден и не редактируется; «Показать целиком» тоже было усечённым | Редактор: `--budget 1000000 --fields …`; обзор: `--fields` + полный бюджет по кнопке (проверено: 90k символов) |
| B12 | `stale --limit` в диагностиках и инспекторе | У `stale` нет `--limit` → `usage.error`, дрейф всегда пуст | Флаг убран; окно `--project` передаётся |
| B13 | REST-чтения `log/show/diff/documents/records/document/record` заворачивали конверт CLI в лишний слой и теряли диагностики | История/обзор читали не те поля, ошибки CLI скрывались | Эти маршруты отдают конверт CLI как есть (+ `panel`-блок моста) |
| B14 | Терминал подписывался на `terminal.append` только при открытии вкладки | Вывод пульта терялся, если вкладка «Терминал» не была открыта | Буфер и подписки на уровне модуля, ранний импорт в `boot.js`; проверено в браузере |
| B15 | Формы пульта: `choices_from` был заглушкой «enum v1.5» | Нельзя выбрать тип документа/записи в форме команды | Динамические enum из `/api/types` |
| B16 | `list.js`: `--query` для `docs list` (нет такой опции) и курсор из `result` вместо `meta` | Поиск в списке документов падал, «Ещё» не работал | Op `search` (`docs search`) для документов, клиентский фильтр для записей, курсор из `data.meta.next_cursor` |
| B17 | D13: селектор проекта менял только подпись; серверный фокус и «все проекты» не переключались | Выбор проекта не влиял на запросы, `--all-projects` не было | Заголовок `X-Panel-Project` + `CliBridge::$allProjects` (`--all-projects`, read-only); имена проектов из `item.project`; проверено в браузере |
| B18 | `diagnostics.js` вызывал `renderDiagnostics` без импорта | Ошибка отрисовки при диагностиках | Импорт добавлен |
| B19 | `Request::parseBody` принимал верхнеуровневый JSON-массив | Некорректное тело запроса проходило | Массивы-списки отклоняются |
| B20 | Журнал вызовов писал полный путь к бинарнику CLI | «Вывод» показывал `/home/.../tools/todoc …` | В `calls.jsonl` — argv команды без пути к CLI |
| B21 | `tests/run.sh` покрывал `run.py` через `coverage`, но корневой `pyproject.toml` (`source=src/todoc`) обнулял сбор | Гейт 100% панели не собирал данные | `--rcfile=/dev/null` в прогоне панели |
| B22 | Нет подсказки об ограничениях revert в истории | DoD T6 шаг 3 | Подсказка про git-бэкенд/provenance/копии скилов добавлена |
| B23 | favicon 404 в консоли | Ошибка в консоли на каждой странице | `<link rel="icon" href="data:,">` |
| B24 | `probe_port` без `SO_REUSEADDR` | Перезапуск сразу после остановки: «порт занят» на TIME_WAIT | `SO_REUSEADDR` в probe (активный listener по-прежнему занят) |

Проверено после починки (2026-12-16):

- `packages/panel/tests/run.sh` — exit 0: Python 100% (315 stmt/96 branch), PHP 248 ok /
  0 fail, Reflection 89/89; `static_php_gate.py`, `tab_confs_gate.py`, `css_gate.py`,
  `descriptor_gate.py` — зелёные.
- Браузер (Chromium): левый аккордеон (13 секций, типы из `types list` счётчиками),
  поиск/список документов, обзор с bounded→«показать целиком», инспектор, граф
  (vis-network canvas, фильтр `mention`, предупреждение лимита 300), редактор
  (полный текст 6661 симв.), preview→apply на копии demo (файл изменён, `validate` 0),
  история (лента, show, diff, revert preview→apply через токен), диагностики
  (`validate`/`stale`/manifest), пульт команд (`state list` → терминал с сохранением
  буфера), переключение фокуса `todoc` → «Все проекты» (read-only) → `todoc` без
  перезагрузки; консоль браузера — 0 ошибок.
- Drop-in: копирование `tabs/right/tab.demo-note/conf.json` → вкладка появилась в
  `/api/manifest`; битый `conf.json` → скрыта + ошибка в `manifest.errors`; удаление —
  исчезла; штатный `packages/panel/tabs/` не изменён.

### 13.2. Осталось / не подтверждено live (исторический срез 2026-12-16; актуальный статус — §14.4)

- **T3 шаг 6:** `types create` в CLI → появление типа в панели после refresh (логика
  динамическая, отдельно live не прогонялось); прогресс-бар двух параллельных запросов
  не замерялся визуально.
- **T7 шаг 4:** GT-дрейф сгенерированного `code/application/interop.md` после правки
  `code_module` не перезапускался; упоминания `term:data-root` и второй правый drop-in tab
  проверены.
- **T10 шаг 6:** `validate` через форму пульта не прогонялся (проверены `state list`,
  `docs read` через `/api/exec`, `panel.mutator_forbidden` для `tags set`); рендер
  Markdown-вывода `docs flow render` в терминале — только pretty JSON/MD как текст,
  отдельной MD-подсветки нет.
- **T11 (v1.5):** виды очередей/флоу с мутациями и свободный ввод терминала — вне v1.
- **Портативность:** bundled StaticPHP runtime (`fetch-runtime.py`) и Windows-приёмка
  не перепроверялись (блокеры Windows — [[bug-unicode-encode-error-windows-stdout]],
  [[bug-cli-returns-windows-paths-with-backslash]]).
- **PHP line-100%:** в окружении нет phpdbg/pcov; Reflection-гейт и 248 проверок зелёные.
- **Полный pytest репозитория** этим циклом не перезапускался (изменения только в
  `packages/panel/` и плане; гейты данных `validate`/`linkcheck` прогнаны).

### 13.3. Оптимизация отзывчивости (жалоба владельца 2026-12-16: «прогрессбар минуты думает»)

Причина: на каждое раскрытие секции/выбор сущности панель запускала десятки тяжёлых CLI-процессов
(`/api/types` = 6 последовательных вызовов, дубли при одновременных запросах, inspector всегда
делал `stale --path` 7–10 с, выбор записи шёл в `docs read` и падал, старые запросы выбора не
отменялись и копились в очереди; на фоне параллельной сборки в контейнере это растягивалось в
минуты). Сделано:

- `/api/types` — один `types list --limit 1000` вместо четырёх + `counts=0` для быстрого первого
  рендера; счётчики догружаются в фоне; клиентский `getCached` (`api.js`) делит один запрос
  `/api/types`, `/api/descriptors`, `/api/projects` между секциями;
- single-flight кэша: `CliBridge::run` берёт `flock` по ключу кэша, поэтому обзор и инспектор
  (одинаковый `records read`/`docs read`) запускают один CLI-процесс, второй читает кэш;
  `Cache::digest` так же сериализует `index status` после смены датасета;
- записи читаются через `records read` (`readRecord`/`loadRecord` в conf, `kind=record` в
  inspector) — без ошибочного `docs read --id agent_flow:…`; список показывает `data.title`;
- inspector по умолчанию идёт без дрейфа (`drift=0`), дрейф — по кнопке «Проверить дрейф»;
- `cancelGroup('selection')` в AJAX-диспетчере снимает ожидающие и обрывает выполняющиеся запросы
  прошлого выбора; прогресс-бар скрывается при `active=0` вместо накопления `total` за сессию.
- inspector разбит на два параллельных запроса (`meta`/`links`), его meta-вызов совпадает по argv
  с обзором (single-flight → один CLI на выбор сущности), `relations graph` идёт параллельно;
  дрейф — по кнопке; каталог документов (`docs list --origin document --limit 1000`) грузится один
  раз и фильтруется по типам/поиску на клиенте; фоновые счётчики отложены на 250 мс; список
  ограничен `--limit 50` с дозагрузкой.
- Проверено в браузере: раскрытие «Записи» → список (с `data.title`) → выбор записи даёт обзор и
  инспектор без ошибок консоли, прогресс-бар скрывается; переключение типов документов после
  первого каталога ~0.15 с; выбор сущности — один CLI-вызов `docs/records read` (~1.4 с, повторно
  из кэша ~0.04 с); `api/types?counts=0` ~1.1 с (кэш ~0.06 с).

### 13.4. Функциональная проверка 2026-12-16 (полный обход панели)

Проверено на копии demo (порт 8766) и API: все 13 секций левого аккордеона, 4 центральных
таба, правая панель (инспектор/связи/дрейф), 3 нижних таба, переключение проекта,
readonly/all-projects, команды пульта, drop-in, файловые операции. Найдено и исправлено:

- «Очереди» показывали пустые имена и «done done done» (ожидали `name/queue_id`, а CLI отдаёт
  `title/record_id/status/counts`) — исправлен вид `queues.js`;
- «Флоу» показывали `record_id` вместо заголовка и шаг как `goal` без prompt — исправлены
  `flows.js` (data.title, prompt/type/mode/skill);
- `docs flow render` был kind=mutate, хотя без `--write` — read-only; пульт отвечал
  `panel.mutator_forbidden` (ломало приёмку T10) — классификатор/дескриптор переведены в read,
  guard `/api/exec` режет `--write/--save-plan` (как `--apply/--ack`), MD-результат
  (`result.markdown`) рендерится в форме и уходит в терминал;
- inspector при ошибке links-запроса оставлял вечные «загрузка…» — теперь показывает
  диагностику;
- счётчики типов записей были занижены (лимит CLI 1000 при 1262 записях) —
  `countByType` дочитывает курсором (сумма счётчиков = 1262);
- проверено: редактор документа и записи (preview→apply, файл меняется, validate 0),
  история/show/diff/revert (док; для записи revert-ревью по полному rev), граф doc:home
  (фильтр mention, лимит 300, предупреждение), overview bounded→полный, инспектор с
  упоминаниями, дрейф по кнопке, next_actions, пульт (docs read, docs flow render, tags set
  forbidden), терминал (буфер, история, подсказка тега), вывод/диагностики/валидация,
  readonly `panel.readonly` и all-projects read-only, CAS/token, кэш.

### 13.5. Карточки типов, раскладка и граф (2026-12-16, по замечаниям владельца)

- «Типы папок/документов/записей/связей» были некликабельными строками с nowrap-описанием,
  из-за чего левая панель получала горизонтальный скролл. Теперь каждая типа — карточка-кнопка
  (`types-view__row` + `aria-expanded`): клик раскрывает список документов (`doc_type`/`dir_type`
  через `/api/documents?doc_type|dir_type=…`), записей (`/api/records?entity_type=…`) или
  JSON-дескриптор типа связи; сущности в раскрытии кликабельны → `selection.changed` → Обзор.
  Описания переносятся (`overflow-wrap:anywhere`), карточки и строки списков оформлены
  карточками без горизонтального скролла; слоты `overflow-x:hidden; min-width:0`.
- **Граф не отрисовывался реально** (канвас пустой, 0 пикселей): `vis-network@10` DataSet
  принимал объект `{nodes, edges}` вместо массивов/отдельных DataSet'ов — Network получал
  0 узлов. Исправлено: отдельные `DataSet` для узлов и рёбер (уникальные id), проверено
  пиксельно (`getImageData` > 30k непустых пикселей), фильтр `mention`, лимит 300.
- Направление графа не работало: обработчики `change` не передавали `applyDirection`, а корень
  сравнивался с `doc:<id>`, тогда как CLI отдаёт узлы путями (`projects/.../HOME.md`). Сервер
  теперь возвращает `root`, фильтр направления и чекбоксы используют единый `rerender()` с
  реальным корнем; клик по узлу передаёт `path` через `/api/resolve`.
- Пунктирные связи дерева «родитель ↔ потомок»: у каждого открытого `.accordion__body` —
  вертикальная пунктирная линия + горизонтальные отводы к дочерним заголовкам/карточкам/строкам,
  у раскрытой карточки типа `.types-view__details` — своя пунктирная линия и отводы к сущностям;
  работает на всех уровнях (аккордеон → типы → списки/навыки/флоу → сущности).
- Ветки аккордеона не сворачивались визуально: `.accordion__body` не имел `display:none` для
  закрытых секций — контент ранее открытых разделов оставался виден под заголовками с `▸`.
  Исправлено (`display:none` + `--open > body display:block`), вложенные уровни получили
  отступ/левую линию; клики по заголовкам снова сворачивают/разворачивают ветки.
- «Типы записей/документов» при открытии ждали `/api/types` с полными счётчиками (4
  последовательных CLI: types list + docs list + две страницы records list для 1262 записей —
  на скриншоте 4.71 с). Теперь раздел рендерится по `counts=0` (1 CLI, ~0.7–1.2 с; из кэша
  ~0.1 с), счётчики догружаются в фоне (250 мс после первого рендера); добавлен prefetch «Обзора» при
  наведении/фокусе на строку или карточку (`api.prefetchEntity`): после наведения выбор
  записи/документа открывается из кэша (~0.1 с), cold CLI остаётся ~1.2 с.
- Раскрытие карточек `doc_type`/`dir_type` ходило в отдельный CLI (`/api/documents?dir_type=…`,
  7–10 с под нагрузкой). Теперь общий клиентский каталог `catalog.js` (`/api/documents?limit=1000`)
  делится с левым списком документов: фильтрация по типу/папке мгновенная (проверено ~0.15 с),
  карточки сворачиваются повторным кликом; `scrollWidth == clientWidth` (горизонтального скролла нет).
- Единый индикатор количества дочерних элементов у всех родителей дерева
  (`child-count.js` + `.child-count`): числовой шаблон для родителя, который может
  иметь дочерние элементы (`0`, `12`, …, пока грузится — `…`), и шаблон листа `—`
  для узлов, которые не могут иметь дочерних (карточки `relation_type`, команды,
  флоу, скилы). Счётчики: все 13 секций левого аккордеона (документы/записи —
  `Все` + число типов, типы — число карточек, команды — дескрипторы, флоу/очереди —
  `agent_flow`/`work_queue`, скилы/теги/журнал — число строк; диагностики
  обновляются при открытии), вложенные типы `doc_type`/`entity_type` и «Все»
  (сумма 524 документа / 1262 записи), карточки типов (`dir_type`/`doc_type`/
  `entity_type`; сервер `/api/types` теперь считает и `dir_type` одним проходом
  по `docs list`), секции и скилы/флоу/команды. Статусные значки (`🔒`, `!`)
  остались отдельным бейджем.
- Единый шаблон ветки дерева: карточки левой панели были разными (секции —
  прозрачные строки аккордеона, типы — бордер-карточки с details, списки —
  свои строки, очереди — plain div без карточки, теги — плоские кнопки), а
  обещанный в §4 `GET /api/tree` отсутствовал в маршрутах. Теперь один
  клиентский компонент `engine/tree.js` (`createTreeNode`: карточка со стрелкой,
  заголовком, мета/чипами под заголовком, счётчиком детей и телом) — родитель
  (`canHaveChildren=true`: число/`…`, раскрытие) и лист (`false`: `—`, без
  стрелки детей; тело-детали у команд/скилов/флоу/`relation_type` — та же
  карточка со стрелкой, но счётчик `—`). На него переведены Accordion (все
  секции и вложенные типы), карточки типов и их сущности, списки документов/
  записей, очереди (кликабельны → Обзор записи), теги и fallback-дети вкладок;
  серверный `GET /api/tree` отдаёт нормализованный каркас дерева вкладок
  (`canHaveChildren`/`childCount` по числу дочерних вкладок, паритет в
  preview-сервере). Проверено в браузере: все 13 секций и вложенные узлы —
  `.tree-node` с единой рамкой/радиусом, очереди — карточки-листья с `—`,
  `attachments` раскрывается в кликабельные сущности (CSV → таблица 95 строк),
  сворачивание секций по-прежнему прячет тело, горизонтального скролла нет.
- Ресайз нижней панели был некорректен: хэндл считал позицию один раз при старте,
  а после асинхронной загрузки «Вывода» строка `bottom` менялась — хэндл оставался
  на старом месте (641.5px вместо границы ~492px), и первый drag скакал; плюс
  `max-height: 30vh` не давал увеличить панель выше 30vh, а контент не заполнял
  слот. Исправлено: `ResizeObserver` на `ide`/`center`/`bottom` пересчитывает
  хэндл по центру зазора, drag идёт по дельте от фактической высоты (216→336px),
  потолок 55% высоты (396px при 720px) с сохранением в localStorage; строка
  грида по умолчанию `minmax(120px, 30vh)`, слот `bottom` — flex-колонка,
  тело таба скроллится, «Терминал» растягивает лог на всю высоту.
- Командный пульт: перегенерированы дескрипторы (`gen-descriptors.py` теперь
  корректно парсит продолжения help-строк, диапазоны `INTEGER RANGE` →
  `integer` с чистым default `50` вместо `50; 1<=x<=1000`, `FLOAT`,
  позиционные аргументы Click → форма `positionals`, без дублей/мусорных
  опций `--if-hash.`/`--apply). 111 листовых команд (добавились `docs dedupe`,
  `docs merge-duplicate`, `plan report`), `context` остаётся read (write-флаги
  режет guard). Форма: обязательные поля проверяются с подсказкой, значения по
  умолчанию показываются, но не передаются явно (иначе `skills tree/read`
  теряли проектные слои из-за source=DEFAULT), `--path/--id/--from/--for/--queue`
  подставляются из выбранной сущности, позиционные аргументы уходят через `_`.
  CliBridge `expectedCommand` знает все позиционные команды (`types prompt/show`,
  `change …`, `state …`, `ignore check`, `project …`, `sync`, `tag`).
  Проверено в браузере: `blame` с подставленным путём выполняетcя кнопкой
  «Выполнить» без `usage.error` (лимит 50 валиден), `types prompt bug_report` и
  `skills tree` возвращают ok; аудит read-команд — без ошибок формы/опций
  (остальные ошибки — только недостающие данные вроде `--change/--metric`).
- Клик по вложенному CSV-документу (`attachments/docs-inventory.csv`) падал в
  «Обзоре» с `docs.budget_not_applicable` (`--fields/--budget` неприменимы к
  structured). Теперь overview при этой ошибке повторяет базовый `docs read`,
  показывает таблицу `columns/rows` (95 строк, 7 колонок, липкая шапка, скролл)
  и заголовок-путь для безымянных вложений; инспектор тоже делает fallback для
  structured-документов. Нативные `<option>` селектов получили фон/цвет темы.
- Полоса ресайза нижней панели выходила за её пределы: `.split-handle--h` имела
  `left:0; right:0` на всю ширину окна и перекрывала левую/правую панели, оставаясь
  активной вне `bottom`. Теперь JS ставит хэндлу `left/width` равными прямоугольнику
  `bottom` (синхронно с ресайзом боковых панелей и `ResizeObserver`), полоса лежит
  только над нижней панелью по центру зазора (`elementFromPoint` слева/справа —
  не хэндл), drag меняет высоту как раньше.
- Дефолтный CSS-грид `.ide` имел ошибочные 4 трека (`1fr minmax(220px,22%) auto`) — центр
  сжимался до ~280px, правая панель забирала ширину; исправлено на
  `minmax(200px,24%) 1fr 1fr minmax(220px,22%)` (центр ~2/3 ширины), ветки `applySplits` с
  одной стороной тоже сохраняют 4 трека.

## 14. Аудит 2026-12-18: сверка плана с кодом (полная)

Заявка владельца: «план ещё раз проверь, проведи аудит, сопоставь с кодом, доработай план,
приведи в актуальное состояние, скажи что осталось и что реализовано». Проверены:
`packages/panel/**` (23 conf.json, 111 дескрипторов, PHP/JS/Python), маршруты
`Controller`/`router.php`/`preview-server.mjs`, тесты и живые проверки из §13.

**Фактические гейты и проверки на 2026-12-18:**
- `python3 packages/panel/run.py --selfcheck --root demo` → exit 0 (python 3.11.2, PHP 8.5.13,
  CLI OK, root demo OK, порт 8765 свободен, stdout UTF-8).
- `bash packages/panel/tests/run.sh` → exit 0: 85 Python-тестов, coverage **run.py** 315
  statements / 96 branches = 100%; `static_php_gate` (PHP-декларации), `tab_confs_gate`
  (23 вкладки), `css_gate`, `descriptor_gate` (111 файлов, 0 ошибок); PHP 256 ok / 0 fail,
  Reflection 90/90.
- `tools/todoc validate --root demo --all` → 0 диагностик; `.venv/bin/python tools/linkcheck.py`
  → 4272 ссылки, 0 битых.
- Маршруты фактически: 19 GET (`/api/meta`, `/api/manifest`, `/api/tree`, `/api/projects`,
  `/api/types`, `/api/documents`, `/api/document`, `/api/records`, `/api/record`,
  `/api/relations/graph`, `/api/calls`, `/api/descriptors`, `/api/descriptor`,
  `/api/diagnostics`, `/api/inspector`, `/api/log`, `/api/show`, `/api/diff`, `/api/resolve`)
  + POST `/api/rpc`, `/api/exec`; `GET /api/tree` добавлен в PHP и preview-зеркало.
- Браузерные проверки §13 и предыдущего цикла: дерево из 13 секций/вложенных TreeNode,
  очередь → Обзор work_queue, `attachments` → CSV 95×7, команды (`blame`, `types prompt`,
  `skills tree`, `context`), ресайз, сворачивание/раскрытие, structured CSV, консоль 0 ошибок.

### 14.1. Что реализовано и подтверждено кодом

| Область | Факт в коде |
|---|---|
| Лаунчер `run.py` | config/env/CLI, probe/auto-port, `PHP_CLI_SERVER_WORKERS`, `php -S`, `.panel-session.json`, selfcheck, UTF-8, SIGTERM; 85 тестов/100% run.py |
| Мост `CliBridge`/`Cache` | argv без shell, timeout, guard `meta.command` (включая позиционные команды), окно D13, readonly, кэш по digest + flock single-flight, файловые одноразовые mutation-токены, revert-ветка |
| API | все 19 GET + `/api/rpc` + `/api/exec`; `/api/tree`; конверт v2/`panel`-блок; ошибки `PanelException` |
| Вкладки | 23 conf.json (top 1, left 1 + 13 детей, center 4, right 1, bottom 3); сканер/сортировка/изоляция ошибок; drop-in conf-вкладок |
| Левое дерево | единый `engine/tree.js` (`.tree-node`, родитель число/лист `—`), `Accordion`, типы/списки/очереди/теги/скилы/флоу/команды; пунктирные связи; `GET /api/tree` |
| Центр | Обзор (bounded + full, structured CSV/JSON таблица), Редактор (LCS diff → patch-ops, preview→apply, записи/tags), Граф (vis-network@10.1.5 ESM, фильтры/направление/лимит 300/клик), История (log/show/diff/revert с предупреждениями) |
| Правая/нижняя панели | Инспектор (meta/links параллельно, drift по кнопке, next_actions), Вывод (calls.jsonl, фильтр ошибок), Диагностики (validate/stale/manifest), Терминал (буфер, история ↑/↓, MD/JSON) |
| Команды | 111 дескрипторов (positionals/типы/defaults/choices_from), формы с prefill из выбора, обязательные поля, `/api/exec` только read, мутаторы forbidden; `gen-descriptors.py` исправлен |
| UI | CSS-токены, светлая/тёмная тема, 5-слотовый grid, ресайз с ResizeObserver, карточки TreeNode, таблицы structured, option-темы, отсутствие горизонтального скролла |
| Тесты/гейты | `run.sh` зелёный (см. выше); PHP Reflection 90/90; статические гейты; validate/linkcheck 0 |

### 14.2. Расхождения плана с кодом, исправленные в этом аудите

1. Карта файлов §4 переписана на фактическую: `layout/boot.js`, `engine/{tabs,tree,ajax,accordion}.js`,
   `catalog.js`, `childCount.js`, `difftool.js`, `selection.js`, `bus.js`,
   `tools/preview-server.mjs`, реальные вложенные `tabs/left/tab.entities/tab.*`; удалены
   несуществующие `main.js`, `engine/{manifest,slots,builtins}.js`, `views/smoke.sh` и др.
2. API-контракт §4.4 заменён фактическим списком маршрутов; удалены никогда не существовавшие
   REST-пути (`/api/document.save`, `/api/record.save`, `/api/revert`, `/api/validate`,
   `/api/stale`, `/api/flows`, `/api/queues`, `/api/skills`, `/api/search`, `/api/relations`).
   Уточнены per-route окна, `/api/tree`, `/api/resolve`, `/api/inspector`, `/api/calls`.
3. §4.1 очищен от нереализованных обещаний: нет `ctx.hooks`/произвольного `view.js`;
   реальный EventBus — `bus.js`; из `flags` используется только `allow_parallel`.
4. §4.2: `config.json` фактически `project: null`; host по умолчанию 127.0.0.1, но может
   задаваться `--host`/`PANEL_HOST`/config (используется для проброса из контейнера);
   добавлено предупреждение об отсутствии авторизации.
5. §4.3: фактическое покрытие — 100% только `run.py`, а не `fetch-runtime.py`/`gen-descriptors.py`;
   нет `smoke.sh` и автотестов JS; отмечены статические гейты и PHP 256/Reflection 90/90.
6. §4.4: чек-лист дизайна разделён на реализованное и беклог (icons.svg, shimmer,
   клавиатурная навигация/Ctrl+K/Esc/focus-trap, status_phases-бейджи, 75ch, скриншоты,
   `ui` в дереве/аккордеоне — не реализованы).
7. §5/§6: чекбоксы T3.6/T7.4/T10.6/DoD D11/drop-in приведены к фактическому состоянию
   (частично подтверждено live, остальное — открытые пункты §14.4); обновлены 108→111
   дескрипторов, 4207→4230 ссылок, 2.5 с→250 мс в §13.3; устаревшие 248 ok/89 Reflection
   исправлены в актуальных сводках (§13.1/§14 — 256/90; исторические §12 оставлены как история).
8. Добавлена явная пометка, что §12/§13.2 — исторические срезы; текущий статус — §14.

### 14.3. Что реализовано корректно (проверка кода)

- Ядро v1 (лаунчер, мост, cache/single-flight, readonly, preview→apply с CAS, 19 GET + 2 POST,
  23 вкладки, обзор/редактор/граф/история/инспектор/вывод/диагностики/терминал, 111 команд,
  единое дерево TreeNode, structured CSV fallback, ресайз) — реализовано и зелёное на гейтах.
- Drop-in работает для `conf.json` вкладок с существующими builtin-видами (scanner + изоляция
  ошибок + manifest.errors); изменение структуры `tabs/` без правки кода панели работает.
- Безопасность: запись только через CLI preview→apply/CAS и файловый одноразовый токен;
  `/api/exec` только read; мутаторы forbidden; readonly-режим; в `calls.jsonl` не пишется
  путь к бинарнику CLI.
- Контракт CLI-конверта: guard `meta.command` покрывает и позиционные команды; ошибки/
  guidance/next_actions не исполняются автоматически.

### 14.4. Что осталось / не реализовано / не подтверждено

1. **Drop-in custom view:** `view` в conf.json не загружается (`view.js`/`ctx = {mount,unmount}`);
   поддержаны только builtin `kind`. Для кастомных вкладок нужен загрузчик `tab.view` в
   `fallback.js` и публичный `ctx.hooks` (или документировать отказ от custom-view).
2. **Дизайн-беклог §4.4:** `assets/icons.svg` отсутствует; нет клавиатурной навигации
   табов/дерева (стрелки/Home/End), `Ctrl+K`, `Esc`, focus-trap; нет скелетонов/shimmer;
   бейджи статусов не привязаны к `status_phases`; нет `max-width:75ch` и скриншот-артефакта;
   `ui`-метаданные типов не используются деревом/аккордеоном (только `relation_type` в графе).
3. **D11-покрытие:** 100% покрытие есть только у `run.py`; `fetch-runtime.py` и
   `gen-descriptors.py` не покрыты coverage-тестами; автоматических JS-тестов нет;
   `tools/smoke.sh` отсутствует; PHP line-coverage недоступен (нет phpdbg/pcov).
4. **Приёмочные live-пункты:** T3.6 — `types create` → появление типа после refresh и
   визуальный замер параллельного прогресса; T7.4 — GT-дрейф `code/application/interop.md`
   после правки `code_module`; T10.6 — один цельный браузерный прогон validate + MD из формы
   (API/форма и компоненты проверены по отдельности); портативность bundled PHP
   (`fetch-runtime.py`, `runtime/` отсутствует) и Windows-приёмка; полный pytest+coverage
   репозитория не перезапускался в этом цикле.
5. **T11 (v1.5, вне v1):** мутации очередей/флоу, `queues next`-кнопка, GUI-квиз `agent_flow`,
   свободное исполнение команд в терминале (сейчас Enter даёт честную заметку v1.5),
   экспорт/импорт.
6. **Технический долг:** в репозитории лежит неиспользуемая legacy-копия
   `assets/vendor/vis-network.min.js` (9.1.9 UMD) и `vis-network.LICENSE` от неё, тогда как
   `graph.js` импортирует `assets/js/vendor/vis-network.min.js` (10.1.5 ESM); README ссылается
   на `assets/vendor/vis-network.LICENSE` — стоит удалить дубль и синхронизировать лицензию.
   `tools/preview-server.mjs` — dev-зеркало; после правок PHP-моста (positionals/expectedCommand,
   `/api/tree`) его стоит держать синхронным или не считать точным контрактом.
   В `config.json` `project: null` — при запуске без `--project` окно = core (это описано в §4.2).

**Итог аудита:** план приведён к фактическому состоянию; ядро v1 реализовано и проверено
(гейты зелёные), открытыми остаются перечисленные пункты §14.4 — в основном custom-view/
дизайн-беклог, полнота D11-покрытия, несколько live-приёмок, портативность/Windows и T11.
