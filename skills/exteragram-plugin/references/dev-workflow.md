# Development workflow, debugging, publishing

## Device setup

1. Recent exteraGram (beta channel has newest SDK).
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

Clients connect to `127.0.0.1:42690` and exchange consecutive UTF-8 JSON
objects: `{"@": "<command>", "#": "<request id>", ...}`; response repeats `#`.

| Command | Fields | Purpose |
|---|---|---|
| `ping` | (none) | test |
| `get_plugins` | (none) | list plugins/state |
| `enable_plugin` / `disable_plugin` / `reload_plugin` / `remove_plugin` | `plugin_id` | manage |
| `write_plugin` | `plugin_id`, `content` (full source) | install/update single-file |
| `start_debugger` | `host`, `port`, `platform` (`vscode`/`pycharm`) | attach debugger |
| `stop_debugger` | `platform` | |
| `elyx_ping`, `get_elyx_plugins`, `elyx_compare_folder`, `elyx_changes` | `data` = base64(zlib(JSON)) | Elyx sync |

`elyx_changes` payload: `{"plugin_id": "...", "changes": [{"#": "modified",
"path": "src/plugin.py", "is_directory": false, "content": "<base64>"}]}`.
Event types: `created|modified|deleted|moved` (`dest_path` for moved). Elyx unloads,
clears modules, reloads, replies `success` + `errors`. Plugin must already be
installed with the same `id`.

`scripts/devserver_client.py` in this skill implements `ping`, `get_plugins`,
`write_plugin`, `reload_plugin` and an Elyx folder push.

Debugger (VS Code `debugpy` attach):

```json
{"name": "Attach exteraGram", "type": "debugpy", "request": "attach",
 "connect": {"host": "127.0.0.1", "port": 5678},
 "pathMappings": [{"localRoot": "${workspaceFolder}",
                   "remoteRoot": "/data/user/0/com.exteragram.messenger/files/plugins"}]}
```

Set up the matching `adb forward/reverse` for the debugger port yourself.
The dev server can rewrite plugin code, so enable it only while developing.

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
              "app_version": ">=12.5.1", "sdk_version": ">=1.4.5.3",
              "requirements": "", "category": ["tools"],
              "updated_at": "2026-10-01T12:00:00Z"}]}
```

* Required per plugin: `id, name, version, file, sha256, size`. ≤ 1 MiB index.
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
