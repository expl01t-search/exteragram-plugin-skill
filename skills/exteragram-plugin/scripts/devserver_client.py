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
    python devserver_client.py elyx-push <project_dir> [--id ID] [--delete]
        # compare with the device, send new/changed files, reload; --delete also
        # removes device files that are not in the project

Options: --host 127.0.0.1 --port 42690 --timeout 30

Protocol (SDK dev_server.py + elyxcore/_dev_server.py): consecutive UTF-8 JSON
objects over a local socket, {"@": command, "#": request_id, ...}; the reply
repeats "#". Elyx commands carry "data" = base64(zlib(JSON)) both ways.
write/reload/enable/disable/remove reply at once with {} and do the work later
on the UI thread: the result shows up only in logcat and in the app.
elyx-push needs the plugin installed once from an archive.
"""
from __future__ import annotations

import ast
import base64
import hashlib
import json
import socket
import sys
import uuid
import zlib
from pathlib import Path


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


def load_sibling(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def plugin_id_from_project(root: Path):
    mod = load_sibling("check_plugin")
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


def project_files(root: Path):
    """Same file set build_elyx.py packs into the archive: {posix relpath: Path}."""
    _, files = load_sibling("build_elyx").collect(root)
    return {rel.as_posix(): root / rel for rel in files}


def elyx_push(client, root: Path, pid, delete=False):
    files = project_files(root)
    hashes = {rel: hashlib.md5(p.read_bytes()).hexdigest() for rel, p in files.items()}
    diff = client.call_elyx("elyx_compare_folder", {"plugin_id": pid, "data": hashes}).get("data") or {}
    if "error" in diff:
        return {"error": diff["error"]}
    # The SDK runs File(path).mkdirs() before writing a "modified" file, so a path
    # that does not exist yet turns into a directory and the write fails. "created"
    # makes only the parent dirs and overwrites, so new files always go as "created".
    # "moved" has the same problem: send a move as "deleted" + "created".
    changes = []
    for kind in ("created", "modified"):
        for rel in diff.get(kind, []):
            if rel in files:
                changes.append({"#": kind, "path": rel, "is_directory": False,
                                "content": base64.b64encode(files[rel].read_bytes()).decode("ascii")})
    stale = sorted(set(diff.get("deleted", [])))
    if delete:
        changes += [{"#": "deleted", "path": rel, "is_directory": False} for rel in stale]
    elif stale:
        print("kept on device (not in project, use --delete): %s" % ", ".join(stale))
    print("sending %d change(s): %s" % (len(changes), ", ".join("%s %s" % (c["#"], c["path"]) for c in changes) or "none, reload only"))
    return client.call_elyx("elyx_changes", {"plugin_id": pid, "changes": changes})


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
    delete = "--delete" in args
    if delete:
        args.remove("--delete")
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
            res = elyx_push(client, root, pid, delete)
        else:
            print(__doc__)
            return 2
    finally:
        client.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
