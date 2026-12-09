---
created: 2026-11-26
updated: 2026-12-08
id: doc:state-interop-exports
title: "Состояние: интероп-экспорты DMN/ASL/Rasa"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/19-interop-exports.md"
tags: [state, as-is, interop, exports]
---

# 19. Интероп-экспорты: DMN 1.3, ASL, Rasa NLU

Реализовано (Задачи 1–2, DoD 3/3). Источники: идея
[«Интероп-экспорты»](../archive/ideas/interop-exports.md) (fm done) → план
[interop-exports-dmn-asl-rasa](../archive/plan/interop-exports-dmn-asl-rasa.md)
(fm done, PR #85/#86); задачи `task:interop-formats-revision`,
`task:interop-converters-cli` (fm done). Модуль: `application/interop.py`
и CLI `interop export`. Вне скоупа (§2 плана):
импорт (обратные конвертеры), runtime-исполнение экспортов, чужие датасеты.

## Принцип

Запись — единственная истина; выгрузка — производный текст, в базе знаний не хранится.
Генераторы чистые (строки/структуры, без I/O), без новых зависимостей (генерация шаблонами,
валидность форматов — структурные тесты). Ответ несёт `anchors` — якоря
`путь#/json-поинтер@sha256:…` на фрагменты записей-источников, из которых собран артефакт.

## Контракт маппинга (докстроки `interop.py`, тест-контракты `tests/unit/test_interop.py`)

| Источник | Формат | Маппинг |
|---|---|---|
| `flow` (tree) | **ASL** (Amazon States Language, JSON) | `StartAt` — узел без входящих рёбер; question → `Choice` (ветви по `when`, порядок `priority`, безусловное ребро → `Default`); action → `Task` (`Resource: todoc:<node>`, `Next`/`End`); terminal с `props.error_code` → `Fail`, без кода → `Succeed` |
| `rule` (+ флоу по `belongs_to`) | **DMN 1.3** (XML) | decision table `hitPolicy="UNIQUE"`: входы «Ситуация» (example.given), «Условие» (example.when), «Режим» (props.mode вопроса отказа) → выход «Исход»; строка на example → код отказа (первый ALLCAPS-токен statement, RFC-2119 слова исключены); комплементарная строка ветви «да» → успешный исход; исход отказа — terminal **или action** с `error_code` (компенсации вида PAYMENT_RETRY) |
| `term` (definition) | **Rasa NLU YML** (`version: "3.1"`) | интент `term_<slug>`, examples — предложения definition; без `--id` — весь глоссарий одним YML |

## Команда

`todoc interop export --kind dmn|asl|rasa --id RECORD_ID [--write PATH]`

- без `--write`: артефакт печатается в ответ — `data.result` = `{kind, record_id, id, artifact, anchors}`;
- с `--write`: сырой артефакт (без front matter) в файл **только вне базы знаний**. Относительный
  путь считается от текущего каталога. Путь внутри любого корня базы (`--root`) —
  `interop.write_inside_dataset` (выход 2), путь к каталогу — `usage.error`;
- без `--apply` — предпросмотр `{path, plan: {target_path, expected_hash, new_hash}, plan_hash}`;
  `--apply --if-hash <plan_hash>` пишет файл атомарно. Существующий файл перезаписывается
  только при совпадении хэша (`write.hash_mismatch`, в том числе если файл изменился между
  сверкой и записью). Файл вне базы не попадает в индекс, историю и `stale`;
- ошибки: `records.not_found`, `interop.wrong_entity_type`, `interop.flow_missing`,
  `interop.no_error_code`, `interop.no_terminal_for_code`, `interop.no_terms`,
  `interop.anchor_failed`, `interop.write_inside_dataset`, `usage.error` (без `--id` для asl/dmn).

## Реестр типов и демо

Отдельного вида документа для выгрузок нет, папок `exports/` в демо нет (волна 1 плана
`agent-friendly-product-spec`, 2026-12-08). Выгрузки демо получаются командой: ASL-машина флоу
`flow:order-placement` (8 состояний), DMN-таблицы правил `rule:{no-funds,gateway-down,account-blocked}-v1`
проекта `shop-demo`, Rasa-глоссарий todoc (`--kind rasa` без `--id`).

## Связанные разделы

- [06-validation-and-diagnostics.md](06-validation-and-diagnostics.md) — `staleness.*`.
- [08-records-and-relations.md](08-records-and-relations.md) — flow/rule/term записи.
- [03-cli-reference.md](03-cli-reference.md) — сигнатура команды.
