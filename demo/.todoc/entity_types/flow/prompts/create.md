# Создание: `flow`

Бизнес-флоу: актор, состояния, исходы и дерево решений `tree`. Истина процесса — эта запись и записи правил; витрина `flow_doc` (таблица решений, диаграмма исходов) строится из `tree` командой `docs flow render`.

Минимум для создания: `title`, `actor`, `states`, `outcomes`.

```json
{
  "schema_version": 1,
  "record_id": "flow:<slug>",
  "entity_type": "flow",
  "title": "<title>",
  "actor": "<actor>",
  "states": [
    "<...>"
  ],
  "outcomes": [
    "<...>"
  ],
  "tree": {
    "nodes": [
      {"id": "start", "type": "action", "prompt": "<что происходит>"},
      {"id": "q-<условие>", "type": "question", "prompt": "<вопрос развилки>"},
      {"id": "out-<исход>", "type": "terminal", "prompt": "<исход>", "props": {"error_code": "<КОД>"}}
    ],
    "edges": [
      {"from": "start", "to": "q-<условие>"},
      {"from": "q-<условие>", "when": "<да>", "to": "out-<исход>", "priority": 1}
    ]
  },
  "relations": []
}
```

## Как создавать

1. Дедуп: `todoc records list --root KB --entity-type flow --output json` — нет ли записи с тем же смыслом.
2. Review-first:

   ```bash
   todoc records create --root KB --entity-type flow --input-file draft.json --preview
   todoc records create --root KB --entity-type flow --input-file draft.json --apply
   todoc validate --root KB --all   # 0 диагностик
   ```

## Лимиты схемы и графа

- `record_id` — `flow:<slug>` (латиница, цифры, дефисы); `title` — 3–300 символов; `actor` — не короче 2 символов.
- `states` — не меньше 2 элементов, `outcomes` — не меньше 1; пустые строки запрещены.
- `tree.nodes` — не меньше 1, первый узел — старт; `type` — `question | action | terminal`; `id` — `^[A-Za-z0-9][A-Za-z0-9_-]*$`, без дублей;
  `props.mode` — `auto | ask-user` (пусто = auto); `props.error_code` — код исхода-отказа.
- `tree.edges` — `from`/`to` существующих узлов; у не-терминального узла есть выход; из старта достижим `terminal`;
  `props.default_branch` — цель одного из рёбер узла; у `ask-user` — 2–4 исходящих ребра.
  Ошибки графа отказывают уже в превью `records create` (коды `agent_flow.*`), квиз не из 2–4 вариантов — предупреждение `validate`.
- В проекте движок добавляет к id префикс проекта (`flow:refund` → `flow:<проект>-refund`): итоговый id — поле `record_id` превью;
  его ставят в рёбра `belongs_to` правил и событий.

## Правила качества

- Актор — роль, исполняющая флоу, не система («покупатель», не «API»).
- Состояния — существительные состояния процесса; первый элемент — старт.
- Исходы покрывают и успех, и коды ошибок из таблицы решений.

## Запрещённые заглушки

- TBD/TODO/«как в задаче N»/«будем уточнять» — не записывать. Нет данных — уточни у пользователя, не выдумывай.

## Самопроверка

- `todoc validate --root KB --all` — 0 диагностик; `records read --id <record_id>` читает запись.
- Все required-поля заполнены фактами; каждое утверждение имеет источник (origin/ссылка).
