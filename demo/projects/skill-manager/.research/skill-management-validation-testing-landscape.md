---
id: "doc:projects/todoc/.research/skill-management-validation-testing-landscape.md"
title: "Ресёрч: системы управления, валидации и тестирования скилов агентов — стандартные механизмы сред и сторонние инструменты, что взять и что улучшить в skill-manager"
doc_type: research_report
lang: ru
created: 2026-11-30
updated: 2026-12-17
tags: [research, skills, skill-manager, validation, evals, security, harness]
related: ["[[projects/skill-manager/archive/plan/skill-manager]]", "[[context-marking-and-session-mining]]", "[[bug-skills-tree-depth-hides-sections]]", "[[projects/todoc/ideas/toggleable-rules]]"]
---

# Ресёрч: системы управления, валидации и тестирования скилов агентов — стандартные механизмы сред и сторонние инструменты, что взять и что улучшить в skill-manager

- Тип: `research_report`
- Срез: 2026-11-29 … 2026-11-30 (веб-поиск, документация, README репозиториев)
- Идентификатор: `doc:.research/skill-management-validation-testing-landscape.md`
- Потребитель: [план skill-manager](../archive/plan/skill-manager.md) (ревизия 3), идея
  [context-marking-and-session-mining](../../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) §11.7–§12

## Суть

Обзор того, как в конце 2026 года скилами (стандарт Agent Skills, `SKILL.md`)
**управляют**, как их **проверяют** и **тестируют**: встроенные механизмы
харнесов (Claude Code, Codex, Gemini CLI, OpenCode/Kilo, Cursor, Copilot) и
сторонние инструменты (vercel `skills`, OpenSkills, SkillPort, skillkit,
Tessl, skills-ref, agnix, сканеры безопасности, раннеры evals). Для каждого
механизма — что взять в skill-manager и где мы можем сделать лучше.

**Главные выводы:**

1. **Формат стандартизован, управление — нет.** Все читают один `SKILL.md`,
   но установка, обновление, видимость и версии у каждой среды свои. Общего
   «менеджера пакетов скилов» нет; ближе всех — vercel `skills` (lock-файл,
   мульти-агентная установка) и Tessl (реестр с версиями и оценками).
2. **Lock-файлы появились, но слабые.** У vercel `skills` lock хранит хеш
   папки скила на GitHub и обновляет скил целиком переустановкой; локальные
   правки не учитываются, не-GitHub источники не проверяются. Пофайловый
   трёхсторонний lock из ревизии 3 плана — сильнее всех найденных аналогов.
3. **Видимость — это состояние вне содержимого.** Claude Code `skillOverrides`
   (4 состояния, в settings), Gemini `skills enable/disable`, OpenCode
   `permission.skill`. Тот же принцип заложен в профиль фазы D.
4. **Доставка в контекст: листинг, поиск или CLI.** Нативный листинг имеет
   бюджет (Claude Code ≈ 1 % окна, Codex ≤ 2 % или 8000 символов); при 50+
   скилах побеждает «сначала поиск, потом загрузка» (SkillPort, OpenSkills,
   наш диспетчер). OpenCode допускает группирующие папки, но листинг
   остаётся плоским; меню-каскада с описаниями разделов нет ни у кого —
   после исправления [[bug-skills-tree-depth-hides-sections]] это наше отличие.
5. **Валидация — три уровня:** соответствие спецификации (skills-ref,
   `claude plugin validate`), линт качества (agnix — сотни правил под многие
   харнесы, Tessl review — LLM-судья), безопасность (Cisco skill-scanner,
   Snyk agent-scan, NVIDIA SkillSpector). Сканеры **не являются воротами
   доверия**: Trail of Bits в июне 2026 обошли пять сканеров (ClawHub, Cisco,
   skills.sh), каждый менее чем за час.
6. **Тестирование — офлайн-evals с baseline.** Де-факто формат
   `evals/evals.json`; две оси — срабатывание (позитивные, негативные,
   «почти попадания») и качество результата (со скилом и без); слепое A/B.
   Раннеры: skill-creator, promptfoo (`skill-used`), skillgrade,
   skilljack-evals, agent-skills-eval. Встроенного раннера в харнесах нет.
7. **Для skill-manager:** брать lock-обновление `check`, рендер блока скилов
   для AGENTS.md (режим для харнесов без нативных скилов), расширенные
   проверки спецификации, 4 состояния видимости, экспорт в форматы раннеров,
   адаптер внешних сканеров с записью вердикта в lock. Не делать: свой
   реестр, свой раннер агентов, свой сканер безопасности.

## 1. Рамка и метод

Сравнение по пяти слоям жизненного цикла скила:

| Слой | Вопрос | Примеры механизмов |
|---|---|---|
| L1. Формат и валидация | Скил корректен по спецификации и пригоден для маршрутизации? | skills-ref, `claude plugin validate`, agnix, Tessl review |
| L2. Управление | Как установить, обновить, закрепить версию, включить/выключить, ограничить видимость? | vercel `skills`, Gemini `skills`, Claude plugins, Tessl |
| L3. Доставка в контекст | Как агент узнаёт о скиле и загружает тело? | нативный листинг, MCP-поиск (SkillPort), CLI `read` (OpenSkills, todoc) |
| L4. Тестирование | Срабатывает ли скил и улучшает ли результат? | skill-creator, promptfoo, skillgrade, skilljack-evals |
| L5. Безопасность | Не вредоносен ли скил? | Cisco skill-scanner, Snyk agent-scan, SkillSpector |

Утверждения даны со ссылками (раздел 11). То, что не проверялось
непосредственно, помечено «по данным источника».

## 2. Стандартные механизмы сред

| Среда | Где ищет скилы | Установка / обновление | Включение и видимость | Версии | Валидация и диагностика | Тестирование |
|---|---|---|---|---|---|---|
| **Claude Code** | `.claude/skills/`, `~/.claude/skills/`, плагины, enterprise | Плагины из маркетплейса (`.claude-plugin/marketplace.json`), `claude plugin install/update`; скоупы user / project / local | `disable-model-invocation`, `user-invocable`, `paths` во front matter; `skillOverrides` в settings: `on` / `name-only` / `user-invocable-only` / `off` (меню `/skills` пишет в `.claude/settings.local.json`; на скилы плагинов не действует) | Версия плагина: `plugin.json` → запись маркетплейса → SHA коммита; новая версия — новый каталог кэша, старый удаляется через 14 дней | `claude plugin validate`; `/doctor` (неиспользуемые скилы и плагины против их стоимости в контексте), `/doctor prompt-audit` (устаревшие и противоречивые инструкции) | Плагин skill-creator (evals, benchmark, слепое A/B, подбор description) |
| **Codex CLI** | `.agents/skills/` от рабочей папки вверх, `$HOME/.agents/skills`, `/etc/codex/skills` | Встроенные скилы `$skill-creator`, `$skill-installer` | `allow_implicit_invocation` в `agents/openai.yaml` (по умолчанию true); `enabled = false` в `[[skills.config]]` | — | При переполнении бюджета укорачивает описания и выводит предупреждение | Руководство OpenAI: `codex exec --json` + свои детерминированные проверки и рубрика через `--output-schema` |
| **Gemini CLI** | `~/.gemini/skills/`, `~/.agents/skills/`, `.gemini/skills/`, `.agents/skills/`, расширения | `gemini skills install <git|путь|.skill> [--path] [--scope user|workspace]` с запросом согласия (`--consent` пропускает), `link`, `uninstall`; у расширений `--ref`, `--auto-update` | `gemini skills enable/disable [--all]`, `/skills enable/disable`, `/skills reload` | `--ref` у расширений | — | — |
| **OpenCode** | `.opencode/skills/`, `.claude/skills/`, `.agents/skills/` (проектные — от текущей папки до корня), `~/.config/opencode/skills`; массив `skills` в `opencode.json` (папки и HTTP-каталоги); группирующие подпапки до 6 уровней; приоритет по порядку регистрации источников | Копирование; HTTP-каталог `index.json` с полем `version` (увеличить — кэш обновится) | `metadata.opencode/autoinvoke: false` или `disable-model-invocation`; `permission.skill` у агента (`allow` / `ask` / `deny` по маскам) | `version` в HTTP-каталоге | Имя и длина description не проверяются | Сторонние плагины (opencode-skill-creator, opencode-plugin-eval) |
| **Kilo** (платформа на OpenCode) | как OpenCode | Копирование | как OpenCode (режимы и `permission.skill`) | — | — | — |
| **Cursor, GitHub Copilot, Antigravity** | `.agents/skills/` (по данным документации Gemini CLI) | Копирование | — | — | — | — |

**Бюджет листинга.** Claude Code: около 1 % окна контекста, не больше 1536
символов на скил. Codex: не больше 2 % окна или 8000 символов, если окно
неизвестно; `skills.max_context_tokens` поднимает до 10 000; при
переполнении сначала укорачиваются описания, затем часть скилов выпадает
с предупреждением. Скилы,
вызванные в Claude Code, после сжатия контекста прикрепляются заново: первые
5000 токенов каждого, всего до 25 000.

**Наблюдения.**
- Каталог `.agents/skills/` стал общим местом: его читают Codex, Gemini CLI,
  OpenCode и, по данным документации Gemini, Cursor, Copilot и Antigravity.
  Claude Code читает только `.claude/skills/`; OpenCode читает и его.
- Видимость везде вынесена из содержимого скила (settings, CLI-флаги,
  права агента) — кроме `disable-model-invocation` у автора скила.
- Версионирование есть на уровне пакетов-плагинов (Claude, Gemini
  extensions) и записей HTTP-каталога OpenCode; у отдельного локального
  скила версии нет нигде.

## 3. Сторонние менеджеры скилов

| Инструмент | Модель | Ключевые механизмы | Ограничения |
|---|---|---|---|
| **vercel `skills`** (`npx skills`, skills.sh) | Мульти-агентный установщик + каталог по телеметрии | `add` из GitHub/GitLab/git/локального пути, `--skill`, `-a <агент>` (несколько харнесов сразу), `-g`; `list`, `find`, `remove`, `check`, `update`, `init`, `generate-lock`; `skills-lock.json` в проекте и `~/.agents/.skill-lock.json`; lock v3, ключ `skillFolderHash` = SHA дерева папки на GitHub; `update` = переустановка; на skills.sh — три сканера (Gen, Socket, Snyk) | `check` только для GitHub-источников; lock старой версии стирается; `remove` не обновлял lock (по заметке maier.tech); локальные правки при `update` не учитываются |
| **OpenSkills** | Универсальный загрузчик через CLI | `openskills install` из GitHub/git, каталоги `.agent/skills/` и `.claude/skills/`, `sync` пишет блок `<available_skills>` в AGENTS.md, `read <имя>` как способ вызова, `update`, `manage` | Вызов через shell; без проверок качества и тестов |
| **SkillPort** | MCP-сервер + CLI + Python-библиотека | MCP `search_skills(query)` / `load_skill(id)` — паттерн «сначала поиск»; CLI-режим `skillport doc` (таблица в AGENTS.md) + `show <id>`; фильтр по категориям на клиента (`SKILLPORT_ENABLED_CATEGORIES`); `validate` в CI; `add <url>` | Статус «work in progress» |
| **skillkit-cli** | Набор утилит на Python без зависимостей | `new`, `lint` (оценка 0–100 и «запахи» безопасности), `pack` (zip), `install` (папка/git), `list`, `remove`, `mcp` (list/read/lint по MCP) | Нет lock и версий |
| **Tessl** | Реестр и менеджер пакетов скилов | `plugin.json` с версией; `tessl skill lint`, `review` (LLM-судья: полнота, применимость, краткость, устойчивость; `--threshold`, `--optimize`), `publish --bump`; оценки Quality / Impact / Security (Snyk) в реестре; установка закрепляется за последним просканированным коммитом; политика минимальной оценки блокирует публикацию; evals «со скилом и без» | Облачный сервис, учётная запись и кредиты |
| **skills-ref** (agentskills) | Эталонная библиотека стандарта | `validate`, `read-properties` (JSON), `to-prompt` (XML `<available_skills>` с `<location>`) | Явно «не для продакшена» |
| **rulesync / ruler / ai-rules-sync** | Синхронизаторы конфигурации агентов | Один источник → правила, субагенты, скилы, MCP под много харнесов | Нет lock-обновлений и тестов |

**Наблюдения.**
- Две модели доставки: **копировать в каталог харнеса** (vercel, Gemini,
  Claude plugins) и **отдавать по запросу** (OpenSkills `read`, SkillPort MCP,
  todoc `skills read`). Вторая экономит контекст, первая сохраняет нативные
  возможности. Гибрид (часть копией, остальное по запросу) — нигде не
  оформлен как режим.
- Блок скилов в AGENTS.md (OpenSkills `sync`, SkillPort `doc`) — простой
  способ подключить харнесы без нативных скилов.
- Оценки качества и безопасности до установки есть только у Tessl.

## 4. Валидация (статическая)

| Уровень | Инструменты | Что проверяют | Вывод / CI |
|---|---|---|---|
| Соответствие спецификации | skills-ref `validate`; `claude plugin validate` (манифесты, имена, рассинхрон версий plugin.json и маркетплейса); SkillPort `validate`; todoc `validate` | `name` (≤ 64, kebab-case, без `--`, равен папке), `description` (≤ 1024), `compatibility` (≤ 500), `metadata` (строка → строка), `allowed-tools` | Коды выхода |
| Линт качества | **agnix** — линтер конфигураций агентов на Rust с колёсами для PyPI: SKILL.md, CLAUDE.md/AGENTS.md, хуки, MCP; 763 правила в версии 0.62.0 (ноябрь 2026), `--fix`, `--format json`, `--target claude-code` и другие харнесы, LSP, Python API; skillkit `lint` (0–100); Tessl `review` (LLM-судья) | Структура, размер тела, наличие триггера в description, примеры, обработка ошибок, рассинхрон между харнесами | JSON, автоисправление, пороги |
| Безопасность | **Cisco skill-scanner** (YAML/YARA-сигнатуры, трассировка потоков данных, LLM-судья; SARIF; опубликован процент обнаружения: 7,7 % только правилами, 33,7 % с судьёй); **Snyk agent-scan** (бывший mcp-scan: коды E004 инъекция в скиле, E006 вредоносная нагрузка, W007 обращение с учётными данными, W008 зашитые секреты, W011 исполнение недоверенного содержимого); **NVIDIA SkillSpector**; три сканера на skills.sh | Инъекции в прозе SKILL.md, вредоносные скрипты, утечки секретов | SARIF, уровни риска |

**Контекст угроз.** Snyk ToxicSkills (февраль 2026): из 3984 скилов 36,8 %
с уязвимостями, 13,4 % критических, 76 подтверждённых вредоносных нагрузок.
OWASP Agentic Skills Top 10: AST01 вредоносные скилы, AST02 цепочка поставок,
AST03 избыточные права, AST04 небезопасные метаданные (митигация — линт
манифестов), AST05 небезопасная десериализация, в т. ч. YAML в SKILL.md
(митигация — безопасные парсеры), AST07 дрейф обновлений (неизменяемое
закрепление и проверка хешей), AST08 слабое сканирование. Trail of Bits
(3 июня 2026, «The Sorry State of Skill Distribution») обошли пять сканеров
на трёх площадках — ClawHub, Cisco skill-scanner, skills.sh — каждый менее
чем за час: раздувание до усечения, логика в архивах и бинарниках,
инъекция в LLM-судью самого сканера. Вывод индустрии:
сканер — источник сигнала, а не ворота доверия; скил из публичного источника
— недоверенный код до ревью.

## 5. Тестирование

| Инструмент | Харнесы | Ось | Как узнаёт о срабатывании | Особенности |
|---|---|---|---|---|
| **Anthropic skill-creator** (скил-плагин) | Claude Code, Claude.ai | Срабатывание + качество | Инструмент `Skill` | Режимы eval / improve / benchmark; прогоны со скилом и без; слепое A/B двух версий; подбор description по наборам срабатывания |
| **promptfoo** | Claude Agent SDK, Codex, OpenCode | Срабатывание + качество | Утверждения `skill-used` / `not-skill-used`; у Claude — по вызовам `Skill`, у Codex — по чтению SKILL.md | Две версии скила в одинаковых fixtures; вопрос «не берёт ли агент соседний скил»; фильтр `skills:` сужает сессию до одного скила; вторичные сигналы `cost`, `latency` |
| **skillgrade** | Gemini, Claude, Codex и др. | Качество | — | `skillgrade init` генерирует `eval.yaml` из SKILL.md; Docker-песочница; детерминированные и LLM-проверки с весами; `--smoke` / `--reliable` / `--regression`; `--ci --threshold` |
| **skilljack-evals** | Claude Agent SDK, Claude Code, Codex и др. | Срабатывание + прирост | Инструмент скила или чтение SKILL.md | Пакеты задач в стиле SkillsBench, `validate` (схема + oracle), детерминированные проверки, парный прогон без скила (по умолчанию 3 прогона), GitHub Action |
| **agent-skills-eval** | Любая OpenAI-совместимая модель | Качество | — | Полная реализация формата agentskills.io: `evals/evals.json`, раскладка `iteration-N/` |
| **nano-step eval-harness** | OpenCode (подключаемые раннеры) | Регрессии | — | Исходы PASS / FAIL / ERROR / NEEDS_REVIEW / INDETERMINATE; сравнение с baseline; оценка готовых доказательств без запуска модели; отчёты JUnit и SARIF; строгие ворота CI |
| **Tessl evals** | Облако Tessl | Прирост | — | Impact-оценка «со скилом и без» в реестре |
| **SkillsBench** (исследование) | Claude Code, Gemini CLI, Codex | Прирост | — | Курированные скилы: в среднем +12,66 п.п.; сгенерированные моделью себе — иногда хуже (Codex −8,1 %) |

**Сквозные факты.**
- Срабатывание — главный риск: в evals Vercel доступный скил не был вызван
  в 56 % случаев (прирост 0 п.п.); явная инструкция в AGENTS.md подняла
  результат до 79 %, а сжатый индекс документации прямо в AGENTS.md дал
  100 %.
- Тесты описывают две оси раздельно: срабатывание (наборы «должен» / «не
  должен» / «почти попадание») и качество (проверки результата).
- Изоляция от глобальных скилов пользователя неполная почти везде.
- Обнаружение вызова зависит от харнеса: нативный инструмент (Claude,
  OpenCode, Gemini) или эвристика по чтению SKILL.md (Codex, Cursor). Скил,
  выданный через наш диспетчер, для этих инструментов невидим — виден
  только вызов `todoc`.

## 6. Сквозные принципы и технологии

| # | Принцип | Где встречается | Статус у нас |
|---|---|---|---|
| 1 | Постепенное раскрытие: метаданные → тело → ресурсы | стандарт, все харнесы | есть (`tree` → `read`) |
| 2 | «Сначала поиск, потом загрузка» при 50+ скилах | SkillPort, OpenSkills, Anthropic Tool Search | есть (`--query`, диспетчер) |
| 3 | Бюджет листинга и учёт его расхода | Claude Code `/doctor`, `/context` | нет |
| 4 | Скоупы user / project / local / enterprise, явный порядок приоритета | Claude Code, Gemini, OpenCode | частично (несколько `--root`) |
| 5 | Видимость и включение вне содержимого | `skillOverrides`, Gemini enable/disable, OpenCode `permission.skill`, Codex `[[skills.config]]` | план, фаза D |
| 6 | Lock с хешем содержимого, закрепление версии | vercel `skills`, Tessl, Claude plugins | план, Задача 8 |
| 7 | Установка с ревью и согласием | Gemini `--consent`, Tessl gate, todoc preview | есть (preview/apply, `audit_note`) |
| 8 | Один источник → много харнесов | vercel `-a`, rulesync, ruler | план, Задача 14 |
| 9 | Блок скилов в AGENTS.md для харнесов без нативных скилов | OpenSkills `sync`, SkillPort `doc` | нет (есть `render_index` в плане) |
| 10 | Тесты рядом со скилом, baseline, слепое A/B, пороги | skill-creator, agentskills.io, Tessl | план, Задача 18 |
| 11 | Наборы «почти попаданий» между соседними скилами | promptfoo | нет |
| 12 | Многоуровневая безопасность без доверия к одному сканеру | OWASP AST, Trail of Bits | частично (не исполняем `scripts/`) |
| 13 | Статистика использования → чистка неиспользуемых | Claude Code `/doctor`, телеметрия skills.sh | план (session-mining) |

## 7. Сравнение с todoc и планом skill-manager

| Возможность | todoc сейчас | План (ревизия 3) | Лучшие аналоги |
|---|---|---|---|
| Проверка спецификации | `name`, `description`, дубли | + перенос в пакет | skills-ref, `claude plugin validate` (+ `compatibility`, `metadata`, `allowed-tools`) |
| Линт качества | нет | нет | agnix, Tessl review, skillkit lint |
| Безопасность | preview, `audit_note`, symlink-отказ, `scripts/` не исполняются | то же | Cisco, Snyk, SkillSpector (как сигнал) |
| Установка | `skills import` (локальный путь, no-overwrite) | `install` + `--update` | vercel (git-источники, мульти-агент), Gemini (`--path`, `--scope`) |
| Lock и обновление | нет | пофайловый lock, три стороны | vercel (хеш папки, только GitHub, переустановка) |
| Версии | нет | `metadata.version` + lock (фаза D) | Claude plugins, Tessl (semver, `--bump`) |
| Видимость / включение | `!`-мьют (переименование) | профиль (фаза D) | `skillOverrides`, Gemini enable/disable, OpenCode permission |
| Доставка | диспетчер + `tree/read` | + режимы `copy/shim/dispatch` | SkillPort MCP, OpenSkills read |
| Иерархическая навигация | разделы и `.config.json`, каскад сломан ([[bug-skills-tree-depth-hides-sections]]) | Задача 0 | группирующие папки OpenCode (листинг плоский), категории SkillPort |
| Размещение нового скила | нет | `place` (Задача 10) | аналогов не найдено |
| Тестирование | нет | слой evals без раннера (Задача 18) | skill-creator, promptfoo, skillgrade |
| Связь с базой знаний и анализом сессий | todoc | session-mining | аналогов не найдено |

## 8. Что взять

**В 0.1.0 (Задачи 5–11):**

1. **Полная проверка спецификации** (skills-ref, `claude plugin validate`):
   `compatibility` ≤ 500, `metadata` — карта строка → строка, `allowed-tools` —
   строка через пробел, предупреждение о теле длиннее 500 строк, ссылки из
   SKILL.md на отсутствующие файлы `references/`/`scripts/`. Кандидаты кодов:
   `skills.long_compatibility`, `skills.bad_metadata`, `skills.long_body`,
   `skills.missing_reference`.
2. **`check` — сухой прогон обновления** (vercel `skills check`): по lock
   показать, какие скилы изменились в источнике, без записи. В плане это
   `install --update` в режиме preview; стоит дать отдельное имя.
3. **Рендер блока скилов для AGENTS.md** (OpenSkills `sync`, SkillPort `doc`,
   skills-ref `to-prompt`): `render_index --format agents-md|xml` с маркерами
   начала и конца блока. Это даёт режим для харнесов без нативных скилов и
   делает Задачу 10 полезной, а не только «производным оглавлением».
   Довод из evals Vercel: индекс прямо в AGENTS.md (100 %) обошёл скилы,
   которые агент должен вызвать сам (53–79 %), — решение «звать ли скил»
   оказалось главным источником потерь.
4. **SARIF или JSON-отчёт `validate`** для CI (Cisco, agnix, eval-harness) —
   опционально, формат вывода.

**В фазу D (Задачи 14–18):**

5. **Четыре состояния видимости** как у `skillOverrides`: `on`, `name-only`,
   `user-only`, `off` — в профиле, с проекцией в настройки Claude Code и в
   `permission.skill` OpenCode.
6. **Мульти-агентные цели одной командой** (vercel `-a claude-code -a opencode`)
   → `project --target` с несколькими целями.
7. **Фильтр по категориям для клиента** (SkillPort) — частный случай ролей
   (Задача 15).
8. **Экспорт тестов в форматы раннеров:** promptfoo (`skill-used` /
   `not-skill-used`, наборы «почти попаданий»), skillgrade (`eval.yaml`),
   agentskills.io (`evals.json`); импорт `benchmark.json` skill-creator.
9. **Адаптер внешних сканеров** (Cisco skill-scanner, Snyk agent-scan) на шаге
   preview установки: вердикт и версия сканера записываются в lock. Не
   ворота доверия, а сигнал в плане установки.
10. **Отчёт о бюджете листинга** (по образцу `/doctor`): сколько символов
    описаний попадёт в листинг каждого харнеса при текущем профиле.
11. **Детерминированное подмножество линта качества** (по мотивам Tessl review
    и agnix): в description есть триггер «Use when / Используй, когда»,
    длина description в разумных пределах, тело ≤ 500 строк, есть пример.
    Только предупреждения, без LLM-судьи.
12. **Опциональный MCP-адаптер** (SkillPort, skillkit `mcp`): `search` / `load`
    поверх `tree` / `read` для клиентов без shell. Низкий приоритет: CLI
    закрывает большинство случаев.

## 9. Что улучшить — где skill-manager может быть лучше аналогов

1. **Обновление без потери правок.** Пофайловый lock и сравнение в три
   стороны против переустановки скила целиком у vercel. Работает для любых
   источников, а не только для GitHub.
2. **Каскадная навигация.** После Задачи 0: разделы → подразделы → скилы с
   описаниями из `.config.json`. У аналогов — плоский листинг или поиск.
3. **Детерминированное размещение** (`place`) и проверка дублей при импорте.
4. **Гибрид доставки как режим**, а не выбор инструмента: часто нужные скилы
   нативно, редкие через диспетчер, с учётом бюджета листинга.
5. **Офлайн и без телеметрии:** работает в закрытом контуре; статистика
   использования — из session-mining локально.
6. **Связь скилов с базой знаний** (планы, баги, идеи в todoc) и с анализом
   сессий — аналогов не найдено.
7. **Честная модель безопасности:** preview по умолчанию, `scripts/` не
   исполняются, вердикты сканеров записываются как сигнал с указанием
   источника.

**Слабые места относительно аналогов (честно):** нет поиска по внешним
источникам (`find`), нет git-источников в `install`, нет MCP-режима, нет
оценки качества, нет evals, YAML-lite не читает многострочные поля (скилы
Claude Code с `description: >`), каскад сломан ([[bug-skills-tree-depth-hides-sections]]), проверено только
в Kilo.

## 10. Рекомендации к плану skill-manager (предложение, не применено)

| # | Предложение | Задача плана | Приоритет |
|---|---|---|---|
| 1 | Расширенные проверки спецификации и коды `skills.long_compatibility`, `skills.bad_metadata`, `skills.long_body`, `skills.missing_reference` | 5, 11 | высокий |
| 2 | Команда `check` (сухой прогон обновления по lock) | 8, 11 | высокий |
| 3 | `render_index --format agents-md|xml` с маркерами блока | 10 | средний |
| 4 | `validate --format sarif` | 11 | низкий |
| 5 | Четыре состояния видимости в профиле | 14, 17 | средний |
| 6 | Экспорт тестов в promptfoo / skillgrade / agentskills, импорт `benchmark.json` | 18 | средний |
| 7 | Адаптер внешних сканеров с вердиктом в lock (новая задача фазы D) | новая | средний |
| 8 | Отчёт о бюджете листинга | 14 | средний |
| 9 | Детерминированный линт качества (только предупреждения) | 11 или фаза D | низкий |
| 10 | MCP-адаптер `search` / `load` | фаза D | низкий |
| 11 | Git-источники в `install` (`--path`, `--ref`, как у Gemini) | после 0.1.0 | средний |

**Не делать:** свой реестр и каталог (есть skills.sh, Tessl), свой раннер
агентов (есть skill-creator, promptfoo, skillgrade), свой сканер безопасности
(есть Cisco, Snyk, SkillSpector), LLM-оценку качества в ядре.

## 11. Источники

Харнесы:
- Claude Code — skills (frontmatter, `/doctor`, бюджет листинга, сжатие контекста): <https://code.claude.com/docs/en/skills>
- Claude Code — `skillOverrides`: <https://code.claude.com/docs/en/settings-reference>
- Бюджеты листинга Claude Code и Codex, `allow_implicit_invocation`: <https://ragspaces.com/blog/claude-code-skills-in-codex>
- Codex — `[[skills.config]]`, `skills.max_context_tokens`: <https://neuraltrust.ai/blog/codex-skills>, <https://dev.to/skillsboard/codex-skills-what-they-are-and-how-to-use-them-4gge>
- Codex — тестирование скилов через evals: <https://developers.openai.com/blog/eval-skills>
- OpenCode — skills (источники, каталоги, приоритет, `autoinvoke`): <https://opencode.ai/docs/skills/>
- Gemini CLI — команды `skills`, расширения — документация Gemini CLI (по материалам поиска)

Менеджеры:
- vercel `skills` (команды, lock v3, `skillFolderHash`): <https://github.com/vercel-labs/skills>
- OpenSkills: <https://github.com/numman-ali/openskills>
- SkillPort: <https://github.com/gotalab/skillport>
- skillkit-cli: <https://pypi.org/project/skillkit-cli/>
- Tessl (реестр, оценки, публикация): <https://docs.tessl.io/>
- skills-ref (эталонная библиотека стандарта): <https://github.com/agentskills/agentskills>

Валидация и безопасность:
- agnix: <https://pypi.org/project/agnix/>, <https://github.com/agent-sh/agnix>
- Cisco skill-scanner: <https://github.com/cisco-ai-defense/skill-scanner>
- OWASP Agentic Skills Top 10: <https://owasp.github.io/www-project-agentic-skills-top-10/>, <https://github.com/kenhuangus/agentic-skills-top-10>
- Trail of Bits, «The Sorry State of Skill Distribution»: <https://blog.trailofbits.com/2026/06/03/the-sorry-state-of-skill-distribution>; разбор: <https://mcpskills.io/blog/trail-of-bits-skill-scanners>
- Snyk agent-scan, NVIDIA SkillSpector, Snyk ToxicSkills, SkillsBench, agent-skills-eval — по материалам поиска (первоисточник не открывался)

Тестирование:
- Anthropic skills (в т. ч. skill-creator): <https://github.com/anthropics/skills>
- promptfoo — Test Agent Skills: <https://www.promptfoo.dev/docs/guides/test-agent-skills/>
- skillgrade: <https://github.com/mgechev/skillgrade>, <https://blog.mgechev.com/2026/03/14/skillgrade/>
- skilljack-evals: <https://github.com/olaservo/skilljack-evals>
- nano-step eval-harness: <https://github.com/nano-step/eval-harness>
- Vercel — AGENTS.md против скилов в evals: <https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals>

## Связанные документы

- [План skill-manager](../archive/plan/skill-manager.md) — ревизия 3, фазы A–D.
- [bug-skills-tree-depth-hides-sections](../../todoc/bugs/archive/bug-skills-tree-depth-hides-sections.md) — каскад `skills tree`.
- [Идея session-mining](../../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) — §11.7–§12, семья из трёх репозиториев.
- [Идея toggleable-rules](../../todoc/archive/ideas/toggleable-rules.md) — отключаемые правила харнеса.
- [Ресёрч: самоулучшение агентов](../../session-mining/.research/self-improving-agents-and-session-mining.md) — метрики использования скилов.
