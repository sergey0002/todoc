---
id: doc:shop-demo-home
title: "Пилот: оформление заказа"
doc_type: moc
lang: ru
created: 2026-12-06
updated: 2026-12-08
tags: [moc, shop-demo, пилот, профиль-софта]
---

# Пилот: оформление заказа

Учебный проект профиля документирования софта: вымышленный магазин, на котором показаны
типы флоу, правил, событий, контекстов и зависимостей. Кода у проекта нет — только модель.

- [Флоу «Оформление заказа»](flows/order-placement.md) — витрина флоу (`docs flow render`).
- Изменение [пилот профиля документирования](changes/pilot-profil-dokumentirovaniya-softa/proposal.md)
  и его [задачи](changes/pilot-profil-dokumentirovaniya-softa/tasks.md) (запись `change.json`).
- Выгрузки во внешние форматы в базе не хранятся: `todoc interop export --kind asl --id flow:order-placement`
  (ASL-машина флоу) или `--kind dmn --id rule:no-funds-v1` (DMN-таблица правила) печатает артефакт в ответ.
- Записи: `records/flows/` (1), `records/rules/` (3), `records/events/` (2),
  `records/contexts/` (1), `records/dependencies/` (3), задачи `tasks/shop-0001..0002`.

Профиль, по которому собран пилот, — план
[документирования софта](../todoc/archive/plan/документирование-софта--типовой-профиль---типы--стартовые-промпты--скилы.md).
