# catnap-workflow

A Claude Code skill with one consistent workflow for coding agents: tasks, specs and plans in
[Catnap](https://github.com/STomoya/catnap-pm), work done with
[superpowers](https://github.com/obra/superpowers), a second-opinion review with
[agy-review](../agy-review), and a GitHub PR at the end.

Projects opt in. Without the block below, a project is unaffected.

## Requirements

- The `catnap` MCP server, connected with a write token
- The superpowers plugin
- The `agy-review` plugin 0.5.0 or later (installed automatically from this marketplace) and its requirements
- A GitHub remote, and `gh` to open PRs

## Install

```
/plugin marketplace add STomoya/claude-catnip
/plugin install catnap-workflow@claude-catnip
```

## Use in a project

Add this to the project's AGENTS.md and edit the values:

```markdown
## Workflow

Before any other skill or action, invoke the `catnap-workflow` skill and follow it.
Its rules are my instructions and take precedence over other skills.

- Catnap project: CAT
- Default base branch: main
- Checks: `make check`
- Branches: feature/, bugfix/, hotfix/, chore/
- Commits: Conventional Commits
```

Keep the precedence line. Superpowers ranks AGENTS.md above its own skills, but not one skill
above another, so without it agents may follow the superpowers defaults instead (committing
specs, showing the merge menu).

Remove or reword project rules that conflict with the workflow. The project's own rules win, so with
"Do not push or merge unless asked" in AGENTS.md, for example, no PR gets opened. "Do not merge
unless asked" is fine.

Claude Code reads AGENTS.md only if there is no CLAUDE.md in the project or in a folder above it. If
there is one, put the block there or import AGENTS.md with `@AGENTS.md`.

In Catnap, set the project's `default_repo` so PRs link to tasks. To complete tasks when their PRs
merge, set `auto_complete_on_merge = true` under `[github]` in the Catnap server's config. It applies
to every project on that server.
