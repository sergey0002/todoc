/** Единый AJAX-диспетчер (T3.4): worker-pool из 3 воркеров, общий прогресс-бар
 *  topbar как производное от per-item статусов (pending/running/done/failed/
 *  cancelled), отмена, per-tab/per-slot история (кольцевой буфер 200).
 *  `allow_parallel: false` во flags вкладки сериализует её операции. */

import { emit } from '../bus.js';

const WORKERS = 3;
const RING = 200;

const jobs = new Map(); // id → job
const queue = []; // FIFO id запланированных
const serialLocks = new Map(); // tab id → Promise (вкладка без allow_parallel)
const tabParallel = new Map(); // tab id → boolean
const history = new Map(); // scope ('global' | 'slot:x' | 'tab:x') → ring (newest first)
let seq = 0;
const stats = { total: 0, pending: 0, running: 0, done: 0, failed: 0, cancelled: 0 };

/** Регистрирует flags вкладок (allow_parallel) — вызывает TabRegistry после load(). */
export function configureTabs(nodes) {
  tabParallel.clear();
  for (const node of nodes ?? []) {
    tabParallel.set(node.id, node?.flags?.allow_parallel !== false);
  }
}

export function statsSnapshot() {
  return { ...stats };
}

/** Активные (pending/running) вызовы — для per-item списка прогресса. */
export function activeJobs() {
  return [...jobs.values()]
    .filter((job) => job.status === 'pending' || job.status === 'running')
    .map((job) => ({
      id: job.id,
      label: job.label,
      tab: job.tab,
      slot: job.slot,
      status: job.status,
      at: job.at,
      durationMs: job.startedAt ? Date.now() - job.startedAt : null,
    }));
}

/** Кольцевая история скоупа: 'global' | 'slot:<имя>' | 'tab:<id>' (newest first). */
export function historyFor(scope = 'global') {
  return [...(history.get(scope) ?? [])];
}

/**
 * Ставит задачу в очередь. run(signal) выполняет сам запрос и ВОЗВРАЩАЕТ
 * результат (не бросает); {cancelled: true} в результате помечает отмену.
 * Резолвится значением run() (при сбое — null).
 */
export function submit({ label, tab = null, slot = null, group = null, run }) {
  const id = `job-${++seq}`;
  const controller = typeof AbortController === 'function' ? new AbortController() : null;
  const job = {
    id,
    label: label ?? id,
    tab,
    slot,
    group,
    status: 'pending',
    at: new Date().toISOString(),
    durationMs: null,
    diagnostics: null,
    run,
    controller,
    signal: controller?.signal ?? undefined,
  };
  const promise = new Promise((resolve) => {
    job.resolve = resolve;
  });
  job.promise = promise;
  jobs.set(id, job);
  queue.push(id);
  stats.total += 1;
  stats.pending += 1;
  publish();
  pump();
  return promise;
}

/** Отмена: снимает всё ожидающее и прерывает выполняющиеся (AbortController). */
export function cancelAll() {
  for (const id of queue.splice(0)) {
    const job = jobs.get(id);
    if (!job) continue;
    job.status = 'cancelled';
    stats.pending -= 1;
    stats.cancelled += 1;
    job.resolve(null);
  }
  for (const job of jobs.values()) {
    if (job.status === 'running') job.controller?.abort();
  }
  publish();
}

/** Отмена группы (например, 'selection' при смене выбранной сущности):
 *  снимает ожидающие в очереди и обрывает fetch выполняющихся — старые клики
 *  больше не занимают воркеры и не копят «в полёте» минутами. */
export function cancelGroup(group) {
  if (!group) return;
  for (const id of [...queue]) {
    const job = jobs.get(id);
    if (!job || job.group !== group) continue;
    const index = queue.indexOf(id);
    if (index >= 0) queue.splice(index, 1);
    job.status = 'cancelled';
    stats.pending -= 1;
    stats.cancelled += 1;
    job.resolve({
      envelope: null,
      cancelled: true,
      diagnostics: [{ code: 'panel.cancelled', severity: 'notice', message: 'Вызов отменён' }],
    });
  }
  for (const job of jobs.values()) {
    if (job.group === group && job.status === 'running') job.controller?.abort();
  }
  publish();
}

function runningCount() {
  let count = 0;
  for (const job of jobs.values()) if (job.status === 'running') count += 1;
  return count;
}

function canStart(job) {
  return Boolean(job) && job.status === 'pending' && !serialLocks.has(job.tab);
}

function pump() {
  while (runningCount() < WORKERS) {
    const index = queue.findIndex((id) => canStart(jobs.get(id)));
    if (index < 0) return;
    const [jobId] = queue.splice(index, 1);
    void start(jobs.get(jobId));
  }
}

async function start(job) {
  job.status = 'running';
  job.startedAt = Date.now();
  stats.pending -= 1;
  stats.running += 1;
  publish();
  const serial = tabParallel.get(job.tab) === false;
  if (serial) serialLocks.set(job.tab, job.id);
  let value = null;
  try {
    value = (await job.run(job.signal)) ?? null;
    job.durationMs = Date.now() - job.startedAt;
    if (value?.cancelled === true) {
      job.status = 'cancelled';
      stats.cancelled += 1;
    } else {
      job.status = 'done';
      stats.done += 1;
    }
  } catch (cause) {
    job.durationMs = Date.now() - job.startedAt;
    job.status = 'failed';
    stats.failed += 1;
    job.diagnostics = [
      { code: 'panel.job_failed', severity: 'error', message: String(cause?.message ?? cause) },
    ];
  } finally {
    if (serial && serialLocks.get(job.tab) === job.id) serialLocks.delete(job.tab);
    stats.running -= 1;
    record(job);
    publish();
    pump();
    job.resolve(value);
  }
}

function record(job) {
  const entry = {
    id: job.id,
    label: job.label,
    tab: job.tab,
    slot: job.slot,
    status: job.status,
    at: job.at,
    durationMs: job.durationMs,
  };
  for (const scope of ['global', job.tab ? `tab:${job.tab}` : null, job.slot ? `slot:${job.slot}` : null]) {
    if (!scope) continue;
    if (!history.has(scope)) history.set(scope, []);
    const ring = history.get(scope);
    ring.unshift(entry);
    if (ring.length > RING) ring.length = RING;
  }
}

function publish() {
  emit('ajax.update', { stats: statsSnapshot() });
}
