/** Клиент API панели: конверт v2, диагностики, ошибки сети. */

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

/** GET /api/<route>?params → {envelope, diagnostics}. Бросает только на сетевой сбой. */
export async function get(route, params = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') query.set(key, String(value));
  }
  const qs = query.toString();
  let response;
  try {
    response = await fetch(`${API}/${route}${qs ? `?${qs}` : ''}`, { headers: { Accept: 'application/json' } });
  } catch (cause) {
    return { envelope: null, diagnostics: [{ code: 'panel.network', severity: 'error', message: String(cause) }] };
  }
  const envelope = await envelopeFrom(response);
  return { envelope, diagnostics: diagnosticsOf(envelope) };
}

/**
 * POST /api/rpc {tab, op, params?, token?}.
 * Мутации: первый вызов без token → preview c panel.token; apply — с token.
 */
export async function rpc(tab, op, params = {}, token = null, patch = null) {
  const body = { tab, op, params };
  if (token) body.token = token;
  if (patch) body.patch = patch;
  let response;
  try {
    response = await fetch(`${API}/rpc`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(body),
    });
  } catch (cause) {
    return { envelope: null, diagnostics: [{ code: 'panel.network', severity: 'error', message: String(cause) }] };
  }
  const envelope = await envelopeFrom(response);
  return { envelope, diagnostics: diagnosticsOf(envelope) };
}

/** POST /api/exec {id, args} — пульт (только kind=read на сервере). */
export async function execCommand(id, args = {}) {
  let response;
  try {
    response = await fetch(`${API}/exec`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ id, args }),
    });
  } catch (cause) {
    return { envelope: null, diagnostics: [{ code: 'panel.network', severity: 'error', message: String(cause) }] };
  }
  const envelope = await envelopeFrom(response);
  return { envelope, diagnostics: diagnosticsOf(envelope) };
}

export function resultOf(envelope) {
  return envelope && envelope.ok === true && envelope.data && typeof envelope.data === 'object'
    ? envelope.data.result ?? null
    : null;
}
