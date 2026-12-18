/** Вид «Очереди» (W11, замена плейсхолдера): `queues list` (без окна — эмпирика
 *  bug-scope-flags-inconsistent: у команды нет --project), пусто → честная заметка. Очередь правится
 *  только через очереди (semantic_write_required) — показ и выбор записи в Обзоре. */

import { execCommand, resultOf } from '../api.js';
import { createTreeNode } from '../engine/tree.js';
import { setSelection } from '../selection.js';
import { renderDiagnostics, setHostChildCount } from './common.js';

export default async function queuesView(host) {
  const box = document.createElement('div');
  box.className = 'queues-view tree';
  host.append(box);
  const { envelope, diagnostics } = await execCommand('queues list', {});
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const items = resultOf(envelope)?.items ?? [];
  setHostChildCount(host, Array.isArray(items) ? items.length : 0);
  if (!Array.isArray(items) || items.length === 0) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Очередей нет (queues list). Очереди правятся только через очереди — semantic_write_required.';
    box.append(note);
    return;
  }
  for (const queue of items) {
    const id = String(queue.record_id ?? queue.queue_id ?? queue.id ?? '');
    const title = String(queue.title ?? queue.name ?? id);
    const done = queue.counts?.done ?? queue.progress ?? queue.done;
    const chips = [
      queue.status !== undefined ? { text: String(queue.status) } : null,
      done !== undefined ? { text: `done: ${done}` } : null,
      queue.ready_count !== undefined ? { text: `ready: ${queue.ready_count}` } : null,
    ].filter(Boolean);
    const selection = id !== '' ? { kind: 'record', id, title, path: queue.path } : null;
    box.append(createTreeNode({
      id,
      title,
      chips,
      titleAttr: id || title,
      canHaveChildren: false,
      expandable: false,
      nodeClassName: 'queues-view__card',
      onSelect: selection ? () => setSelection(selection) : undefined,
    }));
  }
}
