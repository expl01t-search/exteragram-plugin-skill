# SDK API signatures (from official stubs, SDK 1.4.6.5 as shipped in exteraGram 13.2.2; stubs of 2026-11-24)

Source: `stubs.zip` → `pyi-files.zip` in
https://github.com/exteraSquad/plugins-pysdk-builds/releases. Re-check when
the SDK updates. Modules: `base_plugin`, `client_utils`, `android_utils`,
`hook_utils`, `file_utils`, `intents`, `log_utils`, `markdown_utils`,
`plugin_settings`, `dev_server`, `ui.settings`, `ui.alert`, `ui.bulletin`,
`extera_utils.{classes,text_formatting,lifecycle,metadata_parser}`, `elyx`
(implemented by `elyxcore`).

## base_plugin

```python
class HookStrategy(Enum): CANCEL, MODIFY, DEFAULT, MODIFY_FINAL
class IntentHookType(Enum): BEFORE = 0, AFTER = 1
@dataclass class HookResult: strategy=DEFAULT, request, response, update, updates, error, params
class PluginError(Exception): plugin_id
class MethodReplacement: replace_hooked_method(param) -> Any        # abstract
class MethodHook: before_hooked_method(param); after_hooked_method(param)
class BaseHook(MethodHook): __init__(plugin=None, *, before=None, after=None, before_filters=None, after_filters=None)
class PartialChain: java, threw, this_object, caller, args, arg(i), proceed(*args), throw_to_caller(t)
class AppEvent(Enum): START, STOP, PAUSE, RESUME
class MenuItemType(Enum): MESSAGE_CONTEXT_MENU, DRAWER_MENU, MAIN_MENU, CHAT_ACTION_MENU, PROFILE_ACTION_MENU
@dataclass class MenuItemData: menu_type, text, on_click, item_id=None, icon=None, subtext=None,
                                condition=None, priority=0, on_long_click=None
class HookFilter(Enum): RESULT_IS_NULL, RESULT_IS_TRUE, RESULT_IS_FALSE, RESULT_NOT_NULL,
    ResultIsInstanceOf(clazz), ResultEqual(v), ResultNotEqual(v), ArgumentIsNull(i), ArgumentIsTrue(i),
    ArgumentIsFalse(i), ArgumentNotNull(i), ArgumentIsInstanceOf(i, clazz), ArgumentEqual(i, v),
    ArgumentNotEqual(i, v), Condition(condition: str, object=None), Or(*filters)
def hook_filters(*filters)            # decorator for MethodHook methods

class BasePlugin:
    id, name, description, author, min_version, version, requirements, icon, error_message, enabled, initialized
    stop_event                                    # property
    register_cleanup(cleanup)
    on_plugin_load(); on_plugin_unload(); create_settings() -> list; on_app_event(event_type)
    pre_request_hook(request_name, account, request) -> HookResult
    post_request_hook(request_name, account, response, error) -> HookResult
    on_update_hook(update_name, account, update) -> HookResult
    on_updates_hook(container_name, account, updates) -> HookResult
    on_send_message_hook(account, params) -> HookResult
    add_hook(name, match_substring=False, priority=0); add_on_send_message_hook(priority=0); remove_hook(name)
    add_file_hook(file_info); remove_file_hook(ext, secret)
    add_intent_hook(info: IntentsManager.HandlerInfo, type: IntentHookType); remove_intent_hook(handle_or_id)
    get_setting(key, default=None); set_setting(key, value, reload_settings=False)
    export_settings() -> dict; import_settings(settings, reload_settings=True)
    hook_method(member, xposed_hook=None, priority=None, *, before=None, after=None,
                before_filters=None, after_filters=None) -> Unhook | None
    hook_all_methods(cls, name, xposed_hook=None, priority=None, *, before, after, before_filters, after_filters) -> list | None
    hook_all_constructors(cls, xposed_hook=None, priority=None, *, ...) -> list | None
    unhook_method(unhook)
    hook_call_site(in_method, callee, callback, occurrence=-1, priority=None)
    hook_field_read(in_method, field, callback, occurrence=-1, priority=None)
    hook_field_write(in_method, field, callback, occurrence=-1, priority=None)
    hook_string_constant(in_method, text, callback, occurrence=-1, priority=None)
    hook_return_value(in_method, callback, occurrence=-1, priority=None)
    unhook_partial(handle)
    logger (property, settable); log(message)  # legacy
    client(account=None) -> AccountClient
    add_menu_item(MenuItemData) -> str | None; remove_menu_item(item_id) -> bool
```

Methods marked `@_while_plugin_active` in stubs (`add_hook`, `hook_*`,
`add_menu_item`, …) only work while the plugin is loaded. Call them from
`on_plugin_load` or later, never at import time.

## client_utils

```python
STAGE_QUEUE, GLOBAL_QUEUE, CACHE_CLEAR_QUEUE, SEARCH_QUEUE, PHONE_BOOK_QUEUE, THEME_QUEUE,
EXTERNAL_NETWORK_QUEUE, PLUGINS_QUEUE
get_selected_account() -> int; get_hook_account() -> int | None; account_scope(account)  # ctx manager
get_queue_by_name(name); run_on_queue(fn, queue_name=PLUGINS_QUEUE, delay=0) -> handle (.cancel())
send_request(request, fn, *, account=None) -> int   # request id; fn(response, error)
get_last_fragment(); get_account_instance(account=None); get_messages_controller(account=None) ...
get_media_controller()  # no account
send_message(params: dict, parse_mode=None, *, account=None)
send_text(peer, text, *, account=None, parse_mode=None, **kwargs)
send_photo(peer, file_path, caption='', high_quality=False, *, account=None, parse_mode=None, **kwargs)
send_document / send_video / send_audio(peer, file_path, caption='', *, account=None, parse_mode=None, **kwargs)
edit_message(message_obj, text=None, file_path=None, with_spoiler=False, *, account=None, parse_mode=None, **kwargs)
class AccountClient(account): same getters/senders without account arg, send_request(request, fn)
get_client(account=None) -> AccountClient
class NotificationCenterDelegate: didReceivedNotification(id, account, args)
```

## android_utils / hook_utils / file_utils

```python
OnClickListener(fn); OnLongClickListener(fn); run_on_ui_thread(func, delay=0) -> handle (.cancel()); log(data); copy_to_clipboard(text); R(fn)
find_class(name); java_class(clazz); get_method(clazz, name, *param_types); get_constructor(clazz, *param_types)
get_field(clazz, name); get_private_field(obj, name); set_private_field(obj, name, value) -> bool
get_static_private_field(cls, name); set_static_private_field(cls, name, value) -> bool
get_plugins_dir() get_cache_dir() get_files_dir() get_images_dir() get_videos_dir() get_audios_dir() get_documents_dir()
ensure_dir_exists(path); list_dir(path, recursive=False, include_files=True, include_dirs=False, extensions=None)
read_file / write_file / read_file_bytes / write_file_bytes / delete_file
FilesController: SUPPORT_ICONS, Place, FileInfo(ext, on_click, whitelist_places=[], blacklist_places=[], get_icon=None),
                 OnClickArgs, register(info) -> secret, unregister(ext, secret)
```

## intents

```python
IntentsManager.HandlerInfo(callback, scheme=None, host=None, path=None, required_path_args_names=None,
                           priority=0, action=None, whitelist_flags=None, blacklist_flags=None, type=None, categories=None)
IntentsManager.new_global_before_handler(info) -> HandlerHandle   # docs also show kwargs form
IntentsManager.new_global_after_handler(info) -> HandlerHandle
IntentsManager.unhandle(handler_id); HandlerHandle.unhandle(); IntentsManager.parse(url) -> dict
IntentsManager.HandlerNotRegistered
```

## ui.settings

```python
Switch(key, text, default: bool, subtext=, icon=, on_change=, on_long_click=, link_alias=)
Selector(key, text, default: int, items: list[str], icon=, on_change=, on_long_click=, link_alias=)
Input(key, text, default='', subtext=, icon=, on_change=, on_long_click=, link_alias=)
Text(text, subtext=, icon=, accent=False, red=False, on_click=, create_sub_fragment=, on_long_click=, link_alias=)
Header(text); Divider(text=None)
EditText(key, hint, default='', multiline=False, max_length=, mask=, on_change=)
Custom(item=None, view=None, factory=None, factory_args=None, on_click=, on_long_click=, create_sub_fragment=, link_alias=)
SimpleSettingFactory(create_view, bind_view, *, is_clickable=False, is_shadow=False, create_item=None,
                     on_click=None, on_long_click=None, attached_view=None, equals=None, content_equals=None)
    .instance.java, .release(), __call__(*args, create_sub_fragment=None, link_alias=None) -> Custom
```

## ui.alert / ui.bulletin

```python
AlertDialogBuilder(context, progress_style=ALERT_TYPE_MESSAGE, resources_provider=None)
  ALERT_TYPE_MESSAGE / ALERT_TYPE_LOADING / ALERT_TYPE_SPINNER; BUTTON_POSITIVE / BUTTON_NEGATIVE / BUTTON_NEUTRAL
  set_title, set_message, set_message_text_view_clickable, set_view(view, height=-2), set_items(items, listener, icons=None),
  set_positive_button / set_negative_button / set_neutral_button(text, listener(bld, which)), make_button_red(type),
  set_on_back_button_listener, set_on_dismiss_listener(fn(bld)), set_on_cancel_listener(fn(bld)),
  set_top_image, set_top_drawable, set_top_animation, set_dim_enabled, set_dialog_button_color_key,
  set_blurred_background, set_cancelable, set_canceled_on_touch_outside, create, show, dismiss,
  get_dialog, get_button, set_progress
BulletinHelper: DURATION_SHORT/LONG/PROLONG, show_info, show_error, show_success, show_simple(text, icon_res_id),
  show_two_line(title, subtitle, icon_res_id), show_with_button(text, icon_res_id, button_text, on_click, fragment=None, duration=),
  show_undo(text, on_undo, on_action=None, subtitle=None), show_copied_to_clipboard(message=None),
  show_link_copied(is_private_link_info=False), show_file_saved_to_gallery(is_video=False, amount=1),
  show_file_saved_to_downloads(file_type_enum_name='UNKNOWN', amount=1)    # all accept fragment=None
```

## log_utils

```python
class Logger: tag, level, effective_level, verbose/debug/info/warning/error(msg, *args, exc_info=None, stacklevel=1),
  exception(msg, *args, stacklevel=1), log(level, msg, *args), dump(obj, label=None, *, level=DEBUG, depth=2, max_items=20),
  timed(label, level=DEBUG), is_enabled_for(level), child(name), add_handler(h), remove_handler(h) -> bool
LogLevel: VERBOSE, DEBUG, INFO, WARNING, ERROR, OFF; LogRecord; get_logger(name=None); dump(obj, depth=2, max_items=20) -> str
```

## elyx

```python
__all__ = Asset, AssetNotFoundException, Assets, AssetsDirNotFoundException, Callback, Callback2, Callback3,
          CallbackReturn, LazyDict, OnClickListener, Runnable, SettingsController, Strings, gen, gen2,
          get_environment, import_module, mvel_execute
# plugin-bound (explicit import only): assets, metainfo, refmap, settings, strings
SettingsController(plugin_id): get_settings, get_setting(k, d=None), get(k, d=None), set_setting(k, v, reload_settings=False),
                               set(...), clear_settings, __getitem__, __setitem__, __call__(k, d=None)
gen(java_class, method_name, return_value=False, default_value=None); gen2(java_class, return_value=False, **methods)
mvel_execute(script, data, to_type=None, java_instance=None)
```

## Other

* `extera_utils.text_formatting.parse_text(text, parse_mode='HTML', is_caption=False) -> {"message"|"caption", "entities"}`
* `markdown_utils.parse_markdown(md) -> ParsedMessage(text, entities)` (older helper)
* `plugin_settings` is the low-level store (`get_all_settings`, `set_all_settings`, …); use the BasePlugin helpers instead.
* `_sdk_version.__version__` is the runtime SDK version string; `__beta__` is a bool.
