#!/usr/bin/env python3
"""Static checker for exteraGram plugins.

Usage:
    python check_plugin.py path/to/plugin.plugin
    python check_plugin.py path/to/elyx_project_dir
    python check_plugin.py path/to/archive.elyx

Checks are static (ast only, nothing is executed): metadata, id rules, hook
registration, hook paths that end without HookResult, blocking calls in hooks
and in helpers a hook calls directly, int32 literals, foreign Telegram libs,
code the install-time analyzer reports, Elyx refmap/metainfo/strings.

Exit code 1 when errors are found. Needs Python 3.10+; PyYAML is optional
(used for Elyx refmap/metainfo/strings when available).
"""
from __future__ import annotations

import ast
import json
import re
import sys
import zipfile
from pathlib import Path

ID_RE_SINGLE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{1,31}$")
ID_RE_ELYX = re.compile(r"^[A-Za-z0-9_]{2,32}$")
CATEGORIES = {"appearance", "chats", "media", "privacy", "tools", "integrations", "fun", "libraries"}
META_KEYS = {
    "__id__", "__name__", "__description__", "__author__", "__version__", "__icon__",
    "__app_version__", "__sdk_version__", "__min_version__", "__requirements__", "__category__",
}
TL_HOOKS = {"pre_request_hook", "post_request_hook", "on_update_hook", "on_updates_hook"}
ALL_HOOKS = TL_HOOKS | {"on_send_message_hook"}
RESERVED_ROOTS = {
    "android", "androidx", "base_plugin", "client_utils", "com", "de", "elyx", "hook_utils",
    "importlib", "java", "org", "ui", "json", "typing", "os", "sys", "re", "time", "pathlib",
    "logging", "threading", "collections", "dataclasses",
}
# Top-level modules of the plugins SDK (1.4.6.5) plus Chaquopy's `java` package.
SDK_MODULES = {
    "_sdk_version", "android_utils", "base_plugin", "client_utils", "dev_server", "elyx", "elyxcore",
    "extera_utils", "file_utils", "hook_utils", "intents", "log_utils", "markdown_utils",
    "plugin_settings", "ui", "java",
}


def module_name_taken(pid):
    """Single-file ids become module names; the app checks importlib.util.find_spec(id).
    Installed PIP packages count too, but they are only known on the device."""
    stdlib = getattr(sys, "stdlib_module_names", frozenset())
    return pid in SDK_MODULES or pid in stdlib


BLOCKING = {
    ("time", "sleep"), ("requests", "get"), ("requests", "post"), ("requests", "put"),
    ("requests", "delete"), ("requests", "request"), ("urllib.request", "urlopen"),
    ("socket", "create_connection"), ("subprocess", "run"),
}
LOG_METHODS = {"verbose", "debug", "info", "warning", "error", "exception"}
FOREIGN_LIBS = {"telethon", "pyrogram", "aiogram", "telebot", "telegram", "tdlib", "pytdbot"}
DYNAMIC_CODE = {"exec", "eval", "compile", "__import__"}
DYNAMIC_ATTR = {"getattr", "setattr", "delattr"}
NATIVE_CALLS = {"System.load", "System.loadLibrary"}
FUNC_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, where, msg):
        self.items.append((level, where, msg))

    def error(self, where, msg):
        self.add("ERROR", where, msg)

    def warn(self, where, msg):
        self.add("WARN", where, msg)

    def info(self, where, msg):
        self.add("INFO", where, msg)

    @property
    def errors(self):
        return sum(1 for i in self.items if i[0] == "ERROR")

    def print(self):
        order = {"ERROR": 0, "WARN": 1, "INFO": 2}
        for level, where, msg in sorted(self.items, key=lambda i: order[i[0]]):
            print("%-5s %s: %s" % (level, where, msg))
        warns = sum(1 for i in self.items if i[0] == "WARN")
        print("\n%d error(s), %d warning(s)" % (self.errors, warns))


def load_structured(name, text):
    if name.endswith(".json"):
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        return simple_yaml(text)
    return yaml.safe_load(text)


def simple_yaml(text):
    data, current = {}, None
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")) and current:
            item = line.strip()
            if item.startswith("- "):
                if not isinstance(data.get(current), list):
                    data[current] = []
                data[current].append(item[2:].strip().strip('"\''))
            elif ":" in item:
                if not isinstance(data.get(current), dict):
                    data[current] = {}
                k, v = item.split(":", 1)
                data[current][k.strip()] = v.strip().strip('"\'')
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            current = k.strip()
            v = v.strip()
            data[current] = v.strip('"\'') if v else None
    return data


def parse_py(src, where, rep):
    try:
        return ast.parse(src, filename=where, feature_version=(3, 11))
    except SyntaxError as e:
        rep.error("%s:%s" % (where, e.lineno), "syntax error for Python 3.11: %s" % e.msg)
        return None


def base_names(cls):
    out = []
    for b in cls.bases:
        if isinstance(b, ast.Name):
            out.append(b.id)
        elif isinstance(b, ast.Attribute):
            out.append(b.attr)
    return out


def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def loader_value(node):
    """Mirror extera_utils.metadata_parser: only a constant or a list of constants is read."""
    if isinstance(node, ast.Constant):
        return True, node.value
    if isinstance(node, ast.List) and all(isinstance(e, ast.Constant) for e in node.elts):
        return True, [e.value for e in node.elts]
    return False, None


def check_metadata_single(tree, where, rep):
    meta = {}
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                if not (isinstance(t, ast.Name) and t.id in META_KEYS):
                    continue
                loc = "%s:%d" % (where, node.lineno)
                if isinstance(node, ast.AnnAssign):
                    meta.setdefault(t.id, None)
                    rep.error(loc, "%s has a type annotation: the loader skips annotated assignments; "
                                   "write %s = \"...\"" % (t.id, t.id))
                    continue
                ok, value = loader_value(node.value)
                if ok:
                    meta[t.id] = value
                else:
                    meta[t.id] = None
                    rep.error(loc, "%s must be a plain literal or a list of literals: the loader reads it "
                                   "with ast and silently ignores computed values" % t.id)
    pid = meta.get("__id__")
    if "__id__" in meta and pid is None:
        pass
    elif not pid:
        rep.error(where, "missing __id__")
    elif not isinstance(pid, str) or not ID_RE_SINGLE.match(pid):
        rep.error(where, "__id__ %r must be 2-32 chars, start with a letter, [A-Za-z0-9_-]" % (pid,))
    else:
        if "-" in pid:
            rep.warn(where, "__id__ contains '-': allowed for single-file, rejected by Elyx; prefer '_'")
        if module_name_taken(pid):
            rep.error(where, "__id__ %r is the name of a Python module (stdlib, SDK or Java bridge): the app "
                             "refuses to install it ('already used as a Python module name')" % pid)
    if not meta.get("__name__"):
        rep.error(where, "missing __name__")
    for key in ("__version__", "__description__", "__author__", "__app_version__", "__sdk_version__"):
        if key not in meta:
            rep.warn(where, "missing %s" % key)
    if "__min_version__" in meta and "__app_version__" not in meta:
        rep.info(where, "__min_version__ is legacy; prefer __app_version__ = \">=x.y.z\"")
    if not ("__category__" in meta and meta["__category__"] is None):   # None = already reported
        check_category(meta.get("__category__"), where, rep)
    req = meta.get("__requirements__")
    if req is not None and not isinstance(req, list):
        rep.warn(where, "__requirements__ should be a list of PEP 508 strings")
    return meta


def check_category(cat, where, rep):
    if cat is None:
        rep.warn(where, "no category: plugin won't appear under catalog filters")
        return
    cats = [cat] if isinstance(cat, str) else list(cat or [])
    if len(cats) > 3:
        rep.warn(where, "more than 3 categories")
    for c in cats:
        if c not in CATEGORIES:
            rep.warn(where, "unknown category %r (valid: %s)" % (c, ", ".join(sorted(CATEGORIES))))


def always_exits(stmts):
    """True when this statement list can't run off its end (every path returns or raises)."""
    return any(stmt_exits(s) for s in stmts)


def stmt_exits(s):
    if isinstance(s, (ast.Return, ast.Raise)):
        return True
    if isinstance(s, ast.If):
        return always_exits(s.body) and always_exits(s.orelse)
    if isinstance(s, (ast.With, ast.AsyncWith)):
        return always_exits(s.body)
    if isinstance(s, (ast.Try, getattr(ast, "TryStar", ast.Try))):
        if always_exits(s.finalbody):
            return True
        return (always_exits(s.body) or always_exits(s.orelse)) and all(always_exits(h.body) for h in s.handlers)
    if isinstance(s, getattr(ast, "Match", ())):
        has_default = any(isinstance(c.pattern, ast.MatchAs) and c.pattern.pattern is None and c.guard is None
                          for c in s.cases)
        return has_default and all(always_exits(c.body) for c in s.cases)
    if isinstance(s, ast.While):
        return isinstance(s.test, ast.Constant) and bool(s.test.value) and not loop_breaks(s.body)
    return False


def loop_breaks(stmts):
    """True when a `break` in these statements leaves the enclosing loop (nested loops/functions excluded)."""
    for s in stmts:
        if isinstance(s, ast.Break):
            return True
        if isinstance(s, (ast.For, ast.AsyncFor, ast.While) + FUNC_NODES + (ast.ClassDef,)):
            if isinstance(s, (ast.For, ast.AsyncFor, ast.While)) and loop_breaks(s.orelse):
                return True
            continue
        for field in ("body", "orelse", "finalbody"):
            if loop_breaks(getattr(s, field, None) or []):
                return True
        for h in getattr(s, "handlers", None) or []:
            if loop_breaks(h.body):
                return True
        for c in getattr(s, "cases", None) or []:
            if loop_breaks(c.body):
                return True
    return False


def direct_calls(fn):
    """("self", name) / ("name", name) for calls that run synchronously in fn's own body.

    Lambdas and nested defs are skipped: they are deferred (run_on_queue(lambda: ...),
    Thread(target=...)) unless called directly, which shows up as a plain-name call.
    """
    out = set()

    def walk(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, FUNC_NODES + (ast.Lambda, ast.ClassDef)):
                continue
            if isinstance(child, ast.Call):
                f = child.func
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "self":
                    out.add(("self", f.attr))
                elif isinstance(f, ast.Name):
                    out.add(("name", f.id))
            walk(child)

    walk(fn)
    return out


def hook_reach(tree):
    """Map id(function node) -> hook name, for hooks and the helpers they call synchronously."""
    module_funcs = {n.name: n for n in tree.body if isinstance(n, FUNC_NODES)}
    reach = {}
    for cls in (n for n in tree.body if isinstance(n, ast.ClassDef) and "BasePlugin" in base_names(n)):
        methods = {f.name: f for f in cls.body if isinstance(f, FUNC_NODES)}
        stack = [(methods[h], h) for h in sorted(ALL_HOOKS & set(methods))]
        while stack:
            fn, hook = stack.pop()
            if id(fn) in reach:
                continue
            reach[id(fn)] = hook
            nested = {n.name: n for n in ast.walk(fn) if isinstance(n, FUNC_NODES) and n is not fn}
            for kind, name in direct_calls(fn):
                target = methods.get(name) if kind == "self" else nested.get(name) or module_funcs.get(name)
                if target is not None:
                    stack.append((target, hook))
    return reach


class CodeVisitor(ast.NodeVisitor):
    def __init__(self, where, rep, elyx, reach=None):
        self.where, self.rep, self.elyx = where, rep, elyx
        self.reach = reach or {}
        self.func_stack = []

    def loc(self, node):
        return "%s:%d" % (self.where, getattr(node, "lineno", 0))

    def func_names(self):
        return [getattr(n, "name", "<lambda>") for n in self.func_stack]

    def visit_FunctionDef(self, node):
        self.func_stack.append(node)
        self.generic_visit(node)
        self.func_stack.pop()

    def visit_AsyncFunctionDef(self, node):
        self.rep.warn(self.loc(node), "async def: no SDK API runs coroutines; use run_on_queue / callbacks")
        self.visit_FunctionDef(node)

    visit_Lambda = visit_FunctionDef

    def check_module(self, mod, node):
        root = (mod or "").split(".")[0]
        if root in FOREIGN_LIBS:
            self.rep.error(self.loc(node), "%s is not an exteraGram API; use client_utils / TLRPC" % root)
        elif root == "asyncio":
            self.rep.warn(self.loc(node), "asyncio: no SDK API runs coroutines; use run_on_queue / callbacks")
        elif root == "elyxcore":
            self.rep.warn(self.loc(node), "elyxcore is private; import from elyx")
        elif root == "ctypes":
            self.rep.warn(self.loc(node), "ctypes loads native code; the install-time security analyzer reports it")

    def visit_Import(self, node):
        for a in node.names:
            self.check_module(a.name, node)

    def visit_ImportFrom(self, node):
        if not node.level:
            self.check_module(node.module, node)
            if (node.module or "").startswith("dalvik.system") and any("ClassLoader" in a.name for a in node.names):
                self.rep.warn(self.loc(node), "DEX class loaders are reported by the install-time security analyzer; don't load DEX")

    def visit_Constant(self, node):
        if isinstance(node.value, str) and node.value.startswith("dalvik.system.") and "ClassLoader" in node.value:
            self.rep.warn(self.loc(node), "DEX class loaders are reported by the install-time security analyzer; don't load DEX")

    def visit_Attribute(self, node):
        if node.attr == "MODIFY_FINAL" and dotted(node.value) in ("HookStrategy",):
            self.rep.info(self.loc(node), "MODIFY_FINAL stops other plugins from seeing the event; MODIFY is usually enough")
        self.generic_visit(node)

    def current_hook(self):
        """(function name, hook name) when the innermost function runs synchronously inside a hook."""
        if not self.func_stack:
            return None
        fn = self.func_stack[-1]
        hook = self.reach.get(id(fn))
        return (fn.name, hook) if hook else None

    def visit_Call(self, node):
        name = dotted(node.func) or ""
        if name in DYNAMIC_CODE:
            self.rep.warn(self.loc(node), "%s() runs dynamic code; the install-time security analyzer reports it" % name)
        if name in DYNAMIC_ATTR and len(node.args) >= 2 and not (
                isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)):
            self.rep.info(self.loc(node), "%s() with a computed name is reported by the security analyzer as dynamic attribute access; use a literal name or a dict" % name)
        if name in NATIVE_CALLS:
            self.rep.warn(self.loc(node), "%s loads native code; the install-time security analyzer reports it" % name)
        if name.rsplit(".", 1)[-1] == "SimpleSettingFactory" and "create_settings" in self.func_names():
            self.rep.warn(self.loc(node), "SimpleSettingFactory inside create_settings leaks; create it once at module level")
        if name.endswith(tuple("logger." + m for m in LOG_METHODS)) and node.args:
            if isinstance(node.args[0], ast.JoinedStr):
                self.rep.info(self.loc(node), "f-string in logger call; use %s args (lazy formatting)")
        if name == "self.log" or name == "log":
            self.rep.info(self.loc(node), "legacy log(); prefer self.logger.<level>()")
        if name == "print":
            self.rep.info(self.loc(node), "print() goes to stdout; prefer self.logger")
        if self.elyx and name == "importlib.import_module":
            self.rep.warn(self.loc(node), "use elyx.import_module for plugin-local modules")
        if name.endswith(".getDeclaredMethod") and "find_class" in ast.dump(node.func):
            self.rep.warn(self.loc(node), "find_class() returns a proxy, not java.lang.Class; use get_method()")
        hooked = self.current_hook()
        if hooked:
            for mod, fn in BLOCKING:
                if name == "%s.%s" % (mod, fn) or (name == fn and fn in {"sleep", "urlopen"}):
                    func, hook = hooked
                    where = "inside a hook" if func == hook else "in %s(), which %s calls directly" % (func, hook)
                    self.rep.warn(self.loc(node), "blocking call %s %s; use run_on_queue" % (name, where))
        javaish = (
            isinstance(node.func, ast.Attribute)
            and not (isinstance(node.func.value, ast.Name) and node.func.value.id in ("self", "cls"))
            and re.match(r"^(set|draw|add|put|create|make|argb|rgb)|Color", node.func.attr) is not None
        )
        for a in node.args if javaish else ():
            if isinstance(a, ast.Constant) and isinstance(a.value, int) and not isinstance(a.value, bool):
                if 0x7FFFFFFF < a.value <= 0xFFFFFFFF:
                    self.rep.warn(self.loc(node),
                                  "int literal 0x%X > int32 max passed to a call; Java int params need signed values"
                                  % a.value)
        self.generic_visit(node)


def check_plugin_class(tree, where, rep, require_class=True):
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and "BasePlugin" in base_names(n)]
    if not classes:
        if require_class:
            rep.error(where, "no top-level class inheriting BasePlugin")
        return
    if len(classes) > 1:
        rep.warn(where, "more than one BasePlugin subclass; only the first is used")
    src_calls = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            d = dotted(n.func)
            if d:
                src_calls.add(d.rsplit(".", 1)[-1])
    for cls in classes:
        methods = {f.name: f for f in cls.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
        if methods.get("__init__") is not None:
            calls_super = any(
                isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "__init__"
                for n in ast.walk(methods["__init__"])
            )
            if not calls_super:
                rep.warn("%s:%d" % (where, methods["__init__"].lineno), "__init__ should call super().__init__()")
        if TL_HOOKS & set(methods) and "add_hook" not in src_calls:
            rep.error(where, "%s defines TL hooks but never calls self.add_hook(...)" % cls.name)
        if "on_send_message_hook" in methods and "add_on_send_message_hook" not in src_calls:
            rep.error(where, "%s defines on_send_message_hook but never calls self.add_on_send_message_hook()" % cls.name)
        for hname in ALL_HOOKS & set(methods):
            fn = methods[hname]
            returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
            if hname == "post_request_hook" and any(
                    isinstance(n, ast.Attribute) and n.attr == "CANCEL" for n in ast.walk(fn)):
                rep.warn("%s:%d" % (where, fn.lineno),
                         "post_request_hook ignores CANCEL (only MODIFY/MODIFY_FINAL with response=/error= apply); "
                         "cancel in pre_request_hook instead")
            if not returns:
                rep.warn("%s:%d" % (where, fn.lineno),
                         "%s never returns a HookResult; None counts as DEFAULT, but return HookResult() "
                         "so every path is explicit" % hname)
            else:
                if any(r.value is None for r in returns):
                    rep.warn("%s:%d" % (where, fn.lineno), "%s has a bare 'return'; return HookResult()" % hname)
                if not always_exits(fn.body):
                    rep.warn("%s:%d" % (where, fn.lineno),
                             "%s can reach its end without returning HookResult; end it with return HookResult()" % hname)
        if "on_plugin_unload" not in methods:
            src = ast.dump(cls)
            if any(k in src for k in ("addObserver", "registerReceiver", "Timer", "Thread", "FilesController")):
                rep.warn(where, "%s registers observers/threads but has no on_plugin_unload cleanup" % cls.name)


def check_single(path, rep):
    where = path.name
    src = path.read_text(encoding="utf-8-sig")
    tree = parse_py(src, where, rep)
    if tree is None:
        return
    meta = check_metadata_single(tree, where, rep)
    pid = meta.get("__id__")
    if pid and path.stem != pid:
        rep.info(where, "file name %r differs from __id__ %r (recommended: <id>.plugin)" % (path.stem, pid))
    check_plugin_class(tree, where, rep)
    CodeVisitor(where, rep, elyx=False, reach=hook_reach(tree)).visit(tree)


class Tree:
    def __init__(self, root=None, archive=None):
        self.root, self.archive = root, archive
        self.names = set()
        if archive is not None:
            for n in archive.namelist():
                self.names.add(n.rstrip("/"))
        else:
            for p in root.rglob("*"):
                self.names.add(p.relative_to(root).as_posix())

    def exists(self, rel):
        return rel.strip("/") in self.names

    def is_dir(self, rel):
        rel = rel.strip("/")
        return any(n.startswith(rel + "/") for n in self.names)

    def read(self, rel):
        if self.archive is not None:
            return self.archive.read(rel).decode("utf-8-sig")
        return (self.root / rel).read_text(encoding="utf-8-sig")

    def files_under(self, rel):
        rel = rel.strip("/")
        prefix = rel + "/" if rel else ""
        return sorted(n for n in self.names if n.startswith(prefix) and not self.is_dir(n))


def check_elyx(tree_fs, label, rep):
    refmap_name = next((n for n in ("refmap.yaml", "refmap.yml", "refmap.json") if tree_fs.exists(n)), None)
    if refmap_name is None:
        nested = [n for n in tree_fs.names if n.endswith(("/refmap.yml", "/refmap.yaml", "/refmap.json"))]
        if nested:
            rep.error(label, "refmap found at %s but not at the root (wrapper folder in archive?)" % nested[0])
        else:
            rep.error(label, "no refmap.yml/refmap.yaml/refmap.json at root")
        refmap = {}
    else:
        try:
            refmap = load_structured(refmap_name, tree_fs.read(refmap_name)) or {}
        except Exception as e:
            rep.error(refmap_name, "cannot parse: %s" % e)
            refmap = {}
    meta_path = refmap.get("metainfo") or next(
        (n for n in ("metainfo.yaml", "metainfo.yml", "metainfo.json") if tree_fs.exists(n)), None)
    main_path = refmap.get("main") or ("main.py" if tree_fs.exists("main.py") else None)
    meta = {}
    if not meta_path or not tree_fs.exists(meta_path):
        rep.error(label, "metainfo not found (%r)" % meta_path)
    else:
        try:
            meta = load_structured(meta_path, tree_fs.read(meta_path)) or {}
            meta = {str(k).strip("_"): v for k, v in meta.items()}
        except Exception as e:
            rep.error(meta_path, "cannot parse: %s" % e)
    pid = meta.get("id")
    if meta_path and tree_fs.exists(meta_path):
        if not pid:
            rep.error(meta_path, "missing id")
        elif not ID_RE_ELYX.match(str(pid)):
            rep.error(meta_path, "id %r must be 2-32 chars of [A-Za-z0-9_]" % pid)
        if not meta.get("name"):
            rep.error(meta_path, "missing name")
        for key in ("version", "description", "author", "app_version", "sdk_version"):
            if key not in meta:
                rep.warn(meta_path, "missing %s" % key)
        for key in ("version", "app_version", "sdk_version"):
            if key in meta and not isinstance(meta[key], str):
                rep.warn(meta_path, "%s should be a quoted string" % key)
        check_category(meta.get("category"), meta_path, rep)
    for key in ("assets", "strings", "wheels"):
        p = refmap.get(key)
        if p and not (tree_fs.exists(p) or tree_fs.is_dir(p)):
            rep.error(refmap_name or label, "%s path %r does not exist" % (key, p))
    if not main_path or not tree_fs.exists(main_path):
        rep.error(label, "main module not found (%r)" % main_path)
    strings_path = refmap.get("strings")
    if strings_path and tree_fs.is_dir(strings_path):
        files = [f for f in tree_fs.files_under(strings_path) if f.endswith((".yml", ".yaml", ".json", ".py"))]
        locales = {Path(f).stem.rsplit("_", 1)[-1] if "_" in Path(f).stem else "en" for f in files}
        if "en" not in locales:
            rep.warn(strings_path, "no English strings file (en is the fallback locale)")
        keys_by_locale = {}
        for f in files:
            if f.endswith(".py"):
                continue
            try:
                data = load_structured(f, tree_fs.read(f)) or {}
                keys_by_locale[f] = set(data)
            except Exception as e:
                rep.error(f, "cannot parse: %s" % e)
        if isinstance(meta.get("description"), str):
            for ph in re.findall(r"\{(\w+)\}", meta["description"]):
                for f, keys in keys_by_locale.items():
                    if ph not in keys:
                        rep.warn(f, "missing key %r used in metainfo description" % ph)
        en = next((k for f, k in keys_by_locale.items() if Path(f).stem.endswith("_en") or Path(f).stem == "strings"), None)
        if en is not None:
            for f, keys in keys_by_locale.items():
                missing = en - keys
                if missing and keys is not en:
                    rep.info(f, "keys missing vs en: %s" % ", ".join(sorted(missing)[:10]))
    py_files = [n for n in sorted(tree_fs.names) if n.endswith(".py") and not n.startswith((".", "builds/"))]
    tops = {n.split("/", 1)[0] for n in py_files if "/" in n} | {Path(n).stem for n in py_files if "/" not in n}
    for t in tops & RESERVED_ROOTS:
        rep.warn(label, "local module/package %r shadows a reserved or stdlib name" % t)
    for n in py_files:
        try:
            src = tree_fs.read(n)
        except Exception:
            continue
        t = parse_py(src, n, rep)
        if t is None:
            continue
        if n == main_path:
            check_plugin_class(t, n, rep)
            if any(isinstance(x, ast.Assign) and any(isinstance(tt, ast.Name) and tt.id == "__id__" for tt in x.targets)
                   for x in t.body):
                rep.info(n, "__id__ in Elyx main is ignored; metadata comes from metainfo")
        CodeVisitor(n, rep, elyx=True, reach=hook_reach(t)).visit(t)
    if tree_fs.archive is None:
        junk = [n for n in tree_fs.names if n.split("/", 1)[0] in {".git", "builds", "__pycache__", ".venv", "venv"}]
        if junk:
            rep.info(label, "build must exclude: %s" % ", ".join(sorted({j.split('/', 1)[0] for j in junk})))


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    target = Path(argv[1])
    rep = Report()
    if target.is_dir():
        check_elyx(Tree(root=target), target.name, rep)
    elif target.suffix.lower() in {".elyx", ".eaf", ".zip"}:
        with zipfile.ZipFile(target) as zf:
            check_elyx(Tree(archive=zf), target.name, rep)
    elif target.is_file():
        check_single(target, rep)
    else:
        print("not found: %s" % target)
        return 2
    rep.print()
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
