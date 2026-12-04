# Marking protocol

Print boundary markers as plain lines of your reply. They cost about 10–20 tokens each and let
`session-mining` split the session exactly.

| Marker | When |
|---|---|
| `#session-<id>#` | once, in your first reply of the session |
| `#skill-<name>#` | right before you start following a skill (`name` from its `SKILL.md`) |
| `#/skill-<name>#` | after the skill's Verification, or when you abandon it |
| `#rules-<path>#` | when you read or apply a rules file (path from the project root) |

Rules:

1. `<id>`: run `session-mining marker new-session` and copy its marker, or write 32 random
   lowercase hex digits.
2. One marker per line, from the first column, nothing else on the line.
3. Never put markers inside code blocks or quotes; there they do not count.
4. Nested skills are fine: `#skill-a#` … `#skill-b#` … `#/skill-b#` … `#/skill-a#`.
5. To mention a marker in prose, escape it: `\#skill-name#`.
6. Spaces in a rules path become `%20`.
7. Facts about your actions (ok, failed, retried) are taken from the tool results — do not
   narrate them with extra markers.
8. Forgot a marker? Continue; the parser rebuilds the boundaries from tool calls and counts the
   miss in `marker_compliance`.

Check a reply: `session-mining marker validate reply.md`.
