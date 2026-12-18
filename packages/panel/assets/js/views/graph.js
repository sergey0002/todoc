/** Вид «Граф связей» (W5): vis-network (vendored UMD), фильтры по relation_type,
 *  глубина 1–3, направление; клик по узлу — selection.changed (D8); лимит 300 —
 *  честное предупреждение. Если canvas недоступен — табличный fallback (D15-стиль). */

import { get, resultOf } from '../api.js';
import { getSelection } from '../selection.js';
import { renderDiagnostics } from './common.js';

export default async function graphView(host) {
  const box = document.createElement('div');
  box.className = 'graph-view';
  host.append(box);
  await loadGraph(box, { depth: 2, direction: 'both' });
}

async function loadGraph(box, options) {
  const selection = getSelection();
  const from = selection?.id ?? 'doc:home';
  const status = document.createElement('div');
  const controls = document.createElement('div');
  controls.className = 'graph-controls';
  box.replaceChildren(controls, status);

  const depthLabel = document.createElement('label');
  depthLabel.className = 'graph-controls__field';
  depthLabel.append(document.createTextNode('Глубина '));
  const depth = document.createElement('select');
  for (const n of [1, 2, 3]) {
    const option = document.createElement('option');
    option.value = String(n);
    option.textContent = String(n);
    if (n === options.depth) option.selected = true;
    depth.append(option);
  }
  depthLabel.append(depth);

  const dirLabel = document.createElement('label');
  dirLabel.className = 'graph-controls__field';
  dirLabel.append(document.createTextNode('Направление '));
  const direction = document.createElement('select');
  for (const [value, text] of [['both', 'оба'], ['out', 'исходящие'], ['in', 'входящие']]) {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = text;
    if (value === options.direction) option.selected = true;
    direction.append(option);
  }
  dirLabel.append(direction);

  const reload = document.createElement('button');
  reload.type = 'button';
  reload.className = 'btn';
  reload.textContent = 'Перестроить';
  const fromLabel = document.createElement('span');
  fromLabel.className = 'graph-controls__from';
  fromLabel.textContent = `от: ${from}`;
  fromLabel.title = 'Корневая сущность — берётся из выбора слева (D8)';
  controls.append(fromLabel, depthLabel, dirLabel, reload);

  // Контракт T5: GET /api/relations/graph конвертирует CLI-строки узлов в
  // vis-узлы/рёбра (палитра/relation_types/лимит 300). rpc-путь отдавал сырой
  // конверт CLI — граф рендерился без узлов/цветов.
  const { envelope, diagnostics } = await get('relations/graph', {
    from, depth: String(options.depth),
  });
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    return;
  }
  const result = resultOf(envelope) ?? {};

  if (result.truncated === true) {
    const warning = document.createElement('div');
    warning.className = 'readonly-notice';
    warning.textContent = result.warning ?? 'Граф обрезан.';
    status.append(warning);
  }

  // Корневой узел: CLI отдаёт пути, а selection — doc:<id>; сервер кладёт root.
  const rootId = result.root ?? (result.from === from && (result.nodes ?? []).some((n) => n.id === from)
    ? from : (result.nodes ?? [])[0]?.id ?? from);
  const effective = { ...result, root: rootId, from: rootId };
  const applyDirection = (edges) => {
    if (direction.value === 'out') return edges.filter((edge) => edge.from === rootId);
    if (direction.value === 'in') return edges.filter((edge) => edge.to === rootId);
    return edges;
  };
  const rerender = () => renderGraphBody(status, effective, activeTypes, direction.value, applyDirection);

  // Фильтры по relation_type + направление (шаг 3 T5).
  const relationTypes = Array.isArray(result.relation_types) ? result.relation_types : [];
  const activeTypes = new Set(options.types ?? relationTypes);
  if (relationTypes.length > 0) {
    const filterBar = document.createElement('div');
    filterBar.className = 'graph-filters';
    for (const type of relationTypes) {
      const label = document.createElement('label');
      label.className = 'graph-filters__item';
      const checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.checked = activeTypes.has(type);
      checkbox.addEventListener('change', () => {
        if (checkbox.checked) activeTypes.add(type); else activeTypes.delete(type);
        rerender();
      });
      const swatch = document.createElement('span');
      const edge = (result.edges ?? []).find((e) => e.label === type);
      swatch.className = 'graph-filters__swatch';
      swatch.style.background = edge?.color?.color ?? '#888';
      label.append(checkbox, swatch, document.createTextNode(type));
      filterBar.append(label);
    }
    status.append(filterBar);
  }

  direction.addEventListener('change', () => {
    rerender();
  });
  depth.addEventListener('change', () => {
    loadGraph(box, { depth: Number(depth.value), direction: direction.value, types: [...activeTypes] });
  });
  reload.addEventListener('click', () => {
    loadGraph(box, { depth: Number(depth.value), direction: direction.value, types: [...activeTypes] });
  });
  rerender();
}

/** Тело графа: vis-network при доступном canvas, иначе честный список (D15). */
async function renderGraphBody(status, result, activeTypes, direction, applyDirection = null) {
  const bodyHost = status.querySelector('.graph-body') ?? (() => {
    const el = document.createElement('div');
    el.className = 'graph-body';
    status.append(el);
    return el;
  })();
  bodyHost.replaceChildren();
  const edges = (applyDirection ? applyDirection(result.edges ?? []) : result.edges ?? [])
    .filter((edge) => activeTypes.has(edge.label));
  const nodes = result.nodes ?? [];
  if (edges.length === 0) {
    const note = document.createElement('p');
    note.className = 'muted';
    note.textContent = 'Рёбер нет (проверьте фильтр типов и направление).';
    bodyHost.append(note);
    return;
  }
  // Вендор (аудит 2026-12-08): vis-network 10.1.5 ESM — самодостаточный бандл,
  // именованные экспорты Network/DataSet; раньше файла не было и граф всегда
  // уходил в табличный fallback.
  let vis = null;
  try {
    vis = await import('../vendor/vis-network.min.js');
  } catch {
    vis = null;
  }
  if (vis?.Network && vis?.DataSet) {
    try {
      renderVis(bodyHost, vis, nodes, edges, result.from);
      return;
    } catch (cause) {
      console.warn('[graph] vis-network fallback:', cause);
    }
  }
  renderFallback(bodyHost, nodes, edges, result.from);
}

function renderVis(host, vis, nodes, edges, from) {
  const container = document.createElement('div');
  container.className = 'graph-canvas';
  host.append(container);
  // vis-data v10: DataSet принимает массив элементов; объект {nodes,edges} в
  // одном DataSet даёт пустой граф (канвас без единого пикселя). Network ждёт
  // отдельные DataSet'ы узлов и рёбер (или массивы).
  const nodesDataSet = new vis.DataSet(nodes.map((node) => ({
    id: node.id, label: node.label, title: node.id, shape: node.shape,
    color: node.color, font: node.font,
  })));
  const edgesDataSet = new vis.DataSet(edges.map((edge, index) => ({
    ...edge,
    id: edge.id ? `${edge.id}#${index}` : `edge-${index}`,
  })));
  const network = new vis.Network(container, { nodes: nodesDataSet, edges: edgesDataSet }, {
    layout: { improvedLayout: true },
    physics: { solver: 'forceAtlas2Based', forceAtlas2Based: { gravitationalConstant: -60 } },
    interaction: { hover: true, tooltipDelay: 150 },
  });
  network.on('click', (params) => {
    const nodeId = params?.nodes?.[0];
    if (!nodeId) return;
    void selectGraphNode(String(nodeId));
  });
  // focus() в vis-network 10 логирует ошибку «Node ... cannot be found» для
  // узлов-путей CLI (id не совпадает с doc:<path>) — не зовём: граф сам
  // укладывается и центрируется штатным improvedLayout.
}

/** Узел CLI отдаётся путём/видом (projects/...md, term:...); выбор сущности
 *  понимает doc:<id>. Для пути спрашиваем explain-path (document_id), иначе
 *  документ с явным legacy-id (doc:home) не открывался бы. */
async function selectGraphNode(nodeId) {
  const { setSelection } = await import('../selection.js');
  let id = nodeId;
  let path = null;
  if (!id.startsWith('doc:') && !id.startsWith('rec:') && !id.startsWith('term:')
      && !id.startsWith('folder:') && !id.startsWith('capability:') && id.endsWith('.md')) {
    try {
      const { envelope } = await get('resolve', { path: id });
      const resolved = envelope?.data?.result ?? {};
      const documentId = resolved.document_id;
      path = typeof resolved.path === 'string' ? resolved.path : id;
      id = typeof documentId === 'string' && documentId !== '' ? documentId : `doc:${id}`;
    } catch {
      id = `doc:${id}`;
      path = nodeId;
    }
  }
  setSelection({ kind: id.startsWith('rec:') ? 'record' : 'doc', id, path });
}

/** Fallback: список рёбер (canvas недоступен — jsdom/старый браузер), D15-честно. */
function renderFallback(host, nodes, edges, from) {
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = 'Canvas недоступен — граф показан списком связей.';
  host.append(note);
  const byId = new Map((nodes ?? []).map((node) => [node.id, node]));
  const list = document.createElement('div');
  list.className = 'graph-fallback';
  for (const edge of edges) {
    const row = document.createElement('button');
    row.type = 'button';
    row.className = 'graph-fallback__row';
    if (edge.to === from || edge.from === from) row.classList.add('graph-fallback__row--root');
    const swatch = document.createElement('span');
    swatch.className = 'graph-fallback__swatch';
    swatch.style.background = edge?.color?.color ?? '#888';
    const text = document.createElement('span');
    text.textContent = `${edge.from} —[${edge.label}]→ ${edge.to}`;
    row.append(swatch, text);
    row.addEventListener('click', () => {
      const target = edge.from === from ? edge.to : edge.from;
      void selectGraphNode(String(target));
    });
    list.append(row);
  }
  host.append(list);
}
