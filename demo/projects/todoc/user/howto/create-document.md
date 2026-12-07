---
id: doc:projects/todoc/user/howto/create-document.md
title: "Создать документ по типу"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "docs-new", "templates"]
---

# Создать документ по типу

## Задача

Завести новый документ с правильной шапкой (front matter) и обязательными разделами
своего типа — так, чтобы `validate` сразу его принимал.

## Рецепт

1. Выберите тип и посмотрите, что он требует (разделы, статусы, поля):

```bash doctest
todoc init --root kb --apply --output json > /dev/null
todoc types show --root kb adr --output json
# expect: "type_id": "adr"
```

2. Посмотрите план и создайте документ. Путь задаёт `--dir` (имя файла — slug заголовка)
   или `--path` (полный путь). Существующий файл не перезаписывается:

```bash doctest
todoc docs new --root kb --doc-type adr --title "Хранить данные в файлах" --dir decisions --output json
todoc docs new --root kb --doc-type adr --title "Хранить данные в файлах" --dir decisions --apply --output json
# expect: "target_path": "decisions/hranit-dannye-v-faylah.md"
# expect: "applied": true
```

3. Заполните разделы (любым редактором) и зафиксируйте правку — см.
   [правка и `sync`](edit-and-sync.md).

Дополнительные поля шапки передаются JSON-файлом `--attributes-file`; в
многопроектном датасете добавьте `--project <slug>`, чтобы документ лёг в нужный проект.

## Проверка

```bash doctest
todoc validate --root kb --all --output json
todoc docs list --root kb --doc-type adr --output json
# expect: "diagnostic_count": 0
# expect: "title": "Хранить данные в файлах"
```

## Подводные камни

- `docs.target_exists` — файл уже есть: `docs new` только создаёт.
- `validate` ругается на пустые разделы с подсказкой `<!-- ЗАПОЛНИ … -->` у некоторых
  типов — удалите подсказки, когда пишете текст.
- Тип не найден — проверьте `todoc types list --root kb`; свой тип заводится по рецепту
  [создать тип](create-type.md).
