#!/usr/bin/env python3
"""Keep this skill in step with its GitHub repository.

Run it at the start of a task:

    python <skill>/scripts/self_update.py

It prints one line and always exits 0, so a failed check never blocks work:

    skill up to date (v1.4.0, 1a2b3c4)
    skill UPDATED v1.3.0 -> v1.4.0 (1a2b3c4): 3 changed, 1 added, 0 removed. Re-read SKILL.md.
    skill update skipped: <reason>

How it updates:

* The skill folder is a clone of the repository: `git fetch`, then
  `git merge --ff-only` when the checkout is clean, on its tracked branch and
  has no unpushed commits. Otherwise it only reports how far behind it is.
* Any other copy (install.py, the zip release, a plugin cache, a project's
  .agents/skills): ask GitHub for the branch head and, when it moved since the
  last sync, download that commit's zip and replace the files that differ.
  What was synced is recorded in .update-state.json. Replaced and removed
  files are copied to .update-backup/ first (latest run only). Files edited
  here since the last sync are kept (--force overwrites them). Files the
  repository never had are never touched.

Network checks are spaced by EXTERAGRAM_SKILL_UPDATE_INTERVAL minutes
(default 5); --force checks now.

Options:
  --check   report only, change nothing
  --force   check now and overwrite local edits
  --quiet   print nothing when the skill is up to date

Environment:
  EXTERAGRAM_SKILL_AUTO_UPDATE=0              turn updates off
  EXTERAGRAM_SKILL_REPO=owner/repo[@branch]   follow a fork or another branch
  EXTERAGRAM_SKILL_UPDATE_INTERVAL=<minutes>  time between network checks

Python 3.8+, standard library only.
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "expl01t-search/exteragram-plugin-skill"
BRANCH = "main"
SUBDIR = "skills/exteragram-plugin"
STATE = ROOT / ".update-state.json"
BACKUP = ROOT / ".update-backup"
LOCK = ROOT / ".update.lock"
OWN = {STATE.name, BACKUP.name, LOCK.name}
SKIP_PARTS = {"__pycache__", ".git"}
UA = "exteragram-plugin-skill-updater"
MAX_ZIP = 64 << 20
SHA_RE = re.compile(r"[0-9a-f]{40}")


class Skip(Exception):
    """Ends the run with 'skill update skipped: <message>'."""


def say(text):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"))
    sys.stdout.flush()


def short(exc):
    text = str(exc) or exc.__class__.__name__
    return text.splitlines()[0][:160]


def settings():
    spec = os.environ.get("EXTERAGRAM_SKILL_REPO", "").strip() or REPO
    repo, _, branch = spec.partition("@")
    branch = branch or BRANCH
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"[\w./-]+", branch) or ".." in branch:
        raise Skip("EXTERAGRAM_SKILL_REPO must look like owner/repo or owner/repo@branch, got %r" % spec)
    try:
        minutes = float(os.environ.get("EXTERAGRAM_SKILL_UPDATE_INTERVAL", "5"))
    except ValueError:
        minutes = 5.0
    return repo, branch, max(minutes, 0.0) * 60


def skill_version(root=ROOT):
    try:
        text = (root / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return "?"
    head = text.split("\n---", 1)[0]
    m = re.search(r'^\s+version:\s*["\']?([^"\'\s]+)', head, re.M)
    return m.group(1) if m else "?"


def load_state():
    try:
        data = json.loads(STATE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state):
    write_atomic(STATE, (json.dumps(state, indent=1, sort_keys=True) + "\n").encode("utf-8"))


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".update-tmp")
    tmp.write_bytes(data)
    if path.exists():
        try:
            shutil.copymode(str(path), str(tmp))
        except OSError:
            pass
    os.replace(str(tmp), str(path))


def norm(data):
    return data.replace(b"\r\n", b"\n")


def digest(data):
    return hashlib.sha256(norm(data)).hexdigest()


# --- locking -----------------------------------------------------------------

def take_lock():
    for _ in range(2):
        try:
            fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                if time.time() - LOCK.stat().st_mtime > 300:   # left by a killed run
                    LOCK.unlink()
                    continue
            except OSError:
                pass
            raise Skip("another update of this folder is running")
        except OSError as exc:
            raise Skip("the skill folder is not writable (%s)" % short(exc))
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return
    raise Skip("another update of this folder is running")


def drop_lock():
    try:
        LOCK.unlink()
    except OSError:
        pass


# --- network -----------------------------------------------------------------

def http_get(url, accept=None, timeout=6, limit=MAX_ZIP):
    headers = {"User-Agent": UA}
    if accept:
        headers["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as resp:
        data = resp.read(limit + 1)
    if len(data) > limit:
        raise Skip("download from %s is larger than %d MB" % (url, limit >> 20))
    return data


def git_env():
    """Never let git ask for a password: no terminal prompt, no askpass, no credential window."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    env.pop("GIT_ASKPASS", None)
    env.pop("SSH_ASKPASS", None)
    return env


def remote_head(repo, branch):
    errors = []
    url = "https://api.github.com/repos/%s/commits/%s" % (repo, urllib.parse.quote(branch, safe="/"))
    try:
        sha = http_get(url, "application/vnd.github.sha", limit=1 << 16).decode("ascii", "replace").strip()
        if SHA_RE.fullmatch(sha):
            return sha
        errors.append("GitHub API gave no commit id")
    except Skip:
        raise
    except Exception as exc:
        errors.append("GitHub API: %s" % short(exc))
    git = shutil.which("git")
    if git:
        try:
            out = subprocess.run([git, "-c", "credential.helper=", "-c", "core.askPass=", "ls-remote",
                                  "https://github.com/%s.git" % repo, "refs/heads/" + branch],
                                 capture_output=True, text=True, timeout=10, env=git_env()).stdout.split()
            if out and SHA_RE.fullmatch(out[0]):
                return out[0]
            errors.append("git ls-remote: branch %s not found" % branch)
        except Exception as exc:
            errors.append("git ls-remote: %s" % short(exc))
    raise Skip("; ".join(errors))


# --- git checkout of the repository ----------------------------------------------

def git_checkout(repo):
    """Return (git, top) when ROOT is <clone of the skill repo>/skills/exteragram-plugin."""
    git = shutil.which("git")
    if not git:
        return None
    try:
        top = subprocess.run([git, "-C", str(ROOT), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=10, env=git_env())
    except Exception:
        return None
    if top.returncode or not top.stdout.strip():
        return None
    top = Path(top.stdout.strip())
    try:
        same = os.path.normcase(str((top / SUBDIR).resolve())) == os.path.normcase(str(ROOT))
    except OSError:
        same = False
    if not same:
        return None   # a copy kept inside some other repository: sync it from the zip
    remotes = subprocess.run([git, "-C", str(top), "remote", "-v"], capture_output=True, text=True,
                             timeout=10, env=git_env()).stdout
    name = "/" + repo.split("/")[1].lower()       # any fork of the repository counts
    urls = [re.sub(r"\.git$", "", u.lower().rstrip("/")) for u in re.findall(r"\S+\s+(\S+)\s+\(fetch\)", remotes)]
    if not any(u.endswith(name) for u in urls):
        return None   # some other project that happens to use the same layout
    return git, top


def git_update(git, top, check):
    def run(*args, timeout=30):
        r = subprocess.run([git, "-C", str(top), *args], capture_output=True, text=True,
                           timeout=timeout, env=git_env())
        if r.returncode:
            raise Skip("git %s: %s" % (args[0], short(r.stderr.strip() or r.stdout.strip() or "failed")))
        return r.stdout.strip()

    upstream = run("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    run("fetch", "--quiet", timeout=60)
    behind = int(run("rev-list", "--count", "HEAD..@{u}"))
    ahead = int(run("rev-list", "--count", "@{u}..HEAD"))
    head = run("rev-parse", "--short=7", "HEAD")
    if not behind:
        return "skill up to date (v%s, git %s)" % (skill_version(), head), False
    dirty = run("status", "--porcelain", "--untracked-files=no")
    if check or dirty or ahead:
        why = "report only" if check else ("uncommitted changes" if dirty else "%d unpushed commit(s)" % ahead)
        return ("skill update available: %d new commit(s) on %s, not merged (%s); run git pull in %s"
                % (behind, upstream, why, top)), False
    before = skill_version()
    run("merge", "--ff-only", "--quiet", "@{u}", timeout=60)
    return ("skill UPDATED v%s -> v%s (git %s, %d commit(s)). Re-read SKILL.md."
            % (before, skill_version(), run("rev-parse", "--short=7", "HEAD"), behind)), True


# --- any other copy: sync from the commit zip ------------------------------------

def safe_rel(rel):
    parts = rel.split("/")
    return (rel and not rel.startswith("/") and ":" not in parts[0] and ".." not in parts
            and parts[0] not in OWN and not SKIP_PARTS.intersection(parts) and not rel.endswith(".pyc"))


def upstream_files(repo, sha):
    data = http_get("https://codeload.github.com/%s/zip/%s" % (repo, sha), timeout=60)
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise Skip("GitHub sent a broken zip for %s" % sha[:7])
    files = {}
    prefix = SUBDIR.strip("/") + "/"
    for info in zf.infolist():
        if info.is_dir():
            continue
        inner = info.filename.split("/", 1)[1] if "/" in info.filename else ""
        if not inner.startswith(prefix):
            continue
        rel = inner[len(prefix):]
        if safe_rel(rel):
            files[rel] = zf.read(info)
    if "SKILL.md" not in files:
        raise Skip("%s@%s has no %s/SKILL.md" % (repo, sha[:7], SUBDIR))
    return files


def zip_update(repo, branch, state, check, force):
    head = remote_head(repo, branch)
    same_source = state.get("repo") == repo and state.get("branch") == branch
    if same_source and state.get("commit") == head and not force:
        return "skill up to date (v%s, %s)" % (skill_version(), head[:7]), False, head
    upstream = upstream_files(repo, head)
    synced = state.get("files") if same_source and isinstance(state.get("files"), dict) else {}

    changed, added, removed, kept = [], [], [], []
    for rel, blob in sorted(upstream.items()):
        path = ROOT / rel
        if not path.is_file():
            added.append(rel)
            continue
        current = path.read_bytes()
        if norm(current) == norm(blob):
            continue
        if rel in synced and digest(current) != synced[rel] and not force:
            kept.append(rel)          # edited here since the last sync
        else:
            changed.append(rel)
    folded = {rel.lower() for rel in upstream}
    for rel in sorted(set(synced) - set(upstream)):
        path = ROOT / rel
        if not safe_rel(rel) or not path.is_file() or rel.lower() in folded:
            continue      # a case-only rename is the same file on Windows and macOS
        if digest(path.read_bytes()) != synced[rel] and not force:
            kept.append(rel)
        else:
            removed.append(rel)

    note = ", kept %d file(s) edited here (--force overwrites)" % len(kept) if kept else ""
    if check:
        if changed or added or removed:
            return ("skill update available: %s has %d changed, %d new, %d removed file(s)%s"
                    % (head[:7], len(changed), len(added), len(removed), note)), False, None
        return "skill up to date (v%s, %s)%s" % (skill_version(), head[:7], note), False, None

    before = skill_version()
    if changed or removed:
        shutil.rmtree(str(BACKUP), ignore_errors=True)
        for rel in changed + removed:
            dest = BACKUP / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(ROOT / rel), str(dest))
        (BACKUP / "FROM.txt").write_text("Files replaced or removed by the update to %s@%s (%s).\n"
                                         % (repo, head, time.strftime("%Y-%m-%d %H:%M:%S")), encoding="utf-8")
    for rel in changed + added:
        write_atomic(ROOT / rel, upstream[rel])
    for rel in removed:
        path = ROOT / rel
        path.unlink()
        parent = path.parent
        while parent != ROOT and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent

    files = {rel: digest(blob) for rel, blob in upstream.items()}
    for rel in kept:
        if rel in upstream:
            files[rel] = synced[rel]      # still differs from upstream: keep reporting it
    state.update(repo=repo, branch=branch, commit=head, files=files)
    if not (changed or added or removed):
        return "skill up to date (v%s, %s)%s" % (skill_version(), head[:7], note), False, head
    return ("skill UPDATED v%s -> v%s (%s): %d changed, %d added, %d removed%s. Re-read SKILL.md."
            % (before, skill_version(), head[:7], len(changed), len(added), len(removed), note)), True, head


# --- entry point -----------------------------------------------------------------

def run(args):
    if os.environ.get("EXTERAGRAM_SKILL_AUTO_UPDATE", "").strip().lower() in ("0", "false", "no", "off"):
        raise Skip("turned off by EXTERAGRAM_SKILL_AUTO_UPDATE")
    repo, branch, interval = settings()
    state = load_state()
    now = time.time()
    last = state.get("checked_at", 0)
    if not (args.force or args.check) and isinstance(last, (int, float)) and 0 <= now - last < interval:
        if state.get("last_error"):
            raise Skip("%s (next try in %d min)" % (state["last_error"], max(1, (interval - (now - last)) // 60)))
        if state.get("last_note"):
            return "%s (checked %d min ago)" % (state["last_note"], (now - last) // 60), False
        return "skill up to date (v%s, checked %d min ago)" % (skill_version(), (now - last) // 60), False

    checkout = git_checkout(repo)
    if not args.check:
        take_lock()
    try:
        try:
            if checkout:
                line, updated = git_update(checkout[0], checkout[1], args.check)
            else:
                line, updated, _ = zip_update(repo, branch, state, args.check, args.force)
            error = None
        except Skip as exc:
            line, updated, error = None, False, str(exc)
        except Exception as exc:  # network, disk, anything: report and let the task go on
            line, updated, error = None, False, short(exc)
        if not args.check:
            state["checked_at"] = now
            state.pop("last_error", None)
            state.pop("last_note", None)
            if error:
                state["last_error"] = error
            elif line.startswith("skill update available"):
                state["last_note"] = line
            try:
                save_state(state)
            except OSError:
                pass
    finally:
        if not args.check:
            drop_lock()
    if error:
        raise Skip(error)
    return line, updated


def main():
    ap = argparse.ArgumentParser(description="Update this skill from its GitHub repository.")
    ap.add_argument("--check", action="store_true", help="report only, change nothing")
    ap.add_argument("--force", action="store_true", help="check now and overwrite files edited here")
    ap.add_argument("--quiet", action="store_true", help="print nothing when up to date")
    args = ap.parse_args()
    try:
        line, updated = run(args)
    except Skip as exc:
        say("skill update skipped: %s" % exc)
        return 0
    if updated or not args.quiet or not line.startswith("skill up to date"):
        say(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
