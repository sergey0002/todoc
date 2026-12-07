/** Командный пульт (T10/W9): вертикальный аккордеон команд (общий компонент D9,
 *  одна раскрыта), форма по options (text/integer/choice/multi/flag), «Выполнить»
 *  → /api/exec (только read; мутаторы — panel.mutator_forbidden, D14), результат
 *  pretty JSON в теле + строка в терминал. Фильтр по группе + поиску. */

import { get, execCommand, resultOf } from '../api.js';
import { emit } from '../bus.js';
import { Accordion } from '../engine/accordion.js';
import { renderDiagnostics } from './common.js';

export default async function commandView(host) {
  const box = document.createElement('div');
  box.className = 'command-view';
  host.append(box);
  const { envelope, diagnostics } = await get('descriptors');
  if (diagnostics.length > 0) {
    renderDiagnostics(box, diagnostics, envelope);
    return;
  }
  const result = envelope?.data?.result ?? {};
  const groups = result.groups ?? {};
  const commands = Object.entries(groups).flatMap(([group, items]) =>
    items.map((item) => ({ ...item, group })));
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
  const fields = (descriptor.options ?? []).map((option) => optionField(option));
  const run = document.createElement('button');
  run.type = 'button';
  run.className = 'btn btn--primary';
  run.textContent = 'Выполнить';
  form.append(...fields.map((field) => field.el), run);
  const output = document.createElement('div');
  bodyEl.append(description, form, output);

  run.addEventListener('click', async () => {
    const args = {};
    for (const field of fields) {
      const value = field.value();
      if (value !== undefined && value !== null && value !== '' && value !== false) {
        args[field.name] = value;
      }
    }
    output.replaceChildren();
    emit('terminal.append', { text: `$ ${id}`, className: 'terminal-cmd' });
    const { envelope: resultEnvelope, diagnostics: resultDiag } = await execCommand(id, args);
    if (resultDiag.length > 0) {
      renderDiagnostics(output, resultDiag, resultEnvelope);
      emit('terminal.append', { text: `ошибка: ${resultDiag[0]?.code ?? ''}`, className: 'terminal-note' });
      return;
    }
    const result = resultOf(resultEnvelope);
    const pretty = JSON.stringify(result, null, 2);
    const pre = document.createElement('pre');
    pre.className = 'json-view command-view__output';
    pre.textContent = pretty;
    output.append(pre);
    emit('terminal.append', { text: pretty.length <= 4000 ? pretty : `ok (${pretty.length} символов — pretty JSON в форме)`, className: 'terminal-suggested' });
  });
}

function headNote(total) {
  const note = document.createElement('p');
  note.className = 'muted';
  note.textContent = `Дескрипторов: ${total} (файлы descriptors/commands/*.json — D12, seed-описания; кураторство вручную).`;
  return note;
}

/** Поле формы по типу опции; возвращает {name, el, value()}. */
function optionField(option) {
  const name = String(option?.name ?? '');
  const wrap = document.createElement('label');
  wrap.className = 'command-form__field';
  const label = document.createElement('span');
  label.textContent = `${name}${option?.required ? ' *' : ''}`;
  wrap.append(label);
  let control;
  const type = option?.type ?? 'text';
  if (type === 'flag') {
    control = document.createElement('input');
    control.type = 'checkbox';
    wrap.append(control);
    return { name, el: wrap, value: () => (control.checked ? true : false) };
  }
  if (option?.choices_from) {
    control = document.createElement('select');
    const placeholder = document.createElement('option');
    placeholder.value = '';
    placeholder.textContent = `(${option.choices_from} — динамический enum, v1.5)`;
    control.append(placeholder);
    wrap.append(control);
    return { name, el: wrap, value: () => control.value };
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
    return { name, el: wrap, value: () => control.value };
  }
  if (type === 'integer') {
    control = document.createElement('input');
    control.type = 'number';
  } else {
    control = document.createElement('input');
    control.type = 'text';
  }
  if (option?.default !== null && option?.default !== undefined) control.value = String(option.default);
  control.placeholder = option?.required ? 'обязательное' : '';
  wrap.append(control);
  return { name, el: wrap, value: () => (type === 'integer' ? (control.value === '' ? null : Number(control.value)) : control.value) };
}
