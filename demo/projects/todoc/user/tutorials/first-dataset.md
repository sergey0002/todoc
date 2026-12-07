---
id: doc:projects/todoc/user/tutorials/first-dataset.md
title: "Первый датасет: init → документ → validate"
doc_type: tutorial
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: tutorial
audience: ["user", "agent"]
tags: ["tutorial", "docs", "user-docs", "init", "validate"]
---

# Первый датасет: `init` → документ → `validate`

Учебный маршрут на 10 минут. Вы создадите пустой датасет, добавите в него первую
заметку по типу `note` и убедитесь, что `todoc` считает датасет корректным.

## Что получится

Каталог `kb/` — самостоятельный DATA_ROOT с папкой управления `.todoc/`, одной
заметкой `notes/pervaya-zametka.md` и чистым отчётом `validate` (0 диагностик).

## Перед началом

- `todoc` установлен и отвечает на `todoc --version` — см. [установку](installation.md).
- Команды выполняются из любого каталога; путь датасета задаёт `--root`.
- Все записывающие команды `todoc` по умолчанию показывают **план** и ничего не пишут;
  запись происходит только с `--apply`. Это правило review-first — оно одинаково для всех команд.

## Шаги

### 1. Посмотреть план и создать датасет

Без `--apply` команда только показывает, что будет создано, и возвращает `plan_hash`:

```bash doctest
todoc init --root kb --output json
# expect: "applied": false
```

Теперь применяем. `init` создаёт только `.todoc/` (типы, правила, схемы) и `.todocignore`;
ваши файлы он никогда не сканирует и не переносит:

```bash doctest
todoc init --root kb --apply --output json
todoc types list --root kb --output json
# expect: "applied": true
# expect: "type_id": "note"
```

### 2. Создать первую заметку по типу

Документ создаётся из шаблона своего типа — так у него сразу правильная шапка и разделы.
Повторный вызов с тем же путём откажет: `docs new` никогда не перезаписывает файлы.

```bash doctest
todoc docs new --root kb --title "Первая заметка" --doc-type note --dir notes --apply --output json
cat kb/notes/pervaya-zametka.md
# expect: "path": "notes/pervaya-zametka.md"
# expect: ^doc_type: note$
# expect: ^## Суть$
```

### 3. Заполнить текст и зафиксировать правку

Файл — источник истины: его можно править любым редактором. После прямой правки
выполните `todoc sync --apply` — он обновит дату `updated`, запишет событие в журнал,
обновит индекс и проверит документ.

```bash doctest
sed -i 's/<!-- ЗАПОЛНИ.*-->/Моя первая заметка в todoc./' kb/notes/pervaya-zametka.md
todoc sync --root kb notes/pervaya-zametka.md --apply --output json
# expect: "ok": true
```

### 4. Проверить датасет

`validate` проверяет каждый файл по правилам и типам; `status` — краткая сводка индекса.

```bash doctest
todoc validate --root kb --all --output json
todoc status --root kb --output json
# expect: "diagnostic_count": 0
# expect: "documents": 1
```

## Что дальше

- [Первый поиск и чтение](first-search-and-read.md) — как найти нужный раздел, не читая файл целиком.
- [Первая запись и связь](first-record-and-relation.md) — типизированные JSON-записи и рёбра графа.
- [Создать свой тип документа](../howto/create-type.md), когда встроенных `note`/`adr` не хватает.
