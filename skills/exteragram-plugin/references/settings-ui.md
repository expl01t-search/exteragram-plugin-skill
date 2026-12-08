# Settings screen (`ui.settings`)

Implement `create_settings(self) -> list` and return dataclass rows. Keys are
the same keys used by `get_setting` / `set_setting` (and Elyx `settings`).

```python
from ui.settings import Header, Divider, Switch, Selector, Input, Text, EditText, Custom, SimpleSettingFactory
```

| Row | Required | Optional |
|---|---|---|
| `Header(text)` | text | (none) |
| `Divider(text=None)` | (none) | caption text |
| `Switch(key, text, default: bool)` | key, text, default | `subtext`, `icon`, `on_change(bool)`, `on_long_click(view)`, `link_alias` |
| `Selector(key, text, default: int, items: list[str])` | all four | `icon`, `on_change(int)`, `on_long_click`, `link_alias` |
| `Input(key, text, default="")` | key, text | `subtext`, `icon`, `on_change(str)`, `on_long_click`, `link_alias` |
| `Text(text)` | text | `subtext`, `icon`, `accent`, `red`, `on_click(view)`, `on_long_click`, `create_sub_fragment`, `link_alias` |
| `EditText(key, hint)` | key, hint | `default`, `multiline`, `max_length`, `mask`, `on_change(str)` |
| `Custom()` | one of `item` / `view` / `factory` | `factory_args`, `on_click`, `on_long_click`, `create_sub_fragment`, `link_alias` |

* `icon` = Telegram drawable name (`"msg_settings"`, `"msg_info"`, `"msg_edit"`,
  `"msg_list"`, `"msg_text"`, `"msg_error"`, `"msg_arrow_forward"`, …).
* `create_sub_fragment=lambda: [...]` on `Text`/`Custom` opens a nested page.
  The host calls it on the plugins queue, not the UI thread.
* `link_alias` enables a copyable deeplink to that row.
* How a change is applied (`Switch`, `Selector`, `Input`, `EditText`): the host
  saves the new value, calls `on_change(value)` on the plugins queue (a
  background thread, not the UI thread), then runs `create_settings()` again and
  refreshes the open page. So rows that depend on another value just read it
  with `get_setting` and build the list conditionally; no `set_setting` or
  `reload_settings=True` is needed in `on_change`. `EditText` saves after a
  short typing pause. An exception in `on_change` goes to the app log.
* Touch views from `on_change` only through `run_on_ui_thread`. Slow work there
  delays the page refresh, so move it to `run_on_queue`.
* `reload_settings=True` is for writes made elsewhere (a menu item, a hook, a
  `Text` `on_click`) that change which rows exist.

```python
def create_settings(self):
    mode = self.get_setting("mode", 0)
    rows = [
        Header(text="General"),
        Switch(key="enabled", text="Enable", default=True, icon="msg_settings"),
        Selector(key="mode", text="Mode", default=0, items=["Simple", "Advanced"]),
    ]                                   # changing "mode" re-runs create_settings
    if mode == 1:
        rows.append(Input(key="template", text="Template", default="Hello, {name}!"))
    rows += [
        Divider(text="Values are applied immediately."),
        Text(text="Advanced", icon="msg_arrow_forward", create_sub_fragment=self._advanced),
        Text(text="Reset", icon="msg_delete", red=True, on_click=lambda v: self._reset()),
    ]
    return rows
```

## Custom rows

1. Existing Telegram item: `Custom(item=UItem.asShadow("text"))`
   (`org.telegram.ui.Components.UItem`).
2. Ready view: `Custom(view=some_view)`, for simple static views only.
3. Recyclable row: `SimpleSettingFactory` (recommended).

```python
from android.view import Gravity
from android.widget import LinearLayout, TextView
from org.telegram.messenger import AndroidUtilities
from org.telegram.ui.Components import LayoutHelper
from ui.settings import Custom, SimpleSettingFactory

def create_view(context, list_view, current_account, class_guid, resources_provider):
    root = LinearLayout(context)
    root.setOrientation(LinearLayout.VERTICAL)
    root.setGravity(Gravity.CENTER)
    pad = AndroidUtilities.dp(16)
    root.setPadding(pad, pad, pad, pad)
    root.addView(TextView(context), LayoutHelper.createLinear(-2, -2))
    return root

def bind_view(view, item, divider, adapter, list_view):
    view.getChildAt(0).setText("Tap me")

def on_click(plugin, item, view):
    from ui.bulletin import BulletinHelper
    BulletinHelper.show_info("Hello from %s" % plugin.getName())

CARD = SimpleSettingFactory(create_view, bind_view, is_clickable=True, on_click=on_click)

# in create_settings:
Custom(factory=CARD.instance.java)     # or CARD(link_alias="card"), CARD("arg1", 2) → factory_args
```

Callbacks: `create_view(context, list_view, current_account, class_guid, resources_provider) -> View`,
`bind_view(view, item, divider, adapter, list_view)`, optional
`create_item(plugin, setting, args) -> UItem`, `on_click(plugin, item, view)`,
`on_long_click(plugin, item, view) -> bool`, `attached_view(list_view, view, item)`,
`equals(a, b)`, `content_equals(a, b)`. Keyword-only options:
`is_clickable`, `is_shadow` (draw as a shadow/info row), `create_item`,
`on_click`, `on_long_click`, `attached_view`, `equals`, `content_equals`.

Clicks on a factory row: the factory's `on_click` handles taps and the
`Custom(on_click=...)` of the row is ignored, so put tap logic in the factory
(pass `is_clickable=True`). A row-level `on_long_click` replaces the factory's.
Arguments passed as `CARD("arg1", 2)` reach `bind_view` as `item.object`, a
Java `PyObj` wrapper (unless you supply `create_item`); the Python tuple is
`item.object.obj` (`("arg1", 2)`).

Create factories once at module level. Each factory stays registered until
unload; creating them inside `create_settings` leaks memory. Temporary ones:
`factory.release()`.

Build the view skeleton in `create_view`, put data in `bind_view` (rows are
recycled). Theme colours: `Theme.getColor(Theme.key_windowBackgroundWhiteBlackText)`
etc. (`org.telegram.ui.ActionBar.Theme`) so rows follow light/dark themes.

For full control (real Java subclass of `CustomSetting.Factory`, MVEL hot
methods) see `class-proxy.md`.
