/** Вид «Диагностики» (W8): validate --all + stale + manifest.errors; клик по
 *  пути — выбор сущности (docs читают doc:<id или путь>, D8). */

import { get } from '../api.js';
import { setSelection } from '../selection.js';
import { chip, renderDiagnostics, setHostChildCount } from './common.js';

export default async function diagnosticsView(host) {
  const box = document.createElement('div');
  box.className = 'diagnostics-view';
  host.append(box);
  const { envelope, diagnostics } = await get('diagnostics', {}, { fresh: true });
  if (diagnostics.length > 0) {
    const status = document.createElement('div');
    box.append(status);
    renderDiagnostics(status, diagnostics, envelope);
    return;
  }
  const result = envelope?.data?.result ?? {};
  const validate = result.validate ?? { ok: true, diagnostics: [] };
  const problemCount = (Array.isArray(validate.diagnostics) ? validate.diagnostics.length : 0)
    + (Array.isArray(result.stale) ? result.stale.length : 0)
    + (Array.isArray(result.manifest_errors) ? result.manifest_errors.length : 0);
  setHostChildCount(host, problemCount);
  const head = document.createElement('div');
  head.className = 'diagnostics-view__head';
  head.append(chip(validate.ok ? 'validate: чисто' : `validate: ${validate.diagnostics.length} проблем`,
    validate.ok ? 'chip chip--ok' : 'chip chip--count'));
  if ((result.stale ?? []).length > 0) {
    head.append(chip(`stale: ${(result.stale).length}`, 'chip chip--count'));
  }
  if ((result.manifest_errors ?? []).length > 0) {
    head.append(chip(`вкладки: ${(result.manifest_errors).length}`, 'chip chip--count'));
  }
  box.append(head);

  const table = document.createElement('div');
  box.append(table);
  for (const diagnostic of validate.diagnostics) {
    table.append(diagRow(String(diagnostic?.code ?? ''), String(diagnostic?.message ?? ''), diagnostic?.path));
  }
  for (const item of result.stale ?? []) {
    table.append(diagRow('stale', String(item?.reason ?? item?.message ?? ''), item?.owner ?? item?.path));
  }
  for (const error of result.manifest_errors ?? []) {
    table.append(diagRow('manifest', String(error?.message ?? ''), error?.path, false));
  }
  if (!table.childElementCount) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Проблем нет.';
    table.append(note);
  }
}

function diagRow(code, message, path, clickable = true) {
  const row = document.createElement('div');
  row.className = 'diagnostics-view__row';
  row.append(chip(code, code === 'stale' || code === 'manifest' ? 'chip chip--count' : 'chip'));
  const text = document.createElement('span');
  text.className = 'diagnostics-view__msg';
  text.textContent = message;
  row.append(text);
  if (path) {
    const pathEl = clickable ? document.createElement('button') : document.createElement('span');
    pathEl.className = clickable ? 'md-link diagnostics-view__path' : 'diagnostics-view__path';
    pathEl.textContent = String(path);
    pathEl.title = clickable ? 'Открыть вкладку сущности' : String(path);
    if (clickable) {
      pathEl.addEventListener('click', () => setSelection({
        kind: String(path).endsWith('.json') && !String(path).endsWith('.md') ? 'record' : 'doc',
        id: 'doc:' + String(path),
      }));
    }
    row.append(pathEl);
  }
  return row;
}
