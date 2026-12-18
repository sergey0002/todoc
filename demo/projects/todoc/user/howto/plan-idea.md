---
id: doc:projects/todoc/user/howto/plan-idea.md
title: "Спланировать идею: idea → plan → task"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-16
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "ideas", "plans"]
---

# Спланировать идею: `idea → plan → task`

## Задача

Провести мысль от сырой идеи до плана с задачами так, чтобы связь «план покрывает
идею» была в графе, а статусы отражали фазу работы.

## Рецепт

1. Заведите идею и план документами своих типов:

```bash doctest
todoc docs new --root demo --project todoc --doc-type idea --title "Пример идеи" --dir projects/todoc/ideas --apply --output json
todoc docs new --root demo --project todoc --doc-type plan --title "Пример плана" --dir projects/todoc/plan --apply --output json
# expect: "doc_type": "idea"
# expect: "doc_type": "plan"
```

2. Привяжите идею к плану. `plan bind` добавляет плану `covers` и якорь `derived_from`
   на версию идеи (её дрейф потом поймает `stale`) и по желанию меняет статус идеи:

```bash doctest
todoc plan bind --root demo --plan doc:projects/todoc/plan/primer-plana.md --idea doc:projects/todoc/ideas/primer-idei.md --set-status planned --save-plan bind.json --output json
todoc plan apply --root demo --plan-file bind.json --output json
# expect: "covers_added"
# expect: "applied": true
```

3. Посмотрите портфель — все планы и идеи по фазам, а отчёт — с прогрессом и следующим шагом:

```bash doctest
todoc plan portfolio --root demo --output json
# expect: "by_phase"
```

```bash doctest
todoc plan report --root demo --all-projects --output json
# expect: "groups"
# expect: "progress_percent"
```

4. Статус документа читается и меняется `docs status`; терминальный статус (`done`)
   требует основания `--basis` со словами пользователя:

```bash doctest
todoc docs status --root demo --project todoc --id doc:projects/todoc/plan/primer-plana.md --output json
# expect: "status"
```

## Проверка

`relations search --root demo --project todoc --id doc:projects/todoc/plan/primer-plana.md`
показывает ребро `covers` на идею; `plan portfolio` считает идею покрытой.

## Подводные камни

- `plan bind` и `plan portfolio` не принимают `--project` ([[bug-scope-flags-inconsistent]]): окно у них — весь
  датасет.
- `--apply` без `--if-hash` отклоняется: применяйте через `--save-plan` + `plan apply`
  или берите хэш из предпросмотра.
