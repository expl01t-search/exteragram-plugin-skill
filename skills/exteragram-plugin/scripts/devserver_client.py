#!/usr/bin/env python3
"""Minimal client for the exteraGram plugin development server.

First:  adb forward tcp:42690 localabstract:exteragram_devserver
        (enable the plugin engine + developer mode in the app)

Usage:
    python devserver_client.py ping
    python devserver_client.py plugins
    python devserver_client.py write <file.plugin> [--id ID]     # install/update single-file plugin
    python devserver_client.py reload|enable|disable|remove <plugin_id>
    python devserver_client.py elyx-ping
    python devserver_client.py elyx-plugins
    python devserver_client.py elyx-push <project_dir> [--id ID]  # send every file as "modified", then reload

Options: --host 127.0.0.1 --port 42690 --timeout 30

Protocol (per official docs): consecutive UTF-8 JSON objects over TCP,
{"@": command, "#": request_id, ...}; Elyx commands carry "data" =
base64(zlib(JSON)). elyx-push needs the plugin installed once from an archive.
Best-effort tool: verify against your app version.
"""
from __future__ import annotations

import ast
import base64
import json
import socket
import sys
import uuid
import zlib
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", "builds", ".elyx", ".elyxbuilder", ".idea", ".vscode", ".venv", "venv"}


class DevClient:
    def __init__(self, host="127.0.0.1", port=42690, timeout=30.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.buf = ""
        self.decoder = json.JSONDecoder()

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass

    def _read_obj(self):
        while True:
            stripped = self.buf.lstrip()
            if stripped:
                try:
                    obj, end = self.decoder.raw_decode(stripped)
                    self.buf = stripped[end:]
                    return obj
                except json.JSONDecodeError:
                    pass
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("server closed the connection")
            self.buf += chunk.decode("utf-8", errors="replace")

    def call(self, command, **fields):
        rid = uuid.uuid4().hex[:12]
        msg = {"@": command, "#": rid}
        msg.update(fields)
        self.sock.sendall(json.dumps(msg, ensure_ascii=False).encode("utf-8"))
        while True:
            obj = self._read_obj()
            if isinstance(obj, dict) and obj.get("#") == rid:
                return decode_data(obj)

    def call_elyx(self, command, payload=None):
        fields = {}
        if payload is not None:
            fields["data"] = base64.b64encode(zlib.compress(json.dumps(payload).encode("utf-8"))).decode("ascii")
        return self.call(command, **fields)


def decode_data(obj):
    data = obj.get("data") if isinstance(obj, dict) else None
    if isinstance(data, str):
        try:
            obj = dict(obj)
            obj["data"] = json.loads(zlib.decompress(base64.b64decode(data)).decode("utf-8"))
        except Exception:
            pass
    return obj


def plugin_id_from_source(path: Path):
    for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__id__" for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def plugin_id_from_project(root: Path):
    spec_path = Path(__file__).with_name("check_plugin.py")
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_plugin", spec_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for ref in ("refmap.yaml", "refmap.yml", "refmap.json"):
        if (root / ref).exists():
            refmap = mod.load_structured(ref, (root / ref).read_text(encoding="utf-8-sig")) or {}
            meta_rel = refmap.get("metainfo")
            break
    else:
        meta_rel = None
    meta_rel = meta_rel or next((n for n in ("metainfo.yaml", "metainfo.yml", "metainfo.json") if (root / n).exists()), None)
    if not meta_rel:
        return None
    meta = mod.load_structured(meta_rel, (root / meta_rel).read_text(encoding="utf-8-sig")) or {}
    return meta.get("id") or meta.get("__id__")


def project_changes(root: Path):
    changes = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts) or p.suffix in {".pyc", ".elyx", ".eaf"}:
            continue
        if p.is_file():
            changes.append({"#": "modified", "path": rel.as_posix(), "is_directory": False,
                            "content": base64.b64encode(p.read_bytes()).decode("ascii")})
    return changes


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        val = args[i + 1]
        del args[i:i + 2]
        return val
    return default


def main(argv):
    args = argv[1:]
    host = opt(args, "--host", "127.0.0.1")
    port = int(opt(args, "--port", "42690"))
    timeout = float(opt(args, "--timeout", "30"))
    forced_id = opt(args, "--id")
    if not args:
        print(__doc__)
        return 2
    cmd = args[0]
    try:
        client = DevClient(host, port, timeout)
    except OSError as e:
        print("cannot connect to %s:%d (%s). Did you run adb forward?" % (host, port, e))
        return 1
    try:
        if cmd == "ping":
            res = client.call("ping")
        elif cmd == "plugins":
            res = client.call("get_plugins")
        elif cmd == "write" and len(args) == 2:
            path = Path(args[1])
            pid = forced_id or plugin_id_from_source(path)
            if not pid:
                print("cannot find __id__; pass --id")
                return 1
            res = client.call("write_plugin", plugin_id=pid, content=path.read_text(encoding="utf-8-sig"))
        elif cmd in ("reload", "enable", "disable", "remove") and len(args) == 2:
            res = client.call("%s_plugin" % cmd, plugin_id=args[1])
        elif cmd == "elyx-ping":
            res = client.call_elyx("elyx_ping")
        elif cmd == "elyx-plugins":
            res = client.call_elyx("get_elyx_plugins")
        elif cmd == "elyx-push" and len(args) == 2:
            root = Path(args[1])
            pid = forced_id or plugin_id_from_project(root)
            if not pid:
                print("cannot find plugin id in metainfo; pass --id")
                return 1
            res = client.call_elyx("elyx_changes", {"plugin_id": pid, "changes": project_changes(root)})
        else:
            print(__doc__)
            return 2
    finally:
        client.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
