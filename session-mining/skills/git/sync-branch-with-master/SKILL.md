---
name: sync-branch-with-master
description: "Merges master into the local branch, resolves conflicts and updates local files from master. Use when the user asks to merge master and refresh the local branch."
metadata:
  source_session: "ses_daee8d225ffeZdITeVRNA3KRis"
  segment: "4"
  mode: "recommend"
  trust: "provisional"
  generated_by: "session-mining 0.1.0.dev0"
---
# Sync branch with master

## When to Use

- Merges master into the local branch, resolves conflicts and updates local files from master. Use when the user asks to merge master and refresh the local branch.
- Source task: «мержи в мастер рзрешай конфликты и потом обнови локальную ветку и файлы из мастер локальные»

## Procedure

1. Edit `.doc/mcp.md`
2. Run `.venv/bin/python tools/linkcheck.py 2>&1 | tail -5`
3. Run `git add -A && git status --short`
4. Run `git commit -m "fix: cross-platform Windows/WSL fixes (paths, encoding, line endings); plan audit; session-mining driver; bootstrap/ps1 harness" -m "- src: as_po`
5. Run `git log --oneline -2; git status --short | head`
6. Run `git merge origin/master --no-edit 2>&1 | tail -40`
7. Run `git status --short | grep -E "^(UU|AA|DD|AU|UA|DU|UD|AD|DA|U | A)" ; echo "--- all conflicts:"; git diff --name-only --diff-filter=U`
8. Run `git ls-tree origin/master --name-only demo/projects/todoc/ | head -40; echo "--- plan dir:"; git ls-tree origin/master --name-only demo/projects/todoc/plan/ | h`
9. Run `echo "=== docs/state on origin/master:"; git ls-tree origin/master --name-only docs/state/ | head -30; echo "=== does upstream have docs/state/index.md?"; git l`
10. Run `echo "=== docs/ on origin/master:"; git ls-tree origin/master --name-only docs/ | head -20; echo "=== demo/projects/todoc/state/ on origin/master:"; git ls-tree`
11. Run `echo "=== was docs/state/ tracked in HEAD (old base)?"; git ls-tree HEAD --name-only docs/state/ | head -5; echo "=== upstream state docs location candidates:";`
12. Run `for f in demo/projects/todoc/bugs/bug-028-no-runtime-contract-for-windows-wsl-harness.md demo/projects/todoc/bugs/bug-030-unicode-encode-error-windows-stdout.md`
13. Run `grep -n "^<<<<<<<\|^=======\|^>>>>>>>" tools/bug_acceptance.py | head -20`
14. Read `demo/projects/todoc/bugs/bug-028-no-runtime-contract-for-windows-wsl-harness.md`
15. Read `demo/projects/todoc/bugs/bug-030-unicode-encode-error-windows-stdout.md`
16. Read `demo/projects/todoc/bugs/bug-031-windows-path-separator-test-failure.md`
17. Read `demo/projects/todoc/bugs/bug-033-history-revert-line-endings-windows.md`
18. Edit `demo/projects/todoc/bugs/bug-028-no-runtime-contract-for-windows-wsl-harness.md`
19. Edit `demo/projects/todoc/bugs/bug-030-unicode-encode-error-windows-stdout.md`
20. Edit `demo/projects/todoc/bugs/bug-031-windows-path-separator-test-failure.md`
21. Edit `demo/projects/todoc/bugs/bug-033-history-revert-line-endings-windows.md`
22. Read `tools/bug_acceptance.py`
23. Edit `tools/bug_acceptance.py`
24. Run `.venv/bin/python - <<'PY'` (temporary script)
25. Run `.venv/bin/python -m py_compile tools/bug_acceptance.py && echo "syntax OK"; sed -n '52,64p' tools/bug_acceptance.py`
26. Run `for f in demo/projects/todoc/archive/ideas/plan-audit-consistency.md demo/projects/todoc/archive/plan/cross-platform-remaining-bugs-fix.md demo/projects/todoc/a`
27. Run `git show origin/master:demo/projects/todoc/HOME.md > /tmp/upstream_home.md; wc -l /tmp/upstream_home.md; grep -n "plan-audit\|cross-platform\|Счётчики\|документ`
28. Run `echo "=== my old HOME.md diff summary (mine vs base):"; git show HEAD:demo/HOME.md | grep -n "plan-audit\|Счётчики\|документов\|updated:" | head`
29. Read `/tmp/upstream_home.md`
30. Run `grep -n "### Идеи\|### Ideas\|## Идеи\|### .*иде" /tmp/upstream_home.md | head; echo ---; sed -n '240,258p' /tmp/upstream_home.md`

## Verification

- `.venv/bin/python -m todoc validate --root demo --all 2>&1 | tail -30`
- `.venv/bin/python -m todoc validate --root demo --all 2>&1 | .venv/bin/python -c "import sys,json; d=json.load(sys.stdin); print('diagnostic_count:', d.get('diag` (temporary script)
- `.venv/bin/python -m todoc validate --root demo --all 2>&1 | .venv/bin/python -c "` (temporary script)

## Pitfalls

- `echo "=== ideas dir upstream (active):"; git ls-tree origin/master --name-only demo/projects/todoc/ideas/ | grep -i "plan-audit\|cross-platform" ; echo "=== pla` failed (exit 1) → `echo "=== docs/ on origin/master:"; git ls-tree origin/master --name-only docs/ | head -20; echo "=== demo/projects/todoc/state/ on origin/master:"; git ls-tree` worked.
- token_overrun: One step far above the session norm: bound the output (limits, ranges, quiet flags). (steps 95)
- token_overrun: One step far above the session norm: bound the output (limits, ranges, quiet flags). (steps 110)
- token_overrun: One step far above the session norm: bound the output (limits, ranges, quiet flags). (steps 122)
- token_overrun: One step far above the session norm: bound the output (limits, ranges, quiet flags). (steps 134)

Evidence: [references/evidence.md](references/evidence.md) (draft: `mode: recommend`, `trust: provisional`).
