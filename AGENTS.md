# Working in mandata

Checks that what your coding-agent instruction files say is still true: commands, file paths, imports and versions, plus the hooks and tool servers in agent settings. Runs offline and runs nothing it finds.

## Run the tests

You need Python 3.9 or newer.

```bash
python -m unittest discover -s tests
```

Every test should pass before you start and after you finish.

## Where things are

- `mandata/claims.py` and `mandata/check.py`: what a file says, and whether it is true
- `mandata/settings.py`, `mandata/shell.py`, `mandata/rules.py`: hooks, tool servers and Cursor rule patterns
- `tests/`: the tests
- `examples/`: worked examples

## Before you commit

- Make sure the tests pass.
- Put changes people will notice in `CHANGELOG.md`.
- Do not put real passwords, keys or private data in test files or examples. Use made-up ones.
