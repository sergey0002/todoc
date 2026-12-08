/** Вид «Терминал» (W8): приём действий инспектора (action.suggested, D16 — без
 *  авто-исполнения), вывод результатов пульта (bus terminal.append — W9),
 *  свободный ввод с историей ↑/↓ (исполнение — read-only v1.5, честная заметка). */

import { on } from '../bus.js';

export default async function terminalView(host) {
  const box = document.createElement('div');
  box.className = 'terminal-view';
  const log = document.createElement('div');
  log.className = 'terminal-view__log';
  const hint = document.createElement('div');
  hint.className = 'muted';
  hint.textContent = 'Команды из инспектора подставляются сюда; исполнение свободного ввода — v1.5 (read-only).';
  log.append(hint);

  const inputRow = document.createElement('div');
  inputRow.className = 'terminal-view__input';
  const input = document.createElement('input');
  input.placeholder = 'todoc … (Enter — подсказка, исполнения нет)';
  input.setAttribute('aria-label', 'Командная строка пульта');
  const history = [];
  let historyIndex = -1;
  input.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (history.length === 0) return;
      historyIndex = Math.min(historyIndex + 1, history.length - 1);
      input.value = history[historyIndex];
      return;
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      historyIndex = Math.max(historyIndex - 1, -1);
      input.value = historyIndex >= 0 ? history[historyIndex] : '';
      return;
    }
    if (event.key === 'Enter') {
      const value = input.value.trim();
      if (value === '') return;
      history.unshift(value);
      historyIndex = -1;
      input.value = '';
      appendLine(log, `$ ${value}`, 'terminal-cmd');
      appendLine(log, 'Подсказка принята — исполнение свободных команд появится в v1.5 (D16: без авто-исполнения).', 'terminal-note');
    }
  });
  inputRow.append(input);
  box.append(log, inputRow);
  host.append(box);

  // Инспектор: подставить действие (D16), не исполняя.
  on('action.suggested', ({ label, action }) => {
    const command = label ?? action?.command ?? '';
    appendLine(log, `→ ${command}`, 'terminal-suggested');
    input.value = command;
    input.focus();
  });
  // Пульт (W9/T10): готов принимать строки вывода.
  on('terminal.append', ({ text, className }) => appendLine(log, String(text ?? ''), className ?? ''));
}

function appendLine(log, text, className = '') {
  // Подсветка JSON (T10 шаг 5): строки с '{' рендерим pretty-блоком.
  const trimmed = text.trim();
  if (trimmed.startsWith('{') && trimmed.endsWith('}')) {
    const pre = document.createElement('pre');
    pre.className = `terminal-line json-view ${className}`.trim();
    try {
      pre.textContent = JSON.stringify(JSON.parse(trimmed), null, 2);
    } catch {
      pre.textContent = text;
    }
    log.append(pre);
    log.scrollTop = log.scrollHeight;
    return;
  }
  const line = document.createElement('div');
  line.className = `terminal-line ${className}`.trim();
  line.textContent = text;
  log.append(line);
  log.scrollTop = log.scrollHeight;
}
