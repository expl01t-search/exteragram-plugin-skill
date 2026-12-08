"""Generate the SVG art of README.md (terminal style).

    python -I tools/gen_readme_art.py

Stdlib only. Writes every file into assets/ at the repository root, each in a dark
(pastel on near-black) and a light (paper-white terminal) version:

  hero-*.svg            animated agent session: prompt, plugin written, check
                        fails, fix, check passes, .elyx built, catalog updated
  sec-<name>-*.svg      prompt strips that sit under the section headings
  pill-<name>-*.svg     command pills for the feature list
  graph-*.svg           the pipeline drawn as a `git log --graph`
  fetch-*.svg           versions and numbers as a neofetch-style card
  footer-*.svg          closing strip

Animations are CSS @keyframes inside each SVG: no scripts, no external
resources, no web fonts. Under prefers-reduced-motion every image shows its
final frame. Monospace text is forced onto a 0.6em grid with textLength, so
cursors, curtains and pills line up whatever monospace font the viewer has.
"""

import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"

# ------------------------------------------------------------------ facts ---
# Keep these in sync with README.md.
SDK = "1.4.6.5"        # the SDK inside exteraGram 13.2.2
CLIENT = "13.2.2"      # exteraGram build the skill and class indexes target
PYTHON = "3.11"        # Python on the device
REFS = 17              # reference files
CLASS_FILES = 41       # class index files (40 key classes + all TL objects)
KEY_CLASSES = 40       # key Telegram classes with field/method indexes
RULES = 11             # hard rules in SKILL.md
TARGETS = 16           # install.py targets
LOADER = "12.5.1"      # oldest exteraGram whose plugin loader runs plugins
SCRIPTS_PY = "3.10+"   # Python for the scripts (no dependencies)
INSTALLER_PY = "3.8+"  # Python for install.py
DOCS_PAGES = 36        # official docs pages the references are built from

# ------------------------------------------------------------------ style ---
MONO = "ui-monospace,'SF Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Roboto,'Helvetica Neue',Arial,sans-serif"
EM = 0.6  # monospace advance in em, enforced with textLength

THEMES = {
    "dark": dict(
        bg="#0E0F15", chrome="#15161E", status="#12131A", band="#191B26", panel="#101118",
        border="#2B2D3D", rule="#2B2D3D", text="#E4E5EF", muted="#8C8FA8", dim="#555870",
        shadow="#262839", on="#15161E",
        pink="#F5A3C7", peach="#FFC09C", yellow="#F2DC98", mint="#A3E9C4", sky="#9FCFFF",
        lav="#C7B5FF", red="#FF8E9E", green="#8FE3B0",
        grad=("#FFA9D0", "#C9B6FF", "#9FD2FF", "#A6F0D0"),
        shine=0.55, addo=0.09, selo=0.10, cursor="#E4E5EF",
        dots=("#FF8FA3", "#F2CF86", "#8FDDB0"),
    ),
    "light": dict(
        bg="#FCFBF8", chrome="#F1EFE9", status="#F1EFE9", band="#F1EEE7", panel="#FCFBF8",
        border="#DCD8CD", rule="#E0DCD1", text="#23242E", muted="#767887", dim="#ADAA9F",
        shadow="#E6E1EE", on="#FFFFFF",
        pink="#D6336C", peach="#D2480F", yellow="#9A6300", mint="#23824A", sky="#1C6AC4",
        lav="#6B47D6", red="#D63045", green="#23824A",
        grad=("#EC4E8F", "#8B5CF6", "#3B8FEA", "#14B88A"),
        shine=0.65, addo=0.08, selo=0.08, cursor="#23242E",
        dots=("#F0657A", "#E5B23F", "#55C485"),
    ),
}

BASE_CSS = (f".m{{font-family:{MONO}}}.s{{font-family:{SANS}}}.b{{font-weight:700}}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


# ---------------------------------------------------------------- helpers ---
def fmt(v):
    if isinstance(v, float):
        s = f"{v:.2f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(v)


def mono(x, y, s, fill, size=22, bold=False, anchor=None, cls="", fit=True, opacity=None):
    """One run of monospace text, stretched to exactly len(s) cells."""
    if not s.strip():
        return ""
    a = [f'x="{fmt(x)}" y="{fmt(y)}"',
         f'class="m{" b" if bold else ""}{" " + cls if cls else ""}" font-size="{size}" fill="{fill}"']
    if fit:
        a.append(f'textLength="{fmt(len(s) * size * EM)}" lengthAdjust="spacingAndGlyphs"')
    if anchor:
        a.append(f'text-anchor="{anchor}"')
    if opacity is not None:
        a.append(f'opacity="{opacity}"')
    if "  " in s or s[0] == " " or s[-1] == " ":
        a.append('xml:space="preserve"')
    return f'<text {" ".join(a)}>{escape(s)}</text>'


def runs(x, y, parts, size=22):
    """Lay out [(text, fill[, bold])] on the monospace grid. Returns (svg, cols)."""
    out, col = [], 0
    for p in parts:
        s, fill = p[0], p[1]
        bold = len(p) > 2 and p[2]
        core = s.strip(" ")
        if core:
            lead = len(s) - len(s.lstrip(" "))
            out.append(mono(x + (col + lead) * size * EM, y, core, fill, size, bold))
        col += len(s)
    return "".join(out), col


def chevron(x, ymid, color, h=12.0, w=2.6):
    return (f'<path d="M{fmt(x)} {fmt(ymid - h / 2)}l{fmt(h * .5)} {fmt(h / 2)}l{fmt(-h * .5)} {fmt(h / 2)}" '
            f'fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')


def tick(x, ymid, color, s=14.0, w=2.6):
    return (f'<path d="M{fmt(x)} {fmt(ymid)}l{fmt(s * .34)} {fmt(s * .34)}l{fmt(s * .66)} {fmt(-s * .72)}" '
            f'fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')


def cross(x, ymid, color, s=11.0, w=2.6):
    h = s / 2
    return (f'<path d="M{fmt(x)} {fmt(ymid - h)}l{fmt(s)} {fmt(s)}M{fmt(x + s)} {fmt(ymid - h)}l{fmt(-s)} {fmt(s)}" '
            f'fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')


class Anim:
    """Collects @keyframes; one class per animation, named like its keyframes."""

    def __init__(self, dur):
        self.dur = dur
        self.css = []
        self.cache = {}

    def p(self, t):
        v = max(0.0, min(100.0, t / self.dur * 100))
        return f"{v:.3f}".rstrip("0").rstrip(".") + "%"

    def frames(self, keys, static="", timing="linear"):
        """keys: [(t, {prop: value}, timing_or_None)]; equal times are merged."""
        merged = {}
        for k in keys:
            t, props = k[0], k[1]
            tf = k[2] if len(k) > 2 else None
            slot = merged.setdefault(round(t, 4), [{}, None])
            slot[0].update(props)
            if tf:
                slot[1] = tf
        body = []
        for t in sorted(merged):
            props, tf = merged[t]
            decl = ";".join(f"{a}:{b}" for a, b in props.items())
            if tf:
                decl += f";animation-timing-function:{tf}"
            body.append(f"{self.p(t)}{{{decl}}}")
        frames = "".join(body)
        key = (frames, static, timing)
        if key in self.cache:
            return self.cache[key]
        name = f"k{len(self.cache)}"
        self.cache[key] = name
        self.css.append(f"@keyframes {name}{{{frames}}}"
                        f".{name}{{animation:{name} {fmt(float(self.dur))}s {timing} infinite;{static}}}")
        return name

    def appear(self, t, fade=0.12):
        return self.frames([(0, {"opacity": 0}), (t, {"opacity": 0}), (t + fade, {"opacity": 1}),
                            (self.dur, {"opacity": 1})])

    def window(self, t0, t1, static_on=False):
        return self.windows([(t0, t1)], static_on)

    def windows(self, spans, static_on=False):
        """Visible (opacity 1) only inside the given [t0, t1) spans of the cycle."""
        keys = [(0, {"opacity": 1 if spans[0][0] <= 0 else 0})]
        for t0, t1 in spans:
            if t0 > 0:
                keys += [(t0, {"opacity": 0}), (t0 + .01, {"opacity": 1})]
            if t1 < self.dur:
                keys += [(t1, {"opacity": 1}), (t1 + .01, {"opacity": 0})]
        keys.append((self.dur, {"opacity": 1 if spans[-1][1] >= self.dur else 0}))
        return self.frames(keys, static="" if static_on else "opacity:0")


def doc(w, h, label, defs, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(w)}" height="{fmt(h)}" '
            f'viewBox="0 0 {fmt(w)} {fmt(h)}" role="img" aria-label={quoteattr(label)}>\n'
            f'<title>{escape(label)}</title>\n'
            f'<style>{BASE_CSS}{css}</style>\n'
            f'<defs>{"".join(defs)}</defs>\n'
            + "\n".join(body) + "\n</svg>\n")


# ---------------------------------------------------- block wordmark font ---
# Five rows, two-cell stems: the "ANSI Shadow" figlet look, drawn as rects.
GLYPHS = {
    "P": ["######.", "##...##", "######.", "##.....", "##....."],
    "L": ["##.....", "##.....", "##.....", "##.....", "#######"],
    "U": ["##...##", "##...##", "##...##", "##...##", ".#####."],
    "G": [".######", "##.....", "##..###", "##...##", ".######"],
    "I": ["##", "##", "##", "##", "##"],
    "N": ["###..##", "####.##", "##.####", "##..###", "##...##"],
    "S": [".######", "##.....", ".#####.", ".....##", "######."],
    "K": ["##..##", "##.##.", "####..", "##.##.", "##..##"],
    " ": ["..", "..", "..", "..", ".."],
}


def wordmark(text, x0, y0, cw, ch, gap):
    """Return (path d, total columns). Horizontal runs merge into one rect each."""
    d, col = [], 0
    for i, chr_ in enumerate(text):
        g = GLYPHS[chr_]
        for r, row in enumerate(g):
            c = 0
            while c < len(row):
                if row[c] == "#":
                    s = c
                    while c < len(row) and row[c] == "#":
                        c += 1
                    x = x0 + (col + s) * cw
                    y = y0 + r * (ch + gap)
                    d.append(f"M{fmt(float(x))} {fmt(float(y))}h{fmt(float((c - s) * cw))}v{ch}h{fmt(float(-(c - s) * cw))}z")
                else:
                    c += 1
        col += len(g[0]) + (1 if i < len(text) - 1 else 0)
    return "".join(d), col


# --------------------------------------------------------- code highlight ---
KEYWORDS = {"class", "def", "if", "return", "for", "in", "import", "from", "else"}


def highlight(code):
    """Tiny Python tokenizer: [(col, text, role)] with adjacent same-role runs merged."""
    toks = []
    for m in re.finditer(r'"[^"]*"|[A-Za-z_][A-Za-z0-9_]*|\s+|.', code):
        s, col = m.group(), m.start()
        if s.isspace():
            continue
        if s.startswith('"'):
            role = "str"
        elif s in KEYWORDS:
            role = "kw"
        elif s == "self":
            role = "slf"
        elif re.fullmatch(r"[A-Z][A-Z0-9_]+", s):
            role = "const"
        elif s[0].isupper():
            role = "cls"
        elif re.fullmatch(r"\w+", s) and code[:col].rstrip().endswith("def"):
            role = "fn"
        elif re.fullmatch(r"\w+", s) and code[m.end():].startswith("("):
            role = "call"
        elif re.fullmatch(r"\w+", s):
            role = "id"
        else:
            role = "punct"
        if toks and toks[-1][2] == role == "punct" and toks[-1][0] + len(toks[-1][1]) == col:
            toks[-1] = (toks[-1][0], toks[-1][1] + s, role)
        else:
            toks.append((col, s, role))
    return toks


ROLE = dict(str="mint", kw="lav", slf="peach", const="pink", cls="yellow", fn="sky", call="sky",
            id="text", punct="muted")


# ------------------------------------------------------------------- hero ---
def hero(th):
    c = THEMES[th]
    T = 24.0
    A = Anim(T)
    W, FS = 1280, 22
    CW = FS * EM
    X0 = 56
    TB = 52            # title bar
    SY = 306           # session viewport top
    VH = 448           # session viewport height
    SBH = 50           # status bar
    H = SY + VH + SBH
    defs, o = [], []

    defs.append(f'<clipPath id="win"><rect width="{W}" height="{H}" rx="18"/></clipPath>')
    o.append('<g clip-path="url(#win)">')
    o.append(f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>')

    # ---- title bar
    o.append(f'<rect width="{W}" height="{TB}" fill="{c["chrome"]}"/>')
    o.append(f'<path d="M0 {TB - .5}H{W}" stroke="{c["border"]}"/>')
    for i, col in enumerate(c["dots"]):
        o.append(f'<circle cx="{28 + i * 22}" cy="{TB / 2}" r="6.5" fill="{col}"/>')
    tfs = 18
    tcw = tfs * EM
    tx = 104
    label1, label2 = "agent", "~/ghost-mode"
    tw = 22 + 14 + (len(label1) + 1 + len(label2)) * tcw + 22
    o.append(f'<path d="M{tx} {TB}V18a9 9 0 0 1 9-9H{fmt(tx + tw - 9)}a9 9 0 0 1 9 9V{TB}z" fill="{c["bg"]}"/>')
    o.append(f'<path d="M{tx} {TB}V18a9 9 0 0 1 9-9H{fmt(tx + tw - 9)}a9 9 0 0 1 9 9V{TB}" fill="none" stroke="{c["border"]}"/>')
    o.append(f'<rect x="{tx}" y="{TB - 1}" width="{fmt(tw)}" height="3" fill="{c["bg"]}"/>')
    o.append(f'<circle cx="{tx + 24}" cy="{TB / 2 + 4}" r="4" fill="{c["green"]}"/>')
    s, _ = runs(tx + 36, TB / 2 + 10, [(label1, c["text"], True), (" " + label2, c["muted"])], tfs)
    o.append(s)
    x2 = tx + tw + 26
    o.append(mono(x2, TB / 2 + 10, "adb logcat", c["dim"], tfs))
    px = x2 + 10 * tcw + 28
    o.append(f'<path d="M{fmt(px)} {TB / 2 + 4}h12M{fmt(px + 6)} {TB / 2 - 2}v12" stroke="{c["dim"]}" stroke-width="2" stroke-linecap="round"/>')
    o.append(mono(W - 28, TB / 2 + 10, "exteragram-plugin", c["dim"], tfs, anchor="end"))

    # ---- header: comment, block wordmark, verbs, facts
    s, _ = runs(X0, 98, [("# ", c["dim"]), ("exteragram-plugin", c["muted"], True),
                         (" · agent skill for exteraGram plugins", c["muted"])])
    o.append(s)
    WX, WY, WCW, WCH, WG = X0, 118, 12, 15, 2
    wpath, wcols = wordmark("PLUGIN SKILL", WX, WY, WCW, WCH, WG)
    ww = wcols * WCW
    wh = 5 * WCH + 4 * WG
    defs.append(f'<path id="wm" d="{wpath}"/>')
    g = c["grad"]
    defs.append(f'<linearGradient id="wg" gradientUnits="userSpaceOnUse" x1="{WX}" y1="0" x2="{WX + ww}" y2="0">'
                + "".join(f'<stop offset="{fmt(i / (len(g) - 1))}" stop-color="{col}"/>' for i, col in enumerate(g))
                + "</linearGradient>")
    defs.append(f'<mask id="wmk" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
                f'<use href="#wm" fill="#fff"/></mask>')
    defs.append(f'<linearGradient id="shn" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                f'<stop offset=".5" stop-color="#fff" stop-opacity="{c["shine"]}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    o.append(f'<use href="#wm" fill="{c["shadow"]}" transform="translate(5 5)"/>')
    o.append('<use href="#wm" fill="url(#wg)"/>')
    k = A.frames([(0, {"transform": "translateX(0)"}),
                  (.4, {"transform": "translateX(0)"}, "cubic-bezier(.45,0,.25,1)"),
                  (2.6, {"transform": f"translateX({fmt(float(ww + 320))}px)"}),
                  (T, {"transform": f"translateX({fmt(float(ww + 320))}px)"})])
    o.append(f'<g mask="url(#wmk)"><polygon class="{k}" fill="url(#shn)" '
             f'points="{WX - 150},{WY - 8} {WX - 40},{WY - 8} {WX - 90},{WY + wh + 8} {WX - 200},{WY + wh + 8}"/></g>')
    # small tag to the right of the wordmark
    tag = "for AI agents"
    tgx = WX + ww + 34
    o.append(f'<rect x="{tgx}" y="{WY + wh - 34}" width="{fmt(len(tag) * 18 * EM + 28)}" height="34" rx="8" '
             f'fill="none" stroke="{c["border"]}" stroke-width="1.5"/>')
    o.append(mono(tgx + 14, WY + wh - 11, tag, c["muted"], 18))

    vy = 244
    o.append(chevron(X0 + 2, vy - 7, c["pink"]))
    verbs = [("write", "pink"), ("fix", "peach"), ("speed up", "yellow"), ("port", "mint"),
             ("pack .elyx", "sky"), ("publish", "lav")]
    parts = []
    for i, (v, kk) in enumerate(verbs):
        if i:
            parts.append((" · ", c["dim"]))
        parts.append((v, c[kk], True))
    s, _ = runs(X0 + 2 * CW, vy, parts)
    o.append(s)

    facts = [("sdk", SDK), ("exteraGram", CLIENT), ("python", PYTHON), (str(REFS), "references"),
             (str(CLASS_FILES), "class indexes")]
    fx, fy = X0, 262
    for a, b in facts:
        n = len(a) + 1 + len(b)
        wch = n * CW + 26
        o.append(f'<rect x="{fmt(fx)}" y="{fy}" width="{fmt(wch)}" height="34" rx="8" fill="{c["band"]}"/>')
        first_is_num = a.isdigit()
        s, _ = runs(fx + 13, fy + 24, [(a, c["text"] if first_is_num else c["muted"], first_is_num),
                                       (" " + b, c["muted"] if first_is_num else c["text"], not first_is_num)])
        o.append(s)
        fx += wch + 10

    o.append(f'<path d="M0 {SY - 1}H{W}" stroke="{c["rule"]}" stroke-dasharray="2 7" stroke-linecap="round"/>')

    # ---- session script
    items = []

    def item(h, t, draw, typing=None, blink=False):
        items.append(dict(h=h, t=t, draw=draw, typing=typing, blink=blink))

    BX = X0 - 20  # prompt band x

    def prompt_draw(text):
        def f(y):
            r = [f'<rect x="{BX}" y="{y + 3}" width="{W - 2 * BX}" height="40" rx="9" fill="{c["band"]}"/>',
                 f'<rect x="{BX}" y="{y + 3}" width="3" height="40" fill="{c["pink"]}"/>',
                 chevron(X0, y + 23, c["pink"])]
            if text:
                r.append(mono(X0 + 2 * CW, y + 31, text, c["text"]))
            return "".join(r)
        return f

    def tool_draw(verb, arg, note, color):
        def f(y):
            parts = [(f"{verb:<6}", c["text"], True), ("  " + arg, c["sky"])]
            if note:
                parts.append(("  " + note, c["muted"]))
            s, _ = runs(X0 + 2 * CW, y + 24, parts)
            return f'<circle cx="{X0 + 6}" cy="{y + 17}" r="5" fill="{c[color]}"/>' + s
        return f

    def code_draw(no, code, plus=False):
        def f(y):
            r = []
            if plus:
                r.append(f'<rect x="{BX}" y="{y + 1}" width="{W - 2 * BX}" height="32" rx="4" fill="{c["green"]}" fill-opacity="{c["addo"]}"/>')
                r.append(mono(X0 + 3 * CW, y + 24, "+", c["green"], bold=True))
            num = str(no)
            r.append(mono(X0 + (3 - len(num)) * CW, y + 24, num, c["green"] if plus else c["dim"]))
            for col, s, role in highlight(code):
                r.append(mono(X0 + (5 + col) * CW, y + 24, s, c[ROLE[role]], bold=(role == "kw")))
            return "".join(r)
        return f

    def cmd_draw(cmd):
        def f(y):
            r = [mono(X0, y + 24, "$", c["muted"])]
            col = 0
            for m in re.finditer(r'"[^"]*"|\S+|\s+', cmd):
                s = m.group()
                if not s.isspace():
                    if col == 0:
                        fill, bold = c["sky"], True
                    elif s.startswith('"'):
                        fill, bold = c["yellow"], False
                    elif s.startswith("-"):
                        fill, bold = c["lav"], False
                    else:
                        fill, bold = c["text"], False
                    r.append(mono(X0 + (2 + m.start()) * CW, y + 24, s, fill, bold=bold))
                col += 1
            return "".join(r)
        return f

    def out_draw(parts, icon=None, indent=0):
        def f(y):
            r = []
            if icon == "ok":
                r.append(tick(X0 + 1, y + 17, c["green"]))
            elif icon == "err":
                r.append(cross(X0 + 2, y + 17, c["red"]))
            s, _ = runs(X0 + (2 if icon else indent) * CW, y + 24, parts)
            return "".join(r) + s
        return f

    P1 = "write me a ghost mode plugin that hides typing"
    P2 = "pack it as .elyx and publish it to my repo"
    CODE = [
        'TYPING = ("TL_messages_setTyping", "TL_messages_setEncryptedTyping")',
        "",
        "class GhostMode(BasePlugin):",
        "    def pre_request_hook(self, request_name, account, request):",
        "        if request_name in TYPING:",
        "            return HookResult(strategy=HookStrategy.CANCEL)",
        "        return HookResult()",
    ]
    FIX = ["    def on_plugin_load(self):", "        for name in TYPING:", "            self.add_hook(name)"]
    CHECK = "check_plugin.py ghost_mode.plugin"
    ELYX = "build_elyx.py ghost_mode builds/ghost_mode.elyx"
    INDEX = 'build_index.py . --name "My Plugins"'

    item(46, 0, prompt_draw(P1), typing=(X0 + 2 * CW, len(P1), .6, 2.4, 2.9, c["band"], c["pink"], 3, 40))
    item(34, 2.9, tool_draw("skill", "exteragram-plugin", f"SKILL.md · {RULES} hard rules · {REFS} references", "lav"))
    item(34, 3.5, tool_draw("write", "ghost_mode.plugin", f"+{len(CODE)}", "mint"))
    for i, line in enumerate(CODE):
        item(34, 3.8 + i * .12, code_draw(i + 1, line))
    item(34, 5.0, cmd_draw(CHECK), typing=(X0 + 2 * CW, len(CHECK), 5.1, 5.7, 6.0, c["bg"], c["cursor"], 1, 32))
    item(34, 6.0, out_draw([("ERROR", c["red"], True), (" ghost_mode.plugin: GhostMode defines TL hooks", c["text"])]))
    item(34, 6.0, out_draw([("but never calls ", c["text"]), ("self.add_hook(...)", c["peach"])], indent=6))
    item(34, 6.25, out_draw([("1 error(s), 0 warning(s)", c["red"])], icon="err"))
    item(34, 7.3, tool_draw("edit", "ghost_mode.plugin", f"+{len(FIX)}  register the hooks", "peach"))
    for i, line in enumerate(FIX):
        item(34, 7.6 + i * .15, code_draw(4 + i, line, plus=True))
    item(34, 8.5, cmd_draw(CHECK), typing=(X0 + 2 * CW, len(CHECK), 8.6, 9.2, 9.5, c["bg"], c["cursor"], 1, 32))
    item(34, 9.5, out_draw([("0 error(s), 0 warning(s)", c["green"], True)], icon="ok"))
    item(46, 10.4, prompt_draw(P2), typing=(X0 + 2 * CW, len(P2), 10.9, 12.5, 13.0, c["band"], c["pink"], 3, 40))
    item(34, 13.0, tool_draw("write", "ghost_mode/", "refmap · metainfo · src/ · strings/", "mint"))
    item(34, 13.5, cmd_draw(ELYX), typing=(X0 + 2 * CW, len(ELYX), 13.6, 14.3, 14.7, c["bg"], c["cursor"], 1, 32))
    item(34, 14.7, out_draw([("builds/ghost_mode.elyx", c["text"], True), ("  refmap.yml at root", c["muted"])], icon="ok"))
    item(34, 15.3, cmd_draw(INDEX), typing=(X0 + 2 * CW, len(INDEX), 15.4, 16.0, 16.4, c["bg"], c["cursor"], 1, 32))
    item(34, 16.4, out_draw([("extera-plugins.json", c["text"], True), ("  sha256 + size updated", c["muted"])], icon="ok"))
    item(46, 17.2, prompt_draw(""), blink=True)

    # layout + scroll
    TOP = 14
    yy = TOP
    for it in items:
        it["y"] = yy
        yy += it["h"]
    limit = VH - 12
    needs = {}
    for it in items:
        need = max(0, it["y"] + it["h"] - limit)
        needs[it["t"]] = max(needs.get(it["t"], 0), need)
    offs, cur = [], 0
    for t in sorted(needs):
        if needs[t] > cur:
            offs.append((t, cur, needs[t]))
            cur = needs[t]
    final = cur

    sess = A.frames([(0, {"opacity": 0}), (.25, {"opacity": 1}), (22.6, {"opacity": 1}),
                     (23.3, {"opacity": 0}), (T, {"opacity": 0})])
    keys = [(0, {"transform": "translateY(0)"})]
    for i, (t, a, b) in enumerate(offs):
        end = t + .22
        if i + 1 < len(offs):
            end = min(end, offs[i + 1][0] - .005)
        keys.append((t, {"transform": f"translateY({fmt(float(-a))}px)"}, "cubic-bezier(.2,.7,.2,1)"))
        keys.append((end, {"transform": f"translateY({fmt(float(-b))}px)"}))
    keys.append((T, {"transform": f"translateY({fmt(float(-final))}px)"}))
    scroll = A.frames(keys, static=f"transform:translateY({fmt(float(-final))}px)")

    defs.append(f'<clipPath id="vp"><rect x="1" y="{SY}" width="{W - 2}" height="{VH}"/></clipPath>')
    o.append(f'<g clip-path="url(#vp)"><g class="{sess}"><g class="{scroll}">')
    blink_css = "@keyframes blink{0%,100%{opacity:1}50%{opacity:.18}}.blink{animation:blink 1.4s ease-in-out infinite}"
    for idx, it in enumerate(items):
        y = SY + it["y"]
        cls = "" if it["t"] <= 0 else f' class="{A.appear(it["t"])}"'
        body = it["draw"](y)
        if it["typing"]:
            x, n, t0, t1, th_, col, cur_col, dy, hh = it["typing"]
            wt = n * CW
            cid = f"tc{idx}"
            defs.append(f'<clipPath id="{cid}"><rect x="{fmt(x - 1)}" y="{y + dy}" width="{fmt(wt + CW + 3)}" height="{hh}"/></clipPath>')
            kc = A.frames([(0, {"transform": "translateX(0)", "opacity": 1}),
                           (t0, {"transform": "translateX(0)"}, f"steps({n},end)"),
                           (t1, {"transform": f"translateX({fmt(wt)}px)"}),
                           (th_, {"opacity": 1}), (th_ + .01, {"opacity": 0}),
                           (T, {"transform": f"translateX({fmt(wt)}px)", "opacity": 0})],
                          static="opacity:0")
            body += (f'<g clip-path="url(#{cid})"><g class="{kc}">'
                     f'<rect x="{fmt(x - 1)}" y="{y + dy}" width="{fmt(wt + CW + 3)}" height="{hh}" fill="{col}"/>'
                     f'<rect x="{fmt(x)}" y="{y + (dy + hh / 2 - 13)}" width="{fmt(CW - 1)}" height="26" rx="2" fill="{cur_col}"/>'
                     f'</g></g>')
        if it["blink"]:
            body += (f'<rect class="blink" x="{fmt(X0 + 2 * CW)}" y="{y + 10}" width="{fmt(CW - 1)}" height="26" rx="2" '
                     f'fill="{c["cursor"]}"/>')
        o.append(f"<g{cls}>{body}</g>")
    o.append("</g></g></g>")
    # soft fade under the header rule
    defs.append(f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["bg"]}"/>'
                f'<stop offset="1" stop-color="{c["bg"]}" stop-opacity="0"/></linearGradient>')
    o.append(f'<rect x="1" y="{SY}" width="{W - 2}" height="30" fill="url(#fade)"/>')

    # ---- status bar
    sy0 = H - SBH
    smid = sy0 + SBH / 2
    SFS = 21
    SCW = SFS * EM
    o.append(f'<rect y="{sy0}" width="{W}" height="{SBH}" fill="{c["status"]}"/>')
    o.append(f'<path d="M0 {sy0 + .5}H{W}" stroke="{c["border"]}"/>')
    segw = 22 + 5 * SCW + 18
    o.append(f'<path d="M0 {sy0}H{fmt(segw)}l16 {fmt(SBH / 2)}l-16 {fmt(SBH / 2)}H0z" fill="{c["lav"]}"/>')
    o.append(mono(22, smid + 7, "AGENT", c["on"], SFS, bold=True))
    fx = segw + 36
    o.append(mono(fx, smid + 7, "ghost_mode.plugin", c["muted"], SFS))
    dx = fx + 17 * SCW + 30
    ke = A.window(6.25, 9.5)
    o.append(f'<g class="{ke}">{cross(dx, smid, c["red"], 10, 2.4)}{mono(dx + 22, smid + 7, "1 error", c["red"], SFS)}</g>')
    ko = A.window(9.5, T, static_on=True)
    o.append(f'<g class="{ko}">{tick(dx - 1, smid, c["green"], 13, 2.4)}{mono(dx + 22, smid + 7, "0 errors", c["green"], SFS)}</g>')

    # the check step lights up twice: the failing run and the clean re-run
    steps = [("write", "pink", [(0, 5.0)]), ("check", "yellow", [(5.0, 7.3), (8.5, 10.4)]),
             ("fix", "peach", [(7.3, 8.5)]), ("build", "sky", [(10.4, 15.3)]), ("publish", "mint", [(15.3, T)])]
    xr = W - 22
    pos = []
    for name, col, spans in reversed(steps):
        pw = len(name) * SCW + 26
        xr -= pw
        pos.append((xr, pw, name, col, spans))
        xr -= 30
    for i, (x, pw, name, col, spans) in enumerate(reversed(pos)):
        if i:
            o.append(chevron(x - 19, smid, c["dim"], 9, 2))
        o.append(mono(x + 13, smid + 7, name, c["muted"], SFS))
        ka = A.windows(spans, static_on=(spans[-1][1] >= T))
        o.append(f'<g class="{ka}"><rect x="{fmt(x)}" y="{fmt(smid - 16)}" width="{fmt(pw)}" height="32" rx="8" fill="{c[col]}"/>'
                 f'{mono(x + 13, smid + 7, name, c["on"], SFS, bold=True)}</g>')
    o.append("</g>")
    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{c["border"]}"/>')

    label = ("Терминальная сессия: агент со скиллом exteragram-plugin пишет ghost_mode.plugin, "
             "check_plugin.py находит незарегистрированный хук, агент добавляет on_plugin_load, "
             "проверка проходит с 0 ошибок, build_elyx.py собирает .elyx, build_index.py обновляет extera-plugins.json")
    return doc(W, H, label, defs, o, "".join(A.css) + blink_css)


# ----------------------------------------------------------------- strips ---
SECTIONS = [
    # file name, segment label, accent, command, argument, comment, alt
    ("features", "01", "pink", "exteragram-plugin", "--help", "что умеет скилл"),
    ("install", "02", "peach", "install", "--global", f"Claude Code · Skills CLI · pi · {TARGETS} целей"),
    ("ask", "03", "yellow", "ask", '"<задача>"', "8 примеров запросов"),
    ("diff", "04", "mint", "check", "ghost_mode.plugin", "1 error(s), 1 warning(s) → 0"),
    ("how", "05", "sky", "cat", "SKILL.md", "правила → справочники → код → проверка"),
    ("tools", "06", "lav", "ls", "scripts/", "check · elyx · index · devserver · self_update"),
    ("compat", "07", "pink", "version", "--all", "что с чем работает"),
    ("faq", "08", "peach", "faq", "", "частые вопросы"),
    ("english", "09", "yellow", "export", "LANG=en", "English summary"),
]


def strip(th, seg, accent, cmd, arg, comment, pad=10):
    c = THEMES[th]
    W, H, FS = 1000, 60, 22
    CW = FS * EM
    acc = c[accent]
    segw = 22 + len(seg) * CW + 14
    o = [f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="11" fill="{c["panel"]}" stroke="{c["border"]}" stroke-width="1.5"/>',
         f'<path d="M12 .75H{fmt(segw)}l16 {fmt(H / 2 - .75)}l-16 {fmt(H / 2 - .75)}H12a11.25 11.25 0 0 1-11.25-11.25V12A11.25 11.25 0 0 1 12 .75z" fill="{acc}"/>',
         mono(22, 38, seg, c["on"], FS, bold=True)]
    x = segw + 40
    o.append(chevron(x, H / 2, acc, 13, 2.8))
    parts = [(cmd, c["text"], True)]
    if arg:
        parts.append((" " + arg, acc))
    parts.append(("  # " + comment, c["muted"]))
    s, n = runs(x + 24, 38, parts, FS)
    o.append(s)
    cx = x + 24 + (n + 1) * CW
    o.append(f'<rect class="cur" x="{fmt(cx)}" y="17" width="{fmt(CW - 1)}" height="26" rx="2" fill="{acc}"/>')
    css = "@keyframes pulse{0%,100%{opacity:.95}50%{opacity:.2}}.cur{animation:pulse 2.4s ease-in-out infinite}"
    label = f"$ {cmd} {arg}  # {comment}".replace("  ", " ")
    # transparent space under the bar, so a table or text below does not touch it
    return doc(W, H + pad, label, [], o, css)


# ------------------------------------------------------------------ pills ---
PILLS = [("write", "pink"), ("fix", "peach"), ("speed", "yellow"), ("ship", "mint"),
         ("classes", "sky"), ("check", "lav")]


def pill(th, name, accent):
    c = THEMES[th]
    W, H, FS = 240, 60, 26
    o = [f'<rect width="{W}" height="{H}" rx="14" fill="{c[accent]}"/>',
         chevron(26, H / 2, c["on"], 15, 3.2),
         mono(50, 39, name, c["on"], FS, bold=True)]
    return doc(W, H, f"❯ {name}", [], o)


# ------------------------------------------------------------------ graph ---
def graph(th):
    """The pipeline as `git log --graph`: request → SKILL.md → references and
    templates → code → check_plugin.py (errors loop back) → build_elyx.py →
    build_index.py."""
    c = THEMES[th]
    T = 16.0
    A = Anim(T)
    W, FS, NFS = 1000, 22, 24
    L0, L1 = 70, 112
    TX = 160
    Y0, P = 84, 50
    rows = [
        (0, "запрос", "pink", [("что нужно сделать", c["muted"])]),
        (0, "SKILL.md", "text", [("правила и маршрутизация", c["muted"])]),
        (0, "references/", "sky", [(f"{REFS} справочников + индексы {CLASS_FILES} класса", c["muted"])]),
        (1, "templates/", "sky", [("шаблоны .plugin · Elyx", c["muted"])]),
        (0, "код", "text", [("по справочникам и шаблонам", c["muted"])]),
        (0, "check_plugin.py", "mint", [("ошибки", c["red"], True), (" ↺ обратно к коду", c["muted"])]),
        (0, "build_elyx.py", "mint", [("чисто", c["green"], True), (" → сборка .elyx", c["muted"])]),
        (0, "build_index.py", "mint", [("каталог extera-plugins.json", c["muted"])]),
    ]
    H = Y0 + (len(rows) - 1) * P + 46
    ys = [Y0 + i * P for i in range(len(rows))]
    lx = [L0 if r[0] == 0 else L1 for r in rows]
    defs, o = [], []

    o.append(f'<rect x=".75" y="14.75" width="{W - 1.5}" height="{H - 15.5}" rx="14" fill="{c["panel"]}" '
             f'stroke="{c["border"]}" stroke-width="1.5"/>')
    title = "skills/exteragram-plugin"
    tw = len(title) * 19 * EM
    # titles sit on the top border, lazygit-style: cut the border, keep the page behind
    o.append(f'<rect x="30" y="12" width="{fmt(tw + 24)}" height="6" fill="{c["panel"]}"/>')
    o.append(mono(42, 21.5, title, c["muted"], 19, bold=True))
    right = "git log --graph"
    o.append(f'<rect x="{fmt(W - 54 - len(right) * 19 * EM)}" y="12" width="{fmt(len(right) * 19 * EM + 24)}" height="6" fill="{c["panel"]}"/>')
    o.append(mono(W - 42, 21.5, right, c["muted"], 19, anchor="end"))

    # moving HEAD band (drawn under the graph)
    seq = [0, 1, 2, 3, 4, 5, 4, 5, 6, 7]
    STEP = 1.2
    keys, bkeys = [], []
    for i, r in enumerate(seq):
        t = .3 + i * STEP
        tr = f"translate({fmt(float(lx[r] - L0))}px,{fmt(float(ys[r] - Y0))}px)"
        if i == 0:
            keys.append((0, {"transform": tr, "opacity": 0}))
            keys.append((t, {"transform": tr, "opacity": 1}))
        else:
            prev = seq[i - 1]
            ptr = f"translate({fmt(float(lx[prev] - L0))}px,{fmt(float(ys[prev] - Y0))}px)"
            keys.append((t - .35, {"transform": ptr}, "cubic-bezier(.3,.7,.2,1)"))
            keys.append((t, {"transform": tr}))
    t_end = .3 + (len(seq) - 1) * STEP
    last = f"translate({fmt(float(lx[seq[-1]] - L0))}px,{fmt(float(ys[seq[-1]] - Y0))}px)"
    keys += [(T - 1.4, {"opacity": 1, "transform": last}), (T - .7, {"opacity": 0}), (T, {"opacity": 0, "transform": last})]
    kh = A.frames(keys, static=f"transform:{last}")
    # band only moves vertically, so give it its own keyframes
    for k in keys:
        props = dict(k[1])
        if "transform" in props:
            m = re.match(r"translate\([^,]+,([^)]+)\)", props["transform"])
            props["transform"] = f"translateY({m.group(1)})"
        bkeys.append((k[0], props) + ((k[2],) if len(k) > 2 else ()))
    lastb = re.match(r"translate\([^,]+,([^)]+)\)", last).group(1)
    kb = A.frames(bkeys, static=f"transform:translateY({lastb})")
    o.append(f'<g class="{kb}"><rect x="22" y="{Y0 - 21}" width="{W - 44}" height="42" rx="9" fill="{c["lav"]}" fill-opacity="{c["selo"]}"/>'
             f'<rect x="{W - 112}" y="{Y0 - 13}" width="74" height="26" rx="7" fill="{c["lav"]}"/>'
             f'{mono(W - 101, Y0 + 6, "HEAD", c["on"], 18, bold=True)}</g>')

    # lanes
    trunk, side, loopc = c["lav"], c["sky"], c["red"]
    o.append(f'<path d="M{L0} {ys[0]}V{ys[-1]}" stroke="{trunk}" stroke-width="3" stroke-linecap="round" fill="none"/>')
    y1, y3, y4 = ys[1], ys[3], ys[4]
    o.append(f'<path d="M{L0} {y1}C{L0} {y1 + P * .55} {L1} {y1 + P * .35} {L1} {y1 + P * .9}V{y3}'
             f'C{L1} {y3 + P * .55} {L0} {y3 + P * .45} {L0} {y4}" stroke="{side}" stroke-width="3" '
             f'stroke-linecap="round" fill="none"/>')
    # error loop: check_plugin.py back to code
    y5 = ys[5]
    loop = (f'M{L0 + 10} {y5 - 4}C{L1 + 6} {y5 - 4} {L1 + 6} {y5 - 4} {L1 + 6} {y5 - P * .5}'
            f'C{L1 + 6} {y4 + 4} {L1 + 6} {y4 + 4} {L0 + 14} {y4 + 4}')
    o.append(f'<path class="ants" d="{loop}" stroke="{loopc}" stroke-width="2.4" stroke-dasharray="5 6" '
             f'stroke-linecap="round" fill="none"/>')
    o.append(f'<path d="M{L0 + 22} {y4 - 2}l-8 6 8 6" stroke="{loopc}" stroke-width="2.4" '
             f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>')

    # HEAD ring follows the active node
    o.append(f'<g class="{kh}"><circle cx="{L0}" cy="{Y0}" r="15" fill="{c["lav"]}" fill-opacity=".22"/></g>')
    for i, (lane, name, col, desc) in enumerate(rows):
        x, y = lx[i], ys[i]
        lc = side if lane else trunk
        o.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{c["panel"]}" stroke="{lc}" stroke-width="3"/>')
        o.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{lc}"/>')
        if i == 0:
            o.append(chevron(TX, y, c["pink"], 13, 2.8))
            o.append(mono(TX + 24, y + 8, name, c["text"], NFS, bold=True))
        else:
            o.append(mono(TX, y + 8, name, c[col], NFS, bold=True))
        s, _ = runs(TX + 17 * NFS * EM, y + 8, desc, FS)
        o.append(s)

    css = ("@keyframes ants{to{stroke-dashoffset:-22}}.ants{animation:ants 2.2s linear infinite}"
           + "".join(A.css))
    label = (f"Как это устроено: запрос → SKILL.md (правила и маршрутизация) → {REFS} справочников и индексы "
             f"{CLASS_FILES} класса, шаблоны .plugin и Elyx → код → check_plugin.py; при ошибках обратно к коду, "
             "если чисто → build_elyx.py → build_index.py (каталог)")
    return doc(W, H, label, defs, o, css)


# ------------------------------------------------------------------ fetch ---
# A generic pixel plug (not anyone's logo), drawn like the block wordmark.
PLUG = [
    "..##....##..",
    "..##....##..",
    "..##....##..",
    "############",
    "############",
    ".##########.",
    ".##########.",
    "..########..",
    "...######...",
    ".....##.....",
    ".....##.....",
    ".....##.....",
]


def fetch(th):
    """Versions and numbers as a neofetch-style card: pixel logo on the left,
    key/value lines on the right, palette swatches at the bottom."""
    c = THEMES[th]
    W, FS = 1000, 22
    CW = FS * EM
    LX, CELL, GAP = 60, 16, 2
    TX = 300
    KEYW = 10
    rows = [
        ("sdk", SDK, f" · последний в {CLIENT}"),
        ("client", f"exteraGram {CLIENT}", f" · загрузчик с {LOADER}"),
        ("python", PYTHON, f" на устройстве · скрипты {SCRIPTS_PY}"),
        ("refs", str(REFS), " справочников"),
        ("classes", str(KEY_CLASSES), " ключевых + все TL-объекты"),
        ("rules", str(RULES), " жёстких правил"),
        ("install", str(TARGETS), f" целей · install.py, Python {INSTALLER_PY}"),
        ("docs", str(DOCS_PAGES), " страниц официальной документации"),
        ("license", "MIT", " · неофициальный скилл"),
    ]
    HY = 74             # header baseline
    R0, RP = 136, 34    # first row baseline, row pitch
    SWY = R0 + len(rows) * RP - 8
    H = SWY + 30 + 34
    lh = len(PLUG) * (CELL + GAP) - GAP
    LY = round((HY - 16 + SWY + 26) / 2 - lh / 2)  # logo centred on the text block
    defs, o = [], []

    o.append(f'<rect x=".75" y="14.75" width="{W - 1.5}" height="{H - 15.5}" rx="14" fill="{c["panel"]}" '
             f'stroke="{c["border"]}" stroke-width="1.5"/>')
    title = "skills/exteragram-plugin"
    o.append(f'<rect x="30" y="12" width="{fmt(len(title) * 19 * EM + 24)}" height="6" fill="{c["panel"]}"/>')
    o.append(mono(42, 21.5, title, c["muted"], 19, bold=True))
    right = "версии и цифры"
    o.append(f'<rect x="{fmt(W - 54 - len(right) * 19 * EM)}" y="12" width="{fmt(len(right) * 19 * EM + 24)}" height="6" fill="{c["panel"]}"/>')
    o.append(mono(W - 42, 21.5, right, c["muted"], 19, anchor="end"))

    # logo: merged horizontal runs, gradient top to bottom, offset shadow like the wordmark
    d = []
    for r, row in enumerate(PLUG):
        col = 0
        while col < len(row):
            if row[col] == "#":
                s = col
                while col < len(row) and row[col] == "#":
                    col += 1
                d.append(f"M{LX + s * CELL} {LY + r * (CELL + GAP)}h{(col - s) * CELL}v{CELL}h{-(col - s) * CELL}z")
            else:
                col += 1
    lw = len(PLUG[0]) * CELL
    g = c["grad"]
    defs.append(f'<path id="plug" d="{"".join(d)}"/>')
    defs.append(f'<linearGradient id="pg" gradientUnits="userSpaceOnUse" x1="0" y1="{LY}" x2="0" y2="{LY + lh}">'
                + "".join(f'<stop offset="{fmt(i / (len(g) - 1))}" stop-color="{col}"/>' for i, col in enumerate(g))
                + "</linearGradient>")
    defs.append(f'<mask id="pm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><use href="#plug" fill="#fff"/></mask>')
    defs.append(f'<linearGradient id="psh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                f'<stop offset=".5" stop-color="#fff" stop-opacity="{c["shine"]}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    o.append(f'<use href="#plug" fill="{c["shadow"]}" transform="translate(5 5)"/>')
    o.append('<use href="#plug" fill="url(#pg)"/>')
    o.append(f'<g mask="url(#pm)"><rect class="psweep" x="{LX - 10}" y="{LY - 90}" width="{lw + 20}" height="70" fill="url(#psh)"/></g>')

    # header: name@host and an underline
    s, n = runs(TX, HY, [("exteragram-plugin", c["pink"], True), ("@", c["muted"]), ("agent-skill", c["sky"], True)])
    o.append(f'<g class="ln" style="animation-delay:.1s">{s}'
             f'<path d="M{TX} {HY + 18}h{fmt(n * CW)}" stroke="{c["border"]}" stroke-width="2" stroke-dasharray="{fmt(CW * .6)} {fmt(CW * .4)}"/></g>')
    for i, (k, v, note) in enumerate(rows):
        y = R0 + i * RP
        s, _ = runs(TX, y, [(f"{k:<{KEYW}}", c["lav"], True), (v, c["text"], True), (note, c["muted"])])
        o.append(f'<g class="ln" style="animation-delay:{fmt(.25 + i * .09)}s">{s}</g>')

    # palette swatches
    sw = ["pink", "peach", "yellow", "mint", "sky", "lav", "red", "text"]
    sx = TX
    parts = []
    for name in sw:
        parts.append(f'<rect x="{fmt(sx)}" y="{SWY}" width="{fmt(CW * 3)}" height="26" fill="{c[name]}"/>')
        sx += CW * 3
    o.append(f'<g class="ln" style="animation-delay:{fmt(.25 + len(rows) * .09)}s">{"".join(parts)}</g>')

    css = ("@keyframes ln{from{opacity:0;transform:translateX(-10px)}to{opacity:1;transform:none}}"
           ".ln{animation:ln .45s cubic-bezier(.2,.7,.2,1) both}"
           f"@keyframes psweep{{0%,70%{{transform:translateY(0)}}100%{{transform:translateY({lh + 180}px)}}}}"
           ".psweep{animation:psweep 12s cubic-bezier(.45,0,.25,1) infinite}")
    label = (f"Версии: SDK {SDK}, последний в exteraGram {CLIENT}; exteraGram {CLIENT}, загрузчик плагинов с {LOADER}; "
             f"Python {PYTHON} на устройстве, скрипты на Python {SCRIPTS_PY}; {REFS} справочников; {KEY_CLASSES} ключевых "
             f"классов и все TL-объекты; {RULES} жёстких правил; {TARGETS} целей установщика; {DOCS_PAGES} страниц "
             "официальной документации; MIT, неофициальный, не связан с exteraSquad")
    return doc(W, H + 14, label, defs, o, css)


# ----------------------------------------------------------------- footer ---
def footer(th):
    return strip(th, "EOF", "lav", "exit", "0", "MIT · неофициальный, не связан с exteraSquad", pad=0)


# ------------------------------------------------------------------- main ---
def main():
    OUT.mkdir(exist_ok=True)
    written = []

    def put(name, text):
        p = OUT / name
        p.write_text(text, encoding="utf-8", newline="\n")
        written.append((name, p.stat().st_size))

    for th in THEMES:
        put(f"hero-{th}.svg", hero(th))
        put(f"graph-{th}.svg", graph(th))
        put(f"fetch-{th}.svg", fetch(th))
        put(f"footer-{th}.svg", footer(th))
        for name, seg, acc, cmd, arg, comment in SECTIONS:
            put(f"sec-{name}-{th}.svg", strip(th, seg, acc, cmd, arg, comment))
        for name, acc in PILLS:
            put(f"pill-{name}-{th}.svg", pill(th, name, acc))
    for name, size in written:
        print(f"{size:>7}  assets/{name}")
    print(f"{len(written)} files")


if __name__ == "__main__":
    main()
