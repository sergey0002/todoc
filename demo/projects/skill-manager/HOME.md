---
id: doc:skill-manager-home
title: "skill-manager: управление хранилищем Agent Skills"
doc_type: moc
lang: ru
created: 2026-12-06
updated: 2026-12-10
tags: [moc, skill-manager, скилы, пакет]
---

# skill-manager: управление хранилищем Agent Skills

Отдельный Python-пакет `packages/skill-manager/` (версия `0.1.0.dev0`, CLI `skill-manager`,
модуль `skill_manager`). Управляет vault-ом по стандарту Agent Skills: скан и валидация,
дерево с роутером, чтение тела скила с бюджетом, установка без перезаписи (lock-файл,
трёхстороннее обновление), подключение скила-диспетчера к папке платформы, проекции в
harness-ы, роли, правила, оценки (evals), сканеры и lint. `todoc skills …` — тонкая
обёртка над этим пакетом; `session-mining` берёт из него механику скилов.

Принципы: файлы — источник истины (живой обход, без индекса), детерминизм и офлайн,
пакет не выбирает скил за агента и не исполняет `scripts/`, запись — только
предпросмотр → `plan_hash` → apply. Хост подключает свой парсер front matter и правила
игнора через порты (`FrontMatterParser`, `IgnorePredicate`).

## Документы проекта

- [План: скил-менеджер](archive/plan/skill-manager.md) — `done`, в архиве.
- [bug-skill-manager-plan-stale-vs-cli-architecture: план расходился с CLI-архитектурой](bugs/archive/bug-skill-manager-plan-stale-vs-cli-architecture.md) — `fixed`.
- Ресёрч `.research/skill-management-validation-testing-landscape.md` — механизмы управления,
  валидации и тестирования скилов в средах агентов.

## Как пользоваться

- [Рецепт: работа с хранилищем скилов](user/howto/vault-workflow.md) — работа с хранилищем: установка, поиск, проверка, роли и правила, проекция в харнессы, варианты и оценки.

## Исходники и справка

README, AGENTS и CHANGELOG пакета — `packages/skill-manager/`. Сгенерированный справочник
(`tools/gen_code_docs.py all --project skill-manager`; руками не править):

- [команды CLI `skill-manager`](references/cli.md),
- [коды ошибок и диагностик](references/diagnostics.md),
- [конфигурация](references/config.md).

Факты кода — записи `records/cli_commands/`, `records/diagnostics/`, `records/code_modules/`,
`records/config_options/`, `records/test_suites/`; авторские поля (`purpose` команд,
`cause`/`fix` кодов, `responsibility`/`invariants`/`gotchas` модулей) заполнены (2026-12-10).
