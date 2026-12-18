/** Перетаскиваемые границы панелей (W11, запрос владельца): правая кромка левой
 *  панели меняет ширину левой, левая кромка правой — ширину правой, верхняя
 *  кромка нижнего ряда — высоту низа. Значения — инлайн grid-template у .ide
 *  (CSS остаётся дефолтом), сохраняются в localStorage.
 *
 *  Хэндлы — role="separator" поверх зазора грида; позиция пересчитывается по
 *  rect центрального слота (мы сами меняем грид — знаем, когда пересчитать).
 */

const KEY = 'panel.splits.v1';
const MIN_LEFT = 160; // px
const MIN_RIGHT = 180;
const MIN_BOTTOM = 60;
const MAX_BOTTOM_FRAC = 0.55;

export function mountResizers(ide) {
  if (!ide) return;
  const restore = readSplits();
  if (restore) applySplits(ide, restore, false);

  const make = (axis) => {
    const handle = document.createElement('div');
    handle.className = `split-handle split-handle--${axis}`;
    handle.setAttribute('role', 'separator');
    handle.title = 'Потяните, чтобы изменить размер панелей';
    ide.append(handle);
    return handle;
  };
  const left = make('v');
  const right = make('v');
  const bottom = make('h');

  const reposition = () => {
    const center = ide.querySelector('[data-slot="center"]');
    if (!center) return;
    const bottomSlot = ide.querySelector('[data-slot="bottom"]');
    const c = center.getBoundingClientRect();
    const box = ide.getBoundingClientRect();
    left.style.left = `${c.left - box.left - 6}px`;
    right.style.left = `${c.right - box.left - 1}px`;
    // Горизонтальный хэндл — только по ширине нижней панели (center/bottom),
    // по центру зазора между center и bottom; не заезжает на left/right.
    const bottomRect = bottomSlot?.getBoundingClientRect() ?? null;
    const bottomTop = bottomRect?.top ?? c.bottom;
    const gapMid = bottomTop >= c.bottom ? (c.bottom + bottomTop) / 2 : c.bottom;
    const handleLeft = bottomRect ? bottomRect.left : c.left;
    const handleWidth = bottomRect ? bottomRect.width : c.width;
    bottom.style.left = `${handleLeft - box.left}px`;
    bottom.style.width = `${handleWidth}px`;
    bottom.style.top = `${gapMid - box.top - 5}px`;
  };

  left.addEventListener('pointerdown', (e) => drag(e, 'v', (event) => {
    const box = ide.getBoundingClientRect();
    const width = Math.min(Math.max(event.clientX - box.left, MIN_LEFT), box.width - MIN_RIGHT - 320);
    applySplits(ide, { ...readSplits(), left: width / box.width }, true);
    reposition();
  }));
  right.addEventListener('pointerdown', (e) => drag(e, 'v', (event) => {
    const box = ide.getBoundingClientRect();
    const width = Math.min(Math.max(box.right - event.clientX, MIN_RIGHT), box.width - MIN_LEFT - 320);
    applySplits(ide, { ...readSplits(), right: width / box.width }, true);
    reposition();
  }));
  bottom.addEventListener('pointerdown', (e) => {
    const box = ide.getBoundingClientRect();
    const bottomSlot = ide.querySelector('[data-slot="bottom"]');
    const startHeight = bottomSlot?.getBoundingClientRect().height ?? MIN_BOTTOM;
    const startY = e.clientY;
    const maxBottom = Math.max(MIN_BOTTOM, Math.min(box.height * MAX_BOTTOM_FRAC, box.height - 240));
    drag(e, 'h', (event) => {
      const rowsBottom = Math.min(Math.max(startHeight + (startY - event.clientY), MIN_BOTTOM), maxBottom);
      applySplits(ide, { ...readSplits(), bottom: rowsBottom }, true);
      reposition();
    });
  });

  window.addEventListener('resize', reposition);
  // Высота строки bottom может измениться после асинхронной загрузки
  // содержимого вкладки (Output/Diagnostics/Terminal) — хэндл обязан следовать
  // за актуальной границей center/bottom, иначе первый drag скачет.
  if (typeof ResizeObserver === 'function') {
    const observer = new ResizeObserver(() => reposition());
    observer.observe(ide);
    const centerSlot = ide.querySelector('[data-slot="center"]');
    const bottomSlot = ide.querySelector('[data-slot="bottom"]');
    if (centerSlot) observer.observe(centerSlot);
    if (bottomSlot) observer.observe(bottomSlot);
  }
  requestAnimationFrame(reposition);
  return { reposition };
}

function drag(event, axis, onMove) {
  event.preventDefault();
  const handle = event.currentTarget;
  try {
    handle.setPointerCapture(event.pointerId);
  } catch {
    /* jsdom/старые браузеры — без capture drag работает в окне */
  }
  handle.classList.add('split-handle--active');
  const move = (e) => onMove(e);
  const up = () => {
    handle.classList.remove('split-handle--active');
    handle.removeEventListener('pointermove', move);
    handle.removeEventListener('pointerup', up);
    handle.removeEventListener('pointercancel', up);
  };
  handle.addEventListener('pointermove', move);
  handle.addEventListener('pointerup', up);
  handle.addEventListener('pointercancel', up);
}

/** Применяет доли к .ide: колонки left/center/right (в долях ширины) и
 *  нижний ряд (в px). Обязательно 4 трека — areas-строки грида 4-колоночные
 *  (инвариант css_gate), центр занимает средние два поровну. */
/** Применение долей — экспорт для тестов (jsdom без layout). */
export function applySplits(ide, splits, persist) {
  const style = ide.style;
  if (splits.left === undefined && splits.right === undefined && splits.bottom === undefined) return;
  if (splits.left !== undefined && !Number.isFinite(splits.left)) return;
  if (splits.right !== undefined && !Number.isFinite(splits.right)) return;
  if (splits.bottom !== undefined && !Number.isFinite(splits.bottom)) return;
  if (splits.left && splits.right) {
    const left = Math.min(Math.max(splits.left, 0.1), 0.45);
    const right = Math.min(Math.max(splits.right, 0.1), 0.45);
    const center = Math.max(1 - left - right, 0.2);
    style.gridTemplateColumns = `${(left * 100).toFixed(2)}fr ${(center * 50).toFixed(2)}fr ${(center * 50).toFixed(2)}fr ${(right * 100).toFixed(2)}fr`;
  } else if (splits.left) {
    const left = Math.min(Math.max(splits.left, 0.1), 0.45);
    const right = 0.22;
    const center = Math.max(1 - left - right, 0.2);
    style.gridTemplateColumns = `${(left * 100).toFixed(2)}fr ${(center * 50).toFixed(2)}fr ${(center * 50).toFixed(2)}fr ${(right * 100).toFixed(2)}fr`;
  } else if (splits.right) {
    const left = 0.24;
    const right = Math.min(Math.max(splits.right, 0.1), 0.45);
    const center = Math.max(1 - left - right, 0.2);
    style.gridTemplateColumns = `${(left * 100).toFixed(2)}fr ${(center * 50).toFixed(2)}fr ${(center * 50).toFixed(2)}fr ${(right * 100).toFixed(2)}fr`;
  }
  if (splits.bottom) {
    style.gridTemplateRows = `auto 1fr ${Math.round(splits.bottom)}px`;
  }
  if (persist) {
    try {
      const storage = globalThis.window?.localStorage ?? null;
      storage?.setItem(KEY, JSON.stringify({ ...readSplits(), ...splits }));
    } catch {
      /* приватный режим — без сохранения */
    }
  }
}

function readSplits() {
  try {
    const storage = globalThis.window?.localStorage ?? null;
    const raw = storage?.getItem(KEY) ?? null;
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : null;
  } catch {
    return null;
  }
}
