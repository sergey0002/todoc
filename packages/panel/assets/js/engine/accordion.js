/** Аккордеон — единый общий компонент (D9): секции, одиночное/множественное раскрытие. */

export class Accordion {
  /**
   * @param {HTMLElement} host
   * @param {Array<{id: string, title: string, badge?: string, content?: HTMLElement}>} sections
   * @param {{multiple?: boolean, open?: string[], onToggle?: (id: string, open: boolean) => void}} options
   */
  constructor(host, sections, { multiple = false, open = [], onToggle = null } = {}) {
    this.host = host;
    this.multiple = multiple;
    this.onToggle = onToggle;
    this.open = new Set(open);
    this.buttons = new Map();
    host.classList.add('accordion');
    host.replaceChildren(...sections.map((section) => this.buildSection(section)));
    for (const id of this.open) this.apply(id, true);
  }

  buildSection({ id, title, badge, content, load }) {
    const item = document.createElement('div');
    item.className = 'accordion__item';
    item.dataset.section = id;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'accordion__head';
    button.setAttribute('aria-expanded', 'false');
    const caret = document.createElement('span');
    caret.className = 'accordion__caret';
    caret.textContent = '▸';
    const label = document.createElement('span');
    label.className = 'accordion__title';
    label.textContent = title;
    button.append(caret, label);
    if (badge !== undefined && badge !== null && badge !== '') {
      const badgeEl = document.createElement('span');
      badgeEl.className = 'accordion__badge';
      badgeEl.textContent = String(badge);
      button.append(badgeEl);
    }
    const body = document.createElement('div');
    body.className = 'accordion__body';
    if (content) body.append(content);
    button.addEventListener('click', () => this.toggle(id));
    this.buttons.set(id, { button, caret, item, body, load, loaded: false, loading: false });
    item.append(button, body);
    return item;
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
    entry.button.setAttribute('aria-expanded', String(open));
    entry.item.classList.toggle('accordion__item--open', open);
    entry.caret.textContent = open ? '▾' : '▸';
    if (open) this.ensureLoaded(id);
  }

  /** Ленивая загрузка секции (T3.5/D9): content секции может быть async —
   *  load() вызывается при первом раскрытии; может вернуть узел синхронно
   *  или Promise<узел>, результат кэшируется. */
  ensureLoaded(id) {
    const entry = this.buttons.get(id);
    if (!entry?.load || entry.loaded || entry.loading) return;
    entry.loading = true;
    const stub = document.createElement('div');
    stub.className = 'accordion__loading muted';
    stub.textContent = 'Загрузка…';
    entry.body.append(stub);
    Promise.resolve(entry.load()).then((node) => {
      stub.remove();
      if (node) entry.body.append(node);
      entry.loaded = true;
      entry.loading = false;
    }).catch((cause) => {
      stub.remove();
      entry.loaded = true;
      entry.loading = false;
      const error = document.createElement('div');
      error.className = 'view-error';
      error.textContent = `Секция ${id}: ${cause?.message ?? cause}`;
      entry.body.append(error);
    });
  }

  /** Обновить бейдж секции (например, счётчик записей). */
  badge(id, value) {
    const entry = this.buttons.get(id);
    if (!entry) return;
    let badgeEl = entry.button.querySelector('.accordion__badge');
    if (value === null || value === undefined || value === '') {
      badgeEl?.remove();
      return;
    }
    if (!badgeEl) {
      badgeEl = document.createElement('span');
      badgeEl.className = 'accordion__badge';
      entry.button.append(badgeEl);
    }
    badgeEl.textContent = String(value);
  }
}
