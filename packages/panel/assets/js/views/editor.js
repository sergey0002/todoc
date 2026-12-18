/** Вид «Редактор» (D14): textarea → дифф → patch-ops → preview (--save-plan вне
 *  датасета, panel.token) → diff-конверт → Apply (plan apply, CAS бесплатно).
 *  Записи — патч-режим полей ({metadata:[...]}, records edit). Read-only причины
 *  показываются честно (generated/work_queue/core/readonly). Теги — отдельной формой. */

import { rpc, resultOf } from '../api.js';
import { getSelection } from '../selection.js';
import { diffToPatchOps } from '../difftool.js';
import { chip, renderDiagnostics, readOnlyReasons, readOnlyNotice } from './common.js';

export default async function editorView(host) {
  const box = document.createElement('div');
  box.className = 'editor-view';
  host.append(box);
  const selection = getSelection();
  if (!selection) {
    const hintEl = document.createElement('p');
    hintEl.className = 'muted';
    hintEl.textContent = 'Выберите сущность слева — редактор загрузит полный текст (D14: preview→apply, CAS по hash).';
    box.append(hintEl);
    return;
  }
  await renderEditor(box, selection);
}

async function renderEditor(box, selection) {
  const isDoc = selection.kind !== 'record';
  // docs read без --budget отдаёт только первые 4000 символов (truncated) —
  // редактору нужен полный текст, иначе хвост документа не виден и не правится.
  const loadParams = { '--id': selection.id };
  if (isDoc) {
    loadParams['--budget'] = '1000000';
    loadParams['--fields'] = 'id,title,doc_type,hash,path,format,updated,tags,headings,related,text,truncated';
  }
  const loadOp = isDoc ? 'load' : 'loadRecord';
  const { envelope, diagnostics } = await rpc('center.editor', loadOp, loadParams, null, null, { group: 'selection' });
  if (getSelection()?.id !== selection.id) return;
  const status = document.createElement('div');
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    box.replaceChildren(status);
    return;
  }
  const entity = entityOf(envelope);
  box.replaceChildren(status);

  const reasons = await readOnlyReasons(entity);
  if (reasons.length > 0) {
    box.append(readOnlyNotice(reasons));
    const pre = document.createElement('pre');
    pre.className = 'json-view';
    pre.textContent = isDoc ? String(entity.text ?? '') : JSON.stringify(entity, null, 2);
    box.append(pre);
    return;
  }

  if (isDoc) await renderDocEditor(box, selection, entity);
  else await renderRecordEditor(box, selection, entity);
}

function entityOf(envelope) {
  const result = resultOf(envelope) ?? {};
  return result?.data?.result ?? result ?? {};
}

/** Патч-режим записи: поля → {metadata:[{op:'set'|'remove',field,value}]}. */
async function renderRecordEditor(box, selection, entity) {
  const attributes = entity.data && typeof entity.data === 'object'
    ? entity.data
    : (entity.attributes ?? entity.meta ?? {});
  const form = document.createElement('div');
  form.className = 'record-editor';
  const fields = Object.keys(attributes).filter((name) => name !== 'updated');
  const inputs = new Map();
  for (const field of fields) {
    const value = attributes[field];
    const row = document.createElement('label');
    row.className = 'record-editor__field';
    const label = document.createElement('span');
    label.textContent = field;
    const input = document.createElement(value === null || typeof value !== 'object' ? 'input' : 'textarea');
    input.value = typeof value === 'object' ? JSON.stringify(value) : String(value ?? '');
    input.dataset.field = field;
    input.dataset.original = JSON.stringify(value);
    inputs.set(field, input);
    row.append(label, input);
    form.append(row);
  }
  const addRow = document.createElement('div');
  addRow.className = 'record-editor__add';
  const addField = document.createElement('input');
  addField.placeholder = 'новое поле';
  const addValue = document.createElement('input');
  addValue.placeholder = 'значение';
  const addBtn = document.createElement('button');
  addBtn.type = 'button';
  addBtn.className = 'btn';
  addBtn.textContent = '+ поле';
  addRow.append(addField, addValue, addBtn);
  form.append(addRow);
  box.append(form);

  const status = document.createElement('div');
  const actions = document.createElement('div');
  actions.className = 'editor-actions';
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'btn btn--primary';
  save.textContent = 'Preview';
  const applyBtn = document.createElement('button');
  applyBtn.type = 'button';
  applyBtn.className = 'btn btn--primary';
  applyBtn.textContent = 'Apply';
  applyBtn.disabled = true;
  actions.append(save, applyBtn);
  box.append(actions, status);

  const collectOps = () => {
    /** @type {Array<object>} */
    const ops = [];
    for (const [field, input] of inputs) {
      const next = input.value === '' && !input.dataset.original ? null : safeParse(input.value);
      const original = safeParse(input.dataset.original);
      if (JSON.stringify(next) !== JSON.stringify(original)) {
        if (input.value === '') ops.push({ op: 'remove', field });
        else ops.push({ op: 'set', field, value: next });
      }
    }
    if (addField.value.trim() !== '' && !inputs.has(addField.value.trim())) {
      ops.push({ op: 'set', field: addField.value.trim(), value: safeParse(addValue.value) });
    }
    return ops;
  };
  addBtn.addEventListener('click', () => {
    const field = addField.value.trim();
    if (field === '' || inputs.has(field)) return;
    const input = document.createElement('input');
    input.value = addValue.value;
    input.dataset.field = field;
    input.dataset.original = JSON.stringify(undefined);
    inputs.set(field, input);
    const row = document.createElement('label');
    row.className = 'record-editor__field';
    const label = document.createElement('span');
    label.textContent = field;
    row.append(label, input);
    form.insertBefore(row, addRow);
    addField.value = '';
    addValue.value = '';
  });

  let token = null;
  save.addEventListener('click', async () => {
    const ops = collectOps();
    if (ops.length === 0) {
      renderDiagnostics(status, [{ code: 'panel.no_changes', severity: 'notice', message: 'Изменений нет' }]);
      return;
    }
    const callParams = { '--id': selection.id };
    if (entity.hash) callParams['--if-hash'] = entity.hash;
    const { envelope: previewEnvelope, diagnostics: previewDiag } = await rpc(
      'center.editor', 'saveRecord', callParams, null, { metadata: ops },
    );
    token = mutationResult(box, status, save, applyBtn, previewEnvelope, previewDiag);
  });
  applyBtn.addEventListener('click', async () => {
    if (!token) return;
    const { envelope: appliedEnvelope, diagnostics: appliedDiag } = await rpc('center.editor', 'saveRecord', {}, token);
    token = null;
    applyBtn.disabled = true;
    applyResult(box, status, appliedEnvelope, appliedDiag, selection);
  });
}

/** Документ: textarea → LCS-дифф → {ops:[...]} через docs edit --patch-file. */
async function renderDocEditor(box, selection, entity) {
  const textarea = document.createElement('textarea');
  textarea.className = 'editor-textarea';
  textarea.spellcheck = false;
  textarea.value = typeof entity.text === 'string' ? entity.text : '';
  const original = textarea.value;
  const headings = Array.isArray(entity.headings) ? entity.headings : [];
  box.append(textarea);

  const tagsBar = document.createElement('div');
  tagsBar.className = 'tags-bar';
  const tagsInput = document.createElement('input');
  tagsInput.placeholder = 'Теги через | (пусто — не менять)';
  tagsInput.value = Array.isArray(entity.tags) ? entity.tags.join('|') : '';
  tagsInput.setAttribute('aria-label', 'Теги документа');
  tagsBar.append(tagsInput);
  box.append(tagsBar);

  const status = document.createElement('div');
  const actions = document.createElement('div');
  actions.className = 'editor-actions';
  const save = document.createElement('button');
  save.type = 'button';
  save.className = 'btn btn--primary';
  save.textContent = 'Preview';
  const applyBtn = document.createElement('button');
  applyBtn.type = 'button';
  applyBtn.className = 'btn btn--primary';
  applyBtn.textContent = 'Apply';
  applyBtn.disabled = true;
  actions.append(save, applyBtn);
  box.append(actions, status);

  let token = null;
  save.addEventListener('click', async () => {
    const ops = diffToPatchOps(original, textarea.value, headings);
    const tagsChanged = tagsInput.value.trim() !== '' && tagsInput.value.trim() !== (entity.tags ?? []).join('|');
    if (ops.length === 0 && !tagsChanged) {
      renderDiagnostics(status, [{ code: 'panel.no_changes', severity: 'notice', message: 'Изменений нет' }]);
      return;
    }
    const callParams = { '--id': selection.id };
    if (entity.hash) callParams['--if-hash'] = entity.hash;
    const { envelope: previewEnvelope, diagnostics: previewDiag } = await rpc(
      'center.editor', 'save', callParams, null, ops.length > 0 ? { ops } : null,
    );
    if (tagsChanged) {
      const { envelope: tagsEnvelope, diagnostics: tagsDiag } = await rpc('center.editor', 'tags', {
        '--id': selection.id, '--tags': tagsInput.value.trim(), '--mode': 'replace',
      });
      if (tagsDiag.length > 0) renderDiagnostics(status, tagsDiag, tagsEnvelope);
      if (tagsEnvelope?.panel?.token) token = tagsEnvelope.panel.token;
    }
    token = mutationResult(box, status, save, applyBtn, previewEnvelope, previewDiag, token);
  });
  applyBtn.addEventListener('click', async () => {
    if (!token) return;
    const { envelope: appliedEnvelope, diagnostics: appliedDiag } = await rpc('center.editor', 'save', {}, token);
    token = null;
    applyBtn.disabled = true;
    applyResult(box, status, appliedEnvelope, appliedDiag, selection);
  });
}

/** Рендер preview-конверта: diff + plan_hash + подсказка; возвращает token или null. */
function mutationResult(box, status, saveBtn, applyBtn, envelope, diagnostics, existingToken = null) {
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    return existingToken;
  }
  saveBtn.disabled = true;
  applyBtn.disabled = false;
  const result = envelope?.data?.result ?? {};
  const panelToken = envelope?.panel?.token ?? null;
  const head = document.createElement('div');
  head.className = 'preview-head';
  const okChip = chip('preview', 'chip chip--ok');
  head.append(okChip);
  if (result.plan_hash ?? envelope?.panel?.plan_hash) {
    head.append(chip(String(result.plan_hash ?? envelope?.panel?.plan_hash).slice(0, 12), 'chip chip--hash'));
  }
  status.replaceChildren(head);
  const diff = typeof result.diff === 'string' ? result.diff : '';
  if (diff !== '') {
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
    status.append(pre);
  }
  const mismatch = diagnosticsCode(diagnostics) === 'write.hash_mismatch'
    || JSON.stringify(result).includes('dataset_mismatch');
  if (mismatch) {
    renderDiagnostics(status, [{
      code: 'panel.stale_preview', severity: 'warning',
      message: 'Данные изменились с момента чтения — пересоздайте preview (кнопка Preview снова активна после обновления)',
    }]);
    saveBtn.disabled = false;
    applyBtn.disabled = true;
  }
  return panelToken ?? existingToken;
}

function applyResult(box, status, envelope, diagnostics, selection) {
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    return;
  }
  const result = envelope?.data?.result ?? {};
  const okChip = chip(result.applied ? 'applied' : 'результат', 'chip chip--ok');
  status.prepend(okChip);
  if (result.applied === true) {
    // После записи редактор перечитывает контент на месте (тот же id, шаг 1 T4),
    // не переключая центр на «Обзор».
    renderEditor(box, selection);
  }
}

function diagnosticsCode(diagnostics) {
  return diagnostics?.[0]?.code ?? '';
}

function safeParse(raw) {
  if (raw === undefined) return undefined;
  try {
    return JSON.parse(raw);
  } catch {
    return raw;
  }
}
