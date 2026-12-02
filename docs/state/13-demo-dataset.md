# 13. Демо-датасет

[HOME](../../demo/HOME.md) — карта переносимого DATA_ROOT. Демо содержит 511 индексируемых документов, 75 заигноренных файлов (`.todocignore` для вспомогательных скриптов и шаблонов паков скилов) и 216 типизированных записей. Реестр содержит 27 типов папок, 33 типа документа, 25 типов записей и 18 типов отношений. Тип живой очереди `work_queue` в демо намеренно не установлен: существующий датасет получает его только явной командой `todoc queues types install` (новый `init` ставит пакет сам). Перед использованием счётчиков перепроверьте их командами ниже.

```bash
todoc --root demo validate --all
todoc --root demo index rebuild --preview
todoc --root demo types list
todoc --root demo docs list --type 'plan|idea|bug_report' --fields id,path,title,status
todoc --root demo skills tree
```

| Раздел | Что демонстрирует |
|---|---|
| [Идеи](../../demo/ideas), [планы](../../demo/plan) и [состояние](../../demo/state) | Жизненный цикл `idea → plan → state` (`state_doc`), метаданные и выборки |
| [Архив](../../demo/archive) | Холодный архив отработанных артефактов (`dir_type: archive`, скрыт по умолчанию при `--scope active`) |
| [Баги](../../demo/bugs) | Воспроизводимость, состояние дефекта и фиксы |
| [Записи](../../demo/records) и [изменения](../../demo/changes) | Типы сущностей, отношения, дельты и проверяемый apply |
| [Скилы](../../demo/skills) | Вложенное хранилище, конфигурация разделов, mute и навигация |
| [Экспорты](../../demo/exports) | Производные артефакты и `derived_from` |
| [Профиль метаданных](../../demo/.todoc/document-metadata.schema.json) | Общие поля Markdown и JSON-документов |

История и артефакты демо не входят в числа командных возможностей. Подробности завершённого плана единого CLI перенесены в [сводку выпуска](../../demo/notes/unified-cli-release.md).

[Схемы](04-config-and-types.md) · [Правила эксплуатации](12-agent-operations.md)
