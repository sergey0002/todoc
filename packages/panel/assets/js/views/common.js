/** Общие помощники видов: диагностики, guidance (P15), чипы, read-only (D14). */

import { get, execCommand } from '../api.js';
import { setSelection } from '../selection.js';
import { childCountBadge, updateChildCount } from '../childCount.js';

/** Диагностики; при переданном конверте — guidance.items (кликабельные скилы/
 *  доки) и next_actions как подсказки без auto-execution (P15, adr-guidance-p15, D16). */
export function renderDiagnostics(host, diagnostics, envelope = null) {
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
  if (envelope && typeof envelope === 'object') appendGuidance(host, envelope);
}

function appendGuidance(host, envelope) {
  const items = Array.isArray(envelope.guidance?.items) ? envelope.guidance.items : [];
  const nextActions = Array.isArray(envelope.next_actions) ? envelope.next_actions : [];
  if (items.length === 0 && nextActions.length === 0) return;
  const box = document.createElement('div');
  box.className = 'guidance';
  for (const item of items) {
    if (item?.hint) {
      const hint = document.createElement('div');
      hint.className = 'guidance__hint';
      hint.textContent = item.hint;
      box.append(hint);
    }
    const links = document.createElement('div');
    links.className = 'guidance__links';
    for (const skill of item?.skills ?? []) links.append(guidanceSkill(skill));
    for (const doc of item?.docs ?? []) links.append(guidanceDoc(doc));
    if (links.childElementCount > 0) box.append(links);
  }
  if (nextActions.length > 0) {
    const note = document.createElement('div');
    note.className = 'guidance__next-label';
    note.textContent = 'Подсказки CLI (не выполняются автоматически — D16):';
    const list = document.createElement('div');
    list.className = 'guidance__next';
    for (const action of nextActions) {
      const entry = document.createElement('span');
      entry.className = 'guidance__next-item';
      const code = document.createElement('code');
      code.textContent = (action?.argv ?? []).join(' ');
      entry.append(code);
      if (action?.purpose) {
        const purpose = document.createElement('span');
        purpose.className = 'muted';
        purpose.textContent = ` — ${action.purpose}`;
        entry.append(purpose);
      }
      list.append(entry);
    }
    box.append(note, list);
  }
  host.append(box);
}

/** Скил: клик — инлайн-чтение skills read (read-only, без мутаций). */
function guidanceSkill(skill) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'guidance__link';
  button.textContent = `⚙ скил ${skill}`;
  button.title = 'Показать содержимое скила (skills read)';
  button.addEventListener('click', async () => {
    const existing = button.nextElementSibling;
    if (existing?.classList?.contains('guidance__skill-body')) {
      existing.remove();
      return;
    }
    button.disabled = true;
    const { envelope, diagnostics } = await execCommand('skills read', { '--path': skill });
    button.disabled = false;
    if (diagnostics.length > 0) {
      button.textContent = `⚙ скил ${skill} — ${diagnostics[0]?.code ?? 'ошибка'}`;
      return;
    }
    const result = envelope?.data?.result ?? {};
    const body = document.createElement('pre');
    body.className = 'guidance__skill-body';
    body.textContent = String(result.content ?? '').slice(0, 4000);
    button.after(body);
  });
  return button;
}

/** Документ: клик — selection.changed → Обзор открывает сущность (D8). */
function guidanceDoc(doc) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'guidance__link';
  button.textContent = `📄 ${doc}`;
  button.title = 'Открыть документ в Обзоре';
  button.addEventListener('click', () => {
    setSelection({ id: doc, entity_type: 'doc', title: doc });
  });
  return button;
}

export function chip(text, className = 'chip') {
  const el = document.createElement('span');
  el.className = className;
  el.textContent = text;
  return el;
}

/** Обновляет единый счётчик дочерних элементов у ближайшего родителя-
 *  дерева (TreeNode/Accordion) для вида, смонтированного в его теле. */
export function setHostChildCount(host, count, opts = {}) {
  const item = host?.closest?.('.tree-node, .accordion__item');
  if (!item) return;
  if (item.treeNode) {
    item.treeNode.setChildCount(count, opts);
    return;
  }
  const head = item.querySelector(':scope > .tree-node__head, :scope > .accordion__head');
  if (!head) return;
  let badge = head.querySelector(':scope > .child-count');
  if (!badge) {
    badge = childCountBadge({ count, canHave: opts.canHave ?? true, loading: opts.loading ?? false });
    const extra = head.querySelector(':scope > .tree-node__badge, :scope > .accordion__badge');
    if (extra) head.insertBefore(badge, extra);
    else head.append(badge);
  } else {
    updateChildCount(badge, { count, canHave: opts.canHave ?? true, loading: opts.loading ?? false });
  }
}

/** Read-only причины (D14): readonly-режим, generated:true, work_queue, core без фокуса. */
export async function readOnlyReasons(entity) {
  const reasons = [];
  const { envelope } = await get('meta');
  const meta = envelope?.data?.result ?? null;
  if (meta?.readonly) reasons.push('панель в read-only режиме');
  const data = entity?.data && typeof entity.data === 'object' && !Array.isArray(entity.data)
    ? entity.data
    : entity;
  if ((entity?.generated ?? data?.generated) === true) {
    reasons.push('generated: true — файл правится генератором (references/, exports/)');
  }
  if (data?.entity_type === 'work_queue' || data?.doc_type === 'work_queue' || entity?.doc_type === 'work_queue') {
    reasons.push('work_queue правится только через очереди (queue.semantic_write_required)');
  }
  if ((entity?.project ?? data?.project) === 'core' && meta?.project !== 'core') {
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
