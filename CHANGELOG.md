# Changelog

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
