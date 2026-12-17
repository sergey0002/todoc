---
id: doc:skill-todoc-docs
title: "Скил: поиск и чтение KB датасета через CLI"
doc_type: agent_skill
lang: ru
updated: 2026-12-17
name: todoc-docs
description: "Ищет, перечисляет и читает knowledge base датасета todoc через CLI: обзор документов по типу и статусу (docs list), bounded search/read. Use when answering from the KB, listing documents by type/status, or turning a growing document into its own folder (todoc folderize)."
created: 2026-11-26
tags: [skill, agent-skill, датасета, чтение, обзор, статус]
---

# Скил: поиск и чтение KB датасета через CLI

## When to Use

- Нужно найти ответ/факт в датасете (планы, идеи, баг-репорты, записи) — вместо ручного обхода файлов.

## Procedure

1. Для обзора «что открыто / что не закрыто» по любому типу используй один вызов:
   `todoc docs list --root demo --doc-type bug_report --status open --fields id,path,title,status --limit 1000`.
   Проверь `data.meta.complete`/`truncated`, дочитай по `next_cursor`. Отсутствующий
   статус — это `--status-missing` (JSON-зеркала `records/documents/`), а не «нет данных».
   Только md без зеркал: `--origin document`.
   HOME открывай для навигации по незнакомой области.
   Для нескольких типов используй `--doc-type 'plan|idea|agent_skill'`.
   Исключить закрытые: `--status-not 'done|superseded|rejected'` (документы без статуса входят).
   Обзор планов и идей с фазами и покрытием: `todoc plan portfolio --root demo` (скил `process/todoc-backlog`).
   Отчёт по планам с прогрессом и следующим шагом: `todoc plan report --root demo --all-projects --output markdown` (скил `process/todoc-backlog`).
   Условия по записанным полям передавай как `--attr-<имя> 'значение1|значение2'`.
   Список полей выбранного типа узнай одним вызовом `docs list --doc-type <тип> --filter-fields`.
2. Для поиска по содержимому используй `docs search --query "<термины>" --limit 5`. При наличии фильтра по метаданным `--query` можно опустить. По умолчанию все выборки (`docs search`, `docs list`, `docs tree`, `docs suggest`, `records list/query/aggregate`) работают со `--scope active` и скрывают архивные папки (`dir_type: archive`); для поиска по архиву передай `--scope archive` или `--scope all`, а для фильтра по типу папки — `--dir-type 'state|plan'`. Выключенное (`!`-папки, `.config.json` с `enabled: false`, профиль skill-manager, `enabled: false` у флоу) тоже скрыто по умолчанию: для ревизии добавь `--disabled-only` (`disabled_by`: `mute|folder|profile|field`), для показа вместе с включённым — `--include-disabled` (в `skills tree` алиас `--all`); прямое чтение помечает выключенное в результате.
3. Читай нужный фрагмент через `docs read --section` или `--line-range A-B` (прямое чтение по `--id` читает и архивные документы). Поля фрагмента находятся в `data.result`. `--budget` ограничивает символы текста. Для диагностики правил `.todocignore` используй `todoc ignore check <path>`.
4. Записи читай через `records list/query`. Используй сохранённый `--query-file` или общий `--filter-file`. Строки находятся в `data.result.items`. Помни: `records list` не видит документы по `doc_type` — для них только `docs list`.
5. Существующие файлы (`md`/`json`/`csv`) правь напрямую штатным редактором, затем сразу `todoc sync --apply --root demo <path>` (обновит `updated`, историю, индекс, валидацию). `docs edit`/`records edit` — для внешних скриптов, агенту не навязываются.
6. Шпаргалка команд: references/query-cheatsheet.md рядом с этим SKILL.md.
7. Бэклог репортов и идей (триаж, счёт открытых, что чинить следующим) — скил `process/todoc-backlog`.
8. Документ разросся и у него появляются дочерние артефакты (план, исследования, задачи) — разверни его в папку: `todoc folderize --root demo --path ideas/x.md` (или `--id`; для записи — `record_id`). Проверь в preview `target`, `config` (заголовок и описание папки), `type_pinned` и `new_stale`, затем `--apply --if-hash <plan_hash>`. Внутри домена ищи с `--within ideas/x` (`docs search|list|tree`, `records list|query`). Откат — `todoc revert --root demo --change folderize:ID` из `next_actions`.
9. Нужна структура только из папок определённых типов (например, где лежат все планы или справочники внутри скилов) — `todoc tree --root demo --dir-type 'plan|idea'` или `--within skills --dir-type references`: промежуточные папки других типов схлопнуты (`skipped_dirs`), видны и документы, и JSON-записи. Цепочка предков папки — `todoc tree --lineage-for <папка>`. Физическое дерево с курсором — по-прежнему `docs tree`.
10. Что связано с набором документов (какие идеи покрывают активные планы, кто ссылается на документ) — одна команда `todoc relations search --root demo --doc-type plan --status active --related-type idea` или `--from '<id>|<путь>'`: учитывает связи записей, упоминания, `related` и `covers`; `--detail minimal|brief|full`, `--depth N`, `--view tree`.
11. Пользователь просит провести процесс по шагам (ТРИЗ, подготовка идеи) или `guidance` чтения содержит `flows.available` — это агентный флоу: оглавление `todoc flows tree --root demo`, шаг `todoc flows step --root demo --id agent_flow:idea-prep --save-cursor`; дальше — по скилу `process/flow-runner`.

## Pitfalls

- Проверь один вызов перед тем, как повторять форму команды для многих документов. При ошибке останови зависимый пакет и используй подсказку команды.
- `--line-range` принимает `A-B`. При `usage.invalid_line_range` поправь диапазон и повтори вызов.
- Не читай файлы напрямую, если есть CLI-проекция: CLI даёт bounded + метаданные; прямой cat — только когда CLI-пути нет.
- `docs search` отдаёт `status`/`doc_type` в проекции; для полного обзора по
  статусу всё равно используй `docs list` (пагинация, `--status`, `--origin`).
- `records list --entity-type <doc_type>` даёт `query.namespace_mismatch` ([[bug-records-list-wrong-namespace]] исправлен), а не пустой `ok`; для документов используй `docs list`.
- `docs list` без `--origin` смешивает md-документы и JSON-зеркала `records/documents/`:
  `--origin document` оставляет md, `--status-missing` показывает вторые; в ответе
  всегда указывай, что считал.
- Не создавай папку и не переноси файл руками ради «домена»: ссылки и связи не пересчитаются. `folderize` отказывает, если файл уже в одноимённой папке (`folderize.already_folderized`), папка уже есть (`folderize.target_exists`) или цель под `.todocignore` (`folderize.target_ignored`); SKILL.md и CSV не разворачиваются.
- Неизвестные `--doc-type`/`--status` в `docs list` дают `docs.unknown_type`/`docs.unknown_status`
  с guidance; сверяй имя с `todoc types list --root demo`.

## Verification

- Каждый факт в ответе — с источником (путь/ID и секция), который можно перепроверить той же командой.

## Экономный маршрут и известные ограничения

- Перед пакетным повторением формы команды проверь один вызов. При ошибке exit/ok=false останови зависимый пакет, прочитай локальный --help/guidance; не тиражируй неизвестный флаг.
- Уже загруженный подходящий скил повторно не выбирай. Полноту чтения проверяй по области, источникам и truncated/cursor; обратное чтение нужно после записи. Соблюдай действующие правила сессии; не создавай рекурсивную цепочку проверок read через read.
- Для списка статусов не считай технический status=ok признаком завершения; отсутствующий fm status показывай отдельно. По возможности бери метаданные одним обзором, тела — только для недостающего содержания.
- Обзор и фильтры описаны в [сводке выпуска](../../../../../todoc/reports/unified-cli-release.md) и [справочнике CLI](../../../../../todoc/state/03-cli-reference.md).
- При ограничении [[bug-no-type-overview-query]] ссылайся на существующий отчёт и план; не создавай дублирующий баг или параллельный план. Число вызовов, байты и приблизительную оценку токенов различай.
