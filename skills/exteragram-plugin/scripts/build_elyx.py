#!/usr/bin/env python3
"""Build an Elyx archive from a project directory.

Usage:
    python build_elyx.py <project_dir> <out.elyx> [--force] [--no-check]

* refmap.yml ends up at the archive ROOT (contents of project_dir, no wrapper).
* Directory entries are written explicitly.
* Caches, VCS folders, builds and previous archives are skipped.
* Runs check_plugin.py first and refuses to build on errors (unless --no-check).
"""
from __future__ import annotations

import importlib.util
import sys
import zipfile
from pathlib import Path

SKIP_DIRS = {".git", ".hg", ".svn", "__pycache__", "builds", ".elyx", ".elyxbuilder", ".idea", ".vscode",
             ".venv", "venv", "env", "node_modules", ".pytest_cache", ".mypy_cache", "tests"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".elyx", ".eaf", ".zip", ".log", ".psd"}
SKIP_FILES = {".DS_Store", "Thumbs.db", ".gitignore", ".gitattributes"}


def load_checker():
    path = Path(__file__).with_name("check_plugin.py")
    spec = importlib.util.spec_from_file_location("check_plugin", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def collect(root: Path):
    dirs, files = [], []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.is_dir():
            dirs.append(rel)
        elif p.name not in SKIP_FILES and p.suffix.lower() not in SKIP_SUFFIXES:
            files.append(rel)
    return dirs, files


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    if len(args) != 2:
        print(__doc__)
        return 2
    root, out = Path(args[0]).resolve(), Path(args[1]).resolve()
    if not root.is_dir():
        print("project dir not found: %s" % root)
        return 2
    if not any((root / n).exists() for n in ("refmap.yml", "refmap.yaml", "refmap.json")):
        print("refmap.yml must be directly inside %s (it becomes the archive root)" % root)
        return 1
    if out.exists() and "--force" not in flags:
        print("refusing to overwrite %s (use --force)" % out)
        return 1
    try:
        out.relative_to(root)
        print("output must be outside the project dir")
        return 1
    except ValueError:
        pass
    if "--no-check" not in flags:
        checker = load_checker()
        rep = checker.Report()
        checker.check_elyx(checker.Tree(root=root), root.name, rep)
        rep.print()
        if rep.errors:
            print("build aborted: fix errors above")
            return 1
    dirs, files = collect(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for d in dirs:
            zf.writestr(zipfile.ZipInfo(d.as_posix() + "/"), b"")
        for f in files:
            zf.write(root / f, f.as_posix())
    with zipfile.ZipFile(out) as zf:
        bad = zf.testzip()
        names = zf.namelist()
    if bad:
        print("corrupt entry: %s" % bad)
        return 1
    print("built %s (%d files, %d dirs, %d bytes)" % (out, len(files), len(dirs), out.stat().st_size))
    print("root entries: %s" % ", ".join(sorted({n.split('/', 1)[0] for n in names})))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
