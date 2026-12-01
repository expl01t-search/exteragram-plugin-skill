# Anti-patterns: what not to write

Each entry shows the mistake and the fix. `scripts/check_plugin.py` catches the
ones marked **[checker]**.

## Metadata

**Computed metadata [checker].** The loader reads metadata with `ast` and never
runs the file.

```python
__version__ = ".".join(["1", "0"])      # plugin fails to load
__description__ = f"{NAME} plugin"      # same
```
```python
__version__ = "1.0.1"
__description__ = "Hides typing status"
```

**Changing `__id__` between releases.** A new id is a new plugin: settings,
dependencies and update tracking are lost. Keep the id, bump `__version__`.

**`-` in the id.** Single-file plugins accept it, Elyx rejects it. Use `_`.

## Hooks

**Hook method without registration [checker].**

```python
class P(BasePlugin):
    def pre_request_hook(self, name, account, req):   # never called
        ...
```
```python
class P(BasePlugin):
    def on_plugin_load(self):
        self.add_hook("TL_messages_setTyping")
    def pre_request_hook(self, name, account, req):
        ...
```

**A branch that returns nothing [checker].** Every path of a hook returns a
`HookResult`; end the method with `return HookResult()`. An `if` with no `else`
as the last statement is the usual case:

```python
def pre_request_hook(self, name, account, req):
    if name == "TL_messages_setTyping":
        return HookResult(strategy=HookStrategy.CANCEL)
    # every other request falls through and returns None
```

**Assuming `params.message` is text.** Media sends pass `None`.
Check `isinstance(getattr(params, "message", None), str)`.

**Modifying without saying so.** Changing `request.offline = True` and returning
`HookResult()` may be ignored. Return
`HookResult(strategy=HookStrategy.MODIFY, request=request)`.

**`MODIFY_FINAL` by default [checker].** It stops every other plugin from seeing the
event. Use `MODIFY` unless you must win.

**A hook on a hot Java method with no filter.** `View.setBackground`,
`onDraw`, `onMeasure`, `getItemCount` run thousands of times a second; a Python
callback on each call freezes scrolling. Add `HookFilter`s or
`HookFilter.Condition`, or hook a narrower method (see `java-hooks.md`).

**Hooking a method that the build does not have.**

```python
self.hook_method(get_method("org.telegram.ui.X", "foo"), H())   # get_method → None → error
```
```python
m = get_method("org.telegram.ui.X", "foo")
if m is None:
    self.logger.warning("X.foo not found, feature disabled")
else:
    self.hook_method(m, H())
```

## Threads and accounts

**Blocking work in a hook or click handler [checker for `time.sleep`, `requests.*`
in a hook and in methods/functions the hook calls directly].**

```python
def on_send_message_hook(self, account, params):
    r = requests.get(url)        # freezes sending
```
```python
def on_send_message_hook(self, account, params):
    run_on_queue(lambda: self._fetch(url, account))
    return HookResult()
```

**Touching views off the UI thread.** Wrap view and dialog work in
`run_on_ui_thread`. `BulletinHelper` already does this.

**Replying from the on-screen account.** In a hook, `send_text(peer, ...)`
without `account=` uses whatever account is selected in the UI. Use
`self.client(account).send_text(...)`.

**Telethon-style or `asyncio` code [checker].** Telethon, Pyrogram and aiogram
are not available, and no SDK API runs coroutines for you. Use `run_on_queue`,
`send_request` callbacks and `client_utils`.

## Lifecycle and state

**Work at import time.** Threads, timers, network or hooks started at module
level run before the plugin is enabled and survive reloads. Start them in
`on_plugin_load`.

**No cleanup.** Observers (`NotificationCenter.addObserver`), receivers,
threads, timers and views you changed are not removed by the host. Undo them in
`on_plugin_unload`.

**Delayed callbacks that outlive the plugin.** `run_on_ui_thread(fn, 500)`
after unload touches dead state. Guard with a generation counter or
`self.stop_event`.

**Big data in settings.** Settings are for flags and short values. Caches,
history and downloads go to files under your own folder (`file_utils`).

**`import_settings` for a partial update.** It replaces the whole store and
wipes other keys. Merge with `export_settings()` first.

## Settings UI

**Factories created inside `create_settings` [checker].** Each `SimpleSettingFactory`
stays registered until unload, so building one per page open leaks memory.
Create it once at module level.

**`reload_settings=True` on every change.** It rebuilds the page and resets
scroll and sliders. Use it only when the set of rows changes.

**Mismatched keys.** `Switch(key="enabled")` and `get_setting("enable")` read
different values. Keep keys in constants.

## Java interop

**Unsigned colour literals [checker].** `paint.setColor(0xFF2196F3)` overflows
Java `int`. Convert to signed (`references/pitfalls.md`).

**`find_class(...).getDeclaredMethod(...)` [checker].** `find_class` returns a
Python proxy; use `get_method`.

**Exceptions escaping a Java callback.** An exception in a proxy method or
listener reaches Java. Wrap the body in `try/except` and log it.

**Silent `except: pass`.** It hides the reason a feature does nothing. Log with
`self.logger.exception(...)` at least once.

## Logging

**`print()` or `self.log()` [checker].** Use `self.logger.<level>()`; the
output gets a `plugin.<id>` tag and levels.

**f-strings in logger calls [checker].** `self.logger.debug(f"x={x}")` builds the
string even when DEBUG is off. Write `self.logger.debug("x=%s", x)`.

## Elyx

**Wrapper folder in the archive [checker].** `my_plugin/refmap.yml` inside the
ZIP is not found. Zip the folder's contents or use `scripts/build_elyx.py`.

**`importlib.import_module` for local modules [checker].** It bypasses Elyx
isolation. Use `elyx.import_module`.

**Local packages named `ui`, `java`, `android`, `json`, `typing` [checker].**
They shadow SDK or stdlib modules.

**Importing `elyxcore` internals [checker].** Only `elyx` is public; private modules
change without notice.

**Reusing a wheel filename with new contents.** Elyx caches by filename. Bump
the version in the wheel name.

## Security and distribution

**Hiding code from the install-time analyzer [checker for `exec`/`eval`/`compile`/`__import__`,
`getattr`/`setattr` with a computed name, DEX class loaders, `System.loadLibrary`, `ctypes`].**
Obfuscation, `exec` of downloaded code, native libraries and tampering with
other plugins are reported to the user and break trust. Keep the code readable
and explain why MVEL, network access or a DEX is needed. A computed
`getattr(obj, name)` shows up as dynamic attribute access; use a literal name
or a dict of handlers. The DEX warning is expected for a DEX plugin; follow
`dex-plugins.md` and say why in the description.

**Loading DEX from shared storage or the network.** Any app can replace a file
in `/storage/emulated/0/...`, and a downloaded DEX is code nobody reviewed. Ship
the DEX inside the Elyx archive (`dex-plugins.md`).

**Secrets in the source.** API keys and tokens in a `.plugin` are public to
anyone who installs it. Ask the user for them in settings instead.
