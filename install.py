#!/usr/bin/env python3
"""Install the exteragram-plugin skill into AI coding tools.

Usage:
    python install.py                         # global: Claude Code, Codex, ~/.agents
    python install.py --global claude codex   # chosen global targets
    python install.py --project PATH cursor copilot windsurf ...
    python install.py --project PATH all      # every project-level target
    python install.py --list

Global targets copy the skill folder into the tool's user skill directory.
Project targets copy the skill to PATH/.agents/skills/exteragram-plugin and
write the tool's rule file, which points the agent at that copy. Re-running
updates the files; blocks added to shared files (GEMINI.md, .rules, ...) are
replaced between markers, never duplicated. Installed copies keep themselves
current with scripts/self_update.py, which agents run at the start of a task;
edits you have not committed in this clone are kept in the copy until you
commit and push them. Python 3.8+, no dependencies.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

NAME = "exteragram-plugin"
HERE = Path(__file__).resolve().parent
SRC = HERE / "skills" / NAME
BEGIN = "<!-- BEGIN exteragram-plugin -->"
END = "<!-- END exteragram-plugin -->"
SKILL_REL = ".agents/skills/" + NAME


def codex_home():
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


GLOBAL = {
    "claude": ("Claude Code", lambda: Path.home() / ".claude" / "skills"),
    "codex": ("Codex CLI", lambda: codex_home() / "skills"),
    "agents": ("Shared ~/.agents/skills (agents that read it)", lambda: Path.home() / ".agents" / "skills"),
}

CORE = """When a task involves exteraGram plugins (`.plugin` files, Elyx `.elyx`/`.eaf`
archives, `BasePlugin`, `base_plugin`, `client_utils`, `hook_utils`,
`ui.settings`, Telegram TL hooks or Xposed hooks inside exteraGram):

0. Once per task run `python {skill}/scripts/self_update.py` (it syncs the
   skill with GitHub, prints one line and never fails).
1. Read `{skill}/SKILL.md` and follow it (read it again if step 0 printed
   `UPDATED`). Open only the files in `{skill}/references/` that it points to
   for the task.
2. Start new plugins from `{skill}/templates/`.
3. Check every plugin with `python {skill}/scripts/check_plugin.py <path>` and
   build Elyx archives with `python {skill}/scripts/build_elyx.py <dir> <out.elyx>`.

Rules that always apply:
- Metadata is plain literals (`__id__`, `__name__`, `__version__`, ...) or Elyx `metainfo.yml`.
- Register every hook in `on_plugin_load` and return a `HookResult` on every path.
- Inside hooks use the hook's `account` (`self.client(account)`).
- UI work only on the UI thread; blocking work only in `run_on_queue`.
- Clean up threads, observers and changed views in `on_plugin_unload`.
- Never use Telethon, Pyrogram, aiogram, Bot API or asyncio code; never invent SDK APIs.
"""


def core(skill_rel=SKILL_REL):
    return CORE.format(skill=skill_rel)


PROJECT = {
    "cursor": ("Cursor", ".cursor/rules/exteragram-plugin.mdc",
               '---\ndescription: exteraGram Python plugins (.plugin, .elyx, BasePlugin): writing, fixing, reviewing, packaging\nglobs: ["**/*.plugin", "**/refmap.yml", "**/metainfo.yml"]\nalwaysApply: false\n---\n\n'),
    "copilot": ("GitHub Copilot", ".github/instructions/exteragram-plugin.instructions.md",
                '---\napplyTo: "**/*.plugin,**/refmap.yml,**/metainfo.yml"\n---\n\n'),
    "windsurf": ("Windsurf", ".windsurf/rules/exteragram-plugin.md",
                 "---\ntrigger: model_decision\ndescription: exteraGram Python plugins (.plugin, .elyx, BasePlugin)\n---\n\n"),
    "cline": ("Cline", ".clinerules/exteragram-plugin.md", ""),
    "roo": ("Roo Code", ".roo/rules/exteragram-plugin.md", ""),
    "kilo": ("Kilo Code", ".kilocode/rules/exteragram-plugin.md", ""),
    "continue": ("Continue", ".continue/rules/exteragram-plugin.md",
                 "---\nname: exteraGram plugins\ndescription: exteraGram Python plugins (.plugin, .elyx, BasePlugin)\n---\n\n"),
    "amazonq": ("Amazon Q Developer", ".amazonq/rules/exteragram-plugin.md", ""),
    "claude-project": ("Claude Code (project)", None, None),
    "codex-project": ("Codex / any AGENTS.md agent (project)", "AGENTS.md", "block"),
    "gemini": ("Gemini CLI", "GEMINI.md", "block"),
    "junie": ("JetBrains Junie", ".junie/guidelines.md", "block"),
    "zed": ("Zed", ".rules", "block"),
}


_baseline = []


def clone_baseline():
    """The skill as committed at the clone's HEAD, in scripts/self_update.py's state format.

    Seeding the copy with it lets self_update tell files you changed in the clone
    without committing (kept) from files that are only old (updated from GitHub).
    None when this is not a git clone.
    """
    if _baseline:
        return _baseline[0]
    _baseline.append(None)
    git = shutil.which("git")
    if not git or not (HERE / ".git").exists():
        return None
    try:
        head = subprocess.run([git, "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=20)
        tar = subprocess.run([git, "-C", str(HERE), "archive", "--format=tar", "HEAD", "skills/" + NAME],
                             capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if head.returncode or tar.returncode:
        return None
    prefix = "skills/%s/" % NAME
    files = {}
    with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as tf:
        for member in tf.getmembers():
            if member.isfile() and member.name.startswith(prefix):
                data = tf.extractfile(member).read().replace(b"\r\n", b"\n")
                files[member.name[len(prefix):]] = hashlib.sha256(data).hexdigest()
    repo, _, branch = (os.environ.get("EXTERAGRAM_SKILL_REPO", "").strip() or
                       "expl01t-search/exteragram-plugin-skill").partition("@")
    _baseline[0] = {"repo": repo, "branch": branch or "main", "commit": head.stdout.strip(), "files": files}
    return _baseline[0]


def copy_skill(dest_dir):
    dest = Path(dest_dir) / NAME
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(SRC, dest, ignore=shutil.ignore_patterns(
        "__pycache__", "*.pyc", ".update-state.json", ".update-backup", ".update.lock", "*.update-tmp"))
    state = clone_baseline()
    if state:
        (dest / ".update-state.json").write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return dest


def write_block(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    block = "%s\n## exteraGram plugins\n\n%s%s\n" % (BEGIN, body, END)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if BEGIN in text and END in text:
        head, rest = text.split(BEGIN, 1)
        tail = rest.split(END, 1)[1].lstrip("\n")
        text = head + block + ("\n" + tail if tail else "")
    else:
        text = (text.rstrip("\n") + "\n\n" if text.strip() else "") + block
    path.write_text(text, encoding="utf-8")


def install_project(root, targets):
    root = Path(root).resolve()
    if not root.is_dir():
        sys.exit("project folder not found: %s" % root)
    skill = copy_skill(root / ".agents" / "skills")
    print("skill copied -> %s" % skill)
    for t in targets:
        label, rel, head = PROJECT[t]
        if t == "claude-project":
            dest = copy_skill(root / ".claude" / "skills")
            print("%-22s -> %s" % (label, dest))
            continue
        path = root / rel
        if head == "block":
            write_block(path, core())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(head + "# exteraGram plugins\n\n" + core(), encoding="utf-8")
        print("%-22s -> %s" % (label, path))


def install_global(targets):
    for t in targets:
        label, base = GLOBAL[t]
        dest = copy_skill(base())
        print("%-22s -> %s" % (label, dest))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--global", dest="glob", action="store_true", help="install into user-level skill folders")
    ap.add_argument("--project", metavar="PATH", help="install into a project folder")
    ap.add_argument("--list", action="store_true", help="show all targets")
    a = ap.parse_args()

    if not (SRC / "SKILL.md").exists():
        sys.exit("SKILL.md not found in %s" % SRC)
    if a.list:
        print("global  (--global):")
        for k, (label, _) in GLOBAL.items():
            print("  %-15s %s" % (k, label))
        print("project (--project PATH):")
        for k, (label, rel, _) in PROJECT.items():
            print("  %-15s %-38s %s" % (k, label, rel or ".claude/skills/"))
        return
    if a.project:
        targets = list(PROJECT) if (not a.targets or a.targets == ["all"]) else a.targets
        bad = [t for t in targets if t not in PROJECT]
        if bad:
            sys.exit("unknown project target(s): %s (see --list)" % ", ".join(bad))
        install_project(a.project, targets)
    else:
        targets = list(GLOBAL) if (not a.targets or a.targets == ["all"]) else a.targets
        bad = [t for t in targets if t not in GLOBAL]
        if bad:
            sys.exit("unknown global target(s): %s (see --list)" % ", ".join(bad))
        install_global(targets)


if __name__ == "__main__":
    main()
