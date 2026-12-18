/** Единый индикатор количества дочерних элементов у родителя в дереве.
 *
 *  Два шаблона (одинаковые размер/позиция/стиль — общий `.child-count`):
 *  1) родитель, который может иметь дочерние элементы: число (`0`, `12`, …),
 *     пока счётчик не загружен — `…`;
 *  2) лист, который не может иметь дочерних элементов (например,
 *     relation_type, команда, шаг флоу): `—`.
 */

export function childCountBadge({ count = null, canHave = true, loading = false } = {}) {
  const el = document.createElement('span');
  el.className = 'child-count';
  updateChildCount(el, { count, canHave, loading });
  return el;
}

export function updateChildCount(el, { count = null, canHave = true, loading = false } = {}) {
  if (!el) return;
  const hasValue = count !== null && count !== undefined && Number.isFinite(Number(count));
  const leaf = !canHave;
  const isLoading = canHave && !hasValue && loading !== false;
  el.classList.toggle('child-count--leaf', leaf);
  el.classList.toggle('child-count--loading', isLoading);
  el.classList.toggle('child-count--zero', !leaf && hasValue && Number(count) === 0);
  if (leaf) {
    el.textContent = '—';
    el.dataset.childCount = 'leaf';
    el.title = 'Не может иметь дочерних элементов';
    el.setAttribute('aria-label', el.title);
    return;
  }
  if (!hasValue) {
    el.textContent = isLoading ? '…' : '—';
    el.dataset.childCount = isLoading ? 'loading' : 'leaf';
    el.title = isLoading ? 'Количество дочерних элементов загружается' : 'Не может иметь дочерних элементов';
    el.setAttribute('aria-label', el.title);
    return;
  }
  const n = Math.max(0, Math.trunc(Number(count)));
  el.textContent = String(n);
  el.dataset.childCount = String(n);
  el.title = n === 0 ? 'Дочерних элементов нет (0)' : `Дочерних элементов: ${n}`;
  el.setAttribute('aria-label', el.title);
}
