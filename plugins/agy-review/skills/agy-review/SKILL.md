---
name: agy-review
description: Get a second-opinion code review from the Antigravity CLI (agy / Gemini). Use when the user asks for an agy, antigravity, or Gemini review of their changes, a branch, a commit range, or a PR, or to fix its findings and re-review the fixes.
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

If the user approved a written spec, plan or issue for this work, add `--intent <file>` before the target (with or without `--checks`); it is passed on top of commit messages or PR text. Only pass text the user wrote or approved, never your own summary of the change: that would bias the reviewer.

Omit `--checks <checks-file>` if step 1 was skipped. Pass only the diff target from `$ARGUMENTS` to the script, not words like "skip checks".

Target forms:
- nothing → uncommitted changes vs `HEAD` (staged, unstaged and new untracked files)
- `main...HEAD`, `HEAD~3`, `--cached`, any `git diff` args → that diff; commit messages in the range are passed as the author's intent
- `--pr 123` → `gh pr diff 123`, with the PR title, body and linked issues as intent

Relay any `(warning: ...)` line the script prints. Exit status 3 means there was nothing to review, usually a wrong base: check the target and say so, never report it as a clean review.

For uncommitted work without `--intent` there is no written intent; if the user described what they're doing in this conversation, that is fine to keep in mind in step 3.

agy runs in plan mode behind an ACP client that allows only file reads in the repo and read-only `git grep/show/blame/log` (see README).

Optional env: `AGY_MODEL` (e.g. `gemini-4-neon`, `claude-opus-5-5`), `AGY_EFFORT` (low, medium, high, xhigh), `AGY_TIMEOUT` (seconds), `AGY_REVIEW_DIRS` (colon-separated read-only dependency source dirs; Rust cargo sources and in-repo `.venv`/`venv` site-packages are added automatically).
Reviews can take several minutes; use a Bash timeout of 600000.

## 3. Verify, then report

agy's findings are leads, not results. For each one, read the cited lines (and any code it claims breaks) and label it:

- **Confirmed**: you traced the failing scenario in the actual code.
- **Plausible**: real if an assumption holds; name the assumption.
- **Rejected**: wrong; give a one-line reason (e.g. the caller it names never passes that input).

Then show the user agy's Intent and Verdict lines and the findings grouped Confirmed → Plausible → Rejected, keeping agy's severity and confidence. Never silently drop a finding; rejected ones stay listed, collapsed to one line each. Mention the Pre-existing line if present.

Do not apply fixes unless the user asks.

## 4. Follow-up review

Every review's output ends with `Snapshot: <id>`: the state that was reviewed (the working tree incl. untracked files, the end commit of a range, the index for `--cached`, or the PR head for `--pr`). Changes that review did not cover, such as uncommitted edits during a range review, show up in the follow-up. Include that line in your report.

When the user asks for another review after fixes were made to an earlier agy review's findings in this conversation ("re-review", "review again", "check the fixes"), do a follow-up, not a full rerun: a full rerun buries bugs the fixes introduced under the already-reviewed change. Run a full review instead only if the user asks for one or there is no earlier Snapshot line.

1. Write the prior findings to a file made with `mktemp "$(git rev-parse --absolute-git-dir)/agy-prior.XXXXXX"`: the original target, then every finding (agy's line, your Confirmed/Plausible/Rejected label) followed by what was done: how it was fixed, or why it was not. Then list any other changes made since the review (e.g. ones the user asked for), so agy reviews them as intended rather than as stray edits.
2. Rerun step 1 (checks), then `<skill-base-dir>/scripts/agy-review.sh --checks <checks-file> --prior <prior-file> <snapshot-id>`, using the most recent Snapshot line. Pass the same `--intent <file>` as before, if any. No other diff target is allowed. For `--pr` or a range, the reviewed branch must be checked out with the fixes on it. Exit status 3 here means nothing changed since the review, so no fix was made.
3. Verify and report as in step 3, then delete the prior file. Its output has a new Snapshot line, so the user can ask for another follow-up.

If the script fails with an auth error, tell the user to run `! agy` once to log in.
