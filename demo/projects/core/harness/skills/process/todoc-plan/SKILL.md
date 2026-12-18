---
id: "doc:projects/core/harness/skills/process/todoc-plan/SKILL.md"
title: "Скил: идея → план → задачи"
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-17
tags: [skill, agent-skill, plan, tasks]
name: todoc-plan
description: "Use when the user approves an idea for implementation («make a plan», «let's do it») or asks to break an approved plan into tasks. Checks the idea readiness (open questions), creates a plan doc of type plan with spec link and derived_from edge, sets idea status planned, creates task records with implements edges and subtask_of for children. Two or more related ideas route to the process/bmad skills (Standard: bmad-wave-plan; Full Portfolio: bmad-architecture-spine, bmad-slice-roadmap, bmad-wave-plan)."
---
# Скил: идея → план → задачи

## When to Use

- Пользователь одобрил идею к реализации («делаем план», «берём в работу») — создание плана.
- Просит разбить одобренный план на задачи — task-записи с рёбрами.
- Не использовать для: захвата новой идеи (`todoc-capture`) и исполнения существующего плана (`todoc-execute`).
- Две и больше связанных идеи или сквозные развилки — выбрать маршрут `Standard` / `Full Portfolio` (ниже) и перейти в скилы `process/bmad`.

## Procedure

**Маршрут (выбрать до шага 0, по числу идей и развилкам):**

- `Quick` — одна идея: остаться в этом скиле, шаги 0–5 ниже.
- `Standard` — две–четыре понятные связанные идеи без архитектурных развилок: сразу один план волны по `bmad-wave-plan` (`todoc skills read --root KB --path process/bmad/bmad-wave-plan`), без отдельных хребта и дорожной карты.
- `Full Portfolio` — пять и больше идей или сквозные развилки (формат индекса и хранилища, поля front matter, имена типов, флаги CLI, правила): `bmad-architecture-spine` → `bmad-slice-roadmap` → `bmad-wave-plan` для ближайшей волны.
- Сырая идея с дырами («кто страдает и как поймём, что стало лучше» не отвечено) — до любого маршрута `bmad-forge-idea`.
- Не загонять простую задачу в полный цикл: маршрут выбирается по фактам (`todoc plan portfolio --root KB --phase open`), а при сомнении между двумя — более лёгкий.

0. Перед новым планом найти существующие по компоненту и симптому через `docs search --doc-type plan --query ...`; читать нужные разделы. Если план уже есть — сверить его окрестность одним read-only вызовом `todoc plan audit --root KB --id <план> --scope all` (связанные планы/идеи/задачи, коллизии с реализованными, `business`, `unresolved`, `stale`), иначе — `todoc plan portfolio --root KB --phase open`. Сопоставить требования с задачами. Если они покрыты — дополнить критерии приёмки и дать ссылку, не создавать параллельный backlog. Пробелы включить в задачи владельца; новый план нужен для самостоятельного результата или явно выбранной отдельной поставки.
   Пример: BUG‑022 закрыт в [выпуске единого CLI](../../../../../todoc/reports/unified-cli-release.md). Исследование metadata-overview имеет статус superseded.
1. Проверка готовности: статус идеи `captured` (`todoc docs status --root KB --id doc:<idea>`) и открытые вопросы закрыты; иначе — стоп и вопрос пользователю «делаем как есть?».
2. Создание плана: `todoc docs new --apply --root KB --doc-type plan --title "<Название>" --path plan/<slug>.md` → напрямую заполнить 8 секций шаблона; в шапке `Спека:` = id идеи; в fm плана — `status: active` и `derived_from` на файл идеи (якорь `путь@sha256`), затем выполнить `todoc sync --apply --root KB plan/<slug>.md`.
3. Статус идеи: `todoc docs status --root KB --id doc:<idea> --set planned`.
   Крупная идея, у которой будут свои план, исследования и задачи, — по согласию пользователя сначала разверни её в папку: `todoc folderize --root KB --id doc:ideas/<slug>.md` → проверить `target`, `config`, `new_stale` → `--apply --if-hash <plan_hash>`; тогда план создаётся внутри домена: `docs new --path ideas/<slug>/plan/<plan-slug>.md` (папку `plan/` команда создаст сама), а `derived_from` плана указывает на `ideas/<slug>/<slug>.md`. Маленькую идею не разворачивай: план остаётся в `plan/`.
   Если план делается для одной идеи в рамках сквозного флоу (`agent_flow:dev-lifecycle`), идея сначала разворачивается в папку (`todoc folderize --root KB --id doc:ideas/<slug>.md`), а план кладётся внутрь: `--path ideas/<slug>/plan/<slug>-implementation.md`.

4. Задачи (по запросу пользователя): одна `records create --entity-type task` на задачу раздела 5 плана (в папку плана — `--path <папка плана>/tasks/<задача>.json`); в relations — ребро `implements` на document-запись плана (records/documents/<plan-slug>.json); крупные задачи → родитель + дети с рёбрами `subtask_of`; каждая задача — review-first: --preview → --apply.
5. `todoc validate --root KB --all` — 0 диагностик после каждого шага.

## Pitfalls

- Без явного подтверждения пользователя не переходить идею в `planned`.
- Терминальные статусы (`done`) — только после явной фразы пользователя.
- `folderize` правит входящие ссылки в других документах: если в preview есть `new_stale`, решение о re-anchor/ack зависимых планов — за пользователем.
- Ребро `implements` целятся в record_id document-записи плана (машино-рёбра — между record_id), не в путь файла.

## Verification

- `todoc relations graph --root KB --from task:<slug> --depth 1` — ребро `implements` на план.
- `todoc docs status --root KB --id doc:<idea>` → `planned`; `validate --all` — 0 диагностик.
