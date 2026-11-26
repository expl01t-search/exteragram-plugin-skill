#!/usr/bin/env python3
"""Generate extera-plugins.json for a Git plugin repository.

Usage:
    python build_index.py <repo_root> --name "My Plugins" [--author @you] [--homepage URL]
                          [--description TEXT] [--plugins-dir plugins]

Scans <repo_root>/<plugins-dir> for *.plugin, *.elyx, *.eaf, reads metadata
from the files, computes sha256/size and keeps updated_at for unchanged files.
PyYAML is used for YAML metadata inside archives when installed.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ("id", "name", "description", "author", "version", "icon", "app_version", "sdk_version",
          "requirements", "category")


def parse_structured(name, raw):
    text = raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw
    if name.endswith(".json"):
        return json.loads(text)
    try:
        import yaml
        return yaml.safe_load(text)
    except ImportError:
        spec_path = Path(__file__).with_name("check_plugin.py")
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_plugin", spec_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.simple_yaml(text)


def meta_from_plugin(path: Path):
    meta = {}
    for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name.startswith("__") and name.endswith("__") and name[2:-2] in FIELDS:
                meta[name[2:-2]] = ast.literal_eval(node.value)
            elif name == "__min_version__" and "app_version" not in meta:
                meta["app_version"] = ">=" + str(ast.literal_eval(node.value))
    return meta


def meta_from_archive(path: Path):
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        refmap = {}
        for ref in ("refmap.yaml", "refmap.yml", "refmap.json"):
            if ref in names:
                refmap = parse_structured(ref, zf.read(ref)) or {}
                break
        meta_path = refmap.get("metainfo") or next(
            (n for n in ("metainfo.yaml", "metainfo.yml", "metainfo.json") if n in names), None)
        if meta_path is None or meta_path not in names:
            raise SystemExit("%s: metadata file not found" % path)
        raw = parse_structured(meta_path, zf.read(meta_path)) or {}
        meta = {str(k).strip("_"): v for k, v in raw.items() if str(k).strip("_") in FIELDS}
        desc = meta.get("description")
        if isinstance(desc, str) and "{" in desc and refmap.get("strings"):
            base = refmap["strings"].strip("/")
            candidates = [base] if base in names else [
                n for n in sorted(names)
                if n.startswith(base + "/") and Path(n).stem in ("strings_en", "strings")
                and n.endswith((".yml", ".yaml", ".json"))
            ]
            if candidates:
                en = parse_structured(candidates[0], zf.read(candidates[0])) or {}
                for key, value in en.items():
                    desc = desc.replace("{%s}" % key, str(value))
                meta["description"] = desc
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_root")
    ap.add_argument("--name", required=True)
    ap.add_argument("--author")
    ap.add_argument("--homepage")
    ap.add_argument("--description")
    ap.add_argument("--plugins-dir", default="plugins")
    a = ap.parse_args()

    root = Path(a.repo_root).resolve()
    index_path = root / "extera-plugins.json"
    previous = {}
    if index_path.exists():
        previous = {p["id"]: p for p in json.loads(index_path.read_text(encoding="utf-8")).get("plugins", [])}

    plugins = []
    for path in sorted((root / a.plugins_dir).rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".plugin":
            meta = meta_from_plugin(path)
        elif suffix in (".elyx", ".eaf"):
            meta = meta_from_archive(path)
        else:
            continue
        missing = [k for k in ("id", "name", "version") if not meta.get(k)]
        if missing:
            raise SystemExit("%s: missing %s" % (path, ", ".join(missing)))
        if isinstance(meta.get("requirements"), list):
            meta["requirements"] = ", ".join(meta["requirements"])
        meta["version"] = str(meta["version"])
        data = path.read_bytes()
        entry = dict(meta)
        entry["file"] = path.relative_to(root).as_posix()
        entry["sha256"] = hashlib.sha256(data).hexdigest()
        entry["size"] = len(data)
        old = previous.get(meta["id"], {})
        if old.get("sha256") == entry["sha256"] and old.get("updated_at"):
            entry["updated_at"] = old["updated_at"]
        else:
            entry["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        plugins.append(entry)

    ids = [p["id"] for p in plugins]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise SystemExit("duplicate plugin ids: %s" % ", ".join(dupes))

    index = {"schema": 1, "name": a.name}
    for key in ("description", "author", "homepage"):
        if getattr(a, key):
            index[key] = getattr(a, key)
    index["plugins"] = plugins
    text = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    if len(text.encode("utf-8")) > 1024 * 1024:
        raise SystemExit("index exceeds 1 MiB")
    index_path.write_text(text, encoding="utf-8")
    print("%s: %d plugin(s)" % (index_path.name, len(plugins)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
