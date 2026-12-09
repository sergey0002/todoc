---
id: doc:projects/todoc/user/explanation/type-model.md
title: "Модель типов"
doc_type: explanation
status: active
lang: ru
created: 2026-12-07
updated: 2026-12-08
diataxis: explanation
audience: ["user", "agent", "developer"]
tags: ["explanation", "docs", "user-docs", "types", "config"]
---

# Модель типов

Как todoc понимает, чем является файл, и почему типы — данные, а не код. Как создать тип —
в [how-to](../howto/create-type.md); параметры — в
[состоянии конфигурации](../../state/04-config-and-types.md).

## Пять независимых измерений

Принцип P4 конституции разводит то, что обычно склеивают:

| Измерение | Вопрос | Пример |
|---|---|---|
| `format` | какой синтаксис? | `markdown`, `json`, `csv` |
| `doc_type` | что это за документ по смыслу? | `howto`, `plan`, `bug_report` |
| `dir_type` | какую роль играет папка? | `projects`, `archive` |
| `entity_type` | какого типа JSON-запись? | `cli_command`, `term`, `work_queue` |
| `relation_type` | что значит связь между объектами? | `implements`, `verifies` |

Расширение `.md` не выбирает смысл, а папка `plan/` не переклассифицирует молча каждый
файл в ней: смысл назначают правила.

## Как назначается тип

Правила (`.todoc/rules/document-rules.json`, `directory-rules.json`) сопоставляют путь или
поле `doc_type` во front matter с типом; у каждого правила есть приоритет. В демо, например,
явный `doc_type` во front matter (приоритет 200) сильнее маски папки `user/howto/**`
(100), а та — сильнее общих масок вроде `**/state/*.md` (50). Два правила одного
приоритета на одном пути — ошибка `config.ambiguous_rule`, а не догадка (P13).

Почему файл получил свой тип, показывает `todoc explain-path <путь>`: назначенный тип,
источник решения и совпавшее правило `.todocignore`.

## Из чего состоит тип

Тип — папка `.todoc/<kind>s/<type_id>/` с декларативными файлами:

- `type.json` — id, версия, описание, обязательные разделы (`required_sections`),
  допустимые статусы (`allowed_statuses`), их фазы (`status_phases`), основание
  терминального статуса (`status_basis`), у записей — `path_template` и представления;
- `schema.json` — JSON Schema полей (для документов — поверх общей схемы метаданных
  `document-metadata.schema.json`);
- `template.md` / `template.json` — заготовка для `docs new` и `records create`;
- `prompts/{create,read,edit,delete}.md` — подсказки агенту: когда использовать тип и
  когда нет.

Все они — JSON и Markdown, а не Python (P3, P10): DATA_ROOT не может исполнить код, даже
если его содержимое написал кто-то недоверенный.

## Что проверяется

`validate` проверяет каждый файл по его типу: обязательные разделы документа, схему
front matter и записи, допустимый статус, концы связей (тип связи задаёт, между какими
типами она возможна). `check-config` проверяет сами типы и правила. Имена новых типов —
`snake_case` из 1–2 слов; старые дефисные работают с предупреждением
`config.legacy_type_id`.

## Документы и записи

Документ — Markdown (или JSON-документ) для чтения человеком, с front matter и разделами.
Запись — JSON с `record_id`, `entity_type`, полями схемы и `relations`: узел графа, удобный
для выборок (`records query`) и связей. Код документируется записями (`code_module`,
`cli_command`, `diagnostic_code`…), которые генератор заполняет фактами из исходников, а
человек — смыслом.

## Связанные тексты

- [Проекты и окно чтения](projects-and-window.md)
- [validate находит ошибки](../troubleshooting/validation-errors.md)
- [Создать тип](../howto/create-type.md)
