---
id: doc:projects/todoc/user/howto/change-bundle.md
title: "Многофайловая правка через изменение (change)"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "changes", "deltas"]
---

# Многофайловая правка через изменение (change)

## Задача

Провести согласованную правку одного или нескольких документов как одно целое: описать
её заранее дельтами, проверить применимость к живому состоянию, применить всё или
ничего и при необходимости откатить к базовой линии.

## Рецепт

Изменение — запись `entity_type: change` в `changes/<slug>/change.json`; дельты — файлы
`changes/<slug>/deltas/*.md` с `target:` во front matter и разделами
`## ADDED: <якорь>`, `## MODIFIED: <якорь>`, `## REMOVED: <якорь>`. Пример — на учебном
датасете:

1. Документ, который будем менять:

```bash doctest
todoc init --root kb --apply --output json >/dev/null
todoc docs new --root kb --doc-type note --title "Правила" --dir notes --apply --output json >/dev/null
sed -i 's/<!-- ЗАПОЛНИ.*-->/Старое правило./' kb/notes/pravila.md
todoc sync --root kb notes/pravila.md --apply --output json >/dev/null
grep -c 'Старое правило' kb/notes/pravila.md
# expect: ^1$
```

2. Откройте изменение: запись получает статус `proposed` и базовую линию — хэши
   артефактов на момент открытия (`--artifact` повторяется; `--blocked-by` — зависимость
   от другого изменения):

```bash doctest
todoc change open --root kb --title "Новое правило" --artifact notes/pravila.md --apply --output json
# expect: "change_id": "change:novoe-pravilo"
# expect: "status": "proposed"
```

3. Опишите правку дельтой:

```bash doctest
mkdir -p kb/changes/novoe-pravilo/deltas
cat > kb/changes/novoe-pravilo/deltas/pravila.md <<'MD'
---
target: notes/pravila.md
---

## MODIFIED: ## Суть

Новое правило: заказы старше 30 дней архивируются.
MD
todoc change show change:novoe-pravilo --root kb --output json
# expect: "op": "MODIFIED"
```

4. Проверьте применимость (`validate`: цель есть, якорь найден, `base_hash` совпал,
   пробное применение не ломает документ) и посмотрите план применения:

```bash doctest
todoc change validate change:novoe-pravilo --root kb --output json
todoc change apply change:novoe-pravilo --root kb --output json
# expect: "applicable": true
# expect: "new_hash"
```

5. Примените — все дельты одной транзакцией. `--if-hash PATH=sha256:…` откажет, если
   файл изменился после предпросмотра:

```bash doctest
todoc change apply change:novoe-pravilo --root kb --apply --output json >/dev/null
grep 'Новое правило' kb/notes/pravila.md
todoc change verify change:novoe-pravilo --root kb --output json
# expect: заказы старше 30 дней
# expect: "clean": true
```

6. Весь контекст изменения одним вызовом — запись, дельты и события журнала в
   пределах бюджета (`--with-diff` добавит диффы):

```bash doctest
todoc context --root kb --change change:novoe-pravilo --budget 4000 --output json
# expect: "kind": "change.apply"
```

7. Список изменений и завершение: `archive` (с `--tag` — заодно метка истории) или
   `revert` — откат файлов к базовой линии; обе команды сначала показывают план:

```bash doctest
todoc change list --root kb --status applied --output json
todoc change revert change:novoe-pravilo --root kb --output json
todoc change archive change:novoe-pravilo --root kb --apply --output json
# expect: "baseline_hash"
# expect: "status": "archived"
```

## Проверка

`change verify` — `"clean": true`; `change list --status archived` показывает
изменение; `log --change change:<slug>` — события его применения.

## Подводные камни

- `verify` до применения предупреждает «артефакт не изменён» — это нормально для
  `proposed`.
- Дельта с `base_hash` отказывает, если цель ушла от базовой линии, — переоткройте
  изменение или обновите дельту.
- Цель дельты вне датасета отвергается.
- `change apply` повторно не применяется: статус уже `applied`.
