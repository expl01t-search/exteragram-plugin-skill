# Pitfalls and field notes

Notes from shipping UI plugins on exteraGram 12.x to 13.2 and SDK 1.4.4 to
1.4.6. Read this before writing Java hooks or touching views.

## Python ↔ Java

* Signed int32: Python ints above `0x7FFFFFFF` overflow when passed to Java
  `int` (colours `0xFFRRGGBB`, flags). Convert:
  ```python
  def int32(v):                       # don't call it jint: that name is java.jint
      v &= 0xFFFFFFFF
      return v - 0x100000000 if v & 0x80000000 else v
  paint.setColor(int32(0xFF2196F3))
  ```
  `Color.argb(...)` / `Theme.getColor(...)` already return signed ints.
* Boxing: `ArrayList<Integer>.add(Integer(5))`, `Long(...)` for long ids;
  plain Python ints may pick the wrong overload (`remove(int)` vs
  `remove(Object)`). Anything that takes `Object` gets a plain Python int as
  `Long`: `set_private_field(obj, "count", 5)` on an `int` field fails and
  returns `False`. Pass `Integer(5)` (`from java.lang import Integer`).
* `get_private_field` returns `None` both for a missing field (no log) and for
  a field that holds `null`. Use `get_field(cls, name)` when you need to know
  which.
* Getter preference: `obj.title` calls `getTitle()` if present (fork
  default). If you need the raw field (or the getter has side effects), use
  `obj.JNGS.title` or `get_private_field(obj, "title")`.
* `find_class` does not return a `Class`. Use `java_class()` / `get_method()` for
  reflection.
* Exceptions in your own `dynamic_proxy` classes and raw Java callbacks
  propagate into Java and can crash the app. Wrap them in `try/except` and log.
  Xposed `before`/`after` callbacks and partial hooks catch and log errors
  themselves, but a failing `replace_hooked_method` returns `null` (see
  `java-hooks.md`).
* Arrays: `from java import jarray, jint; jarray(jint)([1, 2])`.
* None vs null: Java `null` arrives as `None`; `JNone` only appears in `JS`
  safe chains.

## Release APK ≠ GitHub source

* R8 inlines, merges and renames. A method/field you see in
  `exteraSquad/exteraGram` or `DrKLO/Telegram` may not exist in the shipped APK
  (e.g. a small getter inlined into callers, a boolean field removed).
  Always: `m = get_method(...)`; `if m is None: log once + fallback`.
* Prefer detecting features (class presence, method presence) over
  comparing app version numbers.
* Partial hooks (`hook_call_site`) can install successfully yet never fire if
  the call site was rebound/inlined by R8. Count hits in a diagnostics dict
  and keep a whole-method hook as fallback.
* Fragment APIs differ between versions (e.g. `BaseFragment.isPaused()` exists
  while `isResumed()` may not). Probe with `getattr`/`get_method`.
* When the user can, dump the real APK (jadx) and grep instead of guessing.

## Views and rendering

* App code often re-applies its own state every frame (e.g. a setter called in
  a scroll/animation loop replaces your background). Re-applying *after* it
  causes flicker or invisible results; hook the setter and swap or skip the value before
  it runs, filtered to your own views.
* Hot methods (`onDraw`, `dispatchDraw`, `onMeasure`, `setBackgroundColor`,
  `invalidate`, adapter binds) are called thousands of times per second. Never
  enter Python unconditionally there: use `HookFilter.Condition` with a Java
  `WeakHashMap` of tracked objects (`object.containsKey(this)`), or
  `AtomicBoolean` flags you toggle from Python, or MVEL overrides in proxies.
* Throttle bookkeeping (pruning caches, re-scans) to run at most once every few
  hundred ms, using `time.monotonic()`.
* Hold views weakly (`weakref.WeakSet`, Java `WeakHashMap`); fragments get
  destroyed and recreated (theme change, rotation).
* All view work on the UI thread. Hooks may fire on any thread; check
  `Looper.myLooper() == Looper.getMainLooper()` or post with `run_on_ui_thread`.
* Many screens use different action bar implementations across versions (a
  fragment's `actionBar` may be `None`). Guard every field access.
* Respect native features: if the app already provides an effect (e.g. native
  glass/blur shaders in newer builds), detect and yield instead of fighting it.
* Restore everything you changed in `on_plugin_unload` (on the UI thread).

## Settings

* `import_settings(d)` replaces all settings. Merge:
  `self.import_settings({**self.export_settings(), **d}, reload_settings=False)`.
* After a row's `on_change` the host already re-runs `create_settings()` and
  refreshes the page, so don't pass `reload_settings=True` there.
  `reload_settings=True` on writes made elsewhere rebuilds the page, which is
  expensive and resets scroll/seekbars; use it only when the set of rows changes.
* Create `SimpleSettingFactory` objects once (module level).
* Settings values come back as stored types; validate them (`int(...)`, ranges), because
  old versions of your plugin may have stored something else.

## Lifecycle

* `on_plugin_load` may run again without a full process restart (update,
  re-enable). Make it idempotent: unload previous state first.
* SDK helpers bind callbacks to the plugin: `run_on_ui_thread`, `run_on_queue`,
  `send_request` and `R(fn)` drop pending callbacks (and cancel requests in
  flight) on unload; `run_on_ui_thread` / `run_on_queue` return a handle with
  `.cancel()`. Raw Java callbacks are not bound
  (`AndroidUtilities.runOnUIThread` with your own `Runnable`, `Handler`,
  `threading.Timer`, `NotificationCenter` observers): they can fire after
  unload, so guard them with `self.stop_event` or a generation counter.
* Observers/receivers registered directly through Android/Telegram APIs are
  not removed by the host.

## Multi-account

* Hooks fire for background accounts. Use `self.client(account)`; a warning
  "is using account 0 because it is the one selected in the UI" in logs means a
  bug.

## Security analyzer & trust (install sheet)

* exteraGram analyses plugins at install and shows findings (e.g. MVEL/Java
  expressions, dynamic attribute access, tampering with host/other plugins,
  DEX/native loading, network). Keep the findings honest: remove dead or
  suspicious code instead of obfuscating it; keep MVEL if it's needed and say so.
* "Unknown source" refers to where the file came from (not a trusted channel /
  Git repo), not to code quality, so no code change can fix it.
* Never touch other plugins' internals or global SDK state; never store tokens
  in source.

## Performance checklist

* No network/disk/sleep on the UI thread or in TL hooks.
* Cache reflection lookups (`get_method` results) at load time.
* Use logger `%s` args; guard expensive dumps with
  `if self.logger.is_enabled_for(LogLevel.DEBUG)`.
* Debounce bursts (theme changes, scroll) instead of re-applying per event.

## Debugging recipe

1. Reproduce with developer mode on; `adb logcat -s plugin.<id>`.
2. Add a diagnostics dict (counters for hook hits, misses, last exception) and a
   settings row / menu item that copies it as JSON (`copy_to_clipboard`).
3. If a release broke something, bisect against the last known-good build
   before refactoring further.
