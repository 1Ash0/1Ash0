#!/usr/bin/env python3
"""Build the profile page: SVG panels in assets/ and README.md itself.

Concept: an instrument cluster. Each block is a glass display panel, the same
object on GitHub light and dark, so nothing has to swap with the theme. The
three findings are read on gauges drawn from the real numbers, and each needle
ends in its red zone, because each finding is where something broke. The
finding cards show the live demos themselves (screenshots in scripts/shots/).

Type: Hubot Sans Expanded Bold (readouts, names) and Mona Sans (text), both by
GitHub, OFL. Colour: white readings on graphite glass; red only for the failure
zone of a reading; green for the true value and for "open".

Motion: only the gauges, once, on load. prefers-reduced-motion gets the final
frame.

Edit CONTENT, then:   python3 scripts/build_assets.py   (needs fonttools, pillow)
Screenshots: replace scripts/shots/<key>.png (about 800 px wide, 16:10).
Logos: Simple Icons (CC0), paths vendored in scripts/icons.json.
"""
import base64
import io
import json
import math
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
FONTS, SHOTS, OUT = HERE / "fonts", HERE / "shots", ROOT / "assets"
ICONS = json.loads((HERE / "icons.json").read_text())

# ═════════════════════════════ CONTENT ═══════════════════════════════════════
NAME = "Asmit Shaw"
THESIS = ("I build systems.", "Then I find where they break.")
BYLINE = "IIIT Hyderabad, B.Tech + M.S. by Research in CSE"
STATUS = "Open to summer 2027 research and internships"

LINKEDIN = "https://www.linkedin.com/in/asmit-shaw-6a09a2315"
EMAIL = "asmit.shaw@research.iiit.ac.in"

WORK = [
    dict(
        key="assay", title="assay", kind="Telemetry you can verify",
        live="https://1ash0.github.io/assay/", repo="https://github.com/1Ash0/assay",
        claim="Summing per-line usage overcounts a Claude Code session’s output tokens 3.8×.",
        method="Rebuilding requests from the log alone matched 0 of 2,049. With stored blobs, 99.7%. No model sits in any verdict.",
        tech=["TypeScript", "OpenTelemetry"],
    ),
    dict(
        key="surfacelab", title="surfacelab", kind="Tool choice under MCP",
        live="https://1ash0.github.io/surfacelab/", repo="https://github.com/1Ash0/surfacelab",
        claim="With real MCP servers loaded together, gpt-oss picks the right tool 77% of the time.",
        method="Misses land on tools whose descriptions read alike. 12 preregistered experiments, 3 models, 396 calls, 82 tools.",
        tech=["Python", "Three.js", "Docker"],
    ),
    dict(
        key="canary", title="Canary", kind="Context compaction",
        live="https://canary-brown.vercel.app", repo="https://github.com/1Ash0/canary",
        claim="Head+tail compaction erased a rule planted in the agent’s context in all 27 runs.",
        method="Nothing in the output showed it was gone. 3 canaries, 4 policies, 27 seeds. Preregistered and replayable.",
        tech=["Python"],
    ),
]
ALSO = [
    dict(key="cpclone", name="cp-clone", url="https://github.com/1Ash0/cp-clone",
         desc="Compute cluster in C with live job migration", lang="C"),
    dict(key="nexora", name="Nexora", url="https://github.com/1Ash0/Nexora",
         desc="Five-agent LangGraph deep-research pipeline", lang="Python"),
    dict(key="chunkscope", name="ChunkScope", url="https://github.com/1Ash0/chunkscope",
         desc="See what chunking does to RAG retrieval", lang="TypeScript"),
]
RECORD = [
    ("Education", "IIIT Hyderabad, B.Tech + M.S. by Research in CSE, via LEEE 2026 lateral entry. Before that, IIIT Naya Raipur, 9.44 CGPA."),
    ("Research", "Paper at FMFP 2026 on ML for hydrokinetic turbines, IIT Roorkee SPARK, with Prof. Chandra Shekhar Pant."),
    ("Industry", "Research intern, Samsung R&D Bangalore, Design Automation Lab. Business analyst intern, RootVestors."),
    ("Leadership", "President of E-Cell IIIT Naya Raipur. E-Summit 2026 drew 1,700+ registrations."),
    ("Honours", "Reliance Foundation Scholar. Three-time national hackathon winner."),
]
TOOLBOX = [  # (group, [(label, simple-icons slug)])
    ("Languages", [("Python", "python"), ("C", "c"), ("TypeScript", "typescript"), ("JavaScript", "javascript")]),
    ("Agents", [("LangGraph", "langgraph"), ("MCP", "modelcontextprotocol"), ("OpenTelemetry", "opentelemetry")]),
    ("Data", [("PostgreSQL", "postgresql"), ("Qdrant", "qdrant"), ("Neo4j", "neo4j"), ("Redis", "redis")]),
    ("Web", [("Next.js", "nextdotjs"), ("React", "react"), ("FastAPI", "fastapi"), ("Three.js", "threedotjs")]),
    ("Ship", [("Linux", "linux"), ("Docker", "docker"), ("Git", "git"), ("Actions", "githubactions"), ("Vercel", "vercel"), ("Vitest", "vitest")]),
]
TOOLBOX_ALSO = "Also pgvector, Groq, Playwright, and xv6, where I rewrote the scheduler as an MLFQ."
FOOTER = ("Working on agent reliability, evals or telemetry?", "Write to me")

# ═════════════════════════════ DESIGN SYSTEM ═════════════════════════════════
W = 840
C = dict(
    glass_top="#1a1d22", glass_bot="#111317", bezel="#2b3038", sheen="#ffffff",
    ink="#f3f4f6", sub="#aab0b9", dim="#7a818b", tick="#40464f",
    red="#ff4a3d", green="#3ddc97", dark="#111317",
)
FAMILIES = {
    "HX": "hubot-expanded-bold.woff",
    "MR": "mona-regular.woff",
    "MM": "mona-medium.woff",
    "MS": "mona-semibold.woff",
}
_fonts = {k: TTFont(FONTS / v) for k, v in FAMILIES.items()}
CAP = 0.729
LANG_COLOR = {"C": "#555555", "Python": "#3572A5", "TypeScript": "#3178c6"}   # GitHub linguist


def tw(s, fam, size):
    f = _fonts[fam]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in s) / upm * size


def wrap(s, fam, size, maxw):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = f"{cur} {word}".strip()
        if tw(trial, fam, size) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def fit(s, fam, size, maxw):
    """Largest size <= size at which s fits in maxw."""
    return min(size, round(size * maxw / tw(s, fam, size), 1))


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.body, self.defs, self.css = [], [], []
        self.used = {k: set() for k in FAMILIES}
        self._id = 0

    def uid(self, p):
        self._id += 1
        return f"{p}{self._id}"

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, fam, size, color, anchor="start"):
        cmap = _fonts[fam].getBestCmap()
        missing = [ch for ch in s if ord(ch) not in cmap]
        assert not missing, f"{fam} lacks {missing} in {s!r}"
        self.used[fam].update(s)
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" '
                 f'fill="{C.get(color, color)}" text-anchor="{anchor}">{escape(s)}</text>')

    def para(self, x, y, s, fam, size, color, maxw, lh):
        lines = wrap(s, fam, size, maxw)
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, fam, size, color)
        return len(lines)

    def panel(self, x, y, w, h, r=22):
        """Glass display: graphite gradient, a bezel, and a sheen along the top edge."""
        g = self.uid("g")
        self.defs.append(f'<linearGradient id="{g}" x1="0" y1="0" x2="0" y2="1">'
                         f'<stop offset="0" stop-color="{C["glass_top"]}"/><stop offset="1" stop-color="{C["glass_bot"]}"/></linearGradient>')
        self.add(f'<rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="{r}" fill="url(#{g})" stroke="{C["bezel"]}"/>')
        self.add(f'<path d="M{x+r} {y+1.5}H{x+w-r}" stroke="{C["sheen"]}" stroke-opacity=".09"/>')

    def pill(self, x, y, label, size=18, h=44):
        w = tw(label, "MS", size) + 46
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{C["ink"]}"/>')
        self.text(x + 23, y + h / 2 + CAP * size / 2, label, "MS", size, "dark")
        return w

    def clip(self, x, y, w, h, r):
        c = self.uid("c")
        self.defs.append(f'<clipPath id="{c}"><rect x="{x}" y="{y}" width="{w}" height="{h:.1f}" rx="{r}"/></clipPath>')
        return c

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
            f'<defs>{"".join(self.defs)}</defs>'
            f'<style>{self.font_css()}text{{font-kerning:normal}}{"".join(self.css)}</style>{"".join(self.body)}</svg>'
        )


def jpeg_uri(path, width):
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, optimize=True, progressive=True)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}", im.size


# ═════════════════════════════ BLOCKS ════════════════════════════════════════
def hero():
    pad = 44
    name_size = fit(NAME, "HX", 150, W - 2 * pad)
    y_name = pad + 6 + CAP * name_size
    y_t1 = y_name + 70
    y_t2 = y_t1 + 46
    y_rule = y_t2 + 40
    y_b1 = y_rule + 46
    y_b2 = y_b1 + 38
    H = int(y_b2 + 40)
    s = Svg(W, H, f"{NAME}. {THESIS[0]} {THESIS[1]} {BYLINE}. {STATUS}.")
    s.panel(0, 0, W, H, 26)
    s.text(pad - 3, y_name, NAME, "HX", name_size, "ink")
    s.text(pad, y_t1, THESIS[0], "MM", 36, "sub")
    s.text(pad, y_t2, THESIS[1], "MM", 36, "ink")
    s.add(f'<path d="M{pad} {y_rule}H{W-pad}" stroke="{C["bezel"]}"/>')
    s.text(pad, y_b1, BYLINE, "MR", 24, "sub")
    s.add(f'<circle cx="{pad+7}" cy="{y_b2-8}" r="6.5" fill="{C["green"]}"/>')
    s.add(f'<circle cx="{pad+7}" cy="{y_b2-8}" r="11.5" fill="none" stroke="{C["green"]}" stroke-opacity=".35"/>')
    s.text(pad + 28, y_b2, STATUS, "MR", 24, "ink")
    return s


def button(label, filled):
    size, bh = 20, 48
    bw = tw(label, "MS", size) + 52
    s = Svg(round(bw) + 12, bh, label)
    if filled:
        s.add(f'<rect x=".5" y=".5" width="{bw-1:.1f}" height="{bh-1}" rx="{bh/2}" fill="{C["ink"]}" stroke="{C["bezel"]}"/>')
        s.text(26, bh / 2 + CAP * size / 2, label, "MS", size, "dark")
    else:
        s.panel(0, 0, bw, bh, bh / 2)
        s.text(26, bh / 2 + CAP * size / 2, label, "MS", size, "ink")
    return s


# ── gauges ──────────────────────────────────────────────────────────────────
DW, DH, GAP = 272, 300, 12                   # dial card, gap between cards
SWEEP = 120                                  # degrees either side of top


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def arc(cx, cy, r, d0, d1):
    x0, y0 = polar(cx, cy, r, d0)
    x1, y1 = polar(cx, cy, r, d1)
    large = 1 if (d1 - d0) > 180 else 0
    return f"M{x0:.2f} {y0:.2f}A{r} {r} 0 {large} 1 {x1:.2f} {y1:.2f}"


MOTION = ("@media (prefers-reduced-motion:no-preference){"
          ".fill{animation:fill 1.1s cubic-bezier(.25,.8,.25,1) both}"
          ".led{animation:led .22s ease-out both}}"
          "@keyframes fill{from{stroke-dashoffset:var(--l)}to{stroke-dashoffset:0}}"
          "@keyframes led{from{opacity:.1}to{opacity:1}}")


def dial(p, slot, spec):
    """One gauge. The three images are each a third of the row; slot decides where
    the card sits inside its image so the cards line up with the panels around them."""
    iw = W / 3
    ox = slot * (DW + GAP) - slot * iw
    s = Svg(round(iw), DH, spec["alt"])
    s.panel(ox, 0, DW, DH, 22)
    cx, cy, r = ox + DW / 2, 152, 96
    vmin, vmax = spec["range"]
    ang = lambda v: -SWEEP + 2 * SWEEP * (v - vmin) / (vmax - vmin)
    gl = s.uid("r")
    s.defs.append(f'<radialGradient id="{gl}" cx="{cx}" cy="{cy}" r="{r+24}" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="#ffffff" stop-opacity=".055"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r+24}" fill="url(#{gl})"/>')
    s.add(f'<path d="{arc(cx, cy, r + 6, -SWEEP, SWEEP)}" fill="none" stroke="{C["tick"]}" stroke-width="4"/>')
    if spec.get("leds"):
        n = spec["leds"]
        for i in range(n):
            a0 = -SWEEP + 2 * SWEEP * i / n + 1.5
            a1 = -SWEEP + 2 * SWEEP * (i + 1) / n - 1.5
            s.add(f'<path class="led" style="animation-delay:{0.35 + i * 0.05:.2f}s" d="{arc(cx, cy, r - 9, a0, a1)}" '
                  f'fill="none" stroke="{C["red"]}" stroke-width="13"/>')
    else:
        minor, major = spec["ticks"]
        n = round((vmax - vmin) / minor)
        for i in range(n + 1):
            v = vmin + i * minor
            a = ang(v)
            is_major = abs((v - vmin) / major - round((v - vmin) / major)) < 1e-6
            x0, y0 = polar(cx, cy, r, a)
            x1, y1 = polar(cx, cy, r - (12 if is_major else 6), a)
            col = C["sub"] if is_major else C["tick"]
            s.add(f'<path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}" stroke="{col}" stroke-width="{2 if is_major else 1.4}"/>')
            if is_major:
                lx, ly = polar(cx, cy, r - 27, a)
                s.text(lx, ly + 5, spec["fmt"](v), "MR", 14, "dim", anchor="middle")
        for k, (v0, v1, col) in enumerate(spec["fill"]):
            d = arc(cx, cy, r + 6, ang(v0), ang(v1))
            L = math.radians(ang(v1) - ang(v0)) * (r + 6)
            s.add(f'<path class="fill" d="{d}" fill="none" stroke="{C[col]}" stroke-width="4" '
                  f'style="--l:{L:.1f};stroke-dasharray:{L:.1f};animation-delay:{0.3 + k * 0.5:.2f}s"/>')
    if spec.get("marker") is not None:
        a = ang(spec["marker"])
        x0, y0 = polar(cx, cy, r + 13, a)
        x1, y1 = polar(cx, cy, r - 1, a)
        s.add(f'<path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}" stroke="{C["green"]}" stroke-width="3" stroke-linecap="round"/>')
        tx, ty = polar(cx, cy, r + 27, a)
        s.text(tx - 6, ty + 2, "true", "MS", 14, "green", anchor="middle")
    final = ang(spec["needle"])
    nl = r - 13
    needle = (f'<path d="M{cx-3.4:.1f} {cy+16}L{cx-1.1:.1f} {cy-nl}L{cx+1.1:.1f} {cy-nl}L{cx+3.4:.1f} {cy+16}Z" fill="{C["ink"]}"/>'
              f'<path d="M{cx-1.1:.1f} {cy-nl}L{cx+1.1:.1f} {cy-nl}L{cx+2:.1f} {cy-nl+28}L{cx-2:.1f} {cy-nl+28}Z" fill="{C["red"]}"/>')
    s.css.append(f".n{{transform-box:view-box;transform-origin:{cx:.1f}px {cy}px;transform:rotate({final:.2f}deg)}}"
                 f"@media (prefers-reduced-motion:no-preference){{.n{{animation:sweep 1.8s cubic-bezier(.3,.7,.25,1) .25s both}}}}"
                 f"@keyframes sweep{{0%{{transform:rotate({-SWEEP}deg)}}60%{{transform:rotate({final+5:.2f}deg)}}"
                 f"80%{{transform:rotate({final-1.8:.2f}deg)}}100%{{transform:rotate({final:.2f}deg)}}}}")
    s.add(f'<g class="n">{needle}</g>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="11" fill="{C["glass_bot"]}" stroke="{C["sub"]}" stroke-width="2"/>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="3" fill="{C["ink"]}"/>')
    rs = fit(spec["read"], "HX", 46, 150)
    s.text(cx, cy + 84, spec["read"], "HX", rs, spec["read_col"], anchor="middle")
    s.text(cx, cy + 116, spec["read_label"], "MM", 17, "sub", anchor="middle")
    s.text(ox + 22, 36, p["title"], "HX", 16, "ink")
    s.css.append(MOTION)
    return s


DIALS = {
    "assay": dict(
        range=(0, 24000), ticks=(1000, 5000), fmt=lambda v: "0" if v == 0 else f"{int(v/1000)}k",
        fill=[(0, 5320, "green"), (5320, 20195, "red")], marker=5320,
        needle=20195, read="3.8×", read_col="red", read_label="tokens overcounted",
        alt="assay gauge: summed usage reads 20,195 output tokens against a true count of 5,320, a 3.8 times overcount."),
    "surfacelab": dict(
        range=(0, 100), ticks=(5, 25), fmt=lambda v: f"{int(v)}",
        fill=[(0, 77, "ink"), (77, 100, "red")], needle=77, read="77%", read_col="ink",
        read_label="right tool picked",
        alt="surfacelab gauge: gpt-oss picked the right tool 77 percent of the time. The other 23 percent is the red zone."),
    "canary": dict(
        range=(0, 27), leds=27, needle=27, read="27/27", read_col="red",
        read_label="runs lost the rule",
        alt="Canary gauge: 27 lights, one per run, all red. The planted rule was lost in 27 of 27 runs."),
}


# ── finding card ────────────────────────────────────────────────────────────
def finding(p):
    H, pad, colw = 432, 40, 384
    shot_x, shot_w = 452, 520                 # screenshot bleeds off the right and bottom edges
    s = Svg(W, H, f"{p['title']}, {p['kind']}. {p['claim']} {p['method']} Built with {', '.join(p['tech'])}. Opens the live demo.")
    s.panel(0, 0, W, H, 24)
    y = pad + CAP * 34
    s.text(pad, y, p["title"], "HX", 34, "ink")
    s.text(pad, y + 36, p["kind"], "MM", 19, "dim")
    n = s.para(pad, y + 90, p["claim"], "MM", 25, "ink", colw, 33)
    assert n <= 3, f"{p['key']} claim wraps to {n}"
    my = y + 90 + (n - 1) * 33 + 40
    m = s.para(pad, my, p["method"], "MR", 18, "sub", colw, 26)
    assert m <= 3, f"{p['key']} method wraps to {m}"
    ch = 44
    cy0 = H - pad - ch
    assert my + (m - 1) * 26 + 22 < cy0, f"{p['key']} text runs into the button"
    s.pill(pad, cy0, "Open the live demo", 18, ch)
    uri, (iw, ih) = jpeg_uri(SHOTS / f"{p['key']}.png", 800)
    sh = shot_w * ih / iw
    shot_y = H + 22 - sh
    card = s.clip(0, 0, W, H, 24)
    inner = s.clip(shot_x, shot_y, shot_w, sh, 12)
    s.add(f'<g clip-path="url(#{card})">'
          f'<rect x="{shot_x-1}" y="{shot_y-1}" width="{shot_w+2}" height="{sh+2:.1f}" rx="13" fill="{C["bezel"]}"/>'
          f'<g clip-path="url(#{inner})"><image href="{uri}" x="{shot_x}" y="{shot_y}" width="{shot_w}" height="{sh:.1f}"/></g></g>')
    tx = shot_x
    for t in p["tech"]:
        s.text(tx, shot_y - 20, t, "MM", 15, "dim")
        tx += tw(t, "MM", 15) + 20
    return s


def also(a):
    H = 104
    s = Svg(W, H, f"{a['name']}: {a['desc']}. {a['lang']}. Opens the repository.")
    s.panel(0, 0, W, H - 8, 18)
    y = (H - 8) / 2 + CAP * 24 / 2
    s.text(36, y, a["name"], "HX", 24, "ink")
    s.text(250, y - 1, a["desc"], "MR", 20, "sub")
    assert 250 + tw(a["desc"], "MR", 20) < W - 36 - tw(a["lang"], "MM", 18) - 44, f"{a['name']} desc too long"
    s.text(W - 36, y - 1, a["lang"], "MM", 18, "sub", anchor="end")
    s.add(f'<circle cx="{W - 36 - tw(a["lang"], "MM", 18) - 14:.1f}" cy="{y - 7:.1f}" r="6" fill="{LANG_COLOR[a["lang"]]}"/>')
    return s


def record():
    pad, lx = 40, 208
    colw = W - lx - pad
    rows, y = [], pad + 74
    for label, text in RECORD:
        n = len(wrap(text, "MR", 21, colw))
        rows.append((label, text, y, n))
        y += (n - 1) * 30 + 56
    H = int(y - 56 + 30 + pad - 6)
    s = Svg(W, H, "Record. " + " ".join(f"{a}: {b}" for a, b in RECORD))
    s.panel(0, 0, W, H, 24)
    s.text(pad, pad + CAP * 22, "Record", "HX", 22, "ink")
    for i, (label, text, y0, n) in enumerate(rows):
        if i:
            s.add(f'<path d="M{pad} {y0-31}H{W-pad}" stroke="{C["bezel"]}"/>')
        s.text(pad, y0, label, "MM", 18, "dim")
        s.para(lx, y0, text, "MR", 21, "ink", colw, 30)
    return s


def toolbox():
    pad, lx, cell, rowh = 40, 208, 96, 88
    H = pad + 66 + len(TOOLBOX) * rowh + 24 + pad - 8
    s = Svg(W, H, "Toolbox. " + " ".join(f"{g}: {', '.join(t for t, _ in items)}." for g, items in TOOLBOX) + " " + TOOLBOX_ALSO)
    s.panel(0, 0, W, H, 24)
    s.text(pad, pad + CAP * 22, "Toolbox", "HX", 22, "ink")
    y = pad + 62
    for gi, (group, items) in enumerate(TOOLBOX):
        if gi:
            s.add(f'<path d="M{pad} {y-12}H{W-pad}" stroke="{C["bezel"]}"/>')
        s.text(pad, y + 36, group, "MM", 18, "dim")
        for i, (label, slug) in enumerate(items):
            x = lx + i * cell
            s.add(f'<path transform="translate({x + (cell - 30) / 2:.1f} {y + 6}) scale({30/24:.4f})" d="{ICONS[slug]}" fill="{C["ink"]}"/>')
            s.text(x + cell / 2, y + 60, label, "MR", 14, "sub", anchor="middle")
        assert lx + len(items) * cell <= W - pad + 20, group
        y += rowh
    s.text(pad, y + 18, TOOLBOX_ALSO, "MR", 17, "dim")
    return s


def footer():
    H, pad = 180, 40
    s = Svg(W, H, f"{FOOTER[0]} {FOOTER[1]}: {EMAIL}")
    s.panel(0, 0, W, H, 24)
    s.text(pad, pad + CAP * 28, FOOTER[0], "MM", 28, "ink")
    bw = tw(FOOTER[1], "MS", 19) + 46
    es = fit(EMAIL, "HX", 24, W - 2 * pad - bw - 30)
    s.text(pad, H - pad - 12, EMAIL, "HX", es, "sub")
    s.pill(W - pad - bw, H - pad - 46, FOOTER[1], 19, 46)
    return s


# ═════════════════════════════ BUILD ═════════════════════════════════════════
def img(name, alt, width):
    return f'<img src="./assets/{name}.svg" width="{width}" alt="{escape(alt)}">'


def link(href, name, alt, width="100%"):
    return f'<a href="{href}">{img(name, alt, width)}</a>'


def build():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    meta = {}

    def save(name, svg):
        out = svg.render()
        (OUT / f"{name}.svg").write_text(out, encoding="utf-8")
        meta[name] = (svg.w, svg.h, svg.title, len(out))

    save("hero", hero())
    save("button-email", button("Email", True))
    save("button-linkedin", button("LinkedIn", False))
    for i, p in enumerate(WORK):
        save(f"gauge-{p['key']}", dial(p, i, DIALS[p["key"]]))
        save(f"finding-{p['key']}", finding(p))
    for a in ALSO:
        save(f"also-{a['key']}", also(a))
    save("record", record())
    save("toolbox", toolbox())
    save("footer", footer())
    for name, (w, h, _, n) in meta.items():
        print(f"{name:22s} {w:4d}x{h:<4d} {n/1024:6.1f} KB")

    t = lambda n: meta[n][2]
    L = ["<!-- Generated by scripts/build_assets.py. Edit the CONTENT block there, not this file. -->", ""]
    L += ["<p>", link(LINKEDIN, "hero", t("hero")), "</p>", ""]
    L += ["<p>", link(f"mailto:{EMAIL}", "button-email", "Email", meta["button-email"][0])
          + link(LINKEDIN, "button-linkedin", "LinkedIn", meta["button-linkedin"][0]), "</p>", ""]
    gw = f"{100/3:.2f}%"
    L += ["<p>", "".join(link(p["live"], f"gauge-{p['key']}", t(f"gauge-{p['key']}"), gw) for p in WORK), "</p>", ""]
    for p in WORK:
        L += ["<p>", link(p["live"], f"finding-{p['key']}", t(f"finding-{p['key']}")), "</p>", ""]
        L += [f'<p align="right"><a href="{p["repo"]}">Source for {p["title"]}</a></p>', ""]
    L += ["<p>", "<br>\n".join(link(a["url"], f"also-{a['key']}", t(f"also-{a['key']}")) for a in ALSO), "</p>", ""]
    L += ["<p>", img("record", t("record"), "100%"), "</p>", ""]
    L += ["<p>", img("toolbox", t("toolbox"), "100%"), "</p>", ""]
    L += ["<p>", link(f"mailto:{EMAIL}", "footer", t("footer")), "</p>", ""]
    (ROOT / "README.md").write_text("\n".join(L), encoding="utf-8")
    print("README.md written")


if __name__ == "__main__":
    build()
