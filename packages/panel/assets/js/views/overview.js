/** Вид «Обзор» (kind=overview): конверт docs read / records read выбранной сущности.
 *  Чтение по умолчанию bounded (--budget 2000, D16); «показать целиком» — явная кнопка. */

import { rpc, resultOf } from '../api.js';
import { getSelection, setSelection } from '../selection.js';
import { chip, renderDiagnostics, readOnlyReasons } from './common.js';

const BUDGET = 2000;
const FIELDS = 'id,title,doc_type,hash,path,format,updated,tags,headings,related,text,truncated';

export default async function overviewView(host) {
  const box = document.createElement('div');
  box.className = 'overview-view';
  host.append(box);
  const selection = getSelection();
  if (!selection) {
    box.append(hint('Выберите сущность в левой панели — обзор покажет конверт чтения (D16: чтение по умолчанию ограничено бюджетом).'));
    return;
  }
  await renderEntity(box, selection, false);
}

async function renderEntity(box, selection, full) {
  const isDoc = selection.kind !== 'record';
  const params = { '--id': selection.id };
  if (isDoc) {
    // Без явного --fields/--budget CLI режет текст дефолтным бюджетом 4000;
    // «показать целиком» должен реально читать без усечения.
    params['--fields'] = FIELDS;
    params['--budget'] = full ? '1000000' : String(BUDGET);
  }
  const opName = isDoc ? 'read' : 'readRecord';
  let { envelope, diagnostics } = await rpc('center.overview', opName, params, null, null, { group: 'selection' });
  if (getSelection()?.id !== selection.id) return;
  // Структурированные документы (CSV/JSON/opaque) читаются не текстовой
  // проекцией: --fields/--budget к ним неприменимы — повторяем базовым read.
  if (isDoc && diagnostics.some((item) => ['docs.budget_not_applicable', 'fields.unknown'].includes(String(item?.code ?? '')))) {
    diagnostics = [];
    ({ envelope } = await rpc('center.overview', opName, { '--id': selection.id }, null, null, { group: 'selection' }));
    if (getSelection()?.id !== selection.id) return;
    const retryEnvelope = envelope;
    const retryOk = retryEnvelope?.ok === true;
    diagnostics = retryOk ? [] : (Array.isArray(retryEnvelope?.diagnostics) ? retryEnvelope.diagnostics : []);
  }
  const status = document.createElement('div');
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    box.replaceChildren(status);
    return;
  }
  const result = resultOf(envelope) ?? {};
  const entity = result?.data?.result ?? result ?? {};
  const data = entity.data && typeof entity.data === 'object' && !Array.isArray(entity.data) ? entity.data : entity;
  box.replaceChildren(status);

  const head = document.createElement('header');
  head.className = 'overview-view__head';
  const title = document.createElement('h3');
  title.textContent = entity.title || data.title || selection.title || selection.path || selection.id;
  head.append(title);
  const chips = document.createElement('div');
  chips.className = 'overview-view__chips';
  if (entity.doc_type) chips.append(chip(String(entity.doc_type), 'chip chip--type'));
  if (entity.entity_type ?? data.entity_type) chips.append(chip(String(entity.entity_type ?? data.entity_type), 'chip chip--type'));
  if (entity.hash) chips.append(chip(String(entity.hash).slice(0, 12), 'chip chip--hash'));
  if (entity.updated ?? data.updated) chips.append(chip(String(entity.updated ?? data.updated), 'chip'));
  const tags = Array.isArray(entity.tags) ? entity.tags : Array.isArray(data.tags) ? data.tags : [];
  for (const tag of tags) chips.append(chip(`#${tag}`, 'chip chip--tag'));
  if (entity.path) chips.append(chip(String(entity.path), 'chip chip--path'));
  head.append(chips);
  box.append(head);

  const reasons = await readOnlyReasons(entity);
  if (reasons.length > 0) {
    const { readOnlyNotice } = await import('./common.js');
    box.append(readOnlyNotice(reasons));
  }

  if (isDoc) {
    if (Array.isArray(entity.columns) && Array.isArray(entity.rows)) {
      renderStructured(box, entity);
    } else {
      renderDocument(box, entity, full);
    }
  } else {
    renderRecord(box, entity);
  }
}

function renderStructured(box, entity) {
  const meta = document.createElement('div');
  meta.className = 'muted';
  const total = entity.total ?? entity.rows.length;
  meta.textContent = `${entity.format ?? 'structured'} · строк: ${total}${entity.matched !== undefined ? ` · совпало: ${entity.matched}` : ''}${entity.truncated ? ' · показано фрагментом' : ''}`;
  box.append(meta);
  const wrap = document.createElement('div');
  wrap.className = 'structured-table-wrap';
  const table = document.createElement('table');
  table.className = 'structured-table';
  const columns = entity.columns.map((column) => String(column));
  const head = document.createElement('thead');
  const headRow = document.createElement('tr');
  for (const column of columns) {
    const th = document.createElement('th');
    th.textContent = column;
    headRow.append(th);
  }
  head.append(headRow);
  const body = document.createElement('tbody');
  for (const row of entity.rows.slice(0, 300)) {
    const tr = document.createElement('tr');
    for (const column of columns) {
      const td = document.createElement('td');
      const value = row?.[column];
      td.textContent = value === null || value === undefined ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value);
      tr.append(td);
    }
    body.append(tr);
  }
  table.append(head, body);
  wrap.append(table);
  box.append(wrap);
  if (entity.rows.length > 300) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = `Показаны первые 300 строк из ${entity.rows.length}; полный structured-read доступен через docs read с --rows/--pointer.`;
    box.append(note);
  }
}

function renderDocument(box, entity, full) {
  if (entity.truncated === true && !full) {
    const note = document.createElement('div');
    note.className = 'truncated-note';
    const text = document.createElement('span');
    text.textContent = `Документ показан фрагментом (${BUDGET} символов, честный truncated — D16). `;
    const showAll = document.createElement('button');
    showAll.type = 'button';
    showAll.className = 'btn';
    showAll.textContent = 'Показать целиком';
    showAll.addEventListener('click', () => renderEntity(box.parentElement ?? box, getSelection(), true));
    note.append(text, showAll);
    box.append(note);
  }
  const body = document.createElement('article');
  body.className = 'md';
  renderMarkdown(body, typeof entity.text === 'string' ? entity.text : '');
  box.append(body);

  const related = Array.isArray(entity.related) ? entity.related : [];
  if (related.length > 0) {
    const nav = document.createElement('section');
    nav.className = 'overview-view__related';
    nav.append(sectionTitle('Связи'));
    for (const rel of related) {
      const id = typeof rel === 'string' ? rel : rel?.id ?? rel?.target ?? '';
      if (id === '') continue;
      const link = document.createElement('button');
      link.type = 'button';
      link.className = 'md-link';
      link.textContent = String(id);
      link.addEventListener('click', () => setSelection({ kind: 'doc', id: String(id) }));
      nav.append(link);
    }
    box.append(nav);
  }
  const headings = Array.isArray(entity.headings) ? entity.headings : [];
  if (headings.length > 0) {
    const toc = document.createElement('section');
    toc.className = 'overview-view__toc';
    toc.append(sectionTitle('Структура'));
    for (const heading of headings) {
      const row = document.createElement('div');
      row.className = `overview-view__toc-row toc-l${heading?.level ?? 1}`;
      row.textContent = String(heading?.title ?? '');
      toc.append(row);
    }
    box.append(toc);
  }
}

function renderRecord(box, entity) {
  const pre = document.createElement('pre');
  pre.className = 'json-view';
  pre.textContent = JSON.stringify(entity, null, 2);
  box.append(pre);
}

function sectionTitle(text) {
  const el = document.createElement('h4');
  el.textContent = text;
  return el;
}

/** Простой markdown-рендер: заголовки, код, списки, инлайн-код/ссылки/жирный. */
export function renderMarkdown(host, text) {
  const lines = text.split('\n');
  let inCode = false;
  let listEl = null;
  const closeList = () => { listEl = null; };
  for (const line of lines) {
    if (line.trimStart().startsWith('```')) {
      const code = document.createElement(inCode ? 'pre' : 'div');
      if (!inCode) {
        const pre = document.createElement('pre');
        pre.className = 'md-code';
        host.append(pre);
        listEl = null;
        inCode = true;
      } else {
        inCode = false;
      }
      continue;
    }
    if (inCode) {
      const pre = host.lastElementChild;
      if (pre) pre.append(document.createTextNode(line + '\n'));
      continue;
    }
    const heading = /^(#{1,6})\s+(.*)$/.exec(line);
    if (heading) {
      listEl = null;
      const level = Math.min(heading[1].length + 2, 6);
      const el = document.createElement(`h${level}`);
      el.append(inline(heading[2]));
      host.append(el);
      continue;
    }
    const bullet = /^\s*[-*]\s+(.*)$/.exec(line);
    if (bullet) {
      if (!listEl) {
        listEl = document.createElement('ul');
        host.append(listEl);
      }
      const li = document.createElement('li');
      li.append(inline(bullet[1]));
      listEl.append(li);
      continue;
    }
    listEl = null;
    if (line.trim() === '') continue;
    const p = document.createElement('p');
    p.append(inline(line));
    host.append(p);
  }
  closeList();
}

/** Инлайн: `code`, **bold**, wiki-ссылки [[id|текст]] и [[id]]. */
function inline(text) {
  const fragment = document.createDocumentFragment();
  const pattern = /(`[^`]+`)|(\[\[([^\]|]+)(?:\|([^\]]+))?\]\])|(\*\*[^*]+\*\*)/g;
  let last = 0;
  let match;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) fragment.append(document.createTextNode(text.slice(last, match.index)));
    if (match[1]) {
      const code = document.createElement('code');
      code.textContent = match[1].slice(1, -1);
      fragment.append(code);
    } else if (match[2]) {
      const link = document.createElement('button');
      link.type = 'button';
      link.className = 'md-link';
      link.textContent = match[4] ?? match[3];
      const target = match[3].trim();
      link.addEventListener('click', () => setSelection({
        kind: target.startsWith('rec:') ? 'record' : 'doc',
        id: target,
      }));
      fragment.append(link);
    } else if (match[5]) {
      const bold = document.createElement('strong');
      bold.textContent = match[5].slice(2, -2);
      fragment.append(bold);
    }
    last = match.index + match[0].length;
  }
  if (last < text.length) fragment.append(document.createTextNode(text.slice(last)));
  return fragment;
}

function hint(text) {
  const el = document.createElement('p');
  el.className = 'muted';
  el.textContent = text;
  return el;
}
