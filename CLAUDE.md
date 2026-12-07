# CLAUDE.md

Guidance for Claude Code in this repository. The rules for every coding agent are in `AGENTS.md`, imported below, so a rule changes in one place.

@AGENTS.md

## Claude Code specifics

- `.claude/settings.json` denies the file tools on `.env`; commands that need it load it themselves (see "Secrets" above).
- The project skill `.claude/skills/benchmark` gives the measurement procedure: use it for any quality measurement, model or prompt comparison, or bench change.
- A contributor's own preferences (language of chat replies, currency, personal trackers, local settings) go in their user memory or `.claude/settings.local.json`, which Git ignores, never in this file.
