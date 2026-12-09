# work_queue: delete

Не удаляй очередь, попытки или receipts. Для отмены используй queues status --set cancelled --input-file JSON, reason и явное human confirmation; сначала preview, затем apply с hash. Самостоятельные task не отменяй каскадом. Отмена не останавливает внешний процесс; поздний факт фиксируй report без перезаписи отменённого outcome.
