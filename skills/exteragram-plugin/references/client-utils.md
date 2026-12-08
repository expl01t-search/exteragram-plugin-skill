# client_utils: queues, requests, sending, controllers, multi-account

## Threads

```python
from client_utils import run_on_queue, PLUGINS_QUEUE, GLOBAL_QUEUE, get_queue_by_name
from android_utils import run_on_ui_thread

run_on_queue(lambda: work(), PLUGINS_QUEUE, 0)   # default queue = PLUGINS_QUEUE, delay ms
run_on_ui_thread(lambda: update_views(), 250)    # delay ms
```

Queue names: `STAGE_QUEUE`, `GLOBAL_QUEUE`, `CACHE_CLEAR_QUEUE`, `SEARCH_QUEUE`,
`PHONE_BOOK_QUEUE`, `THEME_QUEUE`, `EXTERNAL_NETWORK_QUEUE`, `PLUGINS_QUEUE`.
`get_queue_by_name(name)` → raw `DispatchQueue`.

Typical flow: hook/menu click (UI or network thread) → `run_on_queue(fetch)` →
`run_on_ui_thread(show_result)`. `requests` is pre-installed for HTTP.

## Raw TL requests

```python
from java.lang import Integer
from org.telegram.tgnet import TLRPC
from client_utils import send_request

req = TLRPC.TL_messages_readMessageContents()
req.id.add(Integer(12345))

def done(response, error):
    if error:
        self.logger.warning("failed: %s", error.text)
        return
    self.logger.info("pts=%s", response.pts)

request_id = send_request(req, done, account=account)
```

The callback runs on a network thread with `account` in scope.
Java `ArrayList<Integer>` fields need boxed `Integer(...)` / `Long(...)`.

## Sending and editing

```python
from client_utils import send_text, send_photo, send_document, send_video, send_audio, send_message, edit_message

send_text(peer_id, "**Hi**", parse_mode="Markdown", account=account)
send_text(peer_id, "reply", replyToMsg=msg_obj, account=account)  # extra kwargs → SendMessageParams fields;
# replyToMsg is a MessageObject (e.g. context["message"] in a menu item). An int id
# can't be assigned: the error is logged and the message goes out without the reply.
send_photo(peer_id, "/path/img.jpg", caption="<b>x</b>", high_quality=True, parse_mode="HTML")
send_document(peer_id, "/path/file.zip", caption="zip")
send_video(peer_id, "/path/v.mp4")
send_audio(peer_id, "/path/a.mp3")
send_message({"peer": peer_id, "message": "later", "scheduleDate": 1735689600, "notify": False})
edit_message(message_obj, text="new <b>text</b>", parse_mode="HTML")
edit_message(message_obj, file_path="/path/new.jpg", with_spoiler=True)
```

`parse_mode`: `"HTML"` or `"Markdown"` (case-insensitive) → fills `entities`.
`peer` is a dialog id (users > 0, chats/channels negative as in Telegram
`dialog_id`). `edit_message` needs an `org.telegram.messenger.MessageObject`.

`send_message` dict keys map to `SendMessagesHelper.SendMessageParams`:
`peer, message, caption, photo, document, path, replyToMsg, replyMarkup, params,
notify, scheduleDate, ttl, hasMediaSpoilers, sendingHighQuality`. Values must
have the Java field's type (`replyToMsg`: `MessageObject`, `peer`: `long`).

## Controllers and fragments

```python
from client_utils import (get_last_fragment, get_account_instance, get_messages_controller,
    get_contacts_controller, get_media_data_controller, get_connections_manager,
    get_location_controller, get_notifications_controller, get_messages_storage,
    get_send_messages_helper, get_file_loader, get_secret_chat_helper,
    get_download_controller, get_notifications_settings, get_notification_center,
    get_media_controller, get_user_config)

fragment = get_last_fragment()                   # current BaseFragment (may be None)
activity = fragment.getParentActivity() if fragment else None
me = get_user_config(account).getCurrentUser()
user = get_messages_controller(account).getUser(user_id)
```

All take `account=None` except `get_media_controller()` (global singleton).
`get_messages_storage(account).getDatabase()` → SQLite for custom queries
(run off the UI thread).

## Multi-account (SDK ≥ 1.4.5.0)

All accounts stay connected; hooks fire for background accounts. Helpers called
without `account` use the account selected in the UI, and log a one-time
warning if that differs from the account being handled.

```python
def on_update_hook(self, update_name, account, update):
    if update_name != "TL_updateNewMessage":
        return HookResult()
    client = self.client(account)                 # AccountClient bound to that account
    me = client.get_user_config().getCurrentUser()
    client.send_text(update.message.dialog_id, "auto-reply from %s" % me.first_name)
    return HookResult()
```

* `self.client()` without args follows the current hook scope.
* `get_client(account)`, `get_hook_account()` (None outside callbacks),
  `get_selected_account()`, `account_scope(account)` context manager.
* Scope propagates into `run_on_queue` work scheduled from a hook and into
  `send_request` callbacks. `NotificationCenterDelegate.didReceivedNotification`
  is not auto-scoped; use its `account` argument.
* Intentionally using the on-screen account: pass
  `account=get_selected_account()` explicitly.

Declare `__sdk_version__ = ">=1.4.5.0"` when using these.

## NotificationCenter

```python
from client_utils import NotificationCenterDelegate, get_notification_center
from org.telegram.messenger import NotificationCenter

class Delegate(NotificationCenterDelegate):
    def __init__(self, plugin):
        super().__init__()
        self.plugin = plugin
    def didReceivedNotification(self, id, account, args):
        if id == NotificationCenter.didUpdateConnectionState:
            self.plugin.logger.debug("conn state %s", account)

# on_plugin_load
self._delegate = Delegate(self)
get_notification_center(acc).addObserver(self._delegate, NotificationCenter.didUpdateConnectionState)
# on_plugin_unload — REQUIRED, the host does not remove observers
get_notification_center(acc).removeObserver(self._delegate, NotificationCenter.didUpdateConnectionState)
```

Per-account centers: `NotificationCenter.getInstance(account)`; global events
use `NotificationCenter.getGlobalInstance()`. Observers must be added/removed
on the UI thread.
