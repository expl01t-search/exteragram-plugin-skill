# DEX plugins (Java code loaded by a Python plugin)

A DEX plugin is Java (or Kotlin) compiled to `classes.dex` and loaded at runtime
by an ordinary Python plugin. The SDK has no official API for this: it is a
community technique (examples: fossSquad/re-extera, n08i40k/tg-streaks). The
install-time security analyzer reports DEX loading to the user.

## When to use it

Only when Python cannot do the job well enough:

* Java code called thousands of times per second where `HookFilter.Condition`,
  `jMVELoverride` or `jgetmethod` are not enough;
* subclassing or interfaces the class proxy cannot generate;
* reusing an existing Java library that has no pure-Python equivalent.

Everything else stays in Python: it is reviewable, reloads without restarting
the app and is not flagged as code loading.

## Layout

Ship it as Elyx, so the DEX travels inside the archive as an asset:

```
my_dex_plugin/
├── refmap.yml
├── metainfo.yml
├── src/plugin.py          Python loader (BasePlugin)
├── assets/classes.dex     built from java/
└── java/                  Android library project (not shipped, or shipped as source)
```

## Build

1. Android library project, `minSdk` no higher than the app's.
2. Compile-only dependencies:
   * app classes: a stub JAR made from the exteraGram APK of the version you
     target (for example with dex2jar, or fossSquad/exteralib);
   * Xposed API (`de.robv.android.xposed:api:82`, `compileOnly`) if the Java side
     hooks methods.
   Never bundle these into the DEX; the app provides them at runtime.
3. Build the classes (`assembleRelease`), then convert with D8 from Android
   build-tools: `d8 --release --min-api <minSdk> --output out/ classes.jar`.
4. Copy `out/classes.dex` to `assets/classes.dex` and build the archive with
   `scripts/build_elyx.py`.

## Load

```python
from base_plugin import BasePlugin
from elyx import assets
from java.nio import ByteBuffer
from dalvik.system import InMemoryDexClassLoader
from org.telegram.messenger import ApplicationLoader


class DexLoader(BasePlugin):
    def on_plugin_load(self):
        self._main = None
        try:
            data = assets["classes.dex"].content_bytes()
            parent = ApplicationLoader.applicationContext.getClassLoader()
            loader = InMemoryDexClassLoader(ByteBuffer.wrap(data), parent)
            self._main = loader.loadClass("com.example.plugin.Main")
            self._main.getMethod("start").invoke(None)
        except Exception:
            self.logger.exception("DEX load failed")

    def on_plugin_unload(self):
        if self._main is not None:
            try:
                self._main.getMethod("stop").invoke(None)
            except Exception:
                self.logger.exception("DEX stop failed")
            self._main = None
```

* Use the app class loader as the parent so the Java code sees `org.telegram.*`
  and the Xposed classes. Verify on the target build that
  `java_class("de.robv.android.xposed.XposedBridge")` is not `None` before
  relying on Java-side hooks.
* `InMemoryDexClassLoader` (Android 8+) keeps nothing on disk. If you must use
  `DexClassLoader`, write the file under the plugin's own data folder
  (`file_utils.get_plugins_dir()`), never shared storage.
* Give the Java side a `stop()` that unhooks everything it hooked
  (`XC_MethodHook.Unhook.unhook()`), unregisters listeners and stops threads.
  The host does not know about hooks made from Java.
* Classes from a loaded DEX stay in memory until the app restarts. After
  changing the DEX, tell the user to restart the app; live reload only
  reloads the Python side.

## Rules

* Load only the DEX shipped inside the plugin. Never load from shared storage
  (`/storage/emulated/0/...`): any app with storage access can replace that file
  and run code inside Telegram with the user's account.
* Never download a DEX at runtime. If an update channel is unavoidable, pin the
  SHA-256 in the Python source and refuse anything else.
* Publish the Java source with the plugin and say in the description why DEX is
  needed. Users see the analyzer warning at install.
* Keep the Python loader thin and log every failure; a DEX that fails to load
  should leave the app working.
* No native code (`System.loadLibrary`, `.so` files).
