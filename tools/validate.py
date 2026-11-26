#!/usr/bin/env python3
"""Check that the skill package is consistent across all agent formats.

Usage: python tools/validate.py   (needs PyYAML)
"""
import json
import py_compile
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NAME = "exteragram-plugin"
SKILL = ROOT / "skills" / NAME
errors = []


def err(msg):
    errors.append(msg)
    print("ERROR", msg)


text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
if not m:
    err("SKILL.md has no YAML frontmatter")
    front = {}
else:
    front = yaml.safe_load(m.group(1)) or {}
if front.get("name") != NAME:
    err("frontmatter name %r must equal folder name %r" % (front.get("name"), NAME))
desc = front.get("description") or ""
if not desc or len(desc) > 1024:
    err("description must be 1..1024 chars (has %d)" % len(desc))
if "version" in front:
    err("use metadata.version, not a top-level version field")
version = str((front.get("metadata") or {}).get("version", ""))
if not version:
    err("frontmatter metadata.version is missing")

manifests = {
    ".claude-plugin/plugin.json": lambda d: d.get("version"),
    ".claude-plugin/marketplace.json": lambda d: d["plugins"][0].get("version"),
    ".cursor-plugin/plugin.json": lambda d: d.get("version"),
}
for rel, get in manifests.items():
    try:
        v = get(json.loads((ROOT / rel).read_text(encoding="utf-8")))
        if str(v) != version:
            err("%s version %s != SKILL.md metadata.version %s" % (rel, v, version))
    except Exception as e:
        err("%s: %s" % (rel, e))
pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
for s in pkg.get("pi", {}).get("skills", []):
    if not (ROOT / s / "SKILL.md").exists():
        err("package.json pi.skills entry %s has no SKILL.md" % s)
yaml.safe_load((SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"))

mentioned = set(re.findall(r"references/([\w-]+\.md)", text))
present = {p.name for p in (SKILL / "references").glob("*.md")}
for r in sorted(mentioned - present):
    err("SKILL.md links missing references/%s" % r)
for r in sorted(present - mentioned):
    err("references/%s is not linked from SKILL.md" % r)
for ref in (SKILL / "references").glob("*.md"):
    for r in set(re.findall(r"`([\w-]+\.md)`", ref.read_text(encoding="utf-8"))):
        if r not in present and r not in {"SKILL.md", "README.md", "AGENTS.md", "GEMINI.md"}:
            err("references/%s mentions unknown %s" % (ref.name, r))

tmp_pyc = Path(tempfile.gettempdir()) / "exteragram_validate.pyc"
for py in list((SKILL / "scripts").glob("*.py")) + [ROOT / "install.py"] + list((ROOT / "tools").glob("*.py")):
    try:
        py_compile.compile(str(py), doraise=True, cfile=str(tmp_pyc))
    except py_compile.PyCompileError as e:
        err("syntax: %s" % e)

checker = SKILL / "scripts" / "check_plugin.py"
for target in (SKILL / "templates" / "single_file" / "hello_world.plugin", SKILL / "templates" / "elyx"):
    r = subprocess.run([sys.executable, str(checker), str(target)], capture_output=True, text=True)
    if r.returncode != 0:
        err("template fails check_plugin: %s\n%s" % (target.relative_to(ROOT), r.stdout))

words = len(re.sub(r"```.*?```", "", text, flags=re.S).split())
print("SKILL.md: %d words, description %d chars, version %s, %d references" % (words, len(desc), version, len(present)))
if errors:
    sys.exit("%d problem(s)" % len(errors))
print("OK")
