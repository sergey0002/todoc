---
id: "doc:projects/todoc/bugs/bug-docs-tree-error-result-shape-items-empty.md"
title: "docs tree — форма data.result зависит от исхода: успех tree = {root}, ошибка = {items: []}; error-path result не специфицирован и читается как пустая валидная выборка"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 500
tags: [bugs, bug-report, docs-tree, envelope, error-path]
legacy_id: "BUG-128"
---

# docs tree — форма data.result зависит от исхода: успех tree = {root}, ошибка = {items: []}; error-path result не специфицирован и читается как пустая валидная выборка

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-tree-error-result-shape-items-empty |
| Компонент | cli |
| Обнаружено | 2026-12-07 — живая проверка сгруппированного поиска (docs tree / skills tree) по вопросу «группировка файлов по типам папок» |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

В tree-виде успех несёт дерево в `data.result.root` (ключа `items` в result
нет), а при `ok: false` (`usage.unknown_value`, `project.out_of_scope`) тот же
`data.result` = `{items: []}` — то же значение, что и у list-команд на
error-пути. Потребитель, читающий `result.root`, получает `undefined`;
`result.items = []` без проверки `ok` выглядит как «валидное пустое дерево»,
хотя это ошибка вызова. Фактическое поведение единообразно для всех
проверенных команд (docs read, docs list, docs tree — `{items: []}` на
error-пути, включая docs read, чей успех — объект документа без `items`), но
контрактом не специфицировано: глоссарий конверта
(`projects/core/glossary/envelope.md`) задаёт только пять ключей верхнего
уровня и молчит о содержимом `data.result` при `ok: false`. Категория:
неопределённость контракта + уровень сигнала.

## Шаги воспроизведения

1. `todoc docs tree --project todoc --depth 2 --limit 20 --root demo --output json`
   → `ok: true`, `data.result` = `{root: {...}}` (ключа `items` нет).
2. `todoc docs tree --project todoc --dir-type "bug|flow" --output json --root demo`
   → `ok: false`, `usage.unknown_value` (exit 2),
   `data.result` = `{items: []}`.
3. `todoc docs tree --within projects/todoc --output json --root demo`
   (без окна проектов) → `ok: false`, `project.out_of_scope` (exit 4),
   `data.result` = `{items: []}`.
4. `todoc docs read --id doc:nope --root demo --output json` → `ok: false`,
   `data.result` = `{items: []}` — хотя успешный docs read возвращает объект
   документа, список там никогда не появляется.

## Ожидаемое поведение

Глоссарий конверта специфицирует `data.result` при `ok: false` — либо
«всегда `null`», либо «`{items: []}` как унифицированный маркер пустой
выборки» — и виды держат одну форму result для данного исхода. При выборе
`null`: потребители, читающие `result.root`/`result.items`, получат
`undefined` и обязаны проверить `ok` (панель так и делает —
`resultOf` возвращает `null` при `ok: false`); при выборе `{items: []}` —
задокументировать, что это маркер ошибки, а не выборки.

## Фактическое поведение

- Форма result «плавает» с исходом: `{root}` на успехе tree-вида,
  `{items: []}` на любой ошибке — независимо от вида команды.
- Спецификации нет: глоссарий конверта описывает только ключи верхнего уровня.

## Доказательства

```
$ todoc docs tree --project todoc --depth 2 --limit 20 --root demo
ok=true | data.result keys: [root]
$ todoc docs tree --project todoc --dir-type "bug|flow" --root demo
ok=false (exit 2) | usage.unknown_value | data.result = {"items": []}
$ todoc docs read --id doc:nope --root demo
ok=false | docs.not_found | data.result = {"items": []}
```

## Воздействие

- Конвейер, разбирающий result без обязательной проверки `ok` (или
  фильтрующий конверты частично), интерпретирует ошибку как пустую выборку и
  делает вывод «папок/документов такого типа нет» вместо «команда упала».
  Один контрольный прогон на эпизод, ~500 токенов перерасхода.
- severity docs: сами ошибки честные (diagnostics, exit-коды корректны);
  проблема в неспецифицированной форме error-path result.

## Предложение по исправлению

1. Минимально: строка в глоссарий конверта — «при `ok: false`
   `data.result` = `{items: []}` (маркер, не выборка)».
2. Чище: `data.result = null` на error-пути для всех команд — единый
   «пустой» маркер; проверить потребителей (внутренние CLI-тесты, панель,
   внешние скрипты).

## Заметки

- Семейство «сигнал теряется при ok-фильтрации»: [[bug-docs-tree-view-fallback-info-only]] (view.fallback —
  info), [[bug-validate-diagnostics-in-envelope-only]] (диагностики validate только в конверте); тихо-пустые
  фильтры — [[bug-unknown-search-filter-silent-empty]] (docs search; здесь ошибка честная, но форма провоцирует
  ту же ошибку чтения).
- Scope-нюансы, попутные проверке и НЕ баги: дефолт-окно = core
  (`scope_source: default`), `--within projects/todoc` вне окна →
  `project.out_of_scope` (exit 4) — семантика окна проектов задокументирована
  ([[bug-scope-flags-inconsistent]]).
- Валидация `--dir-type` честна в обоих окнах: невалидное значение →
  `usage.unknown_value`, exit 2, с окном и без (проверено дважды).
- Проверка после фикса: глоссарий конверта описывает `data.result` при
  `ok: false`; CLI-тесты фиксируют форму error-path result.
