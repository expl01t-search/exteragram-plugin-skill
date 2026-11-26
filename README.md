<p align="center">
  <img src="assets/banner.png" alt="exteragram-plugin: write me a plugin, fix my plugin, make it faster, port it, pack it as .elyx, publish it, all of the above" width="100%">
</p>

<h1 align="center">exteragram-plugin</h1>

<p align="center">
  <b>Скилл для AI-агентов, которые пишут плагины для exteraGram.</b><br>
  С ним агент пишет плагины с нуля, чинит и ускоряет их, переносит на новый SDK, собирает Elyx и публикует.
</p>

<p align="center">
  <a href="https://plugins.exteragram.app/docs"><img alt="SDK 1.4.6.5" src="https://img.shields.io/badge/SDK-1.4.6.5-96C4FF?style=flat-square&labelColor=0A0C1A"></a>
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-96C4FF?style=flat-square&logo=python&logoColor=white&labelColor=0A0C1A">
  <img alt="exteraGram 12.5.1+" src="https://img.shields.io/badge/exteraGram-12.5.1%2B-96C4FF?style=flat-square&logo=telegram&logoColor=white&labelColor=0A0C1A">
  <img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-skill-ECF2FF?style=flat-square&labelColor=0A0C1A">
  <img alt="Codex CLI" src="https://img.shields.io/badge/Codex_CLI-skill-ECF2FF?style=flat-square&labelColor=0A0C1A">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-ECF2FF?style=flat-square&labelColor=0A0C1A"></a>
</p>

<p align="center">
  <a href="#установка">Установка</a> ·
  <a href="#что-можно-попросить">Что можно попросить</a> ·
  <a href="#до-и-после">До и после</a> ·
  <a href="#что-внутри">Что внутри</a> ·
  <a href="#инструменты">Инструменты</a> ·
  <a href="#english">English</a>
</p>

---

Плагины exteraGram пишутся на Python 3.11 и работают внутри Android-приложения.
В них есть хуки Telegram-запросов, Xposed-перехват Java-методов, настройки на
`ui.settings` и Elyx-архивы. Агент без подготовки путает API, забывает
зарегистрировать хуки и не знает, чем релизная сборка отличается от исходников
на GitHub. Скилл даёт ему документацию SDK, правила, шаблоны и проверку кода,
чтобы такие ошибки находились до запуска на телефоне.

## Установка

<table>
<tr><td><b>Claude Code</b></td><td>

```text
/plugin marketplace add expl01t-search/exteragram-plugin-skill
/plugin install exteragram-plugin@exteragram-tools
```

</td></tr>
<tr><td><b>Claude Code<br>Codex CLI<br><code>~/.agents</code></b></td><td>

```powershell
git clone https://github.com/expl01t-search/exteragram-plugin-skill
cd exteragram-plugin-skill
.\install.ps1          # или: sh install.sh   ·   цели: all | claude | codex | agents
```

</td></tr>
<tr><td><b>Cursor, Gemini CLI,<br>Windsurf и др.</b></td><td>

Положи репозиторий в проект. Агент прочитает `AGENTS.md`, и тот направит его
в скилл.

</td></tr>
</table>

Скилл подключается сам, когда в запросе есть exteraGram, `.plugin`, `.elyx`,
`BasePlugin` или «плагин для экстераграма».

## Что можно попросить

| Задача | Пример запроса |
|---|---|
| Написать | «Сделай плагин, который скрывает "печатает" и онлайн, с переключателями в настройках» |
| Починить | «Плагин падает при отправке фото, вот трейсбэк из logcat» |
| Ускорить | «Чат лагает при скролле с тех пор, как я добавил хук на шапку» |
| Перенести | «Переведи мой `.plugin` на SDK 1.4.6.5 и в Elyx с ru/en» |
| Перехватить | «Поменяй имена в списке чатов, но не в профиле» (partial hook) |
| Сделать UI | «Добавь в меню сообщения пункт "Скопировать ID" и экран настроек с превью» |
| Собрать | «Упакуй проект в `.elyx` и проверь, что `refmap.yml` в корне» |
| Опубликовать | «Сгенерируй `extera-plugins.json` для моего репозитория на GitHub» |

## До и после

Частая ошибка: хук объявлен, но не зарегистрирован, а одна из веток ничего не
возвращает. Плагин при этом не работает и не пишет ошибок.

<table>
<tr><th>Было</th><th>Стало</th></tr>
<tr><td>

```python
class GhostMode(BasePlugin):
    def pre_request_hook(self, request_name,
                         account, request):
        if request_name == "TL_messages_setTyping":
            return HookResult(
                strategy=HookStrategy.CANCEL)
```

</td><td>

```python
TYPING = ("TL_messages_setTyping",
          "TL_messages_setEncryptedTyping")

class GhostMode(BasePlugin):
    def on_plugin_load(self):
        for name in TYPING:
            self.add_hook(name)

    def pre_request_hook(self, request_name,
                         account, request):
        if request_name in TYPING:
            return HookResult(
                strategy=HookStrategy.CANCEL)
        return HookResult()
```

</td></tr>
<tr><td>

```text
$ check_plugin.py ghost_mode.plugin
ERROR ghost_mode.plugin: GhostMode defines TL
      hooks but never calls self.add_hook(...)

1 error(s), 0 warning(s)
```

</td><td>

```text
$ check_plugin.py ghost_mode.plugin
0 error(s), 0 warning(s)
```

</td></tr>
</table>

## Что внутри

```mermaid
flowchart LR
    Q([запрос]) --> S[SKILL.md<br/>правила и маршрутизация]
    S --> R[(15 справочников)]
    S --> T[шаблоны<br/>.plugin · Elyx]
    R & T --> C[код]
    C --> K{check_plugin.py}
    K -- ошибки --> C
    K -- чисто --> B[build_elyx.py]
    B --> P[build_index.py<br/>каталог]
```

Агент начинает с `SKILL.md`. Там описано, с какого сценария начать (написать,
починить, улучшить, перенести, опубликовать), что в плагине обязательно и
чего в нём быть не должно, выбор формата, 11 жёстких правил и таблица «какой
справочник открыть под задачу». Агент открывает только нужные справочники и
не тратит на остальные контекст.

| Справочник | О чём |
|---|---|
| `workflows.md` | пошаговые сценарии: написать, починить (таблица симптомов), ревью, перенос на новый SDK, перевод в Elyx, публикация |
| `anti-patterns.md` | как писать не надо: ошибка и исправление для метаданных, хуков, потоков, настроек, Elyx |
| `sources.md` | на что опираться и в каком порядке, чем не пользоваться (Telethon, Pyrogram, Bot API), карта всех страниц документации |
| `plugin-class.md` | жизненный цикл, TL-хуки, `HookResult`, меню, `stop_event`, `register_cleanup` |
| `settings-ui.md` | `Switch`, `Selector`, `Input`, `Custom`, `SimpleSettingFactory`, вложенные страницы |
| `client-utils.md` | очереди, TL-запросы, `send_*`, контроллеры, мультиаккаунт |
| `ui-and-logging.md` | диалоги, буллетины, UI-поток, `self.logger`, HTML/Markdown |
| `java-hooks.md` | Xposed-хуки, `HookFilter` и MVEL, partial hooks, рефлексия |
| `class-proxy.md` | Java-сабклассы из Python, `jfield`, `jMVELoverride`, `JA`/`JS`/`JIR` |
| `files-intents-deps.md` | файлы, обработчики открытия файлов, диплинки, PIP |
| `elyx.md` | `refmap`, ассеты, строки, изолированные импорты, wheels |
| `metadata-and-packaging.md` | метаданные, категории, правила `id`, сборка архива |
| `dev-workflow.md` | dev-сервер через ADB, live reload, отладчик, публикация |
| `sdk-api.md` | сигнатуры из официальных стабов SDK 1.4.6.5 |
| `pitfalls.md` | знаковый int32, R8-инлайнинг, горячие пути, анализатор безопасности |

## Инструменты

Скрипты работают на Python 3.10+ без зависимостей (PyYAML необязателен).

| Скрипт | Что делает |
|---|---|
| `check_plugin.py` | линтер для `.plugin`, папки Elyx или архива: метаданные, `id`, незарегистрированные хуки, ветки без `HookResult`, блокирующие вызовы в хуках, int32-литералы, импорты Telethon/Pyrogram/asyncio, фабрики настроек внутри `create_settings`, `refmap` и строки |
| `build_elyx.py` | собирает `.elyx`: `refmap.yml` в корне, явные каталоги, без `.git` и кэшей; перед сборкой запускает чекер |
| `build_index.py` | генерирует `extera-plugins.json` с sha256, размером и `updated_at` |
| `devserver_client.py` | `ping`, `plugins`, `write`, `reload`, `elyx-push` через `adb forward tcp:42690` |

```powershell
python skills/exteragram-plugin/scripts/check_plugin.py my_plugin.plugin
python skills/exteragram-plugin/scripts/build_elyx.py my_project builds/my_plugin.elyx
python skills/exteragram-plugin/scripts/build_index.py . --name "My Plugins"
```

<details>
<summary><b>Структура репозитория</b></summary>

```text
skills/exteragram-plugin/
├── SKILL.md
├── references/        15 справочников
├── templates/
│   ├── single_file/hello_world.plugin
│   └── elyx/          refmap · metainfo · src/ · strings/ · assets/
└── scripts/           check_plugin · build_elyx · build_index · devserver_client
.claude-plugin/        маркетплейс Claude Code
AGENTS.md              для агентов без поддержки SKILL.md
install.ps1, install.sh
assets/                обложка
```
</details>

## Совместимость

| | Версия |
|---|---|
| SDK | 1.4.6.5 beta (ноябрь 2026), 1.4.6.4 stable |
| exteraGram | 12.5.1+ (partial hooks и `IntentsManager` требуют более новых сборок, это описано в справочниках) |
| Python на устройстве | 3.11 |
| Агенты | Claude Code, Codex CLI, агенты с `SKILL.md` или `AGENTS.md` |

## FAQ

<details>
<summary><b>Агент может запустить плагин сам?</b></summary>

Нет, плагины работают только внутри приложения на телефоне. Агент проверяет код
статически и говорит, что именно потестировать и какой командой снять логи
(`adb logcat -s plugin.<id>`).
</details>

<details>
<summary><b>Откуда информация?</b></summary>

Из всех 36 страниц [официальной документации](https://plugins.exteragram.app/docs),
из стабов SDK в [exteraSquad/plugins-pysdk-builds](https://github.com/exteraSquad/plugins-pysdk-builds)
и из опыта разработки UI-плагинов под exteraGram от 12.x до 13.2.
</details>

<details>
<summary><b>Вышел новый SDK. Что делать?</b></summary>

Открой issue или PR. Сигнатуры собраны в `references/sdk-api.md`, обновлять
нужно в первую очередь их.
</details>

Скилл неофициальный и не связан с exteraSquad.

---

## English

**exteragram-plugin** is a skill for AI coding agents that write exteraGram
plugins. With it, the agent can write new plugins, fix broken ones, speed up hot
hooks, port code to SDK 1.4.6.5 and to Elyx, build `.elyx` archives and publish
to plugin repositories.

The skill has 15 references distilled from the official docs and the SDK stubs.
They cover the lifecycle, TL request/update/send hooks, settings UI, client
utilities, dialogs, Xposed and partial hooks, MVEL filters, Java class proxies,
files, intents, PIP and Elyx, plus step-by-step workflows, an anti-pattern list
with fixes, and a map of which sources to trust. `SKILL.md` adds 11 hard rules against the usual
failures: unregistered hooks, missing `HookResult`, the wrong account, a blocked
UI thread and int32 colours. The scripts are a static checker, an Elyx builder,
a repository index generator and a dev-server client.

```text
/plugin marketplace add expl01t-search/exteragram-plugin-skill
/plugin install exteragram-plugin@exteragram-tools
```

Or clone the repo and run `install.ps1` / `install.sh` to copy the skill into
`~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`.

<p align="center"><sub>MIT · not affiliated with exteraSquad</sub></p>
