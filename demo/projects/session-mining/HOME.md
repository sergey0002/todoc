---
id: doc:session-mining-home
title: "session-mining: разбор сессий агентов"
doc_type: moc
lang: ru
created: 2026-12-06
updated: 2026-12-16
tags: [moc, session-mining, сессии, пакет]
---

# session-mining: разбор сессий агентов

Отдельный Python-пакет `packages/session-mining/` (версия `0.1.0.dev0`, CLI `session-mining`,
модуль `session_mining`). Читает сессии ИИ-агентов, находит, где агент тратил вызовы и токены
впустую (тупиковые шаги), и превращает успешную работу в дочерние скилы. Считает код;
суждение — за анализирующим агентом, который получает компактную обезличенную ленту
вместо всего транскрипта. Механику скилов берёт у [skill-manager](../skill-manager/HOME.md).

Принципы: самодостаточность (папка workspace + пакет), «не угадывать» (исход — из статуса
инструмента и кода выхода, иначе `unknown`), хранилища harness-ов только на чтение (read-only на месте, копия — fallback), предпросмотр → `--apply --if-hash`, приватность по умолчанию (`out/` в
`.gitignore`, редактирование всего вывода).

## Документы проекта

- [Идея: маркировка контекста и майнинг сессий](ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) — `done`.
- [План первой поставки](ideas/context-marking-and-session-mining/plan/context-marking-and-session-mining-implementation.md)
  — `done`; задачи T1–T8 выполнены (`done`) и с 2026-12-07 лежат в архиве `archive/tasks/` (`--scope archive|all`); полевой прогон на живой базе Kilo — §8.0 плана.
- Ресёрч `.research/self-improving-agents-and-session-mining.md` — механизмы самоулучшения агентов.

## Как пользоваться

- [Рецепт: разбор сессии агента](user/howto/mining-workflow.md) — рабочая папка, разбор сессии, анализ, черновик скила, протокол разметки.

## Исходники и справка

README, AGENTS и CHANGELOG пакета — `packages/session-mining/`. Сгенерированный справочник
(`tools/gen_code_docs.py all --project session-mining`; руками не править):

- [команды CLI `session-mining`](references/cli.md),
- [коды ошибок и диагностик](references/diagnostics.md),
- [конфигурация](references/config.md).

Факты кода — записи `records/cli_commands/`, `records/diagnostics/`, `records/code_modules/`,
`records/config_options/`, `records/test_suites/`; авторские поля (`purpose` команд,
`cause`/`fix` кодов, `responsibility`/`invariants`/`gotchas` модулей) заполнены (2026-12-10).
