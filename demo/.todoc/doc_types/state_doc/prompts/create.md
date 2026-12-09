# Создание: `state_doc`

Срез актуального состояния системы AS-IS в папке `state/` (или `projects/<slug>/state/`).

## Как создавать

1. Создать каркас документа с латинским kebab-именем файла и русским `title`:
   `todoc docs new --apply --doc-type state_doc --title "<Название среза>" --path state/<english-slug>.md`.
2. Заполнить разделы штатным редактором файлов: описывать исключительно то, что уже реализовано и проверено тестами (`AS-IS`), без будущих идей и незавершённых планов.
3. Не трогать вручную поля `created` и `updated` во front matter.
4. Завершить создание командой `todoc sync --apply --root KB state/<english-slug>.md` (`ok: true`, `diagnostics: []`).
