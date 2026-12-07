/** Состояние выбора сущности + хук selection.changed (D8). Клиентская шина. */

import { emit } from './bus.js';

/** @type {{kind: string, id: string, title?: string, hash?: string, meta?: object}|null} */
let current = null;

export function getSelection() {
  return current;
}

/**
 * Выбор сущности: {kind:'doc'|'record', id, title?, hash?}.
 * Повторный выбор той же сущности всё равно эмитит (обновление контента, шаг 1 T4).
 */
export function setSelection(selection) {
  if (!selection || typeof selection.id !== 'string' || selection.id === '') return;
  current = { ...selection };
  emit('selection.changed', { selection: current });
}

export function clearSelection() {
  current = null;
  emit('selection.changed', { selection: null });
}
