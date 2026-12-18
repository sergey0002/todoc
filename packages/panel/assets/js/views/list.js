/** Вид «список» (kind=list): ленивый список через op вкладки, поиск, курсор.
 *  Клик по элементу → selection.changed (D8) → вкладки Обзор/Редактор следуют. */

import { rpc, resultOf, prefetchEntity } from '../api.js';
import { createTreeNode } from '../engine/tree.js';
import { loadDocCatalog } from '../catalog.js';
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

  const params = { '--limit': '50' };
  for (const param of tab.params ?? []) {
    if (param?.name && param?.default !== undefined) params[param.name] = param.default;
  }
  let cursor = '';
  const PAGE = 50;
  let catalogOffset = 0;

  async function load(reset) {
    const query = search.value.trim();
    if (Boolean(tab.ops?.catalog)) {
      const catalog = await loadDocCatalog();
      if (catalog.items && catalog.complete) {
        if (catalog.diagnostics?.length > 0) {
          renderDiagnostics(status, catalog.diagnostics, catalog.envelope);
          return;
        }
        const wantedType = params['--doc-type'] ?? '';
        const needle = query.toLowerCase();
        const matched = catalog.items.filter((item) => {
          if (wantedType !== '' && String(item?.doc_type ?? '') !== String(wantedType)) return false;
          if (needle === '') return true;
          return `${item?.id ?? ''} ${item?.title ?? ''} ${item?.path ?? ''} ${item?.doc_type ?? ''}`
            .toLowerCase().includes(needle);
        });
        if (reset) {
          rows.replaceChildren();
          catalogOffset = 0;
        }
        const page = matched.slice(catalogOffset, catalogOffset + PAGE);
        for (const item of page) rows.append(rowFor(item, tab));
        catalogOffset += page.length;
        if (matched.length === 0 && reset) rows.append(emptyNote());
        more.hidden = catalogOffset >= matched.length;
        return;
      }
    }
    // docs list/records list не принимают --query; если у вкладки объявлена
    // op search (docs search) — идём в неё, иначе фильтруем страницу локально.
    const useSearchOp = query !== '' && Boolean(tab.ops?.search);
    const opName = useSearchOp ? 'search' : firstOpName(tab);
    const callParams = {...params, ...(reset ? {} : { '--cursor': cursor }) };
    if (useSearchOp) callParams['--query'] = query;
    const { envelope, diagnostics } = await rpc(tab.id, opName, callParams);
    if (diagnostics.length > 0) {
      renderDiagnostics(status, diagnostics, envelope);
      return;
    }
    const result = resultOf(envelope);
    let items = result?.data?.result?.items ?? result?.items ?? [];
    if (!useSearchOp && query !== '') {
      const needle = query.toLowerCase();
      items = (Array.isArray(items) ? items : []).filter((item) => {
        const id = typeof item === 'string' ? item : `${item?.id ?? ''} ${item?.title ?? ''} ${item?.path ?? ''}`;
        return id.toLowerCase().includes(needle);
      });
    }
    if (!Array.isArray(items) || items.length === 0) {
      if (reset) rows.replaceChildren(emptyNote());
      more.hidden = true;
      return;
    }
    if (reset) rows.replaceChildren();
    for (const item of items) rows.append(rowFor(item, tab));
    // CLI кладёт курсор в data.meta.next_cursor (не в result).
    cursor = result?.data?.result?.next_cursor
      ?? result?.next_cursor
      ?? envelope?.data?.meta?.next_cursor
      ?? '';
    more.hidden = cursor === '' || useSearchOp;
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
  const inner = typeof item === 'object' && item !== null && item.data && typeof item.data === 'object'
    ? item.data : item;
  const title = typeof item === 'string' ? item : inner?.title ?? item?.title ?? id;
  const kind = tab.entity ?? (typeof item === 'object' && item !== null && item?.record_id ? 'record' : 'doc');
  const meta = typeof item === 'object' && item !== null
    ? [inner?.doc_type ?? inner?.entity_type, inner?.updated ?? item?.updated].filter(Boolean).join(' · ')
    : '';
  const selection = {
    kind, id: String(id ?? ''), title: String(title ?? ''), hash: item?.hash, path: item?.path,
  };
  return createTreeNode({
    id: String(id ?? ''),
    title: String(title ?? id),
    meta,
    titleAttr: id,
    canHaveChildren: false,
    expandable: false,
    nodeClassName: 'list-view__card',
    onSelect: () => setSelection(selection),
    onMouseEnter: () => prefetchEntity(selection),
    onFocus: () => prefetchEntity(selection),
  });
}
