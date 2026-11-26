# Agent instructions: exteraGram plugins

This repository ships an agent skill for exteraGram (Android Telegram client)
Python plugin development.

When a task involves exteraGram plugins (`.plugin` files, Elyx `.elyx`/`.eaf`
archives, `BasePlugin`, `base_plugin`, `client_utils`, `hook_utils`,
`ui.settings`, Telegram TL hooks, Xposed hooks inside exteraGram):

1. Read `skills/exteragram-plugin/SKILL.md` first and follow it.
2. Open only the reference files it points to for the task
   (`skills/exteragram-plugin/references/*.md`).
3. Start new plugins from `skills/exteragram-plugin/templates/`.
4. Validate with `python skills/exteragram-plugin/scripts/check_plugin.py <path>`
   and build Elyx archives with `scripts/build_elyx.py`.

Agents that support the SKILL.md format (Claude Code, Codex CLI, and others)
can install the skill folder directly (see README.md).
