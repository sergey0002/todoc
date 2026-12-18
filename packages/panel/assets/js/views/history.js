/** Вид «История» (W6): лента log по пути (или глобальная), show ревизии,
 *  diff A/B, revert с bug-next-actions-drop-project-scope (range_conflict — крупное предупреждение и
 *  подтверждение). После apply — перечитывание вкладок сущности (D8). */

import { rpc, get } from '../api.js';
import { getSelection, setSelection } from '../selection.js';
import { renderDiagnostics, setHostChildCount } from './common.js';

export default async function historyView(host) {
  const box = document.createElement('div');
  box.className = 'history-view';
  host.append(box);
  await loadFeed(box, {});
}

async function loadFeed(box, state) {
  const selection = getSelection();
  const path = selection?.path ?? '';
  const head = document.createElement('header');
  head.className = 'history-view__head';
  const title = document.createElement('h3');
  title.textContent = 'История';
  head.append(title);
  const note = document.createElement('span');
  note.className = 'muted';
  note.textContent = path ? `по пути ${path}` : 'без пути — глобальная лента (выберите сущность слева, чтобы фильтровать)';
  head.append(note);
  box.replaceChildren(head);

  const params = { limit: '50' };
  if (path) params.path = path;
  const { envelope, diagnostics } = await get('log', params, { group: 'selection' });
  const status = document.createElement('div');
  box.append(status);
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    return;
  }
  const items = envelope?.data?.result?.items ?? [];
  setHostChildCount(host, Array.isArray(items) ? items.length : 0);
  if (!Array.isArray(items) || items.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'muted';
    empty.textContent = 'Событий нет.';
    status.append(empty);
    return;
  }
  const list = document.createElement('div');
  list.className = 'history-feed';
  const revs = items.map((item) => String(item?.rev ?? ''));
  for (const item of items) {
    list.append(feedRow(item, path));
  }
  status.append(list);

  // A/B селекторы диффа (шаг 1 T6).
  const diffBar = document.createElement('div');
  diffBar.className = 'history-diffbar';
  const selectA = revisionSelect(revs, revs[1] ?? revs[0]);
  const selectB = revisionSelect(revs, '');
  const diffBtn = document.createElement('button');
  diffBtn.type = 'button';
  diffBtn.className = 'btn';
  diffBtn.textContent = 'Diff A→B (пустое B — с текущим)';
  const diffOut = document.createElement('div');
  diffBtn.addEventListener('click', async () => {
    const params = { path: path || firstPath(items), rev_a: selectA.value };
    if (selectB.value) params.rev_b = selectB.value;
    const { envelope: diffEnvelope, diagnostics: diffDiag } = await get('diff', params);
    diffOut.replaceChildren();
    if (diffDiag.length > 0) {
      renderDiagnostics(diffOut, diffDiag, diffEnvelope);
      return;
    }
    diffOut.append(diffRender(String(diffEnvelope?.data?.result?.diff ?? '')));
  });
  diffBar.append('A: ', selectA, 'B: ', selectB, diffBtn);
  status.append(diffBar, diffOut);
}

function firstPath(items) {
  for (const item of items) {
    for (const entry of item?.paths ?? []) {
      if (typeof entry?.path === 'string' && entry.path !== '') return entry.path;
    }
  }
  return '';
}

function revisionSelect(revs, selected) {
  const select = document.createElement('select');
  const empty = document.createElement('option');
  empty.value = '';
  empty.textContent = '(нет)';
  select.append(empty);
  for (const rev of revs) {
    if (!rev) continue;
    const option = document.createElement('option');
    option.value = rev;
    option.textContent = rev.slice(0, 10);
    if (rev === selected) option.selected = true;
    select.append(option);
  }
  return select;
}

/** Строка ленты: rev/kind/actor/at/basis; клик — show ревизии + revert. */
function feedRow(item, path) {
  const rev = String(item?.rev ?? '');
  const row = document.createElement('div');
  row.className = 'history-feed__row';
  const head = document.createElement('button');
  head.type = 'button';
  head.className = 'history-feed__head';
  const revEl = document.createElement('code');
  revEl.textContent = rev.slice(0, 10);
  const kindEl = document.createElement('span');
  kindEl.className = 'history-feed__kind';
  kindEl.textContent = String(item?.kind ?? '');
  const metaEl = document.createElement('span');
  metaEl.className = 'history-feed__meta';
  metaEl.textContent = `${item?.actor ?? ''} · ${item?.at ?? ''} · ${item?.basis ?? ''}`;
  head.append(revEl, kindEl, metaEl);
  const detail = document.createElement('div');
  detail.className = 'history-feed__detail';
  detail.hidden = true;
  head.addEventListener('click', async () => {
    detail.hidden = !detail.hidden;
    if (detail.hidden || detail.dataset.loaded === '1') return;
    detail.dataset.loaded = '1';
    await renderDetail(detail, item, path || firstPath([item]));
  });
  row.append(head, detail);
  return row;
}

/** Детали события: контент ревизии + diff с текущим + revert (шаг 2 T6). */
async function renderDetail(detail, item, path) {
  const rev = String(item?.rev ?? '');
  const { envelope, diagnostics } = await get('show', { path, rev });
  if (diagnostics.length > 0) {
    renderDiagnostics(detail, diagnostics, envelope);
    return;
  }
  const result = envelope?.data?.result ?? {};
  const pre = document.createElement('pre');
  pre.className = 'json-view';
  pre.textContent = String(result.content ?? '');
  detail.append(pre);

  const diffBtn = document.createElement('button');
  diffBtn.type = 'button';
  diffBtn.className = 'btn';
  diffBtn.textContent = 'Diff с текущим';
  const diffOut = document.createElement('div');
  diffBtn.addEventListener('click', async () => {
    const { envelope: diffEnvelope, diagnostics: diffDiag } = await get('diff', { path, rev_a: rev });
    diffOut.replaceChildren();
    if (diffDiag.length > 0) {
      renderDiagnostics(diffOut, diffDiag, diffEnvelope);
      return;
    }
    diffOut.append(diffRender(String(diffEnvelope?.data?.result?.diff ?? '')));
  });
  detail.append(diffBtn, diffOut);

  const revertBar = document.createElement('div');
  revertBar.className = 'history-revertbar';
  const revertBtn = document.createElement('button');
  revertBtn.type = 'button';
  revertBtn.className = 'btn';
  revertBtn.textContent = 'Откатить к этой ревизии (preview)';
  const revertOut = document.createElement('div');
  let token = null;
  revertBtn.addEventListener('click', async () => {
    const selection = getSelection();
    const params = { '_': [rev], '--path': path };
    if (selection?.hash) params['--if-hash'] = selection.hash;
    const { envelope: previewEnvelope, diagnostics: previewDiag } = await rpc('center.history', 'revert', params);
    revertOut.replaceChildren();
    if (previewDiag.length > 0) {
      renderDiagnostics(revertOut, previewDiag, previewEnvelope);
      return;
    }
    token = previewEnvelope?.panel?.token ?? null;
    const preview = previewEnvelope?.data?.result ?? {};
    // bug-next-actions-drop-project-scope: range_conflict — крупное предупреждение и подтверждение.
    const conflict = String(preview.warning ?? previewEnvelope?.diagnostics?.[0]?.code ?? '')
      .includes('range_conflict');
    if (conflict) {
      const warning = document.createElement('div');
      warning.className = 'revert-conflict';
      warning.textContent = '⚠ range_conflict: откат затрагивает диапазон строк с изменениями после ревизии — проверьте diff и подтвердите явно.';
      revertOut.append(warning);
    }
    const applyBtn = document.createElement('button');
    applyBtn.type = 'button';
    applyBtn.className = conflict ? 'btn btn--danger' : 'btn btn--primary';
    applyBtn.textContent = 'Apply (plan apply)';
    applyBtn.disabled = !token;
    applyBtn.addEventListener('click', async () => {
      const { envelope: appliedEnvelope, diagnostics: appliedDiag } = await rpc('center.history', 'revert', {}, token);
      if (appliedDiag.length > 0) {
        renderDiagnostics(revertOut, appliedDiag, appliedEnvelope);
        return;
      }
      const applied = appliedEnvelope?.data?.result ?? {};
      const ok = document.createElement('p');
      ok.className = 'muted';
      ok.textContent = applied.applied ? `Откат применён (${applied.expected_hash?.slice(0, 12) ?? ''} → ${applied.new_hash?.slice(0, 12) ?? ''}).` : 'Откат применён.';
      revertOut.append(ok);
      // Перезагрузка вкладок сущности: тот же id — перечитывание (шаг 2 T6).
      const current = getSelection();
      if (current) setSelection({ ...current });
    });
    revertOut.append(applyBtn);
  });
  revertBar.append(revertBtn);
  const revertHint = document.createElement('div');
  revertHint.className = 'muted';
  revertHint.textContent = 'Для файлов вне git-бэкенда откат может быть недоступен; revert переписывает provenance (bug-move-rewrites-source-provenance) и не синхронизирует копии скилов (bug-demo-skill-copy-drift).';
  detail.append(revertBar, revertHint, revertOut);
}

/** Раскраска unified diff. */
function diffRender(diff) {
  const pre = document.createElement('pre');
  pre.className = 'diff-view';
  for (const line of diff.split('\n')) {
    const row = document.createElement('div');
    row.className = line.startsWith('+') && !line.startsWith('+++') ? 'diff-add'
      : line.startsWith('-') && !line.startsWith('---') ? 'diff-del'
        : line.startsWith('@@') ? 'diff-hunk' : '';
    row.textContent = line || ' ';
    pre.append(row);
  }
  return pre;
}
