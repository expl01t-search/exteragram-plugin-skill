<a href="#установка">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg">
    <img src="assets/hero-dark.svg" alt="Терминальная сессия: агент со скиллом exteragram-plugin пишет ghost_mode.plugin, check_plugin.py находит незарегистрированный хук, агент добавляет on_plugin_load, проверка проходит с 0 ошибок, build_elyx.py собирает .elyx, build_index.py обновляет extera-plugins.json" width="100%">
  </picture>
</a>

<h1 align="center">exteraGram Plugin Skill для AI-агентов</h1>

<p align="center">
  <b>Скилл для Claude Code, Codex, Cursor и других агентов, которые пишут плагины для exteraGram.</b><br>
  Пишет с нуля, чинит, ускоряет, переносит на новый SDK, собирает <code>.elyx</code> и публикует.<br>
  <sub><i>An AI agent skill for exteraGram plugin development: write, fix, port, build .elyx and publish.</i></sub>
</p>

<p align="center">
  <a href="https://plugins.exteragram.app/docs"><img alt="SDK 1.4.6.5" src="https://img.shields.io/badge/SDK-1.4.6.5-C7B5FF?style=flat-square&labelColor=15161E"></a>
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-A3E9C4?style=flat-square&labelColor=15161E">
  <img alt="exteraGram 13.2.2" src="https://img.shields.io/badge/exteraGram-13.2.2-9FCFFF?style=flat-square&labelColor=15161E">
  <a href="https://github.com/expl01t-search/exteragram-plugin-skill/actions/workflows/validate.yml"><img alt="validate" src="https://img.shields.io/github/actions/workflow/status/expl01t-search/exteragram-plugin-skill/validate.yml?style=flat-square&label=validate&labelColor=15161E"></a>
  <a href="https://github.com/expl01t-search/exteragram-plugin-skill/releases/latest"><img alt="release" src="https://img.shields.io/github/v/release/expl01t-search/exteragram-plugin-skill?style=flat-square&color=F5A3C7&labelColor=15161E"></a>
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-FFC09C?style=flat-square&labelColor=15161E"></a>
</p>

<p align="center">
  <a href="#возможности"><kbd>Возможности</kbd></a>
  <a href="#установка"><kbd>Установка</kbd></a>
  <a href="#что-можно-попросить"><kbd>Примеры</kbd></a>
  <a href="#до-и-после"><kbd>До и после</kbd></a>
  <a href="#как-это-устроено"><kbd>Как устроено</kbd></a>
  <a href="#инструменты"><kbd>Инструменты</kbd></a>
  <a href="#english"><kbd>English</kbd></a>
</p>

<br>

Плагины exteraGram пишутся на Python 3.11 и работают внутри Android-приложения:
хуки Telegram-запросов, Xposed-перехват Java-методов, настройки на `ui.settings`,
Elyx-архивы. Агент без подготовки путает API, забывает зарегистрировать хуки и не
знает, чем релизная сборка отличается от исходников на GitHub. Скилл даёт ему
документацию SDK, правила, шаблоны и проверку кода, чтобы такие ошибки находились
до запуска на телефоне.

> [!TIP]
> **Быстрый старт в Claude Code:**
> ```text
> /plugin marketplace add expl01t-search/exteragram-plugin-skill
> /plugin install exteragram-plugin@exteragram-tools
> ```
> Любой другой агент: `npx skills add expl01t-search/exteragram-plugin-skill --global --agent '*'`

## Возможности

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-features-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-features-light.svg">
  <img src="assets/sec-features-dark.svg" alt="$ exteragram-plugin --help" width="100%">
</picture>

<table>
<tr>
<td width="132"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pill-write-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/pill-write-light.svg"><img src="assets/pill-write-dark.svg" width="120" alt="write"></picture></td>
<td><b>Пишет с нуля.</b> Шаблоны <code>.plugin</code> и Elyx, 11 жёстких правил, обязательные метаданные и правила <code>id</code>.</td>
</tr>
<tr>
<td width="132"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pill-fix-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/pill-fix-light.svg"><img src="assets/pill-fix-dark.svg" width="120" alt="fix"></picture></td>
<td><b>Чинит.</b> Таблица симптомов, разбор трейсбэков из <code>logcat</code>, типичные ловушки SDK.</td>
</tr>
<tr>
<td width="132"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pill-speed-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/pill-speed-light.svg"><img src="assets/pill-speed-dark.svg" width="120" alt="speed"></picture></td>
<td><b>Ускоряет.</b> Горячие пути, UI-поток, partial hooks и MVEL-фильтры вместо тяжёлых хуков.</td>
</tr>
<tr>
<td width="132"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pill-ship-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/pill-ship-light.svg"><img src="assets/pill-ship-dark.svg" width="120" alt="ship"></picture></td>
<td><b>Переносит, собирает, публикует.</b> Переход на SDK 1.4.6.5, Elyx с ru/en, сборка <code>.elyx</code>, каталог <code>extera-plugins.json</code>.</td>
</tr>
<tr>
<td width="132"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pill-classes-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/pill-classes-light.svg"><img src="assets/pill-classes-dark.svg" width="120" alt="classes"></picture></td>
<td><b>Знает Telegram изнутри.</b> Поля и методы 40 ключевых классов и все TL-объекты из исходников exteraGram 13.2.2.</td>
</tr>
<tr>
<td width="132"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pill-check-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/pill-check-light.svg"><img src="assets/pill-check-dark.svg" width="120" alt="check"></picture></td>
<td><b>Проверяет до телефона.</b> <code>check_plugin.py</code> ловит незарегистрированные хуки, ветки без <code>HookResult</code> и блокирующие вызовы.</td>
</tr>
</table>

## Установка

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-install-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-install-light.svg">
  <img src="assets/sec-install-dark.svg" alt="$ install --global: Claude Code, Skills CLI, pi, 16 целей" width="100%">
</picture>

Скилл один (`skills/exteragram-plugin/`), а способов поставить его несколько.

| Инструмент | Команда |
|:--|:--|
| **Claude Code** (плагин) | `/plugin marketplace add expl01t-search/exteragram-plugin-skill`<br>`/plugin install exteragram-plugin@exteragram-tools` |
| **Любой агент** из [Skills CLI](https://skills.sh)<br><sub>Claude Code, Codex, Cursor, Gemini CLI, Copilot, Windsurf, OpenCode и др.</sub> | `npx skills add expl01t-search/exteragram-plugin-skill --global --agent '*'` |
| **pi** | `pi install git:github.com/expl01t-search/exteragram-plugin-skill` |

> [!NOTE]
> Без `--global` Skills CLI ставит скилл только в текущий проект. Вместо `'*'`
> можно указать одного агента, например `--agent codex`.

<details>
<summary><b>Установщик из репозитория</b> &nbsp;<sub>Python 3.8+, 16 целей</sub></summary>
<br>

```sh
git clone https://github.com/expl01t-search/exteragram-plugin-skill
cd exteragram-plugin-skill
python install.py                                  # Claude Code, Codex CLI, ~/.agents/skills
python install.py --project ~/dev/my-plugin all    # правила для всех инструментов в проекте
python install.py --list                           # все цели
```

`--project` копирует скилл в `<проект>/.agents/skills/exteragram-plugin` и
создаёт файл правил для каждого инструмента. Правило коротко повторяет главные
требования и отправляет агента в `SKILL.md`. В общие файлы (`AGENTS.md`,
`GEMINI.md`, `.rules`, `.junie/guidelines.md`) установщик дописывает блок между
метками и при повторном запуске обновляет его, ничего не дублируя.

| Цель | Инструмент | Куда |
|:--|:--|:--|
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
</details>

<details>
<summary><b>Вручную, из релиза</b> &nbsp;<sub>Claude.ai, ChatGPT, Gemini, aider</sub></summary>
<br>

Готовые файлы лежат в [последнем релизе](https://github.com/expl01t-search/exteragram-plugin-skill/releases/latest):

| Файл | Для чего |
|:--|:--|
| `exteragram-plugin.zip` | Claude.ai и Claude Desktop: Settings → Capabilities → Skills → загрузить ZIP. Для любого агента со скиллами: распаковать в его папку скиллов (`~/.claude/skills/`, `~/.codex/skills/` и т.п.) |
| `exteragram-plugin.md` | весь скилл одним файлом: для ChatGPT (проект или GPT, файл знаний), Gemini Gems, проектов Claude.ai, Perplexity Spaces, а также `aider --read exteragram-plugin.md` |

Для агента без скиллов и правил хватит одной строки в его системных
инструкциях: «Для плагинов exteraGram следуй файлу `exteragram-plugin.md`».
</details>

Скилл подключается сам, когда в запросе есть exteraGram, `.plugin`, `.elyx`,
`BasePlugin` или «плагин для экстераграма».

### Автообновление

В начале задачи агент запускает `scripts/self_update.py`, и скилл подтягивает
последний коммит из `main`. Правка, запушенная в репозиторий, доходит до всех
установленных копий без переустановки: копия проверяет GitHub не чаще раза в
пять минут.

- Копия внутри клона репозитория обновляется через `git merge --ff-only`, и
  только если в ней нет незакоммиченных правок и неотправленных коммитов.
- Любая другая копия скачивает архив нового коммита и заменяет только
  изменившиеся файлы. Прежние версии остаются в `.update-backup/`, а файлы,
  исправленные прямо в установленной копии, скрипт не трогает.
- `EXTERAGRAM_SKILL_AUTO_UPDATE=0` выключает обновление,
  `EXTERAGRAM_SKILL_REPO=owner/repo@branch` переключает его на форк или ветку.
- Однофайловый `exteragram-plugin.md` и копии в папках только для чтения сами
  не обновляются. Агент с доступом к сети в этом случае читает свежий
  `SKILL.md` прямо из `main`.

## Что можно попросить

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-ask-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-ask-light.svg">
  <img src="assets/sec-ask-dark.svg" alt="$ ask: 8 примеров запросов" width="100%">
</picture>

| | Задача | Пример запроса |
|:-:|:--|:--|
| ✍️ | **Написать** | «Сделай плагин, который скрывает "печатает" и онлайн, с переключателями в настройках» |
| 🩹 | **Починить** | «Плагин падает при отправке фото, вот трейсбэк из logcat» |
| ⚡ | **Ускорить** | «Чат лагает при скролле с тех пор, как я добавил хук на шапку» |
| 🔁 | **Перенести** | «Переведи мой `.plugin` на SDK 1.4.6.5 и в Elyx с ru/en» |
| 🎣 | **Перехватить** | «Поменяй имена в списке чатов, но не в профиле» (partial hook) |
| 🎛️ | **Сделать UI** | «Добавь в меню сообщения пункт "Скопировать ID" и экран настроек с превью» |
| 📦 | **Собрать** | «Упакуй проект в `.elyx` и проверь, что `refmap.yml` в корне» |
| 🚀 | **Опубликовать** | «Сгенерируй `extera-plugins.json` для моего репозитория на GitHub» |

## До и после

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-diff-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-diff-light.svg">
  <img src="assets/sec-diff-dark.svg" alt="$ check ghost_mode.plugin: 1 error(s), 1 warning(s) → 0" width="100%">
</picture>

Частая ошибка: хук объявлен, но не зарегистрирован, а одна из веток ничего не
возвращает. Плагин при этом не работает и не пишет ошибок.

```diff
+TYPING = ("TL_messages_setTyping",
+          "TL_messages_setEncryptedTyping")
+
 class GhostMode(BasePlugin):
+    def on_plugin_load(self):
+        for name in TYPING:
+            self.add_hook(name)
+
     def pre_request_hook(self, request_name, account, request):
-        if request_name == "TL_messages_setTyping":
+        if request_name in TYPING:
             return HookResult(strategy=HookStrategy.CANCEL)
+        return HookResult()
```

<table>
<tr><th>❌ Было</th><th>✅ Стало</th></tr>
<tr><td valign="top">

```text
$ check_plugin.py ghost_mode.plugin
ERROR ghost_mode.plugin: GhostMode defines TL
      hooks but never calls self.add_hook(...)
WARN  ghost_mode.plugin:14: pre_request_hook
      can reach its end without returning
      HookResult; end it with return HookResult()

1 error(s), 1 warning(s)
```

</td><td valign="top">

```text
$ check_plugin.py ghost_mode.plugin
0 error(s), 0 warning(s)
```

</td></tr>
</table>

## Как это устроено

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-how-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-how-light.svg">
  <img src="assets/sec-how-dark.svg" alt="$ cat SKILL.md: правила → справочники → код → проверка" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/graph-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/graph-light.svg">
  <img src="assets/graph-dark.svg" alt="Схема: запрос → SKILL.md (правила и маршрутизация) → 17 справочников и индексы 41 класса, шаблоны .plugin и Elyx → код → check_plugin.py; при ошибках обратно к коду, если чисто → build_elyx.py → build_index.py (каталог)" width="100%">
</picture>

<details>
<summary><sub>та же схема в Mermaid</sub></summary>
<br>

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
</details>

Агент начинает с `SKILL.md`. Там описано, с какого сценария начать (написать,
починить, улучшить, перенести, опубликовать), что в плагине обязательно и чего в
нём быть не должно, выбор формата, 11 жёстких правил и таблица «какой справочник
открыть под задачу». Агент открывает только нужные справочники и не тратит на
остальные контекст.

<details>
<summary><b>Все 17 справочников</b></summary>
<br>

| Справочник | О чём |
|:--|:--|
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
</details>

## Инструменты

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-tools-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-tools-light.svg">
  <img src="assets/sec-tools-dark.svg" alt="$ ls scripts/: check_plugin, build_elyx, build_index, devserver_client, self_update" width="100%">
</picture>

Скрипты работают на Python 3.10+ без зависимостей (PyYAML необязателен).

| Скрипт | Что делает |
|:--|:--|
| `check_plugin.py` | линтер для `.plugin`, папки Elyx или архива: метаданные, `id`, незарегистрированные хуки, ветки без `HookResult` (включая `if` без `else` в конце хука), блокирующие вызовы в хуках и в функциях, которые хук вызывает напрямую, int32-литералы, импорты Telethon/Pyrogram/asyncio, фабрики настроек внутри `create_settings`, то, на что ругается анализатор при установке (`exec`/`eval`, `getattr` с вычисляемым именем, загрузка DEX и нативных библиотек), `refmap` и строки |
| `build_elyx.py` | собирает `.elyx`: `refmap.yml` в корне, явные каталоги, без `.git` и кэшей; перед сборкой запускает чекер |
| `build_index.py` | генерирует `extera-plugins.json` с sha256, размером и `updated_at` |
| `devserver_client.py` | `ping`, `plugins`, `write`, `reload`, `elyx-push` через `adb forward tcp:42690` |
| `self_update.py` | обновляет установленную копию скилла из GitHub; агент запускает его в начале задачи |

```powershell
python skills/exteragram-plugin/scripts/check_plugin.py my_plugin.plugin
python skills/exteragram-plugin/scripts/build_elyx.py my_project builds/my_plugin.elyx
python skills/exteragram-plugin/scripts/build_index.py . --name "My Plugins"
```

<details>
<summary><b>Структура репозитория</b></summary>
<br>

```text
skills/exteragram-plugin/
├── SKILL.md
├── references/        17 справочников + classes/ (индексы классов)
├── templates/
│   ├── single_file/hello_world.plugin
│   └── elyx/          refmap · metainfo · src/ · strings/ · assets/
├── scripts/           check_plugin · build_elyx · build_index · devserver_client · java_index · self_update
└── agents/openai.yaml карточка для агентов OpenAI (Codex)
.claude-plugin/        плагин и маркетплейс Claude Code
.cursor-plugin/        плагин Cursor
package.json           пакет pi
AGENTS.md              инструкции для агентов, читающих AGENTS.md
install.py             установщик для 16 целей (+ обёртки install.ps1, install.sh)
tools/                 validate.py, build_dist.py, gen_class_index.py, gen_readme_art.py
.github/workflows/     проверка на каждый push, релиз по тегу v*
assets/                SVG-графика README (tools/gen_readme_art.py)
```
</details>

## Совместимость

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-compat-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-compat-light.svg">
  <img src="assets/sec-compat-dark.svg" alt="$ version --all: что с чем работает" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/fetch-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/fetch-light.svg">
  <img src="assets/fetch-dark.svg" alt="Версии: SDK 1.4.6.5, последний в exteraGram 13.2.2; загрузчик плагинов с 12.5.1; Python 3.11 на устройстве, скрипты на Python 3.10+; 17 справочников; 40 ключевых классов и все TL-объекты; 11 жёстких правил; 16 целей установщика (Python 3.8+); 36 страниц официальной документации; MIT, неофициальный скилл" width="100%">
</picture>

| | Версия |
|:--|:--|
| **SDK** | 1.4.6.5, последний SDK в exteraGram 13.2.2 |
| **exteraGram** | 13.2.2: под неё собраны индексы классов, шаблоны (`__app_version__ = ">=13.2.2"`) и правила скилла. Сам загрузчик плагинов работает с 12.5.1 |
| **Python на устройстве** | 3.11 |
| **Агенты** | скиллы: Claude Code, Codex CLI, Claude.ai, pi и всё, что ставит Skills CLI; правила: Cursor, Copilot, Windsurf, Gemini CLI, Cline, Roo, Kilo, Continue, Amazon Q, Junie, Zed; любой чат через единый `.md` |

## FAQ

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-faq-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-faq-light.svg">
  <img src="assets/sec-faq-dark.svg" alt="$ faq: частые вопросы" width="100%">
</picture>

<details>
<summary><b>Агент может запустить плагин сам?</b></summary>
<br>

Нет, плагины работают только внутри приложения на телефоне. Агент проверяет код
статически и говорит, что именно потестировать и какой командой снять логи
(`adb logcat -s plugin.<id>`).
</details>

<details>
<summary><b>Откуда информация?</b></summary>
<br>

Из всех 36 страниц [официальной документации](https://plugins.exteragram.app/docs),
из стабов SDK в [exteraSquad/plugins-pysdk-builds](https://github.com/exteraSquad/plugins-pysdk-builds)
и из опыта разработки UI-плагинов под exteraGram от 12.x до 13.2.
</details>

<details>
<summary><b>Вышел новый SDK. Что делать?</b></summary>
<br>

Открой issue или PR. Сигнатуры собраны в `references/sdk-api.md`, обновлять
нужно в первую очередь их.
</details>

> [!IMPORTANT]
> Скилл неофициальный и не связан с exteraSquad.

---

## English

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/sec-english-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/sec-english-light.svg">
  <img src="assets/sec-english-dark.svg" alt="$ export LANG=en: English summary" width="100%">
</picture>

**exteragram-plugin** is a skill for AI coding agents that write exteraGram
plugins. With it, the agent can write new plugins, fix broken ones, speed up hot
hooks, port code to SDK 1.4.6.5 and to Elyx, build `.elyx` archives and publish
to plugin repositories.

The skill has 17 references distilled from the official docs and the SDK stubs,
plus field and method indexes of 40 key Telegram classes and every TL object,
generated from exteraGram 13.2.2 sources. They cover the lifecycle, TL
request/update/send hooks, settings UI, client utilities, dialogs, Xposed and
partial hooks, MVEL filters, Java class proxies, files, intents, PIP and Elyx,
plus step-by-step workflows, an anti-pattern list with fixes, and a map of which
sources to trust. `SKILL.md` adds 11 hard rules against the usual failures:
unregistered hooks, missing `HookResult`, the wrong account, a blocked UI thread
and int32 colours. The scripts are a static checker, an Elyx builder, a
repository index generator and a dev-server client.

Installed copies stay current: at the start of a task the agent runs
`scripts/self_update.py`, which brings the copy up to the latest commit of
`main` (`git merge --ff-only` in a clean clone, changed files only elsewhere,
local edits kept). `EXTERAGRAM_SKILL_AUTO_UPDATE=0` turns it off.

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

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/footer-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/footer-light.svg">
  <img src="assets/footer-dark.svg" alt="$ exit 0: MIT, неофициальный, не связан с exteraSquad" width="100%">
</picture>

<p align="center">
  <a href="https://github.com/expl01t-search/exteragram-plugin-skill/releases/latest">Releases</a> &nbsp;·&nbsp;
  <a href="https://github.com/expl01t-search/exteragram-plugin-skill/issues">Issues</a> &nbsp;·&nbsp;
  <a href="https://plugins.exteragram.app/docs">exteraGram plugin docs</a>
  <br><br>
  <sub>MIT · not affiliated with exteraSquad</sub>
</p>
