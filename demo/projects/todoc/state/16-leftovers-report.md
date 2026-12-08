---
created: 2026-11-25
updated: 2026-12-07
id: doc:state-leftovers
title: "Состояние: отчёт по остаткам"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/16-leftovers-report.md"
tags: [state, as-is, состояние, остаткам]
---

# 16. Остатки и связанные работы

Единый CLI выпущен и прошёл приёмку. Актуальные сценарии чтения, фильтрации и записи описаны в [справочнике](03-cli-reference.md), архитектура портов — в [описании хранения](09-storage-and-index.md). [Результаты выпуска](../reports/unified-cli-release.md)

| Направление | Что реализовано | Оставшийся объём |
|---|---|---|
| [Драйверы SQLite](../ideas/sqlite-storage-drivers.md) | Порты индекса, кэша и истории с проверенной подменой | SQLite, FTS, перенос и бэкап по контракту идеи |
| [Граф тегов](../archive/ideas/unified-tags-and-tag-graph.md) | Общий отбор по тегам и атрибутам | Каталог и граф тегов |
| [Подсказки модели](../archive/ideas/cli-model-guidance-and-hint-catalog.md) | Поле `guidance` и русский каталог | Переключение профилей и дополнительные языки |
| [Волновое планирование](../archive/plan/bmad-wave-planning-skills.md) | Базовые статусы, диагностика, планы записи | Команды и процедуры волн из своего плана |
| [Python API для агентов](../../core/guides/python-api-for-agents.md) | Публичный SDK `src/todoc/sdk/` (Этап 17): session, namespaces, batch-планы, `py.typed` | Документация гайд-калаба обновлена под SDK |

Для текущего реестра багов и статусов используйте [каталог дефектов](11-known-issues.md). Связанные идеи сохраняют собственные критерии закрытия.
