---
id: doc:projects/todoc/user/tutorials/first-search-and-read.md
title: "Первый поиск и чтение"
doc_type: tutorial
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: tutorial
audience: ["user", "agent"]
tags: ["tutorial", "docs", "user-docs", "search", "read"]
---

# Первый поиск и чтение

Учебный маршрут по демо-датасету репозитория. Вы найдёте документ по словам,
посмотрите его оглавление и прочитаете один раздел — ровно столько текста, сколько нужно.

## Что получится

Навык трёх команд чтения: `docs search` (найти), `docs read --fields headings`
(оглавление) и `docs read --section` (один раздел). Агент, который читает так, тратит
в десятки раз меньше контекста, чем при чтении файла целиком.

## Перед началом

- Нужен клон репозитория `todoc`: демо-датасет лежит в `demo/`; команды выполняются из
  корня клона.
- Демо разбит на проекты (`projects/<slug>/`). Чтение по умолчанию видит только проект
  `core`; чтобы читать документацию движка, добавьте `--project todoc` (подробнее —
  [проекты и окно чтения](../howto/projects-and-window.md)).

## Шаги

### 1. Найти документ по словам

`docs search` ищет по тексту и метаданным и возвращает путь, тип, заголовок раздела и
фрагмент с совпадением:

```bash doctest
todoc docs search --root demo --project todoc --query "очередь работ" --limit 3 --output json
# expect: "ok": true
# expect: "matched_terms"
```

### 2. Сузить поиск по типу

Фильтр `--doc-type` оставляет документы одного типа — например, только срезы состояния:

```bash doctest
todoc docs list --root demo --project todoc --doc-type state_doc --output json
# expect: "doc_type": "state_doc"
# expect: "path": "projects/todoc/state/README.md"
```

### 3. Посмотреть оглавление

Вместо чтения всего файла запросите только заголовки — у каждого есть `anchor`:

```bash doctest
todoc docs read --root demo --project todoc --id doc:state-readme --fields headings --output json
# expect: "headings"
# expect: "anchor"
```

### 4. Прочитать один раздел

```bash doctest
todoc docs read --root demo --project todoc --id doc:state-readme --section "Разделы" --output json
# expect: "ok": true
# expect: 01-overview
```

### 5. Понять, по какому правилу живёт файл

`explain-path` показывает тип и правило, которые `todoc` применил к пути:

```bash doctest
todoc explain-path --root demo projects/todoc/state/README.md --output json
# expect: "doc_type": "state_doc"
# expect: "rule_source"
```

## Что дальше

- [Найти и прочитать раздел](../howto/read-section.md) — рецепт со всеми фильтрами.
- [Первая запись и связь](first-record-and-relation.md).
- Объяснение модели: [DATA_ROOT и «файлы — истина»](../../state/09-storage-and-index.md).
