---
id: doc:projects/todoc/code/application/context-pack.md
title: "Модуль todoc.application.context_pack"
doc_type: module_doc
lang: ru
created: 2026-12-09
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-context-pack.json#/facts@sha256:c501bb44454805aa309bf48bea7dbb2d1df347fe782931f18b6a106ec3a4a9bc"]
---

# Модуль `todoc.application.context_pack`

## Ответственность

Черновик контекст-пакета для `todoc context --for <id>` (волна 19, §4.20 п. 4, AD-27): дешёвая модель не собирает контекст сама, а получает готовый бланк. Модуль обходит соседей объекта в графе индекса (глубина 1), раскладывает собственные разделы объекта по их заголовкам и всё найденное — по одиннадцати разделам бланка `task_context` v2. Каждая строка — ссылка на id или раздел, якорь каждого источника с хэшем уходит в `derived_from`, поэтому `todoc stale` отметит пакет, когда источник изменится.

Файл `src/todoc/application/context_pack.py` (строк кода: 340), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `build_pack` — пакет к объекту: `{subject, purpose, budget, chars, omitted, truncated, path, title, attributes, sections, markdown}` или `{"error": "context.subject_unresolved"}`.
- `Draft` — строки по разделам с якорями, без дублей.
- `fit` — берёт строки по порядку разделов, пока текст в бюджете; хвост отрезается и считается.
- `render` — markdown бланка; пустой раздел получает подсказку из шаблона вида (`template_hints`).
- `first_paragraph` — первый абзац, который что-то утверждает (без выносок, таблиц и меток `**Файлы:**`), не длиннее `QUOTE_MAX`.
- `section_of_heading` — раздел пакета по заголовку объекта (`HEADING_SECTIONS`, первое совпадение).
- `target_path` и `subject_slug` — куда ляжет пакет: `<папка плана>/context.md` для плана, иначе `projects/<проект>/contexts/<slug>-<purpose>.md` (`contexts/…` в плоском датасете).
- `inert` — обезвреживает `{title}` и другие подстановки шаблона в цитатах.
- `template_hints` — строка `<!-- ЗАПОЛНИ … -->` каждого раздела шаблона.

Константы: `PURPOSES` — пять назначений пакета; `RECIPIENT_BY_PURPOSE` — роль получателя по назначению, когда ни `--recipient`, ни `agent` задачи её не дают; `TYPE_SECTIONS` — раздел по виду соседа (решения, где смотреть, термины; прочее — факты); `FACT_ORDER` — порядок фактов (живые раньше архивных); `GENERATED_TYPES` — сгенерированные записи, у которых якорь — поле `/record_id` (личность записи, а не файл, который меняет каждая регенерация). `HUB_TYPES` — карты содержимого (`moc`): соседом не берутся — упоминают всё, а их якорь устаревал бы при каждой регенерации ([пилот](../../audits/context-pack-pilot.md), Н1).

Вызывается из CLI (`_context_for` в [`todoc.cli`](../../code/root/cli.md)): запись черновика идёт тем же планом, что `docs new`, — create-only, предпросмотр и `--apply --if-hash`.

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.related_search`](../../code/application/related-search.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).

## Инварианты

- Только чтение: модуль ничего не пишет; одинаковый индекс даёт одинаковый черновик.
- Строка пакета — ссылка, не пересказ; цитата постановки — один абзац до `QUOTE_MAX` символов.
- Каждый источник строки даёт якорь `…@sha256:` в `derived_from` — `context.anchor_unhashed` к черновику не придирается.
- Бюджет режется с хвоста: первая не влезшая строка закрывает свой раздел и все следующие; число выпавших строк и команда, которая их покажет, — в «Не включено».
- Раздел без находок сохраняет подсказку бланка: `context.placeholder` напомнит дописать его.

## Подводные камни

- Номера строк заголовков из `parse_markdown` — абсолютные, с учётом шапки: сдвиг на front matter не нужен.
- Пакет к плану ложится в `context.md` его папки; если файл уже есть — `docs.target_exists`, обновление — `docs edit`.
- «Предложение по исправлению» баг-репорта идёт в «Открытые вопросы»: вариант исправления не решён (пилот, Н2).
- Запись `task` без рёбер читается по полям (`title`, `plan`, `plan_section`, `files`, `steps[].verify`); соседи её не дополняют.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`context.subject_unresolved`](../../records/diagnostics/context-subject-unresolved.json).

## Связи

- Запись: [`code_module:todoc-application-context-pack`](../../records/code_modules/application-context-pack.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-state-context`](../../records/capabilities/todoc-state-context.json); [`capability:todoc-context-planning`](../../records/capabilities/todoc-context-planning.json), спека — [context-planning](../../specs/context-planning/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_context_pack.py`, `tests/cli/test_cli_context_for.py`.
- Архитектура: решение AD-27 в [каркасе архитектуры](../../architecture/architecture-spine.md); бланк — вид `task_context` v2 (§4.20 спеки).
