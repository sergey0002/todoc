/** Вид «типы» (kind=types): списки типов + счётчики из /api/types. */

import { get } from '../api.js';
import { chip } from './common.js';

export default async function typesView(host, tab) {
  const kindParam = (tab.params ?? []).find((param) => param?.name === 'kind');
  const kinds = kindParam?.default
    ? [String(kindParam.default)]
    : ['dir_type', 'doc_type', 'entity_type', 'relation_type'];
  const { envelope, diagnostics } = await get('types');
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
      const typeId = typeof item === 'string' ? item : item?.type_id ?? item?.id ?? '';
      const row = document.createElement('div');
      row.className = 'types-view__row';
      row.append(chip(String(typeId), 'chip chip--type'));
      const count = counts[kind === 'doc_type' ? 'doc_type' : kind]?.[String(typeId)];
      if (count !== undefined) row.append(chip(String(count), 'chip chip--count'));
      if (typeof item === 'object' && item?.description) {
        const desc = document.createElement('span');
        desc.className = 'types-view__desc';
        desc.textContent = String(item.description);
        row.append(desc);
      }
      section.append(row);
    }
    box.append(section);
  }
  host.append(box);
}
