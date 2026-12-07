/** Вид «список» (kind=list): ленивый список через op вкладки, поиск, курсор.
 *  Клик по элементу → selection.changed (D8) → вкладки Обзор/Редактор следуют. */

import { rpc, resultOf } from '../api.js';
import { setSelection } from '../selection.js';
import { renderDiagnostics } from './common.js';

export default async function listView(host, tab) {
  const box = document.createElement('div');
  box.className = 'list-view';
  const bar = document.createElement('div');
  bar.className = 'list-view__bar';
  const search = document.createElement('input');
  search.type = 'search';
  search.className = 'list-view__search';
  search.placeholder = 'Поиск… (Enter)';
  search.setAttribute('aria-label', 'Поиск по списку');
  const more = document.createElement('button');
  more.type = 'button';
  more.className = 'btn list-view__more';
  more.textContent = 'Ещё';
  more.hidden = true;
  bar.append(search, more);
  const rows = document.createElement('div');
  rows.className = 'list-view__rows';
  const status = document.createElement('div');
  status.className = 'list-view__status';
  box.append(bar, rows, status);
  host.append(box);

  const params = {};
  for (const param of tab.params ?? []) {
    if (param?.name && param?.default !== undefined) params[param.name] = param.default;
  }
  let cursor = '';

  async function load(reset) {
    const callParams = { ...params, ...(reset ? {} : { '--cursor': cursor }) };
    if (search.value.trim() !== '') callParams['--query'] = search.value.trim();
    const { envelope, diagnostics } = await rpc(tab.id, firstOpName(tab), callParams);
    if (diagnostics.length > 0) {
      renderDiagnostics(status, diagnostics, envelope);
      return;
    }
    const result = resultOf(envelope);
    const items = result?.data?.result?.items ?? result?.items ?? [];
    if (!Array.isArray(items) || items.length === 0) {
      if (reset) rows.replaceChildren(emptyNote());
      return;
    }
    if (reset) rows.replaceChildren();
    for (const item of items) rows.append(rowFor(item, tab));
    cursor = result?.data?.result?.next_cursor ?? result?.next_cursor ?? '';
    more.hidden = cursor === '';
  }

  more.addEventListener('click', () => load(false));
  search.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') load(true);
  });
  await load(true);
}

function firstOpName(tab) {
  const names = Object.keys(tab.ops ?? {});
  return names.length > 0 ? names[0] : 'list';
}

function emptyNote() {
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = 'Пусто (ничего не найдено).';
  return note;
}

/** Строка списка: заголовок + подпись; клик выбирает сущность. */
function rowFor(item, tab) {
  const id = typeof item === 'string' ? item : item?.document_id ?? item?.record_id ?? item?.id ?? '';
  const title = typeof item === 'string' ? item : item?.title ?? id;
  const kind = tab.entity ?? (typeof item === 'object' && item !== null && item?.record_id ? 'record' : 'doc');
  const meta = typeof item === 'object' && item !== null
    ? [item?.doc_type ?? item?.entity_type, item?.updated].filter(Boolean).join(' · ')
    : '';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'list-view__row';
  button.title = id;
  const head = document.createElement('span');
  head.className = 'list-view__row-title';
  head.textContent = String(title ?? id);
  button.append(head);
  if (meta !== '') {
    const sub = document.createElement('span');
    sub.className = 'list-view__row-meta';
    sub.textContent = meta;
    button.append(sub);
  }
  button.addEventListener('click', () => setSelection({
    kind, id: String(id ?? ''), title: String(title ?? ''), hash: item?.hash, path: item?.path,
  }));
  return button;
}
