---
id: doc:projects/todoc/code/application/folder-config.md
title: "Модуль todoc.application.folder_config"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-16
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-folder-config.json#/facts@sha256:0ed42c21225bf6e881416568b1b907475d264ee1abbb072bbcca9fb9b4512c53"]
---

# Модуль `todoc.application.folder_config`

## Ответственность

Самоописание папок `.config.json`: загрузка, проверка (включая `enabled: false` для скрытия папки), кросс-папочные коллизии псевдонимов и скоринг папок по запросу.

Файл `src/todoc/application/folder_config.py` (строк кода: 331), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `FolderConfig` (класс) — Одна папка с валидным конфигом: ключ — rel-путь папки от DATA_ROOT.
- `load_folder_configs` — Прочитать все ``.config.json``: ``(configs по rel-пути папки, diagnostics)``.
- `check_config_text` — Проверить текст одного ``.config.json`` (тот же код, что у ``validate``).
- `validate_folder_configs` — Полная валидация конфигов папок: load-диагностики + cross-папочные (alias_collision).
- `score_folder_configs` — Фаза A: детерминированный скоринг папок по запросу (без зависимостей).

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.domain.projects`](../../code/domain/projects.md).

## Инварианты

- Конфиги читаются на лету, постоянного индекса папок нет.
- Отсутствие конфига — не ошибка.
- Fail-open на вывод, fail-closed на валидацию: битый конфиг выпадает из вывода, но виден в `validate`.

## Подводные камни

- Неизвестное поле — `folder.config.unknown_field`; повтор псевдонима в разных папках — `folder.config.alias_collision`.
- `enabled` — только boolean; иначе `folder.config.bad_type`, конфиг fail-open исключается из применения (`enabled: false` скрывает папку и потомков в выборках).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`folder.config.alias_collision`](../../records/diagnostics/folder-config-alias-collision.json), [`folder.config.bad_alias`](../../records/diagnostics/folder-config-bad-alias.json), [`folder.config.bad_order`](../../records/diagnostics/folder-config-bad-order.json), [`folder.config.duplicate_alias`](../../records/diagnostics/folder-config-duplicate-alias.json), [`folder.config.invalid_json`](../../records/diagnostics/folder-config-invalid-json.json), [`folder.config.unknown_field`](../../records/diagnostics/folder-config-unknown-field.json).

## Связи

- Запись: [`code_module:todoc-application-folder-config`](../../records/code_modules/application-folder-config.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_tags_cli.py`, `tests/unit/test_bugfixes_unit.py`, `tests/unit/test_folder_config.py`, `tests/unit/test_folder_config_check.py`, `tests/unit/test_folderize.py`, `tests/unit/test_ignore_integration.py`, `tests/unit/test_read.py`, `tests/unit/test_visibility.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
