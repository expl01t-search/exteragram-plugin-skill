#!/usr/bin/env python3
"""Build a Markdown index of fields, methods, constructors and nested types of
Java classes, for finding hook targets without guessing names.

Usage:
    python java_index.py <File.java> [more.java ...] -o <out_dir> [--tl]
                         [--source-label "exteraGram 13.2.2 (b4d852f)"]
                         [--source-url-base https://github.com/.../blob/<sha>/]

  --tl   compact mode for TLRPC-style files: one line per nested class with its
         fields, no methods (readParams/serializeToStream boilerplate). Legacy
         layer copies (`*_layerNNN`, `*_old`) are left out.

Works on sources from github.com/exteraSquad/exteraGram or a jadx export of the
APK. It is a lightweight parser: it reads declarations, not bodies, and skips
anything it cannot classify. Output names are what the source declares; the
release APK may lack some of them (R8), so check with hook_utils at runtime.
"""
import argparse
import re
import sys
from pathlib import Path

TYPE_RE = re.compile(r"\b(class|interface|enum|record|@interface)\s+(\w+)")
ANNOT_RE = re.compile(r"@(?!interface\b)[\w.]+(?:\s*\((?:[^()]|\([^()]*\))*\))?")
MODS = ("public", "protected", "private", "static", "final", "abstract", "synchronized",
        "native", "transient", "volatile", "default", "strictfp")


def strip_code(src):
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        nx = src[i + 1] if i + 1 < n else ""
        if c == "/" and nx == "/":
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif c == "/" and nx == "*":
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
        elif c == '"' and src.startswith('"""', i):
            j = src.find('"""', i + 3)
            i = n if j < 0 else j + 3
            out.append('""')
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out.append(c + c)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def norm(decl):
    decl = ANNOT_RE.sub(" ", decl)
    return re.sub(r"\s+", " ", decl).strip()


def top_level_index(s, ch):
    depth = 0
    for k, c in enumerate(s):
        if c in "(<":
            depth += 1
        elif c in ")>":
            depth -= 1
        elif c == ch and depth <= 0:
            return k
    return -1


def split_top(s, sep=","):
    parts, depth, cur = [], 0, []
    for c in s:
        if c in "(<[{":
            depth += 1
        elif c in ")>]}":
            depth -= 1
        if c == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    parts.append("".join(cur))
    return [x.strip() for x in parts if x.strip()]


def visibility(words):
    for v in ("public", "protected", "private"):
        if v in words:
            return v
    return "package"


class TypeInfo:
    def __init__(self, kind, name, header, outer):
        self.kind, self.name, self.header = kind, name, header
        self.outer = outer
        self.fields, self.methods, self.ctors, self.types = [], [], [], []

    @property
    def path(self):
        return (self.outer.path + "$" if self.outer else "") + self.name


def parse_field(decl, info):
    eq = top_level_index(decl, "=")
    left = decl if eq < 0 else decl[:eq]
    parts = split_top(left)
    if not parts:
        return
    first = parts[0].split()
    if len(first) < 2:
        return
    words = first[:-1]
    mods = [w for w in words if w in MODS]
    typ = " ".join(w for w in words if w not in MODS)
    if not typ or not re.match(r"^[\w.$<>\[\]?, ]+$", typ):
        return
    names = [first[-1]] + [p.split()[-1] for p in parts[1:]]
    for nm in names:
        nm = nm.replace("[]", "")
        if re.match(r"^\w+$", nm):
            info.fields.append((visibility(mods), "static" in mods, "final" in mods, typ, nm,
                                decl[eq + 1:].strip() if eq >= 0 and len(names) == 1 else ""))


def parse_method(decl, info):
    p = decl.find("(")
    head, rest = decl[:p].strip(), decl[p:]
    depth, end = 0, -1
    for k, c in enumerate(rest):
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                end = k
                break
    params = rest[1:end] if end > 0 else rest[1:]
    params = ", ".join(re.sub(r"\bfinal\s+", "", x) for x in split_top(params))
    words = head.split()
    if not words:
        return
    name = words[-1]
    if not re.match(r"^\w+$", name) or name in ("if", "for", "while", "switch", "catch", "synchronized", "return", "new"):
        return
    mods = [w for w in words[:-1] if w in MODS]
    ret = " ".join(w for w in words[:-1] if w not in MODS)
    vis = visibility(mods)
    if name == info.name and not ret:
        info.ctors.append((vis, params))
    elif ret:
        info.methods.append((vis, "static" in mods, ret, name, params))


def parse(src):
    s = strip_code(src)
    roots, stack = [], []
    depth, last = 0, 0
    skip_until_depth = None
    initializer = False
    for i, c in enumerate(s):
        if c not in "{};":
            continue
        decl = s[last:i]
        if skip_until_depth is not None:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == skip_until_depth:
                    skip_until_depth = None
                    last = i + 1
            continue
        body = stack[-1][1] if stack else 0
        at_member = (stack and depth == body) or (not stack)
        if c == "{":
            if initializer:
                skip_until_depth = depth
                depth += 1
                continue
            d = norm(decl)
            m = TYPE_RE.search(d)
            paren = d.find("(")
            eq = top_level_index(d, "=")
            if at_member and m and (paren < 0 or m.start() < paren) and (eq < 0 or m.start() < eq):
                kind = m.group(1).lstrip("@")
                header = d[m.end():].strip()
                parent = stack[-1][0] if stack else None
                info = TypeInfo(kind, m.group(2), header, parent)
                (parent.types if parent else roots).append(info)
                depth += 1
                stack.append((info, depth))
                last = i + 1
                continue
            if stack and at_member:
                info = stack[-1][0]
                if eq >= 0 and (paren < 0 or eq < paren):
                    parse_field(d, info)
                    initializer = True
                    skip_until_depth = depth
                    depth += 1
                    continue
                if paren >= 0:
                    parse_method(d, info)
            skip_until_depth = depth
            depth += 1
            continue
        if c == "}":
            depth -= 1
            if stack and depth < stack[-1][1]:
                stack.pop()
            last = i + 1
            continue
        if c == ";":
            if stack and at_member:
                d = norm(decl)
                info = stack[-1][0]
                if initializer:
                    initializer = False
                elif d:
                    if info.kind == "enum" and not info.fields and not info.methods and "(" not in d.split("=")[0] and " " not in d.split(",")[0].strip():
                        for const in split_top(d):
                            nm = re.match(r"^(\w+)", const)
                            if nm:
                                info.fields.append(("public", True, True, info.name, nm.group(1), ""))
                    else:
                        paren = d.find("(")
                        eq = top_level_index(d, "=")
                        if paren >= 0 and (eq < 0 or paren < eq):
                            parse_method(d, info)
                        elif not d.startswith(("package ", "import ")):
                            parse_field(d, info)
            last = i + 1
    return roots


def fmt_field(f, show_init=False):
    vis, st, fin, typ, nm, init = f
    mods = " ".join(x for x in (vis if vis != "package" else "", "static" if st else "", "final" if fin else "") if x)
    s = "%s %s %s" % (mods, typ, nm) if mods else "%s %s" % (typ, nm)
    if show_init and init and len(init) <= 40:
        s += " = " + init
    return "`%s`" % s


def fmt_method(m):
    vis, st, ret, nm, params = m
    mods = " ".join(x for x in (vis if vis != "package" else "", "static" if st else "") if x)
    return "`%s%s %s(%s)`" % (mods + " " if mods else "", ret, nm, params)


def count(info):
    return (len(info.fields) + len(info.methods) + len(info.ctors)
            + sum(count(t) for t in info.types))


def render_full(info, pkg, level, out):
    h = "#" * min(level, 6)
    full = (pkg + "." if pkg else "") + info.path.replace("$", ".")
    out.append("%s %s `%s`\n" % (h, info.kind, info.path))
    meta = "`%s`" % full
    if info.header:
        meta += " · %s" % info.header
    out.append(meta + "\n")
    out.append("Reflection name: `%s`\n" % ((pkg + "." if pkg else "") + info.path))
    if info.ctors:
        out.append("\n**Constructors (%d)**\n" % len(info.ctors))
        out += ["- `%s%s(%s)`\n" % (v + " " if v != "package" else "", info.name, p) for v, p in info.ctors]
    if info.fields:
        out.append("\n**Fields (%d)**\n" % len(info.fields))
        show_init = info.name == "NotificationCenter"
        out += ["- %s\n" % fmt_field(f, show_init) for f in sorted(info.fields, key=lambda f: (not f[1], f[4].lower()))]
    if info.methods:
        out.append("\n**Methods (%d)**\n" % len(info.methods))
        out += ["- %s\n" % fmt_method(m) for m in sorted(info.methods, key=lambda m: (m[3].lower(), m[4]))]
    if info.types:
        out.append("\n**Nested types:** %s\n" % ", ".join("`%s`" % t.name for t in info.types))
    out.append("\n")
    for t in info.types:
        if count(t):
            render_full(t, pkg, level + 1, out)


LEGACY_RE = re.compile(r"_(layer\d+|old\d*)$")


def render_tl(info, out):
    for t in info.types:
        if LEGACY_RE.search(t.name):
            continue
        fields = [f for f in t.fields if not f[1]]
        consts = [f for f in t.fields if f[1] and f[4] == "constructor"]
        sig = ", ".join("%s: %s" % (f[4], f[3]) for f in fields)
        cid = (" " + consts[0][5]) if consts and consts[0][5] else ""
        out.append("- `%s`%s%s%s\n" % (t.name, " " + t.header if t.header else "", cid,
                                         (": " + sig) if sig else ""))
        if t.types:
            render_tl(t, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--tl", action="store_true")
    ap.add_argument("--name", help="output file stem (default: first class name)")
    ap.add_argument("--source-label", default="")
    ap.add_argument("--source-url-base", default="")
    ap.add_argument("--path-prefix", default="TMessagesProj/src/main/java/",
                    help="strip this to get the package path for source links")
    a = ap.parse_args()

    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    blocks, stem = [], a.name
    for f in a.files:
        p = Path(f)
        src = p.read_text(encoding="utf-8", errors="replace")
        pkg_m = re.search(r"^\s*package\s+([\w.]+)\s*;", src, re.M)
        pkg = pkg_m.group(1) if pkg_m else ""
        roots = parse(src)
        if not roots:
            print("no types in %s" % f, file=sys.stderr)
            continue
        stem = stem or roots[0].name
        rel = (pkg.replace(".", "/") + "/" + p.name.split("__")[-1]) if pkg else p.name
        link = a.source_url_base + a.path_prefix + rel if a.source_url_base else ""
        for r in roots:
            if a.tl:
                blocks.append("## `%s.%s`%s\n\n" % (pkg, r.name, " ([source](%s))" % link if link else ""))
                render_tl(r, blocks)
                blocks.append("\n")
            else:
                if link:
                    blocks.append("Source: [%s](%s)\n\n" % (rel, link))
                render_full(r, pkg, 2, blocks)
    head = ["# %s\n\n" % stem]
    if a.source_label:
        head.append("Generated by `scripts/java_index.py` from %s. " % a.source_label)
    head.append("Names come from source; the release APK can lack some (R8). Before hooking, "
                "check with `get_method` / `get_field` and fall back if they return `None`. "
                "Types are simple names; `get_method` needs fully qualified ones "
                "(`java.lang.CharSequence`, `org.telegram.tgnet.TLRPC$User`, `int`).\n\n")
    target = out_dir / ("%s.md" % stem)
    target.write_text("".join(head + blocks), encoding="utf-8", newline="\n")
    print("%s: %d bytes" % (target, target.stat().st_size))


if __name__ == "__main__":
    main()
