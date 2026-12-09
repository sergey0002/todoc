/** Вертикальный аккордеон-контейнер (D9, T3.5) — общий вид для вкладок-контейнеров
 *  ЛЮБОГО слота: клик по пункту раскрывает инлайн-спойлер с его содержимым,
 *  одновременно открыта только одна секция (single mode), контент секций ленивый
 *  (монтируется при первом раскрытии и кэшируется).
 *
 *  Гнездование «по типам» (T3.5): ребёнок kind=list раскрывается в вложенный
 *  аккордеон «Все» + типы из /api/types (с счётчиками-бейджами); секция типа
 *  лениво монтирует список этой сущности, отфильтрованный по типу (поиск и
 *  курсор даёт listView). Клик по сущности → selection.changed (D8) → центр.
 */

import { Accordion } from '../engine/accordion.js';
import { get, resultOf } from '../api.js';
import { renderView } from './fallback.js';
import { renderDiagnostics } from './common.js';

export default async function accordionView(host, tab) {
  const children = tab.children ?? [];
  const wrap = document.createElement('div');
  host.append(wrap); // Accordion делает host.replaceChildren — не трогаем слот
  new Accordion(wrap, children.map((child) => ({
    id: child.id,
    title: child.title,
    badge: child.children?.length ? String(child.children.length) : '',
    load: () => mountChild(child),
  })), { multiple: false });
}

/** Контент секции: для списков — вложенный аккордеон «по типам», иначе —
 *  собственный вид ребёнка (types/command/…), смонтированный инлайн. */
async function mountChild(child) {
  const body = document.createElement('div');
  body.className = 'accordion-nested';
  if ((child.kind ?? '') === 'list') {
    body.append(await byTypes(child));
    return body;
  }
  const inner = document.createElement('div');
  body.append(inner);
  try {
    await renderView(inner, child);
  } catch (cause) {
    const error = document.createElement('div');
    error.className = 'view-error';
    error.textContent = `Секция ${child.id}: ${cause?.message ?? cause}`;
    inner.replaceChildren(error);
  }
  return body;
}

/** «Документы по типам» / «Записи по типам»: типы из /api/types (choices_from
 *  подсказывает имя параметра и ключ счётчиков), секция типа — ленивый список. */
async function byTypes(child) {
  const wrap = document.createElement('div');
  const param = (child.params ?? []).find((entry) => String(entry?.name ?? '').startsWith('--'));
  const countsKey = String(param?.choices_from ?? 'types.doc_type').replace(/^types\./, '');
  const { envelope, diagnostics } = await get('types');
  if (diagnostics.length > 0) {
    renderDiagnostics(wrap, diagnostics, envelope);
    return wrap;
  }
  const result = resultOf(envelope) ?? {};
  const names = (result.types?.[countsKey] ?? [])
    .map((entry) => (typeof entry === 'string' ? entry : entry?.type_id ?? ''))
    .filter(Boolean);
  const counts = result.counts?.[countsKey] ?? {};
  const typeParam = param?.name ?? '--doc-type';
  const mountList = (type) => {
    const inner = document.createElement('div');
    const synthetic = type === null ? child : { ...child, params: [{ name: typeParam, default: type }] };
    renderView(inner, synthetic).catch((cause) => {
      const error = document.createElement('div');
      error.className = 'view-error';
      error.textContent = `Список ${type ?? 'все'}: ${cause?.message ?? cause}`;
      inner.replaceChildren(error);
    });
    return inner;
  };
  new Accordion(wrap, [
    { id: `${child.id}#all`, title: 'Все', load: () => mountList(null) },
    ...names.map((name) => ({
      id: `${child.id}#${name}`,
      title: name,
      badge: counts[name] !== undefined ? String(counts[name]) : '',
      load: () => mountList(name),
    })),
  ], { multiple: false });
  return wrap;
}
