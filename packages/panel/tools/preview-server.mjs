#!/usr/bin/env node
/**
 * Preview-сервер панели для окружений БЕЗ PHP (песочница/dev).
 * Это ТОЧНОЕ повторение API-контракта router.php + Api\Controller (W2–W9)
 * на Node без зависимостей: конверты v2, per-route окно проектов (D13),
 * guard meta.command (анти-BUG-086), кольцевой журнал вызовов, дескрипторы
 * (exec read-only, panel.mutator_forbidden), rpc с preview→apply
 * (--save-plan вне датасета + одноразовый panel.token, D14), изоляция
 * сбойных вкладок (manifest.errors).
 *
 * ПРОДАКШН-РАНТАЙМ ПАНЕЛИ — PHP: packages/panel/server/router.php.
 * Этот файл — только dev-preview: фронтенд и CLI здесь настоящие,
 * симулирована только PHP-прослоёкка.
 *
 * env: PANEL_ROOT (обязателен), PANEL_PROJECT, PANEL_PORT (8765),
 *      PANEL_HOST (0.0.0.0), PANEL_CLI (packages/panel/../tools/todoc),
 *      PANEL_READONLY (1 — для публичных превью), PANEL_CLI_TIMEOUT_S (60)
 */

import http from 'node:http';
import { spawnSync } from 'node:child_process';
import {
  existsSync, readFileSync, readdirSync, statSync, mkdtempSync, writeFileSync, unlinkSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { createHash, randomBytes } from 'node:crypto';

const HERE = path.dirname(new URL(import.meta.url).pathname);
const PANEL = path.dirname(HERE);
const HOST = process.env.PANEL_HOST || '0.0.0.0';
const PORT = Number(process.env.PANEL_PORT || 8765);
const ROOT = process.env.PANEL_ROOT || '';
const PROJECT = process.env.PANEL_PROJECT || '';
const READONLY = process.env.PANEL_READONLY === '1';
const TIMEOUT_MS = Number(process.env.PANEL_CLI_TIMEOUT_S || 60) * 1000;
const CLI = process.env.PANEL_CLI || path.join(PANEL, '..', '..', 'tools', 'todoc');
const DESCRIPTORS_DIR = path.join(PANEL, 'descriptors', 'commands');
const ASSETS_DIR = path.join(PANEL, 'assets');
const TABS_DIR = path.join(PANEL, 'tabs');
const SLOTS = ['top', 'left', 'center', 'right', 'bottom'];
const GRAPH_NODE_LIMIT = 300;

class PanelError extends Error {
  constructor(code, message, status = 500, hint = '') {
    super(message);
    this.code = code;
    this.status = status;
    this.hint = hint;
  }
}

/* ── Мост к CLI: контракт CliBridge (proc_open argv-массивом, guard, журнал) ── */

const journal = [];
let tokenSeq = 0;
const pendingMutations = new Map();

function expectedCommand(argv) {
  // plan apply повторяет команду из сохранённого плана (D14): конверт несёт
  // meta.command повторённой команды — сверяем с планом, а не с «plan apply».
  if (argv[0] === 'plan' && argv[1] === 'apply') {
    const idx = argv.indexOf('--plan-file');
    const planFile = idx >= 0 ? argv[idx + 1] : null;
    if (typeof planFile === 'string' && planFile !== '') {
      try {
        const plan = JSON.parse(readFileSync(planFile, 'utf8'));
        const replay = Array.isArray(plan.argv) ? plan.argv : [];
        const tokens = [];
        for (const token of replay) {
          if (typeof token !== 'string') break;
          if (token.startsWith('-')) break;
          tokens.push(token);
        }
        if (tokens.length > 0) return tokens.join(' ');
        if (typeof plan.command === 'string' && plan.command !== '') return plan.command;
      } catch {
        /* план не читается — останется базовое имя, mismatch честно покажет */
      }
    }
  }
  const tokens = [];
  for (const token of argv) {
    if (token.startsWith('-')) break;
    tokens.push(token);
  }
  return tokens.length > 0 ? tokens.join(' ') : 'todoc';
}

function recordCall(full, window, durationMs, error, envelope) {
  const entry = {
    at: new Date().toISOString(),
    argv: full,
    window: Boolean(window),
    ok: !error && envelope?.ok === true,
    duration_ms: Math.round(durationMs),
  };
  if (error) {
    entry.error = { code: error.code, message: error.message, status: error.status };
  }
  const diagnostics = envelope?.diagnostics;
  if (Array.isArray(diagnostics) && diagnostics.length > 0) {
    entry.diagnostic_codes = diagnostics.map((d) => String(d?.code ?? '')).filter(Boolean);
  }
  if (envelope) {
    const encoded = JSON.stringify(envelope);
    entry.envelope = encoded.length <= 6000 ? envelope : null;
  }
  journal.push(entry);
  if (journal.length > 250) journal.splice(0, journal.length - 200);
}

function cliRun(argv, { window: useWindow = false } = {}) {
  if ((argv.includes('--apply') || argv.includes('--preview')) && READONLY) {
    throw new PanelError('panel.readonly', 'Панель в read-only режиме', 403,
      'Мутации и preview отключены (PANEL_READONLY=1).');
  }
  const isMutation = argv.includes('--apply') || argv.includes('--preview');
  const full = [CLI, ...argv, '--root', ROOT, '--output', 'json'];
  if (useWindow && PROJECT) full.push('--project', PROJECT);
  const started = process.hrtime.bigint();
  let result;
  try {
    // В Node spawnSync(file, args) args БЕЗ программы (в отличие от proc_open,
    // где argv[0] — программа): full[0] — путь CLI, spawn получает хвост.
    result = spawnSync(CLI, full.slice(1), { timeout: TIMEOUT_MS, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  } catch (cause) {
    recordCall(full, useWindow, 0, new PanelError('cli.spawn', String(cause)), null);
    throw new PanelError('cli.spawn', 'Не удалось запустить процесс CLI', 500);
  }
  const durationMs = Number(process.hrtime.bigint() - started) / 1e6;
  if (result.error?.code === 'ETIMEDOUT') {
    const error = new PanelError('cli.timeout', `CLI не ответил за ${TIMEOUT_MS / 1000} с`, 504,
      'Увеличьте cli_timeout_s в config.json или проверьте корень датасета');
    recordCall(full, useWindow, durationMs, error, null);
    throw error;
  }
  const stdout = String(result.stdout ?? '');
  const stderr = String(result.stderr ?? '');
  const parsed = parseJsonLoose(stdout);
  if (parsed === null || typeof parsed !== 'object' || !('ok' in parsed)) {
    const fragment = stdout !== '' ? stdout : stderr;
    const error = new PanelError('cli.unparseable',
      `Вывод CLI не является JSON-конвертом (exit ${result.status ?? '?'})`, 502);
    error.fragment = fragment.slice(0, 300);
    recordCall(full, useWindow, durationMs, error, null);
    throw error;
  }
  const envelope = parsed;
  if (envelope.ok === true) {
    const expected = expectedCommand(argv);
    if (envelope?.data?.meta?.command !== expected) {
      const error = new PanelError('panel.mismatch',
        `meta.command=${envelope?.data?.meta?.command ?? 'null'} не соответствует запрошенному «${expected}»`, 502);
      recordCall(full, useWindow, durationMs, error, envelope);
      throw error;
    }
  } else {
    envelope.panel = { ...(envelope.panel ?? {}), exit_code: result.status ?? null };
  }
  recordCall(full, useWindow, durationMs, null, envelope);
  return envelope;
}

/* ── Кэш ответов чтений + fresh (план cli-freshness, зеркало PHP CliBridge/Cache) ── */

const responseCache = new Map(); // key (digest+argv) → envelope, как PHP Cache
const CACHE_CAP = 200;
let freshMode = false; // fresh=1 в query текущего запроса — обход кэша чтений (B1)
let lastCacheStatus = 'off'; // off | bypassed | miss | hit — уходит в panel.cache

function cacheKey(full) {
  const status = cliRun(['index', 'status'], { window: false });
  const datasets = status?.data?.result?.datasets;
  const digest = Array.isArray(datasets)
    ? (datasets.find((entry) => entry?.current === true)?.corpus_digest ?? datasets[0]?.corpus_digest)
    : null;
  if (typeof digest !== 'string' || digest === '') return null;
  return `${digest}\u0000${JSON.stringify(full)}`;
}

/** Мост-обёртка над cliRun: кэш чтений по (digest, argv) + статусы panel.cache. */
function bridgeRun(argv, { window: useWindow = false, cache: useCache = true } = {}) {
  const isMutation = argv.includes('--apply') || argv.includes('--preview');
  if (freshMode) useCache = false; // query fresh=1 — обход кэша чтений (B1)
  if (!useCache || isMutation) lastCacheStatus = 'bypassed';
  else lastCacheStatus = 'miss';
  const full = [CLI, ...argv, '--root', ROOT, '--output', 'json'];
  if (useWindow && PROJECT) full.push('--project', PROJECT);
  const key = lastCacheStatus === 'miss' ? cacheKey(full) : null;
  if (key !== null) {
    const hit = responseCache.get(key);
    if (hit !== undefined) {
      lastCacheStatus = 'hit';
      return { ...hit, panel: { ...(hit.panel ?? {}), cache: 'hit' } };
    }
  }
  const envelope = cliRun(argv, { window: useWindow });
  envelope.panel = { ...(envelope.panel ?? {}), window: useWindow, cache: lastCacheStatus };
  if (isMutation) {
    responseCache.clear();
  } else if (key !== null && envelope.ok === true) {
    responseCache.set(key, envelope);
    while (responseCache.size > CACHE_CAP) {
      responseCache.delete(responseCache.keys().next().value);
    }
  }
  return envelope;
}

/** JSON-парсинг, устойчивый к мусору до/после конверта. */
function parseJsonLoose(text) {
  try {
    return JSON.parse(text);
  } catch {
    const start = text.indexOf('{');
    const end = text.lastIndexOf('}');
    if (start === -1 || end <= start) return null;
    try {
      return JSON.parse(text.slice(start, end + 1));
    } catch {
      return null;
    }
  }
}

/* ── TabManifest: скан вкладок, валидация, изоляция ошибок ── */

function loadConf(slot, dir, errors) {
  const file = path.join(dir, 'conf.json');
  let conf;
  try {
    conf = JSON.parse(readFileSync(file, 'utf8'));
  } catch (cause) {
    errors.push({ path: file, message: `conf.json не читается: ${cause.message}` });
    return null;
  }
  if (typeof conf !== 'object' || conf === null || Array.isArray(conf)) {
    errors.push({ path: file, message: 'conf.json не является JSON-объектом' });
    return null;
  }
  for (const field of ['id', 'title', 'kind']) {
    if (typeof conf[field] !== 'string' || conf[field] === '') {
      errors.push({ path: file, message: `обязательное поле ${field} отсутствует или не строка` });
      return null;
    }
  }
  if (typeof conf.slot === 'string' && conf.slot !== slot) {
    errors.push({ path: file, message: `conf.slot=${conf.slot} не совпадает со слотом папки ${slot}` });
    return null;
  }
  const ops = {};
  for (const op of Array.isArray(conf.ops) ? conf.ops : []) {
    if (op && typeof op.op === 'string' && Array.isArray(op.argv)) {
      ops[op.op] = { argv: op.argv.map(String), kind: String(op.kind ?? 'read'), window: Boolean(op.window) };
    }
  }
  const children = [];
  for (const entry of existsSync(dir) ? readdirSync(dir) : []) {
    if (!entry.startsWith('tab.')) continue;
    const childDir = path.join(dir, entry);
    if (!statSync(childDir).isDirectory()) continue;
    const child = loadConf(slot, childDir, errors);
    if (child) children.push(child);
  }
  children.sort((a, b) => a.order - b.order);
  return {
    id: conf.id,
    slot,
    title: conf.title,
    description: conf.description ?? '',
    icon: conf.icon ?? '',
    order: typeof conf.order === 'number' ? conf.order : 100,
    kind: conf.kind,
    view: conf.view ?? null,
    ops,
    flags: conf.flags && typeof conf.flags === 'object' ? conf.flags : [],
    params: Array.isArray(conf.params) ? conf.params : [],
    entity: typeof conf.entity === 'string' ? conf.entity : null,
    dir: path.basename(dir),
    children,
  };
}

function scanTabs() {
  const slots = Object.fromEntries(SLOTS.map((slot) => [slot, []]));
  const errors = [];
  for (const slot of SLOTS) {
    const slotDir = path.join(TABS_DIR, slot);
    if (!existsSync(slotDir)) continue;
    for (const entry of readdirSync(slotDir).sort()) {
      if (!entry.startsWith('tab.')) continue;
      const dir = path.join(slotDir, entry);
      if (!statSync(dir).isDirectory()) continue;
      const node = loadConf(slot, dir, errors);
      if (node) slots[slot].push(node);
    }
  }
  for (const slot of SLOTS) slots[slot].sort((a, b) => a.order - b.order);
  return { slots, errors };
}

function treeEnvelope() {
  const manifest = scanTabs();
  const normalize = (node) => {
    const children = (Array.isArray(node?.children) ? node.children : []).map(normalize);
    return {
      id: String(node?.id ?? ''),
      title: String(node?.title ?? ''),
      kind: String(node?.kind ?? ''),
      slot: String(node?.slot ?? ''),
      canHaveChildren: children.length > 0,
      childCount: children.length,
      children,
    };
  };
  const slots = {};
  for (const [slot, nodes] of Object.entries(manifest.slots ?? {})) {
    slots[slot] = (nodes ?? []).map(normalize);
  }
  return wrap({ command: 'panel.tree', slots, errors: manifest.errors ?? [] });
}

function findNode(nodes, id) {
  for (const node of nodes) {
    if (node?.id === id) return node;
    if (Array.isArray(node?.children)) {
      const found = findNode(node.children, id);
      if (found) return found;
    }
  }
  return null;
}

/* ── Конверт ── */

const wrap = (result) => ({
  schema_version: 2,
  ok: true,
  data: { meta: { command: result.command }, result },
  panel: { cache: lastCacheStatus },
  diagnostics: [],
  next_actions: [],
  guidance: { profile: 'ru', mode: 'compact', items: [] },
});

/* ── Маршруты ── */

function requireParam(query, name) {
  const value = query.get(name);
  if (!value) throw new PanelError('panel.param_required', `Обязательный query-параметр ${name} отсутствует`, 400);
  return value;
}

function listEnvelope(argv, query, useWindow, command) {
  const argvFull = [...argv, '--limit', /^\d+$/.test(query.get('limit') ?? '') ? String(parseInt(query.get('limit'), 10)) : '50'];
  const cursor = query.get('cursor');
  if (cursor) argvFull.push('--cursor', cursor);
  const envelope = bridgeRun(argvFull, { window: useWindow });
  return wrap({ command, ...(envelope.data ?? {}) });
}

function metaEnvelope() {
  const status = bridgeRun(['index', 'status'], { window: false });
  const datasets = status?.data?.result?.datasets;
  const digest = Array.isArray(datasets)
    ? (datasets.find((entry) => entry?.current === true)?.corpus_digest ?? datasets[0]?.corpus_digest)
    : null;
  return wrap({
    command: 'panel.meta',
    php: `node-preview/${process.version}`,
    root: ROOT,
    project: PROJECT,
    readonly: READONLY,
    todoc_version: null,
    corpus_digest: typeof digest === 'string' ? digest : null,
    cache: lastCacheStatus,
  });
}

function typesEnvelope(query) {
  const kinds = ['dir_type', 'doc_type', 'entity_type', 'relation_type'];
  const cursor = query.get('cursor');
  const lists = {};
  for (const kind of kinds) {
    const argv = ['types', 'list', '--kind', kind, '--limit', '1000'];
    if (cursor) argv.push('--cursor', cursor);
    const envelope = bridgeRun(argv, { window: false });
    const items = envelope?.data?.result?.items;
    lists[kind] = Array.isArray(items) ? items : [];
  }
  const counts = {
    doc_type: countByType(['docs', 'list', '--origin', 'document'], 'doc_type'),
    entity_type: countByType(['records', 'list'], 'entity_type'),
  };
  return wrap({ command: 'panel.types', types: lists, counts });
}

function countByType(argv, field) {
  const envelope = bridgeRun([...argv, '--limit', '1000'], { window: true });
  const items = envelope?.data?.result?.items;
  if (!Array.isArray(items)) return {};
  const counts = {};
  for (const item of items) {
    if (item && typeof item === 'object' && typeof item[field] === 'string' && item[field] !== '') {
      counts[item[field]] = (counts[item[field]] ?? 0) + 1;
    }
  }
  return counts;
}

function projectsEnvelope() {
  const envelope = bridgeRun(['project', 'list'], { window: false });
  const items = envelope?.data?.result?.items;
  return wrap({ command: 'panel.projects', items: Array.isArray(items) ? items : [] });
}

function documentsEnvelope(query) {
  const argv = ['docs', 'list'];
  const docType = query.get('doc_type');
  if (docType) argv.push('--doc-type', docType);
  const q = query.get('query');
  if (q) argv.push('--query', q);
  argv.push('--origin', 'document');
  return listEnvelope(argv, query, true, 'panel.documents');
}

function documentEnvelope(query) {
  const id = requireParam(query, 'id');
  const envelope = bridgeRun(['docs', 'read', '--id', id], { window: true });
  return wrap({ command: 'panel.document', ...(envelope.data ?? {}) });
}

function recordsEnvelope(query) {
  const argv = ['records', 'list'];
  const entityType = query.get('entity_type');
  if (entityType) argv.push('--entity-type', entityType);
  return listEnvelope(argv, query, true, 'panel.records');
}

function recordEnvelope(query) {
  const id = requireParam(query, 'id');
  const envelope = bridgeRun(['records', 'read', '--id', id], { window: true });
  return wrap({ command: 'panel.record', ...(envelope.data ?? {}) });
}

/* ── Граф: конверт в vis-network (D15-палитра, лимит 300) ── */

const PALETTE = ['#4e79a7', '#f28e2b', '#59a14f', '#e15759', '#76b7b2',
  '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac'];

function paletteColor(seed) {
  const hex = createHash('sha1').update(seed).digest('hex');
  return PALETTE[parseInt(hex.slice(0, 6), 16) % PALETTE.length];
}

function nodeKindFromId(id) {
  if (id.startsWith('doc:')) return 'doc';
  if (id.startsWith('rec:')) return 'record';
  if (id.startsWith('term:')) return 'term';
  if (id.startsWith('folder:')) return 'folder';
  if (id.endsWith('.md') || id.endsWith('.json')) return 'doc';
  return 'other';
}

function relationTypeUi() {
  const envelope = bridgeRun(['types', 'list', '--kind', 'relation_type', '--limit', '1000'], { window: false });
  const items = envelope?.data?.result?.items;
  if (!Array.isArray(items)) return {};
  const ui = {};
  for (const item of items) {
    if (item && typeof item === 'object' && item.type_id && item.ui && typeof item.ui === 'object') {
      const color = typeof item.ui.color === 'string' ? item.ui.color : null;
      const icon = typeof item.ui.icon === 'string' ? item.ui.icon : null;
      if (color || icon) {
        ui[item.type_id] = Object.fromEntries(Object.entries({ color: color ?? '', icon: icon ?? '' })
          .filter(([, value]) => value !== ''));
      }
    }
  }
  return ui;
}

function relationsGraphEnvelope(query) {
  const from = requireParam(query, 'from');
  const depthRaw = query.get('depth');
  const depth = /^\d+$/.test(depthRaw ?? '') ? Math.max(1, Math.min(3, parseInt(depthRaw, 10))) : 2;
  const envelope = bridgeRun(['relations', 'graph', '--from', from, '--depth', String(depth), '--limit', '1000'], { window: true });
  const result = envelope?.data?.result ?? {};
  const rawNodes = Array.isArray(result.nodes) ? result.nodes : [];
  const rawEdges = Array.isArray(result.edges) ? result.edges : [];
  const relationUi = relationTypeUi();
  const edgeLimit = GRAPH_NODE_LIMIT * 3;
  const edges = [];
  const relationTypes = [];
  for (const edge of rawEdges) {
    if (!edge || typeof edge !== 'object' || !edge.from || !edge.to || !edge.type_id) continue;
    if (edges.length >= edgeLimit) break;
    const typeId = String(edge.type_id);
    if (!relationTypes.includes(typeId)) relationTypes.push(typeId);
    edges.push({
      id: `${typeId}:${edge.from}->${edge.to}`,
      from: String(edge.from),
      to: String(edge.to),
      label: typeId,
      color: { color: relationUi[typeId]?.color ?? paletteColor(typeId) },
      via: String(edge.via ?? ''),
    });
  }
  const nodeIds = [];
  for (const node of rawNodes) {
    if (typeof node === 'string' && node !== '' && !nodeIds.includes(node)) nodeIds.push(node);
  }
  for (const edge of edges) {
    for (const endpoint of [edge.from, edge.to]) {
      if (!nodeIds.includes(endpoint)) nodeIds.push(endpoint);
    }
  }
  const truncated = nodeIds.length > GRAPH_NODE_LIMIT;
  const kept = truncated ? new Set(nodeIds.slice(0, GRAPH_NODE_LIMIT)) : null;
  const finalEdges = truncated
    ? edges.filter((edge) => kept.has(edge.from) && kept.has(edge.to))
    : edges;
  const finalNodes = (truncated ? nodeIds.slice(0, GRAPH_NODE_LIMIT) : nodeIds).map((id) => {
    const kind = nodeKindFromId(id);
    const isRoot = id === from;
    return {
      id,
      label: [...id].length > 34 ? `${[...id].slice(0, 32).join('')}…` : id,
      kind,
      shape: isRoot ? 'dot' : 'ellipse',
      color: { background: paletteColor(kind), border: isRoot ? '#1a1a1a' : 'transparent' },
      font: { size: isRoot ? 16 : 11 },
    };
  });
  const out = {
    command: 'panel.graph',
    from,
    depth,
    nodes: finalNodes,
    edges: finalEdges,
    relation_types: relationTypes,
    truncated,
  };
  if (truncated) {
    out.warning = `Граф обрезан до ${GRAPH_NODE_LIMIT} узлов — сузьте фильтр или уменьшите глубину`;
  }
  return wrap(out);
}

/* ── История (log/show/diff) — БЕЗ окна (bug-scope-flags-inconsistent) ── */

function logEnvelope(query) {
  const argv = ['log'];
  const p = query.get('path');
  if (p) argv.push('--path', p);
  const kind = query.get('kind');
  if (kind) argv.push('--kind', kind);
  return listEnvelope(argv, query, false, 'panel.log');
}

function showEnvelope(query) {
  const filePath = requireParam(query, 'path');
  const rev = query.get('rev');
  const argv = ['show'];
  if (rev) argv.push(rev);
  argv.push('--path', filePath);
  const envelope = bridgeRun(argv, { window: false });
  return wrap({ command: 'panel.show', ...(envelope.data ?? {}) });
}

function diffEnvelope(query) {
  const filePath = requireParam(query, 'path');
  const revA = query.get('rev_a');
  const revB = query.get('rev_b');
  const argv = ['diff'];
  if (revA) {
    argv.push(revA);
    if (revB) argv.push(revB);
  }
  argv.push('--path', filePath);
  const envelope = bridgeRun(argv, { window: false });
  return wrap({ command: 'panel.diff', ...(envelope.data ?? {}) });
}

/* ── Инспектор: агрегат 3 вызовов ── */

function inspectorEnvelope(query) {
  const id = requireParam(query, 'id');
  const meta = bridgeRun(['docs', 'read', '--id', id, '--fields', 'id,title,doc_type,hash,path,updated,tags,truncated'], { window: true });
  const metaResult = meta?.data?.result ?? {};
  const entityPath = typeof metaResult.path === 'string' ? metaResult.path : '';
  const graph = bridgeRun(['relations', 'graph', '--from', id, '--depth', '1', '--limit', '1000'], { window: true });
  const graphResult = graph?.data?.result ?? {};
  const mentions = [];
  const neighbors = [];
  for (const edge of Array.isArray(graphResult.edges) ? graphResult.edges : []) {
    if (!edge || typeof edge !== 'object' || !edge.from || !edge.to || !edge.type_id) continue;
    const peer = String(edge.to) === id ? String(edge.from) : String(edge.to);
    const entry = { peer, type: String(edge.type_id), via: String(edge.via ?? '') };
    if (entry.type === 'mention' || entry.via === 'mention') mentions.push(entry);
    else neighbors.push(entry);
  }
  let drifts = [];
  if (entityPath !== '') {
    const stale = bridgeRun(['stale', '--path', entityPath, '--limit', '100'], { window: true });
    const items = stale?.data?.result?.items;
    drifts = Array.isArray(items) ? items.filter((item) => item && typeof item === 'object') : [];
  }
  const nextActions = [];
  for (const envelope of [meta, graph]) {
    for (const action of Array.isArray(envelope?.next_actions) ? envelope.next_actions : []) {
      if (action && typeof action === 'object') nextActions.push(action);
    }
  }
  return wrap({
    command: 'panel.inspector',
    id,
    meta: metaResult && typeof metaResult === 'object' ? metaResult : {},
    mentions,
    neighbors,
    drifts,
    next_actions: nextActions,
  });
}

/* ── Журнал и диагностики ── */

function callsEnvelope() {
  return wrap({ command: 'panel.calls', items: journal.slice(-200).reverse() });
}

function diagnosticsEnvelope() {
  const validate = bridgeRun(['validate', '--all'], { window: false });
  const stale = bridgeRun(['stale', '--limit', '500'], { window: true });
  const manifest = scanTabs();
  return wrap({
    command: 'panel.diagnostics',
    validate: {
      ok: validate?.ok === true,
      diagnostics: Array.isArray(validate?.diagnostics) ? validate.diagnostics : [],
    },
    stale: Array.isArray(stale?.data?.result?.items) ? stale.data.result.items : [],
    manifest_errors: manifest.errors,
  });
}

/* ── Дескрипторы и exec (пульт, read-only) ── */

function loadDescriptors() {
  if (!existsSync(DESCRIPTORS_DIR)) return {};
  const descriptors = {};
  for (const file of readdirSync(DESCRIPTORS_DIR).sort()) {
    if (!file.endsWith('.json')) continue;
    try {
      const descriptor = JSON.parse(readFileSync(path.join(DESCRIPTORS_DIR, file), 'utf8'));
      if (descriptor && descriptor.id && Array.isArray(descriptor.argv) && descriptor.kind) {
        descriptors[descriptor.id] = descriptor;
      }
    } catch {
      // сбойный дескриптор пропускается (изоляция ошибок)
    }
  }
  return descriptors;
}

function descriptorsEnvelope() {
  const descriptors = loadDescriptors();
  const groups = {};
  for (const id of Object.keys(descriptors).sort()) {
    const group = String(descriptors[id].argv[0] ?? 'прочее');
    (groups[group] ??= []).push({ id, title: descriptors[id].title, kind: descriptors[id].kind });
  }
  return wrap({ command: 'panel.descriptors', total: Object.keys(descriptors).length, groups });
}

function descriptorEnvelope(query) {
  const id = requireParam(query, 'id');
  const descriptor = loadDescriptors()[id];
  if (!descriptor) throw new PanelError('panel.descriptor_unknown', `Дескриптор не найден: ${id}`, 404);
  return wrap({ command: 'panel.descriptor', ...descriptor });
}

function buildOpArgv(op, params) {
  const argv = [...op.argv];
  for (const [name, value] of Object.entries(params)) {
    if (name === '_') {
      for (const positional of Array.isArray(value) ? value : [value]) {
        if (typeof positional === 'string' || typeof positional === 'number') {
          argv.push(String(positional));
        }
      }
      continue;
    }
    if (value === null || value === false || value === '') continue;
    if (value === true) {
      argv.push(name.startsWith('--') ? name : `--${name}`);
      continue;
    }
    let rendered = value;
    if (Array.isArray(value)) rendered = value.map(String).join(',');
    argv.push(name.startsWith('--') ? name : `--${name}`);
    argv.push(String(rendered));
  }
  return argv;
}

function execEnvelope(body) {
  const id = typeof body?.id === 'string' ? body.id : '';
  if (id === '') throw new PanelError('panel.rpc_invalid', 'Ожидается поле id', 400);
  const descriptor = loadDescriptors()[id];
  if (!descriptor) throw new PanelError('panel.descriptor_unknown', `Дескриптор не найден: ${id}`, 404);
  const args = body?.args && typeof body.args === 'object' && !Array.isArray(body.args) ? body.args : {};
  for (const [name, value] of Object.entries(args)) {
    if ((name === '--apply' || name === '--ack') && value !== null && value !== false) {
      throw new PanelError('panel.mutator_forbidden',
        `${id} — мутатор: выполняйте через preview→Apply с CAS-токеном (D14)`, 403,
        'Формы мутаторов — в редакторе/истории; пульт исполняет только чтения.');
    }
  }
  if ((descriptor.kind ?? 'read') !== 'read') {
    throw new PanelError('panel.mutator_forbidden',
      `${id} — мутатор: выполняйте через preview→Apply с CAS-токеном (D14)`, 403,
      'Формы мутаторов — в редакторе/истории; пульт исполняет только чтения.');
  }
  // Окно per-command (bug-scope-flags-inconsistent эмпирика): дескриптор знает, есть ли у команды
  // --project (генератор парсит help); без флага — окно не передаётся.
  const useWindow = descriptor.window === true && PROJECT !== '';
  const argv = buildOpArgv({ argv: descriptor.argv }, args);
  return bridgeRun(argv, { window: useWindow });
}

/* ── rpc вкладок: read-операции + двухфазные мутации (D14) ── */

function writePatchFile(patch) {
  const dir = mkdtempSync(path.join(tmpdir(), 'panel-patch-'));
  const file = path.join(dir, 'patch.json');
  writeFileSync(file, JSON.stringify(patch), 'utf8');
  return file;
}

function mutateEnvelope(op, params, token) {
  const expectedHash = typeof params?.['--if-hash'] === 'string' && params['--if-hash'] !== '' ? params['--if-hash'] : null;
  delete params?.['--if-hash'];
  if (typeof token === 'string' && token !== '') return mutateApply(token);
  return mutatePreview(buildOpArgv(op, params), expectedHash);
}

function mutatePreview(argv, expectedHash = null) {
  if (READONLY) throw new PanelError('panel.readonly', 'Панель в read-only режиме', 403);
  // CAS (D14): CLI не принимает --if-hash вместе с --save-plan — сверяем на панели.
  if (expectedHash !== null && !assertFreshHash(argv, expectedHash)) {
    throw new PanelError('panel.hash_mismatch', 'Хэш сущности изменился — перечитайте документ и повторите правку', 409,
      'Обзор/редактор покажут актуальный текст; создайте preview заново');
  }
  const dir = mkdtempSync(path.join(tmpdir(), 'panel-plan-'));
  const planFile = path.join(dir, 'plan.json');
  const envelope = bridgeRun([...argv, '--save-plan', planFile], { window: true });
  if (envelope?.ok !== true) {
    try { unlinkSafe(planFile); } catch { /* tmp остаётся */ }
    return envelope;
  }
  tokenSeq += 1;
  const token = `mut-${tokenSeq}-${randomBytes(4).toString('hex')}`;
  pendingMutations.set(token, { planFile, argv, expectedHash, patchFile: argv.includes('--patch-file') ? argv[argv.indexOf('--patch-file') + 1] : null });
  envelope.panel = { ...(envelope.panel ?? {}), token };
  return envelope;
}

function mutateApply(token) {
  if (READONLY) throw new PanelError('panel.readonly', 'Панель в read-only режиме', 403);
  const pending = pendingMutations.get(token);
  if (!pending) throw new PanelError('panel.token_unknown', 'Токен не найден или уже применён', 409,
    'Preview одноразовый — пересоздайте его');
  if (pending.expectedHash !== null && !assertFreshHash(pending.argv, pending.expectedHash)) {
    unlinkSafe(pending.planFile);
    pendingMutations.delete(token);
    throw new PanelError('panel.hash_mismatch', 'Хэш сущности изменился между preview и apply — правка не применена', 409,
      'Перечитайте документ, повторите правку и preview');
  }
  const envelope = bridgeRun(['plan', 'apply', '--plan-file', pending.planFile], { window: true });
  if (pending.patchFile) unlinkSafe(pending.patchFile);
  unlinkSafe(pending.planFile);
  pendingMutations.delete(token);
  return envelope;
}

function assertFreshHash(argv, expectedHash) {
  const current = currentEntityHash(argv);
  return current === null || current === expectedHash;
}

function currentEntityHash(argv) {
  const idIndex = argv.indexOf('--id');
  const id = idIndex >= 0 ? argv[idIndex + 1] : null;
  if (typeof id !== 'string' || id === '') return null;
  const readArgv = argv[0] === 'records'
    ? ['records', 'read', '--id', id]
    : ['docs', 'read', '--id', id, '--fields', 'hash'];
  let envelope;
  try {
    envelope = bridgeRun(readArgv, { window: true });
  } catch {
    return null;
  }
  const hash = envelope?.data?.result?.hash;
  return typeof hash === 'string' && hash !== '' ? hash : null;
}

function unlinkSafe(file) {
  try {
    if (existsSync(file)) unlinkSync(file);
  } catch {
    // честная деградация: temp-файл не критичен
  }
}

function rpcEnvelope(body) {
  const tabId = typeof body?.tab === 'string' ? body.tab : '';
  const opName = typeof body?.op === 'string' ? body.op : '';
  if (tabId === '' || opName === '') {
    throw new PanelError('panel.rpc_invalid', 'Ожидаются поля tab и op', 400);
  }
  const manifest = scanTabs();
  const node = findNode(Object.values(manifest.slots).flat(), tabId);
  if (!node) throw new PanelError('panel.tab_unknown', `Вкладка не найдена: ${tabId}`, 404);
  const op = node.ops?.[opName];
  if (!op) throw new PanelError('panel.op_unknown', `Операция не объявлена: ${opName}`, 404);
  const params = body?.params && typeof body.params === 'object' && !Array.isArray(body.params)
    ? body.params : {};
  const token = typeof body?.token === 'string' ? body.token : null;
  if (op.kind === 'mutate') {
    let patchFile = null;
    if (body?.patch && typeof body.patch === 'object') {
      patchFile = writePatchFile(body.patch);
      delete params['--patch-file'];
      delete params['patch-file'];
      params['--patch-file'] = patchFile;
    }
    try {
      const envelope = mutateEnvelope(op, params, token);
      // Патч-файл НЕ удаляем после preview: сохранённый план повторяет argv с
      // --patch-file, apply перечитывает его. Удалит mutateApply (аудит 2026-12-08).
      return envelope;
    } catch (error) {
      if (patchFile) {
        try { unlinkSafe(patchFile); } catch { /* temp */ }
      }
      throw error;
    }
  }
  const argv = buildOpArgv(op, params);
  return bridgeRun(argv, { window: op.window });
}

/* ── HTTP-обвязка: статика с containment + маршруты ── */

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.txt': 'text/plain; charset=utf-8',
};

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': Buffer.byteLength(body) });
  res.end(body);
}

function sendError(res, error) {
  const diagnostic = { code: error.code ?? 'panel.internal', severity: 'error', message: error.message ?? String(error) };
  if (error.hint) diagnostic.hint = error.hint;
  sendJson(res, error.status ?? 500, {
    schema_version: 2,
    ok: false,
    data: null,
    diagnostics: [diagnostic],
    next_actions: [],
    guidance: { profile: 'ru', mode: 'compact', items: [] },
  });
}

function sendFile(res, filePath, status = 200) {
  const body = readFileSync(filePath);
  res.writeHead(status, {
    'Content-Type': MIME[path.extname(filePath)] ?? 'application/octet-stream',
    'Content-Length': body.length,
    'Cache-Control': 'no-cache, must-revalidate',
  });
  res.end(body);
}

function serveStatic(res, urlPath) {
  if (urlPath === '/' || urlPath === '/index.html') {
    sendFile(res, path.join(ASSETS_DIR, 'index.html'));
    return;
  }
  if (urlPath.startsWith('/assets/')) {
    const rel = urlPath.slice('/assets/'.length);
    const resolved = path.resolve(ASSETS_DIR, rel);
    if (resolved !== ASSETS_DIR && !resolved.startsWith(ASSETS_DIR + path.sep)) {
      throw new PanelError('panel.not_found', 'Маршрут не найден', 404);
    }
    if (!existsSync(resolved) || !statSync(resolved).isFile()) {
      throw new PanelError('panel.not_found', `Файл не найден: ${rel}`, 404);
    }
    sendFile(res, resolved);
    return;
  }
  throw new PanelError('panel.not_found', `Маршрут не найден: ${urlPath}`, 404);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = '';
    req.on('data', (chunk) => { body += chunk; });
    req.on('end', () => {
      try {
        resolve(body.trim() === '' ? {} : JSON.parse(body));
      } catch {
        resolve(null); // как Request::parseBody: не-JSON → null
      }
    });
    req.on('error', reject);
  });
}

const GET_ROUTES = {
  '/api/meta': (query) => metaEnvelope(),
  '/api/manifest': () => wrap({ command: 'panel.manifest', ...scanTabs() }),
  '/api/tree': () => treeEnvelope(),
  '/api/projects': () => projectsEnvelope(),
  '/api/types': (query) => typesEnvelope(query),
  '/api/documents': (query) => documentsEnvelope(query),
  '/api/document': (query) => documentEnvelope(query),
  '/api/records': (query) => recordsEnvelope(query),
  '/api/record': (query) => recordEnvelope(query),
  '/api/relations/graph': (query) => relationsGraphEnvelope(query),
  '/api/log': (query) => logEnvelope(query),
  '/api/show': (query) => showEnvelope(query),
  '/api/diff': (query) => diffEnvelope(query),
  '/api/inspector': (query) => inspectorEnvelope(query),
  '/api/calls': () => callsEnvelope(),
  '/api/diagnostics': () => diagnosticsEnvelope(),
  '/api/descriptors': () => descriptorsEnvelope(),
  '/api/descriptor': (query) => descriptorEnvelope(query),
};

async function handle(req, res) {
  const url = new URL(req.url, `http://${req.headers.host ?? 'localhost'}`);
  console.log(`[preview] ${req.method} ${url.pathname}${url.search}`);
  freshMode = ['1', 'true'].includes(url.searchParams.get('fresh'));
  if (!url.pathname.startsWith('/api/')) {
    serveStatic(res, url.pathname);
    return;
  }
  if (url.pathname === '/api/rpc' && req.method === 'POST') {
    const body = await readBody(req);
    sendJson(res, 200, rpcEnvelope(body));
    return;
  }
  if (url.pathname === '/api/exec' && req.method === 'POST') {
    const body = await readBody(req);
    sendJson(res, 200, execEnvelope(body));
    return;
  }
  const handler = GET_ROUTES[url.pathname];
  if (!handler || req.method !== 'GET') {
    throw new PanelError('panel.not_found', `Маршрут не найден: ${url.pathname}`, 404);
  }
  sendJson(res, 200, handler(url.searchParams));
}

if (!ROOT) {
  console.error('[preview] PANEL_ROOT не задан — запустите с PANEL_ROOT=<датасет>');
  process.exit(1);
}
if (!existsSync(CLI)) {
  console.error(`[preview] CLI не найден: ${CLI}`);
  process.exit(1);
}

const server = http.createServer((req, res) => {
  handle(req, res).catch((cause) => {
    if (cause instanceof PanelError) {
      sendError(res, cause);
      return;
    }
    console.error('[preview] внутренняя ошибка:', cause);
    sendError(res, new PanelError('panel.internal', 'Внутренняя ошибка preview-сервера', 500));
  });
});

server.listen(PORT, HOST, () => {
  console.log(`[preview] панель: http://${HOST}:${PORT}/ (root=${ROOT}, project=${PROJECT || '—'}, readonly=${READONLY})`);
});
