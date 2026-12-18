/** Единый шаблон узла дерева левой панели (D9): одна карточка-ветка для всех
 *  видов — секции аккордеона, типы, сущности списков, очереди, теги, скилы,
 *  флоу и команды.
 *
 *  Контракт (клиентский API компонента):
 *  createTreeNode({
 *    id, title, meta?, description?, chips?, badge?,
 *    childCount?, canHaveChildren?, expandable?, open?,
 *    load?(body, node) | content | children?,   // тело ветки (лениво один раз)
 *    onSelect?(node), onActivate?(node),         // лист без тела детей
 *    onToggle?(id, open, node), onMouseEnter?, onFocus?
 *  }) → root element (.tree-node), контроллер — root.treeNode.
 *
 *  Два визуальных шаблона внутри одного компонента:
 *  - родитель (canHaveChildren=true): стрелка ▸/▾, справа число дочерних
 *    элементов (или «…» пока грузится), клик раскрывает тело;
 *  - лист (canHaveChildren=false): справа «—», стрелки нет; если задан
 *    expandable/load — тело-детали раскрывается стрелкой, но счётчик остаётся
 *    «—» (детей-узлов нет: команда, скил, флоу, relation_type).
 *  Лист без expandable кликом выбирает сущность (onSelect) / действие (onActivate).
 */

import { childCountBadge, updateChildCount } from '../childCount.js';

export function createTreeNode(spec = {}) {
  const id = String(spec.id ?? '');
  const childSpecs = Array.isArray(spec.children) ? spec.children : null;
  const hasChildSpecs = Boolean(childSpecs?.length);
  const expandable = spec.expandable
    ?? Boolean(spec.load || spec.content || hasChildSpecs || spec.onToggle);
  const canHaveChildren = spec.canHaveChildren
    ?? spec.canHave
    ?? expandable;

  const root = document.createElement('div');
  root.className = [
    'tree-node',
    expandable ? 'tree-node--expandable' : 'tree-node--leaf',
    canHaveChildren ? 'tree-node--branch' : 'tree-node--detail',
    spec.nodeClassName ?? '',
  ].filter(Boolean).join(' ');
  if (id !== '') {
    root.dataset.section = id;
    root.dataset.treeId = id;
  }
  for (const [name, value] of Object.entries(spec.dataset ?? {})) {
    if (value !== undefined && value !== null) root.dataset[name] = String(value);
  }

  const head = document.createElement('button');
  head.type = 'button';
  head.className = ['tree-node__head', spec.headClassName ?? ''].filter(Boolean).join(' ');
  if (spec.titleAttr) head.title = String(spec.titleAttr);
  if (expandable) head.setAttribute('aria-expanded', 'false');

  const caret = document.createElement('span');
  caret.className = ['tree-node__caret', spec.caretClassName ?? '', expandable ? '' : 'tree-node__caret--spacer']
    .filter(Boolean).join(' ');
  caret.textContent = expandable ? '▸' : '';
  caret.setAttribute('aria-hidden', 'true');
  head.append(caret);

  const main = document.createElement('span');
  main.className = 'tree-node__main';
  if (spec.titleNode instanceof Node) {
    main.append(spec.titleNode);
  } else {
    const titleEl = document.createElement('span');
    titleEl.className = ['tree-node__title', spec.titleClassName ?? ''].filter(Boolean).join(' ');
    titleEl.textContent = String(spec.title ?? id);
    main.append(titleEl);
  }
  const metaText = Array.isArray(spec.meta)
    ? spec.meta.filter(Boolean).join(' · ')
    : (spec.meta ? String(spec.meta) : '');
  if (metaText !== '') {
    const metaEl = document.createElement('span');
    metaEl.className = 'tree-node__meta';
    metaEl.textContent = metaText;
    main.append(metaEl);
  }
  if (spec.description) {
    const descEl = document.createElement('span');
    descEl.className = 'tree-node__desc';
    descEl.textContent = String(spec.description);
    main.append(descEl);
  }
  head.append(main);

  const chips = normalizeChips(spec.chips);
  if (chips.length > 0) {
    const chipsEl = document.createElement('span');
    chipsEl.className = 'tree-node__chips';
    chipsEl.append(...chips);
    main.append(chipsEl);
  }

  const countEl = childCountBadge({
    count: spec.childCount ?? null,
    canHave: canHaveChildren,
    loading: canHaveChildren && spec.childCount === undefined,
  });
  head.append(countEl);
  root.dataset.childCount = countEl.dataset.childCount ?? '';

  let badgeEl = null;
  if (spec.badge !== undefined && spec.badge !== null && spec.badge !== '') {
    badgeEl = makeBadge(spec.badge, spec.badgeClassName);
    head.append(badgeEl);
  }

  const body = document.createElement('div');
  body.className = ['tree-node__body', spec.bodyClassName ?? ''].filter(Boolean).join(' ');
  body.hidden = true;
  if (spec.content instanceof Node) body.append(spec.content);
  if (childSpecs) {
    for (const child of childSpecs) {
      body.append(child?.nodeType === 1 ? child : createTreeNode(child ?? {}));
    }
  }

  let openState = false;
  let loaded = false;
  let loading = false;

  const controller = {
    root,
    head,
    body,
    caret,
    countEl,
    id,
    canHaveChildren,
    expandable,
    get isOpen() { return openState; },
    get loaded() { return loaded; },
    setOpen(next, { notify = true } = {}) {
      if (!expandable) return false;
      openState = Boolean(next);
      root.classList.toggle('tree-node--open', openState);
      if ((spec.headClassName ?? '').includes('accordion__head')) {
        root.classList.toggle('accordion__item--open', openState);
      }
      head.setAttribute('aria-expanded', String(openState));
      caret.textContent = openState ? '▾' : '▸';
      body.hidden = !openState;
      if (openState) void controller.ensureLoaded();
      if (notify) spec.onToggle?.(id, openState, controller);
      return true;
    },
    toggle(force = null, { notify = true } = {}) {
      if (!expandable) return false;
      const next = force === null ? !openState : Boolean(force);
      return controller.setOpen(next, { notify });
    },
    ensureLoaded() {
      if (!spec.load || loaded || loading) return Promise.resolve();
      loading = true;
      const stub = document.createElement('div');
      stub.className = 'tree-node__loading muted';
      stub.textContent = 'Загрузка…';
      body.append(stub);
      return Promise.resolve()
        .then(() => spec.load(body, controller))
        .then((node) => {
          stub.remove();
          if (node instanceof Node) body.append(node);
          loaded = true;
          loading = false;
        })
        .catch((cause) => {
          stub.remove();
          loaded = true;
          loading = false;
          const error = document.createElement('div');
          error.className = 'view-error';
          error.textContent = `Секция ${id}: ${cause?.message ?? cause}`;
          body.append(error);
        });
    },
    setChildCount(count, opts = {}) {
      updateChildCount(countEl, {
        count,
        canHave: opts.canHave ?? canHaveChildren,
        loading: opts.loading ?? false,
      });
      root.dataset.childCount = countEl.dataset.childCount ?? '';
    },
    setBadge(value) {
      if (value === null || value === undefined || value === '') {
        badgeEl?.remove();
        badgeEl = null;
        return;
      }
      if (!badgeEl) {
        badgeEl = makeBadge(value, spec.badgeClassName);
        head.append(badgeEl);
      } else {
        badgeEl.textContent = String(value);
      }
    },
  };

  head.addEventListener('click', () => {
    if (expandable) {
      if (spec.manualToggle) {
        spec.onToggle?.(id, !openState, controller);
        return;
      }
      controller.toggle();
      return;
    }
    spec.onActivate?.(controller);
    spec.onSelect?.(controller);
  });
  if (spec.onMouseEnter) head.addEventListener('mouseenter', () => spec.onMouseEnter(controller));
  if (spec.onFocus) head.addEventListener('focus', () => spec.onFocus(controller));
  if (spec.onHover) head.addEventListener('mouseenter', () => spec.onHover(controller));

  root.append(head, body);
  root.treeNode = controller;

  if (spec.open && expandable) controller.setOpen(true, { notify: false });
  return root;
}

function makeBadge(value, className = '') {
  const el = document.createElement('span');
  el.className = ['tree-node__badge', className].filter(Boolean).join(' ');
  el.textContent = String(value);
  return el;
}

function normalizeChips(chips) {
  if (!Array.isArray(chips)) return [];
  const out = [];
  for (const chip of chips) {
    if (chip === null || chip === undefined || chip === '') continue;
    if (chip instanceof Node) { out.push(chip); continue; }
    const el = document.createElement('span');
    if (typeof chip === 'object') {
      el.className = String(chip.className ?? 'chip chip--count');
      el.textContent = String(chip.text ?? '');
      if (chip.title) el.title = String(chip.title);
    } else {
      el.className = 'chip chip--count';
      el.textContent = String(chip);
    }
    out.push(el);
  }
  return out;
}

/** Обновить счётчик узла по id внутри хоста (для видов без контроллера). */
export function setTreeNodeCount(host, id, count, opts = {}) {
  const root = host?.querySelector?.(`[data-tree-id="${cssEscape(String(id ?? ''))}"]`)
    ?? host?.querySelector?.(`[data-section="${cssEscape(String(id ?? ''))}"]`);
  if (!root) return false;
  if (root.treeNode) {
    root.treeNode.setChildCount(count, opts);
    return true;
  }
  const badge = root.querySelector(':scope > .tree-node__head .child-count, :scope > .accordion__head .child-count');
  if (!badge) return false;
  updateChildCount(badge, { count, canHave: opts.canHave ?? true, loading: opts.loading ?? false });
  return true;
}

function cssEscape(value) {
  if (globalThis.CSS?.escape) return globalThis.CSS.escape(value);
  return String(value).replace(/[^a-zA-Z0-9_-]/g, '\\$&');
}
