---
id: doc:skill-code-docs-maintainer
title: "Скил: сопровождение документации кода todoc после изменения кода"
doc_type: agent_skill
lang: ru
created: 2026-12-07
updated: 2026-12-07
name: code-docs-maintainer
description: "Держит документацию кода todoc в согласии с кодом после изменения src/: перегенерация фактов (tools/gen_code_docs.py), поиск устаревшей прозы (todoc stale), правка или подтверждение дрейфа, переякорение, гейты validate/linkcheck/--check. Use when a commit or PR changes src/todoc (or packages/*/src), adds a command, an error code, a config option or a module, or when gen_code_docs.py --check / todoc stale fail."
tags: [skill, agent-skill, docs, code-docs, staleness, maintenance]
---

# Скил: сопровождение документации кода todoc после изменения кода

## When to Use

- Коммит или PR меняет `src/todoc/**` (или `packages/*/src/**`): новая или изменённая команда,
  код ошибки, параметр конфигурации, модуль, тест.
- Гейт упал: `tools/gen_code_docs.py all --check` (факты разошлись с кодом) или
  `todoc stale` (проза зависит от изменившихся фактов).
- Перед закрытием задачи из `dev-lifecycle` — шаг флоу `agent_flow:todoc-doc-sync`.

Не нужен для правок только данных демо без изменения кода: там хватает `todoc sync` и
`validate`.

## Procedure

Все команды — из корня репозитория; `G` — генератор:
`env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py`.

1. **Что изменилось в коде.** База — коммит начала задачи (не последний коммит плана):
   `git diff --stat <база>..HEAD -- src packages`. Документы, которые упоминают изменённые
   файлы, но сами не менялись:
   `tools/todoc stale --root demo --project todoc --git-range <база>..HEAD --path projects/todoc`.
2. **Факты.** `$G all --check` показывает, какие записи разошлись с кодом (exit 1 —
   расхождение). Перегенерировать: `$G all` — пишет только `facts` записей `cli_command`,
   `diagnostic_code`, `code_module`, `config_option`, `test_suite` и витрины `references/`
   (`generated: true`), затем сам вызывает `todoc sync --apply`. Человеческие поля
   (`purpose`, `cause`, `fix`, `responsibility`, `invariants`, `gotchas`) не трогаются.
3. **Пробелы.** `$G coverage --project todoc --details`: новая команда без пользовательского
   текста (`commands_without_user_doc`), новый код без `cause`/`fix`, новый модуль без
   `responsibility`. Заполнить:
   - код ошибки — `cause` и `fix` в `records/diagnostics/<code>.json` и подсказка в
     `src/todoc/data/guidance/ru.json` (P15);
   - модуль — `responsibility`/`invariants`/`gotchas` в `records/code_modules/<slug>.json` и
     документ `code/<слой>/<модуль>.md` (`docs new --doc-type module_doc --path …`) с
     `derived_from` на `records/code_modules/<slug>.json#/facts@sha256:…`
     (`todoc stale --anchor <путь>#/facts`);
   - команда — упоминание в рецепте `user/howto/` или учебнике `user/tutorials/`.
4. **Устаревшая проза.** `tools/todoc stale --root demo --project todoc` — список документов
   с `staleness.dependency_changed`. Для каждого прочитать документ и дифф кода и решить:
   - смысл изменился → поправить текст напрямую, `todoc sync --apply --root demo <путь>`,
     затем `todoc stale --root demo --reanchor <путь>` (предпросмотр) и
     `--apply --if-hash <plan_hash>`;
   - изменение косметическое (переименование внутреннего символа, строки) →
     `todoc stale --root demo --ack <путь> --reason "<почему не влияет>"`, затем `--apply`
     с хэшем из предпросмотра.
5. **Счётчики.** `$G counters` — блоки в `HOME.md` проекта и `README.md` (не входит в `all`).
6. **Гейты.** `todoc validate --root demo --all` = 0; `.venv/bin/python tools/linkcheck.py` —
   broken 0; `$G all --check` и `$G counters --check` — exit 0; `todoc stale` во всех
   затронутых проектах — 0; `git diff --check`.

## Pitfalls

- Якорь `module_doc` стоит на `#/facts`: дрейф ловят изменения публичных символов, импортов,
  числа строк, тестов модуля, а не правка тела функции без изменения строк. Поведенческие
  изменения проверяйте по диффу, а не только по `stale`.
- `$G all` без `counters` оставляет устаревшими счётчики — тест
  `test_demo_records_and_views_are_up_to_date` упадёт.
- Витрины `references/cli/*.md` и `references/diagnostics.md` — производные: правка руками
  будет отклонена `sync` (`docs.derived_edited_directly`) или затёрта следующим `$G all`.
- `--ack` без `--reason` отклоняется; подтверждение снимается при следующем изменении того же
  фрагмента — это нормально.
- Исчезнувший модуль или команда не удаляются: запись получает `facts.removed: true`. Документ
  о модуле переводите в архив вместе с записью, а не удаляйте.
- `validate` не принимает `--project`; `stale` и `gen_code_docs.py coverage` — принимают.

## Verification

- `tools/todoc stale --root demo --project todoc` → `stale: 0`.
- `$G all --check` и `$G counters --check` → exit 0.
- `$G coverage --project todoc` → в `gaps` не появилось новых ненулевых категорий.
- `tools/todoc validate --root demo --all` → `ok: true`, `diagnostics: []`.

## Связанное

- Флоу: [`agent_flow:todoc-doc-sync`](../../../../flows/agent/doc-sync.md) — эти шаги с развилкой
  «обновить прозу / подтвердить дрейф».
- Рецепт для людей: [внести изменение в todoc](../../../../user/howto/contributing.md).
- Документы модулей: раздел «Документы модулей» в [arc42](../../../../architecture/arc42.md).
