# Elyx structured plugins

Same `BasePlugin` API, but multi-file, with assets, translations, wheels and
metadata outside code. For packaging, refmap and metainfo see
`metadata-and-packaging.md`.

```
my_plugin/                 (archive root = this folder's CONTENTS)
├── refmap.yml
├── metainfo.yml
├── src/
│   ├── __init__.py
│   ├── plugin.py          (main: one BasePlugin subclass)
│   └── feature.py
├── assets/logo.svg
└── strings/
    ├── strings_en.yml     (always ship en = fallback)
    └── strings_ru.yml
```

Only public import surface: `elyx`.

```python
from elyx import assets, metainfo, refmap, settings, strings      # plugin-bound, dynamic
from elyx import Asset, Assets, Strings, SettingsController, LazyDict, get_environment, \
    import_module, gen, gen2, mvel_execute, OnClickListener, Runnable, Callback, Callback2, \
    Callback3, CallbackReturn, AssetNotFoundException, AssetsDirNotFoundException
```

`assets` / `strings` exist only if declared and non-empty. For optional ones use
`get_environment().get("assets")`. `get_environment()` raises `RuntimeError`
outside Elyx plugin code.

## Imports

* Each plugin gets its own namespace (`ElyxPlugins.<id>.*`), so names don't collide.
* `from src.feature import X`, relative `from .feature import X` both work.
* Computed names: `elyx.import_module("src.feature")`, not `importlib.import_module`.
* `.json` / `.yaml` / `.yml` / `.txt` files import as modules
  (`import config; config.api_url`; `notice.content`).
* `.pyc` allowed only if compiled by Python 3.11. Bytecode is not protection.
* Never name local packages `android`, `androidx`, `java`, `org`, `com`, `de`,
  `base_plugin`, `client_utils`, `hook_utils`, `ui`, `elyx`, `importlib`, or
  stdlib names (`json`, `typing`, …).
* Reload clears plugin modules; threads/listeners/monkey patches survive, so clean
  them in `on_plugin_unload`. `log_utils.get_logger(__name__)` in modules gives a
  child logger.

## Assets

```python
logo = assets.logo               # == assets["logo"] == assets.get("logo") == assets["logo.svg"]
icon = assets.icons.add          # nested dir; "empty-state.svg" → assets.empty_state
for name in assets: ...          # len(assets), "logo" in assets, assets.dir_path, .parent

logo.name, logo.filename, logo.ext, logo.path, logo.path_str, logo.java_file
logo.content_bytes() / content_string() / content_json() / content_yaml() / content()
logo.to_drawable()                       # Drawable.createFromPath
logo.to_image_location()                 # Telegram ImageLocation
logo.to_bitmap_drawable(width=64, height=64)
logo.to_svg_drawable(width=48, height=48)          # no size → SvgDrawable
logo.to_svg_bitmap(48, 48, white=True)
logo.to_svg_thumb(Theme.key_windowBackgroundWhiteBlueIcon, 1.0)
assets.loading.to_lottie_drawable(width=32, height=32)   # dp
Asset.from_path("/abs/file.svg")
Asset.temp_asset_from_url(url, "name.svg")    # blocking I/O → background queue
```

`logo.svg` + `logo.png` collide on stem `logo`; use full filenames.
A missing asset raises `AssetNotFoundException`.

## Strings

```yaml
# strings/strings_en.yml   (locale = part after last "_"; strings.yml = en)
plugin_description: Adds greetings.
hello: "Hello, {name}!"
file_forms: [file, files, files]
```

```python
strings("hello", name="Alice")         # format; also strings["hello"], strings.hello, strings.get("hello", "fallback")
strings("missing", default="Fallback")
strings.get_with_locale("hello", locale="ru")
strings.pluralize(21, "file_forms")     # Slavic 3-form helper → "21 file"
```

Fallback: selected plugin locale → `en` → key itself. Locale = Elyx language
setting, else Android system locale. Quote YAML values with `:`, `{}`,
leading special chars. Don't concatenate translated fragments.

`metainfo.yml` `description: "{plugin_description}"` is resolved from strings.

## Settings

```python
settings.get("enabled", True)          # also get_setting, settings("enabled", True), settings["enabled"]
settings.set("mode", "adv", reload_settings=True)   # also set_setting, settings[k] = v
settings.get_settings(); settings.clear_settings()
```

Same store as `self.get_setting` and `ui.settings` row keys. For big data use files.

## MVEL helper

`mvel_execute("enabled && count > 0", {"enabled": True, "count": 3}, to_type=None, java_instance=None)`

## Dev loop

Install the archive once, enable it, then live-sync with a dev client over the
dev server (`elyx_changes`); see `dev-workflow.md`.

## Troubleshooting quick map

| Symptom | Cause |
|---|---|
| Archive not recognized | wrong extension / incomplete download / not ZIP |
| "Metainfo not found" | wrapper folder in ZIP, wrong `metainfo:` path, empty YAML |
| Invalid id | not 2 to 32 chars of `[A-Za-z0-9_]` |
| "Main file not found" | path/case mismatch; no `main:` and no root `main.py` |
| No BasePlugin subclass | class defined conditionally / in another module only |
| `from elyx import strings/assets` fails | path missing, empty, invalid YAML/JSON |
| Translation shows key | key missing in locale and `en` |
| Settings page doesn't update after a write from a menu item, hook or `on_click` | pass `reload_settings=True` (a row's own `on_change` refreshes the page by itself) |
| New file pushed with live reload turns into an empty folder | it was sent as `modified`; send new files as `created` (see `dev-workflow.md`) |
| Wheel not updated | same wheel filename; bump the version in the filename |
| Works via live reload, not from archive | files excluded from build / wrong archive root |
