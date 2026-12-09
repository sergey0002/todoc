---
id: doc:projects/todoc/user/troubleshooting/not-found-and-scope.md
title: "Документ или запись «не найдены»"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "projects", "search"]
---

# Документ или запись «не найдены»

## Симптом

Команда чтения отвечает `ok: false` и exit 3 или 4, хотя файл точно лежит в датасете:
`docs read`, `records read`, `relations …`, `tags set` или `queues read` «не видят» объект.
Иногда наоборот — поиск возвращает пустой список без ошибки.

## Коды диагностик

| Код | Exit | Что означает |
|---|---|---|
| `docs.not_found` | 3 | Документа с таким id или путём нет в окне чтения |
| `records.not_found`, `record.not_found` | 3 | Записи с таким `record_id` нет в окне |
| `resolve.not_found` | 3 | Ссылка не разрешилась ни во что |
| `project.out_of_scope` | 4 | Объект есть, но лежит в проекте вне окна |
| `project.not_found` | 3 | Проекта из `--project` нет в `projects/` |
| `docs.ambiguous_id`, `records.ambiguous_id` | 3 | Один id объявлен в нескольких файлах |
| `queue.not_found` | 3 | Очереди (или её этапа) с таким id нет |

Полные тексты — в [справочнике диагностик](../../references/diagnostics.md).

## Причины

1. **Окно проектов.** В раскладке `projects` команда по умолчанию видит только `core`
   и проект-фокус. Без фокуса и без `--project` документы прикладных проектов «исчезают»:
   прямое чтение по id отвечает `project.out_of_scope`, поиск — пустым списком.
2. **Неверный id.** Id документа — значение `id:` во front matter (`doc:…`), а не имя
   файла; у записей — `record_id` с префиксом проекта (`cli_command:todoc-…`).
3. **Опечатка в slug проекта** — `project.not_found`.
4. **Дубли id** после копирования файла — движок не выбирает «правильный» сам.
5. **Устаревший индекс** после массовой правки без `sync` — новые файлы ещё не видны
   поиску (прямое чтение по пути их видит).

Воспроизведение: несуществующий id, неизвестный проект и документ вне окна.

```bash doctest
todoc docs read --root demo --project todoc --id doc:nope --output json
# expect-exit: 3
# expect: "code": "docs.not_found"
```

```bash doctest
todoc docs read --root demo --project nope --id doc:home --output json
# expect-exit: 3
# expect: "code": "project.not_found"
```

```bash doctest
todoc docs read --root demo --id doc:projects/todoc/user/howto/tags.md --output json
# expect-exit: 4
# expect: "code": "project.out_of_scope"
```

## Решение

1. Подключите проект: разово `--project <slug>` (или `--all-projects` для чтения всего
   датасета), постоянно — `todoc project use <slug> --root demo --apply`. Подробно —
   [проекты и окно чтения](../howto/projects-and-window.md).
2. Найдите точный id поиском в том же окне и читайте по нему:

```bash doctest
todoc docs search --root demo --project todoc --query "теги" --limit 3 --output json
todoc docs read --root demo --project todoc --id doc:projects/todoc/user/howto/tags.md --fields title --output json
# expect: "title": "Теги: каталог и правка"
```

3. Для записей сверяйте `record_id` через `todoc records list --entity-type <тип>
   --project <slug>`.
4. Дубли id покажет `todoc validate --all`; оставьте id у одного файла.
5. После правок мимо CLI выполните `todoc sync --apply` или `todoc index rebuild --apply`.
6. Команды без флагов окна (`docs links`, `docs suggest`) сужайте через
   `--within projects/<slug>` — см. [[bug-scope-flags-inconsistent]].
