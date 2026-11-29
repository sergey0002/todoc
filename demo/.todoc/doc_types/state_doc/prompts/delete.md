# Удаление: `state_doc`

Вывод из обращения устаревшего среза состояния `state_doc`.

## Порядок действий

1. Проверить входящие ссылки и зеркальные записи (`todoc validate --all`, `todoc relations graph`).
2. Предпочтительно не удалять файл физически, а перевести `status` в `deprecated` или `superseded` со ссылкой на новый срез и выполнить `todoc sync --apply --root KB state/<slug>.md`.
3. Если физическое удаление необходимо — сначала перевести все ссылки и зеркальные `document:*`, затем удалить файл и выполнить `todoc validate --all` и `todoc index rebuild`.
