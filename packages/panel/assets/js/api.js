/** Клиент API панели: конверт v2, диагностики, ошибки сети.
 *  Все вызовы идут через диспетчер engine/ajax.js (worker-pool, прогресс,
 *  отмена, история); форма результата для видов не изменилась. */

import { submit } from './engine/ajax.js';

/* Роутер W1 монтирует панель в корень хоста: API — /api/*, статика — /assets/*. */
const API = '/api';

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

async function viaQueue({ label, tab, slot, url, init }) {
  return submit({
    label,
    tab,
    slot,
    run: async (signal) => {
      let response;
      try {
        response = await fetch(url, { ...init, signal });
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
    url: `${API}/${route}${qs ? `?${qs}` : ''}`,
    init: { headers: { Accept: 'application/json' } },
  });
}

/**
 * POST /api/rpc {tab, op, params?, token?}.
 * Мутации: первый вызов без token → preview c panel.token; apply — с token.
 */
export function rpc(tab, op, params = {}, token = null, patch = null) {
  const body = { tab, op, params };
  if (token) body.token = token;
  if (patch) body.patch = patch;
  return viaQueue({
    label: `rpc ${tab}.${op}`,
    tab,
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

export function resultOf(envelope) {
  return envelope && envelope.ok === true && envelope.data && typeof envelope.data === 'object'
    ? envelope.data.result ?? null
    : null;
}
