# work_queue: read

Читай очередь через queues read/status/next и queues steps read. Показывай статус, исполнителя, время, последний результат/ошибку и счётчики попыток; полную историю запрашивай ограниченно. task_ref только read-through. based_on не означает conforms_to. Без checker соответствие unverified, mandatory блокирует done.
