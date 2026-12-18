# Dead-end heuristics

Deterministic detectors over tool steps; thresholds live in `config.json` → `detectors`.

| Detector | Fires when (defaults) | Wasted steps |
|---|---|---|
| `blind_retry` | a failed call is repeated unchanged within the next `window` (2) tool steps, no state change between | the repeat |
| `flailing` | ≥ `min_variants` (3) different option-flag sets of one command (same first two words, Jaccard of argv ≥ `jaccard` 0.6) without a state change | all but the last |
| `orientation_loop` | more than `max_calls` (2) calls matching `orientation_patterns` (`--help`, `-h`, `types list`, `tree`, `help`) | calls over the limit |
| `context_thrash` | one file read ≥ `min_reads` (4) times | reads after the first |
| `abandoned_skill` | an explicit skill never closed, or closed without one successful step | steps inside the skill |
| `token_overrun` | a step costs more than the `percentile` (95, interpolated) of the session's steps and at least `min_tokens` (2000) | none; the excess is added to the total |
| `dead_end` | ≥ `min_steps` (8) consecutive steps without a successful state change in one user turn, and the turn ends without an assistant reply (or the session ends) | the whole run |

A wasted step costs its own tokens (output returned to the context, input sent) plus its
`step_tokens` — the share of the model step that issued it. `wasted_tokens` of a session = cost of
the union of wasted steps (no double counting) plus the excess of `token_overrun` steps. Severity: `high` ≥ 2000 tokens, `medium` ≥ 500, else `low`.

Judgement is not part of the detectors: why the agent got stuck and what the right path was is
decided by the analysing agent (skill `analyze-session`) from the evidence steps.
