# claude-catnip 🐾

Treats for Claude Code: a personal plugin marketplace. Each plugin installs independently.

## Install

```
/plugin marketplace add STomoya/claude-catnip
/plugin install <plugin>@claude-catnip
```

`/plugin marketplace update claude-catnip` pulls new versions.

## Plugins

| Plugin | What it does |
|---|---|
| [agy-review](plugins/agy-review) | Second-opinion code review via the Antigravity CLI (`agy`) |
| [catnap-workflow](plugins/catnap-workflow) | Task-to-PR workflow with Catnap, superpowers and agy-review; projects opt in |

## Adding a plugin

1. Create `plugins/<name>/.claude-plugin/plugin.json` (`name`, `description`, `version`).
2. Add components inside it: `skills/<skill>/SKILL.md`, `agents/*.md`, `commands/*.md`, `hooks/hooks.json`, `.mcp.json`.
3. Add an entry to `.claude-plugin/marketplace.json` with `"source": "./plugins/<name>"`.
4. Bump `version` in `plugin.json` on changes, so installs pick them up.
5. Check with `claude plugin validate . && claude plugin validate plugins/<name>`.

Group skills that are always used together into one plugin; split them when you want to install them separately.
