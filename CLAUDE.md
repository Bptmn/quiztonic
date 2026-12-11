# CLAUDE.md

Guidance for Claude Code in this repository. The rules for every coding agent are in `AGENTS.md`, imported below, so each rule lives in one place; this file adds only what is specific to Claude Code.

@AGENTS.md

## Claude Code specifics

- `.claude/settings.json` denies the file tools on `.env`, which enforces the `.env` rule above.
- The project skill `benchmark` (`.claude/skills/benchmark/`) is the measurement procedure: use it for any quality measurement, model or prompt comparison, or bench change.
- Your own preferences (language of chat replies, currency, notes, local permissions) go in your user memory (`~/.claude/CLAUDE.md`), in `CLAUDE.local.md` or in `.claude/settings.local.json`, which Git ignores, never in this file.
