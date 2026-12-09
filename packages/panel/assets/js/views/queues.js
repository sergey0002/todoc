/** Вид «Очереди» (W11, замена плейсхолдера): `queues list` (без окна — эмпирика
 *  bug-scope-flags-inconsistent: у команды нет --project), пусто → честная заметка. Очередь правится
 *  только через очереди (semantic_write_required) — read-only показ. */

import { execCommand, resultOf } from '../api.js';
import { renderDiagnostics } from './common.js';

export default async function queuesView(host) {
  const box = document.createElement('div');
  box.className = 'queues-view';
  host.append(box);
  const { envelope, diagnostics } = await execCommand('queues list', {});
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const items = resultOf(envelope)?.items ?? [];
  if (!Array.isArray(items) || items.length === 0) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Очередей нет (queues list). Очереди правятся только через очереди — semantic_write_required.';
    box.append(note);
    return;
  }
  for (const queue of items) {
    const row = document.createElement('div');
    row.className = 'queues-view__row';
    const name = document.createElement('span');
    name.textContent = String(queue.name ?? queue.queue_id ?? queue.id ?? '');
    row.append(name);
    const progress = queue.progress ?? queue.done ?? queue.status;
    if (progress !== undefined) {
      const chip = document.createElement('span');
      chip.className = 'chip chip--count';
      chip.textContent = String(progress);
      row.append(chip);
    }
    box.append(row);
  }
}
