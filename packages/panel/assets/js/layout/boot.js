/** Точка сборки панели: manifest → топбар → аккордеоны слотов → таб-бар центра
 *  → view активной вкладки. Выбор сущности (D8 selection.changed) перерисовывает
 *  центр; окно проектов (D13) перезагружает manifest. */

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

  const tabsBySlot = renderSidebars(registry, slots, tabs, errors);
  const centerHost = slots.get('center');
  const centerTabs = (tabsBySlot.center ?? []).filter((tab) => !tab.parentId);
  // Активный view: центральная вкладка или список, выбранный в левом/правом слоте.
  let activeViewId = centerTabs[0]?.id ?? null;

  const renderCenter = async () => {
    if (!centerHost) return;
    centerHost.replaceChildren();
    const bar = document.createElement('div');
    bar.className = 'center-tabs';
    bar.setAttribute('role', 'tablist');
    for (const tab of centerTabs) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'center-tabs__tab';
      button.setAttribute('role', 'tab');
      button.textContent = tab.title ?? tab.id;
      button.classList.toggle('center-tabs__tab--active', tab.id === activeViewId);
      button.addEventListener('click', () => {
        if (activeViewId === tab.id) return;
        activeViewId = tab.id;
        renderCenter();
      });
      bar.append(button);
    }
    centerHost.append(bar);
    const body = document.createElement('div');
    body.className = 'center-body';
    centerHost.append(body);
    const tab = registry.get(activeViewId);
    if (!tab) return;
    try {
      await renderView(body, tab, registry);
    } catch (cause) {
      const error = document.createElement('div');
      error.className = 'view-error';
      error.textContent = `Вкладка ${tab.id}: ${cause?.message ?? cause}`;
      body.append(error);
    }
  };

  // D8: выбор сущности — центральные вкладки Обзор/Редактор следуют за выбором;
  // повторный выбор той же сущности — обновление контента (renderCenter заново).
  on('selection.changed', (event) => {
    // Выбор сущности открывает «Обзор» в центре (D8: обзор/редактор следуют за выбором).
    if (event?.selection && centerTabs.length > 0) activeViewId = centerTabs[0].id;
    renderCenter();
  });
  // Клик по вкладке слота (ребёнок-список) открывает её view в центре.
  on('tab.activated', (event) => {
    if (typeof event?.id === 'string' && event.id !== activeViewId) {
      activeViewId = event.id;
      renderCenter();
    }
  });
  on('project.changed', async () => {
    const { tabs: freshTabs, errors: freshErrors } = await registry.load();
    renderSidebars(registry, slots, freshTabs, freshErrors);
    await renderCenter();
  });
  await renderCenter();
}

/** Левый/правый/нижний слоты — аккордеоны секций; возвращает плоский список вкладок. */
function renderSidebars(registry, slots, tabs, errors = []) {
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
      content: document.createDocumentFragment(),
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
  return Object.fromEntries(['left', 'right', 'bottom', 'center', 'top'].map((slot) => [slot,
    tabs.filter((tab) => tab.slot === slot)]));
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
