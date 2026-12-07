/** Топбар (D10): вкладка слота top — kind=header; справа — окно проектов (D13). */

import { emit } from '../bus.js';
import { get } from '../api.js';

export class Topbar {
  constructor(host) {
    this.host = host;
    this.project = null;
    this.render();
  }

  render() {
    this.host.classList.add('topbar');
    this.projectEl = document.createElement('div');
    this.projectEl.className = 'topbar__project';
    this.projectEl.textContent = 'Проект: …';
    this.projectEl.title = 'Окно проектов — выбор сужает выборку вкладок с window=true (D13)';
    this.projectEl.addEventListener('click', () => this.pickProject());
    this.metaEl = document.createElement('div');
    this.metaEl.className = 'topbar__meta';
    this.host.append(this.projectEl, this.metaEl);
  }

  async refresh(meta) {
    if (!meta) {
      const { envelope, diagnostics } = await get('meta');
      if (diagnostics.length > 0) {
        this.projectEl.textContent = 'Проект: недоступно';
        this.metaEl.textContent = diagnostics[0]?.code ?? '';
        return;
      }
      meta = envelope?.data?.result ?? null;
    }
    this.meta = meta;
    this.project = meta?.project || null;
    this.projectEl.textContent = `Проект: ${this.project ?? 'все'}`;
    const digestShort = meta?.corpus_digest ? String(meta.corpus_digest).slice(0, 8) : '—';
    this.metaEl.textContent = `digest ${digestShort}${meta?.readonly ? ' · read-only' : ''}`;
    emit('meta.loaded', { meta });
  }

  /** Окно проектов (D13): попап со списком → выбор → emit + перезагрузка вкладок. */
  async pickProject() {
    if (this.popover) {
      this.popover.remove();
      this.popover = null;
      return;
    }
    const { envelope, diagnostics } = await get('projects');
    if (diagnostics.length > 0) {
      this.projectEl.textContent = `Проект: ошибка (${diagnostics[0]?.code ?? '?'})`;
      return;
    }
    const items = envelope?.data?.result?.items ?? [];
    const names = items
      .map((item) => (typeof item === 'string' ? item : item?.name))
      .filter((name) => typeof name === 'string' && name !== '');
    const popover = document.createElement('div');
    popover.className = 'topbar__popover';
    const makeOption = (label, value) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'topbar__option';
      button.textContent = label;
      if (value === (this.project ?? '')) button.classList.add('topbar__option--active');
      button.addEventListener('click', () => {
        this.project = value === '' ? null : value;
        this.projectEl.textContent = `Проект: ${this.project ?? 'все'}`;
        popover.remove();
        this.popover = null;
        emit('project.changed', { project: this.project });
      });
      return button;
    };
    popover.append(makeOption('Все проекты', ''));
    for (const name of names) popover.append(makeOption(name, name));
    this.host.appendChild(popover);
    this.popover = popover;
    const dismiss = (event) => {
      if (!popover.contains(event.target) && event.target !== this.projectEl) {
        popover.remove();
        this.popover = null;
        document.removeEventListener('click', dismiss);
      }
    };
    document.addEventListener('click', dismiss);
  }
}
