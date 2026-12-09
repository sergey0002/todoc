---
created: 2026-11-24
updated: 2026-12-09
id: doc:state-demo
title: "Состояние: демо-датасет"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/13-demo-dataset.md"
tags: [state, as-is, состояние, датасет]
---

# 13. Демо-датасет

[HOME](../HOME.md) — карта проекта `todoc`. `demo/` — переносимый DATA_ROOT из пяти проектов
(`demo/projects/<slug>/`, плоская раскладка переведена командой `todoc project migrate-flat`).
Число документов, записей и типов реестра `demo/.todoc/` (типы папок, документов, записей,
отношений) — в [счётчиках](counters.generated.md); страницу целиком пишет `tools/gen_code_docs.py counters`.
Архивные папки (`dir_type: archive`) скрыты при `--scope active`. Тип живой очереди `work_queue`
в демо установлен (`demo/.todoc/entity_types/work_queue/`; очереди — `projects/todoc/queues/`);
другой существующий датасет получает его явной командой `todoc queues types install` (новый
`init` ставит пакет сам). Перед использованием счётчиков перепроверьте их командами ниже.

```bash
todoc --root demo validate --all
todoc --root demo index rebuild --preview
todoc --root demo types list --limit 200
todoc --root demo project list
todoc --root demo docs list --project todoc --doc-type 'plan|idea|bug_report' --fields id,path,title,status
todoc --root demo skills tree
```

## Проекты

| Проект | Документы (Markdown / записи) | Что содержит |
|---|---|---|
| [`todoc`](../HOME.md) | 474 / 1082 | Идеи, планы, состояние, баги, архив, справочники кода, спецификации, записи |
| [`core`](../../core/HOME.md) | 81 / — | Общее для всех проектов: скил `todoc`, vault скилов, глоссарий, гайды; запись — только с `--project core` |
| [`skill-manager`](../../skill-manager/HOME.md) | 7 / 140 | Документация пакета `packages/skill-manager` |
| [`session-mining`](../../session-mining/HOME.md) | 7 / 85 | Документация пакета `packages/session-mining` |
| [`shop-demo`](../../shop-demo/HOME.md) | 8 / 14 | Учебный предметный пример: записи, изменения, потоки, экспорты |

## Разделы проекта `todoc`

| Раздел | Что демонстрирует |
|---|---|
| Идеи (`ideas/`), планы (`plan/`) и [состояние](README.md) | Жизненный цикл `idea → plan → state` (`state_doc`), метаданные и выборки; в `plan/` — только планы (`plan`, `after_plan`, `roadmap`) |
| Конституция (`constitution/`), исследования (`.research/`), аудиты (`audits/`), заметки (`notes/`) | Папки со списком допустимых видов (`allowed_doc_types`): конституция продукта, исследования и конкурентный анализ, отчёты аудита (`audit_report`, в том числе [бенчмарк качества](../audits/benchmark.md)), заметки; нарушение — `folder.doc_type_not_allowed` |
| Объяснения (`user/explanation/`) | Вид `explanation`: текст «почему так», обязательный раздел «Связанные тексты» |
| Архив (`archive/`: `plan/`, `ideas/`, `tasks/`, `audits/`, `refactoring-cli/`) | Холодный архив отработанных артефактов (`dir_type: archive`, скрыт по умолчанию при `--scope active`) |
| Баги (`bugs/`, закрытые — `bugs/archive/`) | Воспроизводимость, состояние дефекта и фиксы; закрытые отчёты переносятся в `bugs/archive/` автоматически (`tools/bug_acceptance.py --close-fixed`) |
| Записи (`records/`) и изменения (`shop-demo/changes/`) | Типы сущностей, отношения, дельты и проверяемый apply |
| Скилы (`core/harness/skills/`) | Вложенное хранилище, конфигурация разделов, mute и навигация |
| Роли субагентов (`core/harness/agents/`) | Восемь документов `agent_role` (вид папки `agents`): `orchestrator`, `researcher`, `context-manager`, `planner`, `auditor`, `coder`, `reviewer`, `tester`; из них `tools/gen_kilo_agents.py` собирает `.kilo/agents/*.md` |
| [Справочник CLI](../references/cli/README.md) | Витрины `generated: true` из записей кода (`tools/gen_code_docs.py`) |
| Профиль метаданных (`demo/.todoc/document-metadata.schema.json`) | Общие поля Markdown и JSON-документов |

История и артефакты демо не входят в числа командных возможностей. Подробности завершённого плана единого CLI перенесены в [сводку выпуска](../reports/unified-cli-release.md).

[Схемы](04-config-and-types.md) · [Правила эксплуатации](12-agent-operations.md)
