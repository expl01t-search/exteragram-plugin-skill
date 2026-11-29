# Metadata and packaging

## Single-file plugin (`.plugin`)

A single-file plugin is one Python source file. Distribute it as
`<id>.plugin` (the catalog and Telegram channels expect that extension); on the
device it is stored as `/data/user/0/com.exteragram.messenger/files/plugins/<id>.py`.
Keep `filename == __id__` while developing.

The loader parses metadata with `ast` without executing the file, so every
value must be a plain literal assigned at module top level:

```python
__id__ = "better_previews"
__name__ = "Better Previews"
__description__ = "Modifies specific URLs for better previews"   # basic markdown
__author__ = "@yourUsername"                                       # text or @handle(s)
__version__ = "1.0.0"                                              # default "1.0"
__icon__ = "exteraPlugins/1"                                       # StickerPackShortName/index
__app_version__ = ">=12.5.1"                                       # >=, <=, ==, >, <
__sdk_version__ = ">=1.4.5.0"
__requirements__ = ["mpmath", "tinydb"]                            # PIP, pure-python only
__category__ = ["chats", "tools"]                                  # 1 string or up to 3
```

* Required: `__id__`, `__name__`. Production plugins should also have
  description, author, version, app/sdk version, category.
* `__id__`: 2 to 32 chars, starts with a letter, latin letters/digits/`_`/`-`.
  Elyx `id` is 2 to 32 chars of letters/digits/`_`: no `-`, and the docs set no
  leading-letter rule. A letter first and no `-` is valid in both formats. Changing it
  creates a *different* plugin (new settings, new dependency scope).
* `__min_version__` is legacy = `__app_version__ = ">=..."`.
* No f-strings, concatenation, function calls or imports-based values in
  metadata. `__description__ = "a" + "b"` breaks loading.
* Exactly one `BasePlugin` subclass per file.

### Categories

| value | for |
|---|---|
| `appearance` | themes, UI tweaks, icons, layout |
| `chats` | messages, chat list, folders |
| `media` | photos, video, music, voice, stickers |
| `privacy` | privacy, security, hiding info |
| `tools` | productivity, automation, utilities |
| `integrations` | AI, translators, external services |
| `fun` | games, jokes |
| `libraries` | shared code other plugins depend on |

Unknown values are ignored.

## Elyx archive (`.elyx`, `.eaf`, `.elyx.zip`, `.eaf.zip`)

A ZIP whose root contains `refmap.yml` (or `.yaml` / `.json`). A wrapper
directory (`my_plugin/refmap.yml`) is not discovered. This is the most common packaging bug.

```yaml
# refmap.yml — all paths relative to archive root, case-sensitive
metainfo: metainfo.yml      # default: root metainfo.yaml/.yml/.json
main: src/plugin.py         # default: root main.py; first BasePlugin subclass is used
assets: assets              # default: root assets/ if present
strings: strings            # file or directory of strings_<locale>.yml|json|py
wheels: wheels              # optional dir of *.whl
```

Unknown keys (e.g. `elyxbuilder:`) are ignored by the runtime and visible via
`from elyx import refmap`.

```yaml
# metainfo.yml — quote versions!
id: my_plugin
name: My Plugin
description: "{plugin_description}"      # resolved from strings (locale → en → key)
author: "@you"
version: "1.0.0"
icon: exteraPlugins/1
app_version: ">=12.5.1"
sdk_version: ">=1.4.5.3"
category:
  - tools
requirements: "requests>=2.32, tinydb>=4.8"   # comma string, or ""
requires:                                     # other plugins (must be installed+enabled)
  helper_plugin (1.4.0): https://example.com/helper_plugin.elyx
```

`__dunder__` keys in an explicit metainfo file are normalised (`__name__` →
`name`), but use plain names. `min_version` works as legacy minimum.

Directories listed in refmap must exist in the ZIP; include real directory
entries (the bundled `scripts/build_elyx.py` does).

Installed layout (runtime detail, never hard-code):
`<app files>/plugins/ElyxPlugins/<id>/…`, `elyx_local_libs/<id>/`.

### Building

* `python scripts/build_elyx.py <project_dir> <out.elyx>` (this skill), or
* ElyxBuilder: `pip install -U ElyxBuilder`, `elyb new`, then from the folder
  with `refmap.yml`: `elyb build --ast -v -nf` (source) or
  `elyb build -c 2 -v -nf` (compiled .pyc, needs Python 3.11 locally).
  Output in `builds/`. `elyb watch 10 --args "--ast -v -nf"` rebuilds on change.

Never ship `.git/`, `builds/`, `__pycache__/`, venvs, `.elyx/cache/`, secrets.

## Release checklist

* Clean install from the archive works (not only live reload).
* Disable → enable, app restart, update from previous public version.
* Default locale + English fallback.
* `id` unchanged, `version` bumped, compatibility ranges honest.
* For Git repositories: regenerate `extera-plugins.json` (see `dev-workflow.md`).
