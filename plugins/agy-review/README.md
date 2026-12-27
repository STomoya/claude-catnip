# agy-review

A Claude Code skill that gets a code review from the [Antigravity CLI](https://antigravity.google) (`agy`).
It runs agy in plan mode on your diff, through a small ACP client that only lets it read files and run read-only `git grep/show/blame/log`, with the PR text or commit messages as the
author's intent, and Claude then verifies each finding (Confirmed / Plausible / Rejected).

## Requirements

- `agy` on PATH and logged in (run `agy` once interactively)
- `git`, `python3` (stdlib only); `gh` only for `--pr`

## Install

```
/plugin marketplace add STomoya/claude-catnip
/plugin install agy-review@claude-catnip
```

## Use

```
/agy-review                 # uncommitted changes vs HEAD, incl. new untracked files
/agy-review main...HEAD     # branch vs main
/agy-review --pr 42         # GitHub PR (linked issues are passed as intent too)
/agy-review skip checks     # don't run the validation suite first
```

Follow-up: every review ends with `Snapshot: <id>` (the reviewed state). After fixing, ask Claude to
re-review; it runs `agy-review.sh --prior <findings-file> <id>`, which reviews only the changes since
that snapshot (untracked files included) with the earlier findings and what was done about each as
intent: did each fix work, and did it break anything. Changes the first review did not cover (e.g.
uncommitted edits during a `main...HEAD` review) are included. Exception: a path-limited (`HEAD -- src/`)
or unstaged-only (`-- .`) review snapshots the whole working tree, so changes it left out are skipped.

Spec: if you approved a spec or plan, tell Claude to pass it; `--intent <file>` has agy check the code
against it, on top of commit messages or PR text.

Exit status 3 means there was nothing to review, usually a wrong base.

Or just ask: "get an agy review of my changes".

Env knobs: `AGY_MODEL`, `AGY_EFFORT`, `AGY_TIMEOUT`, `AGY_REVIEW_DIRS`.
The script also works standalone: `plugins/agy-review/skills/agy-review/scripts/agy-review.sh main...HEAD`.

## What agy is allowed to do

`scripts/agy_acp.py` drives `agy acp` (Agent Client Protocol) instead of `agy -p`, and answers every
permission request itself:
- File reads inside the repo and the `--add-dir` directories go through; reads elsewhere are denied.
- Shell commands are allowed only if the raw command line is a single plain `git grep`, `git show`,
  `git blame` or `git log` with allowlisted options: no `VAR=x` prefix, `;`, `&&`, pipes, redirects,
  `$()`, backticks or unquoted globs (a repo file named `-O<cmd>` would expand into an option).
  Refused options include `--output` (writes), `-O` and `--ext-diff` (run programs), `--no-index`,
  `blame --contents` and `-S` (read arbitrary files). agy uses them to search, see the old version of
  a file, and check whether a line predates the change.
- Everything else (edits, writes, other commands) is denied. A denial ends agy's turn, so the client
  tells agy what was denied and resumes the same session (up to 5 times).

The script hands agy the diff and `git ls-files` as files inside `.git/`, deleted afterwards.
Your saved agy permission rules don't matter here: in ACP mode every request reaches the client.

Why not agy's own permission rules (tested on agy 1.5.22): rules can't see a `VAR=x` prefix, so
`BASH_ENV=./x.sh <allowed command>` runs a file from the reviewed repo; Go regex has no lookahead
for "anything but X"; and an `ask: command(*)` rule overrides every allow rule. `--sandbox` is not a
backstop: it silently does nothing where AppArmor restricts unprivileged user namespaces (Ubuntu
24.04+). `git log/show/diff --output=<f>` write files and `git grep -O<cmd>` runs commands, so a
plain `command(git grep)` allow rule is unsafe.

Self-checks: `python3 scripts/test_agy_acp.py` (the filter), `bash scripts/test_agy_review.sh` (the wrapper, with a stub agy). `AGY_ACP_DEBUG=1` prints the ACP traffic.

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

The script warns if the reply lacks its completion marker (e.g. cut off by `AGY_TIMEOUT`).

Prior art: [yuting0624/antigravity-for-claude-code](https://github.com/yuting0624/antigravity-for-claude-code)
(read-only settings preset), [foxtam/antigravity-review-skill](https://github.com/foxtam/antigravity-review-skill),
[koenvdheide/codex-antigravity-review-skill](https://github.com/koenvdheide/codex-antigravity-review-skill) (completion marker).
Review criteria borrow from the [Codex review rubric](https://github.com/openai/codex),
[gemini-cli-extensions/code-review](https://github.com/gemini-cli-extensions/code-review) and
Anthropic's [code-review plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review)
(per-finding validation).
