# Files, file-open handlers, intents/deeplinks, dependencies

## file_utils

```python
from file_utils import (get_plugins_dir, get_cache_dir, get_files_dir, get_images_dir,
    get_videos_dir, get_audios_dir, get_documents_dir, ensure_dir_exists, list_dir,
    read_file, write_file, read_file_bytes, write_file_bytes, delete_file, FilesController)

data_dir = os.path.join(get_plugins_dir(), "my_plugin_data")
ensure_dir_exists(data_dir)
write_file(os.path.join(data_dir, "cfg.txt"), "enabled=true")
text = read_file(path)                  # None on failure (logged)
files = list_dir(get_images_dir(), recursive=False, include_files=True,
                 include_dirs=False, extensions=[".jpg", ".png"])
delete_file(path)                       # True / False
```

Store mutable data in your own folder (named after the plugin id). Bundled Elyx
assets are read-only. Do file I/O off the UI thread.

## Custom file-open handlers (`FilesController`)

```python
def on_zip(args):            # FilesController.OnClickArgs
    self.logger.info("%s from %s", args.file_name, args.place)   # also .file (java.io.File), .message, .activity, .parent_fragment

info = FilesController.FileInfo(
    ext="zip",
    on_click=on_zip,
    whitelist_places=[FilesController.Place.ChatActivity],   # or blacklist_places, not both
    get_icon=(lambda: drawable) if FilesController.SUPPORT_ICONS else None,
)
self.add_file_hook(info)            # plugin-scoped (SDK 1.4.6.x) — auto-removed
# global alternative: secret = FilesController.register(info); FilesController.unregister("zip", secret)
```

Places: `UNKNOWN`, `ChatActivity`, `FilteredSearchView`, `SharedMediaLayout`,
`SearchDownloadsContainer`, `ChannelAdminLogActivity`.
Errors: `ExtensionAlreadyRegistered`, `ExtensionNotRegistered`, `SecretInvalid`.

## Intents / deeplinks (`intents`, app ≥ 12.6.4)

```python
from intents import IntentsManager as IM
from base_plugin import IntentHookType

def on_chat_link(id):                       # receives only the names it declares
    self.logger.info("chat %s", id)
    return True                              # before-handler: True stops later handlers AND the app

info = IM.HandlerInfo(callback=on_chat_link, scheme="tg", host="chat",
                      required_path_args_names=["id"], priority=0)
self._intent = self.add_intent_hook(info, IntentHookType.BEFORE)   # plugin-scoped
self.remove_intent_hook(self._intent)
```

Global API (survives your plugin unless you unhandle it):
`h = IM.new_global_before_handler(...)` / `IM.new_global_after_handler(...)`,
`h.unhandle()` or `IM.unhandle(h.handler_id)`. The official docs show keyword
form `new_global_before_handler(callback, scheme=..., host=...)`; the 1.4.6.5
stubs declare `new_global_before_handler(info: HandlerInfo)`. Prefer
`HandlerInfo` and verify on device.

Filters (matched in Java): `scheme`, `host`, `path` (auto `/`, supports
`"/user/{user_id}"` templates), `required_path_args_names` (= required query
args), `action`, `whitelist_flags`, `blacklist_flags`, `type`, `categories`,
`priority` (ascending).

Callback parameters by name: `intent`, `scheme`, `host`, `path`, `query_args`,
`action`, `flags`, `type`, `categories`, every query arg, every path variable;
`**kwargs` gets all, `*args` gets the standard bundle in that order.
Only before-handlers can stop handling (return exactly `True`).
`IM.parse("tg://chat?id=1")` → `{"scheme","host","path"?, "query"?}`.

## Dependencies

* Pre-installed: `requests`, `beautifulsoup4`, `lxml`, `pillow`, `PyYAML`,
  `packaging`, `debugpy` (+ stdlib of Python 3.11).
* Single-file: `__requirements__ = ["tinydb>=4.8"]` (PEP 508). Elyx:
  `requirements: "tinydb>=4.8"` in metainfo, or bundle `wheels/*.whl`
  (rename the wheel when contents change), or vendor pure-Python source.
* Only pure-Python `-none-any` wheels from PyPI. No numpy/pandas/cryptography/
  opencv. Libraries are shared between plugins → version conflicts possible;
  keep constraints loose. Install needs network.
* Other plugins: Elyx `requires: {other_id (1.2.0): https://…}` checks presence
  only; there is no stable import API between plugins.
