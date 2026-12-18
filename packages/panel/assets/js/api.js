/** Клиент API панели: конверт v2, диагностики, ошибки сети.
 *  Все вызовы идут через диспетчер engine/ajax.js (worker-pool, прогресс,
 *  отмена, история); форма результата для видов не изменилась. */

import { submit } from './engine/ajax.js';

/* Роутер W1 монтирует панель в корень хоста: API — /api/*, статика — /assets/*. */
const API = '/api';

/** D13: выбранный фокус окна проектов (null — серверный по умолчанию,
 *  '*' — все проекты read-only, иначе slug проекта). Уходит заголовком. */
let panelFocus = null;

export function setPanelFocus(value) {
  panelFocus = value === undefined || value === null ? null : String(value);
}

export function getPanelFocus() {
  return panelFocus;
}

export function envelopeFrom(response) {
  return response.json().catch(() => null);
}

export function diagnosticsOf(envelope) {
  if (!envelope || typeof envelope !== 'object') {
    return [{ code: 'panel.unparseable', severity: 'error', message: 'Ответ сервера не разобран' }];
  }
  if (envelope.ok === true) return [];
  return Array.isArray(envelope.diagnostics) && envelope.diagnostics.length > 0
    ? envelope.diagnostics
    : [{ code: 'panel.error', severity: 'error', message: envelope.error?.message ?? 'Неизвестная ошибка' }];
}

async function viaQueue({ label, tab, slot, url, init, group = null }) {
  return submit({
    label,
    tab,
    slot,
    group,
    run: async (signal) => {
      let response;
      const headers = { ...(init?.headers ?? {}) };
      if (panelFocus !== null && panelFocus !== '') headers['X-Panel-Project'] = panelFocus;
      try {
        response = await fetch(url, { ...init, headers, signal });
      } catch (cause) {
        if (cause?.name === 'AbortError') {
          return {
            envelope: null,
            cancelled: true,
            diagnostics: [{ code: 'panel.cancelled', severity: 'notice', message: 'Вызов отменён' }],
          };
        }
        return { envelope: null, diagnostics: [{ code: 'panel.network', severity: 'error', message: String(cause) }] };
      }
      const envelope = await envelopeFrom(response);
      return { envelope, diagnostics: diagnosticsOf(envelope) };
    },
  });
}

/** GET /api/<route>?params → {envelope, diagnostics}.
 *  opts.fresh — обход серверного кэша чтений на этот вызов (panel.cache=bypassed). */
export function get(route, params = {}, opts = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') query.set(key, String(value));
  }
  if (opts.fresh === true) query.set('fresh', '1');
  const qs = query.toString();
  return viaQueue({
    label: `GET ${route}`,
    tab: opts.tab ?? null,
    group: opts.group ?? null,
    url: `${API}/${route}${qs ? `?${qs}` : ''}`,
    init: { headers: { Accept: 'application/json' } },
  });
}

const getCache = new Map();

/** Клиентский кэш статических для сессии GET-ответов (/api/types, /api/descriptors,
 *  /api/projects): без него каждое раскрытие секции аккордеона заново гоняло
 *  тяжёлый агрегат. Ошибки не кэшируются. */
export function getCached(route, params = {}) {
  const key = `${route}?${JSON.stringify(params)}`;
  if (!getCache.has(key)) {
    const promise = get(route, params).then((result) => {
      if (!result?.envelope || result.envelope.ok !== true) getCache.delete(key);
      return result;
    });
    getCache.set(key, promise);
  }
  return getCache.get(key);
}

/**
 * POST /api/rpc {tab, op, params?, token?}.
 * Мутации: первый вызов без token → preview c panel.token; apply — с token.
 */
export function rpc(tab, op, params = {}, token = null, patch = null, opts = {}) {
  const body = { tab, op, params };
  if (token) body.token = token;
  if (patch) body.patch = patch;
  return viaQueue({
    label: `rpc ${tab}.${op}`,
    tab,
    group: opts.group ?? null,
    url: `${API}/rpc`,
    init: {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(body),
    },
  });
}

/** POST /api/exec {id, args} — пульт (только kind=read на сервере). */
export function execCommand(id, args = {}) {
  return viaQueue({
    label: `exec ${id}`,
    url: `${API}/exec`,
    init: {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ id, args }),
    },
  });
}

/** Лёгкий prefetch «Обзора» при наведении на строку/карточку: к моменту клика
 *  cold CLI уже выполнен или идёт, и серверный single-flight отдаёт результат
 *  без второй копии процесса. */
let prefetchTimer = null;
let prefetchLast = null;
export function prefetchEntity(entity, delay = 140) {
  if (!entity?.id) return;
  if (prefetchTimer) clearTimeout(prefetchTimer);
  const key = `${entity.kind ?? 'doc'}|${entity.id}`;
  prefetchTimer = setTimeout(() => {
    prefetchTimer = null;
    if (prefetchLast === key) return;
    prefetchLast = key;
    const params = entity.kind === 'record'
      ? { '--id': entity.id }
      : {
        '--id': entity.id,
        '--fields': 'id,title,doc_type,hash,path,format,updated,tags,headings,related,text,truncated',
        '--budget': '2000',
      };
    void rpc('center.overview', entity.kind === 'record' ? 'readRecord' : 'read',
      params, null, null, { group: 'prefetch' });
  }, delay);
}

export function resultOf(envelope) {
  return envelope && envelope.ok === true && envelope.data && typeof envelope.data === 'object'
    ? envelope.data.result ?? null
    : null;
}
