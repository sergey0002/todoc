/** Точка сборки панели: manifest → топбар → аккордеоны слотов → таб-бар центра
 *  → view активной вкладки. Выбор сущности (D8 selection.changed) перерисовывает
 *  центр; окно проектов (D13) перезагружает manifest. */

import { on } from '../bus.js';
import { TabRegistry } from '../engine/tabs.js';
import { Accordion } from '../engine/accordion.js';
import { createTreeNode } from '../engine/tree.js';
import { Topbar } from './topbar.js';
import { renderView } from '../views/fallback.js';
// Побочный эффект: подписка на terminal.append/action.suggested и буфер вывода
// пульта живут на уровне модуля — грузим заранее, до открытия вкладки «Терминал».
import '../views/terminal.js';
import { mountResizers } from './split.js';
import { cancelGroup } from '../engine/ajax.js';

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

  const tabsBySlot = renderSlots(registry, slots, tabs, errors);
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
    // Выбор сущности открывает «Обзор» в центре и обновляет инспектор (D8).
    // Старые запросы прошлого выбора отменяем, чтобы быстрые клики не копили
    // очередь тяжёлых CLI-вызовов.
    cancelGroup('selection');
    if (event?.selection && centerTabs.length > 0) activeViewId = centerTabs[0].id;
    registry.slotRenderers?.right?.();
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
    await topbar?.refresh();
    const { tabs: freshTabs, errors: freshErrors } = await registry.load();
    renderSlots(registry, slots, freshTabs, freshErrors);
    await renderCenter();
  });
  await renderCenter();
  // W11: перетаскиваемые границы панелей (left/center/right, bottom) с сохранением
  mountResizers(document.querySelector('main.ide'));
}

/** Слоты: left/bottom — аккордеоны, right — таб-контейнер (T7); плоский список. */
function renderSlots(registry, slots, tabs, errors = []) {
  renderAccordionSlot(registry, slots, 'left', tabs, errors);
  renderTabSlot(registry, slots, 'right', tabs, errors);
  renderTabSlot(registry, slots, 'bottom', tabs, errors);
  return Object.fromEntries(['left', 'right', 'bottom', 'center', 'top'].map((slot) => [slot,
    tabs.filter((tab) => tab.slot === slot)]));
}

/** Правый слот — таб-контейнер: мини-таббар сверху + body активного таба (T7). */
function renderTabSlot(registry, slots, slot, tabs, errors = []) {
  const host = slots.get(slot);
  if (!host) return;
  const inSlot = tabs.filter((tab) => tab.slot === slot && !tab.parentId);
  host.replaceChildren();
  if (inSlot.length === 0) {
    if (errors.length > 0) host.append(errorBox(errors));
    return;
  }
  const bar = document.createElement('div');
  bar.className = 'slot-tabs';
  bar.setAttribute('role', 'tablist');
  let activeId = registry.activeSlotTabs?.[slot] ?? inSlot[0].id;
  if (!inSlot.some((tab) => tab.id === activeId)) activeId = inSlot[0].id;
  registry.activeSlotTabs = { ...(registry.activeSlotTabs ?? {}), [slot]: activeId };
  const body = document.createElement('div');
  body.className = 'slot-tabs__body';
  registry.slotRenderers = { ...(registry.slotRenderers ?? {}), [slot]: () => renderBody() };
  const renderBody = async () => {
    body.replaceChildren();
    const tab = registry.get(activeId);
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
  for (const tab of inSlot) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'slot-tabs__tab';
    button.setAttribute('role', 'tab');
    button.textContent = tab.title ?? tab.id;
    button.classList.toggle('slot-tabs__tab--active', tab.id === activeId);
    button.addEventListener('click', () => {
      if (registry.activeSlotTabs?.[slot] === tab.id) return;
      registry.activeSlotTabs = { ...(registry.activeSlotTabs ?? {}), [slot]: tab.id };
      host.replaceChildren();
      renderTabSlot(registry, slots, slot, tabs, errors);
    });
    bar.append(button);
  }
  host.append(bar, body);
  renderBody();
}

/** Левый слот: вкладки-контейнеры (kind=accordion) рисуются общим вертикальным
 *  аккордеоном views/accordion.js (D9, T3.5) — инлайн-спойлеры, один открытым;
 *  прочие вкладки — прежний плоский список детей. */
function renderAccordionSlot(registry, slots, slot, tabs, errors = []) {
  const host = slots.get(slot);
  if (!host) return;
  const inSlot = tabs.filter((tab) => tab.slot === slot && !tab.parentId);
  if (inSlot.length === 0) {
    host.replaceChildren(errors.length > 0 ? errorBox(errors) : document.createTextNode(''));
    return;
  }
  host.replaceChildren();
  for (const tab of inSlot) {
    if (tab.kind === 'accordion') {
      const title = document.createElement('div');
      title.className = 'slot-title';
      title.textContent = tab.title ?? tab.id;
      host.append(title);
      renderView(host, tab, registry).catch((cause) => {
        const error = document.createElement('div');
        error.className = 'view-error';
        error.textContent = `Вкладка ${tab.id}: ${cause?.message ?? cause}`;
        host.append(error);
      });
      continue;
    }
    const sections = inSlot.map((item) => ({
      id: item.id,
      title: item.title,
      childCount: item.children?.length ?? 0,
      canHaveChildren: (item.children?.length ?? 0) > 0,
      content: document.createDocumentFragment(),
    }));
    new Accordion(host, sections, { multiple: false });
    for (const item of inSlot) {
      const childHost = host.querySelector(`[data-section="${item.id}"] .accordion__body`);
      if (!childHost) continue;
      const children = item.children ?? [];
      if (children.length === 0) continue;
      const list = document.createElement('div');
      list.className = 'tab-children';
      for (const child of children) {
        list.append(createTreeNode({
          id: child.id,
          title: child.title,
          canHaveChildren: false,
          expandable: false,
          nodeClassName: 'tab-children__item-node',
          onSelect: () => registry.select(child.id),
        }));
      }
      childHost.append(list);
    }
  }
}

function errorBox(errors) {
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
