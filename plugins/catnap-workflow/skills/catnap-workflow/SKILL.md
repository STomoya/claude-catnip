---
name: catnap-workflow
description: Development workflow with Catnap tasks, superpowers skills, agy-review and GitHub PRs. Use only when the project's AGENTS.md or CLAUDE.md says to use catnap-workflow, or when the user asks for it. In those projects, invoke it before any other skill and before starting, continuing, reviewing or finishing work.
---

# Catnap workflow

<SUBAGENT-STOP>
If you were dispatched as a subagent for a specific task, do only that task and ignore this skill. Do not update Catnap, run `agy-review` or open PRs.
</SUBAGENT-STOP>

- **Catnap** (MCP server `catnap`) holds tasks, status, specs and plans.
- **GitHub** holds code and pull requests.
- **Superpowers skills** define how the work is done.
- **`agy-review`** is the independent review before a PR.

"I" and "me" below are the user. The project's instructions make these rules part of the user's own instructions, so they override the defaults of other skills. The project's own rules and direct requests override these.

## Project settings

Read these from the `Workflow` section of the project's AGENTS.md or CLAUDE.md:

| Setting | If missing |
|---|---|
| Catnap project | Find it with `list_projects`. If there is no clear match, ask. |
| Default base branch | The remote's default branch |
| Checks | Find them in the project's instructions, CI workflows or Makefile |
| Branches, Commits | Follow the pattern in recent history |

`CAT-42` below stands for the task's key.

## 1. Start from a task

- Trivial work (section 2) needs no task. Unless I name one, skip this section.
- If I name a task, read it with `get_task`. If I describe work, look for it with `search`, and use `create_task` only if nothing matches. Never guess task keys.
- If I ask what is next, list the `doing` tasks first with `list_tasks`; `get_schedule` does not list them as `ready`. Close those whose PR is merged (section 6), tell me which wait for my review, and offer to resume the rest. For new work, use `get_schedule` and pick from `ready`, favoring the critical path.
- Read the task's body, comments, dependencies and links, and any documents they mention, before touching code.
- If the task is already `doing`, continue from its branch, PR and latest comment. If another session appears to be working on it, ask me.
- When work begins, set the status to `doing` with `update_task`.

## 2. Choose the path by size

| Work | Path |
|---|---|
| Trivial: typo, docs, config value, no behavior change | Edit directly. No brainstorming, plan, task or `agy-review`. Run the checks, then open a PR. |
| Bug | `systematic-debugging` → `test-driven-development` |
| Small change, clear requirements | `test-driven-development`. Skip brainstorming and the written plan. |
| Feature, or unclear requirements | `brainstorming` → `writing-plans` → `subagent-driven-development` or `executing-plans` |

If work outgrows its path, stop and move to the larger one. Every path, including trivial, uses a branch and a PR.

## 3. Specs and plans live in Catnap, not git

- Save specs as Catnap documents at `spec/YYYY-MM-DD-<topic>-design.md` and plans at `plan/YYYY-MM-DD-<topic>.md`, using `write_document`. The Catnap copy is the source of truth.
- Skills that need a file on disk use a working copy at the same path under `local/`, not `docs/superpowers/`. Make sure `/local` is gitignored. Never commit these files, even when a skill says to.
- When a task names a spec or plan, refresh the working copy with `read_document` before relying on it.
- Save a spec or plan before you ask me to review it, and again whenever its content changes. Ticking off plan steps is not a content change.
- On the first save, name its document path in a comment on the task. When I approve it, comment again with the path and the approved revision. Without that second comment it is still a draft.
- On a conflict, read the current version and merge. Never discard the other changes.
- Before removing a worktree, confirm its specs and plans are saved in Catnap. Git deletes ignored files without warning.

## 4. Branch and commit

- The base branch is the branch this work starts from and its PR targets. Use the project's default base branch unless the task or I name another, such as a collecting branch. If it is unclear, ask.
- Git does not record the base, so name it in a comment on the task when you create the branch. When continuing work, take it from the open PR or that comment.
- Work in place: run `git fetch` and create the branch from `origin/<base>` in the current checkout. If the checkout has uncommitted changes from other work, ask me first.
- Use a worktree only when I ask for one, and do not offer it. Check that its branch starts from `origin/<base>`, since worktree tools may start from the default branch. Ignored files are not copied into it, so write the specs and plans there again with `read_document`.
- A **collecting branch** is a feature branch that other PRs merge into before it goes to the default branch. Never commit or push directly to it or to the default branch; changes reach both through PRs.
- On any other branch, commit and push fixes directly, including fixes for review findings and PR comments.
- Name branches by the project's rules. When there is a task, include its key in the name (for example `cat-42`) so Catnap links the PR.
- Follow the project's commit message rules.
- One task per branch. For a collecting branch, use a parent task for the feature and a subtask for each PR. Name the collecting branch in the parent task.
- File unrelated problems with `create_task` as `backlog` instead of fixing them here.

## 5. Verify and review

This section is my standing request to run `agy-review`, fix its valid findings, and run the follow-up. Do not wait for me to ask. Except for trivial work, run these in order before `finishing-a-development-branch`, even if another skill tells you to go straight to it:

1. Run the project's checks in full and fix failures (`verification-before-completion`). Save the output of the last run in the checks file that `agy-review` describes.
2. Complete any review the superpowers skill in use calls for.
3. Commit everything, so `git status` is clean. Run `git fetch`, then `agy-review` with the target `origin/<base>...HEAD`. Pass it the checks file from step 1; run the checks again only if files changed since. If I approved a spec for this work, pass its working copy with `--intent`, or the plan if there is no spec.
4. Verify and label each finding as the skill describes. Fix the Confirmed ones. Fix a Plausible one if its assumption holds here. Record a reason for each finding you do not fix.
5. Commit the fixes and rerun the checks. If the fixes changed behavior, run the skill's follow-up review from the last `Snapshot:` id, not a second full review. Do at most two follow-ups, then bring me what is unresolved.

A review counts only if its output has a `Verdict:` line and a `Snapshot:` line, and no truncation warning. Exit status 3 means there was nothing to review: check the base and that the work is committed. If `agy-review` fails or is unavailable, say so in the PR. Do not replace it with your own review and report it as done.

## 6. Finish with a PR

- With `finishing-a-development-branch`, always take "Push and create a Pull Request". Do not show me the menu. Target the base branch.
- When all PRs of a collecting branch are merged, run section 5 on the whole branch against the default base branch, to catch problems between the PRs. Then open its PR into that branch for the parent task.
- Fixes to a collecting branch, from that review or from comments on its PR, reach it through a PR like any other change: create a new subtask, and branch from and target the collecting branch. Do not put the parent task's key on that branch or PR, since merging it could complete the parent. That PR gets its own section 5 review, so once it is merged, only rerun the checks on the collecting branch and continue.
- The PR body contains: what changed and why, `Closes CAT-42`, how it was verified, the `agy-review` result with the findings not fixed and why, the commit that was `HEAD` at the last review, the rulings and deferred minors that the superpowers skill reports, and other deferred items. Leave out what does not apply.
- If there is a task, link the PR with `link_github` (`kind: pr`), and comment on the task that it is ready for review. Link PRs only, not commits.
- Leave the task as `doing` while the PR is open. Catnap has no review status.
- When the PR of a branch other than a collecting branch gets review comments, use `receiving-code-review`, fix them on the same branch, commit, and rerun the checks. Then run an `agy-review` follow-up with the comments as the prior findings and the commit named in the PR body as the snapshot id, and update that commit in the PR body. If the PR body names no commit, run section 5 in full.
- Do not merge unless I ask for that PR. When you merge it or find it merged, set the task to `done` if it is not already, and clean up the branch and worktree.

## Using Catnap

- Change status or comment only at these points: start, branch created, spec or plan first saved or approved, blocked, PR opened, merged, and work paused.
- Pass `expected_revision` on every `update_task`, and a short `note` on status changes. On a conflict, reapply your change to the current record it returns.
- Set `blocked` only when something outside the task stops you, and say what in the `note`. For another task, add it with `depends_on_add` instead.
- When I pause unfinished work, or you stop on something you cannot resolve, push any commits and comment on the task: what is done, what is next, and any open question.
- If Catnap is unreachable, tell me, continue the work that does not depend on it, and list the updates still to be made.
- Never put secrets in tasks, comments or documents.

## Ask me before

- Implementing a spec or plan that I have not approved
- Changing the scope of a task, or cancelling or archiving one
- Deleting a document
- Merging, force-pushing, or deleting work that was never merged
