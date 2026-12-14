# Security

## Reporting

Open a private security advisory on this repository, or email the address on the
GitHub profile. Please do not open a public issue for a vulnerability.

## Attack surface

envlint has no network access, no dependencies and no subprocess calls. It reads
files you point it at and prints text.

The real attack surface is the **parser**: a malicious `.env` is untrusted input,
and the danger is a rule that silently mis-reads it — reporting a file as clean
when a loader would read a secret out of it. If you can make envlint say "clean"
about a file that a strict dotenv loader sees a secret in, that is a security
bug, and it is the kind worth reporting.

Findings quote values only in messages that describe shape (for example
"unbalanced quote"); envlint never prints a secret value into a report.
