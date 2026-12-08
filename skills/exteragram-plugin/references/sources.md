# Sources of truth

Use these in order. When two sources disagree, the higher one wins, and say
so to the user.

1. **The installed SDK on the user's device.** Version and behaviour on the
   phone beat everything else. Ask for the app version, the SDK version
   (`from _sdk_version import __version__` logs it) and logcat output when
   something does not match.
2. **Official SDK stubs** (`.pyi`), release `stubs.zip` in
   https://github.com/exteraSquad/plugins-pysdk-builds/releases. Exact names and
   signatures. `references/sdk-api.md` is a digest of 1.4.6.5, the SDK in exteraGram 13.2.2.
3. **Official docs**, https://plugins.exteragram.app/docs (pages below).
4. **App source.** exteraGram: https://github.com/exteraSquad/exteraGram;
   Telegram Android: https://github.com/DrKLO/Telegram
   (`TMessagesProj/src/main/java/org/telegram/...`). Use it to find classes,
   fields and methods to hook. Release APKs are R8-optimised, so verify members
   with `get_method` / `get_field` at runtime.
   The skill ships indexes of 40 key classes and all TL objects generated from
   exteraGram 13.2.2 (`classes.md`); regenerate them for another version with
   `tools/gen_class_index.py` (in the repository) or `scripts/java_index.py`.
5. **Decompiled APK** (jadx) of the exact build, when a member from the source
   is missing at runtime. `scripts/java_index.py` also indexes jadx output.
6. **TL schema**, https://corefork.telegram.org/schema, for request and update
   names. It can lag behind the app; the class names in `org.telegram.tgnet.TLRPC`
   are authoritative.
7. **Field notes in this skill** (`references/pitfalls.md`).

## Not sources for exteraGram plugins

These look similar and produce plugins that do not load:

* Telethon, Pyrogram, aiogram, python-telegram-bot, TDLib, Bot API. Plugins run
  inside the Android client and use `client_utils` + `TLRPC` Java objects; there
  is no `client.send_message(...)` coroutine and no bot token.
* Telegram Desktop / AyuGram Desktop internals (C++ / Qt). Different code base.
* Plugin APIs of other Android forks (Nekogram, Cherrygram, etc.), Xposed/LSPosed
  modules written in Java/Kotlin, or Frida scripts. The hook concepts are
  similar, the APIs are not.
* Undated snippets from chats or forums that use `self.log(...)`,
  `__min_version__` only, or settings APIs not listed in `settings-ui.md`.
  They come from older SDK versions; port them (see `workflows.md`).

Never invent a module, class or method. If it is not in the stubs, the docs or
the app source, say that it needs checking on the device and show how
(`self.logger.dump(obj)`, `java_class(...).getDeclaredMethods()`).

## Official docs map

Base URL: `https://plugins.exteragram.app/docs`

| Topic | Path |
|---|---|
| Introduction, baseline versions | `/` |
| Setup (engine, developer mode, ADB, debugger) | `/setup` |
| First plugin walkthrough | `/first-plugin` |
| Plugin class: metadata, lifecycle, hooks, menus | `/plugin-class` |
| Multi-account | `/multi-account` |
| Plugin settings UI | `/plugin-settings` |
| Logging | `/logging` |
| Class proxy | `/class-proxy` |
| Xposed method hooking | `/xposed-hooking` |
| Partial hooks | `/partial-hooks` |
| Android utilities | `/android-utils` |
| Client utilities | `/client-utils` |
| Text formatting | `/text-formatting` |
| Hook utilities (reflection) | `/hook-utils` |
| File utilities | `/file-utils` |
| Intents | `/intents` |
| Alert dialog builder | `/alert-dialog-builder` |
| Bulletin helper | `/bulletin-helper` |
| Plugin repositories (channel, Git index) | `/plugin-repositories` |
| Development server | `/dev-server` |
| PIP and dependencies | `/pip` |
| Available libraries | `/available-libraries` |
| Common Telegram classes | `/common-source-classes` |
| Elyx overview | `/elyx` |
| Elyx: quick start, ElyxBuilder, project structure | `/elyx/quick-start`, `/elyx/elyxbuilder`, `/elyx/project-structure` |
| Elyx: metadata, modules, assets, localization | `/elyx/metadata`, `/elyx/modules-and-imports`, `/elyx/assets`, `/elyx/localization` |
| Elyx: settings, dependencies, development, public API, troubleshooting | `/elyx/settings`, `/elyx/dependencies`, `/elyx/development`, `/elyx/public-api`, `/elyx/troubleshooting` |

If a fetched docs page contradicts this skill, trust the page and tell the user
which part of the skill is outdated.
