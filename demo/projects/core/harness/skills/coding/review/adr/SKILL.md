---
id: doc:skill-adr
title: "Скил: ADR из обсуждения решения"
doc_type: agent_skill
lang: ru
updated: 2026-12-08
name: adr
description: "Пишет Architecture Decision Record (MADR) через docs new по бланку типа adr: контекст и проблема, варианты, решение, последствия; новое решение заменяет старое, а не правит его. Use when a decision is made or found while parsing documentation."
when_to_use: "Когда принято архитектурное решение (до первой строки кода) или разбор документации нашёл действующее либо отменённое решение — ADR его единственное место."
created: 2026-11-26
tags: [skill, agent-skill, обсуждения, решения, adr]
---

# Скил: ADR из обсуждения

## When to Use

- Принято архитектурное решение (выбор технологии, структуры данных, протокола, правила раскладки) — зафиксируй до кода.
- Разбор документации (флоу `doc-intake-one`, шаг `route`) нашёл решение и его причины. ADR — единственное место решения: запись `decision` не создаётся, дубль дописывается в существующий ADR.
- Не для: инструкции «как пользоваться» (это `howto`), плана работ (`plan`), непроверенного утверждения (`note`).

## Procedure

1. **Дубль сначала.** `todoc docs search --root KB --doc-type adr --query "<суть решения>" --limit 5`. Если решение уже есть и действует — допиши его (п. 6), новый ADR не создавай.
2. **Сверка.** Прочитай действующие ADR по теме и конституцию (`todoc docs search --root KB --doc-type constitution --query "<тема>"`). Новое решение противоречит действующему ADR или принципу конституции — остановись и спроси человека: «не сохранять» (рекомендуется), «новое заменяет старое» (п. 7), «отбросить». Молча не сохраняй.
3. **Номер и путь.** Список: `todoc docs list --root KB --doc-type adr --within projects/<P>/adr --fields path,title,status --limit 200`. Номер — следующий свободный, четыре цифры. Путь — `projects/<P>/adr/NNNN-<english-kebab-slug>.md` (в плоской базе без `projects/` — `adr/NNNN-…`). Заголовок — `ADR-NNNN: <Суть решения>`.
4. **Каркас только через бланк типа.** Эталон: `todoc types prompt adr --op create --root KB`. Предпросмотр: `todoc docs new --root KB --doc-type adr --title "ADR-NNNN: …" --path projects/<P>/adr/NNNN-<slug>.md`; проверь `target_path`, затем тот же вызов с `--apply`. Front matter (`id`, `doc_type`, `created`, `updated`) ставит `docs new` — руками его не пиши и `created`/`updated` не правь.
5. **Наполнение.** Правь файл редактором. Разделы — ровно как в типе (`adr/type.json` → `required_sections`):
   - `## Контекст и проблема` — какая сила вынуждает решать, ограничения, ссылки на требования и спеки;
   - `## Варианты` — каждый с плюсами и минусами, включая отвергнутые: это самая ценная часть ADR;
   - `## Решение` — «Выбран вариант X, потому что …»;
   - `## Последствия` — «Хорошо: …», «Плохо: …».
   Из обсуждения бери только сказанное; чего не было — не выдумывай, спроси. Подсказки `<!-- … -->` удали.
6. **Статус.** В front matter добавь `status:` — одно из `proposed` (предложено, ждёт решения), `accepted` (действует), `superseded` (заменено другим ADR), `deprecated` (отменено без замены). Строка `- Статус:` в теле повторяет то же значение. При разборе документации: код следует решению → `accepted`; не следует → `superseded` или `deprecated` и вопрос человеку.
7. **Замена, а не правка.** Новое решение вместо старого — новый ADR. В новом: строка `Заменяет: [[NNNN-old-slug]]` в разделе «Контекст и проблема» и `related: ["[[NNNN-old-slug]]"]` в front matter. В старом меняются только `status: superseded` и строка `Заменён: [[NNNN-new-slug]]` — остальной текст не трогай. Когда связи документов заработают (план `agent-friendly-product-spec`, П21), вместо `related` ставится связь `supersedes` от нового к старому.
8. **Синхронизация.** `todoc sync --apply --root KB <путь>` по каждому тронутому файлу.

## Pitfalls

- Путь `docs/adr/NNN-…` и id `doc:adr-NNN` — неверны: id ставит `docs new`, он равен `doc:<путь>` (`doc:projects/<P>/adr/NNNN-<slug>.md`).
- Раздел `## Контекст` вместо `## Контекст и проблема` даёт `markdown.section.missing`; front matter руками без `created`/`updated` — `document.schema_violation`.
- Статус движок пока не проверяет: значение вне списка из п. 6 пройдёт `validate`, но сломает выборки `--status`. Пиши только эти четыре.
- ADR — не туториал: без «как пользоваться», только «почему так».
- Не правь решение старого ADR задним числом; меняются только статус и строка «Заменён».

## Verification

- `todoc sync --apply --root KB <путь>` → `ok: true`, `diagnostics: []`; `todoc validate --root KB --all` — без новых диагностик.
- `todoc docs read --root KB --id doc:projects/<P>/adr/NNNN-<slug>.md --section "Решение"` — суть и причина восстанавливаются без исходного чата.
- При замене: `todoc docs list --root KB --doc-type adr --status superseded --fields path,title` показывает старый ADR, у нового в `related` — ссылка на него.
