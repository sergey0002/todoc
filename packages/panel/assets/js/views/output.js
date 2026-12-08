/** Вид «Вывод» (W8): таблица кольцевого журнала вызовов моста (200), фильтр
 *  ошибок, раскрытие конверта. Данные — GET /api/calls (newest first). */

import { get } from '../api.js';
import { renderDiagnostics } from './common.js';

export default async function outputView(host) {
  const box = document.createElement('div');
  box.className = 'output-view';
  host.append(box);
  const { envelope, diagnostics } = await get('calls');
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const items = envelope?.data?.result?.items ?? [];

  const bar = document.createElement('div');
  bar.className = 'output-view__bar';
  const errorsOnly = document.createElement('label');
  errorsOnly.className = 'output-view__filter';
  const checkbox = document.createElement('input');
  checkbox.type = 'checkbox';
  errorsOnly.append(checkbox, document.createTextNode('только ошибки'));
  const count = document.createElement('span');
  count.className = 'muted';
  bar.append(errorsOnly, count);
  box.append(bar);

  const table = document.createElement('div');
  box.append(table);

  const render = () => {
    const visible = checkbox.checked ? items.filter((item) => item?.ok === false || item?.error) : items;
    count.textContent = `${visible.length} из ${items.length} вызовов`;
    table.replaceChildren();
    if (visible.length === 0) {
      const note = document.createElement('p');
      note.className = 'muted';
      note.textContent = 'Вызовов пока нет.';
      table.append(note);
      return;
    }
    for (const item of visible) {
      table.append(callRow(item));
    }
  };
  checkbox.addEventListener('change', render);
  render();
}

function callRow(item) {
  const row = document.createElement('div');
  row.className = 'output-view__row';
  const head = document.createElement('button');
  head.type = 'button';
  head.className = `output-view__head${item?.ok === false ? ' output-view__head--error' : ''}`;
  const at = document.createElement('span');
  at.className = 'output-view__at';
  at.textContent = String(item?.at ?? '');
  const command = document.createElement('span');
  command.className = 'output-view__cmd';
  const argv = Array.isArray(item?.argv) ? item.argv : [];
  command.textContent = argv.filter((token) => !['--output', 'json'].includes(token)).slice(0, 6).join(' ');
  command.title = argv.join(' ');
  const meta = document.createElement('span');
  meta.className = 'output-view__meta';
  meta.textContent = `${item?.duration_ms ?? '?'} мс${item?.ok === false ? ' · ' + (item?.error?.code ?? 'ошибка') : ''}`;
  head.append(at, command, meta);
  const detail = document.createElement('pre');
  detail.className = 'json-view';
  detail.hidden = true;
  head.addEventListener('click', () => {
    detail.hidden = !detail.hidden;
    if (!detail.hidden && !detail.textContent) {
      detail.textContent = JSON.stringify(item ?? {}, null, 2);
    }
  });
  row.append(head, detail);
  return row;
}
