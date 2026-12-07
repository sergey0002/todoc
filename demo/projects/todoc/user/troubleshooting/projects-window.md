---
id: doc:projects/todoc/user/troubleshooting/projects-window.md
title: "Ошибки окна проектов и раскладки"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "projects", "layout"]
---

# Ошибки окна проектов и раскладки

## Симптом

Команда записи отказывает с exit 3 или 4, указывая на проект: «нет фокуса», «core только
для чтения», «окно только для чтения»; новый файл не создаётся «вне проекта»; `migrate-flat`
или `project init` предупреждают о смене раскладки.

## Коды диагностик

| Код | Exit | Что означает |
|---|---|---|
| `project.not_selected` | 3 | запись без проекта-фокуса |
| `project.core_readonly` | 4 | запись в неявно подключённый `core` |
| `project.all_projects_readonly` | 4 | запись при `--all-projects` |
| `project.outside_projects`, `layout.outside_projects` | 3 | файл вне `projects/<slug>/` |
| `project.out_of_scope` | 4 | путь в проекте вне окна |
| `project.core_protected` | 3 | попытка убрать `core` из окна |
| `project.invalid_slug`, `project.exists`, `project.not_found` | 3 | ошибки в slug |
| `project.layout_switch` | warning / 2 | первый проект переключит плоский датасет на `projects` |
| `layout.not_projects`, `layout.already_projects`, `layout.explicit_flat` | 3 | команда не подходит к текущей раскладке |

## Причины

В раскладке `projects` каждый файл принадлежит проекту, а каждая команда работает в
**окне**: `core` (разделяемые `harness/`, `guides/`, `glossary/`, `constitution/`) плюс
проект-фокус. Фокус берётся из `--project`, переменной `TODOC_PROJECT` или из стейта
(`project use`). Без фокуса читать можно только `core`, а писать — некуда. `core`
подключается неявно и только для чтения: изменить его можно лишь явным `--project core`.
`--all-projects` расширяет только чтение.

Воспроизведение: создание документа без фокуса.

```bash doctest
todoc docs new --root demo --doc-type howto --title "Проба" --output json
# expect-exit: 3
# expect: "code": "project.not_selected"
```

## Решение

1. Выберите проект для одного вызова (`--project todoc`) или для сессии:

```bash doctest
todoc project use todoc --root demo --output json
# expect: "focus_project": "todoc"
```

   Без `--apply` это предпросмотр; примените его, как подскажет `next_actions`.
2. Для записи в `core` передайте `--project core` явно — неявной записи в разделяемые
   данные нет намеренно.
3. Для чтения нескольких проектов используйте `--projects 'a|b'` или `--all-projects`, а
   для записи — снова один фокус.
4. Новый файл кладите внутрь `projects/<slug>/`. Файлы, оставшиеся вне `projects/` после
   ручных правок, перенесите `docs move`.
5. Перевод плоского датасета — `todoc project migrate-flat --into <slug>
   [--extract-core]`: предпросмотр, затем `--apply --if-hash <plan_hash>`; первый
   `project init` в плоском датасете требует `--allow-layout-switch`.

См. также: [проекты и окно чтения](../howto/projects-and-window.md),
[объяснение окна](../explanation/projects-and-window.md).
