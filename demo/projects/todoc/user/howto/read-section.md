---
id: doc:projects/todoc/user/howto/read-section.md
title: "Найти и прочитать раздел"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "search", "read"]
---

# Найти и прочитать раздел

## Задача

Получить из базы знаний ровно нужный фрагмент — раздел документа, его оглавление или
несколько строк, — не читая файлы целиком и не тратя контекст агента.

## Рецепт

1. Найдите кандидатов. `docs search` ищет по тексту; фильтры `--doc-type`, `--status`,
   `--tag-in`, `--attr-<поле>` применяются до пагинации:

```bash doctest
todoc docs search --root demo --project todoc --query "review-first" --doc-type state_doc --limit 3 --output json
# expect: "doc_type": "state_doc"
# expect: "heading_path"
```

2. Без поисковой фразы — список по метаданным (`docs list`) или дерево папок (`docs tree`):

```bash doctest
todoc docs list --root demo --project todoc --doc-type spec_doc --output json
todoc docs tree --root demo --project todoc --depth 2 --output json
# expect: "doc_type": "spec_doc"
# expect: "folder:projects/todoc"
```

3. Посмотрите оглавление и прочитайте один раздел. `--section` принимает текст
   заголовка (с уровнем `## …` или без него):

```bash doctest
todoc docs read --root demo --project todoc --id doc:state-readme --fields headings --output json
todoc docs read --root demo --project todoc --id doc:state-readme --section "Разделы" --output json
# expect: "anchor"
# expect: 01-overview
```

4. Нужен короткий ответ — ограничьте текст бюджетом в символах:

```bash doctest
todoc docs read --root demo --project todoc --id doc:state-readme --fields text --budget 300 --output json
# expect: "budget"
# expect: "text_truncated": true
```

## Проверка

В ответе `ok: true`, в `data.result` — путь, тип и текст запрошенного фрагмента;
`data.meta.budget.text_truncated` говорит, был ли текст обрезан бюджетом.

## Подводные камни

- `docs.not_found` — неверный `--id` или документ вне окна чтения: добавьте
  `--project <slug>` или `--all-projects` (см. [проекты и окно](projects-and-window.md)).
- `edit.section_not_found` / пустой раздел — заголовок не совпал; сначала запросите
  `--fields headings`.
- Неизвестный `--doc-type` в `docs search` даёт пустой результат с предупреждением,
  а не ошибку ([[bug-unknown-search-filter-silent-empty]]) — сверяйтесь с `todoc types list`.
