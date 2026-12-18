/** Вид «Скилы» (W11, замена плейсхолдера): дерево хранилища скилов из exec
 *  `skills tree` (live-скан, P1), секции-аккордеон, клик по скилу — инлайн
 *  содержимое через `skills read` (read-only). Клик по скилу не выбирает
 *  сущность — SKILL.md открывается прямо в секции. */

import { execCommand, resultOf } from '../api.js';
import { Accordion } from '../engine/accordion.js';
import { renderDiagnostics, setHostChildCount } from './common.js';

export default async function skillsView(host) {
  const box = document.createElement('div');
  box.className = 'skills-view';
  host.append(box);
  const { envelope, diagnostics } = await execCommand('skills tree', {});
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const result = resultOf(envelope) ?? {};
  const skills = result.skills ?? [];
  const meta = result.section_meta ?? {};
  const bySection = new Map();
  for (const skill of skills) {
    const list = bySection.get(skill.section) ?? [];
    list.push(skill);
    bySection.set(skill.section, list);
  }
  new Accordion(box, [...bySection.entries()].map(([section, list]) => ({
    id: section,
    title: meta[section]?.title ?? section.split('/').pop(),
    childCount: list.length,
    load: () => mountSkills(list),
  })), { multiple: false });
  setHostChildCount(host, bySection.size);
}

function mountSkills(list) {
  const wrap = document.createElement('div');
  wrap.className = 'skills-view__group';
  new Accordion(wrap, list.map((skill) => ({
    id: skill.path,
    title: skill.name,
    childCount: undefined,
    canHave: false,
    badge: skill.muted ? '!' : '',
    load: () => mountSkillBody(skill),
  })), { multiple: false });
  return wrap;
}

async function mountSkillBody(skill) {
  const box = document.createElement('div');
  box.className = 'skills-view__body';
  const desc = document.createElement('p');
  desc.className = 'muted';
  desc.textContent = String(skill.description ?? '');
  box.append(desc);
  const { envelope, diagnostics } = await execCommand('skills read', { '--path': skill.path });
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return box;
  }
  const pre = document.createElement('pre');
  pre.className = 'skills-view__content';
  pre.textContent = String(resultOf(envelope)?.content ?? '').slice(0, 6000);
  box.append(pre);
  return box;
}
