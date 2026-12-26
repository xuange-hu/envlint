# Changelog

## 0.3.0 — 2026-12-26

- Quoted values may span lines: the reader joins lines until the closing quote
  and every finding still points at the line where the value starts. A stray
  unclosed quote stays a one-line ENV011 instead of swallowing the rest of the
  file. Closes #1.
- `envlint scan --check-ignored` asks git whether each `.env` is tracked and
  reports ENV030 (error). Silent outside a repository or without git. Closes #3.

## 0.2.0 — 2026-12-14

- Composite GitHub Action: installs from its own checkout, `fail-on`, optional
  SARIF upload. Exercised in CI by a workflow that calls `uses: ./` and asserts
  the report is not empty. Closes #2.
- `envlint scan -o FILE` and `--quiet`, so the action has somewhere to write.

## 0.1.0 — 2026-12-14

First release: 12 structural rules over `.env` files, 3 drift rules against a
sibling example file, text / JSON / SARIF output, `--fail-on`, `--only`,
baselines, and 32 tests.

The reader keeps what a person typed — quoting, `export`, inline comments,
trailing whitespace — because those are the inputs that decide what a loader
actually sees. Nothing is guessed: a line that cannot be parsed is reported as
an unbalanced quote, not silently repaired.
