---
created: 2026-11-26
updated: 2026-12-09
id: doc:state-agent-state
title: "Состояние: агентский стейт и контекст"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/18-agent-state-and-context.md"
tags: [state, as-is, agent-state, context, ключи-стейта, контекст-пакет, trace]
---

# 18. Агентский стейт и контекст

Состояние датасета лежит в `$XDG_STATE_HOME/todoc/state-<dataset_id>.json`. Если переменная окружения отсутствует, используется `~/.local/state`. Хранятся `schema_version`, `vars` и время обновления. Разрешённые ключи версии 1 — `context.current_project`, `context.projects`, `log.level` (`off|error|warning|notice|all`) `agent.guidance_mode` (`auto|compact|guided`, режим `skills read` по умолчанию) и `flow.active` (позиция агентного флоу, стек через `>`; пишет `flows step --save-cursor`). Отсутствующий файл читается как пустое состояние.

- `state get KEY` читает значение.
- `state list` возвращает строки с ключом и значением. Доступны проекции, предел и курсор.
- `state set KEY VALUE` и `state unset KEY` готовят план. Запись требует `--apply`. При передаче `--if-hash` проверяется хеш предпросмотра.

Рядом вне `DATA_ROOT` в `$XDG_STATE_HOME/todoc/logs/<dataset_id>.jsonl` (и `global.jsonl` до разрешения корня) ведётся операционный журнал вызовов CLI ([план реализации](../archive/plan/action-logging-implementation.md)): `trace tail` выдаёт ограниченный хвост с фильтрами `--level`, `--command`, `--session`, `--since`, `--until` и курсорной пагинацией, `trace stats` агрегирует ошибки, `truncated`-вызовы, длительность и сессии, а `trace clear` удаляет активный и ротированные файлы в режиме review-first (`--preview` / `--apply --if-plan-hash` — у этой команды пока только устаревшая форма, [bug-cas-token-differs-docs-status-tags-set](../bugs/bug-cas-token-differs-docs-status-tags-set.md)). Успешные вызовы `trace` не дописывают сами себя в читаемый файл лога.

`context --change ID` либо `context --tag NAME` объединяет релевантные события, сведения об изменении и файлы. `--with-diff` добавляет диффы для изменения, если доступен базовый образ. `--budget` по умолчанию равен 8000 и считает символы добавляемых фрагментов. Для структурированных фрагментов учитывается длина их JSON-представления. В ответе есть `used_chars` и признак обрезки. Сериализованный конверт вместе с метаданными может превышать это число.

`context --for <id>` (волна 19) собирает черновик контекст-пакета к объекту по его связям с якорями: `--purpose task|review|research|onboarding|handoff`, `--recipient` — роль получателя, бюджет `--budget` (по умолчанию 8000). С `--write` пакет записывается документом `task_context` через план (`--preview`, затем `--apply --if-hash <plan_hash>`).

Для проверки состояния фактов на дату используйте `records query --as-of`. Для ленты истории используйте `timeline` с темпоральным и путевым фильтром.

Синтаксис: [state](../references/cli/state.md), [trace](../references/cli/trace.md) · [Время и отношения](08-records-and-relations.md) · [История](09-storage-and-index.md)
