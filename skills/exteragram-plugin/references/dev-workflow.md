# Development workflow, debugging, publishing

## Device setup

1. exteraGram 13.2.2 or newer (SDK 1.4.6.5; the beta channel gets newer SDKs first).
2. Settings → exteraGram Preferences → Plugins → enable plugin engine; open the
   plugins info screen → enable developer mode (also turns on DEBUG logs).
3. Point the IDE at the SDK stubs for autocomplete: download `stubs.zip` from
   https://github.com/exteraSquad/plugins-pysdk-builds/releases (contains
   `pyi-files.zip`), add the folder to the analysis path.

## Install / update quickly

* Send the `.plugin` / `.elyx` file to Saved Messages and tap it, or open it
  from a file manager with exteraGram.
* Single-file via ADB (debuggable/rooted setups): file lives at
  `/data/user/0/com.exteragram.messenger/files/plugins/<id>.py`.

## Dev server (desktop tooling)

```
adb devices
adb forward tcp:42690 localabstract:exteragram_devserver
```

The server runs only while developer mode is on. It listens on the abstract
Unix socket `exteragram_devserver` and accepts only adb shell (uid 2000), root
or the app itself, so other apps on the phone cannot reach it. After the
`adb forward` above, clients connect to `127.0.0.1:42690` and exchange
consecutive UTF-8 JSON objects: `{"@": "<command>", "#": "<request id>", ...}`;
the response repeats `#`. An unknown command gets an empty reply.

| Command | Fields | Reply |
|---|---|---|
| `ping` | (none) | `{"pong": true}` |
| `get_plugins` | (none) | `{<id>: {name, description, author, version, error, enabled}}` |
| `enable_plugin` / `disable_plugin` / `reload_plugin` / `remove_plugin` | `plugin_id` | `{}` at once (or `error`); the work runs later on the UI thread |
| `write_plugin` | `plugin_id`, `content` (full source) | `{}` at once; install + enable run later |
| `start_debugger` | `host`, `port`, `platform` (`vscode`/`pycharm`) | `status` or `error` |
| `stop_debugger` | `platform` | `status` |
| `elyx_ping`, `get_elyx_plugins`, `elyx_compare_folder`, `elyx_changes` | `data` = base64(zlib(JSON)) | `data`, same encoding |

* Manage and write commands do not report the load result. Read it in logcat
  or on the plugin page; `get_plugins` shows `error` once the load finished.
* `write_plugin` installs under the `__id__` written in `content`. `plugin_id`
  only names it in logs and for the enable step, so keep the two equal.
* The Elyx commands exist only while the Elyx engine is loaded, and the plugin
  must already be installed from an archive with the same `id`.
* `elyx_compare_folder` payload: `{"plugin_id": "...", "data": {"<relpath>":
  "<md5 hex>"}}`. Reply: `{"created": [...], "modified": [...], "deleted":
  [...]}` from the device's side (`created` = missing on the device, `deleted` =
  only on the device).
* `elyx_changes` payload: `{"plugin_id": "...", "changes": [{"#": "created",
  "path": "src/plugin.py", "is_directory": false, "content": "<base64>"}]}`.
  Event types `created|modified|deleted|moved` (`dest_path` for moved). Elyx
  writes the files, unloads, reloads and replies `success` + `errors` after the
  reload.
* Send new files as `created`. SDK 1.4.6.5 runs `mkdirs()` on the target path
  itself for `modified` and `moved`: a `modified` file that does not exist yet
  becomes an empty directory and the write fails, and `moved` puts the file
  inside a new directory. Use `modified` only for files that exist on the
  device, and send a move as `deleted` + `created`.

`scripts/devserver_client.py` in this skill covers `ping`, `get_plugins`,
`write_plugin`, `reload/enable/disable/remove_plugin` and `elyx-push`, which
compares the project with the device, sends only new and changed files (the
same file set `build_elyx.py` packs) and reloads. Files that exist only on the
device are kept unless you pass `--delete`.

Single-file plugins live in `<app files>/plugins/<id>.py`, Elyx plugins in
`<app files>/plugins/ElyxPlugins/<id>/` (`<app files>` =
`/data/user/0/com.exteragram.messenger/files`).

Debugger: with `vscode` the app runs `debugpy.listen((host, port))`, so the
phone listens: `adb forward tcp:5678 tcp:5678`, then attach. With `pycharm` the
app connects out to the IDE (`pydevd_pycharm.settrace(host, port)`): start the
PyCharm debug server, `adb reverse tcp:<port> tcp:<port>`, pass
`host` = `127.0.0.1`. PyCharm debugging stops on app pause and restarts on
resume.

VS Code `launch.json`:

```json
{"name": "Attach exteraGram", "type": "debugpy", "request": "attach",
 "connect": {"host": "127.0.0.1", "port": 5678},
 "pathMappings": [{"localRoot": "${workspaceFolder}",
                   "remoteRoot": "/data/user/0/com.exteragram.messenger/files/plugins"}]}
```

For an Elyx plugin, set `remoteRoot` to `.../files/plugins/ElyxPlugins/<id>`.
The dev server can rewrite plugin code, so keep developer mode on only while
developing.

## Logs

```
adb logcat -s plugin.<id>                  # your logger
adb logcat -s plugin.<id> pysdk python.stderr AndroidRuntime
adb logcat *:E
```

Load errors are also shown on the plugin's page in the app.

## Offline testing on desktop

The SDK isn't available off-device. For logic tests, stub `base_plugin`,
`android_utils`, `client_utils`, `java`, `org.*` with `types.ModuleType` +
`MagicMock` in `sys.modules`, then import the plugin and call methods. Always
syntax-check against 3.11: `ast.parse(src, feature_version=(3, 11))`
(`scripts/check_plugin.py` does this).

## Publishing

### Telegram channel repository
Post files as documents in a public channel. Catalog reads the latest 2000
documents; `.plugin` ≤ 2 MB, archives ≤ 10 MB; same `id` = versions, newest
post/edit wins; editing a post's file publishes an update.
Share: `https://t.me/exteraPluginRepo?c=<channel_username>`.
(Files from official/trusted channels avoid the "unknown source" badge.)

### Git repository
`extera-plugins.json` at repo root (or the dir the URL points to):

```json
{"schema": 1, "name": "My Plugins", "description": "...", "author": "@you",
 "homepage": "https://github.com/you/my-plugins",
 "plugins": [{"id": "x", "name": "X", "version": "1.2.0",
              "file": "plugins/x/x.plugin", "sha256": "<lowercase hex>", "size": 18342,
              "description": "...", "author": "@you", "icon": "exteraPlugins/1",
              "app_version": ">=13.2.2", "sdk_version": ">=1.4.5.3",
              "requirements": "", "category": ["tools"],
              "updated_at": "2026-10-01T12:00:00Z"}]}
```

* Index: `schema` must be `1`, `name` is required, the file is ≤ 1 MiB,
  `homepage` is used only when it is `https://`.
* Required per plugin: `id, name, version, file, sha256` (lowercase hex),
  `size` > 0. `category` takes at most 3 values; `updated_at` is ISO 8601.
  When two entries share an `id`, the first one wins.
* `file` relative to the index URL (or https URL). size+sha256 must match,
  and `id`/`version` inside the file must match the entry.
* Version compare: numeric components, suffixes ignored.
* URLs users paste: `https://github.com/{o}/{r}`, `/tree/{ref}`,
  `/tree/{ref}/{dir}`, or any raw `https://…/extera-plugins.json`.
  Share: `https://t.me/exteraPluginRepo?git=<urlencoded repo url>`.
* App refreshes ≤ every 10 min; jsDelivr mirror fallback when a `{ref}` is named.
* Git-repo plugins install as "unknown source" (needs Unknown sources enabled;
  security analysis shown).
* Generate the index with `scripts/build_index.py` (this skill), never by hand.
