/**
 * Рендер вкладки: view по kind, иначе fallback-заглушка (D15-стиль: честный
 * "модуль не подключён" вместо пустоты).
 */

export async function renderView(host, tab, registry) {
  const kind = tab.kind ?? 'placeholder';
  try {
    const module = await import(`./${kind}.js`);
    await module.default(host, tab, registry);
    return;
  } catch (cause) {
    // Браузер: TypeError при недоступном модуле; node/jsdom: ERR_MODULE_NOT_FOUND.
    const missingModule = cause instanceof TypeError
      || cause?.code === 'ERR_MODULE_NOT_FOUND'
      || cause?.code === 'MODULE_NOT_FOUND';
    if (!missingModule) throw cause;
  }
  renderPlaceholder(host, tab);
}

function renderPlaceholder(host, tab) {
  const box = document.createElement('div');
  box.className = 'view-placeholder';
  const title = document.createElement('h3');
  title.textContent = tab.title ?? tab.id;
  const note = document.createElement('p');
  note.textContent = tab.description || 'Модуль вида для этой вкладки ещё не подключён.';
  box.append(title, note);
  host.append(box);
}
