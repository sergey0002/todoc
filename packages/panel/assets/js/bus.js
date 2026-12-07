/** Мини-EventBus: on/off/emit + once (D8-стиль для клиента). */

const handlers = new Map();

export function on(type, handler) {
  if (!handlers.has(type)) handlers.set(type, new Set());
  handlers.get(type).add(handler);
  return () => off(type, handler);
}

export function once(type, handler) {
  const dispose = on(type, (event) => {
    dispose();
    handler(event);
  });
  return dispose;
}

export function off(type, handler) {
  handlers.get(type)?.delete(handler);
}

export function emit(type, event = {}) {
  for (const handler of [...(handlers.get(type) ?? [])]) {
    try {
      handler(event);
    } catch (cause) {
      console.error(`[bus] handler for ${type} failed`, cause);
    }
  }
}
