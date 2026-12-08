# BasePlugin: lifecycle, event hooks, menu items

```python
from base_plugin import (
    BasePlugin, AppEvent, HookResult, HookStrategy,
    MenuItemData, MenuItemType,
)
```

## Lifecycle

| Method | When |
|---|---|
| `__init__(self)` | object creation: call `super().__init__()`, only init fields |
| `on_plugin_load(self)` | plugin enabled or restored at app start: register hooks, menu items, observers |
| `on_plugin_unload(self)` | disabled / app shutting down / reload: stop your own work |
| `on_app_event(self, event_type)` | `AppEvent.START`, `STOP`, `PAUSE` (background), `RESUME` |
| `create_settings(self) -> list` | settings screen rows (see `settings-ui.md`) |

Useful members (SDK 1.4.6.x): `self.id`, `self.name`, `self.version`,
`self.enabled`, `self.logger`, `self.stop_event` (a threading-style event set on
unload; check it in long loops), `self.register_cleanup(fn)` (called on
unload), `self.client(account=None)`.

Do not start work at module import time. Elyx reloads clear plugin modules but
not process-global state (threads, Java listeners, monkey patches).

Delayed work: `run_on_ui_thread(fn, delay)`, `run_on_queue(fn, queue, delay)`,
`send_request(req, fn)` and `R(fn)` bind `fn` to the plugin. On unload pending
callbacks are dropped and requests in flight are cancelled. `run_on_ui_thread`
and `run_on_queue` return a handle with `.cancel()` (`send_request` returns the
request id). `run_on_queue` called inside a hook keeps that hook's account for
`fn`:

```python
def on_plugin_load(self):
    self._refresh_task = run_on_ui_thread(self._refresh, 500)   # dropped on unload

def _restart(self):
    self._refresh_task.cancel()
```

Raw Java callbacks are not bound: `AndroidUtilities.runOnUIThread` with your own
`Runnable`, `Handler.postDelayed`, `threading.Timer`, `NotificationCenter`
observers. Guard those:

```python
def on_plugin_load(self):
    self._gen = getattr(self, "_gen", 0) + 1
    gen = self._gen
    self._timer = threading.Timer(5, lambda: gen == self._gen and self._tick())
    self._timer.start()

def on_plugin_unload(self):
    self._gen = getattr(self, "_gen", 0) + 1
    self._timer.cancel()
```

## Settings storage helpers

```python
self.get_setting(key, default=None)
self.set_setting(key, value, reload_settings=False)   # True → rebuild open settings page
self.export_settings() -> dict
self.import_settings(d, reload_settings=True)         # REPLACES all settings
```

`import_settings` replaces the whole store. To update several keys at once:
`self.import_settings({**self.export_settings(), **changes}, reload_settings=False)`.

## Telegram event hooks

Register in `on_plugin_load`:

```python
self.add_hook("TL_messages_setTyping")                 # exact TL class name
self.add_hook("TL_messages_send", match_substring=True)  # substring match
self.add_hook("TL_updateNewMessage")                   # update name
self.add_on_send_message_hook(priority=0)
self.remove_hook("TL_messages_setTyping")
```

Handlers (all must return `HookResult`):

```python
def pre_request_hook(self, request_name: str, account: int, request) -> HookResult
def post_request_hook(self, request_name: str, account: int, response, error) -> HookResult
def on_update_hook(self, update_name: str, account: int, update) -> HookResult
def on_updates_hook(self, container_name: str, account: int, updates) -> HookResult
def on_send_message_hook(self, account: int, params) -> HookResult
```

`HookResult(strategy=..., request=..., response=..., update=..., updates=..., error=..., params=...)`

| Strategy | Meaning |
|---|---|
| `HookStrategy.DEFAULT` (`HookResult()`) | leave unchanged |
| `HookStrategy.CANCEL` | drop the request / update / send (ignored by `post_request_hook`) |
| `HookStrategy.MODIFY` | use the modified object put in the matching field |
| `HookStrategy.MODIFY_FINAL` | modified, and no other plugin processes this event |

How the engine applies the result:

* The hook gets the live Java object. Edits made in place (`request.offline =
  True`) stay even with `HookResult()`; still return `MODIFY` with the object
  so the intent is clear. A new object you build is used only with `MODIFY` /
  `MODIFY_FINAL` and the right field; a wrong type in that field is logged and
  ignored.
* `MODIFY` with the field left empty keeps the current object.
* Returning `None` counts as `DEFAULT`. An exception in the hook is logged and
  the event goes on unchanged (in-place edits made before it remain).
* `post_request_hook` reads only `MODIFY` / `MODIFY_FINAL` with `response=`
  and/or `error=`. To block a request, cancel it in `pre_request_hook`.
* Plugins run by hook `priority` (higher first), then by plugin id.
  `MODIFY_FINAL` stops the chain after your plugin.

Example (ghost mode):

```python
TYPING = ("TL_messages_setTyping", "TL_messages_setEncryptedTyping")

class Ghost(BasePlugin):
    def on_plugin_load(self):
        for n in TYPING:
            self.add_hook(n)
        self.add_hook("TL_account_updateStatus")

    def pre_request_hook(self, request_name, account, request):
        if request_name in TYPING and self.get_setting("no_typing", True):
            return HookResult(strategy=HookStrategy.CANCEL)
        if request_name == "TL_account_updateStatus" and self.get_setting("offline", True):
            request.offline = True
            return HookResult(strategy=HookStrategy.MODIFY, request=request)
        return HookResult()
```

`on_send_message_hook` params = `SendMessagesHelper.SendMessageParams`;
`params.message` can be `None` for media sends, so check `isinstance(str)`.
Common fields: `peer`, `message`, `caption`, `entities`, `replyToMsg`,
`replyMarkup`, `scheduleDate`, `notify`, `photo`, `document`, `path`.

TL names come from `org.telegram.tgnet.TLRPC` (`TL_messages_sendMessage`,
`TL_updateNewMessage`, `TL_updates`, `TL_updateShort`, …). Schema:
https://corefork.telegram.org/schema (may lag the app).

Hooks fire for every logged-in account, including background ones. Anything
you send/read in response must use `account` (see `client-utils.md`).

## Menu items

```python
self.item_id = self.add_menu_item(MenuItemData(
    menu_type=MenuItemType.MESSAGE_CONTEXT_MENU,
    text="Log message",
    on_click=self.on_msg,           # receives dict context
    on_long_click=None,             # optional, same context
    icon="msg_info",                # Telegram drawable name
    subtext="Debug helper",
    item_id="log_msg",              # optional stable id
    condition=None,                 # optional MVEL visibility expression
    priority=10,                    # bigger = earlier
))
self.remove_menu_item(self.item_id)  # also auto-removed on unload
```

`MenuItemType`: `MESSAGE_CONTEXT_MENU`, `DRAWER_MENU`, `MAIN_MENU`,
`CHAT_ACTION_MENU`, `PROFILE_ACTION_MENU`. `MAIN_MENU` also shows the
`DRAWER_MENU` items, so register an item in only one of the two.

Context keys (depend on menu): `account`, `context`, `fragment`, `dialog_id`,
`user`, `userId`, `userFull`, `chat`, `chatId`, `chatFull`, `encryptedChat`,
`message` (MessageObject), `groupedMessages`, `botInfo`. Log
`list(context.keys())` while developing.

Menu click handlers run on the UI thread; move network/file work to
`run_on_queue`.

## Other registration helpers (SDK 1.4.6.x stubs)

```python
self.add_file_hook(FilesController.FileInfo(...))        # plugin-scoped file handler
self.remove_file_hook(ext, secret)
self.add_intent_hook(IntentsManager.HandlerInfo(...), IntentHookType.BEFORE)  # from base_plugin
self.remove_intent_hook(handle_or_id)
```

The host removes these with the plugin, so prefer them over global registration.
See `files-intents-deps.md`.

For Xposed method hooking (`hook_method`, `hook_call_site`, …) see `java-hooks.md`.
