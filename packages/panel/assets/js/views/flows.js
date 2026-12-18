/** Вид «Флоу» (W11, замена плейсхолдера): агентные флоу — записи
 *  entity_type=agent_flow (exec `records list`), секции-аккордеон с шагами
 *  через `flows step` (узел, скил шага, проверка). Мутации флоу — вне v1.5. */

import { execCommand, resultOf } from '../api.js';
import { Accordion } from '../engine/accordion.js';
import { setSelection } from '../selection.js';
import { renderDiagnostics, setHostChildCount } from './common.js';

export default async function flowsView(host) {
  const box = document.createElement('div');
  box.className = 'flows-view';
  host.append(box);
  const { envelope, diagnostics } = await execCommand('records list', {
    '--entity-type': 'agent_flow', '--limit': '100',
  });
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const items = resultOf(envelope)?.items ?? [];
  if (!Array.isArray(items) || items.length === 0) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Агентных флоу в этом проекте нет (records list --entity-type agent_flow).';
    box.append(note);
    return;
  }
  new Accordion(box, items.map((flow) => {
    const data = flow.data && typeof flow.data === 'object' ? flow.data : {};
    const title = flow.title ?? data.title ?? flow.record_id ?? flow.id;
    return {
      id: flow.record_id ?? flow.id,
      title,
      childCount: undefined,
      canHave: false,
      load: () => mountFlow(flow),
    };
  }), { multiple: false });
  setHostChildCount(host, items.length);
}

/** Содержимое флоу: мета + шаг (flows step). Клик по записи — выбор сущности
 *  (D8): Обзор покажет запись через records read. */
async function mountFlow(flow) {
  const box = document.createElement('div');
  box.className = 'flows-view__body';
  const open = document.createElement('button');
  open.type = 'button';
  open.className = 'btn';
  open.textContent = 'Открыть запись флоу в Обзоре';
  open.addEventListener('click', () => {
    const data = flow.data && typeof flow.data === 'object' ? flow.data : {};
    setSelection({ kind: 'record', id: flow.record_id ?? flow.id, title: flow.title ?? data.title ?? flow.record_id });
  });
  box.append(open);
  const stepBox = document.createElement('div');
  box.append(stepBox);
  const step = document.createElement('div');
  step.className = 'accordion__loading muted';
  step.textContent = 'Загрузка первого шага…';
  stepBox.append(step);
  const { envelope, diagnostics } = await execCommand('flows step', { '--id': flow.record_id ?? flow.id });
  step.remove();
  if (diagnostics.length > 0) {
    renderDiagnostics(stepBox, diagnostics, envelope);
    return box;
  }
  const result = resultOf(envelope) ?? {};
  const head = document.createElement('div');
  head.className = 'flows-view__step';
  const title = document.createElement('strong');
  title.textContent = String(result.node?.prompt ?? result.node?.title ?? result.node?.id ?? result.node ?? 'шаг');
  head.append(title);
  if (result.node?.id) {
    const nodeLine = document.createElement('div');
    nodeLine.className = 'muted';
    nodeLine.textContent = `шаг: ${result.node.id}${result.node.type ? ` (${result.node.type})` : ''}${result.node.mode ? ` · ${result.node.mode}` : ''}`;
    head.append(nodeLine);
  }
  const skillRaw = result.node?.skill ?? result.skill;
  const skill = typeof skillRaw === 'object' && skillRaw !== null ? skillRaw.name ?? skillRaw.id ?? JSON.stringify(skillRaw) : skillRaw;
  if (skill) {
    const skillLine = document.createElement('div');
    skillLine.className = 'muted';
    skillLine.textContent = `скил шага: ${skill}`;
    head.append(skillLine);
  }
  const check = result.node?.check ?? result.check;
  if (check) {
    const checkLine = document.createElement('div');
    checkLine.className = 'muted';
    checkLine.textContent = `проверка: ${typeof check === 'string' ? check : JSON.stringify(check)}`;
    head.append(checkLine);
  }
  stepBox.replaceChildren(head);
  return box;
}
