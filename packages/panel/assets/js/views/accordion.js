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
import { getCached, execCommand, get, resultOf } from '../api.js';
import { renderView } from './fallback.js';
import { renderDiagnostics } from './common.js';

export default async function accordionView(host, tab) {
  const children = tab.children ?? [];
  const wrap = document.createElement('div');
  host.append(wrap); // Accordion делает host.replaceChildren — не трогаем слот
  const acc = new Accordion(wrap, children.map((child) => ({
    id: child.id,
    title: child.title,
    childCount: undefined,
    load: () => mountChild(child),
  })), { multiple: false });
  scheduleSectionCounts(acc, children);
}

/** Фоновое заполнение счётчиков у всех родителей-секций: сначала дешёвые
 *  кэшированные агрегаты, тяжёлые — с разнесением по времени, чтобы не
 *  задерживать первый рендер и клики. Для видов, которые сами знают число
 *  строк (журнал/диагностики/очереди), счётчик обновляется видом при открытии. */
function scheduleSectionCounts(acc, children) {
  const has = (id) => children.some((child) => child.id === id);
  const setCount = (id, value) => {
    if (has(id) && Number.isFinite(Number(value))) acc.setChildCount(id, Number(value));
  };
  const delay = (ms, fn) => setTimeout(() => { void fn(); }, ms);

  delay(200, async () => {
    const { envelope, diagnostics } = await getCached('types', { counts: '0' });
    if (diagnostics.length > 0) return;
    const types = resultOf(envelope)?.types ?? {};
    const dirTypes = Array.isArray(types.dir_type) ? types.dir_type.length : 0;
    const docTypes = Array.isArray(types.doc_type) ? types.doc_type.length : 0;
    const entityTypes = Array.isArray(types.entity_type) ? types.entity_type.length : 0;
    const relationTypes = Array.isArray(types.relation_type) ? types.relation_type.length : 0;
    setCount('left.entities.docs', 1 + docTypes);
    setCount('left.entities.records', 1 + entityTypes);
    setCount('left.entities.dirTypes', dirTypes);
    setCount('left.entities.docTypes', docTypes);
    setCount('left.entities.entityTypes', entityTypes);
    setCount('left.entities.relationTypes', relationTypes);
  });

  delay(300, async () => {
    const { envelope, diagnostics } = await getCached('descriptors');
    if (diagnostics.length > 0) return;
    const result = resultOf(envelope) ?? {};
    const total = Number(result.total ?? 0);
    const fromGroups = Object.values(result.groups ?? {})
      .reduce((sum, items) => sum + (Array.isArray(items) ? items.length : 0), 0);
    setCount('left.entities.commands', Number.isFinite(total) && total > 0 ? total : fromGroups);
  });

  delay(500, async () => {
    const { envelope, diagnostics } = await get('log', { limit: '50' });
    if (diagnostics.length > 0) return;
    const items = resultOf(envelope)?.items;
    if (Array.isArray(items)) setCount('left.entities.log', items.length);
  });

  delay(800, async () => {
    const { envelope, diagnostics } = await execCommand('skills tree', {});
    if (diagnostics.length > 0) return;
    const skills = resultOf(envelope)?.skills;
    if (Array.isArray(skills)) {
      const sections = new Set(skills.map((skill) => String(skill?.section ?? '')).filter(Boolean));
      setCount('left.entities.skills', sections.size);
    }
  });

  delay(1100, async () => {
    const { envelope, diagnostics } = await execCommand('tags list', {});
    if (diagnostics.length > 0) return;
    const items = resultOf(envelope)?.items;
    if (Array.isArray(items)) setCount('left.entities.tags', items.length);
  });

  delay(1500, async () => {
    const { envelope, diagnostics } = await getCached('types', {});
    if (diagnostics.length > 0) return;
    const counts = resultOf(envelope)?.counts?.entity_type ?? {};
    setCount('left.entities.flows', counts.agent_flow ?? 0);
    setCount('left.entities.queues', counts.work_queue ?? 0);
  });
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
  // Быстрый первый рендер: только types list (1 CLI). Счётчики документов/записей
  // (ещё 2 тяжёлых list-вызова) догружаем в фоне и проставляем бейджи.
  const { envelope, diagnostics } = await getCached('types', { counts: '0' });
  if (diagnostics.length > 0) {
    renderDiagnostics(wrap, diagnostics, envelope);
    return wrap;
  }
  const result = resultOf(envelope) ?? {};
  const names = (result.types?.[countsKey] ?? [])
    .map((entry) => (typeof entry === 'string' ? entry : entry?.type_id ?? ''))
    .filter(Boolean);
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
  const acc = new Accordion(wrap, [
    { id: `${child.id}#all`, title: 'Все', childCount: undefined, load: () => mountList(null) },
    ...names.map((name) => ({
      id: `${child.id}#${name}`,
      title: name,
      childCount: undefined,
      load: () => mountList(name),
    })),
  ], { multiple: false });
  // Счётчики типов и «Все» — из полного /api/types; после загрузки обновляем
  // единый индикатор у каждого родителя (включая 0).
  const applyCounts = () => {
    void getCached('types', {}).then(({ envelope: fullEnvelope, diagnostics: fullDiag }) => {
      if (fullDiag.length > 0) return;
      const fullResult = resultOf(fullEnvelope) ?? {};
      const fullCounts = fullResult.counts?.[countsKey] ?? {};
      const total = Object.values(fullCounts).reduce((sum, value) => sum + Number(value ?? 0), 0);
      acc.setChildCount(`${child.id}#all`, total);
      for (const name of names) {
        acc.setChildCount(`${child.id}#${name}`, Number(fullCounts[name] ?? 0));
      }
    });
  };
  setTimeout(applyCounts, 250);
  return wrap;
}
