/** Вид «Терминал» (W8): приём действий инспектора (action.suggested, D16 — без
 *  авто-исполнения), вывод результатов пульта (bus terminal.append — W9),
 *  свободный ввод с историей ↑/↓ (исполнение — read-only v1.5, честная заметка). */

import { on } from '../bus.js';

// Журнал терминала живёт на уровне модуля: вкладка нижней панели монтируется
// лениво, а вывод пульта приходит и до её открытия — буфер переигрывается при
// монтировании (иначе результат команды терялся).
const MAX_LINES = 500;
/** @type {Array<{text: string, className: string}>} */
const lines = [];
/** @type {Set<HTMLElement>} */
const mountedLogs = new Set();
let activeInput = null;

function pushLine(text, className = '') {
  const item = { text: String(text ?? ''), className };
  lines.push(item);
  if (lines.length > MAX_LINES) lines.shift();
  for (const log of mountedLogs) renderLine(log, item);
}

function renderLine(log, item) {
  const trimmed = item.text.trim();
  if (trimmed.startsWith('{') && trimmed.endsWith('}')) {
    const pre = document.createElement('pre');
    pre.className = `terminal-line json-view ${item.className}`.trim();
    try {
      pre.textContent = JSON.stringify(JSON.parse(trimmed), null, 2);
    } catch {
      pre.textContent = item.text;
    }
    log.append(pre);
    log.scrollTop = log.scrollHeight;
    return;
  }
  const line = document.createElement('div');
  line.className = `terminal-line ${item.className}`.trim();
  line.textContent = item.text;
  log.append(line);
  log.scrollTop = log.scrollHeight;
}

on('action.suggested', ({ label, action }) => {
  const command = label ?? action?.command ?? '';
  pushLine(`→ ${command}`, 'terminal-suggested');
  if (activeInput) {
    activeInput.value = command;
    activeInput.focus();
  }
});
on('terminal.append', ({ text, className }) => pushLine(String(text ?? ''), className ?? ''));

export default async function terminalView(host) {
  const box = document.createElement('div');
  box.className = 'terminal-view';
  const log = document.createElement('div');
  log.className = 'terminal-view__log';
  const hint = document.createElement('div');
  hint.className = 'muted';
  hint.textContent = 'Команды из инспектора подставляются сюда; исполнение свободного ввода — v1.5 (read-only).';
  log.append(hint);
  for (const item of lines) renderLine(log, item);
  mountedLogs.add(log);

  const inputRow = document.createElement('div');
  inputRow.className = 'terminal-view__input';
  const input = document.createElement('input');
  input.placeholder = 'todoc … (Enter — подсказка, исполнения нет)';
  input.setAttribute('aria-label', 'Командная строка пульта');
  activeInput = input;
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
      pushLine(`$ ${value}`, 'terminal-cmd');
      pushLine('Подсказка принята — исполнение свободных команд появится в v1.5 (D16: без авто-исполнения).', 'terminal-note');
    }
  });
  inputRow.append(input);
  box.append(log, inputRow);
  host.append(box);
}
