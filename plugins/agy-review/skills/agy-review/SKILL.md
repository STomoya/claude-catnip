---
name: agy-review
description: Get a second-opinion code review from the Antigravity CLI (agy / Gemini). Use when the user asks for an agy, antigravity, or Gemini review of their changes, a branch, a commit range, or a PR.
argument-hint: "[--pr N | git-diff-args] [skip checks]"
allowed-tools: Bash(*/agy-review.sh*)
---

# agy review

## 1. Run the validation suite

agy cannot run commands, so run the project's checks yourself first and give it the output.

- Find the commands the project actually uses: CLAUDE.md / AGENTS.md / GEMINI.md, CI workflows, Makefile / justfile, `pyproject.toml`, `Cargo.toml`, `package.json`.
- Typical: `uvx ruff check`, `uvx ruff format --check`, `uvx pyrefly check`, `uv run pytest`, `cargo fmt --check`, `cargo clippy --all-targets`, `cargo test`.
- Use check-only forms only. Never `--fix`, never a formatter without `--check`: no source file may change (build artifacts like `target/` or a fresh lockfile are fine).
- Run them all even if one fails. Create the output file with `mktemp "$(git rev-parse --absolute-git-dir)/agy-checks.XXXXXX"` (owner-only permissions; machines may be shared), append each command line and its combined output (`2>&1`) plus exit code to it, and delete it after the review.
- If the user said to skip checks, or the project has none, skip this step.

## 2. Run the review

Run the wrapper script in this skill's base directory, forwarding the user's target (if any):

```bash
<skill-base-dir>/scripts/agy-review.sh --checks <checks-file> $ARGUMENTS
```

Omit `--checks <checks-file>` if step 1 was skipped. Pass only the diff target from `$ARGUMENTS` to the script, not words like "skip checks".

Target forms:
- nothing → uncommitted changes vs `HEAD` (staged + unstaged; untracked files are not included)
- `main...HEAD`, `HEAD~3`, `--cached`, any `git diff` args → that diff
- `--pr 123` → `gh pr diff 123`

agy runs read-only with no shell: plan mode plus `agy-settings.json` (see README).

Optional env: `AGY_MODEL` (see `agy models`), `AGY_EFFORT` (low…max), `AGY_TIMEOUT` (e.g. `600s`), `AGY_REVIEW_DIRS` (colon-separated read-only dependency source dirs; Rust cargo sources and in-repo `.venv`/`venv` site-packages are added automatically).
Reviews can take several minutes; use a Bash timeout of 600000.

## 3. After it returns

1. Show agy's findings to the user.
2. Spot-check each finding against the actual code and mark any you believe are wrong, with a one-line reason. Don't silently drop findings.
3. Do not apply fixes unless the user asks.

If the script fails with an auth error, tell the user to run `! agy` once to log in.
