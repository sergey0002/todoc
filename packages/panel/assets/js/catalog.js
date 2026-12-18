/** Общий клиентский кэш каталога документов проекта: один запрос
 *  `/api/documents?limit=1000` на сессию/фокус проекта, затем фильтрация
 *  по типу/папке/поиску на клиенте без CLI на каждый клик. */

import { get, getPanelFocus, resultOf } from './api.js';

let cache = { key: null, promise: null };

export function loadDocCatalog() {
  const key = getPanelFocus() ?? '__default__';
  if (!cache.promise || cache.key !== key) {
    cache = {
      key,
      promise: get('documents', { limit: '1000' }).then(({ envelope, diagnostics }) => {
        if (diagnostics.length > 0) {
          return { items: null, complete: false, envelope, diagnostics, meta: {} };
        }
        const result = resultOf(envelope) ?? {};
        const meta = envelope?.data?.meta ?? {};
        const items = Array.isArray(result.items) ? result.items : [];
        const total = Number(meta.total ?? items.length);
        const complete = meta.truncated !== true || items.length >= total;
        return { items, complete, envelope, diagnostics, meta };
      }),
    };
  }
  return cache.promise;
}
