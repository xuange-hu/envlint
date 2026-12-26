# envlint
[![ci](https://github.com/xuange-hu/envlint/actions/workflows/ci.yml/badge.svg)](https://github.com/xuange-hu/envlint/actions/workflows/ci.yml)

`.env` files fail silently. A key is written twice and the first line is dead. A
password is quoted one way and read another. `export` is added out of shell
habit and the orchestrator never sees the variable. Nothing raises; the app boots
with the wrong value and everyone assumes it works.

**envlint reads the file the way a strict loader would, and says what breaks.**

```text
$ envlint scan .
envlint 0.3.0 · 2 files · 17 findings
tests/fixtures/.env
   2  E  ENV007  `DATABASE_URL` embeds a password in a URL; every log line, stack trace
                  and crash report that prints the DSN prints the password
   4  E  ENV001  `DB_PASSWORD` holds a literal secret; a .env is a file on disk and in
                  every backup
   5  W  ENV002  `DB_PASSWORD` was already set on line 4; the last one wins and the
                  first is dead weight
   5  W  ENV021  `API_PORT` is documented in .env.example but missing here; the app will
                  boot with a default or not at all
   6  E  ENV022  .env.example contains a real-looking value for `SMTP_PASSWORD`; example
                  files are committed, so this is a leak with a friendly name
  13  E  ENV011  `UNCLOSED` has an unbalanced quote; the value runs to the end of the
                  line and the closing quote ends up inside it
17 findings (5 error, 5 warning, 7 note) · max error
```

## The one that matters most

```diff
-export DB_PASSWORD=hunter2
+DB_PASSWORD=
```

`docker compose` and most dotenv loaders do not strip `export`. The key is
`export DB_PASSWORD`, the variable you asked for does not exist, and the service
uses whatever default the image was built with. It works on the machine where
someone ran `source .env` and nowhere else. ENV008 catches it.

## Dogfood

CI runs the whole fleet over this repository — `seclint`, eight engines, gated
against a committed baseline — so this file's own `.env` fixtures and test
sources are the only known findings, and a new one fails the build.

## Rules

| id | level | what it catches |
|---|---|---|
| ENV001 | error | secret-shaped key with a literal value |
| ENV002 | warning | duplicate key — the last one wins, the first is dead weight |
| ENV003 | warning | unquoted value with whitespace — loaders keep only the first word |
| ENV004 | note | `#` inside an unquoted value — the rest is read as a comment |
| ENV005 | warning | secret-shaped key set to nothing |
| ENV006 | note | lower-case key |
| ENV007 | error | credentials embedded in a URL (the DSN ends up in logs) |
| ENV008 | note | `export` prefix, which becomes part of the key |
| ENV009 | note | trailing whitespace inside the value |
| ENV010 | note | literal `\n` / `\t` without double quotes |
| ENV011 | error | unbalanced quote |
| ENV012 | note | key that is not a valid shell identifier |
| ENV030 | error | `.env` is tracked by git — opt-in with `--check-ignored` |

Quoted values may span lines (a pasted certificate is the usual reason): the reader
joins the lines until the closing quote, and every finding still points at the line
where the value starts. A stray unclosed quote stays a one-line ENV011 instead of
swallowing the rest of the file.

`--check-ignored` asks git whether each `.env` is in the index (`git ls-files`), so a
committed `.env` is reported as ENV030. Outside a git repository, or without git
installed, the check stays silent.

Three more fire only when an example file is next to the real one:

| id | level | what it catches |
|---|---|---|
| ENV020 | note | keys here that the example never mentions (one finding, not one per key) |
| ENV021 | warning | keys in the example that are missing here |
| ENV022 | error | the example file carries a real value — it is committed |

Example files are not judged for empty secrets (ENV001/ENV005): being empty is
the point of them. ENV022 is what matters there.

## In CI

```yaml
- uses: actions/checkout@v4
- uses: xuange-hu/envlint@v1
  with:
    fail-on: error
    output: envlint.sarif
    upload-sarif: "true"
```

The action installs itself from its own checkout, so there is no package index to
trust and the ref you pinned is the code that runs. `fail-on: none` first if the
repository already has findings — then a baseline:

```bash
envlint scan . --write-baseline .envlint-baseline.json
```

## Usage

```bash
pip install "git+https://github.com/xuange-hu/envlint@v1"
envlint scan .                    # text
envlint scan . --format sarif     # code scanning input
envlint scan . --fail-on warning  # CI gate
envlint scan . --check-ignored    # also report a .env that git tracks (ENV030)
envlint rules                     # every rule with its reasoning
```

Baselines work the same way as in the rest of the fleet:

```bash
envlint scan . --write-baseline .envlint-baseline.json
envlint scan . --baseline .envlint-baseline.json
```

## Part of the fleet

envlint is the eighth engine behind [**seclint**](https://github.com/xuange-hu/seclint),
which dispatches by filename and merges every engine's SARIF into one report,
marking findings two engines agree on. A `.env` with a literal password is hit by
both envlint (ENV001) and secretsweep, which is the corroboration seclint exists
to print.

Siblings: [composelint](https://github.com/xuange-hu/composelint) (compose),
[layerlint](https://github.com/xuange-hu/layerlint) (Dockerfile),
[docklint](https://github.com/xuange-hu/docklint) (running containers),
[sshdguard](https://github.com/xuange-hu/sshdguard), [cronlint](https://github.com/xuange-hu/cronlint),
[tlslint](https://github.com/xuange-hu/tlslint), [secretsweep](https://github.com/xuange-hu/secretsweep).

## What this is not

- Not a secret scanner. It does not entropy-score or call out to a service;
  secretsweep does that. envlint judges the *file's structure* — which is where
  the silent failures live.
- Not a shell parser. It reads dotenv, and reports what a strict dotenv loader
  would do, not what `bash` would do.
- No network, no dependencies, Python 3.10+.

License: MIT.
