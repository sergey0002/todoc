---
id: doc:projects/todoc/bugs/archive/bug-link-line-drift-after-multiline-code-span.md
title: "строка ссылки отстаёт после код-спана с переносом строки — docs move отказывает move.link_unsupported"
doc_type: bug_report
lang: ru
created: 2026-12-08
updated: 2026-12-09
severity: "minor"
agent_impact: "friction"
tokens_extra_est: 2000
status: fixed
tags: ["bugs", "bug-report", "move", "markdown", "links"]
legacy_id: "BUG-133"
---

# строка ссылки отстаёт после код-спана с переносом строки — docs move отказывает move.link_unsupported

| Поле | Значение |
|---|---|
| Bug ID | bug-link-line-drift-after-multiline-code-span |
| Компонент | engine |
| Обнаружено | 2026-12-08 — репетиция флоу `team-task` на [[bug-docs-move-wikilink-ambiguous-record-twin]], этап `implement`, шаг 3 (демо-перенос `agent-contract.md`) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Если в абзаце есть код-спан, разорванный переносом строки (`` `todoc skills⏎import` ``), то у всех
ссылок абзаца ниже этого места `Link.line` меньше настоящей строки на число таких переносов.
`editable_link_spans` ищет кандидатов по настоящей строке, ключи не сходятся, ссылка остаётся
без доказанного места правки, и `docs move` отказывает `move.link_unsupported`
(«Affected link has no proven edit span.»). Номер строки ссылки неверен и в диагностиках проверок.

## Шаги воспроизведения

1. Минимально:
   ```
   a `x
   y` b
   [c](../d.md)
   ```
   `parse_markdown(text).links[0].line == 2` (на деле строка 3); `editable_link_spans(text)[0].destination_start is None`.
2. В демо (после исправления [[bug-docs-move-wikilink-ambiguous-record-twin]]):
   `TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/references/agent-contract.md --to projects/todoc/notes/agent-contract.md --preview`
   → `ok: false`, `move.link_unsupported`. Виновник — `projects/todoc/HOME.md`, строка 168
   (ссылка `references/agent-contract.md`); парсер считает её строкой 167, потому что выше
   (строки 162–163) код-спан `` `todoc skills⏎import` ``.

## Ожидаемое поведение

`Link.line` — настоящая строка ссылки; перенос проходит предпросмотр и переписывает ссылку.

## Фактическое поведение

`_token_links` (`src/todoc/adapters/formats/markdown.py:201`) считает строки по дочерним токенам
`softbreak`/`hardbreak`. markdown-it заменяет перевод строки внутри `code_inline` пробелом и
отдельного `softbreak` не выдаёт — счётчик строки отстаёт.

## Доказательства

```
$ python -c "from todoc.adapters.formats.markdown import parse_markdown; print(parse_markdown('a \`x\ny\` b\n[c](../d.md)\n').links[0].line)"
2
```

## Воздействие

- Перенос документа, на который ссылаются из такого абзаца, невозможен штатной командой
  (в демо — `agent-contract.md` из `HOME.md`); обход — ручной `git mv` и правка ссылок.
- Неверная строка в диагностиках `link.*` у таких ссылок.
- `agent_impact: friction`, ~2000 лишних токенов на эпизод.

## Предложение по исправлению

1. В `_token_links` прибавлять к счётчику строки число переводов строки в исходном тексте
   код-спана: содержимое `code_inline` их теряет, поэтому сверять с сырыми строками блока
   (`tok.map`) — например, после сдвига искать ссылку вперёд в пределах карты блока.
2. Тест: ссылка после разорванного код-спана получает настоящую строку и доказанное место
   правки; `docs move` переписывает её.

## Заметки

Найдено репетицией флоу `team-task` на [[bug-docs-move-wikilink-ambiguous-record-twin]]: исправление [[bug-docs-move-wikilink-ambiguous-record-twin]] сняло отказ
`move.wikilink_ambiguous`, и за ним открылся этот отказ. Перенос `constitution.md` (другой
двойник) после исправления [[bug-docs-move-wikilink-ambiguous-record-twin]] проходит предпросмотр.
- 2026-12-09 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-link-line-drift-after-multiline-code-span) → `fixed` (link line=3 (real 3) destination_start=14); перенесён в `bugs/archive/` (`--close-fixed --apply`).
- 2026-12-08 — исправлено (коммит `50da4ae`): `_code_span_newlines` (`src/todoc/adapters/formats/markdown.py`) считает переводы строки внутри код-спанов по исходнику абзаца, `_token_links` прибавляет их к строке; при расхождении числа код-спанов с токенами markdown-it поправка не угадывается. `PARSER_VERSION` → `todoc-0.2.1-code-span-lines` (кэш разбора пересобирается). Перенос `agent-contract.md` в демо проходит предпросмотр (`ok: true`, 20 файлов).
