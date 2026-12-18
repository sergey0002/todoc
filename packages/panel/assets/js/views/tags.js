/** Вид «Теги» (W11, замена плейсхолдера): `tags list` (без окна — эмпирика
 *  bug-scope-flags-inconsistent) с счётчиками; клик по тегу подставляет `docs list --tag …` в
 *  терминал (action.suggested, D16 — без авто-исполнения). */

import { execCommand, resultOf } from '../api.js';
import { emit } from '../bus.js';
import { createTreeNode } from '../engine/tree.js';
import { renderDiagnostics, setHostChildCount } from './common.js';

export default async function tagsView(host) {
  const box = document.createElement('div');
  box.className = 'tags-view tree';
  host.append(box);
  const { envelope, diagnostics } = await execCommand('tags list', {});
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const items = resultOf(envelope)?.items ?? [];
  setHostChildCount(host, Array.isArray(items) ? items.length : 0);
  if (!Array.isArray(items) || items.length === 0) {
    box.append(muted('Тегов нет (tags list).'));
    return;
  }
  for (const tag of items) {
    const name = String(tag.tag ?? tag.name ?? '');
    const count = tag.docs ?? tag.count;
    box.append(createTreeNode({
      id: name,
      title: name,
      chips: count !== undefined && count !== null && count !== ''
        ? [{ text: String(count), className: 'chip chip--count' }]
        : [],
      titleAttr: `Подставить «docs list --tag ${name}» в терминал (без исполнения — D16)`,
      canHaveChildren: false,
      expandable: false,
      nodeClassName: 'tags-view__card',
      onSelect: () => emit('action.suggested', {
        label: `docs list --tag ${name}`,
        action: { argv: ['docs', 'list', '--tag', name] },
      }),
    }));
  }
}

function muted(text) {
  const el = document.createElement('span');
  el.className = 'muted';
  el.textContent = text;
  return el;
}
