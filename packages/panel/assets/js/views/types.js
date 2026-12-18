/** Вид «типы» (kind=types): карточки-кнопки типов + счётчики из /api/types.
 *  Клик по карточке раскрывает список сущностей этого типа (документы/записи)
 *  или детали типа связи; без горизонтального скролла на узкой панели. */

import { get, getCached, resultOf, prefetchEntity } from '../api.js';
import { loadDocCatalog } from '../catalog.js';
import { setSelection } from '../selection.js';
import { createTreeNode } from '../engine/tree.js';
import { renderDiagnostics, setHostChildCount } from './common.js';

export default async function typesView(host, tab) {
  const kindParam = (tab.params ?? []).find((param) => param?.name === 'kind');
  const kinds = kindParam?.default
    ? [String(kindParam.default)]
    : ['dir_type', 'doc_type', 'entity_type', 'relation_type'];
  // Быстрый первый рендер: только types list (1 CLI ~0.7–1.2 с). Счётчики
  // документов/записей (ещё 3 CLI) догружаются в фоне через 2.5 с, чтобы не
  // задерживать открытие раздела и не конкурировать с первым кликом.
  const { envelope, diagnostics } = await getCached('types', { counts: '0' });
  const box = document.createElement('div');
  box.className = 'types-view';
  if (diagnostics.length > 0) {
    const status = document.createElement('div');
    box.append(status);
    renderDiagnostics(status, diagnostics, envelope);
    host.append(box);
    return;
  }
  const result = envelope?.data?.result ?? {};
  const types = result.types ?? {};
  const counts = result.counts ?? {};
  for (const kind of kinds) {
    const section = document.createElement('section');
    section.className = 'types-view__group';
    const heading = document.createElement('h4');
    heading.textContent = kind;
    section.append(heading);
    const items = types[kind] ?? [];
    if (!Array.isArray(items) || items.length === 0) {
      const empty = document.createElement('p');
      empty.className = 'muted';
      empty.textContent = 'нет типов';
      section.append(empty);
    }
    for (const item of items) {
      section.append(typeCard(kind, item, counts));
    }
    box.append(section);
  }
  host.append(box);
  if (kinds.length === 1) {
    setHostChildCount(host, Number((types[kinds[0]] ?? []).length));
  }
  setTimeout(() => {
    void getCached('types', {}).then(({ envelope: fullEnvelope, diagnostics: fullDiag }) => {
      if (fullDiag.length > 0) return;
      const fullCounts = fullEnvelope?.data?.result?.counts ?? {};
      for (const root of box.querySelectorAll('.tree-node[data-kind]')) {
        const kind = root.dataset.kind;
        const typeId = root.dataset.typeId;
        if (kind === 'relation_type') continue;
        const count = Number(fullCounts?.[kind]?.[typeId] ?? 0);
        root.treeNode?.setChildCount(count);
      }
    });
  }, 250);
}

function typeCard(kind, item, counts) {
  const typeId = typeof item === 'string' ? item : item?.type_id ?? item?.id ?? '';
  const count = kind === 'relation_type' ? undefined : counts[kind]?.[String(typeId)];
  return createTreeNode({
    id: String(typeId),
    title: String(typeId),
    titleClassName: 'chip chip--type',
    description: typeof item === 'object' && item?.description ? String(item.description) : null,
    childCount: count ?? null,
    canHaveChildren: kind !== 'relation_type',
    expandable: true,
    dataset: { kind, typeId: String(typeId) },
    nodeClassName: 'types-view__card',
    load: async () => {
      const inner = document.createElement('div');
      inner.className = 'types-view__details-content';
      await fillDetails(inner, kind, String(typeId), item);
      return inner;
    },
  });
}

function entityNode({ id, title, meta, selection }) {
  return createTreeNode({
    id,
    title,
    meta,
    titleAttr: id,
    canHaveChildren: false,
    expandable: false,
    nodeClassName: 'types-view__entity-node',
    onSelect: () => setSelection(selection),
    onMouseEnter: () => prefetchEntity(selection),
    onFocus: () => prefetchEntity(selection),
  });
}

async function fillDetails(details, kind, typeId, item) {
  if (kind === 'doc_type' || kind === 'dir_type') {
    // Тот же каталог документов, что и в списке слева: после первой загрузки
    // раскрытие карточек мгновенное (без отдельного CLI на каждый тип).
    const catalog = await loadDocCatalog();
    let items = null;
    let diagnostics = [];
    let envelope = null;
    if (catalog.items && catalog.complete) {
      items = catalog.items
        .filter((doc) => (kind === 'doc_type'
          ? String(doc?.doc_type ?? '') === typeId
          : String(doc?.dir_type ?? '') === typeId))
        .slice(0, 50);
    } else {
      const params = { limit: '50' };
      if (kind === 'doc_type') params.doc_type = typeId; else params.dir_type = typeId;
      const res = await get('documents', params, { group: 'selection' });
      envelope = res.envelope;
      diagnostics = res.diagnostics;
      items = resultOf(envelope)?.items ?? [];
      if (diagnostics.length > 0) {
        details.replaceChildren();
        renderDiagnostics(details, diagnostics, envelope);
        return;
      }
    }
    details.replaceChildren();
    if (!Array.isArray(items) || items.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'muted';
      empty.textContent = 'Документов этого типа нет.';
      details.append(empty);
      return;
    }
    for (const doc of items) {
      const id = String(doc?.id ?? '');
      if (id === '') continue;
      const selection = {
        kind: 'doc', id, title: String(doc?.title ?? ''), path: doc?.path, hash: doc?.hash,
      };
      details.append(entityNode({
        id,
        title: String(doc?.title || doc?.path || id),
        meta: [doc?.doc_type, doc?.status, doc?.updated].filter(Boolean).join(' · '),
        selection,
      }));
    }
    return;
  }
  if (kind === 'entity_type') {
    const { envelope, diagnostics } = await get('records', { entity_type: typeId, limit: '50' }, { group: 'selection' });
    details.replaceChildren();
    if (diagnostics.length > 0) {
      renderDiagnostics(details, diagnostics, envelope);
      return;
    }
    const items = resultOf(envelope)?.items ?? [];
    if (!Array.isArray(items) || items.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'muted';
      empty.textContent = 'Записей этого типа нет.';
      details.append(empty);
      return;
    }
    for (const rec of items) {
      const id = String(rec?.record_id ?? rec?.id ?? '');
      if (id === '') continue;
      const data = rec?.data && typeof rec.data === 'object' ? rec.data : {};
      const title = String(data.title ?? rec?.title ?? id);
      const selection = {
        kind: 'record', id, title, path: rec?.path, hash: rec?.hash,
      };
      details.append(entityNode({
        id,
        title,
        meta: [rec?.entity_type ?? data.entity_type, rec?.path].filter(Boolean).join(' · '),
        selection,
      }));
    }
    return;
  }
  // relation_type и прочие: показываем поля дескриптора типа (описание уже в карточке).
  const pre = document.createElement('pre');
  pre.className = 'json-view';
  pre.textContent = JSON.stringify(item, null, 2);
  details.append(pre);
}
