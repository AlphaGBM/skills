# Install one task / 按任务安装

Use the complete package, Python3.9+, and your actual host. Do not install another AI client just to make this package work. Feature-review installs use the reviewed checkout and `add .`; published installs use the repository at a reviewed immutable revision. Existing v3 copies do not update automatically.

## Codex, Claude Code, Cursor

From this reviewed source checkout in an isolated project:

```sh
npx skills@1.9.0 add . --skill alphagbm-data-news --agent codex --copy -y
```

Choose `claude-code` or `cursor` instead of `codex` for that client. This installer version uses `.agents/skills` for Codex/Cursor and `.claude/skills` for Claude Code. Inspect the proposed installation if an existing directory is present; preserve customizations. Do not run blanket deletion commands. See [migration](MIGRATION.md).

## WorkBuddy

The prior user-tested host used `~/.codebuddy/skills/`; verify the current host uses it. From the reviewed checkout run `python3 scripts/install_workbuddy.py --skill alphagbm-data-news`. It copies the complete selected package into that directory, refuses existing destinations (including dangling symlinks), and never merges or overwrites copies. Use `--skills-dir /verified/host/skills` only if your host uses a different directory. Use the host's actual Skill loading mechanism; refresh discovery/start a new session only if needed. Reading a file manually is not proof of native activation.

Ask: “显式加载 alphagbm-data-news，查询3条公开新闻，保留日期与来源，交付简洁HTML。不使用付费额度。” The equivalent English prompt asks for three published news items with dates, sources and an HTML artifact, without paid allowance. This is a real public read, not an offline demo. v4 native WorkBuddy execution is not yet verified.

## File-oriented hosts

Import the whole selected package where native import exists. Otherwise clearly label file-based current-session use; no persistence or automatic activation claim. Never paste an API key into the conversation. If Python execution is unavailable, provide the official website path and state that no API task was executed.

## Verify

Run the installed `scripts/run.py guide --lang zh` or `--lang en`, then one public read. Verify exit0 and actual records/dates, not just directory presence. For HTML use a new filename with `--html`; delivery depends on host artifact capabilities. Partial/empty responses remain partial/empty. Chargeable stock requests need a securely configured account key and approved usage. No automatic charged retry.
