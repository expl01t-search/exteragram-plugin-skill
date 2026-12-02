<p align="center">
  <img src="assets/banner.png" alt="exteraGram plugin skill for AI agents: write me a plugin, fix my plugin, make it faster, port it, pack it as .elyx, publish it, all of the above" width="100%">
</p>

<h1 align="center">exteraGram Plugin Skill для AI-агентов (Claude Code, Codex, Cursor)</h1>

<p align="center">
  <b>Скилл для AI-агентов, которые пишут плагины для exteraGram (плагины для экстераграма).</b><br>
  С ним агент пишет плагины с нуля, чинит и ускоряет их, переносит на новый SDK, собирает Elyx и публикует.<br>
  <i>An AI agent skill for exteraGram plugin development: write, fix, port, build .elyx and publish.</i>
</p>

<p align="center">
  <a href="https://plugins.exteragram.app/docs"><img alt="SDK 1.4.6.5" src="https://img.shields.io/badge/SDK-1.4.6.5-96C4FF?style=flat-square&labelColor=0A0C1A"></a>
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-96C4FF?style=flat-square&logo=python&logoColor=white&labelColor=0A0C1A">
  <img alt="exteraGram 12.5.1+" src="https://img.shields.io/badge/exteraGram-12.5.1%2B-96C4FF?style=flat-square&logo=telegram&logoColor=white&labelColor=0A0C1A">
  <img alt="Agents: Claude Code, Codex, Cursor, Copilot, Gemini and more" src="https://img.shields.io/badge/agents-Claude_·_Codex_·_Cursor_·_Copilot_·_Gemini_·_+9-ECF2FF?style=flat-square&labelColor=0A0C1A">
  <a href="https://github.com/expl01t-search/exteragram-plugin-skill/actions/workflows/validate.yml"><img alt="validate" src="https://img.shields.io/github/actions/workflow/status/expl01t-search/exteragram-plugin-skill/validate.yml?style=flat-square&label=validate&labelColor=0A0C1A"></a>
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

Скилл один (`skills/exteragram-plugin/`), а способов поставить его несколько.
Выбирай по своему инструменту.

### Одной командой

| Инструмент | Команда |
|---|---|
| Claude Code (плагин) | `/plugin marketplace add expl01t-search/exteragram-plugin-skill`<br>`/plugin install exteragram-plugin@exteragram-tools` |
| Любой агент из [Skills CLI](https://skills.sh) (Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot, Windsurf, OpenCode и др.) | `npx skills add expl01t-search/exteragram-plugin-skill --global --agent '*'` |
| pi | `pi install git:github.com/expl01t-search/exteragram-plugin-skill` |

Без `--global` Skills CLI ставит скилл только в текущий проект. Вместо `'*'`
можно указать одного агента, например `--agent codex`.

### Установщиком из репозитория (Python 3.8+)

```sh
git clone https://github.com/expl01t-search/exteragram-plugin-skill
cd exteragram-plugin-skill
python install.py                          # Claude Code, Codex CLI, ~/.agents/skills
python install.py --project ~/dev/my-plugin all   # правила для всех инструментов в проекте
python install.py --list                   # все цели
```

`--project` копирует скилл в `<проект>/.agents/skills/exteragram-plugin` и
создаёт файл правил для каждого инструмента. Правило коротко повторяет главные
требования и отправляет агента в `SKILL.md`. В общие файлы (`AGENTS.md`,
`GEMINI.md`, `.rules`, `.junie/guidelines.md`) установщик дописывает блок между
метками и при повторном запуске обновляет его, ничего не дублируя.

| Цель | Инструмент | Куда |
|---|---|---|
| `claude` / `claude-project` | Claude Code | `~/.claude/skills/` / `.claude/skills/` |
| `codex` / `codex-project` | Codex CLI и агенты с `AGENTS.md` | `~/.codex/skills/` / `AGENTS.md` |
| `agents` | агенты, читающие общую папку | `~/.agents/skills/` |
| `cursor` | Cursor | `.cursor/rules/exteragram-plugin.mdc` |
| `copilot` | GitHub Copilot | `.github/instructions/exteragram-plugin.instructions.md` |
| `windsurf` | Windsurf | `.windsurf/rules/exteragram-plugin.md` |
| `gemini` | Gemini CLI | `GEMINI.md` |
| `cline` | Cline | `.clinerules/exteragram-plugin.md` |
| `roo` | Roo Code | `.roo/rules/exteragram-plugin.md` |
| `kilo` | Kilo Code | `.kilocode/rules/exteragram-plugin.md` |
| `continue` | Continue | `.continue/rules/exteragram-plugin.md` |
| `amazonq` | Amazon Q Developer | `.amazonq/rules/exteragram-plugin.md` |
| `junie` | JetBrains Junie | `.junie/guidelines.md` |
| `zed` | Zed | `.rules` |

На Windows те же команды запускает `.\install.ps1`, на macOS и Linux `sh install.sh`.

### Вручную

Готовые файлы лежат в [последнем релизе](https://github.com/expl01t-search/exteragram-plugin-skill/releases/latest):

| Файл | Для чего |
|---|---|
| `exteragram-plugin.zip` | Claude.ai и Claude Desktop: Settings → Capabilities → Skills → загрузить ZIP. Для любого агента со скиллами: распаковать в его папку скиллов (`~/.claude/skills/`, `~/.codex/skills/` и т.п.) |
| `exteragram-plugin.md` | весь скилл одним файлом: для ChatGPT (проект или GPT, файл знаний), Gemini Gems, проектов Claude.ai, Perplexity Spaces, а также `aider --read exteragram-plugin.md` |

Для агента без скиллов и правил хватит одной строки в его системных
инструкциях: «Для плагинов exteraGram следуй файлу `exteragram-plugin.md`».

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
WARN  ghost_mode.plugin:14: pre_request_hook
      can reach its end without returning
      HookResult; end it with return HookResult()

1 error(s), 1 warning(s)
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
    S --> R[(17 справочников<br/>+ индексы 41 класса)]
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
| `dex-plugins.md` | Java-код в `classes.dex`, загрузка из Python, сборка через D8, правила безопасности |
| `classes.md` + `classes/` | поля, методы и конструкторы 40 ключевых классов Telegram и все TL-объекты из исходников exteraGram 13.2.2: `ChatActivity`, `MessageObject`, `ActionBar`, `Theme`, `NotificationCenter`, `TLRPC` и др. |

## Инструменты

Скрипты работают на Python 3.10+ без зависимостей (PyYAML необязателен).

| Скрипт | Что делает |
|---|---|
| `check_plugin.py` | линтер для `.plugin`, папки Elyx или архива: метаданные, `id`, незарегистрированные хуки, ветки без `HookResult` (включая `if` без `else` в конце хука), блокирующие вызовы в хуках и в функциях, которые хук вызывает напрямую, int32-литералы, импорты Telethon/Pyrogram/asyncio, фабрики настроек внутри `create_settings`, то, на что ругается анализатор при установке (`exec`/`eval`, `getattr` с вычисляемым именем, загрузка DEX и нативных библиотек), `refmap` и строки |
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
├── references/        17 справочников + classes/ (индексы классов)
├── templates/
│   ├── single_file/hello_world.plugin
│   └── elyx/          refmap · metainfo · src/ · strings/ · assets/
├── scripts/           check_plugin · build_elyx · build_index · devserver_client · java_index
└── agents/openai.yaml карточка для агентов OpenAI (Codex)
.claude-plugin/        плагин и маркетплейс Claude Code
.cursor-plugin/        плагин Cursor
package.json           пакет pi
AGENTS.md              инструкции для агентов, читающих AGENTS.md
install.py             установщик для 16 целей (+ обёртки install.ps1, install.sh)
tools/                 validate.py, build_dist.py, gen_class_index.py (индексы из exteraGram)
.github/workflows/     проверка на каждый push, релиз по тегу v*
assets/                обложка
```
</details>

## Совместимость

| | Версия |
|---|---|
| SDK | 1.4.6.5 beta (ноябрь 2026), 1.4.6.4 stable |
| exteraGram | 12.5.1+ (partial hooks и `IntentsManager` требуют более новых сборок, это описано в справочниках) |
| Python на устройстве | 3.11 |
| Агенты | скиллы: Claude Code, Codex CLI, Claude.ai, pi и всё, что ставит Skills CLI; правила: Cursor, Copilot, Windsurf, Gemini CLI, Cline, Roo, Kilo, Continue, Amazon Q, Junie, Zed; любой чат через единый `.md` |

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

The skill has 17 references distilled from the official docs and the SDK stubs, plus field and method indexes of 40 key Telegram classes and every TL object, generated from exteraGram 13.2.2 sources.
They cover the lifecycle, TL request/update/send hooks, settings UI, client
utilities, dialogs, Xposed and partial hooks, MVEL filters, Java class proxies,
files, intents, PIP and Elyx, plus step-by-step workflows, an anti-pattern list
with fixes, and a map of which sources to trust. `SKILL.md` adds 11 hard rules against the usual
failures: unregistered hooks, missing `HookResult`, the wrong account, a blocked
UI thread and int32 colours. The scripts are a static checker, an Elyx builder,
a repository index generator and a dev-server client.

Install it in any agent:

```sh
# Claude Code plugin
/plugin marketplace add expl01t-search/exteragram-plugin-skill
/plugin install exteragram-plugin@exteragram-tools

# Any agent supported by the Skills CLI (Codex, Cursor, Gemini CLI, Copilot, Windsurf, ...)
npx skills add expl01t-search/exteragram-plugin-skill --global --agent '*'

# From a clone: global skill folders, or rule files for 13 tools in one project
python install.py
python install.py --project path/to/project all
```

For manual installs, the [latest release](https://github.com/expl01t-search/exteragram-plugin-skill/releases/latest)
has `exteragram-plugin.zip` (upload to Claude.ai, or unzip into any skills
folder) and `exteragram-plugin.md`, the whole skill in one file for ChatGPT,
Gemini, Claude Projects or `aider --read`.

<p align="center"><sub>MIT · not affiliated with exteraSquad</sub></p>
