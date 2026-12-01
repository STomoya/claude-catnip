# agy-review

A Claude Code skill that gets a code review from the [Antigravity CLI](https://antigravity.google) (`agy`).
It runs `agy -p` in read-only plan mode on your diff, with the PR text or commit messages as the
author's intent, and Claude then verifies each finding (Confirmed / Plausible / Rejected).

## Requirements

- `agy` on PATH and logged in (run `agy` once interactively)
- `git`; `gh` only for `--pr`

## Install

```
/plugin marketplace add STomoya/claude-catnip
/plugin install agy-review@claude-catnip
```

## Use

```
/agy-review                 # uncommitted changes vs HEAD, incl. new untracked files
/agy-review main...HEAD     # branch vs main
/agy-review --pr 42         # GitHub PR
/agy-review skip checks     # don't run the validation suite first
```

Or just ask: "get an agy review of my changes".

Env knobs: `AGY_MODEL`, `AGY_EFFORT`, `AGY_TIMEOUT`, `AGY_REVIEW_DIRS`.
The script also works standalone: `plugins/agy-review/skills/agy-review/scripts/agy-review.sh main...HEAD`.

## What agy is allowed to do

agy runs with `--mode plan --settings skills/agy-review/agy-settings.json` (replaces your saved agy
permissions for that run): its `read_file` tool is confined to the repo, and shell commands and file
writes are denied. The script hands it the diff and `git ls-files` as files inside `.git/`, deleted afterwards.

Why no shell allowlist: tested on agy 1.5.21, any allowed command that reads files (`cat`, `grep`,
`head`, `git blame --contents`) can read outside the repo, e.g. `~/.ssh`, even with `--sandbox`
and `allowNonWorkspaceAccess: false`. `git log/show/diff --output=<f>` write files and
`git grep -O<cmd>` runs commands. `--dangerously-skip-permissions` lets any shell command through plan mode.

Dependency sources outside the repo are added read-only with `--add-dir`:
- Rust repos (a tracked `Cargo.toml`): `$CARGO_HOME/registry/src` and `$CARGO_HOME/git/checkouts`
  automatically. Not all of `~/.cargo`, which holds `credentials.toml`.
- Python: an in-repo `.venv/` or `venv/` is already readable but gitignored, so its `site-packages`
  is pointed out to agy automatically.
- Anything else: `AGY_REVIEW_DIRS=/path/one:/path/two` (e.g. `$(go env GOMODCACHE)`, a venv outside the repo).

Toolchains (ruff, pyrefly, pytest, clippy, cargo fmt, ...) are run by Claude before the review, with
check-only flags and under your normal Claude Code permissions. The output goes to agy via
`--checks <file>`. agy is not allowed to run them itself: allow rules match by prefix, so
`ruff check` would also permit `ruff check --fix`, `uvx` can run any package, and pytest/cargo
execute repo code (`conftest.py`, `build.rs`, proc macros).

The script retries once if agy returns nothing (a denied tool call cancels the run) and warns if the
reply lacks its completion marker (truncated by `AGY_TIMEOUT`).

Prior art: [yuting0624/antigravity-for-claude-code](https://github.com/yuting0624/antigravity-for-claude-code)
(read-only settings preset, `</dev/null`), [foxtam/antigravity-review-skill](https://github.com/foxtam/antigravity-review-skill),
[koenvdheide/codex-antigravity-review-skill](https://github.com/koenvdheide/codex-antigravity-review-skill) (completion marker).
Review criteria borrow from the [Codex review rubric](https://github.com/openai/codex),
[gemini-cli-extensions/code-review](https://github.com/gemini-cli-extensions/code-review) and
Anthropic's [code-review plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review)
(per-finding validation).
