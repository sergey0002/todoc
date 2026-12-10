---
id: doc:projects/todoc/code/application/placement.md
title: "Модуль todoc.application.placement"
doc_type: module_doc
lang: ru
created: 2026-12-08
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-placement.json#/facts@sha256:9c7ce02cefd5c12f33aac97f360472476b31d4ada913c710fc7e1166c1d4c110"]
---

# Модуль `todoc.application.placement`

## Ответственность

Проверка размещения: объявленный в шапке `doc_type` документа против `allowed_doc_types` вида его папки (`folder.doc_type_not_allowed`).

Файл `src/todoc/application/placement.py` (строк кода: 146), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `allowed_doc_types` — The ``allowed_doc_types`` of ``dir_type``, or ``None`` when the folder kind is unrestricted.
- `suggest_folder` — Nearest non-archived folder of the same project whose kind allows ``doc_type``.
- `placement_diagnostics` — ``folder.doc_type_not_allowed`` for every document whose declared type its folder does not allow.
- `blocking_errors` — Errors that make a writer refuse: everything except :data:`NON_BLOCKING_CODES`.
- `main_doc_types` — ``folder -> doc_type`` of its same-named main file ``<folder>/<basename>.md`` (only folders that have one).

Константы: `CODE` — сам код; `NON_BLOCKING_CODES` — коды, которые гейт и `validate` видят как
ошибки, а писатели не считают блокирующими: сам код размещения и три ошибки `planning.*` (`planning.NON_BLOCKING`, волна 18).

Импортирует модули todoc: [`todoc.application.planning`](../../code/application/planning.md), [`todoc.application.validator`](../../code/application/validator.md).

## Инварианты

- Это проверка, а не запрет (П1, AD-24): `sync`/`validate` дают ошибку, писатели (`docs move`, `folderize`, `migrate`) считают только `blocking_errors`, предпросмотры `docs new`/`docs move` показывают то же предупреждением с подсказкой.
- Проверяется только вид из шапки; вид, назначенный правилом папки, JSON-записи, архив и папки без `allowed_doc_types` не ограничены.

## Подводные камни

- Подсказка переноса (`suggested_fixes[0].replacement`) берёт ближайшую неархивную папку того же проекта; если такой нет — сообщение называет виды папок, которые разрешают вид документа.
- Новый код, который отказывает по ошибкам датасета, должен звать `blocking_errors`, иначе ручная раскладка заблокирует запись.
- `main_doc_types` считает главным только `<папка>/<имя папки>.md`: `x/y.md` и `x/x.json` вид папки не задают (волна 18).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`folder.doc_type_not_allowed`](../../records/diagnostics/folder-doc-type-not-allowed.json).

## Связи

- Запись: [`code_module:todoc-application-placement`](../../records/code_modules/application-placement.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md); [`capability:todoc-identity-placement`](../../records/capabilities/todoc-identity-placement.json), спека — [identity-placement](../../specs/identity-placement/spec.md); [`capability:todoc-paths-navigation`](../../records/capabilities/todoc-paths-navigation.json), спека — [paths-navigation](../../specs/paths-navigation/spec.md).
- Используется в: [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/cli/test_cli_placement.py`, `tests/unit/test_placement.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md), решение AD-24 в [каркасе архитектуры](../../architecture/architecture-spine.md).
