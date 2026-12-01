#!/usr/bin/env python3
"""Regenerate skills/exteragram-plugin/references/classes/ from exteraGram sources.

Usage:
    python tools/gen_class_index.py --ref <commit-sha-or-tag> --label "exteraGram 13.2.2"
    python tools/gen_class_index.py --src <folder with downloaded .java files> ...

Downloads the listed classes from github.com/exteraSquad/exteraGram at --ref
(raw files, no clone) into a temp folder, runs scripts/java_index.py on each and
rewrites references/classes.md (the index of index files).
"""
import argparse
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "exteragram-plugin"
OUT = SKILL / "references" / "classes"
REPO = "exteraSquad/exteraGram"
BASE = "TMessagesProj/src/main/java/"

GROUPS = [
    ("Screens (fragments)", [
        ("org/telegram/ui/ActionBar/BaseFragment", "base class of every screen"),
        ("org/telegram/ui/LaunchActivity", "the Activity; deep links, fragment stack"),
        ("org/telegram/ui/ChatActivity", "a chat screen"),
        ("org/telegram/ui/DialogsActivity", "chat list"),
        ("org/telegram/ui/ProfileActivity", "user / chat profile"),
    ]),
    ("Cells and views", [
        ("org/telegram/ui/Cells/ChatMessageCell", "message bubble rendering"),
        ("org/telegram/ui/Cells/DialogCell", "chat list row"),
        ("org/telegram/ui/Components/ChatActivityEnterView", "message input panel"),
        ("org/telegram/ui/ActionBar/ActionBar", "top bar"),
        ("org/telegram/ui/ActionBar/ActionBarMenu", "top bar menu"),
        ("org/telegram/ui/ActionBar/ActionBarMenuItem", "top bar menu item"),
        ("org/telegram/ui/Components/RecyclerListView", "Telegram's RecyclerView"),
        ("org/telegram/ui/Components/BackupImageView", "image / sticker view"),
        ("org/telegram/ui/Components/UItem", "settings and list items"),
        ("org/telegram/ui/Components/LayoutHelper", "layout params helpers"),
    ]),
    ("Dialogs and notifications", [
        ("org/telegram/ui/ActionBar/AlertDialog", "alert dialogs"),
        ("org/telegram/ui/ActionBar/BottomSheet", "bottom sheets"),
        ("org/telegram/ui/Components/Bulletin", "bulletin view"),
        ("org/telegram/ui/Components/BulletinFactory", "bulletin presets"),
        ("org/telegram/ui/ActionBar/Theme", "colours, theme keys, paints"),
    ]),
    ("Data and controllers", [
        ("org/telegram/messenger/MessageObject", "wrapper around TLRPC.Message"),
        ("org/telegram/messenger/MessagesController", "app state, users, chats, requests"),
        ("org/telegram/messenger/MessagesStorage", "local database"),
        ("org/telegram/messenger/SendMessagesHelper", "sending messages and media"),
        ("org/telegram/messenger/MediaDataController", "stickers, drafts, entities"),
        ("org/telegram/messenger/ContactsController", "contacts"),
        ("org/telegram/messenger/UserConfig", "current account"),
        ("org/telegram/messenger/UserObject", "user helpers (names, flags)"),
        ("org/telegram/messenger/ChatObject", "chat helpers (rights, types)"),
        ("org/telegram/messenger/DialogObject", "dialog id helpers"),
        ("org/telegram/messenger/FileLoader", "downloads and file paths"),
        ("org/telegram/messenger/ImageLoader", "image loading and cache"),
        ("org/telegram/tgnet/ConnectionsManager", "network, sendRequest"),
    ]),
    ("Infrastructure", [
        ("org/telegram/messenger/NotificationCenter", "event ids and observers"),
        ("org/telegram/messenger/AndroidUtilities", "dp(), runOnUIThread, misc"),
        ("org/telegram/messenger/LocaleController", "strings, formatting"),
        ("org/telegram/messenger/ApplicationLoader", "application context"),
        ("org/telegram/messenger/SharedConfig", "global settings"),
        ("org/telegram/messenger/Utilities", "queues and Callback interfaces"),
        ("org/telegram/messenger/DispatchQueue", "background queue"),
    ]),
]

TL_FILES = ["org/telegram/tgnet/TLRPC"] + ["org/telegram/tgnet/tl/" + n for n in (
    "TL_account", "TL_aicompose", "TL_bots", "TL_chatlists", "TL_communities", "TL_ephemeral", "TL_forum",
    "TL_fragment", "TL_iv", "TL_keyboard", "TL_payments", "TL_phone", "TL_stars", "TL_stats", "TL_stories",
    "TL_toncenter", "TL_update", "TL_wallet")]


def fetch(ref, rel, dest):
    url = "https://raw.githubusercontent.com/%s/%s/%s%s.java" % (REPO, ref, BASE, rel)
    target = dest / (rel.replace("/", "__") + ".java")
    if not target.exists():
        with urllib.request.urlopen(url, timeout=60) as r:
            target.write_bytes(r.read())
    return target


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True, help="commit sha or tag in exteraSquad/exteraGram")
    ap.add_argument("--label", required=True, help='e.g. "exteraGram 13.2.2"')
    ap.add_argument("--src", help="folder that already holds the downloaded files")
    a = ap.parse_args()

    src = Path(a.src) if a.src else Path(tempfile.mkdtemp(prefix="xg_src_"))
    src.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.md"):
        old.unlink()
    short = a.ref[:7]
    label = "%s (`%s`, [exteraSquad/exteraGram](https://github.com/%s/tree/%s))" % (a.label, short, REPO, a.ref)
    url_base = "https://github.com/%s/blob/%s/" % (REPO, a.ref)
    indexer = SKILL / "scripts" / "java_index.py"

    def run(files, extra):
        cmd = [sys.executable, str(indexer)] + [str(f) for f in files] + [
            "-o", str(OUT), "--source-label", label, "--source-url-base", url_base] + extra
        subprocess.run(cmd, check=True)

    lines = []
    for title, items in GROUPS:
        lines.append("\n## %s\n\n| Class | What it is |\n|---|---|\n" % title)
        for rel, what in items:
            name = rel.rsplit("/", 1)[1]
            run([fetch(a.ref, rel, src)], [])
            size = (OUT / (name + ".md")).stat().st_size // 1024
            lines.append("| [`%s`](classes/%s.md) | %s · `%s` · %d KB |\n" % (
                name, name, what, rel.replace("/", "."), max(size, 1)))
    run([fetch(a.ref, rel, src) for rel in TL_FILES], ["--tl", "--name", "TLRPC"])
    size = (OUT / "TLRPC.md").stat().st_size // 1024
    lines.append("\n## Telegram API objects\n\n| File | What it is |\n|---|---|\n"
                 "| [`TLRPC`](classes/TLRPC.md) | every TL constructor and method with its fields: "
                 "`org.telegram.tgnet.TLRPC` and `org.telegram.tgnet.tl.TL_*` (requests, updates, "
                 "users, messages) · %d KB |\n" % size)

    head = (
        "# Telegram class indexes\n\n"
        "Fields, methods, constructors and nested types of the classes plugins hook "
        "most, generated from %s with `scripts/java_index.py`.\n\n"
        "How to use them:\n\n"
        "* Search, don't read: open the class file and look for the member you need "
        "(`setTitle`, `didSetNewTheme`, `TL_messages_setTyping`). The files are large.\n"
        "* Nested classes appear as `Outer$Inner`; use that form in `get_method` / "
        "`find_class` (`org.telegram.tgnet.TLRPC$User`).\n"
        "* Parameter types are simple names. `get_method` needs fully qualified ones: "
        "`CharSequence` -> `java.lang.CharSequence`, `MessageObject` -> "
        "`org.telegram.messenger.MessageObject`, primitives stay `int`, `boolean`.\n"
        "* Names come from source. The release APK is R8-optimised, so a member can be "
        "missing or inlined: check that `get_method` / `get_field` is not `None` and "
        "fall back (`pitfalls.md`).\n"
        "* For another app version, or a class not listed here, run "
        "`python scripts/java_index.py <File.java> -o <dir>` on the source file or on a "
        "jadx export of the APK.\n" % label)
    (SKILL / "references" / "classes.md").write_text(head + "".join(lines), encoding="utf-8", newline="\n")
    total = sum(p.stat().st_size for p in OUT.glob("*.md")) // 1024
    print("classes.md + %d files, %d KB" % (len(list(OUT.glob("*.md"))), total))


if __name__ == "__main__":
    main()
