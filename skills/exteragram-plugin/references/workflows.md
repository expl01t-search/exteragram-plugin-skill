# Workflows

Pick the one that matches the request. Each ends with what to hand back.

## Write a new plugin

1. Ask only what changes the design: which screen or event, single file or Elyx
   (assets, translations, several modules), target app/SDK version if the user
   knows it. Otherwise default to single file, `__app_version__ = ">=13.2.2"`,
   `__sdk_version__ = ">=1.4.5.0"` (the first SDK with `account=` and
   `self.client()`). For Elyx use `sdk_version: ">=1.4.5.3"`, as in the official
   Elyx metainfo example. Raise either one to the oldest SDK that has every API
   you use (partial hooks: `>=1.4.6.4`).
2. Find the mechanism, cheapest first:
   * outgoing text → `on_send_message_hook`;
   * Telegram request or update → `add_hook` + `pre_request_hook` /
     `post_request_hook` / `on_update_hook`;
   * menu entry → `add_menu_item`;
   * a link or deeplink → `add_intent_hook`;
   * a file type → `add_file_hook`;
   * app UI or behaviour with no SDK event → Xposed hook, or a partial hook when
     only one call site should change.
3. Start from `templates/`. Fill metadata, settings with defaults, the hooks,
   cleanup in `on_plugin_unload`.
4. Run `scripts/check_plugin.py` and fix every error.
5. Hand back: the complete file(s), the install step, a test script
   ("enable → send `.hello Bob` → expect `Hello, Bob!`") and the logcat command.

## Fix a broken plugin

Sort the failure first:

| Symptom | Where to look |
|---|---|
| Plugin will not install or shows an error on its page | metadata (computed or annotated values, bad id, id equal to a Python module name), syntax for Python 3.11, Elyx refmap/metainfo, missing PIP package |
| Installs, but the feature does nothing | hook not registered, wrong TL name, `get_method` returned `None`, filter never matches (a `Result*` filter in a `before` hook), `CANCEL` in `post_request_hook`, new object returned without `MODIFY`, exception logged by the engine (app log: "Plugin '<id>' crashed in …") |
| Works, then the app crashes or freezes | blocking call in a hook, view work off the UI thread, exception escaping your own Java proxy, failing `replace_hooked_method` on a primitive return, hot hook without filter |
| Works on one account or after restart only | missing `account`, hook installed after the caller was compiled (needs restart), stale state from a previous load |
| Worked on an older app version | renamed or inlined member (R8), changed SDK API |

1. Get the traceback (plugin page or `adb logcat -s plugin.<id> python.stderr
   AndroidRuntime`) and the app + SDK versions.
2. Run `scripts/check_plugin.py` on the source.
3. Fix the cause, not the symptom: do not wrap a broken call in `try/except`
   and move on.
4. Bump `__version__` (patch level) and list what changed.

## Improve or review a plugin

Go through this list and report findings ordered by impact:

* Correctness: every hook registered and returning `HookResult`; `account`
  used for replies; `params.message` type checked.
* Stability: reflection results checked; Java callbacks wrapped; cleanup in
  `on_plugin_unload`; delayed callbacks guarded.
* Performance: no blocking work on the UI thread or in hooks; hot Java hooks
  filtered; reflection cached at load; logger uses `%s` args.
* Settings: keys consistent; factories module-level; `reload_settings` only
  where rows change; values validated.
* Distribution: metadata complete, category set, version bumped,
  compatibility ranges honest, no secrets, nothing the analyzer would flag
  without a reason.
* Code: no dead code, no duplicated helpers, names describe intent. Keep the
  author's style (comments, language) unless asked to change it.

## Port to the current SDK

| Old | New |
|---|---|
| `self.log(text)` / `log(text)` | `self.logger.info("%s", text)` |
| `__min_version__ = "11.x"` | `__app_version__ = ">=11.x"` |
| helpers without `account` inside hooks | `self.client(account)` (SDK ≥ 1.4.5.0) |
| `find_class(...).getDeclaredMethod(...)` | `get_method(...)` |
| manual listener proxies for dialogs/settings | `AlertDialogBuilder`, `SimpleSettingFactory` |
| hand-rolled whole-method hook to change one call | `hook_call_site` (SDK ≥ 1.4.6.4) with a fallback |

Raise `__sdk_version__` to the oldest version that has every API you now use.

## Convert a single file to Elyx

1. Create `refmap.yml`, `metainfo.yml` (move the `__dunder__` values there,
   drop the underscores, quote versions), `src/__init__.py`,
   `src/plugin.py` with the class, `strings/strings_en.yml` (+ other locales).
2. Remove the `__dunder__` metadata from the code.
3. Move user-facing text to strings and use `strings("key", ...)`.
4. Move images, Lottie and JSON to `assets/`.
5. Keep the same `id`, or the user gets a second plugin.
6. `scripts/check_plugin.py <dir>`, then `scripts/build_elyx.py <dir> <out.elyx>`.

## Publish

* Telegram channel: post the file as a document; same `id` = new version.
* Git repository: put files under `plugins/`, run
  `scripts/build_index.py <repo> --name "..."`, commit `extera-plugins.json`.
* Before publishing: clean install from the file, disable/enable, update from
  the previous version (`metadata-and-packaging.md`, release checklist).
