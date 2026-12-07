/** Точка сборки панели: manifest → топбар → аккордеон слотов → view активной вкладки. */

import { on } from '../bus.js';
import { TabRegistry } from '../engine/tabs.js';
import { Accordion } from '../engine/accordion.js';
import { Topbar } from './topbar.js';
import { renderView } from '../views/fallback.js';

const SLOT_LAYOUT = [
  ['top', 'topbar-slot'],
  ['left', 'sidebar-slot'],
  ['center', 'center-slot'],
  ['right', 'inspector-slot'],
  ['bottom', 'bottom-slot'],
];

async function boot() {
  const registry = new TabRegistry();
  const slots = new Map();
  for (const [slot, className] of SLOT_LAYOUT) {
    const host = document.querySelector(`[data-slot="${slot}"]`);
    if (!host) continue;
    host.classList.add(className);
    slots.set(slot, host);
  }

  const topbarHost = slots.get('top');
  const topbar = topbarHost ? new Topbar(topbarHost) : null;
  await topbar?.refresh();

  const { tabs, errors } = await registry.load();
  if (errors.length > 0) {
    console.warn('[boot] manifest.errors', errors);
  }

  renderTabsInto(registry, slots, tabs);

  const center = slots.get('center');
  const renderActive = async () => {
    const tab = registry.get(registry.activeId);
    if (!center || !tab) return;
    center.replaceChildren();
    try {
      await renderView(center, tab, registry);
    } catch (cause) {
      const error = document.createElement('div');
      error.className = 'view-error';
      error.textContent = `Вкладка ${tab.id}: ${cause?.message ?? cause}`;
      center.append(error);
    }
  };
  on('tab.activated', renderActive);
  on('project.changed', async () => {
    const { tabs: freshTabs, errors: freshErrors } = await registry.load();
    renderTabsInto(registry, slots, freshTabs, freshErrors);
    await renderActive();
  });
  await renderActive();
}

function renderTabsInto(registry, slots, tabs, errors = []) {
  for (const slot of ['left', 'right', 'bottom']) {
    const host = slots.get(slot);
    if (!host) continue;
    const inSlot = tabs.filter((tab) => tab.slot === slot && !tab.parentId);
    if (inSlot.length === 0) {
      host.replaceChildren(errors.length > 0 ? errorBox(errors) : document.createTextNode(''));
      continue;
    }
    const sections = inSlot.map((tab) => ({
      id: tab.id,
      title: tab.title,
      badge: tab.children?.length ? String(tab.children.length) : '',
      content: childrenHost(tab),
    }));
    const openIds = registry.openSections instanceof Set ? [...registry.openSections] : [inSlot[0]?.id].filter(Boolean);
    registry.openSections = new Set(openIds);
    new Accordion(host, sections, {
      multiple: true,
      open: openIds,
      onToggle: (id, open) => {
        if (open) registry.openSections.add(id);
        else registry.openSections.delete(id);
        if (registry.tabs.has(id)) registry.select(id);
      },
    });
    // Вложенные вкладки секций: клик по ребёнку активирует его.
    for (const tab of inSlot) {
      const childHost = host.querySelector(`[data-section="${tab.id}"] .accordion__body`);
      if (!childHost) continue;
      const children = tab.children ?? [];
      if (children.length === 0) continue;
      const list = document.createElement('div');
      list.className = 'tab-children';
      for (const child of children) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'tab-children__item';
        button.textContent = child.title;
        button.addEventListener('click', () => registry.select(child.id));
        list.append(button);
      }
      childHost.append(list);
    }
  }
}

function childrenHost(_tab) {
  return document.createDocumentFragment();
}

function errorBox(errors) {
  const box = document.createElement('div');
  box.className = 'manifest-errors';
  for (const error of errors) {
    const item = document.createElement('div');
    item.textContent = `${error.code ?? 'panel.error'}: ${error.message ?? ''}`;
    box.append(item);
  }
  return box;
}

boot().catch((cause) => {
  document.body.insertAdjacentHTML('beforeend', `<div class="view-error">Панель не запустилась: ${cause?.message ?? cause}</div>`);
});
