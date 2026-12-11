#!/usr/bin/env python3
"""Build the profile page: SVG blocks in assets/ and README.md itself.

Design: a typeset research page, not a dashboard. Serif for statements, mono
for labels, hairline rules, a hanging left margin for index/tags/links, one
accent for "held" (teal) and one for "broke" (vermilion).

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
import random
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
THESIS = ("I build systems.", "Then I find where they ", "break", ".")
THESIS_TEXT = "I build systems. " + "".join(THESIS[1:])
STATUS = "OPEN TO SUMMER 2027 RESEARCH + INTERNSHIPS"
CREDENTIAL = "B.Tech + M.S. by Research · CSE · IIIT Hyderabad"
FOCUS = ["Agent reliability", "Evals", "Telemetry you can verify", "Calibrated uncertainty"]

LINKEDIN = "https://www.linkedin.com/in/asmit-shaw-6a09a2315"
EMAIL = "asmit.shaw@research.iiit.ac.in"
CONTACT = [
    ("linkedin", "LinkedIn", LINKEDIN),
    ("email", EMAIL, f"mailto:{EMAIL}"),
    ("assay", "assay, live", "https://1ash0.github.io/assay/"),
]

WORK_NOTE = "Findings from my own runs. Limitations are in each repo."
WORK = [
    dict(
        key="assay", idx="01", cat="TELEMETRY", title="assay",
        live="https://1ash0.github.io/assay/", repo="https://github.com/1Ash0/assay",
        finding="Summing the usage on every line of one Claude Code session gave 20,195 output tokens. Counted once per message: 5,320.",
        method="Rebuilding requests from the log alone matched 0\u00a0of\u00a02,049. With stored blobs: 99.7%. No model in any verdict.",
        tags=["TypeScript", "OpenTelemetry", "14 checks"],
    ),
    dict(
        key="surfacelab", idx="02", cat="TOOL CHOICE", title="surfacelab",
        live="https://1ash0.github.io/surfacelab/", repo="https://github.com/1Ash0/surfacelab",
        finding="On real MCP servers loaded together, gpt-oss found the only right tool 77% of the time. Its misses landed on tools whose descriptions read alike.",
        method="12\u00a0preregistered\u00a0experiments · 3\u00a0models · 396\u00a0calls · 82\u00a0tools from 11\u00a0servers",
        tags=["Python", "Three.js", "Docker"],
    ),
    dict(
        key="canary", idx="03", cat="COMPACTION", title="Canary",
        live="https://canary-brown.vercel.app", repo="https://github.com/1Ash0/canary",
        finding="A channel rule planted in an agent's context was lost in 27\u00a0of\u00a027 runs under head+tail compaction. Nothing in the output showed it was gone.",
        method="3\u00a0canaries × 4\u00a0policies × 27\u00a0seeds. Preregistered, every run replayable.",
        tags=["Python", "replayable"],
    ),
]
ALSO = [
    dict(key="cpclone", cat="SYSTEMS", name="cp-clone", url="https://github.com/1Ash0/cp-clone",
         desc="Compute cluster in C: scheduler, resource-limited workers, live job migration.",
         tags=["C", "TCP", "Shell"], note=None),
    dict(key="nexora", cat="AGENTS", name="Nexora", url="https://github.com/1Ash0/Nexora",
         desc="Five-agent LangGraph pipeline. Deep research in under 3 minutes.",
         tags=["LangGraph", "Qdrant", "Redis"], note="being upgraded"),
    dict(key="chunkscope", cat="RAG", name="ChunkScope", url="https://github.com/1Ash0/chunkscope",
         desc="See how chunking and retrieval choices change what the model receives.",
         tags=["Next.js", "FastAPI", "Three.js"], note="being upgraded"),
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
CLOSER = ("Working on agent reliability, evals or telemetry?", "Let’s compare notes")

# ═════════════════════════════ DESIGN SYSTEM ═════════════════════════════════
W, M = 800, 128            # page width, hanging-margin width (design units)
MAIN = W - M
THEMES = {
    "light": dict(ink="#1C1A16", soft="#46423A", muted="#6E695D", rule="#D9D4C7", teal="#0E6B61", red="#C4381B"),
    "dark":  dict(ink="#EDE8DC", soft="#C2BCAD", muted="#8E897C", rule="#2E3238", teal="#4FC8B6", red="#FF6F50"),
}
FAMILIES = {
    "NRL": "newsreader-latin-300-normal.woff",
    "NR": "newsreader-latin-400-normal.woff",
    "NRM": "newsreader-latin-500-normal.woff",
    "NRI": "newsreader-latin-400-italic.woff",
    "NRLI": "newsreader-latin-300-italic.woff",
    "PM": "ibm-plex-mono-latin-400-normal.woff",
    "PMB": "ibm-plex-mono-latin-600-normal.woff",
}
_fonts = {k: TTFont(FONTS / v) for k, v in FAMILIES.items()}


NB = "\u00a0"   # keeps "0 of 2,049" together when wrapping; rendered as a normal space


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
.up{animation:up .9s cubic-bezier(.2,.7,.2,1) both}
.fade{animation:fade 1s ease both}
.rule{transform-origin:left center;animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both}
.pop{transform-origin:center;animation:pop .35s cubic-bezier(.3,1.5,.5,1) both}
.bar{transform-origin:left center;animation:grow 1s cubic-bezier(.2,.7,.2,1) both}
.draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:draw 1s cubic-bezier(.5,0,.2,1) forwards}
}
@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}}
@keyframes draw{to{stroke-dashoffset:0}}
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

    def rule(self, x, y, w, color="rule", sw=1, delay=0.0):
        self.add(f'<rect class="rule fb" x="{x}" y="{y}" width="{w:.1f}" height="{sw}" fill="{self.c(color)}" style="{dl(delay)}"/>')

    def arrow(self, x, y, size, color, delay=None):
        """Diagonal arrow drawn as a path: x,y is the arrow's centre."""
        h = size / 2
        d = f"M{x-h:.1f} {y+h:.1f}L{x+h:.1f} {y-h:.1f}M{x-h*.1:.1f} {y-h:.1f}H{x+h:.1f}V{y+h*.1:.1f}"
        p = (f'<path d="{d}" fill="none" stroke="{self.c(color)}" stroke-width="1.5" '
             f'stroke-linecap="round" stroke-linejoin="round"/>')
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
    H = 304
    s = Svg(W, H, f"{NAME}. {THESIS_TEXT} {CREDENTIAL}.", theme)
    s.rule(0, 0, W, "ink", 2, 0.0)
    s.add(f'<circle cx="4" cy="34" r="3.5" fill="{s.c("teal")}" class="fade" style="{dl(0.3)}"/>')
    s.text(16, 38, STATUS, "PM", 12, "soft", spacing=1.5, delay=0.3)
    s.text(W, 38, "HYDERABAD", "PM", 12, "muted", anchor="end", spacing=1.5, delay=0.3)

    s.text(-3, 148, NAME, "NR", 96, "ink", spacing=-3, delay=0.1)
    assert tw(NAME, "NR", 96, -3) < 500, "name collides with focus column"

    a, b, brk, dot = THESIS
    s.text(0, 206, a, "NRI", 36, "soft", delay=0.5)
    s.text(0, 250, b, "NRI", 36, "soft", delay=0.7)
    bx = tw(b, "NRI", 36)
    s.text(bx, 250, brk, "NRI", 36, "red", delay=0.7)
    bw = tw(brk, "NRI", 36)
    s.text(bx + bw, 250, dot, "NRI", 36, "red", delay=0.7)
    # a hairline fracture under "break": drawn once, jittered like a crack
    rnd, x = random.Random(11), bx
    d = f"M{x:.1f} 262"
    while x < bx + bw + 2:
        x += rnd.uniform(5, 11)
        d += f" L{x:.1f} {262 + rnd.uniform(-3.2, 3.2):.1f}"
    length = int(bw * 1.5 + 30)
    s.add(f'<path d="{d}" fill="none" stroke="{s.c("red")}" stroke-width="1.6" stroke-linecap="round" '
          f'stroke-linejoin="round" class="draw" style="--len:{length};{dl(1.5)}"/>')

    s.text(0, 288, CREDENTIAL, "PM", 13, "muted", spacing=0.2, delay=1.0)

    fx = 556
    s.text(fx, 90, "FOCUS", "PM", 11.5, "muted", spacing=1.8, delay=0.6)
    for i, item in enumerate(FOCUS):
        y = 122 + i * 30
        s.add(f'<rect x="{fx}" y="{y-6}" width="10" height="1.2" fill="{s.c("muted")}" class="fade" style="{dl(0.7+i*0.1)}"/>')
        s.text(fx + 22, y, item, "NR", 19, "ink", delay=0.7 + i * 0.1)
    s.rule(0, H - 1, W, "rule", 1, 0.6)
    return s


def contact(theme, label, kind):
    size, padr = 14, 30
    w = tw(label, "PM", size) + 8 + 11 + padr
    s = Svg(round(w), 46, label, theme)
    tx = tw(label, "PM", size)
    s.text(0, 28, label, "PM", size, "ink", delay=0.9 + 0.1 * ["linkedin", "email", "assay"].index(kind))
    s.rule(0, 34, tx, "teal", 1.5, 1.2)
    s.arrow(tx + 14, 22, 9, "teal", delay=1.1)
    return s


def header(theme, label, note=None, strong=True):
    s = Svg(W, 70, label, theme)
    s.rule(0, 30, W, "ink" if strong else "rule", 2 if strong else 1, 0.0)
    s.text(0, 58, label.upper(), "PM", 12, "ink", spacing=2, delay=0.15)
    if note:
        s.text(M, 59, note, "NRI", 16.5, "muted", delay=0.25)
    return s


ROW_H = 238


def work_margin(theme, p, first):
    s = Svg(M, ROW_H, f"{p['title']} on GitHub", theme)
    if not first:
        s.rule(0, 0, M, "rule", 1, 0.0)
    s.text(0, 62, p["idx"], "NRLI", 46, "muted", delay=0.2)
    s.text(0, 90, p["cat"], "PM", 11.5, "soft", spacing=1.4, delay=0.3)
    for i, t in enumerate(p["tags"]):
        s.text(0, 122 + i * 18, t, "PM", 12, "muted", delay=0.4 + i * 0.05)
    s.text(0, ROW_H - 26, "repo", "PM", 12.5, "ink", delay=0.6)
    s.rule(0, ROW_H - 19, tw("repo", "PM", 12.5), "teal", 1.5, 0.7)
    s.arrow(tw("repo", "PM", 12.5) + 12, ROW_H - 30, 8, "teal", delay=0.7)
    return s


CX, CW = 452, 220          # chart column inside the main block


def work_main(theme, p, first):
    s = Svg(MAIN, ROW_H, f"{p['title']}: {p['finding']} {p['method']}", theme)
    if not first:
        s.rule(0, 0, MAIN, "rule", 1, 0.0)
    s.text(0, 56, p["title"], "NRM", 32, "ink", delay=0.2)
    s.text(400 - 16, 54, "LIVE DEMO", "PM", 11.5, "teal", anchor="end", spacing=1.4, delay=0.5)
    s.arrow(400 - 5, 50, 8, "teal", delay=0.6)
    n = s.para(0, 96, p["finding"], "NR", 18, "ink", 400, 26, delay=0.35)
    assert n <= 3, f"{p['key']} finding wraps to {n} lines"
    my = 96 + n * 26 + 12
    m = s.para(0, my, p["method"], "PM", 12, "muted", 400, 18, delay=0.7)
    assert my + (m - 1) * 18 < ROW_H - 12, f"{p['key']} method overflows"
    CHARTS[p["key"]](s)
    return s


def chart_assay(s):
    s.text(CX, 40, "SUMMED OVER LOG LINES", "PM", 11, "muted", spacing=0.9, delay=0.5)
    s.add(f'<rect class="bar fb" x="{CX}" y="50" width="{CW}" height="14" fill="{s.c("red")}" style="{dl(0.7)}"/>')
    s.text(CX, 94, "20,195", "NRM", 30, "red", delay=0.9)
    s.text(CX + tw("20,195", "NRM", 30) + 8, 94, "output tokens", "PM", 11.5, "muted", delay=0.9)
    s.text(CX, 128, "COUNTED ONCE PER MESSAGE", "PM", 11, "muted", spacing=0.9, delay=1.1)
    s.add(f'<rect class="bar fb" x="{CX}" y="138" width="{CW*5320/20195:.1f}" height="14" fill="{s.c("teal")}" style="{dl(1.3)}"/>')
    s.text(CX, 182, "5,320", "NRM", 30, "teal", delay=1.5)
    s.text(CX + tw("5,320", "NRM", 30) + 16, 182, "3.8× overcount", "NRI", 17, "red", delay=1.7)


def chart_surfacelab(s):
    pitch, r = 11.5, 3.7
    for i in range(100):
        cx, cy = CX + (i % 10) * pitch + r, 44 + (i // 10) * pitch + r
        col = "teal" if i < 77 else "red"
        s.add(f'<circle class="pop fb" cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{s.c(col)}" style="{dl(0.5 + i*0.012)}"/>')
    tx = CX + 10 * pitch + 22
    s.text(tx, 82, "77%", "NRM", 36, "teal", delay=1.2)
    s.text(tx, 102, "right tool", "PM", 11.5, "muted", delay=1.2)
    s.text(tx, 142, "23%", "NRM", 36, "red", delay=1.4)
    s.text(tx, 162, "missed", "PM", 11.5, "muted", delay=1.4)
    s.text(CX, 186, "PER 100 REQUESTS, REAL SERVERS", "PM", 10.5, "muted", spacing=0.6, delay=1.5)


def chart_canary(s):
    size, pitch = 18, 24
    for i in range(27):
        x, y = CX + (i % 9) * pitch, 44 + (i // 9) * pitch
        s.add(f'<rect class="pop fb" x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{s.c("red")}" style="{dl(0.5 + i*0.03)}"/>')
    s.text(CX, 152, "27/27", "NRM", 40, "red", delay=1.4)
    s.text(CX + tw("27/27", "NRM", 40) + 14, 138, "runs lost", "PM", 11.5, "muted", delay=1.5)
    s.text(CX + tw("27/27", "NRM", 40) + 14, 154, "the rule", "PM", 11.5, "muted", delay=1.5)
    s.text(CX, 186, "HEAD+TAIL POLICY, 27 SEEDS", "PM", 10.5, "muted", spacing=0.6, delay=1.6)


CHARTS = {"assay": chart_assay, "surfacelab": chart_surfacelab, "canary": chart_canary}


def also_row(theme, a):
    H = 82
    s = Svg(W, H, f"{a['name']}: {a['desc']} ({', '.join(a['tags'])})", theme)
    s.rule(0, 0, W, "rule", 1, 0.0)
    s.text(0, 42, a["cat"], "PM", 11.5, "muted", spacing=1.4, delay=0.15)
    s.text(M, 44, a["name"], "NRM", 24, "ink", delay=0.2)
    if a["note"]:
        s.text(M, 64, a["note"], "NRI", 14, "muted", delay=0.3)
    n = s.para(282, 38, a["desc"], "NR", 16, "soft", 346, 22, delay=0.3)
    assert n <= 2, f"{a['name']} desc wraps to {n}"
    for i, t in enumerate(a["tags"]):
        s.text(650, 38 + i * 17, t, "PM", 12, "muted", delay=0.4 + i * 0.05)
    s.arrow(W - 6, 34, 9, "teal", delay=0.5)
    return s


def record(theme):
    layout, y = [], 0
    for label, text in RECORD:
        n = len(wrap(text, "NR", 16.5, MAIN))
        layout.append((label, text, y, n))
        y += n * 24 + 24
    s = Svg(W, y, "Record. " + " ".join(f"{a}: {b}" for a, b in RECORD), theme)
    for i, (label, text, y0, n) in enumerate(layout):
        s.rule(0, y0, W, "rule", 1, i * 0.08)
        s.text(0, y0 + 32, label, "PM", 11.5, "muted", spacing=1.4, delay=0.15 + i * 0.08)
        s.para(M, y0 + 33, text, "NR", 16.5, "ink", MAIN, 24, delay=0.2 + i * 0.08)
    return s


def stack(theme):
    size, gap, rowh = 13.5, 22, 34
    placed, y = [], 0
    for label, items in STACK:
        x, ly, row = 0.0, 0, []
        for it in items:
            w = tw(it, "PM", size)
            if x + w > MAIN:
                x, ly = 0.0, ly + 20
            row.append((it, x, ly))
            x += w + gap
        placed.append((label, row, y))
        y += rowh + ly
    s = Svg(W, y, "Stack. " + " ".join(f"{k.title()}: {', '.join(v)}." for k, v in STACK), theme)
    for i, (label, row, y0) in enumerate(placed):
        s.rule(0, y0, W, "rule", 1, i * 0.07)
        s.text(0, y0 + 24, label, "PM", 11, "muted", spacing=0.9, delay=0.1 + i * 0.07)
        for j, (it, x, ly) in enumerate(row):
            s.text(M + x, y0 + 24 + ly, it, "PM", size, "ink", delay=0.15 + i * 0.07 + j * 0.02)
            if j < len(row) - 1 and row[j + 1][2] == ly:
                s.add(f'<circle cx="{M + x + tw(it, "PM", size) + gap/2:.1f}" cy="{y0 + 20 + ly}" r="1.4" fill="{s.c("muted")}"/>')
    return s


def closer(theme):
    s = Svg(W, 112, " ".join(CLOSER), theme)
    s.rule(0, 20, W, "ink", 2, 0.0)
    s.text(0, 66, CLOSER[0], "NRI", 24, "soft", delay=0.2)
    s.text(0, 98, CLOSER[1], "NRM", 28, "ink", delay=0.4)
    w = tw(CLOSER[1], "NRM", 28)
    s.rule(0, 105, w, "teal", 1.5, 0.8)
    s.arrow(w + 18, 90, 11, "teal", delay=0.9)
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
    for kind, label, _ in CONTACT:
        reg(f"contact-{kind}", contact, label, kind)
    reg("h-work", header, "Selected work", WORK_NOTE)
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
    L += ["<p>", img("hero", W, f"{NAME}. {THESIS_TEXT} {CREDENTIAL}."), "<br>"]
    L.append("".join(link(h, f"contact-{k}", sizes[f"contact-{k}"][0], lbl) for k, lbl, h in CONTACT))
    L += ["</p>", ""]
    L += ["<p>", img("h-work", W, "Selected work"), "<br>"]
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
