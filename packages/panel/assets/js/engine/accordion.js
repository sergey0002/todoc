/** Аккордеон — единый общий компонент (D9): секции, одиночное/множественное раскрытие.
 *  Визуальный шаблон секции — общий TreeNode (engine/tree.js): родитель с
 *  дочерними элементами или деталь без детей оформлены одной карточкой. */

import { createTreeNode, setTreeNodeCount } from './tree.js';

export class Accordion {
  /**
   * @param {HTMLElement} host
   * @param {Array<{id: string, title: string, badge?: string, childCount?: number, canHaveChildren?: boolean, content?: HTMLElement, load?: Function}>} sections
   * @param {{multiple?: boolean, open?: string[], onToggle?: (id: string, open: boolean) => void}} options
   */
  constructor(host, sections, { multiple = false, open = [], onToggle = null } = {}) {
    this.host = host;
    this.multiple = multiple;
    this.onToggle = onToggle;
    this.open = new Set(open);
    this.buttons = new Map();
    host.classList.add('accordion');
    host.classList.add('tree');
    host.replaceChildren(...sections.map((section) => this.buildSection(section)));
    for (const id of this.open) this.apply(id, true);
  }

  buildSection({ id, title, badge, childCount, canHaveChildren, canHave, content, load }) {
    const node = createTreeNode({
      id,
      title,
      badge,
      childCount,
      canHaveChildren: canHaveChildren ?? canHave ?? true,
      expandable: true,
      manualToggle: true,
      content,
      load,
      open: false,
      nodeClassName: 'accordion__item',
      headClassName: 'accordion__head',
      bodyClassName: 'accordion__body',
      caretClassName: 'accordion__caret',
      titleClassName: 'accordion__title',
      badgeClassName: 'accordion__badge',
      onToggle: () => this.toggle(id),
    });
    const controller = node.treeNode;
    this.buttons.set(id, {
      button: controller.head,
      caret: controller.caret,
      item: node,
      body: controller.body,
      load,
      loaded: false,
      loading: false,
      countEl: controller.countEl,
      controller,
    });
    return node;
  }

  toggle(id, force = null) {
    const isOpen = this.open.has(id);
    const next = force === null ? !isOpen : force;
    if (next === isOpen) return;
    if (next && !this.multiple) {
      for (const openId of [...this.open]) this.set(openId, false);
    }
    this.set(id, next);
  }

  set(id, open) {
    const entry = this.buttons.get(id);
    if (!entry) return;
    if (open) this.open.add(id);
    else this.open.delete(id);
    this.apply(id, open);
    this.onToggle?.(id, open);
  }

  apply(id, open) {
    const entry = this.buttons.get(id);
    if (!entry) return;
    entry.controller.setOpen(open, { notify: false });
    entry.item.classList.toggle('accordion__item--open', open);
  }

  /** Ленивая загрузка секции (T3.5/D9): load() вызывается при первом раскрытии;
   *  может вернуть узел синхронно или Promise<узел>, результат кэшируется. */
  ensureLoaded(id) {
    const entry = this.buttons.get(id);
    if (!entry) return;
    void entry.controller.ensureLoaded();
  }

  /** Обновить бейдж секции (статусный значок: 🔒, !, flow). */
  badge(id, value) {
    const entry = this.buttons.get(id);
    if (!entry) return;
    entry.controller.setBadge(value);
  }

  /** Обновить количество дочерних элементов секции (единый шаблон родителя/листа). */
  setChildCount(id, count, opts = {}) {
    const entry = this.buttons.get(id);
    if (entry) {
      entry.controller.setChildCount(count, opts);
      return;
    }
    setTreeNodeCount(this.host, id, count, opts);
  }
}
