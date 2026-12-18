/** Топбар (D10): вкладка слота top — kind=header; справа — окно проектов (D13). */

import { emit, on } from '../bus.js';
import { get, getCached, setPanelFocus } from '../api.js';
import { historyFor, activeJobs, statsSnapshot, cancelAll } from '../engine/ajax.js';

export class Topbar {
  constructor(host) {
    this.host = host;
    this.project = null;
    this.render();
    on('ajax.update', ({ stats } = {}) => this.renderProgress(stats ?? statsSnapshot()));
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
    this.progressEl = document.createElement('div');
    this.progressEl.className = 'topbar__progress topbar__progress--hidden';
    this.progressEl.title = 'Очередь вызовов API (T3.4): клик — список вызовов';
    this.progressEl.addEventListener('click', () => this.toggleQueuePopover());
    this.host.append(this.projectEl, this.progressEl, this.metaEl);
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
    const allProjects = meta?.all_projects === true;
    this.projectEl.textContent = `Проект: ${this.project ?? (allProjects ? 'все' : 'core')}`;
    const digestShort = meta?.corpus_digest ? String(meta.corpus_digest).slice(0, 8) : '—';
    this.metaEl.textContent = `digest ${digestShort}${meta?.readonly ? ' · read-only' : ''}`;
    emit('meta.loaded', { meta });
  }

  /** Прогресс-бар (T3.4): pending/total, отмена; производное от per-item статусов. */
  renderProgress(stats) {
    const finished = stats.done + stats.failed + stats.cancelled;
    const active = stats.pending + stats.running;
    // Показываем полосу только пока есть активные вызовы: иначе накопленный
    // за сессию total выглядел как «вечный прогрессбар».
    if (stats.total === 0 || active === 0) {
      this.progressEl.classList.add('topbar__progress--hidden');
      return;
    }
    this.progressEl.classList.remove('topbar__progress--hidden');
    const percent = stats.total > 0 ? Math.round((finished / stats.total) * 100) : 0;
    const parts = [];
    if (active > 0) parts.push(`${active} в полёте`);
    parts.push(`${finished}/${stats.total}`);
    const failed = stats.failed + stats.cancelled;
    if (failed > 0) parts.push(`${failed} без результата`);
    let fill = this.progressEl.querySelector('.topbar__progress-fill');
    if (!fill) {
      const track = document.createElement('div');
      track.className = 'topbar__progress-track';
      fill = document.createElement('div');
      fill.className = 'topbar__progress-fill';
      const label = document.createElement('span');
      label.className = 'topbar__progress-label';
      const cancel = document.createElement('button');
      cancel.type = 'button';
      cancel.className = 'topbar__progress-cancel';
      cancel.textContent = '✕';
      cancel.title = 'Отменить ожидающие и выполняющиеся вызовы';
      cancel.addEventListener('click', (event) => {
        event.stopPropagation();
        cancelAll();
      });
      track.append(fill);
      this.progressEl.append(track, label, cancel);
      this.labelEl = label;
      this.cancelEl = cancel;
      this.fillEl = fill;
    }
    this.fillEl.style.width = `${percent}%`;
    this.fillEl.classList.toggle('topbar__progress-fill--active', active > 0);
    this.labelEl.textContent = parts.join(' · ');
    this.cancelEl.classList.toggle('topbar__progress-cancel--hidden', active === 0);
  }

  /** Список per-item вызовов (история диспетчера, newest first, 30 последних). */
  toggleQueuePopover() {
    if (this.queuePopover) {
      this.queuePopover.remove();
      this.queuePopover = null;
      return;
    }
    const popover = document.createElement('div');
    popover.className = 'topbar__popover topbar__queue';
    const active = activeJobs();
    const items = [...active, ...historyFor('global').slice(0, Math.max(0, 30 - active.length))];
    if (items.length === 0) {
      const note = document.createElement('p');
      note.className = 'muted';
      note.textContent = 'Вызовов в этой сессии пока не было.';
      popover.append(note);
    }
    for (const item of items) {
      const row = document.createElement('div');
      row.className = `topbar__queue-row topbar__queue-row--${item.status}`;
      const dot = document.createElement('span');
      dot.className = 'topbar__queue-dot';
      const name = document.createElement('span');
      name.className = 'topbar__queue-label';
      name.textContent = item.label;
      const meta = document.createElement('span');
      meta.className = 'muted';
      meta.textContent = `${item.status}${item.durationMs !== null ? ` · ${item.durationMs} мс` : ''}`;
      row.append(dot, name, meta);
      popover.append(row);
    }
    this.host.appendChild(popover);
    this.queuePopover = popover;
    const dismiss = (event) => {
      if (!popover.contains(event.target) && event.target !== this.progressEl && !this.progressEl.contains(event.target)) {
        popover.remove();
        this.queuePopover = null;
        document.removeEventListener('click', dismiss);
      }
    };
    document.addEventListener('click', dismiss);
  }

  /** Окно проектов (D13): попап со списком → выбор → emit + перезагрузка вкладок. */
  async pickProject() {
    if (this.popover) {
      this.popover.remove();
      this.popover = null;
      return;
    }
    const { envelope, diagnostics } = await getCached('projects');
    if (diagnostics.length > 0) {
      this.projectEl.textContent = `Проект: ошибка (${diagnostics[0]?.code ?? '?'})`;
      return;
    }
    const items = envelope?.data?.result?.items ?? [];
    const names = items
      .map((item) => (typeof item === 'string' ? item : item?.project ?? item?.name))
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
        // '' → '*' (все проекты, только чтение на сервере; D13).
        setPanelFocus(value === '' ? '*' : value);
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
