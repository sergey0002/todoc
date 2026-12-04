## user
Fix the failing test in calc.py and make the suite green.

## assistant
#session-20261204T101500Z-1a2b3c4d#
#skill-fix-test#
I will look around first.

## tool: bash (exit 0)
$ ls
calc.py
test_calc.py

## tool: bash (exit 0)
$ tree
.

## tool: bash (exit 0)
$ pytest --help
usage: pytest

## tool: bash (exit 0)
$ git help log
GIT-LOG(1)

## tool: read
$ calc.py
def add(a, b): return a - b

## tool: bash (exit 1)
$ pytest -k add -x
FAILED test_calc.py::test_add

## tool: bash (exit 1)
$ pytest -k add -x -q
FAILED test_calc.py::test_add

## tool: bash (exit 1)
$ pytest -k add -q --tb=short
FAILED test_calc.py::test_add

## tool: edit (exit 0)
$ calc.py
patched

## tool: bash (exit 0)
$ pytest -q
1 passed

## assistant
Fixed: add() used subtraction.
#/skill-fix-test#
