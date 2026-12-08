/** Реестр вкладок: manifest → карточки-объекты, выбор, активные ops. */

import { emit, on } from '../bus.js';
import { configureTabs } from './ajax.js';

export class TabRegistry {
  constructor() {
    this.tabs = new Map(); // id → node
    this.order = [];
    this.errors = [];
    this.activeId = null;
    on('tab.select', ({ id }) => this.select(id));
  }

  /** Загружает /api/manifest и плоское дерево регистрирует. */
  async load() {
    const { get } = await import('../api.js');
    const { envelope, diagnostics } = await get('manifest');
    this.errors = diagnostics;
    const result = envelope && envelope.ok === true ? envelope.data.result : null;
    if (!result) return { tabs: [], errors: diagnostics };
    const flat = [];
    for (const [slot, nodes] of Object.entries(result.slots ?? {})) {
      for (const node of nodes ?? []) {
        flat.push({ ...node, slot });
        for (const child of node.children ?? []) flat.push({ ...child, slot, parentId: node.id });
      }
    }
    this.tabs.clear();
    configureTabs(flat); // flags.allow_parallel → диспетчер (T3.4)
    this.order = flat.map((node) => {
      this.tabs.set(node.id, node);
      return node.id;
    });
    if (!this.activeId || !this.tabs.has(this.activeId)) this.activeId = this.firstActivable();
    return { tabs: flat, errors: result.errors ?? [] };
  }

  /** Вкладка активируема, если у неё есть kind, реализуемый view, или это placeholder. */
  firstActivable() {
    for (const id of this.order) {
      if (this.tabs.get(id)?.kind !== 'header') return id;
    }
    return null;
  }

  get(id) {
    return this.tabs.get(id) ?? null;
  }

  select(id) {
    if (!this.tabs.has(id) || this.activeId === id) return;
    this.activeId = id;
    emit('tab.activated', { id, tab: this.tabs.get(id) });
  }

  /** Активная вкладка имеет op с таким именем? */
  hasOp(opName) {
    const tab = this.tabs.get(this.activeId);
    return Boolean(tab?.ops?.[opName]);
  }
}
