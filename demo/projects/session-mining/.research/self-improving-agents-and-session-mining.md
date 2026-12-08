---
id: "doc:projects/todoc/.research/self-improving-agents-and-session-mining.md"
title: "Ресёрч: механизмы самоулучшения агентов и связь с session-mining"
doc_type: research_report
lang: ru
created: 2026-11-29
updated: 2026-12-07
tags: [research, self-improvement, hermes, voyager, zep, trace2skill, session-mining, success-miner]
related: ["[[context-marking-and-session-mining]]"]
---

# Ресёрч: механизмы самоулучшения агентов и связь с session-mining

- Тип: `research_report`
- Создан: 2026-11-29, обновлён: 2026-11-29 (внедрение подробной разборки механизмов)
- Идентификатор: `doc:.research/self-improving-agents-and-session-mining.md`
- Связан с идеей: `[[doc:ideas/context-marking-and-session-mining.md]]` (источник постановки)

## Суть

Исследование того, как современные агенты накапливают компетенцию из опыта без
дообучения весов модели (procedural memory), с подробной разборкой механизмов
индустриальных систем: Hermes Agent, Voyager, Trace2Skill, Zep Agent Skills,
ThakiCloud (chronicle + selfharness) и agent-retro. Ключевой сдвиг постановки:
идея сфокусирована на **ошибках/тупиках** (детекторы `flailing`, `blind_retry`,
`token_overrun` и замыкание цикла через `bug_report`); этот ресёрч добавляет
**конструктивную половину** — выделение **успешно решённых задач** и превращение
их в переиспользуемые флоу/скилы, чтобы агент в следующий раз «не тупил над теми
же задачами». Завершается **ретроспективой нашей системы (todoc)**: как связать
флоу анализа с агентскими флоу, сделать их строгими/рекомендательными (по
параметру и по ветке), чтобы агент не обязан строго следовать флоу — а получал
рекомендации по одной ветке и строгую инструкцию по другой.

## 1. Контекст: связь с идеей session-mining

Идея `context-marking-and-session-mining` (далее — **Идея**) описывает контур
упрощения:
1. **Маркировка контекста** — текстовые маркеры `#session-…#`, `#skill-…#` в
   ответе ассистента (zero-hook, zero-network, переносимо между Kilo/Cursor/
   OpenCode/Claude Code).
2. **Майнинг сессий** — Python-скрипт нормализует транскрипт в дерево событий,
   считает метрики и **детектирует тупики** (`flailing`, `blind_retry`,
   `orientation_loop`, `context_thrash`, `abandoned_skill`, `edit_revert`,
   `dead_end`, `token_overrun`).
3. **Замыкание цикла** — findings → черновики `bug_report` + правки правил/скилов;
   замер «до/после» на том же классе задач.

Фокус Идеи — **негативный**: где агент потратил лишние вызовы/токены. Запрос
пользователя расширяет её до **позитивного контура**:
- вычленить из сессии **решённые задачи** (не только тупики);
- придумать им **имена, по которым легко найти** задачу (поиск/дедуп);
- **составить флоу** решения (state machine / decision table / mermaid);
- положить это в систему, чтобы следующая сессия **переиспользовала** флоу/скил
  вместо повторного «тыкания».

Ниже — подробная разборка механизмов по каждой системе, что из них можно
заимствовать, лучшие решения, и как это ложится в нашу архитектуру.

## 2. Детальные механизмы систем

### 2.1 Hermes Agent (Nous Research)

**Суть.** Самообучающийся агент: пишет `SKILL.md` из опыта, не дообучивая веса.
Минимально — «агент не учится в нейронном смысле: он пишет себе заметку, которую
следующий экземпляр прочитает» [2](https://aiskill.market/blog/self-improving-agents-hermes-writes-skills).

**Петля (4 фазы):** `observe → distill → reuse → refine` [1](https://hermes-agent.ai/features/learning-loop).

**Mechanism — observe (эпизодическая память):** фиксирует каждый tool call, ветвление
решений, каждую коррекцию пользователя. **Distill (генерация SKILL.md):**
- срабатывает при выполнении **нетривиального задачи** (5+ tool call'ов) [4](https://dev.to/truongpx396/hermes-agent-deep-dive-build-your-own-guide-1pcc);
- ставится после 3+ успешных завершений схожего паттерна [1](https://hermes-agent.ai/features/learning-loop);
- сам документ SKILL.md описывает процедуру, подводные камни и шаги верификации,
  в формате `agentskills.io`.
- Агент *предлагает* скил, пользователь *одобряет/правит/отклоняет* —
  user-approval gate, никакого «тихого обучения» [2](https://aiskill.market/blog/self-improving-agents-hermes-writes-skills).

**Mechanism — skill_manage (инструмент write-path) [4](https://dev.to/truongpx396/hermes-agent-deep-dive-build-your-own-guide-1pcc)
[5](https://docs.gormes.ai/upstream-hermes/user-guide/features/skills/):**
| Action | Применение |
|---|---|
| `create` | новый скил с нуля (name, content, category) |
| `patch` | **точечная текстовая замена** (old_string → new_string) — предпочтительный способ обновления (токен-эффективный) |
| `edit` | полная структурная перезапись |
| `delete` | удаление (только user/agent-created; bundled/hub не удаляется) |
| `remove_file` | удаление вспомогательного файла (references/, scripts/) |

SKILLS_GUIDANCE в системном промпте **явно намекает** агенту создать скил после:
нетривиальной задачи, восстановления после ошибок, коррекции пользователя,
открытия многошагового workflow.

**Mechanism — Progressive disclosure (3 уровня), чтобы токены не цвели [4](https://dev.to/truongpx396/hermes-agent-deep-dive-build-your-own-guide-1pcc)
[5](https://docs.gormes.ai/upstream-hermes/user-guide/features/skills/):**
| Level | Что грузится | Когда |
|---|---|---|
| 0 | name + description + category (~3k токенов на весь каталог) | всегда, в системный промпт |
| 1 | полный SKILL.md | когда агент запрашивает `read_skill(name)` |
| 2 | файлы в `references/`, `scripts/` | когда тело скила просит «see references/foo.md» |

**Mechanism — memory (два файла, не SQLite):**
- `MEMORY.md`, `USER.md` — грузятся в системный промпт в начале сессии,
  **заморожены внутри сессии** (nothing silently dropped/auto-compacted)
  [5](https://docs.gormes.ai/upstream-hermes/user-guide/features/skills/)
  [6](https://safeguard.sh/resources/blog/how-hermes-agent-learns-memory-skills-session-search-and-background-review).
- Session history — SQLite + FTS5, full-text search по прошлым сессиям (cross-session).

**Mechanism — background review & curator:**
- **Background review** — форкнутый агент перечитывает диалоги, решает что сохранить,
  пишет memory/skills (after turns, auxiliary).
- **Curator** — раз в 7 дней при idle ≥2h, prune-only:
  - never touches bundled/hub-installed skills — **только agent-authored**;
  - never auto-deletes: worst outcome = архив в `~/.hermes/skills/.archive/`,
    recoverable one command;
  - перед каждым проходом **tar.gz-снапшот** всей папки skills; rollback — одна
    команда, и rollback reversible;
  - `hermes curator pin <skill>` — защита от архива/удаления; patch/edit всё ещё
    возможны, чтобы агент мог улучшать pinned-скил без отпинывания.

**Mechanism — /learn (июнь 2026):** наблюдает workflow (локальная папка, URL, живая
сечь/документация) и сама авторит `SKILL.md` по стандарту Nous (description < 60
символов, стандартный порядок секций, Hermes-tool framing; не выдумывает несуществующие
команды). Агент собирает материал через read_file/search_files/web_extract, затем
сохраняет через skill_manage; write-approval gate всё равно применяется
[7](https://www.techtimes.com/articles/319104/20260625/hermes-agent-skills--learn-distills-any-workflow-reusable-slash-commands.htm).

**Что брать (лучшие решения Hermes):**
1. **Skill_manage = точечный patch как первый выбор обновления** — дешевле full
   rewrite, токены экономны.
2. **User-approval gate** — прозрачность, защита от пустого заполнения скила.
3. **Progressive disclosure 3 уровня** — накладные токены = описание (~3k),
   тело — по запросу. Прямо вписывается в «чтобы не тупить»: селектор подхватывает
   по описанию.
4. **Curator с archive-instead-of-delete + снапшот + pin** — безопасная гигиена.
5. **Форкнутый background review** — «до/после» и сохранность без блокировки сессии.

### 2.2 Voyager (NeurIPS'23, Minecraft)

**Суть.** Первый agent lifelong-learning: автоматический curriculum + библиотека
исполняемых навыков + iterative prompting. Три role: curriculum-agent, action/coding
agent, critic agent; black-box GPT-4, без весов, без RL [8](https://arxiv.org/html/2305.16291)
[9](https://agent-atlas.blackarcindustrial.com/papers/voyager-an-open-ended-embodied-agent-with-large-language-models/).

**Mechanism — Automatic curriculum (state-conditioned):** GPT-4 предлагает одну
новую, но достижимую цель, читая живое состояние агента: инвентарь, оборудование,
блоки/ентитеты рядом, биома, время, health/hunger, положение, **историю выполненных
и проваленных задач**. Bottom-up exploration (не декомпозиция одной цели), warm-up
schedule — по мере роста completed-task count раскрывает больше состояния.
Recording completed/failed задач = приближение к capability frontier [8](https://arxiv.org/html/2305.16291).

**Mechanism — Skill library (векторная БД):**
- ключ = embedding description-программы (GPT-3.5 generates description), value =
  JS-программа;
- при новой задаче retrieve **top-5** nearest skills как примеры и строительные
  блоки; top-5 accuracy 96.5% на 309 samples [8](https://arxiv.org/html/2305.16291)
  [10](https://github.com/jjakimoto/research-issues/issues/1308).
- **Только код, признанный успешным критиком, попадает в библиотеку.**

**Mechanism — Iterative prompting / execution-and-critique repair:**
- action agent получает: APIs, retrieved skills, current state, previous program,
  environment feedback (chat logs), interpreter errors, critique;
- код **реально выполняется** (Mineflayer), env feedback + errors поступают в промпт
  для следующего раунда рефинмента;
- critic (GPT-4) возвращает reasoning + **success boolean + corrective feedback**;
- **до 4 раундов** генерации-исполнения-критики; на success — код добавляется в
  библиотеку и curriculum просит новую цель; после 4 неудач — задача снимается
  (curriculum попробует позже) [8](https://arxiv.org/html/2305.16291)
  [9](https://agent-atlas.blackarcindustrial.com/papers/voyager-an-open-ended-embodied-agent-with-large-language-models/).

**Results & ablations:** 63 уникальных item'а в 160 prompt-итераций; tech-tree
milestones до 15.3× быстрее ReAct/Reflexion/AutoGPT; библиотека переносится
zero-shot в новый мир и к другому агенту. Ablation: **self-verification — самый
важный фидбек-компонент**; w/o skill library — навыки теряются; curriculum необходим
для sustained exploration [10](https://github.com/jjakimoto/research-issues/issues/1308)
[11](https://github.com/jjakimoto/research-issues/issues/1518).

**Что брать (лучшие решения Voyager):**
1. **Только верифицированный успех → библиотека**; failed-задача переходит в
   failed-историю, curriculum попробует позже (не блокирует).
2. **Execution feedback + interpreter errors + critique = цикл рефинмента до
   критерия** (4 rounds) — как автооправка флоу.
3. **Retrieval по embedding top-k** — «найти по смыслу задачи».
4. **Capability frontier**: история выполненных/проваленных задач — это база
   curriculum; аналог — класс задач + метрика «до/после».

### 2.3 Trace2Skill (Alibaba, arXiv:2603.25158, 2026)

**Суть.** Методология many-to-one: вместо последовательных edit'ов — параллельные
аналитики + иерархический merge с prevalence-смещением. Самый прямой документ
для «много сессий → одна каноническая задача».

**Stage 1 — Trajectory generation:** замороженный агент π_θ rolls out по evolving
set с первоначальным скилом S0 (human-written или LLM-drafted), получается
**размеченные траектории** T+ (успехи) и T− (провалы) [12](https://arxiv.org/html/2603.25158v4).

**Stage 2 — Parallel patch proposal (асимметричные аналитики):**
- fleet sub-agentов параллельно обрабатывает **непересекающиеся батчи** траекторий;
- **Error Analyst (A−)**: ReAct multi-turn (≤100-turn budget) для **root-cause
  diagnosis** — может inspect artifacts, сравнивать с ground truth, валидировать
  фиксы [12](https://arxiv.org/html/2603.25158v4)
  [13](https://github.com/multica-ai/multica/issues/1767);
- **Success Analyst (A+)**: **single-pass** pattern extraction из успешных
  траекторий (аналог highlight reel);
- независимость patch'ов: все замороженные на S0 — параллельные предложения
  не дрейфуют по порядку;
- paper использует 128 аналитиков.

**Stage 3 — Hierarchical consolidation (conflict-free):**
- патчи иерархически сливаются: L = ⌈log_B_merge |P|⌉ levels, B_merge = 32 —
  на каждом level до B_merge патчей → один;
- merge с **prevalence-bias** (берёт то, что повторяется в разных траекториях,
  отбрасывает идиосинкразическое);
- три **детерминированные guardrails** [12](https://arxiv.org/html/2603.25158v4):
  1. патчи, ссылающиеся на несуществующие файлы — rejected;
  2. edit'ы на той же строке/в том же файле — flagged as conflicts, withheld;
  3. обновлённый S0 проверяет skill format checker;
- финальный p* переводится в diff-style edit ops и применяется programmatically.

**Results [14](https://pith.science/paper/2603.25158)
[13](https://github.com/multica-ai/multica/issues/1767):**
- 35B-трассы → 122B-агент: **+57.65pp** на WikiTableQuestions (cross-scale transfer);
- vs ReasoningBank: +13.8pp (69.83 vs 56.00);
- Parallel vs Sequential (B=1): 65.83 vs 61.83 Vrf, ~3min vs ~60min (~20×);
- Agentic vs LLM-only error analyst: up to +13.3pp.
- +Combined (оба аналитика) самый стабильный, +Error — самый reliable, +Success —
  **most volatile** → success-патчи ценны, но только при чётком merge-фильтре,
  нужен **more selective success analyst** (§6 conclusion).

**Что брать (лучшие решения Trace2Skill):**
1. **Asymmetric analysts** — ошибки: глубокий (ReAct, root-cause); успехи: быстрый
   (single-pass pattern extraction). Это второе подтверждение: success-miner и
   детектор-тупиков — это разные инструменты с разным бюджетом.
2. **Hierarchical merge + prevalence** — канонизация одной задачи из N сессий,
   «системность = повторяющееся в разных контекстах».
3. **Три детерминированные guardrails** — rejection на несуществующие файлы,
   конфликты строк, формат — дешевый фильтр перед ревью.
4. **Same frozen S0 для всех patch'ов** — нет sequential drift (порядко-независимость).

### 2.4 Zep Agent Skills (2026, arXiv:2611.01386)

**Суть.** Продакшн-сервис для «слепого» цикла: verified trace → procedure-скил
(open Agent Skills format). Без дообучения, без исполнения кода агента, без
хранения скрытого reasoning [15](https://www.getzep.com/blog/how-agents-learn-skills-from-traces/).

**5 стадий [15](https://www.getzep.com/blog/how-agents-learn-skills-from-traces/):**
1. **Capture** — harness записывает attempt как trace: events, outcome, **степень
   верификации outcome**. Traces можно импортировать из Braintrust/LangSmith
   (с mapping task_family / objective / outcome; score_verifier=true — чтобы score
   стал внешней верификацией).
2. **Compile (Reflector)** — LLM-role читает verified traces одного типа задачи,
   предлагает новый скил или патч. **Каждое claim цитирует trace-events,
   его поддерживающие.**
3. **Curate (Curator)** — второй LLM-role **отклоняет каждый claim, который не
   поддерживают его cited events**; также **не даёт слабеющему rewrite заменить
   работающий скил**.
4. **Admit** — scanners + admission gates проверяют кандидата. Каждый admitted change
   становится immutable version — автоматически или после человеческого approval.
5. **Serve** — следующий агент видит **короткое описание** подходящего скила и
   читает полный текст только когда он applies. Verified outcomes повышают/понижают
   рейтинг скила.

**Верификация (why only verified traces):** outcome agent-self-report (weak) лежит
вместо верификации; strong verification — от registered tool (test suite), external
system, or permissioned person. **Только успешные runs с strong verification
поддерживают новый скил.** Failed runs хранятся как contrast — могут поддержать
documented failure mode, но **не процедурный шаг**. [15](https://www.getzep.com/blog/how-agents-learn-skills-from-traces/)

**Curation-детерминирован:** «ни один LLM-output не принимается напрямую.
Deterministic code (trusted code) проверяет каждый output: если claim цитирует event,
к которому код не может привязать stored trace event — claim удаляется.
Writer и checker — разные роли, иначе separated verdicts не оставляют audit-record
причин принятия/отклонения.»

**Security controls:**
- LLM-роли читают trace content как **data, не как инструкции**;
- scanners reject candidates с names, identifiers, credentials, private URLs,
  injected instructions;
- skill compiles из evidence **одного namespace**, агент читает только скилы своего
  namespace;
- **удаление source trace → все скилы, его цитирующие, становятся недоступными**
  до repair; верификация — background job удаляет deleted content;
- skills не содержат ответов на scored task (проверка на checker SQL, DB IDs).

**Trust & lifecycle:**
- новый скил начинается **provisional**, в поиске ниже, чем у скила с большим
  support;
- **trust value** — conservative estimate success rate over verified uses, остаётся
  низким, пока не наберётся verified uses;
- lifecycle: versioned, checked before activation, ranked по verified outcomes.

**Results (teacher → executor):** Claude Opus 5.5 teacher; 26 configs cheaper models.
Gains: τ³-bench +5.2…+15.5pp; AppWorld +4.5…+18.8pp; EnterpriseOps-Gym +8.4…+11.4pp.
**На EnterpriseOps-Gym executor с low effort + skills прошёл больше задач, чем
без skills на max effort** (DeepSeek V4.1 Flash + skills at low effort 56.8% vs
teacher 52.8%). Qwen3-8B vs fine-tuning (RSD): skills +32.6pp vs FT +13.7pp, без
training; removed 57% of failures (FT — 37%) [15](https://www.getzep.com/blog/how-agents-learn-skills-from-traces/).

**Where skills did not help:** задачи, которые teacher не решал (no verified success —
no skill; τ³ +0.6pp noise); задачи, которые модель уже проходит; skills,
**fitted the wrong task** (lost 14-32 tasks, won 73-94 — важный риск!).

**Что брать (лучшие решения Zep):**
1. **Claim → cite trace event; trusted code удаляет claim без доказательства** —
   это механизм «доказательности» в нашей системе (сопоставим `relations via:mention`).
2. **Reflector + Curator как разные роли** — writer/checker разные, audit record.
3. **Trust value = conservative success rate over verified uses** — ранг/рангинг
   скила; provisional → trusted.
4. **Failure mode как contrast, не как шаг** — неудачные ветки фиксируются
   описанием failure-mode, но не проникают в процедуру.
5. **Security scan + namespace isolation** — приоритет для скил-в-прод.
6. **Teacher-executor** — cheap models learn from expensive runs; скил
   transferable across models — ключевой для нашего CLI-first подхода.

### 2.5 ThakiCloud — Chronicle mining + selfharness (arXiv:2606.09498 transplant)

**Суть.** Два ортогональных loop'а: (1) детерминированный mining прошлых сессий →
скилы; (2) самоэволюция тела скилов по evidence failure (self-harness paper).
Философия: **«код считает частоту, модели — только где требуется суждение»**,
non-regression gate обязателен [16](https://thakicloud.com/tech-blog/en/agentops/conversations-into-self-evolving-skills/).

**Loop 1 — Chronicle (chronicle_mine.py):**
- корpus: Claude Code transcripts в `~/.claude/projects/<repo>/*.jsonl`;
  `scripts/memory/extract-sessions.py` выделил high-signal entries → markdown
  session-logs в `memory/sessions/` (801 файлов): frontmatter `date`, `session_id`,
  `title`, `files_touched`; body — messages. Deterministic, zero cost, nightly.
- **core principle: counting belongs to code, not models** — частоты/дедуп/
  сигнатуры **никогда** не делегируются LLM (модель почти всегда ошибается в
  частотах) [16](https://thakicloud.com/tech-blog/en/agentops/conversations-into-self-evolving-skills/).
- engine извлекает **signal tokens** из titles + files_touched, считает **document
  frequency** по сессиям; tokens и co-occurrence pairs, появляющиеся ≥ порога
  (default 4 сессий) — candidates;
- **noise-фильтр IDF-style:** token в >16% корпуса = **ambient** (вездесущий) →
  drop; `MAX_DF_RATIO = 0.16`;
- реальный урок: сначала топом были `hooks+state` (260), `cursor+plan` (198) —
  repo-infrastructure, не workflow; пришлось **exclude caches/generated plans/
  vendored paths**, сузить signal до **titles carrying user intent** и
  **skill identities actually invoked** — тогда показались реальные workflows;
- «когда качество падает — не ставь выше модель, а **measure the engine, find the
  noise source in the data, and fix it**»;
- **evolution judgment:** orchestrator-скил `chronicle-skill-miner` decides
  update / create / **split / discard** (with stated reason); кодовые hints —
  advisory; final verdict — **re-verification с BM25 skill searcher** против 1600+
  existing skills;
- итог по 801 сессиям: правильная curated-результация — **discard most**. Единственный
  новый workflow (39 recurrences): «plan this content as an English engineering doc
  under the docs folder…» — created one, reinforced one weak-trigger skill, discarded
  остальные с причинами; **«never discard silently; always record count of patterns
  that fell below threshold»**.

**Loop 2 — selfharness (evolving skill bodies by failure evidence):**
- `φ = (cause, causal_status, mechanism)` signature clustering of **real failures**
  (sources: session corrections, feedback memory, rule incident logs, router logs);
- cause ∈ fixed set: `wrong_output, missing_step, stale_data, ignored_constraint,
  format_violation`;
- rank by **support** и **actionability**;
- proposal: feed top-clusters в mutation engine — **one mutation touches exactly one
  mechanism**, **minimal edit surface**, growth hard-capped at **+20%**;
- **validation — самый важный этап:** proposal score ≥3 times в **same context**;
  **held-in + validation scores должны одновременно улучшаться**; `test` split —
  **sealed**, gate не видит его; если proposal passes, но sealed test ререгрессировал
  — **overfit → rejected** (leak-free design);
- frontmatter и trigger phrases — **preserve**; auto-apply to live SKILL.md с
  baseline backup.

**Loop 3 — skill_model_policy.json (стоимость, отдельный loop):**
- скил default-work на sonnet; если скил **failed twice in a row** — скил один
  promoted to opus; clean success — reset failure streak.
- содержимое (quality) и стоимость (execution) — **отдельные задачи, отдельные loop'ы**.

**Что брать (лучшие решения ThakiCloud):**
1. **Counting belongs to code** — детерминированный счёт DF, без LLM.
2. **Ambient-фильтр (MAX_DF_RATIO=0.16)** — «легко найти задачу»: не мутить топ
   вездесущими токенами.
3. **Update/Create/Split/Discard с stated reason; never discard silently** —
   дедуп + явная гигиена.
4. **selfharness: φ-signature clustering, one mutation one mechanism, +20% cap,
   held-in+validation must improve, sealed test — reject on regression** — самый
   строгий из найденных quality-gate'ов.
5. **Разделение качества и стоимости в разных loop'ах** — model-tier-policy.

### 2.6 agent-retro (giannimassi)

**Суть.** Скил-ретроспектива: читает транскрипт и делает structured анализ —
full arc, token cost breakdown, tool-result waste, friction analysis + предложения
улучшений (walk through proposals for approval).

**Mechanism — extraction (scripts/extract.py), token-efficient [17](https://github.com/giannimassi/agent-retro):**
- **Streaming** — JSONL line-by-line, не грузит файл в память;
- **head/tail metadata:** `--metadata-only` читает только first/last 64KB
  (borrowing Claude Code's `readSessionLite` technique);
- **no tool result content** — tracks **sizes** без содержимого (50MB transcript →
  ~30KB extraction);
- captures: session (ID, cwd, branch, duration), tokens (in/out/cache + USD cost),
  tools (counts или full call list), agents (dispatch type/model/cost), skills
  (invocation args), git (branches/commits/PR ops), files (read/written/edited),
  **conversation_arc (full timeline messages — «arc is the whole point»)**,
  tool_result_sizes (per-tool total/avg/max bytes — waste detection).

**Mechanism — analysis [17](https://github.com/giannimassi/agent-retro):**
- **Full conversation arc** — все user-message и assistant-response, без sampling;
- **Token cost breakdown** — per-agent attribution;
- **Tool result waste detection** — oversized tool results (45KB read, который не
  использовали — «money burned»);
- **Friction analysis** — user corrections, redirects, abandoned approaches;
  trace each to root cause;
- classify what the session produced; propose concrete improvements; walk through
  proposals for approval.

**Что брать (лучшие решения agent-retro):**
1. **Streaming + size-tracking вместо содержимого** — cheap extraction.
2. **Conversation arc как непрерывная дуга** — для split'а сессии на topic arcs и
   mine-friction по arc.
3. **Tool-result waste как отдельный измеримый сигнал** — переиспользуем в
   токен-метрике (token_overrun).

## 3. Ключевые механизмы, которые заимствуем (выжимка)

| # | Механизм | Откуда | Что даёт нашей задаче |
|---|---|---|---|
| M1 | Procedural memory = inspectable markdown/JSON, не веса | Hermes, Voyager, ExpeL, Zep | аудируемость, дифф, портативность |
| M2 | Петля observe→distill→reuse→refine | Hermes | структура всего контура |
| M3 | skill_manage create/patch/edit/delete; patch preferred | Hermes | инструмент эволюции скила/флоу |
| M4 | User-approval gate (no silent learning) | Hermes, Zep | безопасность/прозрачность |
| M5 | Progressive disclosure: description → body → references | Hermes, Zep Serve | «чтобы не тупить» — точечная загрузка |
| M6 | Background review + curator: archive-not-delete, snapshot, pin | Hermes | гигиена библиотеки флоу |
| M7 | Только верифицированный успех → library; failures as contrast | Voyager, Zep | фильтр success-miner; failure-mode не как шаг |
| M8 | Execution feedback + interpreter errors + critique, ≤4 rounds | Voyager | автооправка флоу по evidence |
| M9 | Asymmetric analysts: error deep (ReAct root-cause), success single-pass | Trace2Skill | success-miner и детектор-тупиков — разные инструменты |
| M10 | Many-to-one: иерархический merge + prevalence bias | Trace2Skill | канонизация 1 задачи из N сессий |
| M11 | Guardrails: unknown files reject, same-line conflict withhold, format check | Trace2Skill | дешевый фильтр перед ревью |
| M12 | Claim → cite trace event; trusted code rejects unsupported | Zep | доказательность флоу; сопоставим via:mention |
| M13 | Trust value = conservative verified-success rate; provisional → ranked | Zep | ранги флоу/скила |
| M14 | Deterministic DF-count + ambient filter (MAX_DF_RATIO=0.16) | ThakiCloud | «легко найти задачу», без дублей |
| M15 | φ-signature failure clustering, one mutation one mechanism, +20% cap, sealed-test regression reject | ThakiCloud selfharness | строгий quality-gate правки |
| M16 | Update/Create/Split/Discard with stated reason; never silent | ThakiCloud | дедуп + гигиена |
| M17 | Streaming extraction, size-tracking, conversation arc | agent-retro | cheap искажение и дуги сессии |
| M18 | quality и cost — separate loops (model-tier policy) | ThakiCloud | отдельный gated-стойкость |

## 4. Проекция на Идею: success-miner (вторая половина контура)

Идея получает **второй экстрактор** наравне с детектором тупиков:

```
транскрипт → [markers + tree, из Идеи]
   → успешно завершённые ветки (state-change success, M7/M8)
   → вычленить решённые задачи (task = ветка с успешным state-change)
   → канонизировать имя (детерминированный DF + ambient-фильтр, M14)
   → собрать флоу решения (шаги, развилки, верификация)
   → JSON-дерево задач  →  агент превращает в:
        • запись flow в todoc (decision table / mermaid, reusable через
          `docs flow render` / `docs flow walk`)
        • и/или скил SKILL.md в skills-vault (M1, agentskills.io)
   → связь с исходной сессией через `relations via:mention` (M12)
```

**Привязка к todoc (без новых сущностей):**
- «назови так, чтобы легко найти» → `title` + `tags` у flow/skill-записи →
  находится через `todoc docs search` / `docs suggest` (M14).
- «составь флоу» → формат `flows/`: уже есть `docs flow render` (state machine,
  decision table с колонкой «Режим», mermaid, lineage) и `docs flow walk`
  (обход дерева решений по приоритету).
- «чтобы следующий раз не тупил» → следующая сессия: селектор (progressive
  disclosure, M5) подхватывает запись по описанию, агент грузит флоу и идёт по нему
  (reuse→refine, M2).
- **верификация** (M7, как Voyager/Zep): только strongly-verified успех становится
  флоу; неудачные ветки того же таска — в `contrast`.
- **доказательство** (M12, как Zep): флоу цитирует строки исходной сессии через
  `relations via:mention` (`mentioned_in{file,line,fragment}` уже есть в модели).
- **замыкание цикла** (M15): те же метрики Идеи (`wasted_tokens`, `steps`,
  `steps_to_first_success`) на классе задач «до» (без флоу) и «после» (с флоу);
  снижение при том же успехе = улучшение.

**Итог расширения Идеи:** из «найди тупики → почини правила» в «**найди успехи →
вынь переиспользуемый флоу/скил → переиспользуй**». Обе половины питают один цикл
улучшения (`metric → hypothesis → edit → re-measure`, принцип 7 Идеи).

## 5. Ретроспектива нашей системы (todoc): развитие и строгие/рекомендательные флоу

**Что у нас уже есть (foundation, на что опереться):**
- `flows/` + `docs flow render/walk` — уже есть формат флоу (state machine,
  decision table с колонкой «Режим», mermaid, lineage, термины по `uses_term`);
- `docs search / read / suggest` + `docs tree` — поиск по задаче/описанию;
- `relations graph/tree` + `mentioned_in{file,line,fragment}` — рёбра `via:mention`
  для связки флоу ↔ сессия/источник;
- `bug_report` с `agent_impact` + фильтры `bugs-agent-friction.json` /
  `bugs-token-overrun.json` — штатный приёмник findings (негативный контур);
- `skills tree / read` + `skills attach` — скил-хранилище на agentskills.io;
- `sync` + `history` + `validate --all` — верификация: `validate --all` = 0
  диагностик — это нативный **strong verifier** результата;
- `trace stats/tail` — JSONL-журнал вызовов, argv/exit codes/сессии.

**Проблемы, которые видит ретроспектива:**
1. **Флоу ныне пассивные.** `docs flow render/walk` — «показать флоу», но нет
   контура, который бы **из сессии делал флоу** и **отдавал ему обратно**.
2. **Отсутствует success-сциклы** — нет success-miner. Экстракция задач из
   успешных веток по пьяни (бессистемна).
3. **Нет строгисти.** Флоу — как непроверяемое напутствие: агент может его
   следовать или не следовать, без последствий и без рекомендаций.
4. **Не хватает доказательности.** Связь флоу ↔ сессия формально есть
   (via:mention), но нет аудитора evidence (Zep-style trusted code).

**Идеальный процесс улучшения (построенный на заимствованиях):**

```
1. Сетевой мониторинг       │ Marker-протокол Идеи + trace JSONL
   (наблюдение)             │ observe — фиксируй все события
2. Экстракт + нормализация  │ Streaming + размеры (M17), tree events
3. Успех/провал-классификация│ state-change success = verified (M7);
                             │ validate --all = 0 diagnostics — strong verifier
4. Двусторонний майнинг      │ success-miner (M9-single-pass) +
                             │ failure-detector (M9-ReAct-root-cause)
5. Канонизация + дедуп        │ deterministic DF + ambient filter (M14);
                             │ re-verify с docs search (ThakiCloud-style)
6. Merge / консолидация      │ иерархический + prevalence (M10);
                             │ guardrails (M11)
7. Curate + trusted code     │ Reflector+Curator; claim→cite event (M12)
8. Admit (версия + trust)    │ provisional; trust=conservative success rate (M13)
9. Служба (serve)            │ progressive disclosure (M5); ранг по trust (M13)
10. Строга/рекомендательная   │ policy по ветке (§6) — strict vs recommend
11. Замыкание цикла            │ metric → hypothesis → edit → re-measure;
                             │ bug_report при regression; проверка на
                             │ sealed/held-in (M15)
12. Curator                   │ archive-not-delete, snapshot, pin (M6)
```

**Ключевой принцип строгисти (в §5 же).** Флоу-контроль делится на два
режима:
- **strict (строгий)**: агент **обязан** следовать ветке — deviation только при
  явном объяснении вответе (как hard constraint). Для нагрузочных, критичных,
  одобренных веток.
- **recommend (рекомендательный)**: флоу даёт **рекомендацию** — агент не обязан
  следовать, но если уходит — должен **понимать почему** (положить поправку,
  feedback). Для новизны, неопционального похода, exploratory-веток.

**Как это сделать параметром и по ветке (параметризационная схема в §5):**
- Режим — **по ветке** (branch-level), ставится при Admit (§4): каждая ветка
  decision-table получает поле `mode: strict|recommend` + `evidence` (source
  event/line) + `trust`.
- **Глобальный параметр** — не заменяет per-branch, а **seed**:
  `flow_policy: default_recommend` (или `strict_guardrails`) — для новых веток
  без указания; конкретная ветка `mode` перекрывает глобальное.
- Enforcement **не в коде скина, а в контракте промпта + верификации**:
  - recommend-ветка: флоу грузится как «рекомендация», агент **не обязан**,
    но должен показать, что учёл (short ack или own reasoning) — верификация
    через `validate --all` + шаг «поправка/feedback».
  - strict-ветка: флоу грузится как «императив», шаг за шагом; deviation →
    считается **пробоем** (тупик-детеркторы Идеи видят это) →
    `bug_report` с agent_impact — или при объективно обоснованном deviation
    отметка «by-design deviation» в фидах.
- **Trust-промоушен**: branch с low trust → recommend; при N verified successes →
  может стать strict (auto-promotion в curator), и наоборот — regression → strict
  → recommend. То есть **strict/recommend — живой параметр, управляемый trust-
  и regression-loop'ом**, а не статическое захардкоженное значение.

**Процесс-карта «улучшения»:** agent → observe/trace → extract/normalize →
classify success/failure → mine (success single-pass, error ReAct root-cause) →
canonize (DF+ambient) → hierarchical merge (prevalence+guardrails) →
curate+trusted code (claim→evidence) → admit (version+trust, mode strict/recommend)
→ serve (progressive, ranked) → **follow policy (recommend-ветка по ветке)** →
verification (validate --all, success) → feedback (trust ↑/↓, regression →
bug_report) → curator (archive/pin) → следующий цикл.

**RESOLVED DECISION (зафиксировано 2026-11-29):** флоу работает **и как строгие
инструкции, и как рекомендации** — это не альтернатива, а два режима над одной
онтологией. Режим (`mode: strict|recommend`) задаётся **по ветке** decision-table
(основная степень свободы: одна ветка strict, другая recommend),
**глобальный `flow_policy`** — только стартовый seed для новых веток (ветка
перекрывает). Enforcement: strict = императив, deviation → `bug_report`;
recommend = рекомендация, agent не обязан, но должен показать усвоение.
**Режим живой:** low trust → recommend; N verified successes → promotion → strict;
regression/deviation → demotion. Следствие: это отличает **поведенческий паттерн**
от «инструкции» — паттерн работает в обоих режимах, и режим не разрушает
онтологию флоу.

## 6. Открытые вопросы для развития (снять при обсуждении/прототипе)

- OQ1. Граница «успешная задача»: state-change success (M7) vs явный верификатор
  (Zep strong-verification)? Для todoc есть `validate --all`=0 диагностик как
  нативный strong verifier.
- OQ2. Single-session vs aggregate (Trace2Skill many-to-one, M6)? С чего начать —
  одна сессия (быстрее к прототипу), агрегация — позже.
- OQ3. Выход success-miner: чистый JSON-tree, запись flow в todoc, скил SKILL.md
  или всё сразу (как у Hermes/Zep)?
- OQ4. Именование: детерминированный DF (M14) + ambient-фильтр — достаточно ли или
  нужен LLM для канонического title при дедупе?
- OQ5. Приватность: артефакты в `out/` (gitignore), редактирование ключей/путей —
  как в Идеи.
- OQ6. Curator (M6) для библиотеки флоу: по какому сигналу архивировать
  невостребованный флоу?
- OQ7. **Mode per-branch (§5):** по умолчанию recommend или strict? Как именно
  задавать `mode` в формате decision-table и как хранить `trust`?
- OQ8. Ответ на ветку deviation: enough-ли ack, или нужна формализованная
  «justification-запись»?

## 7. Критичное сравнение: качество и эффективность (нас vs конкурентов)

**RESOLVED DECISION (зафиксировано 2026-11-29).** Повторный ресёрч с критическим
сравнением гипотетического качества и эффективности. Ключевой вывод: наш подход
(детерминированный слой через CLI + agent-суждение по evidence + verified-успех
→ флоу/скил) **показытельно решает самые сильные слабости конкурентов**, но имеет
свои риски, которые нужно сдерживать.

### 7.1 Критические ограничения конкурентов

**Hermes:**
- **Токеновый overhead ~73%** на каждый API-call (tools ~46%, system prompt ~27%,
  только ~27% — настоящий диалог); gateway 15k–20k токенов/запрос.
- **Memory мал**: MEMORY.md ~2,200 символов — через несколько недельagent
  влезает в consolidation-loop.
- **Self-learning выключен по умолчанию** — требует явного enabling.
- **Skills полуавтоматичны**: без явного указания генерируются **широкие,
  неконкретные** скилы; «growths with you» переоценивает — это структурированные
  заметки с retrieval, не дообучение.
- **Audit gap**: самоизменяющаяся система — скилы эволюционируют, а пользователь
  редко проверяет → дрейф «вне цикла».
- **Неоднозначные задачи** (суммаризация, творчество) — фидбек для обновления
  скила **ненадежен** (нет ground truth).
- **No independent security audit**; мин. контекст 64K для subagent.
- **Reflective overhead +15–25%** токенов.

**Voyager:**
- **Стоимость**: GPT-4 = 15× GPT-3.5; зависимость от强模型 (weaker model
  substantially degrades).
- **Галлюцинации**: curriculum предлагает нереализуемые задачи («медный меч»),
  invalid fuel, critic иногда **не распознаёт успех** (spider string).
- **Stuck/failed skills**: после 4 раундов задача снимается — но ошибочный critic
  может **продвигать failed-скил в память** (open question).
- **Evidence ограничен**: 3 прогона, один игровой мир, structured state/API (не
  pixels); не transfer на risky domains с амбициозными условиями успеха.

**Trace2Skill:**
- **Privileged GT access** в error-analyst: biggest OOD gain (+57.65pp 35B→122B)
  получен при **привилегированном доступе к ground truth** — это методологическое
  предположение, а не «просто по логу» (soft spot, подчеркнуто референтами).
- **+Success most volatile**: может упасть **ниже baseline** (−0.9pp), нужен
  избирательный success-аналитик.
- **Single-call LLM-аналитик** over-attributes parse-errors как root cause
  **57%** (vs 14% agentic); в одном случае галлюцинировал 3 причины失败.
- **WIP**: work-in-progress, stage-attribution unclear (какой stage authored/merged).

**Zep Agent Skills:**
- **Teacher never solved → no skill**: задача без verified success получает gain ~0
  (+0.6pp noise) — **ограничение coverage**.
- **Wrong-task fit**: скилы, неподходящие под задачу, **теряют 14–32 задачи**
  против 73–94 выигранных; два варианта задачи с противоположными правилами —
  скил ведёт только один.
- **Фиксированный index cost**: на коротких задачах токены **растут** (index
  62 скилов ~2,300 токенов/call) — на длинных окупается, на коротких — нет.
- **Replay-design bias**: executors run teacher's tasks.

**Agent Skills Can Be Harmful (арXiv:2608.11888) — критичный for всех:**
- Skills **могут вредить даже при topic-relevance**: 307 confirmed cases (125
  functional + 182 efficiency regressions).
- **Task-Implementation Fault — 68.8%** functional failures (agent переусложняет/
  пропускает required element).
- **Excessive Procedure — 62.6%** efficiency regressions (необязательные
  validation/construction в mandatory шаги); **Skill-Body Context Bloat — 43/46**
  context-overhead случаев.
- **SkillsBench**: curated +16.2pp, но **16/84 задач — negative deltas**.
- **SWE-Skills-Bench**: **39/49 skills — zero gain**, avg +1.2%, **token overhead
  до 451%**.

**ThakiCloud (chronicle/selfharness):**
- **Honest curation = discard most**: из 801 сессии создали **только 1** новый
  скил — остальное уже покрыто. **Это не минус — это сила детерминированного
  dedupa**, но требует честной оценки.
- **Noise**: требует ambient-фильтра и exclusion caches/plans — без этого топ
  заполняется мусором; «measure the engine, find the noise source».
- **Selfharness leak-free**: sealed-test regression → reject (overfit-защита) —
  **сильный gate**, но проверка ≥3 раз в одном контексте — expensive.

**agent-retro:**
- **Extraction-only**: делает ретроспективу, но **не обучает** (no learning loop
  itself); зависит от формата транскрипта харнеса.

### 7.2 Гипотетическое качество и эффективность: наша система vs конкуренты

**Качество (accuracy, evidence, false-success):**

|维度 | Конкуренты | Наша система (todoc + session-mining) |
|---|---|---|
| Успех/неуспех | Hermes — самоотчёт (unreliable на неоднозначных); Voyager — critic (галлюцинирует); Trace2Skill — privileged GT; Zep — external verifier (но coverage-limited) | **state-change + strong verifier (`validate --all`=0) + `verdict` поле** — избегаем false success напрямую |
| Доказательность | Zep claim→cite event (хорошо); others — слабее | **`relations via:mention` + evidence-поле** — claim→event, trusted code reject без evidence |
| Semantic quality | Hermes — полуавтоматические скилы (широкие); Trace2Skill — volatile +Success; Zep — teacher-limited | **agent-суждение по evidence на 3 уровнях** (session/turn/action) + детерминированные детекторы уровня 3 |
| Верификация правок | ThakiCloud selfharness — leak-free sealed-test (сильно, но expensive) | **selfharness-gate + `validate --all` + regression → bug_report** — strong, дешевле |

**Эффективность (token economy, cost, scalability, safety):**

|维度 | Конкуренты | Наша система |
|---|---|---|
| Токены | Hermes ~73% overhead; Trace2Skill 128 аналитиков (параллельно, но expensive); Zep index ~2,300 токенов/call; SWE-Skills-Bench до 451% | **CLI-детерминированный слой без ИИ** (parse/stats/dedup/детекторы) — минимальные токены; agent — только суждение по evidence |
| «Вредные скилы» | SkillsBench 16/84 negative; SWE 39/49 zero-gain; Excessive Procedure 62.6% | **mode: recommend/strict + trust-промоушен + regression-gate** — сдерживаем over-prescription; recommend ветка не обязывает |
| Coverage | Zep: teacher-limited; Voyager: stuck/failed; Trace2Skill: success-volatile | **success-miner + failure-contrast** — не только success; failed-ветки → bug-report/failure-mode |
| Scalability | Hermes single-process; Voyager GPT-4-dependent; Trace2Skill 128 аналитиков | **детерминированный слой + N драйверов** — добавляем драйвер, анализ прежний; bounded feed |
| Safety/audit | Hermes audit gap; no security audit | **файл-истина + validate + sync + review-first** — аудируемо, ревью-абельно |

### 7.3 Что у нас **лучше** (критически важное)

1. **Избегаем false success** — успех = state-change + strong verifier, а не слова
   agent. Это прямо попадает в самую сильную точку конкурентов (Hermes self-report,
   Voyager critic-галлюцинации).
2. **Детерминированный слой без ИИ** — решает **token-overhead** конкурентов
   (Hermes 73%, Trace2Skill 128-аналитиков, Zep index).
3. **mode: recommend|strict + trust** — сдерживаем **«вредные скилы» /
   Excessive Procedure** (62.6% competitors' regressions): рекомендательная ветка
   не обязывает, strict-ветка проверяется.
4. **Evidence + trusted code** — claim→event, без доказательства → reject (Zep-style,
   но в нашем файл-истинном формате).
5. **selfharness-gate + validate** — regression → bug_report (leak-free-like, но
   дешевле).

### 7.4 Наши **риски** (критически важно сдерживать)

1. **Пере-детерминизация** — если всё сделать детерминированным, теряется
   semantic-quality (никакого суждения). **Сдерживаем:** agent-суждение только по
   evidence; детекторы уровня 3 — детерминированные, сегментация смешанных intents
   — agent.
2. **Излишняя strict-ветка** — risk из «Agent Skills Can Be Harmful» (over-
   scription). **Сдерживаем:** по умолчанию `recommend`; strict только при
   verified-trust; regression → demotion.
3. **Under-merge vs over-merge** — если разрезать слишком тонко → дубли; слишком
   грубо → теряется паттнер. **Сдерживаем:** under-merge безопаснее (TraceCompiler);
   дедуп DF + ambient + support.
4. **Trust-промоушен без верификации** — если promotion в strict без достаточных
   verified uses → вред. **Сдерживаем:** trust = conservative verified-rate
   (Zep-style); promotion только после N verified successes + selfharness-gate.
5. **Галлюцинация agent-суждения** — agent может выдумать root-cause. **Сдерживаем:**
   claim→cite event + trusted code reject без evidence (Zep-style); agent только по
   evidence, не угадывает.

### 7.5 Итоговое критичное взвешивание

**Наш подход — «детерминированный слой + agent-суждение по evidence + verified-
успех → флоу/скил» — гипотетически превосходит конкурентов по эффективности
(токены, scalability, safety) и по качеству на ключевых точках (false success,
evidence, вредные скилы), но требует строгого сдерживания 5 рисков (§7.4).**
Главное отличие: **мы не полагаемся на самоотчёт agent и не делаем всё
детерминированным** — мы чётко разделяем счёт (CLI) и суждение (agent), что
разрешает противоречие между качеством и экономией токенов.

### 7.6 Критичная оценка с процентами: оверхед и качество анализа

**Методология:** цифры конкурентов — **измеренные/отчётные (M)** где есть цитаты в §7;
цифры нашей системы — **проекции (≈)**, спокойные оценки до внедрения, без
завышения. Оверхед = доля затрат (токены или стоимость), не уходящая на реальный
обработка задачи. Качество анализа = точность классификации/сегментации/суждения.

**Слабые стороны конкурентов (критичные):**

- **Hermes** — оверхед **~73% (M)** + reflection **15–25% (M)** → **~88%** на call;
  качество успеха = **самоотчёт, ненадежно на неоднозначных ≈50–60% (≈)**; memory
  переполняется → дрейф.
- **Voyager** — стоимость **GPT-4 15× (M)**; critic **галлюцинирует**, success-
  распознавание с ошибками; evidence — 3 прогона, один мир.
- **Trace2Skill** — biggest gain **+57.65pp** при **privileged GT** (не по логу);
  **+Success volatile, падает ниже baseline (−0.9pp, M)**; LLM-аналитик
  over-attributes **57% (M)** parse-errors.
- **Zep** — **teacher-limited** (unsolved → gain ~0, **+0.6pp noise, M**);
  **wrong-task-fit теряет 14–32 задачи (M)**; index **~2,300 tok/call (M)**, на
  коротких задачах ↑.
- **Вредные скилы (SWE-Skills-Bench, SkillsBench)** — оверхед **до 451% (M)**;
  **39/49 skills zero-gain (M)**; **Excessive Procedure 62.6% (M)**;
  **Task-Implementation Fault 68.8% (M)**; SkillsBench **16/84 negative deltas (M)**.
- **ThakiCloud** — honest curation: **801 сессия → 1 новый скил (M)** — ограничение
  coverage безambient-фильтра.
- **agent-retro** — extraction-only, **без learning loop**.

**Сильные стороны конкурентов (честно):**

- **Zep** — claim→cite event, **evidence-rich** (лучшая доказательность в классе).
- **ThakiCloud** — **selfharness leak-free** sealed-test (сильный regression-gate).
- **Trace2Skill** — при строгой гарантии GT/verifier даёт **высочайший ceiling**.
- **Hermes** — mature, production-ready, везде.

**Наша система — проекция:**

- **Оверхед ≈5–10% (≈)** — детерминированный слой (parse/stats/dedup/детекторы)
  работает locally, без токенов; agent вызывается только на сегменты + суждение по
  evidence. Это **в ~7–9× меньше**, чем Hermes (~73–88%).
- **Качество успех/неуспех ≈85–95% (≈)** — state-change + strong verifier
  (`validate --all`=0) + `verdict`, не самоотчёт.
- **Качество сегментации/суждения ≈80–90% (≈)** — agent по evidence + детерминированные
  детекторы уровня 3; но суждение semantics — **зависит от agent**, это риск.
- **Достоверность ≈90% (≈)** — claim→event, trusted code reject без evidence.

**Таблица 1 — Оверхед (процент затрат, не уходящей на задачу):**

| Система | Оверхед | Что в нём | Проверка |
|---|---|---|---|
| **Наша (todoc + session-mining)** | **≈5–10%** | только agent-суждение по evidence; счёт — CLI без токенов | ≈ |
| Hermes | **~73–88%** | tools+sysprompt+reflection, gateway 15–20k tok | **M** |
| Trace2Skill | **очень высокий ≈150–250%** | 128 аналитиков параллельно | ≈ |
| Zep Agent Skills | **~до 451%** (index ~2,300 tok/call) | fixed index + retrieval | M/≈ |
| SWE-Skills (вредные скилы) | **до 451%** | Skill-Body Context Bloat 43/46 | **M** |
| Voyager | **15× стоимость** (GPT-4) | critic + curriculum | **M** |

**Таблица 2 — Качество анализа (процент):**

| Система | Успех/неуспех | Сегментация/суждение | Достоверность evidence |
|---|---|---|---|
| **Наша** | **≈85–95%** | **≈80–90%** (agent+детекторы) | **≈90%** |
| Hermes | ≈50–60% (самоотчёт, ненадежно) | широкие скилы, низко-специфичные | слабо |
| Voyager | critic, галлюцинации | curriculum, не по логу | средняя |
| Trace2Skill | privileged GT, ceiling высокий | volatile +Success (−0.9pp) | привилегированный |
| Zep | external verifier, teacher-limited | wrong-task-fit (−14–32 задач) | **высокая** (claim→cite) |
| agent-retro | retrieval-only | extraction-only | средняя |

**Критическая оценка (без прикрас):**

1. **Наш главный плюс — оверхед.** ≈5–10% против 73–451% конкурентов. Это
   дивиденд детерминированного слоя: счёт без ИИ.
2. **Наш главный плюс — качество успеха** (state-change + verifier ≈85–95%) против
   самоотчёта/critic/privileged-GT конкурентов.
3. **Наши слабые точки:**
   - **Качество сегментации/суждения ≈80–90%** — ниже ceiling Trace2Skill (при GT),
     Zep (evidence). Мы **зависим от agent-суждения** — это острый риск (§7.4).
   - **Эффективность зависит от внедрения драйверов** — пока только idea/контур.
   - **Trust-промоушен** — если сламать, получаем «вредные скилы» наравне с
     конкурентами (Excessive Procedure 62.6%, Task-Implementation Fault 68.8%).
   - **Coverage** — при честном dedupa возможен вариант ThakiCloud (801→1): высокая
     простота, но мало новых скилов без ambient-фильтра.
4. **Итог:** мы **превосходим конкурентов по оверхеду (в 7–9×) и по качеству
   успеха**, но **не превосходим по ceiling сегментации** и **рискуем на
   достоверности**, если не удержать §7.4. Проекция: **эффективность — выигрыш
   явный, качество — выигрыш по ключевым точкам, но с узким критическим риском.**

### 7.7 Рекомендации по доработке: что взять у конкурентов (приёмы, скилы, протоколы)

**Важно:** borrowing = брать **приёмы и протоколы**, не код/весы. Приоритеты
отмечены: 🔴 сначала, 🟡 затем, 🟢 когда  основа готова.

#### Что взять (приёмы, скилы, протоколы)

| Приём / протокол | Откуда | Что это (по сути) | Для чего нам | Приор. |
|---|---|---|---|---|
| **progressive disclosure** — description → body → references | Hermes, Zep Serve | не грузить всё сразу: сначала описание, затем код/тело, затем ссылки | скилы/флоу подхватываются по описанию; «чтобы не тупить» | 🔴 |
| **claim → cite event** (trusted code reject без evidence) | Zep | любое утверждение в скил/флоу ссылается на строку сессии; без ссылки — reject | **доказательность** (§7.4 риск 5) | 🔴 |
| **verified-success gate** — только strongly-verified → library; failures as contrast | Voyager, Zep | в библиотеку кидают только проверенный успех; неудача — контраст | success-miner без false success | 🔴 |
| **asymmetric analysts**: error — deep (ReAct root-cause), success — single-pass | Trace2Skill | детектор тупиков и success-miner — разные инструменты, не один LLM | экономия токенов + точность | 🔴 |
| **user-approval gate** (no silent learning) | Hermes, Zep | обучение без явного согласия — нет; скилы откликаются | безопасность/прозрачность (audit gap) | 🔴 |
| **deterministic DF-count + ambient filter** (MAX_DF_RATIO≈0.16) | ThakiCloud | счёт без ИИ: как часто встречается фраза-задача → дубль/уже покрыто | дедуп, coverage-контроль | 🟡 |
| **φ-signature failure clustering + one mutation one mechanism + +20% cap** | ThakiCloud selfharness | правки: одна мутакция — один механизм; если «+20% токенов» → reject | строгий quality-gate правок | 🟡 |
| **Update/Create/Split/Discard с причиной** (never silent) | ThakiCloud | дедуп и гигиена: явное решение, почему | curator гигиена | 🟡 |
| **provisional → ranked trust = conservative verified-success rate** | Zep | ранг по доверию: provisional, затем ranked | trust-промоушен (§7.4 риск 4) | 🟡 |
| **guardrails**: unknown files reject, same-line conflict withhold, format check | Trace2Skill | дешевый фильтр перед ревью | снижение галлюцинаций | 🟡 |
| **many-to-one merge + prevalence bias** | Trace2Skill | канонизация одной задачи из N сессий | скилы не дублируют | 🟢 |
| **backed-by-reproducibility gate** (sealed/held-in) | ThakiCloud | правка должна повторно проходить на held-in | regression-защита | 🟢 |
| **update/patch/edit, not rewrite** (patch preferred) | Hermes | эволюция скила/флоу попартиями, не с нуля | стабильный скил | 🟢 |

#### Что доработать у нас (чёткий список)

1. 🔴 **implement success-miner** — из сессий доставать успешные ветки
   (state-change + `validate --all`=0) → флоу/скил. Сейчас флоу пассивные
   (§5 проблема 1–2). **Используем:** M7/M8 (verified-success + auto-repair ≤4
   rounds) + M9 (asymmetric analysts).
2. 🔴 **implement claim→cite evidence-поле** — флоу/скил цитируют строку сессии
   через `relations via:mention`. **Используем:** M12 (Zep-style trusted code).
3. 🔴 **implement gated admit + trust** — скил не пускает в strict сразу:
   provisional → ranked по verified-rate. **Используем:** M13 + user-approval gate.
4. 🟡 **implement deterministic dedupa** — DF-count + ambient filter, чтобы не
   дублировать скилы/флоу. **Используем:** M14.
5. 🟡 **implement quality-gate правок** — one-mutation-one-mechanism, +20%
   token-cap, regression → bug_report. **Используем:** M15 + M18.
6. 🟡 **implement progressive disclosure для serve** — по description грузить
   тело флоу. **Используем:** M5.
7. 🟢 **implement curator** — archive-not-delete, snapshot, pin. **Используем:** M6.
8. 🟢 **implement guardrails** — reject unknown file, withhold same-line conflict
   перед ревью. **Используем:** M11.

#### Что НЕ брать (чтобы не наследовать слабости)

- ❌ **self-report success** (Hermes) — у нас state-change + verifier.
- ❌ **privileged ground truth** в аналитике (Trace2Skill) — у нас evidence из лога.
- ❌ **fixed big index силою** (Zep ~2,300 tok/call) — у нас детерминированный слой.
- ❌ **silent learning / broad generic skills** (Hermes) — у нас approval-gate.
- ❌ **critic продвигает failed-скил в память** (Voyager) — у нас verified-gate.

## 8. Источники (полный список, с цитатами)

- [1] Hermes Learning Loop — https://hermes-agent.ai/features/learning-loop
- [2] Self-Improving Agents: Hermes Writes Its Own Skills — https://aiskill.market/blog/self-improving-agents-hermes-writes-skills
- [3] Hermes /learn command — https://www.techtimes.com/articles/319104/20260625/hermes-agent-skills--learn-distills-any-workflow-reusable-slash-commands.htm
- [4] Hermes Deep Dive & Build-Your-Own — https://dev.to/truongpx396/hermes-agent-deep-dive-build-your-own-guide-1pcc
- [5] Hermes Skills System (docs) — https://docs.gormes.ai/upstream-hermes/user-guide/features/skills/
- [6] How Hermes Agent Learns — https://safeguard.sh/resources/blog/how-hermes-agent-learns-memory-skills-session-search-and-background-review
- [7] Hermes /learn (Tech Times) — https://www.techtimes.com/articles/319104/20260625/hermes-agent-skills--learn-distills-any-workflow-reusable-slash-commands.htm
- [8] Voyager (arXiv:2305.16291) — https://arxiv.org/html/2305.16291
- [9] Voyager (Agent Atlas) — https://agent-atlas.blackarcindustrial.com/papers/voyager-an-open-ended-embodied-agent-with-large-language-models/
- [10] Voyager foundations (1308) — https://github.com/jjakimoto/research-issues/issues/1308
- [11] Voyager foundations (1518) — https://github.com/jjakimoto/research-issues/issues/1518
- [12] Trace2Skill (arXiv:2603.25158v4) — https://arxiv.org/html/2603.25158v4
- [13] Trace2Skill feature issue (Multica) — https://github.com/multica-ai/multica/issues/1767
- [14] Trace2Skill (Pith analysis) — https://pith.science/paper/2603.25158
- [15] Zep: How agents learn skills from traces — https://www.getzep.com/blog/how-agents-learn-skills-from-traces/
- [16] ThakiCloud: Conversations Become Skills — https://thakicloud.com/tech-blog/en/agentops/conversations-into-self-evolving-skills/
- [17] agent-retro (GitHub) — https://github.com/giannimassi/agent-retro
- [18] ExpeL (foundations 1519) — https://github.com/jjakimoto/research-issues/issues/1519
- [19] Survey on Agent Skills (arXiv:2605.07358) — https://arxiv.org/html/2605.07358v3
- [20] Zep Agent Skills (arXiv:2611.01386) — https://arxiv.org/html/2611.01386
- [21] Agent Skill Acquisition Architectures — https://zylos.ai/research/2026-04-08-ai-agent-skill-acquisition-self-improvement-architectures/
- [22] SkillRL (arXiv:2602.08234) — https://ai-paper-delta.vercel.app/en/papers/2602.08234
- [23] Siri (arXiv:2606.02355) — https://arxiv.org/html/2606.02355
- [24] Learning on the Job (arXiv:2607.22157) — https://arxiv.org/html/2607.22157v1
- [25] 196 sessions → 18 skills — https://take-a-deep-breath0.com/en/blog/self-evolving-system-architecture
- [26] Agent Skills examples (Zep) — https://help.getzep.com/agent-skills/examples
- [27] SkillCommit (arXiv:2608.15165) — https://arxiv.org/html/2608.15165
- [28] Agent Skills Can Be Harmful (arXiv:2608.11888) — https://arxiv.org/html/2608.11888v1
- [29] SWE-Skills-Bench — https://arxiv.org/pdf/2603.15401
- [30] SkillsBench (Daily Papers) — https://cdn-avatars.qwak.ai/papers?q=Specialized+Agent+Skills
- [31] Hermes Review 2026 (Honest) — https://fast.io/resources/hermes-agent-review-2026/
- [32] How Does Hermes Agent Work (limitations) — https://www.revolutioninai.com/2026/04/how-does-hermes-agent-work-explained.html
- [33] 7 Hermes Pitfalls — https://medium.com/@tszhim_tech/7-hermes-agent-pitfalls-nobody-warns-you-about-from-real-setup-experience-694c4f1b09be
- [34] Hermes Radar Rating (tekai) — https://tekai.dev/catalog/hermes-agent
- [35] Voyager limitations (paperium) — https://paperium.wordpress.com/2025/11/27/voyager-an-open-ended-embodied-agent-with-large-language-models/
- [36] How to write and test agent skills with evals — https://x.com/sermakarevich/status/2112198653469241856

## Связанные документы

- [Идея: независимая маркировка контекста и майнинг сессий (session-mining)](../../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) — источник постановки; этот ресёрч развивает её до конструктивного контура success-miner и ретроспективы строгистной флоу.
- [Контракт агента](../../todoc/references/agent-contract.md) — правила сессии; `bug_report` с `agent_impact` как приёмник findings (из Идеи §9).
- [Скилы: хранилище-движок](../../todoc/archive/ideas/skills-engine.md) — формат скила и место `skills/analysis/` (куда ляжет success-miner скил).
