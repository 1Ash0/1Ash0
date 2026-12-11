#!/usr/bin/env python3
"""Build the profile page: SVG blocks in assets/ and README.md itself.

Design notes
- Only three kinds of thing are drawn: the hero, the three finding panels, and
  the contact buttons. Everything that is prose (also built, record, stack) is
  native Markdown so it reflows on phones and follows GitHub's theme by itself.
- Neutrals are GitHub's own (Primer) tokens in both themes; the only hue is a
  red that means "broke" (and a green dot that means "open").
- Type: Barlow Semi Condensed for names and numbers (road-sign / instrument
  lineage), Barlow for sentences. Sizes are chosen so text is still readable
  when a 720-wide panel is shrunk to a phone (about 0.47x).
- Every light/dark pair is two separate links, one image each, and each link's
  href ends in #gh-light-mode-only / #gh-dark-mode-only. GitHub hides the unused
  variant by matching the LINK's href, so a linked image without the fragment on
  its href shows both variants. mailto: can't carry a fragment, so the email
  button is a single theme-neutral image instead of a pair.

Edit CONTENT, then:   python3 scripts/build_assets.py
"""
import base64
import io
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
OUT = ROOT / "assets"

# ═════════════════════════════ CONTENT ═══════════════════════════════════════
NAME = "Asmit Shaw"
THESIS = ("I build systems.", "Then I find where they break.")
BYLINE = "IIIT Hyderabad, B.Tech + M.S. by Research in CSE"
STATUS = "Open to summer 2027 research and internships"

LINKEDIN = "https://www.linkedin.com/in/asmit-shaw-6a09a2315"
EMAIL = "asmit.shaw@research.iiit.ac.in"
BUTTONS = [  # key, label, href, filled
    ("email", EMAIL, f"mailto:{EMAIL}", True),
    ("linkedin", "LinkedIn", LINKEDIN, False),
    ("assay", "Try assay live", "https://1ash0.github.io/assay/", False),
]

WORK = [
    dict(
        key="assay", title="assay", kind="telemetry",
        live="https://1ash0.github.io/assay/", repo="https://github.com/1Ash0/assay",
        claim="Summing the usage on every line of one Claude Code session overcounts output tokens 3.8×.",
        method="Rebuilding each request from the log alone matched 0 of 2,049. With the stored blobs it matched 99.7%. No model sits in any verdict. 14 checks, TypeScript and OpenTelemetry.",
    ),
    dict(
        key="surfacelab", title="surfacelab", kind="tool choice",
        live="https://1ash0.github.io/surfacelab/", repo="https://github.com/1Ash0/surfacelab",
        claim="With real MCP servers loaded together, gpt-oss picks the right tool 77% of the time. Its misses land on tools whose descriptions read alike.",
        method="12 preregistered experiments, 3 models, 396 calls, 82 tools from 11 servers. Python, Three.js, Docker.",
    ),
    dict(
        key="canary", title="Canary", kind="context compaction",
        live="https://canary-brown.vercel.app", repo="https://github.com/1Ash0/canary",
        claim="Under head+tail compaction, an agent lost a rule planted in its context in every run. Nothing in the output showed it was gone.",
        method="3 canaries × 4 compaction policies × 27 seeds. Preregistered, and every run is replayable. Python.",
    ),
]
ALSO = [
    ("cp-clone", "https://github.com/1Ash0/cp-clone",
     "Compute cluster in C. A scheduler, resource-limited workers and live job migration over TCP."),
    ("Nexora", "https://github.com/1Ash0/Nexora",
     "Five-agent LangGraph pipeline that does deep research in under 3 minutes. Being upgraded."),
    ("ChunkScope", "https://github.com/1Ash0/chunkscope",
     "Shows how chunking and retrieval choices change what the model receives. Being upgraded."),
]
RECORD = [
    ("Education", "IIIT Hyderabad, B.Tech + M.S. by Research in CSE (lateral entry, LEEE 2026). Before that, IIIT Naya Raipur, 9.44 CGPA."),
    ("Paper", "FMFP 2026. ML for Darrieus hydrokinetic turbines, IIT Roorkee SPARK, under Prof. Chandra Shekhar Pant. The model's failure to generalize became the core result."),
    ("Industry", "Research intern at Samsung R&D Bangalore (Design Automation Lab). Business analyst intern at RootVestors."),
    ("Leadership", "President of E-Cell IIIT-NR. E-Summit 2026 drew 1,700+ registrations and 375+ hackathon participants."),
    ("Awards", "Reliance Foundation Scholar. Three-time national hackathon winner."),
]
STACK = [
    ("Languages", ["Python", "C", "TypeScript", "JavaScript"]),
    ("Agents and evals", ["LangGraph", "MCP", "Groq", "OpenTelemetry", "context compaction", "evals"]),
    ("Data", ["PostgreSQL", "pgvector", "Qdrant", "Neo4j", "Redis"]),
    ("Web and viz", ["Next.js", "React", "FastAPI", "Three.js"]),
    ("Systems", ["Linux", "xv6 (MLFQ scheduler)", "Unix shell in C"]),
    ("Ship and test", ["Docker", "Git", "GitHub Actions", "Vercel", "Vitest", "Playwright"]),
]

# ═════════════════════════════ DESIGN SYSTEM ═════════════════════════════════
W = 720                      # design width of hero and panels
PAD = 36
INNER = W - 2 * PAD
THEMES = {  # GitHub Primer neutrals; red = broke, green = open
    "light": dict(ink="#1f2328", muted="#59636e", panel="#f6f8fa", line="#d1d9e0",
                  broke="#cf222e", ok="#1a7f37", onink="#ffffff"),
    "dark":  dict(ink="#f0f6fc", muted="#9198a1", panel="#151b23", line="#3d444d",
                  broke="#f85149", ok="#3fb950", onink="#0d1117"),
    # one image for both themes: GitHub's primary-action green with white text
    "neutral": dict(ink="#1f883d", onink="#ffffff"),
}
PAIR_THEMES = ("light", "dark")
FAMILIES = {
    "BD": "barlow-semi-condensed-600.woff",   # names, numbers, headings
    "BB": "barlow-500.woff",                  # sentences and labels
}
_fonts = {k: TTFont(FONTS / v) for k, v in FAMILIES.items()}
CAP = 0.70


def tw(s, fam, size, spacing=0.0):
    f = _fonts[fam]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in s) / upm * size + spacing * len(s)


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


class Svg:
    def __init__(self, w, h, title, theme):
        self.w, self.h, self.title, self.t = w, h, title, THEMES[theme]
        self.body, self.used = [], {k: set() for k in FAMILIES}

    def c(self, color):
        return self.t.get(color, color)

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, fam, size, color, anchor="start", spacing=0):
        cmap = _fonts[fam].getBestCmap()
        missing = [ch for ch in s if ord(ch) not in cmap]
        assert not missing, f"{fam} lacks {missing} in {s!r}"
        self.used[fam].update(s)
        sp = f' letter-spacing="{spacing}"' if spacing else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" '
                 f'fill="{self.c(color)}" text-anchor="{anchor}"{sp}>{escape(s)}</text>')

    def para(self, x, y, s, fam, size, color, maxw, lh):
        lines = wrap(s, fam, size, maxw)
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, fam, size, color)
        return len(lines)

    def rect(self, x, y, w, h, color, rx=0, stroke=None, sw=1):
        fill = f'fill="{self.c(color)}"' if color else 'fill="none"'
        st = f' stroke="{self.c(stroke)}" stroke-width="{sw}"' if stroke else ""
        r = f' rx="{rx}"' if rx else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"{r} {fill}{st}/>')

    def font_css(self):
        css = []
        for fam, chars in self.used.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern", "liga", "tnum"]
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
            f'<style>{self.font_css()}text{{font-kerning:normal}}</style>{"".join(self.body)}</svg>'
        )


# ═════════════════════════════ BLOCKS ════════════════════════════════════════
def hero(theme):
    # the thesis is the headline; the name is the byline
    size = 100.0
    longest = max(tw(t, "BD", size) for t in THESIS)
    size = round(size * (W - 8) / longest, 1)
    cap = CAP * size
    y1 = 8 + cap
    y2 = y1 + size * 1.08
    by = y2 + 66
    bl = by + 40
    status_y = bl + 44
    H = int(status_y + 16)
    s = Svg(W, H, f"{THESIS[0]} {THESIS[1]} {NAME}. {BYLINE}. {STATUS}.", theme)
    s.text(-2, y1, THESIS[0], "BD", size, "muted")
    s.text(-2, y2, THESIS[1], "BD", size, "ink")
    s.text(0, by, NAME, "BD", 38, "ink")
    s.text(0, bl, BYLINE, "BB", 25, "muted")
    s.add(f'<circle cx="8" cy="{status_y - 8}" r="6.5" fill="{s.c("ok")}"/>')
    s.text(26, status_y, STATUS, "BB", 25, "ink")
    assert tw(BYLINE, "BB", 25) < W and tw(STATUS, "BB", 25) + 26 < W, "hero lines too long"
    return s


def button(theme, label, filled):
    size = 19
    tx = tw(label, "BD", size)
    bw, bh = tx + 40, 44
    s = Svg(round(bw) + 12, bh, label, theme)     # 12px of space to the next button
    if filled:
        s.rect(0, 0, bw, bh, "ink", rx=6)
        s.text(20, 28.5, label, "BD", size, "onink")
    else:
        s.rect(0.75, 0.75, bw - 1.5, bh - 1.5, None, rx=6, stroke="ink", sw=1.5)
        s.text(20, 28.5, label, "BD", size, "ink")
    return s


def panel(theme, p):
    """One finding: name, claim, then the reading itself, drawn from the real numbers."""
    s = Svg(W, 10, "", theme)
    s.rect(0.5, 0.5, W - 1, 10, "panel", rx=8)       # height patched below
    s.body.clear()
    y = PAD + 30
    s.text(PAD, y, p["title"], "BD", 40, "ink")
    s.text(PAD + tw(p["title"], "BD", 40) + 14, y, p["kind"], "BB", 24, "muted")
    n = s.para(PAD, y + 44, p["claim"], "BB", 26, "ink", INNER, 34)
    assert n <= 3, f"{p['key']} claim wraps to {n} lines"
    y0 = y + 44 + (n - 1) * 34 + 44
    used = READINGS[p["key"]](s, PAD, y0, INNER)
    H = int(y0 + used + PAD)
    body = "".join(s.body)
    s.body = [f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="{s.c("panel")}" stroke="{s.c("line")}"/>', body]
    s.h = H
    s.title = f"{p['title']}, {p['kind']}. {p['claim']} {p['method']}"
    return s


def reading_assay(s, x, y, w):
    nsz = 88
    top = y
    rows = [("20,195", "broke", "summed over every log line", 1.0),
            ("5,320", "ink", "counted once per message", 5320 / 20195)]
    for num, col, label, frac in rows:
        base = top + CAP * nsz
        s.text(x - 2, base, num, "BD", nsz, col)
        lx = x + tw(num, "BD", nsz) + 22
        lines = wrap(label, "BB", 24, x + w - lx)
        assert len(lines) <= 2, label
        for i, ln in enumerate(lines):
            s.text(lx, base - (len(lines) - 1 - i) * 29, ln, "BB", 24, "muted")
        s.rect(x, base + 16, w * frac, 14, col)
        top = base + 16 + 14 + 30
    return top - 30 - y


def reading_surfacelab(s, x, y, w):
    cell, pitch = 21, 26
    for i in range(100):
        s.rect(x + (i % 10) * pitch, y + (i // 10) * pitch, cell, cell, "ink" if i < 77 else "broke", rx=2)
    gx = x + 10 * pitch + 30
    nsz = 104
    s.text(gx - 3, y + CAP * nsz, "77%", "BD", nsz, "ink")
    s.text(gx, y + CAP * nsz + 32, "right tool", "BB", 24, "muted")
    y2 = y + 150
    s.text(gx - 3, y2 + CAP * nsz - 28, "23%", "BD", nsz, "broke")
    s.text(gx, y2 + CAP * nsz + 4, "missed", "BB", 24, "muted")
    return 10 * pitch - (pitch - cell)


def reading_canary(s, x, y, w):
    pitch = w / 27
    for i in range(27):
        s.rect(x + i * pitch, y, pitch - 10, 72, "broke", rx=2)
    nsz = 88
    base = y + 72 + 30 + CAP * nsz
    s.text(x - 2, base, "27/27", "BD", nsz, "broke")
    lx = x + tw("27/27", "BD", nsz) + 22
    s.text(lx, base - 29, "runs lost the rule,", "BB", 24, "muted")
    s.text(lx, base, "one tick per run", "BB", 24, "muted")
    return base - y


READINGS = {"assay": reading_assay, "surfacelab": reading_surfacelab, "canary": reading_canary}


# ═════════════════════════════ BUILD ═════════════════════════════════════════
def pair(name, alt, href=None, width="100%"):
    """A light/dark pair. A linked image is hidden by its LINK's href fragment."""
    def one(theme):
        im = f'<img src="./assets/{name}.{theme}.svg#gh-{theme}-mode-only" width="{width}" alt="{escape(alt)}">'
        return f'<a href="{href}#gh-{theme}-mode-only">{im}</a>' if href else im
    return one("light") + one("dark")


def single(name, alt, href, width):
    return f'<a href="{href}"><img src="./assets/{name}.svg" width="{width}" alt="{escape(alt)}"></a>'


def build():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    meta = {}

    def save(name, fn, *a, themes=PAIR_THEMES):
        for theme in themes:
            svg = fn(theme, *a)
            out = svg.render()
            fname = f"{name}.{theme}.svg" if theme in PAIR_THEMES else f"{name}.svg"
            (OUT / fname).write_text(out, encoding="utf-8")
        meta[name] = (svg.w, svg.h, svg.title, len(out))

    save("hero", hero)
    for key, label, href, filled in BUTTONS:
        if href.startswith("mailto:"):
            save(f"button-{key}", button, label, True, themes=("neutral",))
        else:
            save(f"button-{key}", button, label, filled)
    for p in WORK:
        save(f"finding-{p['key']}", panel, p)
    for name, (w, h, _, n) in meta.items():
        print(f"{name:22s} {w:4d}x{h:<4d} {n/1024:5.1f} KB")

    L = ["<!-- Generated by scripts/build_assets.py. Edit the CONTENT block there, not this file. -->", ""]
    L += ["<p>", pair("hero", meta["hero"][2]), "</p>", ""]
    btns = []
    for k, lbl, href, _ in BUTTONS:
        w = str(meta[f"button-{k}"][0])
        btns.append(single(f"button-{k}", lbl, href, w) if href.startswith("mailto:") else pair(f"button-{k}", lbl, href, w))
    L += ["<p>", "".join(btns), "</p>", ""]
    L += ["## Findings", "", "From my own runs. Each repo lists its limitations.", ""]
    for p in WORK:
        L += ["<p>", pair(f"finding-{p['key']}", meta[f"finding-{p['key']}"][2], p["live"]), "</p>", ""]
        L += [f"[Live demo]({p['live']}) · [Source]({p['repo']})", "",
              "<details><summary>Method</summary>", "", p["method"], "", "</details>", ""]
    L += ["## Also built", ""]
    for name, url, desc in ALSO:
        L.append(f"- **[{name}]({url})** {desc}")
    L += ["", "## Record", ""]
    for k, v in RECORD:
        L.append(f"- **{k}.** {v}")
    L += ["", "## Stack", ""]
    for k, items in STACK:
        L.append(f"- **{k}** " + " ".join(f"`{i}`" for i in items))
    L += ["", "Working on agent reliability, evals or telemetry? "
              f"[Let’s compare notes]({LINKEDIN}).", ""]
    (ROOT / "README.md").write_text("\n".join(L), encoding="utf-8")
    print("README.md written")


if __name__ == "__main__":
    build()
