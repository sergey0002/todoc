---
id: doc:projects/todoc/user/troubleshooting/validation-errors.md
title: "validate находит ошибки в документах и записях"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "validation", "diagnostics"]
---

# validate находит ошибки в документах и записях

## Симптом

`todoc validate --all` отвечает exit 3 и списком `diagnostics`; `sync --apply` отказывается
финализировать правку (`sync.validation_failed`); `docs move` и `migrate-flat` не стартуют
(`move.baseline_invalid`, `migration.baseline_invalid`).

## Коды диагностик

| Код | Что не так |
|---|---|
| `markdown.section.missing`, `markdown.section.empty` | нет раздела (или подразделов), обязательных для типа документа |
| `markdown.link.target_missing`, `markdown.link.target_ignored` | битая локальная ссылка или ссылка на исключённый файл |
| `markdown.front_matter.yaml_unsafe`, `markdown.front_matter.duplicate_key` | front matter вне безопасного YAML-профиля или с повтором ключа |
| `document.schema_violation` | front matter нарушает общую схему метаданных или схему типа |
| `docs.status_not_allowed`, `status.basis_missing` | статус вне `allowed_statuses`; терминальный статус без основания (warning) |
| `markdown.tags_invalid` | теги нарушают правило 0–8 kebab-тегов |
| `record.schema_violation`, `record.missing_field` | запись нарушает JSON Schema своего типа |
| `relation.dangling_target`, `relation.unknown_type` | цель связи не существует или тип связи не объявлен |
| `docs.ambiguous_id`, `record.duplicate_id` | один id в нескольких файлах |

Каждая диагностика несёт `path`, `location` (строка и колонка или JSON Pointer), `evidence`
и, если исправление однозначно, `suggested_fixes`.

## Причины

- Документ создан не по типу: файл скопирован руками или тип сменился правилом папки, и
  обязательных разделов нового типа нет.
- Файл переименовали или перенесли мимо `docs move` — входящие ссылки и связи остались на
  старый путь.
- Front matter правили руками: многострочные значения, YAML-якоря, повтор ключа.
- Схема типа изменилась (новое обязательное поле, закрытый enum статусов), а старые
  документы и записи под неё не приведены.

Воспроизведение: how-to без обязательных разделов и с битой ссылкой.

```bash doctest
cat > demo/projects/todoc/user/howto/broken.md <<'MD'
---
id: doc:projects/todoc/user/howto/broken.md
title: "Сломанный рецепт"
lang: ru
created: 2026-12-07
updated: 2026-12-07
---

# Сломанный рецепт

## Задача

См. [описание](nope.md).
MD
todoc validate --root demo --all --output json
# expect-exit: 3
# expect: "code": "markdown.link.target_missing"
# expect: Required section missing: ## Рецепт
```

## Решение

1. Читайте диагностики по одной: `path` и `location` указывают место, `message` — что
   ожидалось. Обязательные разделы и поля типа показывает `todoc types show <тип>`.
2. Если у диагностики есть `suggested_fixes`, примените исправление по её `id`:
   `todoc fix --diagnostic <id> --preview`, затем `--apply --if-hash <хэш>`.
3. Иначе исправьте файл (`docs edit` или вручную) и финализируйте `sync --apply`:

```bash doctest
cat > demo/projects/todoc/user/howto/broken.md <<'MD'
---
id: doc:projects/todoc/user/howto/broken.md
title: "Сломанный рецепт"
lang: ru
created: 2026-12-07
updated: 2026-12-07
---

# Сломанный рецепт

## Задача

Пример исправленного документа.

## Рецепт

Шаги.

## Проверка

`validate` без ошибок.

## Подводные камни

Нет.
MD
todoc sync --root demo --project todoc --apply projects/todoc/user/howto/broken.md --output json
todoc validate --root demo --all --output json
# expect: "ok": true
```

4. Битые ссылки после переноса ищите `todoc docs links --root demo --within projects/<slug>`;
   впредь переносите файлы `docs move` — она переписывает входящие ссылки.
5. После изменения схемы типа пройдитесь `todoc types metadata` и `validate --all` и
   приведите документы к новой схеме до следующих записей.

См. также: [здоровье датасета](../howto/diagnose-dataset.md),
[модель типов](../explanation/type-model.md).
