---
created: 2026-11-24
updated: 2026-12-02
id: doc:state-demo
title: "Состояние: демо-датасет"
doc_type: state_doc
status: active
lang: ru
source: docs/state/13-demo-dataset.md
copied: true
tags: [state, as-is, состояние, датасет]
---

# 13. Демо-датасет

[HOME](../HOME.md) — карта переносимого DATA_ROOT. Демо содержит 512 индексируемых документов, 75 заигноренных файлов (`.todocignore` для вспомогательных скриптов и шаблонов паков скилов) и 216 типизированных записей. Реестр содержит 27 типов папок, 33 типа документа, 25 типов записей и 18 типов отношений. Тип живой очереди `work_queue` в демо намеренно не установлен: существующий датасет получает его только явной командой `todoc queues types install` (новый `init` ставит пакет сам). Перед использованием счётчиков перепроверьте их командами ниже.

```bash
todoc --root demo validate --all
todoc --root demo index rebuild --preview
todoc --root demo types list
todoc --root demo docs list --type 'plan|idea|bug_report' --fields id,path,title,status
todoc --root demo skills tree
```

| Раздел | Что демонстрирует |
|---|---|
| Идеи, планы и состояние | Жизненный цикл `idea → plan → state` (`state_doc`), метаданные и выборки |
| Архив | Холодный архив отработанных артефактов (`dir_type: archive`, скрыт по умолчанию при `--scope active`) |
| Баги | Воспроизводимость, состояние дефекта и фиксы |
| Записи и изменения | Типы сущностей, отношения, дельты и проверяемый apply |
| Скилы | Вложенное хранилище, конфигурация разделов, mute и навигация |
| Экспорты | Производные артефакты и `derived_from` |
| Профиль метаданных | Общие поля Markdown и JSON-документов |

История и артефакты демо не входят в числа командных возможностей. Подробности завершённого плана единого CLI перенесены в [сводку выпуска](../notes/unified-cli-release.md).

[Схемы](04-config-and-types.md) · [Правила эксплуатации](12-agent-operations.md)
