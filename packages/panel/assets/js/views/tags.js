/** Вид «Теги» (W11, замена плейсхолдера): `tags list` (без окна — эмпирика
 *  bug-scope-flags-inconsistent) с счётчиками; клик по тегу подставляет `docs list --tag …` в
 *  терминал (action.suggested, D16 — без авто-исполнения). */

import { execCommand, resultOf } from '../api.js';
import { emit } from '../bus.js';
import { renderDiagnostics } from './common.js';

export default async function tagsView(host) {
  const box = document.createElement('div');
  box.className = 'tags-view';
  host.append(box);
  const { envelope, diagnostics } = await execCommand('tags list', {});
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const items = resultOf(envelope)?.items ?? [];
  if (!Array.isArray(items) || items.length === 0) {
    box.append(muted('Тегов нет (tags list).'));
    return;
  }
  for (const tag of items) {
    const name = String(tag.tag ?? tag.name ?? '');
    const row = document.createElement('button');
    row.type = 'button';
    row.className = 'tags-view__row';
    const label = document.createElement('span');
    label.textContent = name;
    const count = tag.docs ?? tag.count;
    const chipEl = document.createElement('span');
    chipEl.className = 'chip chip--count';
    chipEl.textContent = String(count ?? '');
    row.append(label, chipEl);
    row.title = 'Подставить «docs list --tag <тег>» в терминал (без исполнения — D16)';
    row.addEventListener('click', () => {
      emit('action.suggested', { label: `docs list --tag ${name}`, action: { argv: ['docs', 'list', '--tag', name] } });
    });
    box.append(row);
  }
}

function muted(text) {
  const el = document.createElement('span');
  el.className = 'muted';
  el.textContent = text;
  return el;
}
