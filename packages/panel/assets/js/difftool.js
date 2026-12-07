/**
 * Дифф построчно (LCS) → patch-ops CLI (§4 плана, D14).
 * Формы CLI: {line,text[,expect]} replace; {op:'insert_after',line,text};
 * {op:'delete',line[,to]}; {op:'replace_section'|'append_section',heading,text}.
 * Ops применяются последовательно, номера строк — после предыдущих op:
 * выдаём хунки в убывающем порядке позиций, чтобы номера были стабильны.
 */

/** LCS-таблица как Uint32Array (для файлов ≤ ~4000 строк; больше — fallback). */
function lcsFlags(a, b) {
  const n = a.length;
  const m = b.length;
  const dp = new Uint32Array((n + 1) * (m + 1));
  for (let i = n - 1; i >= 0; i -= 1) {
    for (let j = m - 1; j >= 0; j -= 1) {
      dp[i * (m + 1) + j] = a[i] === b[j]
        ? dp[(i + 1) * (m + 1) + j + 1] + 1
        : Math.max(dp[(i + 1) * (m + 1) + j], dp[i * (m + 1) + j + 1]);
    }
  }
  /** @type {Array<'eq'|'del'|'ins'>} */
  const ops = [];
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      ops.push('eq');
      i += 1;
      j += 1;
    } else if (dp[(i + 1) * (m + 1) + j] >= dp[i * (m + 1) + j + 1]) {
      ops.push('del');
      i += 1;
    } else {
      ops.push('ins');
      j += 1;
    }
  }
  while (i < n) { ops.push('del'); i += 1; }
  while (j < m) { ops.push('ins'); j += 1; }
  return ops;
}

/**
 * Оригинал (строка) и новый текст (строка) → список ops.
 * Крупные переписывания (>60% строк и есть заголовки) — replace_section
 * для целиком изменённых секций + точечные ops для хвоста/шапки.
 */
export function diffToPatchOps(original, updated, headings = []) {
  const a = original.split('\n');
  const b = updated.split('\n');
  // CLI собирает new_text как join(lines) + '\n': одиночный хвостовой \n textarea
  // убираем, чтобы не удвоить пустую строку в конце файла.
  if (b.length > 1 && b[b.length - 1] === '' && updated.endsWith('\n')) b.pop();
  if (a.length > 1 && a[a.length - 1] === '' && original.endsWith('\n')) a.pop();
  if (a.length > 4000 || b.length > 4000) {
    return fullRewriteOps(a, b, headings);
  }
  const flags = lcsFlags(a, b);
  /** @type {Array<{kind:string, aStart:number, aEnd:number, bStart:number, bEnd:number, bLines:string[]}>} */
  const hunks = [];
  let idx = 0;
  let ai = 0;
  let bi = 0;
  while (idx < flags.length) {
    if (flags[idx] === 'eq') { ai += 1; bi += 1; idx += 1; continue; }
    const aStart = ai;
    const bStart = bi;
    while (idx < flags.length && flags[idx] !== 'eq') {
      if (flags[idx] === 'del') ai += 1; else bi += 1;
      idx += 1;
    }
    hunks.push({ aStart, aEnd: ai, bStart, bEnd: bi, bLines: b.slice(bStart, bi) });
  }

  const changedA = hunks.reduce((sum, h) => sum + (h.aEnd - h.aStart), 0);
  const ratio = a.length === 0 ? 1 : changedA / Math.max(a.length, 1);
  if (ratio > 0.6 && headings.length > 0) {
    return sectionRewriteOps(a, b, headings);
  }

  /** @type {Array<object>} */
  const ops = [];
  // Хунки в убывающем порядке: правки ниже по файлу не сдвигают номера выше.
  for (const hunk of [...hunks].sort((x, y) => y.aStart - x.aStart)) {
    const delCount = hunk.aEnd - hunk.aStart;
    const insertLine = hunk.aStart; // после delete вставляем перед (line-1 → после s-1)
    if (delCount > 0) {
      ops.push(hunk.aEnd - hunk.aStart === 1
        ? { op: 'delete', line: hunk.aStart + 1 }
        : { op: 'delete', line: hunk.aStart + 1, to: hunk.aEnd });
    }
    if (hunk.bLines.length > 0) {
      ops.push({ op: 'insert_after', line: delCount > 0 ? insertLine : hunk.aStart, text: hunk.bLines });
    }
  }
  return ops;
}

/** Полная замена: preamble через replace/insert, тело — replace_section первого заголовка. */
function fullRewriteOps(a, b, headings) {
  const first = headings[0];
  if (!first || typeof first.line !== 'number') {
    // Нет заголовков — перезаписываем целиком: delete всех + insert_after 0.
    const ops = [{ op: 'delete', line: 1, to: a.length }];
    ops.push({ op: 'insert_after', line: 0, text: b });
    return ops;
  }
  const headingLine = first.line; // 1-based в исходнике
  const ops = [];
  if (headingLine > 1) {
    ops.push({ op: 'delete', line: 1, to: headingLine - 1 });
    ops.push({ op: 'insert_after', line: 0, text: b.slice(0, headingLine - 1) });
  }
  // replace_section заменяет ТЕЛО секции: строка заголовка сохраняется.
  const tail = b.slice(headingLine);
  ops.push({ op: 'replace_section', heading: first.title, text: tail });
  return ops;
}

/** Грубая перезапись крупными секциями: весь текст — replace_section первого заголовка,
 *  шапка до него — точечными ops (план: «крупные переписывания — replace_section»). */
function sectionRewriteOps(a, b, headings) {
  return fullRewriteOps(a, b, headings);
}
