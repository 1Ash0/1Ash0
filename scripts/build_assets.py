#!/usr/bin/env python3
"""Generate the animated SVG cards used by README.md into assets/.

GitHub strips scripts and styles from README HTML, but an SVG shown through
<img> keeps its own <style> (CSS keyframes) and can embed fonts as data URIs.
So all the visual work lives in these files; the README is just <img> + <a>.

Usage:   python3 scripts/build_assets.py            # animated (what ships)
         STATIC=1 python3 scripts/build_assets.py   # final frame, for screenshots

Fonts (scripts/fonts/*.woff, SIL OFL, from @fontsource) are subset per file to
only the glyphs that file uses, so each SVG stays a few KB.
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

# ── palette: ink + teal (held) + vermilion (broke) ───────────────────────────
BG, PANEL, BORDER = "#0D1117", "#121820", "#2A323D"
TEXT, SOFT, MUTED = "#E8EDF2", "#B4BEC9", "#7D8996"
TEAL, RED = "#35D3BC", "#FF6A4D"

# short family names keep the SVGs small; one @font-face per weight
FAMILIES = {
    "SG": "space-grotesk-latin-500-normal.woff",   # display 500
    "SGB": "space-grotesk-latin-700-normal.woff",  # display 700
    "JB": "jetbrains-mono-latin-400-normal.woff",  # mono 400
    "JBB": "jetbrains-mono-latin-600-normal.woff", # mono 600
}
_fonts = {k: TTFont(FONTS / v) for k, v in FAMILIES.items()}


def tw(s, fam, size, spacing=0.0):
    """Rendered width of s in px (exact: read from the font's hmtx)."""
    f = _fonts[fam]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in s) / upm * size + spacing * len(s)


def wrap(s, fam, size, maxw):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if tw(trial, fam, size) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.body, self.defs, self.used = [], [], {k: set() for k in FAMILIES}

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, fam, size, fill, anchor="start", spacing=0, cls="", style=""):
        self.used[fam].update(s)
        sp = f' letter-spacing="{spacing}"' if spacing else ""
        c = f' class="{cls}"' if cls else ""
        st = f' style="{style}"' if style else ""
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}"{sp}{c}{st}>{escape(s)}</text>'
        )

    def font_css(self):
        css = []
        for fam, chars in self.used.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern"]
            f = TTFont(FONTS / FAMILIES[fam])
            sub = subset.Subsetter(opts)
            sub.populate(unicodes=[ord(c) for c in chars | {" "}])
            sub.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff"
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            css.append(f"@font-face{{font-family:{fam};src:url(data:font/woff;base64,{b64})}}")
        return "".join(css)

    def render(self, extra_css=""):
        motion = "" if STATIC else MOTION_CSS
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.title)}">'
            f"<title>{escape(self.title)}</title>"
            f"<style>{self.font_css()}{BASE_CSS}{motion}{extra_css}</style>"
            f"<defs>{''.join(self.defs)}</defs>{''.join(self.body)}</svg>"
        )


BASE_CSS = "text{font-kerning:normal}.fb{transform-box:fill-box}"

# Everything animated is visible by default; motion is opt-in, so reduced-motion
# users (and screenshots) simply see the final frame.
MOTION_CSS = """
@media (prefers-reduced-motion:no-preference){
.rise{animation:rise .8s cubic-bezier(.2,.7,.2,1) both}
.fade{animation:fade .8s ease both}
.pop{transform-origin:center;animation:pop .45s cubic-bezier(.3,1.4,.5,1) both}
.grow{transform-origin:left center;animation:grow 1.1s cubic-bezier(.2,.7,.2,1) both}
.nudge{animation:nudge 2.6s ease-in-out infinite}
.blink{animation:blink 1.1s steps(1) infinite}
.pulse{animation:pulse 2.2s ease-in-out infinite}
.sweep{animation:sweep 7s cubic-bezier(.4,0,.2,1) infinite}
.draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:draw .9s ease forwards}
.wave{animation:wave 9s ease-in-out infinite}
.snap{animation:snap 9s ease-in-out infinite}
}
@keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pop{from{opacity:0;transform:scale(.8)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes nudge{0%,100%{transform:translate(0,0)}50%{transform:translate(2.5px,-2.5px)}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes sweep{0%,62%{transform:translateX(-340px)}100%{transform:translateX(1100px)}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes wave{0%,8%{opacity:.16}16%{opacity:.85}30%,100%{opacity:.34}}
@keyframes snap{0%,30%{fill:#35D3BC;opacity:.34}38%{fill:#35D3BC;opacity:.9}44%{fill:#FF6A4D;opacity:1}
 90%{fill:#FF6A4D;opacity:1}96%,100%{fill:#35D3BC;opacity:.34}}
"""


def d(s):  # animation-delay helper
    return f"animation-delay:{s:.2f}s"


def arrow(x, y, color, delay=0.0):
    """Small ↗ in a ring, drawn as paths (no glyph needed)."""
    return (
        f'<g transform="translate({x},{y})"><circle r="13" fill="none" stroke="{BORDER}"/>'
        f'<g class="nudge" style="{d(delay)}"><path d="M-4.5 4.5L4.5 -4.5M-1.5 -4.5H4.5V1.5" '
        f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g></g>'
    )


def panel(s, w, h, accent, uid, shine=True):
    """Card chrome: rounded panel, accent glow, hairline top edge, slow shine."""
    s.defs.append(
        f'<radialGradient id="g{uid}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate(0 0) scale({w*0.85} {h*0.7})">'
        f'<stop offset="0" stop-color="{accent}" stop-opacity=".14"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="c{uid}"><rect width="{w}" height="{h}" rx="14"/></clipPath>'
        f'<linearGradient id="s{uid}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    )
    s.add(
        f'<g clip-path="url(#c{uid})"><rect width="{w}" height="{h}" fill="{PANEL}"/>'
        f'<rect width="{w}" height="{h}" fill="url(#g{uid})"/>'
        f'<rect width="{w}" height="2" fill="{accent}" opacity=".85"/>'
        + (f'<g class="sweep"><rect x="0" y="0" width="150" height="{h}" fill="url(#s{uid})" transform="skewX(-18)"/></g>' if shine else "")
        + "</g>"
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-2}" rx="14" fill="none" stroke="{BORDER}"/>'
    )


# ── hero ─────────────────────────────────────────────────────────────────────
def hero():
    W, H = 840, 280
    s = Svg(W, H, "Asmit Shaw. I build systems. Then I find where they break. B.Tech and M.S. by Research in CSE at IIIT Hyderabad.")
    s.defs.append(
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r="1" fill="#1C242E"/></pattern>'
        f'<linearGradient id="fadeR" x1="0" x2="1"><stop offset=".35" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>'
        f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fadeR)"/></mask>'
        f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
        f'<radialGradient id="hg" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate(150 60) scale(520 280)"><stop offset="0" stop-color="{TEAL}" stop-opacity=".10"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>'
    )
    s.add(
        f'<g clip-path="url(#hc)"><rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="{H}" fill="url(#hg)"/>'
        f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#m)"/></g>'
        f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{BORDER}"/>'
    )

    # status chip
    s.add(f'<circle cx="46" cy="46" r="4.5" fill="{TEAL}" class="pulse"/>')
    s.text(60, 50.5, "open to summer 2027 research and internships", "JB", 12.5, SOFT, spacing=0.2, cls="fade", style=d(0.1))

    # name
    s.text(40, 128, "Asmit Shaw", "SGB", 68, TEXT, spacing=-1.5, cls="rise", style=d(0.15))

    # tagline: line 1 ink, line 2 with the "break" in vermilion + a crack underline
    s.text(42, 176, "I build systems.", "SG", 28, SOFT, cls="rise", style=d(0.45))
    l2a, l2b = "Then I find where they ", "break."
    s.text(42, 214, l2a, "SG", 28, SOFT, cls="rise", style=d(0.7))
    bx = 42 + tw(l2a, "SG", 28)
    s.text(bx, 214, l2b, "SGB", 28, RED, cls="rise", style=d(0.7))
    bw = tw(l2b, "SGB", 28)
    crack = f"M{bx:.1f} 224 l{bw*0.16:.1f} 4 l{bw*0.14:.1f} -6 l{bw*0.2:.1f} 7 l{bw*0.16:.1f} -5 l{bw*0.17:.1f} 6 l{bw*0.17:.1f} -4"
    s.add(f'<path d="{crack}" fill="none" stroke="{RED}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="draw" style="--len:{bw*1.2:.0f};{d(1.4)}"/>')

    # credential line + cursor
    line = "B.Tech + M.S. by Research · CSE · IIIT Hyderabad"
    s.text(42, 256, line, "JB", 13, MUTED, spacing=0.2, cls="fade", style=d(1.0))
    cx = 42 + tw(line, "JB", 13, 0.2) + 8
    s.add(f'<rect x="{cx:.1f}" y="245" width="8" height="14" fill="{TEAL}" class="blink"/>')

    # run matrix: build (teal wave) then break (a few cells flip to vermilion)
    cols, rows, cell, gap = 9, 5, 22, 5
    ox, oy = W - 40 - cols * (cell + gap) + gap, 62
    broke = {(2, 1), (6, 2), (4, 3), (7, 4), (1, 4)}
    for r in range(rows):
        for c in range(cols):
            x, y = ox + c * (cell + gap), oy + r * (cell + gap)
            if (c, r) in broke:
                s.add(f'<rect class="snap fb" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="5" fill="{RED}" style="{d(0)}"/>')
            else:
                dly = (c + r) * 0.11
                s.add(f'<rect class="wave fb" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="5" fill="{TEAL}" opacity=".34" style="{d(dly)}"/>')
    ly = oy + rows * (cell + gap) + 14
    s.add(f'<circle cx="{ox+4}" cy="{ly-4}" r="4" fill="{TEAL}"/>')
    s.text(ox + 14, ly, "held", "JB", 11.5, MUTED, spacing=0.4)
    s.add(f'<circle cx="{ox+68}" cy="{ly-4}" r="4" fill="{RED}"/>')
    s.text(ox + 78, ly, "broke", "JB", 11.5, MUTED, spacing=0.4)
    return s


# ── link pills ───────────────────────────────────────────────────────────────
def pill(name, label, accent):
    h, pad = 40, 20
    w = round(pad + tw(label, "JBB", 13, 0.3) + 12 + 12 + pad)
    s = Svg(w, h, label)
    s.defs.append(f'<clipPath id="pc"><rect width="{w}" height="{h}" rx="20"/></clipPath>')
    s.add(f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="19.5" fill="{PANEL}" stroke="{BORDER}"/>')
    s.add(f'<circle cx="{pad-6}" cy="20" r="3.5" fill="{accent}"/>')
    s.text(pad + 4, 25, label, "JBB", 13, TEXT, spacing=0.3)
    ax = w - pad + 2
    s.add(
        f'<g transform="translate({ax},20)"><g class="nudge"><path d="M-4 4L4 -4M-1.5 -4H4V1.5" fill="none" stroke="{accent}" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></g></g>'
    )
    return s


# ── section label ────────────────────────────────────────────────────────────
def label(num, title):
    W, H = 840, 30
    s = Svg(W, H, title)
    s.text(2, 20, num, "JBB", 12, TEAL, spacing=1)
    s.text(30, 20, title.upper(), "JBB", 12, "#76838F", spacing=2.2)
    x0 = 30 + tw(title.upper(), "JBB", 12, 2.2) + 16
    s.add(f'<rect class="grow fb" x="{x0:.1f}" y="15" width="{W-x0:.1f}" height="1" fill="#55606B" opacity=".6" style="{d(0.2)}"/>')
    return s


# ── highlights: 6 tiles on the same 3-column grid as the project cards ───────
def highlights():
    W, TW, TH, G = 840, 270, 72, 15
    H = TH * 2 + G
    s = Svg(W, H, "Highlights: 9.44 CGPA at IIIT Naya Raipur; research paper at FMFP 2026; Samsung R&D intern; three-time national hackathon winner; E-Summit 2026 with 1,700+ registrations as E-Cell President; Reliance Foundation Scholar.")
    tiles = [
        ("9.44", "CGPA", "At IIIT-NR; lateral entry to IIITH", TEAL),
        ("FMFP", "paper 2026", "ML for turbines, IIT Roorkee SPARK", TEAL),
        ("3×", "national", "hackathon winner", TEAL),
        ("Samsung", "R&D intern", "Design Automation Lab, Bangalore", TEAL),
        ("1,700+", "E-Summit", "registrations, as E-Cell President", TEAL),
        ("Reliance", "Scholar", "Foundation national scholarship", TEAL),
    ]
    for i, (big, l1, cap, col) in enumerate(tiles):
        x, y = (i % 3) * (TW + G), (i // 3) * (TH + G)
        dl = 0.1 + i * 0.09
        s.add(f'<g transform="translate({x},{y})"><g class="rise" style="{d(dl)}">')
        s.add(f'<rect x=".5" y=".5" width="{TW-1}" height="{TH-1}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>')
        s.add(f'<rect x="0" y="16" width="3" height="{TH-32}" rx="1.5" fill="{col}"/>')
        s.text(20, 44, big, "SGB", 28 if len(big) < 8 else 24, TEXT, spacing=-0.4)
        bwid = tw(big, "SGB", 28 if len(big) < 8 else 24, -0.4)
        s.text(20 + bwid + 8, 44, l1, "JBB", 11.5, TEAL, spacing=0.2)
        assert tw(cap, "JB", 11) <= TW - 40, f"caption too wide: {cap}"
        s.text(20, 62, cap, "JB", 11, MUTED)
        s.add("</g></g>")
    return s


# ── flagship cards ───────────────────────────────────────────────────────────
def flagship(uid, tag, big, big_color, caption, desc, tags, gauge, delay):
    W, H = 270, 276
    s = Svg(W, H, f"{tag}: {big} {caption}. {desc}")
    panel(s, W, H, big_color, uid)
    s.add(f'<g class="rise" style="{d(delay)}">')
    s.text(20, 36, tag, "JBB", 11, MUTED, spacing=1.6)
    s.add(arrow(W - 30, 31, big_color, delay))
    s.text(18, 98, big, "SGB", 54, big_color, spacing=-1.5)
    for i, ln in enumerate(wrap(caption, "JB", 11.5, W - 40)):
        s.text(20, 122 + i * 16, ln, "JB", 11.5, MUTED)
    gy = 158
    s.add(f'<rect x="20" y="{gy}" width="{W-40}" height="6" rx="3" fill="#1B232D"/>')
    if gauge[0] == "bar":
        s.add(f'<rect class="grow fb" x="20" y="{gy}" width="{(W-40)*gauge[1]:.1f}" height="6" rx="3" fill="{big_color}" style="{d(delay+0.35)}"/>')
    else:  # ticks
        n = gauge[1]
        tw_, step = 5.6, (W - 40) / n
        for i in range(n):
            s.add(f'<rect class="pop fb" x="{20+i*step:.1f}" y="{gy-1}" width="{tw_}" height="8" rx="1.5" fill="{big_color}" style="{d(delay+0.4+i*0.03)}"/>')
    dl = wrap(desc, "SG", 14, W - 40)
    assert len(dl) <= 3, f"{tag}: description wraps to {len(dl)} lines"
    for i, ln in enumerate(dl):
        s.text(20, 192 + i * 19, ln, "SG", 14, TEXT)
    s.text(20, H - 18, tags, "JB", 11, MUTED, spacing=0.2)
    s.add("</g>")
    return s


def compact(uid, tag, name, desc, tags, accent, delay, note=None):
    W, H = 270, 150
    s = Svg(W, H, f"{name}: {desc} ({tags})")
    panel(s, W, H, accent, uid)
    s.add(f'<g class="rise" style="{d(delay)}">')
    s.text(20, 34, tag, "JBB", 11, MUTED, spacing=1.6)
    s.add(arrow(W - 30, 29, accent, delay))
    s.text(19, 70, name, "SGB", 24, TEXT, spacing=-0.4)
    if note:
        nx = 19 + tw(name, "SGB", 24, -0.4) + 10
        s.text(nx, 69, note, "JB", 10.5, MUTED, spacing=0.3)
    dl = wrap(desc, "SG", 13.5, W - 40)
    assert len(dl) <= 2, f"{name}: description wraps to {len(dl)} lines"
    for i, ln in enumerate(dl):
        s.text(20, 95 + i * 18, ln, "SG", 13.5, SOFT)
    s.text(20, H - 16, tags, "JB", 11, MUTED, spacing=0.2)
    s.add("</g>")
    return s


# ── stack ────────────────────────────────────────────────────────────────────
def stack():
    rows = [
        ("LANGUAGES", ["Python", "C", "TypeScript", "JavaScript"]),
        ("AGENTS + EVALS", ["LangGraph", "MCP", "Groq", "OpenTelemetry", "context compaction", "evals"]),
        ("DATA", ["PostgreSQL", "pgvector", "Qdrant", "Neo4j", "Redis"]),
        ("WEB + VIZ", ["Next.js", "React", "FastAPI", "Three.js"]),
        ("SYSTEMS", ["xv6 (MLFQ scheduler)", "Unix shell in C", "Linux"]),
        ("SHIP + TEST", ["Docker", "Git", "GitHub Actions", "Vercel", "Vitest", "Playwright"]),
    ]
    W, RH, X0, PADX, CH = 840, 38, 190, 11, 26
    H = len(rows) * RH + 28
    s = Svg(W, H, "Stack. " + " ".join(f"{k.title()}: {', '.join(v)}." for k, v in rows))
    s.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{PANEL}" stroke="{BORDER}"/>')
    for r, (name, chips) in enumerate(rows):
        y = 16 + r * RH
        s.add(f'<g class="fade" style="{d(0.1+r*0.1)}">')
        s.text(24, y + 17.5, name, "JBB", 11, MUTED, spacing=1.6)
        x = X0
        for i, c in enumerate(chips):
            w = tw(c, "JB", 12.5) + 2 * PADX
            s.add(
                f'<g class="pop fb" style="{d(0.2+r*0.1+i*0.05)}"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{CH}" rx="7" fill="#0F151C" stroke="{BORDER}"/>'
            )
            s.text(x + PADX, y + 17.5, c, "JB", 12.5, TEXT)
            s.add("</g>")
            x += w + 8
        assert x < W - 20, f"row {name} overflows ({x:.0f}px)"
        s.add("</g>")
    return s


def build():
    OUT.mkdir(exist_ok=True)
    files = {"hero": hero(), "label-work": label("01", "Selected work"), "label-stack": label("02", "Stack")}
    files["highlights"] = highlights()
    files["pill-linkedin"] = pill("linkedin", "LinkedIn", TEAL)
    files["pill-email"] = pill("email", "asmit.shaw@research.iiit.ac.in", RED)
    files["pill-assay"] = pill("assay", "assay, live", TEAL)
    files["card-assay"] = flagship(
        "a", "TELEMETRY AUDIT", "99.7%", TEAL, "of held-out requests rebuild to a hash match",
        "Audit your coding agent's telemetry before trusting it. 14 checks, no model in any verdict.",
        "TypeScript · OpenTelemetry", ("bar", 0.997), 0.1)
    files["card-surfacelab"] = flagship(
        "b", "MCP TOOL CHOICE", "77%", RED, "right tool on real MCP servers (gpt-oss)",
        "How agents pick tools. 12 preregistered experiments across 82 real tools.",
        "Python · Three.js · Docker", ("bar", 0.77), 0.2)
    files["card-canary"] = flagship(
        "c", "CONTEXT COMPACTION", "27/27", RED, "runs lost the planted rule under head+tail",
        "Plants facts in an agent's context, compacts it 4 ways, checks what survives.",
        "Python · replayable", ("ticks", 27), 0.3)
    files["card-cpclone"] = compact("d", "SYSTEMS", "cp-clone", "Compute cluster in C. Scheduler, limited workers, live job migration.", "C · TCP · Shell", TEAL, 0.1)
    files["card-nexora"] = compact("e", "AGENTS", "Nexora", "Five-agent research pipeline. Deep research in under 3 minutes.", "LangGraph · Qdrant · Redis", TEAL, 0.2, "upgrading")
    files["card-chunkscope"] = compact("f", "RAG", "ChunkScope", "See how chunking choices change what the model receives.", "Next.js · FastAPI · Three.js", TEAL, 0.3, "upgrading")
    files["stack"] = stack()
    for name, svg in files.items():
        out = svg.render()
        (OUT / f"{name}.svg").write_text(out, encoding="utf-8")
        print(f"{name+'.svg':22s} {svg.w:4d}x{svg.h:<4d} {len(out)/1024:5.1f} KB")


if __name__ == "__main__":
    build()
