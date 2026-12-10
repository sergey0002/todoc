---
id: doc:projects/todoc/user/troubleshooting/history-and-revert.md
title: "История: ревизия недоступна, откат конфликтует"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "history", "revert"]
---

# История: ревизия недоступна, откат конфликтует

## Симптом

`todoc show <rev>`, `todoc diff` или `todoc revert <rev>` отвечают exit 6 «содержимое на этой
ревизии недоступно»; откат предупреждает, что сотрёт более поздние правки; `history gc` или
`history export` сообщают о неполной операции; `blame` или `log --path` отдают пустой список с
предупреждением.

## Коды диагностик

| Код | Что означает |
|---|---|
| `history.revision_unknown` | ревизия неизвестна или журнал не хранит состояние файла на ней (exit 6) |
| `history.object_missing`, `history.object_corrupt` | снимок содержимого утрачен (после `history gc`) или повреждён |
| `history.range_conflict` | после откатываемой ревизии файл менялся (warning) |
| `history.path_not_found` | `blame`/`log --path`: пути нет ни в датасете, ни в журнале — опечатка или путь от cwd (warning) |
| `history.section_not_found` | `blame`/`log --section`: раздела нет в текущем файле (warning) |
| `history.revision_missing` | `records undo-relation`: ребро было в записи с создания |
| `history.journal_invalid`, `history.journal_truncated_line`, `history.journal_unreadable` | журнал повреждён или обрезан |
| `history.tagged_revision` | очистка задела ревизии с метками |
| `history.backup_incomplete`, `history.cleanup_incomplete` | экспорт или очистка завершились частично |
| `write.history_failed`, `index.history_failed` | файл или индекс опубликованы, а событие истории не записалось |

## Причины

Журнал `.todoc/history/journal.jsonl` пишет событие **на каждую запись файла** и хранит
только образ «до». Поэтому состояние файла на ревизии R известно, только если после R была
ещё одна запись через todoc или если R — текущее состояние. Правка руками с последующим
`sync` фиксирует факт изменения, но прежнего содержимого журнал не видел. Метки и
`history gc` ограничивают объём: затёртый снимок честно отвечает `history.object_missing`,
а не выдумывает содержимое.

Воспроизведение: неизвестная ревизия.

```bash doctest
todoc show deadbeef0000 --root demo --path projects/todoc/user/howto/tags.md --output json
# expect-exit: 6
# expect: "code": "history.revision_unknown"
```

## Решение

1. Возьмите ревизию из журнала файла, а не из памяти:

```bash doctest
todoc log --root demo --path projects/todoc/HOME.md --output json
# expect: "ok": true
```

2. Правьте через `docs edit`/`records edit`, а не руками, если хотите откатываться к
   промежуточным версиям.
3. `history.range_conflict`: посмотрите `todoc diff --path <путь>`; если откат всё же нужен —
   примените его осознанно, иначе откатывайте более позднюю ревизию.
4. Ребро, которое было в записи с создания, удаляйте патчем `records edit`, а не
   `undo-relation`.
5. Журнал — невосстановимые данные: регулярно делайте `todoc history export --to <папка>
   --apply` (папка внутри DATA_ROOT, путь относительный) или копируйте `.todoc/history/`.
6. После `write.history_failed` файл уже записан — прочитайте его, сверьте хэш и проверьте
   права на `.todoc/history/` перед следующей записью.
7. `history.path_not_found` или `history.section_not_found` при пустом `blame`/`log`: путь
   истории — от DATA_ROOT (`projects/todoc/HOME.md`, не `demo/projects/todoc/HOME.md`;
   сообщение подсказывает такой путь), заголовок раздела возьмите из
   `docs read --fields headings`:

```bash doctest
todoc log --root demo --path demo/projects/todoc/HOME.md --output json
# expect: "history.path_not_found"
# expect: 'projects/todoc/HOME\.md'
```

См. также: [история и откат](../howto/history-and-revert.md),
[история и поколения индекса](../explanation/history-and-index.md).
