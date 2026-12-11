#!/usr/bin/env python3
"""Build the profile page: SVG blocks in assets/ and README.md itself.

Design: a failure report set on a Swiss grid. Neutral black on white, one signal
colour used only where something broke. Archivo (a grotesque with width and
weight axes, cut here into three static instances) for everything verbal, IBM
Plex Mono for labels and data. Hairlines, a hanging left margin, square
buttons, instrument-style figures drawn from the real numbers.

How it ships: GitHub strips scripts/styles from README HTML, but an SVG shown
through <img> keeps its own <style> (animation) and can embed fonts as data
URIs. Every block is an SVG, drawn twice (light/dark) and swapped with GitHub's
#gh-light-mode-only / #gh-dark-mode-only image fragments.

Edit the CONTENT section, then:   python3 scripts/build_assets.py
Static final frame for screenshots:  STATIC=1 python3 scripts/build_assets.py
"""
import base64
import io
import os
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
OUT = ROOT / "assets"
STATIC = os.environ.get("STATIC") == "1"

# ═════════════════════════════ CONTENT ═══════════════════════════════════════
NAME = "Asmit Shaw"
THESIS = ("I build systems. Then I find where they ", "break", ".")
THESIS_TEXT = "".join(THESIS)
FIELDS = [  # (label, value, signal-dot?)
    ("INSTITUTE", "IIIT Hyderabad", False),
    ("PROGRAM", "B.Tech + M.S. by Research in CSE", False),
    ("FOCUS", "Agent reliability, evals, telemetry you can verify", False),
    ("STATUS", "Open to summer 2027 research and internships", True),
]

LINKEDIN = "https://www.linkedin.com/in/asmit-shaw-6a09a2315"
EMAIL = "asmit.shaw@research.iiit.ac.in"
CONTACT = [  # key, label, href, filled
    ("linkedin", "LINKEDIN", LINKEDIN, False),
    ("email", EMAIL, f"mailto:{EMAIL}", True),
    ("assay", "TRY ASSAY LIVE", "https://1ash0.github.io/assay/", False),
]

WORK_NOTE = "From my own runs. Limitations are in each repo."
WORK = [
    dict(
        key="assay", idx="F-01", cat="TELEMETRY", title="assay",
        live="https://1ash0.github.io/assay/", repo="https://github.com/1Ash0/assay",
        finding="Summing the usage on every line of one Claude Code session gave 20,195 output tokens. Counted once per message: 5,320.",
        method="Rebuilding requests from the log alone matched 0 of 2,049. With stored blobs: 99.7%. No model in any verdict.",
        tags=["TypeScript", "OpenTelemetry", "14 checks"],
    ),
    dict(
        key="surfacelab", idx="F-02", cat="TOOL CHOICE", title="surfacelab",
        live="https://1ash0.github.io/surfacelab/", repo="https://github.com/1Ash0/surfacelab",
        finding="On real MCP servers loaded together, gpt-oss found the only right tool 77% of the time. Its misses landed on tools whose descriptions read alike.",
        method="12 preregistered experiments · 3 models · 396 calls · 82 tools from 11 servers",
        tags=["Python", "Three.js", "Docker"],
    ),
    dict(
        key="canary", idx="F-03", cat="COMPACTION", title="Canary",
        live="https://canary-brown.vercel.app", repo="https://github.com/1Ash0/canary",
        finding="A channel rule planted in an agent's context was lost in 27 of 27 runs under head+tail compaction. Nothing in the output showed it was gone.",
        method="3 canaries × 4 policies × 27 seeds. Preregistered, every run replayable.",
        tags=["Python", "replayable"],
    ),
]
ALSO = [
    dict(key="cpclone", cat="SYSTEMS", name="cp-clone", url="https://github.com/1Ash0/cp-clone",
         desc="Compute cluster in C: scheduler, resource-limited workers, live job migration.",
         tags=["C", "TCP", "Shell"], note=None),
    dict(key="nexora", cat="AGENTS", name="Nexora", url="https://github.com/1Ash0/Nexora",
         desc="Five-agent LangGraph pipeline. Deep research in under 3 minutes.",
         tags=["LangGraph", "Qdrant", "Redis"], note="BEING UPGRADED"),
    dict(key="chunkscope", cat="RAG", name="ChunkScope", url="https://github.com/1Ash0/chunkscope",
         desc="See how chunking and retrieval choices change what the model receives.",
         tags=["Next.js", "FastAPI", "Three.js"], note="BEING UPGRADED"),
]
RECORD = [
    ("EDUCATION", "IIIT Hyderabad, B.Tech + M.S. by Research in CSE (lateral entry, LEEE 2026). Before that, IIIT Naya Raipur, 9.44 CGPA."),
    ("PAPER", "FMFP 2026: ML for Darrieus hydrokinetic turbines, IIT Roorkee SPARK, under Prof. Chandra Shekhar Pant. The model's failure to generalize became the core result."),
    ("INDUSTRY", "Research intern, Samsung R&D Bangalore, Design Automation Lab. Business analyst intern, RootVestors."),
    ("LEADERSHIP", "President, E-Cell IIIT-NR. E-Summit 2026: 1,700+ registrations, 375+ hackathon participants."),
    ("AWARDS", "Reliance Foundation Scholar. Three-time national hackathon winner."),
]
STACK = [
    ("LANGUAGES", ["Python", "C", "TypeScript", "JavaScript"]),
    ("AGENTS + EVALS", ["LangGraph", "MCP", "Groq", "OpenTelemetry", "context compaction", "evals"]),
    ("DATA", ["PostgreSQL", "pgvector", "Qdrant", "Neo4j", "Redis"]),
    ("WEB + VIZ", ["Next.js", "React", "FastAPI", "Three.js"]),
    ("SYSTEMS", ["Linux", "xv6 (MLFQ scheduler)", "Unix shell in C"]),
    ("SHIP + TEST", ["Docker", "Git", "GitHub Actions", "Vercel", "Vitest", "Playwright"]),
]
CLOSER = ("Working on agent reliability, evals or telemetry?", "LET’S COMPARE NOTES")

# ═════════════════════════════ DESIGN SYSTEM ═════════════════════════════════
W, M = 800, 128            # page width, hanging-margin width (design units)
MAIN = W - M
THEMES = {
    "light": dict(ink="#0B0B0C", soft="#2E3033", muted="#6A6C72", rule="#D8D9DD", hair="#ECEDEF",
                  sig="#D9300A", onink="#FFFFFF"),
    "dark":  dict(ink="#F4F4F5", soft="#CDCED2", muted="#8D8F96", rule="#30333A", hair="#1F2228",
                  sig="#FF5A36", onink="#0D1117"),
}
FAMILIES = {
    "AD": "archivo-display.woff",     # wdth 62 / wght 700
    "AT": "archivo-title.woff",       # wdth 87 / wght 700
    "AB": "archivo-body.woff",        # wdth 100 / wght 400
    "PM": "ibm-plex-mono-latin-400-normal.woff",
    "PMB": "ibm-plex-mono-latin-600-normal.woff",
}
_fonts = {k: TTFont(FONTS / v) for k, v in FAMILIES.items()}
CAP = 0.686                # Archivo cap height / em

NB = " "   # keeps "0 of 2,049" together when wrapping; rendered as a normal space


def tw(s, fam, size, spacing=0.0):
    s = s.replace(NB, " ")
    f = _fonts[fam]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in s) / upm * size + spacing * len(s)


def wrap(s, fam, size, maxw, spacing=0.0):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = f"{cur} {word}".strip()
        if tw(trial, fam, size, spacing) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return [ln.replace(NB, " ") for ln in lines]


def pct(w):
    """Image width as % of the README column. Everything is 99% of the column so
    side-by-side images (margin + main) share one scale and never wrap."""
    return round(99 * w / W, 2)


MOTION = """
@media (prefers-reduced-motion:no-preference){
.up{animation:up .8s cubic-bezier(.2,.7,.2,1) both}
.fade{animation:fade .9s ease both}
.rule{transform-origin:left center;animation:grow 1s cubic-bezier(.2,.7,.2,1) both}
.pop{transform-origin:center;animation:pop .3s cubic-bezier(.3,1.4,.5,1) both}
.bar{transform-origin:left center;animation:grow .9s cubic-bezier(.2,.7,.2,1) both}
.rise{transform-origin:center bottom;animation:rise .5s cubic-bezier(.2,.8,.2,1) both}
}
@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes pop{from{opacity:0;transform:scale(.3)}to{opacity:1;transform:none}}
@keyframes rise{from{transform:scaleY(0)}to{transform:scaleY(1)}}
"""
BASE = "text{font-kerning:normal}.fb{transform-box:fill-box}"


def dl(sec):
    return f"animation-delay:{sec:.2f}s"


class Svg:
    def __init__(self, w, h, title, theme):
        self.w, self.h, self.title, self.t = w, h, title, THEMES[theme]
        self.body, self.used = [], {k: set() for k in FAMILIES}

    def c(self, color):
        return self.t.get(color, color)

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, fam, size, color, anchor="start", spacing=0, delay=None):
        cmap = _fonts[fam].getBestCmap()
        missing = [ch for ch in s if ord(ch) not in cmap]
        assert not missing, f"{fam} lacks {missing} in {s!r}"
        self.used[fam].update(s)
        sp = f' letter-spacing="{spacing}"' if spacing else ""
        el = (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" '
              f'fill="{self.c(color)}" text-anchor="{anchor}"{sp}>{escape(s)}</text>')
        self.add(f'<g class="up" style="{dl(delay)}">{el}</g>' if delay is not None else el)

    def para(self, x, y, s, fam, size, color, maxw, lh, delay=None, spacing=0):
        lines = wrap(s, fam, size, maxw, spacing)
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, fam, size, color, spacing=spacing,
                      delay=None if delay is None else delay + i * 0.06)
        return len(lines)

    def rect(self, x, y, w, h, color, cls="", delay=None, stroke=None, sw=1):
        fill = f'fill="{self.c(color)}"' if color else 'fill="none"'
        st = f' stroke="{self.c(stroke)}" stroke-width="{sw}"' if stroke else ""
        c = f' class="{cls} fb"' if cls else ""
        d = f' style="{dl(delay)}"' if delay is not None and cls else ""
        self.add(f'<rect{c} x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" {fill}{st}{d}/>')

    def rule(self, x, y, w, color="rule", sw=1, delay=0.0):
        self.rect(x, y, w, sw, color, "rule", delay)

    def arrow(self, x, y, size, color, sw=1.5, delay=None):
        """Diagonal arrow drawn as a path: x,y is the arrow's centre."""
        h = size / 2
        d = f"M{x-h:.1f} {y+h:.1f}L{x+h:.1f} {y-h:.1f}M{x-h*.1:.1f} {y-h:.1f}H{x+h:.1f}V{y+h*.1:.1f}"
        p = (f'<path d="{d}" fill="none" stroke="{self.c(color)}" stroke-width="{sw}" '
             f'stroke-linecap="square" stroke-linejoin="miter"/>')
        self.add(f'<g class="fade" style="{dl(delay)}">{p}</g>' if delay is not None else p)

    def font_css(self):
        css = []
        for fam, chars in self.used.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern", "liga"]
            f = TTFont(FONTS / FAMILIES[fam])
            sub = subset.Subsetter(opts)
            sub.populate(unicodes=[ord(c) for c in chars | {" "}])
            sub.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff"
            f.save(buf)
            css.append(f"@font-face{{font-family:{fam};src:url(data:font/woff;base64,{base64.b64encode(buf.getvalue()).decode()})}}")
        return "".join(css)

    def render(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
            f'height="{self.h}" role="img" aria-label="{escape(self.title)}"><title>{escape(self.title)}</title>'
            f'<style>{self.font_css()}{BASE}{"" if STATIC else MOTION}</style>{"".join(self.body)}</svg>'
        )


# ═════════════════════════════ BLOCKS ════════════════════════════════════════
def hero(theme):
    # name set to the full measure of the page: the one big gesture
    size = 100.0
    base_w = tw(NAME.upper(), "AD", size, 0.0)
    size = round(size * (W + 4) / base_w, 1)
    sp = 0.0
    cap = CAP * size
    top = 30
    base = top + cap
    # thesis
    t_size = 34
    t_base = base + 62
    f_top = t_base + 40
    FW = 186
    cells = []
    for lab, val, dot in FIELDS:
        lines = wrap(val, "AB", 15, FW - (15 if dot else 0))
        assert len(lines) <= 3, f"{lab} wraps to {len(lines)}"
        cells.append(len(lines))
    H = int(f_top + 34 + max(cells) * 21 + 22)
    s = Svg(W, H, f"{NAME}. {THESIS_TEXT} " + " ".join(f"{a}: {b}." for a, b, _ in FIELDS), theme)
    s.rect(0, 0, W, 6, "ink", "rule", 0.0)
    s.text(-4, base, NAME.upper(), "AD", size, "ink", spacing=sp, delay=0.1)
    # signal square after the name: the point where it breaks
    a, brk, dot = THESIS
    s.text(0, t_base, a, "AT", t_size, "ink", delay=0.5)
    pad = 10
    bx = tw(a, "AT", t_size) + 4          # box starts after the space, text sits inside it
    bw = tw(brk, "AT", t_size)
    s.rect(bx, t_base - CAP * t_size - 10, bw + 2 * pad, CAP * t_size + 22, "sig", "rule", 0.9)
    s.text(bx + pad, t_base, brk, "AT", t_size, "onink", delay=1.0)
    s.text(bx + bw + 2 * pad + 1, t_base, dot, "AT", t_size, "ink", delay=0.5)
    # fields: the title block
    s.rule(0, f_top, W, "ink", 1.5, 0.3)
    for i, (lab, val, dot) in enumerate(FIELDS):
        x = i * 203.3
        if i:
            s.rect(x - 11, f_top + 1, 1, H - f_top - 14, "rule")
        s.text(x, f_top + 24, lab, "PM", 10.5, "muted", spacing=1.4, delay=0.6 + i * 0.07)
        off = 0
        if dot:
            s.rect(x, f_top + 44 - 9, 8, 8, "sig", "pop", 0.9)
            off = 15
        s.para(x + off, f_top + 46, val, "AB", 15, "ink", FW - off, 21, delay=0.65 + i * 0.07)
    s.rule(0, H - 2, W, "rule", 1, 0.5)
    return s


def contact(theme, label, kind, filled):
    mono = "PMB" if label.isupper() else "PM"
    size = 12.5 if mono == "PMB" else 13
    sp = 1.2 if mono == "PMB" else 0
    tx = tw(label, mono, size, sp)
    bw, bh, gap = tx + 52, 44, 14
    s = Svg(round(bw + gap), bh, label, theme)
    if filled:
        s.rect(0.5, 0.5, bw - 1, bh - 1, "ink")
        fg = "onink"
    else:
        s.rect(0.75, 0.75, bw - 1.5, bh - 1.5, None, stroke="ink", sw=1.5)
        fg = "ink"
    s.text(18, 27, label, mono, size, fg, spacing=sp, delay=0.9 + 0.1 * ["linkedin", "email", "assay"].index(kind))
    s.arrow(bw - 18, bh / 2, 9, fg, 1.6, delay=1.1)
    return s


def header(theme, label, note=None, strong=True):
    s = Svg(W, 72, label, theme)
    s.rule(0, 22, W, "ink" if strong else "rule", 3 if strong else 1, 0.0)
    s.rect(0, 46, 9, 9, "sig", "pop", 0.2)
    s.text(21, 56, label.upper(), "PMB", 12.5, "ink", spacing=2.2, delay=0.15)
    if note:
        s.text(M, 56, note, "AB", 14.5, "muted", delay=0.25)
    return s


ROW_H = 252


def work_margin(theme, p, first):
    s = Svg(M, ROW_H, f"{p['title']} on GitHub", theme)
    if not first:
        s.rule(0, 0, M, "rule", 1, 0.0)
    s.text(0, 44, p["idx"], "PMB", 13, "ink", spacing=0.6, delay=0.2)
    s.text(0, 66, p["cat"], "PM", 10.5, "muted", spacing=1.2, delay=0.3)
    for i, t in enumerate(p["tags"]):
        s.text(0, 110 + i * 18, t, "PM", 12, "soft", delay=0.4 + i * 0.05)
    cw, ch = 74, 30
    s.rect(0.75, ROW_H - ch - 24.25, cw - 1.5, ch - 1.5, None, stroke="ink", sw=1.5)
    s.text(11, ROW_H - 38, "REPO", "PMB", 11, "ink", spacing=1, delay=0.6)
    s.arrow(cw - 14, ROW_H - 44, 7, "ink", 1.4, delay=0.7)
    return s


CX, CW = 452, 220          # chart column inside the main block


def work_main(theme, p, first):
    s = Svg(MAIN, ROW_H, f"{p['title']}: {p['finding']} {p['method']}", theme)
    if not first:
        s.rule(0, 0, MAIN, "rule", 1, 0.0)
    s.text(0, 56, p["title"], "AT", 32, "ink", delay=0.2)
    # live-demo chip
    lw, lh = 112, 30
    lx = 400 - lw
    s.rect(lx + 0.75, 28.75, lw - 1.5, lh - 1.5, None, stroke="ink", sw=1.5)
    s.text(lx + 12, 48, "LIVE DEMO", "PMB", 11, "ink", spacing=1, delay=0.5)
    s.arrow(lx + lw - 15, 43.5, 7, "ink", 1.4, delay=0.6)
    n = s.para(0, 98, p["finding"], "AB", 17, "ink", 400, 25.5, delay=0.35)
    assert n <= 4, f"{p['key']} finding wraps to {n} lines"
    my = 98 + n * 25.5 + 10
    m = s.para(0, my, p["method"], "PM", 11.5, "muted", 400, 17, delay=0.7)
    assert my + (m - 1) * 17 < ROW_H - 14, f"{p['key']} method overflows"
    CHARTS[p["key"]](s)
    return s


def label(s, x, y, text, delay):
    s.text(x, y, text, "PM", 10.5, "muted", spacing=0.9, delay=delay)


def chart_assay(s):
    # two bars on one scale, and the dimension between them
    top = 34
    label(s, CX, top, "SUMMED OVER EVERY LOG LINE", 0.5)
    s.rect(CX, top + 10, CW, 16, "sig", "bar", 0.7)
    s.text(CX, top + 76, "20,195", "AD", 54, "sig", delay=0.9)
    s.text(CX + tw("20,195", "AD", 54) + 8, top + 76, "output tokens", "PM", 11, "muted", delay=0.9)
    y2 = top + 112
    label(s, CX, y2, "COUNTED ONCE PER MESSAGE", 1.1)
    w2 = CW * 5320 / 20195
    s.rect(CX, y2 + 10, w2, 16, "ink", "bar", 1.3)
    # dimension line on the bar's row, from the end of bar 2 to the end of bar 1, label set into it
    dy = y2 + 18
    x1, x2 = CX + w2 + 8, CX + CW
    mid, half = (x1 + x2) / 2, 21
    s.add(f'<g class="fade" style="{dl(1.6)}"><path d="M{x1:.1f} {dy-7}V{dy+7}M{x2-0.6:.1f} {dy-7}V{dy+7}'
          f'M{x1:.1f} {dy}H{mid-half:.1f}M{mid+half:.1f} {dy}H{x2-0.6:.1f}" fill="none" stroke="{s.c("sig")}" stroke-width="1.3"/></g>')
    s.text(mid, dy + 4, "3.8×", "PMB", 12, "sig", anchor="middle", delay=1.7)
    s.text(CX, y2 + 78, "5,320", "AD", 54, "ink", delay=1.5)


def chart_surfacelab(s):
    pitch, sz = 12, 9
    gx, gy = CX, 40
    for i in range(100):
        col = "ink" if i < 77 else "sig"
        s.rect(gx + (i % 10) * pitch, gy + (i // 10) * pitch, sz, sz, col, "pop", 0.4 + i * 0.011)
    tx = gx + 10 * pitch + 14
    s.text(tx, gy + 46, "77%", "AD", 46, "ink", delay=1.2)
    s.text(tx, gy + 64, "RIGHT TOOL", "PM", 10.5, "muted", spacing=0.9, delay=1.2)
    s.text(tx, gy + 108, "23%", "AD", 46, "sig", delay=1.4)
    s.text(tx, gy + 126, "MISSED", "PM", 10.5, "muted", spacing=0.9, delay=1.4)
    label(s, CX, gy + 168, "100 REQUESTS, REAL SERVERS", 1.6)


def chart_canary(s):
    top = 40
    label(s, CX, top - 6, "EACH TICK IS ONE RUN", 0.5)
    pitch = CW / 27
    for i in range(27):
        s.rect(CX + i * pitch, top + 6, pitch * 0.6, 62, "sig", "rise", 0.5 + i * 0.03)
    s.rect(CX, top + 74, CW, 1, "rule")
    s.text(CX, top + 90, "SEED 1", "PM", 10, "muted", delay=1.3)
    s.text(CX + CW, top + 90, "27", "PM", 10, "muted", anchor="end", delay=1.3)
    s.text(CX, top + 146, "27/27", "AD", 64, "sig", delay=1.4)
    s.text(CX + tw("27/27", "AD", 64) + 14, top + 118, "RUNS LOST", "PM", 10.5, "muted", spacing=0.9, delay=1.5)
    s.text(CX + tw("27/27", "AD", 64) + 14, top + 134, "THE RULE", "PM", 10.5, "muted", spacing=0.9, delay=1.5)
    label(s, CX, top + 172, "HEAD+TAIL COMPACTION", 1.6)


CHARTS = {"assay": chart_assay, "surfacelab": chart_surfacelab, "canary": chart_canary}


def also_row(theme, a):
    H = 88
    s = Svg(W, H, f"{a['name']}: {a['desc']} ({', '.join(a['tags'])})", theme)
    s.rule(0, 0, W, "rule", 1, 0.0)
    s.text(0, 46, a["cat"], "PM", 10.5, "muted", spacing=1.2, delay=0.15)
    s.text(M, 48, a["name"], "AT", 23, "ink", delay=0.2)
    if a["note"]:
        s.text(M, 68, a["note"], "PM", 9.5, "muted", spacing=1, delay=0.3)
    n = s.para(282, 42, a["desc"], "AB", 15, "soft", 340, 21, delay=0.3)
    assert n <= 2, f"{a['name']} desc wraps to {n}"
    for i, t in enumerate(a["tags"]):
        s.text(640, 40 + i * 16, t, "PM", 11.5, "muted", delay=0.4 + i * 0.05)
    bx = W - 34
    s.rect(bx + 0.75, 28.75, 32.5, 30.5, None, stroke="ink", sw=1.5)
    s.arrow(bx + 16, 44, 9, "ink", 1.5, delay=0.5)
    return s


def record(theme):
    layout, y = [], 0
    for lab, text in RECORD:
        n = len(wrap(text, "AB", 15.5, MAIN))
        layout.append((lab, text, y, n))
        y += n * 23 + 28
    s = Svg(W, y, "Record. " + " ".join(f"{a}: {b}" for a, b in RECORD), theme)
    for i, (lab, text, y0, n) in enumerate(layout):
        s.rule(0, y0, W, "rule", 1, i * 0.08)
        s.text(0, y0 + 33, lab, "PM", 10.5, "muted", spacing=1.2, delay=0.15 + i * 0.08)
        s.para(M, y0 + 34, text, "AB", 15.5, "ink", MAIN, 23, delay=0.2 + i * 0.08)
    return s


def stack(theme):
    size, gap, rowh = 13, 22, 36
    placed, y = [], 0
    for lab, items in STACK:
        x, ly, row = 0.0, 0, []
        for it in items:
            w = tw(it, "PM", size)
            if x + w > MAIN:
                x, ly = 0.0, ly + 20
            row.append((it, x, ly))
            x += w + gap
        placed.append((lab, row, y))
        y += rowh + ly
    s = Svg(W, y, "Stack. " + " ".join(f"{k.title()}: {', '.join(v)}." for k, v in STACK), theme)
    for i, (lab, row, y0) in enumerate(placed):
        s.rule(0, y0, W, "rule", 1, i * 0.07)
        s.text(0, y0 + 25, lab, "PM", 10.5, "muted", spacing=1.0, delay=0.1 + i * 0.07)
        for j, (it, x, ly) in enumerate(row):
            s.text(M + x, y0 + 25 + ly, it, "PM", size, "ink", delay=0.15 + i * 0.07 + j * 0.02)
            if j < len(row) - 1 and row[j + 1][2] == ly:
                s.rect(M + x + tw(it, "PM", size) + gap / 2 - 1.5, y0 + 21 + ly, 3, 3, "rule")
    return s


def closer(theme):
    big = CLOSER[1]
    size = 100.0
    avail = W - 96
    size = round(size * avail / tw(big, "AD", size, -1), 1)
    H = int(150 + CAP * size * 0.0 + size * CAP)
    base = 96 + CAP * size
    s = Svg(W, H - 40, " ".join(CLOSER), theme)
    s.rect(0, 22, W, 6, "ink", "rule", 0.0)
    s.text(0, 66, CLOSER[0], "AB", 16, "muted", delay=0.2)
    s.text(-3, base - 8, big, "AD", size, "ink", spacing=-1, delay=0.4)
    w = tw(big, "AD", size, -1)
    s.arrow(w + 34, base - 8 - CAP * size + 26, 40, "sig", 6, delay=1.0)
    return s


# ═════════════════════════════ BUILD ═════════════════════════════════════════
def img(name, width, alt):
    p = pct(width)
    return (f'<img src="./assets/{name}.light.svg#gh-light-mode-only" width="{p}%" alt="{escape(alt)}">'
            f'<img src="./assets/{name}.dark.svg#gh-dark-mode-only" width="{p}%" alt="{escape(alt)}">')


def link(href, name, width, alt):
    return f'<a href="{href}">{img(name, width, alt)}</a>'


def build():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    blocks = {}

    def reg(name, fn, *a):
        blocks[name] = lambda theme: fn(theme, *a)

    reg("hero", hero)
    for kind, lab, _, filled in CONTACT:
        reg(f"contact-{kind}", contact, lab, kind, filled)
    reg("h-work", header, "Findings", WORK_NOTE)
    for i, p in enumerate(WORK):
        reg(f"work-{p['key']}-m", work_margin, p, i == 0)
        reg(f"work-{p['key']}-b", work_main, p, i == 0)
    reg("h-also", header, "Also built", None, False)
    for a in ALSO:
        reg(f"also-{a['key']}", also_row, a)
    reg("h-record", header, "Record")
    reg("record", record)
    reg("h-stack", header, "Stack")
    reg("stack", stack)
    reg("closer", closer)

    sizes = {}
    for name, fn in blocks.items():
        for theme in THEMES:
            svg = fn(theme)
            out = svg.render()
            (OUT / f"{name}.{theme}.svg").write_text(out, encoding="utf-8")
            sizes[name] = (svg.w, svg.h, len(out))
    for name, (w, h, n) in sizes.items():
        print(f"{name:24s} {w:4d}x{h:<4d} {n/1024:5.1f} KB")

    # ── README (generated: edit CONTENT above, not the output) ───────────────
    L = ["<!-- Generated by scripts/build_assets.py. Edit the CONTENT block there, not this file. -->", ""]
    hero_alt = f"{NAME}. {THESIS_TEXT} " + " ".join(f"{a}: {b}." for a, b, _ in FIELDS)
    L += ["<p>", img("hero", W, hero_alt), "<br>"]
    L.append("".join(link(h, f"contact-{k}", sizes[f"contact-{k}"][0], lbl) for k, lbl, h, _ in CONTACT))
    L += ["</p>", ""]
    L += ["<p>", img("h-work", W, "Findings"), "<br>"]
    rows = [
        link(p["repo"], f"work-{p['key']}-m", M, f"{p['title']}: source on GitHub")
        + link(p["live"], f"work-{p['key']}-b", MAIN, f"{p['title']}. {p['finding']} {p['method']}")
        for p in WORK
    ]
    L.append("<br>\n".join(rows))
    L += ["</p>", ""]
    L += ["<p>", img("h-also", W, "Also built"), "<br>"]
    rows = [link(a["url"], f"also-{a['key']}", W, f"{a['name']}: {a['desc']} ({', '.join(a['tags'])})") for a in ALSO]
    L.append("<br>\n".join(rows))
    L += ["</p>", ""]
    L += ["<p>", img("h-record", W, "Record"), "<br>",
          img("record", W, "Record. " + " ".join(f"{a}: {b}" for a, b in RECORD)), "</p>", ""]
    L += ["<p>", img("h-stack", W, "Stack"), "<br>",
          img("stack", W, "Stack. " + " ".join(f"{k.title()}: {', '.join(v)}." for k, v in STACK)), "</p>", ""]
    L += ["<p>", link(LINKEDIN, "closer", W, " ".join(CLOSER)), "</p>", ""]
    (ROOT / "README.md").write_text("\n".join(L), encoding="utf-8")
    print("README.md written")


if __name__ == "__main__":
    build()
