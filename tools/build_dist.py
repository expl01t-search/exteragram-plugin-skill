#!/usr/bin/env python3
"""Build manual-install artifacts into dist/:

  exteragram-plugin.zip   skill folder (SKILL.md + references incl. class indexes + templates + scripts),
                          for Claude.ai / Claude Desktop skill upload and manual copy
  exteragram-plugin.md    SKILL.md + every reference in one Markdown file, for chat
                          apps without skills (ChatGPT, Gemini, Claude Projects, ...)
                          and for tools that read one file (Aider --read, Zed .rules)

Usage: python tools/build_dist.py
"""
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "exteragram-plugin"
SKILL = ROOT / "skills" / NAME
DIST = ROOT / "dist"
SKIP = {"__pycache__", ".update-backup", ".update-state.json", ".update.lock"}

REF_ORDER = [
    "workflows.md", "anti-patterns.md", "sources.md", "plugin-class.md", "metadata-and-packaging.md",
    "settings-ui.md", "client-utils.md", "ui-and-logging.md", "java-hooks.md", "class-proxy.md",
    "files-intents-deps.md", "elyx.md", "dev-workflow.md", "pitfalls.md", "dex-plugins.md",
    "sdk-api.md", "classes.md",
]


def build_zip():
    out = DIST / (NAME + ".zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(SKILL.rglob("*")):
            rel = p.relative_to(SKILL)
            if any(part in SKIP for part in rel.parts) or p.suffix in (".pyc", ".update-tmp"):
                continue
            arc = (Path(NAME) / rel).as_posix()
            if p.is_dir():
                zf.writestr(arc + "/", b"")
            else:
                zf.write(p, arc)
    return out


def build_md():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    version = re.search(r'^\s+version:\s*"([^"]+)"', skill, re.M).group(1)
    body = re.sub(r"\A---\n.*?\n---\n", "", skill, flags=re.S)
    refs = sorted(p.name for p in (SKILL / "references").glob("*.md"))
    order = [r for r in REF_ORDER if r in refs] + [r for r in refs if r not in REF_ORDER]
    parts = [
        "# exteraGram plugin skill (single-file edition)\n",
        "Instructions for an AI assistant that writes, fixes, reviews and packages exteraGram "
        "(Android Telegram client) Python plugins. Source: "
        "https://github.com/expl01t-search/exteragram-plugin-skill. "
        "Paths like `references/x.md` refer to sections of this file; `scripts/`, `templates/` "
        "and the per-class indexes in `references/classes/` (1.4 MB) are in the repository "
        "and the zip release.\n",
        "\nThis copy is version %s. It does not update itself: if you can fetch URLs, the "
        "current text is at https://raw.githubusercontent.com/expl01t-search/exteragram-plugin-skill/"
        "main/skills/exteragram-plugin/SKILL.md (references in `references/` next to it); use it when "
        "its `metadata.version` is newer. Skip Step 0 below: it needs the skill folder.\n" % version,
        "\n## Contents\n",
        "- SKILL\n" + "".join("- references/%s\n" % r for r in order),
        "\n---\n\n<!-- SKILL.md -->\n",
        body.strip() + "\n",
    ]
    for r in order:
        text = (SKILL / "references" / r).read_text(encoding="utf-8").strip()
        parts.append("\n---\n\n<!-- references/%s -->\n\n%s\n" % (r, text))
    out = DIST / (NAME + ".md")
    out.write_text("".join(parts), encoding="utf-8", newline="\n")
    return out


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for out in (build_zip(), build_md()):
        print("built %s (%d bytes)" % (out.relative_to(ROOT), out.stat().st_size))


if __name__ == "__main__":
    main()
