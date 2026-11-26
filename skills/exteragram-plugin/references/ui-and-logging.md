# UI helpers, Android helpers, logging, text formatting

## android_utils

```python
from android_utils import run_on_ui_thread, R, OnClickListener, OnLongClickListener, copy_to_clipboard

run_on_ui_thread(fn, delay=0)             # any view/dialog work; delay in ms
view.post(R(lambda: ...))                 # R(fn) → java.lang.Runnable
button.setOnClickListener(OnClickListener(lambda v: ...))
button.setOnLongClickListener(OnLongClickListener(lambda v: True))   # must return bool
copy_to_clipboard("text")                 # + standard "copied" bulletin
```

Check the current thread:
`from android.os import Looper; Looper.myLooper() == Looper.getMainLooper()`.

Elyx also exports `OnClickListener`, `Runnable`, `Callback`, `Callback2`,
`Callback3`, `CallbackReturn` (for `Utilities.Callback*`) and `gen` / `gen2` to
build proxies for any one-/multi-method Java interface. Outside Elyx use
`from java import dynamic_proxy` (Chaquopy):

```python
from java import dynamic_proxy
from android.content import DialogInterface

class OnDismiss(dynamic_proxy(DialogInterface.OnDismissListener)):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
    def onDismiss(self, dialog):
        self.fn(dialog)
```

Exceptions thrown from a Python proxy method cross into Java and can crash the
app, so wrap bodies in `try/except` and log.

## Dialogs: `ui.alert.AlertDialogBuilder`

```python
from ui.alert import AlertDialogBuilder
from client_utils import get_last_fragment

fragment = get_last_fragment()
activity = fragment.getParentActivity() if fragment else None
if activity:
    b = AlertDialogBuilder(activity)                  # ALERT_TYPE_MESSAGE
    b.set_title("Title")
    b.set_message("Body")
    b.set_positive_button("OK", lambda bld, which: bld.dismiss())
    b.set_negative_button("Delete", lambda bld, which: self._delete())
    b.make_button_red(AlertDialogBuilder.BUTTON_NEGATIVE)
    b.show()
```

* Types: `ALERT_TYPE_MESSAGE`, `ALERT_TYPE_LOADING` (`set_progress(0..100)`),
  `ALERT_TYPE_SPINNER`.
* `set_items(items, listener(bld, index), icons=None)`, `set_view(view, height=-2)`,
  `set_neutral_button`, `set_on_dismiss_listener(fn(bld))`,
  `set_on_cancel_listener`, `set_on_back_button_listener`,
  `set_top_image(res_id, bg)`, `set_top_drawable`, `set_top_animation(res_id, size, auto_repeat, bg)`,
  `set_dim_enabled`, `set_blurred_background(blur, behind=True)`,
  `set_cancelable` / `set_canceled_on_touch_outside` (call after `create()`/`show()`),
  `get_dialog()`, `get_button(type)`, `create()`, `dismiss()`.
* A builder makes one dialog; create a new builder for each show.
* Always on the UI thread.

Bottom sheets / custom layouts: build an Android `View` and use `set_view`, or
use Telegram's `org.telegram.ui.ActionBar.BottomSheet` via `BottomSheet.Builder`.

## Bulletins: `ui.bulletin.BulletinHelper`

Thread-safe (posts to UI thread itself). Fragment optional.

```python
from ui.bulletin import BulletinHelper
from org.telegram.messenger import R as R_tg

BulletinHelper.show_info("Saved")
BulletinHelper.show_error("Failed")
BulletinHelper.show_success("Done")
BulletinHelper.show_simple("Working…", R_tg.raw.timer)
BulletinHelper.show_two_line("Downloaded", "Saved to gallery", R_tg.raw.ic_download_done)
BulletinHelper.show_with_button("Updated", R_tg.raw.info, "Open", on_click, duration=BulletinHelper.DURATION_PROLONG)
BulletinHelper.show_undo("Moved to trash", on_undo=undo, on_action=commit)
BulletinHelper.show_copied_to_clipboard()
BulletinHelper.show_link_copied()
BulletinHelper.show_file_saved_to_gallery(is_video=False, amount=1)
BulletinHelper.show_file_saved_to_downloads("MUSIC", amount=3)
```

Durations: `DURATION_SHORT` 1500, `DURATION_LONG` 2750, `DURATION_PROLONG` 5000 ms.
Lottie icons: `org.telegram.messenger.R.raw.*` (see
`TMessagesProj/src/main/res/raw/` in Telegram sources). Check existence with
`getattr(R_tg.raw, "name", None)`, because names differ between app builds.

## Logging: `self.logger` (`log_utils`)

```python
self.logger.verbose / debug / info / warning / error("fmt %s", arg)
try: ...
except Exception:
    self.logger.exception("Failed to process %s", name)
self.logger.error("Request failed", exc_info=err)
self.logger.dump(obj, "label", depth=3, max_items=20)    # TLRPC/Java/Python object tree
with self.logger.timed("Load stickers"): ...
net = self.logger.child("net")                           # tag plugin.<id>.net
from log_utils import LogLevel, get_logger, dump
self.logger.level = LogLevel.VERBOSE   # or LogLevel.OFF, None (default)
self.logger.add_handler(fn(record))    # record.level/tag/message/location/traceback/created/text
logger = get_logger(__name__)          # in helper modules
```

* Logcat tag `plugin.<id>`: `adb logcat -s plugin.my_plugin`.
* Default level: DEBUG when developer mode is on, INFO otherwise.
* Use `%s` args, not f-strings. `%s` args are formatted only when the level is
  enabled; an f-string is built on every call, which costs time in hooks.
* Wrappers: pass `stacklevel=2`. Long messages are split automatically.
* `dump()` reads only fields, never getters, so it is safe to call.
* Legacy `android_utils.log()` / `self.log()` still work (debug level, generic tag).

## Text formatting

`send_*` helpers accept `parse_mode`. Manual parsing:

```python
from extera_utils.text_formatting import parse_text
parsed = parse_text("<b>Bold</b> <a href='https://x.y'>link</a>", parse_mode="HTML", is_caption=False)
# {"message": "Bold link", "entities": [TLRPC.MessageEntity, ...]}
```

HTML: `b/strong, i/em, u, s/del/strike, a href, code, pre language=, spoiler/tg-spoiler,
blockquote [expandable|collapsed], emoji id=`.
Markdown: `*bold*`, `_italic_`, `__underline__`, `~strike~`, `||spoiler||`,
`` `code` ``, fenced blocks with language, `[text](url)`,
`![alt](tg://emoji?id=123)`, `> quote`, `**> expandable quote`.

## Common Telegram UI building blocks

* `AndroidUtilities.dp(x)` converts dp to px (`org.telegram.messenger.AndroidUtilities`).
* `LayoutHelper.createFrame(w, h, gravity, l, t, r, b)` /
  `createLinear(...)`; `-1` = MATCH_PARENT, `-2` = WRAP_CONTENT.
* `Theme.getColor(Theme.key_...)` for themed colours; listen for theme changes
  (`NotificationCenter.didSetNewTheme`, global) if you cache colours.
* `BackupImageView`, `MediaDataController.setPlaceholderImageByIndex(view, pack, index, "100_100")`
  to show a sticker as an icon.
* `LocaleController.getString(R.string.X)` for Telegram's own localized strings.
