/** Вид «Инспектор» (W7): правая панель — агрегат /api/inspector (мета/теги,
 *  упоминания, соседи, дрейф, next_actions). Клики по сущностям — selection
 *  (D8); клики по next_actions подсвечивают и эмитят action.suggested —
 *  БЕЗ auto-execution (D16). */

import { get } from '../api.js';
import { getSelection, setSelection } from '../selection.js';
import { emit } from '../bus.js';
import { chip, renderDiagnostics } from './common.js';

export default async function inspectorView(host) {
  const box = document.createElement('div');
  box.className = 'inspector-view';
  host.append(box);
  const selection = getSelection();
  if (!selection) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Выберите сущность слева — инспектор покажет упоминания, соседей, теги и дрейф.';
    box.append(note);
    return;
  }
  const baseParams = { id: selection.id, kind: selection.kind ?? 'doc' };
  // Два параллельных запроса: мета (тот же argv, что у Обзора → single-flight
  // кэша = один CLI) и связи (relations graph, отдельный CLI параллельно).
  const linksPromise = get('inspector', { ...baseParams, meta: '0', links: '1', drift: '0' },
    { group: 'selection' });
  const { envelope, diagnostics } = await get('inspector', { ...baseParams, links: '0', drift: '0' },
    { group: 'selection' });
  if (getSelection()?.id !== selection.id) return;
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const result = envelope?.data?.result ?? {};

  const head = document.createElement('div');
  head.className = 'inspector-view__head';
  if (result.meta?.title) {
    const title = document.createElement('strong');
    title.textContent = String(result.meta.title);
    head.append(title);
  }
  if (result.meta?.hash) head.append(chip(String(result.meta.hash).slice(0, 12), 'chip chip--hash'));
  if (Array.isArray(result.meta?.tags)) {
    for (const tag of result.meta.tags) head.append(chip(`#${tag}`, 'chip chip--tag'));
  }
  box.append(head);

  const mentionsHost = document.createElement('div');
  mentionsHost.append(muted('загрузка…'));
  const neighborsHost = document.createElement('div');
  neighborsHost.append(muted('загрузка…'));
  box.append(section('Упоминания', mentionsHost));
  box.append(section('Соседи', neighborsHost));
  box.append(section('Дрейф пути', driftSection(result.drifts ?? [], baseParams)));
  box.append(section('Дальше', nextActionsSection(result.next_actions ?? [], box)));

  void linksPromise.then(({ envelope: linksEnvelope, diagnostics: linksDiag }) => {
    if (getSelection()?.id !== selection.id) return;
    if (linksDiag.length > 0) {
      if (linksDiag.some((d) => d.code === 'panel.cancelled')) return;
      renderDiagnostics(mentionsHost, linksDiag, linksEnvelope);
      neighborsHost.replaceChildren();
      return;
    }
    const linksResult = linksEnvelope?.data?.result ?? {};
    mentionsHost.replaceChildren(...mentionsSection(linksResult.mentions ?? []).childNodes);
    neighborsHost.replaceChildren(...neighborsSection(linksResult.neighbors ?? []).childNodes);
  });
}

function section(title, content) {
  const box = document.createElement('section');
  box.className = 'inspector-view__section';
  const heading = document.createElement('h4');
  heading.textContent = title;
  box.append(heading, content);
  return box;
}

function selectButton(id) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'md-link inspector-link';
  button.textContent = id;
  button.addEventListener('click', () => setSelection({
    kind: id.startsWith('rec:') ? 'record' : 'doc', id,
  }));
  return button;
}

function mentionsSection(mentions) {
  const box = document.createElement('div');
  if (mentions.length === 0) {
    box.append(muted('упоминаний нет'));
    return box;
  }
  for (const mention of mentions) {
    const row = document.createElement('div');
    row.className = 'inspector-view__row';
    row.append(selectButton(String(mention.peer)));
    row.append(muted(`(${mention.via || 'mention'})`));
    box.append(row);
  }
  return box;
}

function neighborsSection(neighbors) {
  const box = document.createElement('div');
  if (neighbors.length === 0) {
    box.append(muted('связей нет'));
    return box;
  }
  for (const neighbor of neighbors) {
    const row = document.createElement('div');
    row.className = 'inspector-view__row';
    row.append(chip(String(neighbor.type), 'chip chip--type'));
    row.append(selectButton(String(neighbor.peer)));
    box.append(row);
  }
  return box;
}

function driftRows(box, drifts) {
  box.replaceChildren();
  if (drifts.length === 0) {
    box.append(muted('дрейфа нет'));
    return;
  }
  for (const drift of drifts) {
    const row = document.createElement('div');
    row.className = 'inspector-view__drift';
    row.append(chip(String(drift.severity ?? 'warning'), 'chip chip--count'));
    row.append(document.createTextNode(String(drift.reason ?? drift.message ?? JSON.stringify(drift))));
    box.append(row);
  }
}

function driftSection(drifts, baseParams) {
  const box = document.createElement('div');
  driftRows(box, drifts);
  if (baseParams) {
    // stale тоже дорогой (иногда 7-10 с): проверяем дрейф по явной кнопке.
    const check = document.createElement('button');
    check.type = 'button';
    check.className = 'btn';
    check.textContent = 'Проверить дрейф';
    check.addEventListener('click', async () => {
      check.disabled = true;
      const { envelope, diagnostics } = await get('inspector', { ...baseParams, drift: '1' });
      check.disabled = false;
      if (diagnostics.length > 0) {
        renderDiagnostics(box, diagnostics, envelope);
        return;
      }
      driftRows(box, envelope?.data?.result?.drifts ?? []);
      if (!box.querySelector('button')) box.append(check);
    });
    box.append(check);
  }
  return box;
}

/** next_actions: клик подсвечивает и эмитит action.suggested (терминал/форма W8
 *  подставят команду); auto-execution запрещён (D16). */
function nextActionsSection(actions, hostBox) {
  const box = document.createElement('div');
  if (actions.length === 0) {
    box.append(muted('подсказок нет'));
    return box;
  }
  for (const action of actions) {
    const argvText = Array.isArray(action?.argv) ? action.argv.filter((part) => part !== 'todoc').join(' ') : null;
    const label = String(action?.command ?? action?.label ?? argvText ?? JSON.stringify(action));
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'next-action';
    button.textContent = label;
    button.title = 'Подставить действие в терминал/форму (без авто-исполнения — D16)';
    button.addEventListener('click', () => {
      for (const sibling of hostBox.querySelectorAll('.next-action')) {
        sibling.classList.remove('next-action--active');
      }
      button.classList.add('next-action--active');
      emit('action.suggested', { action, label });
    });
    box.append(button);
  }
  return box;
}

function muted(text) {
  const el = document.createElement('span');
  el.className = 'muted';
  el.textContent = text;
  return el;
}
