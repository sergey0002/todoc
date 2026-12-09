---
id: "doc:projects/todoc/bugs/bug-plan-apply-saved-preview-no-apply-flag.md"
title: "plan apply сохранённого превью применяет изменения сразу — отдельного флага --apply у команды нет"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: minor
agent_impact: friction
tokens_extra_est: 800
tags: [bugs, bug-report, plan, preview, apply]
legacy_id: "BUG-116"
---

# plan apply сохранённого превью применяет изменения сразу — отдельного флага --apply у команды нет

| Поле | Значение |
|---|---|
| Bug ID | bug-plan-apply-saved-preview-no-apply-flag |
| Компонент | cli |
| Обнаружено | 2026-12-07 — полный аудит CLI, проверка `plan apply` с `--save-plan`-превью |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`todoc plan apply --plan-file <saved>` с сохранённым `--save-plan`-превью
**мутирует датасет при первом же вызове**: команда реплеит сохранённую
командную строку с `--apply --if-hash` без какого-либо флага применения.
Отдельного флага `--apply` у самой команды не существует — попытка передать
его даёт `usage.error`. Категория: неочевидное поведение (осознанный дизайн
[[design-q-review-first-cost]], но неочевидный для агента).

## Шаги воспроизведения

1. Сохранить превью: `todoc tags set --root R --id doc:home --tags "проба" --mode add --save-plan plan.json` → ok.
2. Применить план одной командой без флагов записи:
   `todoc plan apply --root R --plan-file plan.json`
   → exit 0, result содержит `"applied": true`, тег реально добавлен.
3. Попытаться передать флаг явно:
   `todoc plan apply --root R --plan-file plan.json --apply`
   → exit 2, `usage.error` («No such option '--apply'.»).

## Ожидаемое поведение

У пишущих команд CLI паттерн review-first: превью по умолчанию, запись под
явным `--apply` (у `tags set`/`docs edit`/`revert` и др. — так). Здесь запись
происходит без явного действия. Ожидание из справочника: поведение сохранённых
планов должно быть явно помечено как «применяет немедленно» — в help-тексте
и `docs/state/cli.md`.

Источник: докстринг `src/todoc/cli.py:6315` — «A saved preview ([[design-q-review-first-cost]],
option b) replays its command line with ``--apply --if-hash``» — дизайн
осознанный, документирован в докстринге, но не в пользовательском help.

## Фактическое поведение

- Первый вызов `plan apply --plan-file` применяет изменения (exit 0,
  `applied: true`), CAS `--if-hash` берётся из сохранённого плана.
- Флага `--apply`/`--preview` у команды нет; `--apply` → `usage.error`.

## Доказательства

```
$ todoc tags set --root R --id doc:home --tags "bug-094-probe" --mode add --save-plan plan.json
ok: true
$ todoc plan apply --root R --plan-file plan.json
exit=0, result: {"applied": true, "changed": …, "expected_hash": …, "kind": …, "mode": …}
$ todoc docs read --root R --id doc:home --fields tags
tags: ["moc", "содержимого", "датасета", "bug-094-probe"]   # применено
$ todoc plan apply --root R --plan-file plan.json --apply
exit=2, usage.error: No such option '--apply'.
```

Опции `plan apply` (help): `--plan-file`, `--expected-digest`,
`--idempotency-key`, `--project(s)`, `--all-projects`, `--no-core` — флагов
записи нет.

## Воздействие

- Агент, вызывающий `plan apply` «посмотреть, что в плане», мутирует датасет
  немедленно; откат требует отдельного revert-цикла. CAS-защита против дрейфа
  есть (честный `write.hash_mismatch`), но она не защищает от «не хотел писать».
- Обходной путь: читать plan.json напрямую (один read) вместо рискованного
  apply. Перерасход на эпизод (revert-цикл после нежелательного применения):
  ~800 токенов.
- `agent_impact: friction`; severity minor: данные не портятся (CAS + честный
  журнал), но поведенческая ловушка реальна.

## Предложение по исправлению

1. В help-текст `plan apply` добавить первую строку: «Saved previews are
   applied immediately ([[design-q-review-first-cost]]): the replay runs with --apply --if-hash».
2. В `docs/state/cli.md` (раздел plan) — та же оговорка.
3. Опционально: флаг `--replay-preview` для честного превью реплея (показать
   план без исполнения).

## Заметки

- Связан с [[bug-cas-token-differs-docs-status-tags-set]] (карта CAS) и [[bug-saved-plan-pinned-to-argv-root]] (root сохранённого плана).
- Проверка после фикса: help и справочник содержат оговорку; поведение без
  флага не меняется (дизайн [[design-q-review-first-cost]] сохраняется).
