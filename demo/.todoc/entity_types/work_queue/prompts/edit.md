# work_queue: edit

Изменяй через queues edit и queues steps status/retry/decide/report с input-file, preview/apply и hash. Сохраняй attempts/receipts, required и mandatory гейты. После ошибки политика выбирает recovery branch, вопрос, предложение retry или stop; CLI не исполняет внешние команды. Retry требует сверки effect_state; успешную работу повторяй новыми узлами repeat_of. Прямую правку финализируй `todoc sync --apply`: это snapshot, не доказательство прошлых переходов.
