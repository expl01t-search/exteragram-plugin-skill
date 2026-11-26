from typing import Any, List

from base_plugin import BasePlugin, HookResult, HookStrategy
from elyx import get_environment, settings, strings
from ui.settings import Header, Input, Switch, Text

from src.greeting import build_greeting

COMMAND = ".hello"


class ElyxHelloPlugin(BasePlugin):
    def on_plugin_load(self):
        self.add_on_send_message_hook()
        assets = get_environment().get("assets")
        if assets is not None and "wave" in assets:
            self.logger.debug("asset path %s", assets.wave.path_str)
        self.logger.info(strings("loaded"))

    def on_plugin_unload(self):
        pass

    def create_settings(self) -> List[Any]:
        return [
            Header(text=strings("settings_title")),
            Switch(key="enabled", text=strings("enabled"), default=True, icon="msg_settings"),
            Input(
                key="default_name",
                text=strings("name_label"),
                subtext=strings("name_hint"),
                default="Alice",
                icon="msg_edit",
            ),
            Text(text=build_greeting(settings.get("default_name", "Alice")), icon="msg_info"),
        ]

    def on_send_message_hook(self, account: int, params: Any) -> HookResult:
        if not settings.get("enabled", True):
            return HookResult()
        text = getattr(params, "message", None)
        if not isinstance(text, str):
            return HookResult()
        text = text.strip()
        if text != COMMAND and not text.startswith(COMMAND + " "):
            return HookResult()
        name = text[len(COMMAND):].strip() or settings.get("default_name", "")
        params.message = build_greeting(name)
        return HookResult(strategy=HookStrategy.MODIFY, params=params)
