/** Командный пульт (T10/W9): вертикальный аккордеон команд (общий компонент D9,
 *  одна раскрыта), форма по options (text/integer/choice/multi/flag), «Выполнить»
 *  → /api/exec (только read; мутаторы — panel.mutator_forbidden, D14), результат
 *  pretty JSON в теле + строка в терминал. Фильтр по группе + поиску. */

import { get, getCached, execCommand, resultOf } from '../api.js';
import { emit } from '../bus.js';
import { Accordion } from '../engine/accordion.js';
import { getSelection } from '../selection.js';
import { renderDiagnostics, setHostChildCount } from './common.js';
import { renderMarkdown } from './overview.js';

export default async function commandView(host) {
  const box = document.createElement('div');
  box.className = 'command-view';
  host.append(box);
  const { envelope, diagnostics } = await getCached('descriptors');
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const result = envelope?.data?.result ?? {};
  const groups = result.groups ?? {};
  const commands = Object.entries(groups).flatMap(([group, items]) =>
    items.map((item) => ({ ...item, group })));
  setHostChildCount(host, commands.length);
  box.append(headNote(result.total ?? 0));

  const bar = document.createElement('div');
  bar.className = 'command-view__bar';
  const groupSelect = document.createElement('select');
  groupSelect.className = 'command-view__select';
  groupSelect.setAttribute('aria-label', 'Группа команд');
  const allOption = document.createElement('option');
  allOption.value = '';
  allOption.textContent = `все группы (${commands.length})`;
  groupSelect.append(allOption);
  for (const group of Object.keys(groups)) {
    const option = document.createElement('option');
    option.value = group;
    option.textContent = `${group} (${groups[group].length})`;
    groupSelect.append(option);
  }
  const search = document.createElement('input');
  search.type = 'search';
  search.className = 'command-view__search';
  search.placeholder = 'Фильтр команд… (Enter)';
  search.setAttribute('aria-label', 'Фильтр команд');
  bar.append(groupSelect, search);
  box.append(bar);

  const accordionHost = document.createElement('div');
  box.append(accordionHost);

  const render = () => {
    const group = groupSelect.value;
    const query = search.value.trim().toLowerCase();
    const visible = commands.filter((command) =>
      (group === '' || command.group === group)
      && (query === '' || command.id.toLowerCase().includes(query)));
    let accordion = null;
    const sections = visible.map((command) => ({
      id: command.id,
      title: command.title,
      childCount: undefined,
      canHave: false,
      badge: command.kind === 'mutate' ? '🔒' : '',
      content: null,
    }));
    accordion = new Accordion(accordionHost, sections, {
      multiple: false,
      open: [],
      onToggle: (id, open) => {
        if (!open) return;
        const itemEl = accordionHost.querySelector(`[data-section="${cssEscape(id)}"] .accordion__body`);
        if (itemEl && !itemEl.dataset.loaded) {
          itemEl.dataset.loaded = '1';
          renderCommandBody(itemEl, id);
        }
      },
    });
    if (visible.length === 0) {
      const note = document.createElement('p');
      note.className = 'muted';
      note.textContent = 'Команд нет (проверьте фильтр).';
      accordionHost.replaceChildren(note);
    }
  };
  groupSelect.addEventListener('change', render);
  search.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') render();
  });
  render();
}

function cssEscape(value) {
  if (window.CSS?.escape) return window.CSS.escape(value);
  return value.replace(/[^a-zA-Z0-9_-]/g, '\\$&');
}

/** Тело команды: ленивая загрузка дескриптора → форма → Выполнить. */
async function renderCommandBody(bodyEl, id) {
  const status = document.createElement('div');
  bodyEl.replaceChildren(status);
  const { envelope, diagnostics } = await get('descriptor', { id });
  if (diagnostics.length > 0) {
    renderDiagnostics(status, diagnostics, envelope);
    return;
  }
  const descriptor = envelope?.data?.result ?? {};
  const description = document.createElement('p');
  description.className = 'muted';
  description.textContent = `${descriptor.description ?? ''}${descriptor.kind === 'mutate' ? ' · 🔒 мутатор — exec запрещён (preview→Apply, D14)' : ''}`;
  const form = document.createElement('div');
  form.className = 'command-form';
  const prefill = selectionPrefill(id);
  const positionalFields = (descriptor.positionals ?? []).map((positional) => positionalField(positional, prefill));
  const optionFields = await Promise.all((descriptor.options ?? []).map((option) => optionField(option, prefill)));
  const fields = [...positionalFields, ...optionFields];
  const run = document.createElement('button');
  run.type = 'button';
  run.className = 'btn btn--primary';
  run.textContent = 'Выполнить';
  form.append(...fields.map((field) => field.el), run);
  const output = document.createElement('div');
  bodyEl.append(description, form, output);

  run.addEventListener('click', async () => {
    output.replaceChildren();
    const optionArgs = {};
    const positionals = [];
    const missing = [];
    for (const field of fields) {
      if (field.kind === 'positional') {
        const raw = String(field.value() ?? '').trim();
        if (raw === '') {
          if (field.required) missing.push(field.name);
          continue;
        }
        if (field.multiple) positionals.push(...raw.split(/[\s,]+/).filter(Boolean));
        else positionals.push(raw);
        continue;
      }
      const value = field.value();
      if (field.isFlag) {
        if (value === true) optionArgs[field.name] = true;
        continue;
      }
      if (value === undefined || value === null || value === '') {
        if (field.required) missing.push(field.name);
        continue;
      }
      // Значение по умолчанию показываем в форме, но не передаём явно:
      // Click-команды различают источник параметра (напр. skills tree/read
      // включают проектные слои только при --vault по умолчанию).
      if (field.defaultValue !== null && String(value) === field.defaultValue) continue;
      optionArgs[field.name] = value;
    }
    if (missing.length > 0) {
      const warning = document.createElement('div');
      warning.className = 'view-error';
      warning.textContent = `Заполните обязательные поля: ${missing.join(', ')}`;
      output.append(warning);
      return;
    }
    const args = positionals.length > 0 ? { _: positionals, ...optionArgs } : optionArgs;
    emit('terminal.append', { text: `$ ${id}`, className: 'terminal-cmd' });
    const { envelope: resultEnvelope, diagnostics: resultDiag } = await execCommand(id, args);
    if (resultDiag.length > 0) {
      renderDiagnostics(output, resultDiag, resultEnvelope);
      emit('terminal.append', { text: `ошибка: ${resultDiag[0]?.code ?? ''}`, className: 'terminal-note' });
      return;
    }
    const result = resultOf(resultEnvelope);
    const markdown = typeof result?.markdown === 'string' ? result.markdown : null;
    if (markdown !== null) {
      // MD-вывод (docs flow render и т.п.): рендерим markdown, JSON остаётся в конверте.
      const md = document.createElement('article');
      md.className = 'md command-view__output';
      renderMarkdown(md, markdown);
      output.append(md);
      emit('terminal.append', {
        text: markdown.length <= 4000 ? markdown : `ok (${markdown.length} символов MD — рендер в форме)`,
        className: 'terminal-suggested',
      });
      return;
    }
    const pretty = JSON.stringify(result, null, 2) ?? '';
    const pre = document.createElement('pre');
    pre.className = 'json-view command-view__output';
    pre.textContent = pretty;
    output.append(pre);
    emit('terminal.append', { text: pretty.length <= 4000 ? pretty : `ok (${pretty.length} символов — pretty JSON в форме)`, className: 'terminal-suggested' });
  });
}

function selectionPrefill(commandId) {
  const selection = getSelection();
  const id = typeof selection?.id === 'string' ? selection.id : '';
  let allowId = false;
  if (id.startsWith('doc:')) {
    allowId = commandId === 'docs read';
  } else if (id.startsWith('agent_flow:')) {
    allowId = ['records read', 'docs flow render', 'docs flow walk', 'flows step'].includes(commandId);
  } else if (id.startsWith('work_queue:')) {
    allowId = commandId === 'records read' || commandId.startsWith('queues ');
  } else if (id !== '') {
    allowId = commandId === 'records read';
  }
  const allowFrom = id !== '' && commandId.startsWith('relations ');
  return {
    id: allowId ? id : '',
    from: allowFrom ? id : '',
    forRef: id,
    queue: id.startsWith('work_queue:') ? id : '',
    path: typeof selection?.path === 'string' ? selection.path : '',
  };
}

/** Позиционный аргумент команды (Click positional, включая multiple ...). */
function positionalField(positional, prefill) {
  const wrap = document.createElement('label');
  wrap.className = 'command-form__field';
  const label = document.createElement('span');
  const name = String(positional?.name ?? '');
  label.textContent = `${positional?.label ?? name}${positional?.required ? ' *' : ''}`;
  wrap.append(label);
  const control = document.createElement('input');
  control.type = 'text';
  control.placeholder = positional?.multiple
    ? 'значения через пробел или запятую'
    : (positional?.required ? 'обязательное' : '');
  const upper = name.toUpperCase();
  if ((upper === 'PATH' || upper === 'PATHS') && prefill?.path) control.value = prefill.path;
  wrap.append(control);
  return {
    kind: 'positional',
    name,
    required: Boolean(positional?.required),
    multiple: Boolean(positional?.multiple),
    el: wrap,
    value: () => control.value,
  };
}

function headNote(total) {
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = `Дескрипторов: ${total} (файлы descriptors/commands/*.json — D12, seed-описания; кураторство вручную).`;
  return note;
}

/** Поле формы по типу опции; возвращает {name, required, el, value()}. */
async function optionField(option, prefill = {}) {
  const name = String(option?.name ?? '');
  const required = Boolean(option?.required);
  const wrap = document.createElement('label');
  wrap.className = 'command-form__field';
  const label = document.createElement('span');
  label.textContent = `${name}${required ? ' *' : ''}`;
  wrap.append(label);
  let control;
  const type = option?.type ?? 'text';
  if (type === 'flag') {
    control = document.createElement('input');
    control.type = 'checkbox';
    wrap.append(control);
    return { name, required, isFlag: true, defaultValue: null, el: wrap, value: () => (control.checked ? true : false) };
  }
  if (option?.choices_from) {
    // Динамический enum из /api/types (T10 шаг 4): types.doc_type и т.п.
    control = document.createElement('select');
    const placeholder = document.createElement('option');
    placeholder.value = '';
    placeholder.textContent = '(любое)';
    control.append(placeholder);
    const kind = String(option.choices_from).replace(/^types\./, '');
    const { envelope } = await getCached('types', { counts: '0' });
    const entries = envelope?.data?.result?.types?.[kind] ?? [];
    for (const entry of entries) {
      const value = typeof entry === 'string' ? entry : entry?.type_id ?? entry?.id ?? '';
      if (value === '') continue;
      const optionEl = document.createElement('option');
      optionEl.value = String(value);
      optionEl.textContent = String(value);
      if (String(option?.default ?? '') === String(value)) optionEl.selected = true;
      control.append(optionEl);
    }
    wrap.append(control);
    return { name, required, defaultValue: option?.default != null ? String(option.default) : null, el: wrap, value: () => control.value };
  }
  if (option?.choices) {
    control = document.createElement('select');
    const empty = document.createElement('option');
    empty.value = '';
    empty.textContent = '(по умолчанию)';
    control.append(empty);
    for (const choice of option.choices) {
      const optionEl = document.createElement('option');
      optionEl.value = choice;
      optionEl.textContent = choice;
      if (String(option?.default ?? '') === choice) optionEl.selected = true;
      control.append(optionEl);
    }
    wrap.append(control);
    return { name, required, defaultValue: option?.default != null ? String(option.default) : null, el: wrap, value: () => control.value };
  }
  if (type === 'integer' || type === 'float') {
    control = document.createElement('input');
    control.type = 'number';
    control.step = type === 'float' ? 'any' : '1';
  } else {
    control = document.createElement('input');
    control.type = 'text';
  }
  let initial = option?.default;
  if ((initial === null || initial === undefined || initial === '') && prefill) {
    if (name === '--path' && prefill.path) initial = prefill.path;
    else if (name === '--id' && prefill.id) initial = prefill.id;
    else if (name === '--from' && prefill.from) initial = prefill.from;
    else if (name === '--for' && prefill.forRef) initial = prefill.forRef;
    else if (name === '--queue' && prefill.queue) initial = prefill.queue;
  }
  if (initial !== null && initial !== undefined) control.value = String(initial);
  control.placeholder = required ? 'обязательное' : '';
  wrap.append(control);
  const defaultValue = option?.default != null ? String(option.default) : null;
  return {
    name,
    required,
    defaultValue,
    el: wrap,
    value: () => {
      if (type === 'integer' || type === 'float') {
        if (control.value === '') return null;
        const number = Number(control.value);
        return Number.isFinite(number) ? number : control.value;
      }
      return control.value;
    },
  };
}
