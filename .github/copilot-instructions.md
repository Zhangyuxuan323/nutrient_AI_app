# GitHub Copilot repository instructions

## Git hygiene

- Commit at the end of each working round/checkpoint, not just when the user asks.
  Leaving a large pile of uncommitted changes across many files makes it hard to
  recover a known-good state and to review what changed.
- Before starting new work, check `git status`. If there are unstaged/uncommitted
  changes from a prior round that pass tests, commit them first (with a clear
  message) before adding new changes on top.
- Keep secrets (API keys, passwords, `.env` files, private keys) out of git and
  out of anything printed to a shared/logged terminal or chat transcript. Never
  `cat`/`echo` a secret value directly; redirect or pipe it instead.
