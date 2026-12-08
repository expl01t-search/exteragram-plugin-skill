# Agent instructions: exteraGram plugins

This repository ships an agent skill for exteraGram (Android Telegram client)
Python plugin development. The skill lives in `skills/exteragram-plugin/`; all
other files package it for different agents.

## Using the skill

When a task involves exteraGram plugins (`.plugin` files, Elyx `.elyx`/`.eaf`
archives, `BasePlugin`, `base_plugin`, `client_utils`, `hook_utils`,
`ui.settings`, Telegram TL hooks, Xposed hooks inside exteraGram):

1. Read `skills/exteragram-plugin/SKILL.md` first and follow it.
2. Open only the reference files it points to for the task
   (`skills/exteragram-plugin/references/*.md`).
3. Start new plugins from `skills/exteragram-plugin/templates/`.
4. Validate with `python skills/exteragram-plugin/scripts/check_plugin.py <path>`
   and build Elyx archives with `scripts/build_elyx.py`.

## Changing the skill

- `skills/exteragram-plugin/SKILL.md` is the source of truth. Keep its YAML
  frontmatter valid, `name` equal to the folder name and `description` at most
  1024 characters.
- Keep one version in `SKILL.md` (`metadata.version`),
  `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and
  `.cursor-plugin/plugin.json`.
- Every file in `references/` must be linked from `SKILL.md`.
- Keep instructions neutral across agents; tool names are examples, not limits.
- A push to `main` is a release: installed copies pull it with
  `scripts/self_update.py` at the start of their next task. Push only what
  passes validation.
- Run `python tools/validate.py` before pushing. `python tools/build_dist.py`
  builds the zip and single-file editions; pushing a `v*` tag publishes them as a
  GitHub release.
