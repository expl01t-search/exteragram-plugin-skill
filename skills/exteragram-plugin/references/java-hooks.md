# Java method hooks, filters, partial hooks, reflection

## Reflection (`hook_utils`)

```python
from hook_utils import find_class, java_class, get_method, get_constructor, get_field, \
    get_private_field, set_private_field, get_static_private_field, set_static_private_field

m = get_method("org.telegram.ui.ActionBar.ActionBar", "setTitle", "java.lang.CharSequence")
c = get_constructor("org.telegram.ui.ActionBar.ActionBar", "android.content.Context")
f = get_field("org.telegram.tgnet.TLRPC$Message", "views")
fmt = get_method("org.telegram.messenger.LocaleController", "formatUserStatus",
                 "int", "org.telegram.tgnet.TLRPC$User", "boolean[]", "boolean[]", "boolean[]")
AU = find_class("org.telegram.messenger.AndroidUtilities"); AU.dp(16)
value = get_private_field(chat_activity, "chatListView")
set_private_field(obj, "verified", True)
```

* Types: FQCN strings, nested classes with `$`, primitives `"int"`,
  arrays `"int[]"` / `"[Z"`, or class objects. Methods/fields are searched in
  superclasses and made accessible. A missing member returns `None` and logs the reason.
* `find_class()` returns a Python proxy, not `java.lang.Class`. Use it for
  static calls and `new`. For reflection use `java_class()` / `get_method()`.
  `find_class(...).getDeclaredMethod` may raise `AttributeError`.
* Direct imports work too: `from org.telegram.ui import ChatActivity`.
  Nested: `from org.telegram.tgnet import TLRPC; TLRPC.TL_user`.
* Chaquopy fork modifiers (see `class-proxy.md`): `obj.JA.privateField`,
  `obj.JS.a.b.c()` (safe chain → `JNone`), `obj.JNGS` (raw field instead of
  getter). By default `obj.title` prefers `getTitle()` if it exists.

## Whole-method hooks

```python
from base_plugin import MethodHook, MethodReplacement, HookFilter, hook_filters

class TitleHook(MethodHook):
    def __init__(self, plugin):
        self.plugin = plugin
    def before_hooked_method(self, param):
        param.args[0] = "[x] %s" % param.args[0]
    def after_hooked_method(self, param):
        self.plugin.logger.debug("result %s", param.getResult())

class Noop(MethodReplacement):
    def replace_hooked_method(self, param):
        return None          # must match Java return type (None for void)

# on_plugin_load
m = get_method("org.telegram.ui.ActionBar.ActionBar", "setTitle", "java.lang.CharSequence")
if m is not None:
    self._unhook = self.hook_method(m, TitleHook(self), priority=10)

# functional style
self.hook_method(m, before=lambda p: ..., after=lambda p: ...,
                 before_filters=[HookFilter.ArgumentNotNull(0)])

self.hook_all_methods(find_class("com.example.View"), "onMeasure", TitleHook(self))  # → list
self.hook_all_constructors(find_class("com.example.View"), TitleHook(self))          # → list
self.unhook_method(unhook)   # all hooks are removed automatically on unload
```

`param` = `XC_MethodHook.MethodHookParam`: `thisObject` (None for static),
`args` (mutable), `method`, `getResult()`, `setResult(v)`,
`getThrowable()`, `setThrowable(t)`. `setResult` inside `before` skips the
original.

Java types returned to Java must be compatible: Python `bool`/`int`/`float` for
primitives (watch signed int32), Java objects or `str` for references.

How the engine runs them (`PyMethodHook` / `PyMethodReplacement`):

* `hook_method(None, ...)` raises `AttributeError` instead of returning
  `None`, so always check what `get_method` returned.
* An exception in `before`/`after` is caught and written to the app log
  (`Plugin '<id>' crashed in beforeHookedMethod`); the original call goes on.
* An exception in `replace_hooked_method` makes the method return `null`. For a
  primitive return type (`int`, `boolean`, …) that is a crash in app code. Catch
  errors inside it and fall back to
  `XposedBridge.invokeOriginalMethod(param.method, param.thisObject, param.args)`
  (`from de.robv.android.xposed import XposedBridge`), or use a `before` hook
  with `param.setResult(...)` instead.
* While the plugin is disabled or unloading, callbacks are skipped and a
  replacement calls the original.
* A `MethodHook` subclass that does not override `before_hooked_method` (or
  `after_…`) never enters Python for that phase. Override only what you need.
* When `xposed_hook` is passed, the `before=`/`after=` keywords are ignored.

## Filters (evaluated in Java before Python is entered)

```python
HookFilter.RESULT_IS_NULL / RESULT_IS_TRUE / RESULT_IS_FALSE / RESULT_NOT_NULL
HookFilter.ResultIsInstanceOf(clazz)   ResultEqual(v)   ResultNotEqual(v)
HookFilter.ArgumentIsNull(i)  ArgumentNotNull(i)  ArgumentIsTrue(i)  ArgumentIsFalse(i)
HookFilter.ArgumentIsInstanceOf(i, clazz)  ArgumentEqual(i, v)  ArgumentNotEqual(i, v)
HookFilter.Condition("mvel expression", object=some_java_object)
HookFilter.Or(f1, f2, ...)

class H(MethodHook):
    @hook_filters(HookFilter.ArgumentIsNull(0))
    def before_hooked_method(self, param): ...
```

Several filters in one list must all pass (AND); use `Or(...)` for OR. An
argument index out of range, or a filter that throws, counts as "did not pass"
and the callback is skipped. `Result*` filters always fail in a `before` hook,
so a `before` callback with one never runs; use them only in `after_filters`.

MVEL context in `Condition`: `param` (MethodHookParam), `result` (`null` in
`before`), `object` (the value you passed); the root object is
`param.thisObject`, so `this` and bare field names refer to it. This example
fires only for views your plugin tracks, keeping Python out of a per-frame
setter:

```python
from java.util import WeakHashMap
self._tracked = WeakHashMap()          # put(view, True) for views you own
self.hook_method(
    get_method("android.view.View", "setBackground", "android.graphics.drawable.Drawable"),
    before=self._on_set_background,
    before_filters=[HookFilter.Condition("object != null && object.containsKey(this)", object=self._tracked)],
)
```

MVEL can only call public classes/methods (e.g. `Collections.synchronizedMap`
returns a non-public wrapper, so use `java.util.concurrent.ConcurrentHashMap` or
`WeakHashMap` directly). The install-time security analyzer reports MVEL code as
"Java expressions". That is expected; don't try to hide it.

## Partial hooks (SDK ≥ 1.4.6.4, app with exteraHook 1.0)

Change one place inside one method instead of the method everywhere.

```python
build_layout = get_method("org.telegram.ui.Cells.DialogCell", "buildLayout")
get_user_name = get_method("org.telegram.messenger.UserObject", "getUserName", "org.telegram.tgnet.TLRPC$User")

def star(chain):
    name = chain.proceed()
    return name if name is None else "✦ " + name

h = self.hook_call_site(build_layout, get_user_name, star)       # calls of callee inside in_method
self.hook_field_read(in_method, field, lambda ch: ch.proceed() * 10)
self.hook_field_write(in_method, field, lambda ch: ch.proceed(min(ch.arg(0), 100)))  # return None w/o proceed = skip write
self.hook_string_constant(fmt_short, "K", lambda ch: "к")          # exact Java literal only
self.hook_return_value(format_user_status, lambda ch: "◷ " + (ch.proceed() or ""))
self.unhook_partial(h)
```

All take `occurrence=-1` (all; else 0-based bytecode order) and `priority`
(same meaning as for Xposed hooks: higher runs first, outermost). They return a
handle or `None` (reason in the plugin log; a `None` target from `get_method` /
`get_field` also gives `None`). On older apps they raise `PluginError`; wrap
them in `try/except` and fall back to a regular hook. Hooks are removed on
unload.

`PartialChain`: `proceed(*args)`, `args`, `arg(i)`, `this_object`, `caller`,
`throw_to_caller(e)`, `java`, `threw`. Not calling `proceed()` skips the
original: the call is not made, the field is not written. `args` is `[value]`
for field writes, string constants and return values; `this_object` is `None`
for static members and instruction hooks; `caller` is `None` when `in_method`
is static. Python numbers are converted to the Java type the place expects.

If the callback raises, the error goes to the plugin log and the app continues
as if the hook were not there. Only `throw_to_caller(e)` throws into app code.
`hook_return_value` runs for every `return` in the method, inside it, so other
hooks on that method see the changed value.

Limits: `in_method` can't be a constructor/abstract/native; `new X()` calls
can't be hooked; `hook_return_value` needs a method that returns a value; an
all-occurrences hook and a one-occurrence hook on the same call/field/string in
the same method can't coexist (identical targets stack, different targets and
a regular hook on `in_method` combine freely); string literals must match the
Java source (text from `LocaleController.getString` is not a literal, hook the
call); protected app components (plugin management, security, wallet) give
`None`. The first partial hook in a method costs a few ms while the method is
rewritten, and members it uses may turn public for the rest of the process
(reflection sees the modifier).

## Inlining / JIT caveat

If ART already compiled a caller together with an inlined callee, a hook
installed later may not be seen until the screen is recreated or the app
restarts. Install hooks in `on_plugin_load`, and tell users to restart if a
feature "works only after restart". Release APKs are R8-optimised: methods
present on GitHub may be inlined/renamed/merged, so always probe and fall back
(see `pitfalls.md`).

## Finding what to hook

* Start with the generated indexes in `classes.md` (fields, methods and
  signatures of 40 key classes and every TL object, from exteraGram 13.2.2).
  For other classes or app versions run `scripts/java_index.py`.
* Telegram Android sources (`DrKLO/Telegram`, `TMessagesProj/src/main/java/org/telegram/…`)
  and exteraGram sources (`github.com/exteraSquad/exteraGram`).
* Key classes: `LaunchActivity`, `ChatActivity`, `ProfileActivity`,
  `DialogsActivity`, `MessageObject`, `ChatMessageCell`, `DialogCell`,
  `AndroidUtilities`, `MessagesController`, `MessagesStorage`,
  `SendMessagesHelper`, `BulletinFactory`, `AlertDialog`, `Theme`,
  `ActionBar`, `TLRPC` (`org.telegram.tgnet`).
* Verify on the actual build: dump with `self.logger.dump(obj)`, list members
  via `java_class("...").getDeclaredMethods()`, or decompile the APK (jadx).
