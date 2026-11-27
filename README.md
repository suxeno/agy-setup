# AGY setup backup

Personal checkpoint for Antigravity (`agy`) settings, MCP servers, plugins, rules, hooks, and skills.

## Set up a new device

1. Clone and restore:

   ```sh
   git clone https://github.com/suxeno/agy-setup.git ~/agy-setup
   cd ~/agy-setup
   python3 restore.py
   ```

   If `agy` is not installed yet, `restore.py` installs it automatically via `https://antigravity.google/cli/install.sh` (pass `--skip-install` to skip, or `--dry-run` to preview). Existing local files that would be replaced are backed up under `~/agy-restore-*/backup/`, while unrelated local files remain untouched.

2. Start `agy` and sign in on first launch.
3. Verify MCP connections and plugins:

   ```sh
   agy mcp list
   agy plugin list
   ```

   OAuth-based MCP servers (such as `context7`, `metabase`, `atlassian`, `outline`) and `gh` CLI auth (`gh auth login`) may require re-authentication on a new machine.

## Restored locations

| Item | Repository path | Location on device |
| --- | --- | --- |
| CLI settings | `gemini/antigravity-cli/settings.json` | `~/.gemini/antigravity-cli/settings.json` |
| Global config | `gemini/config/config.json` | `~/.gemini/config/config.json` |
| MCP servers | `gemini/config/mcp_config.json` | `~/.gemini/config/mcp_config.json` |
| Plugin manifest | `gemini/config/plugins.json` | `~/.gemini/config/plugins.json` |
| Skill manifest | `gemini/config/skills.json` | `~/.gemini/config/skills.json` |
| Lifecycle hooks | `gemini/config/hooks.json` | `~/.gemini/config/hooks.json` |
| Global rules | `gemini/config/GEMINI.md`, `AGENTS.md` | `~/.gemini/config/GEMINI.md`, `AGENTS.md` |
| Skills | `gemini/config/skills/` | `~/.gemini/config/skills/` |
| Installed plugins | `gemini/config/plugins/` | `~/.gemini/config/plugins/` |

Everything is scoped strictly under `~/.gemini/`; `~/.agents/` is left untouched.

## Update the backup

From this repository, run:

```sh
python3 update.py --dry-run   # preview changes
python3 update.py             # copy local ~/.gemini state into this repo
python3 update.py --commit    # copy and commit the snapshot
python3 update.py --push      # copy, commit, and push to origin
```

Skills and plugins removed locally are pruned from the repository by default; pass `--no-prune` to keep them. The script skips `.env*`, `secrets.yml`, `*.db*`, `node_modules`, `cache`, `sessions`, `logs`, `brain`, and `.DS_Store`. Always review `git diff` for secrets before committing.

## What is not included

Credentials, conversation transcripts/brain state, sessions, caches, and databases are excluded. Sign in again on new devices and back up projects separately.
