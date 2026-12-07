/** Общие помощники видов: диагностики, чипы, проверка read-only (D14). */

import { get } from '../api.js';

export function renderDiagnostics(host, diagnostics) {
  host.replaceChildren();
  const box = document.createElement('div');
  box.className = 'diag-box';
  for (const diagnostic of diagnostics) {
    const item = document.createElement('div');
    item.className = `diag-box__item diag-box__item--${diagnostic?.severity ?? 'error'}`;
    item.textContent = `${diagnostic?.code ?? 'panel.error'}: ${diagnostic?.message ?? ''}`;
    if (diagnostic?.hint) {
      const hint = document.createElement('div');
      hint.className = 'diag-box__hint';
      hint.textContent = diagnostic.hint;
      item.append(hint);
    }
    box.append(item);
  }
  host.append(box);
}

export function chip(text, className = 'chip') {
  const el = document.createElement('span');
  el.className = className;
  el.textContent = text;
  return el;
}

/** Read-only причины (D14): readonly-режим, generated:true, work_queue, core без фокуса. */
export async function readOnlyReasons(entity) {
  const reasons = [];
  const { envelope } = await get('meta');
  const meta = envelope?.data?.result ?? null;
  if (meta?.readonly) reasons.push('панель в read-only режиме');
  if (entity?.generated === true) {
    reasons.push('generated: true — файл правится генератором (references/, exports/)');
  }
  if (entity?.entity_type === 'work_queue' || entity?.doc_type === 'work_queue') {
    reasons.push('work_queue правится только через очереди (queue.semantic_write_required)');
  }
  if (entity?.project === 'core' && meta?.project !== 'core') {
    reasons.push('сущность из core, а окно проектов — не core');
  }
  const path = typeof entity?.path === 'string' ? entity.path : '';
  if (path.startsWith('references/') || path.startsWith('exports/')) {
    reasons.push('файл из references//exports/ — правится генератором');
  }
  return reasons;
}

export function readOnlyNotice(reasons) {
  const box = document.createElement('div');
  box.className = 'readonly-notice';
  const title = document.createElement('strong');
  title.textContent = 'Только чтение. ';
  box.append(title);
  box.append(document.createTextNode(reasons.join('; ') + '.'));
  return box;
}
