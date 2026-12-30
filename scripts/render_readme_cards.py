#!/usr/bin/env python3
"""
Render Xterbase's GitHub profile README cards as animated SVGs into assets/.
Faithfully modeled on AviVashishta29's editorial card grid architecture,
with a distinct Emerald Teal / Deep Indigo / Glacier Mint color palette.
Zero <script> tags — pure SVG + inline CSS animations + SMIL + embedded WOFF fonts.
"""
import base64
import datetime
import json
import math
import os
import re
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
OUT = os.environ.get("OUT_DIR") or os.path.join(ROOT, "assets")
FONTS = os.path.join(ROOT, "fonts")

# ---- brand tokens (Nordic Mineral: Emerald Teal · Deep Indigo · Glacier Mint) ----
PAPER = "#f2f5f4"
PAPER_DEEP = "#dfe6e4"
INK = "#0f172a"
INK_SOFT = "#334155"
MUTED = "#64748b"
RULE = "#d5dedb"

PRIMARY = "#0d9488"     # Emerald Teal (Hero live dot, shine, heatmap, peak bar, Tile 1)
SECONDARY = "#4338ca"   # Deep Indigo (Tile 2)
TERTIARY = "#99f6e4"    # Glacier Mint (Tile 3, paired with dark INK)
SKY = "#0284c7"         # Sky Blue (Repo 2 dot)
PINE = "#0f766e"        # Deep Pine (Repo 4 dot)

W = 880  # GitHub README full column width

SERIF = "'Instrument Serif', 'Noto Serif KR', Georgia, serif"
SANS = "Geist, 'Noto Sans KR', 'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans CJK KR', 'Malgun Gothic', system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', 'Noto Sans KR', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FONT_FILES = {
    "serif": ("Instrument Serif", "normal", 400, "serif-400.woff"),
    "serif-i": ("Instrument Serif", "italic", 400, "serif-italic.woff"),
    "sans": ("Geist", "normal", 400, "geist-400.woff"),
    "sans-b": ("Geist", "normal", 600, "geist-600.woff"),
    "mono": ("Geist Mono", "normal", 400, "geistmono-400.woff"),
    "kr-serif": ("Noto Serif KR", "normal", 400, "noto-serif-kr.woff"),
    "kr-sans": ("Noto Sans KR", "normal", 400, "noto-sans-kr.woff"),
}
KSERIF = "'Noto Serif KR', 'Noto Serif CJK KR', serif"  # Korean editorial serif (subset, embedded)


def with_kr(fonts):
    """Embed subset Korean fonts so GitHub renders Hangul identically everywhere."""
    fonts = list(fonts)
    if any(f.startswith("serif") for f in fonts):
        fonts.append("kr-serif")
    if any(f in ("sans", "sans-b", "mono") for f in fonts):
        fonts.append("kr-sans")
    return fonts


def ko_month(ym):
    return f"{int(ym.split('-')[1])}월"


BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .9s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
.live{animation:pulse 1.6s ease-in-out infinite}
.n{transform-box:fill-box;animation:nudge 1.8s ease-in-out infinite}
.nu{transform-box:fill-box;animation:nudgeup 1.8s ease-in-out infinite}
@keyframes tilein{0%{opacity:0;transform:translateY(90px) scale(.6) rotate(-9deg)}55%{opacity:1;transform:translateY(-10px) scale(1.05) rotate(2deg)}75%{transform:translateY(3px) scale(.98) rotate(-.8deg)}90%{transform:translateY(-1px) scale(1.01) rotate(.2deg)}100%{opacity:1;transform:none}}
@keyframes slidein{from{opacity:0;transform:translateX(-26px)}to{opacity:1;transform:none}}
@keyframes arrowin{0%{opacity:0;transform:translateX(-30px)}60%{opacity:1;transform:translateX(6px)}100%{opacity:1;transform:none}}
@keyframes roll{from{transform:translateY(60px)}to{transform:none}}
@keyframes ring{0%{opacity:.7;transform:scale(.2)}100%{opacity:0;transform:scale(2.4)}}
.ti{opacity:0;transform-box:fill-box;transform-origin:50% 60%;animation:tilein 1.1s cubic-bezier(.2,.8,.2,1) both}
.sl{opacity:0;transform-box:fill-box;animation:slidein .6s cubic-bezier(.2,.7,.2,1) both}
.ai{opacity:0;transform-box:fill-box;animation:arrowin .7s cubic-bezier(.2,.7,.2,1) both}
.ro{transform-box:fill-box;animation:roll .8s cubic-bezier(.15,.8,.2,1) both}
.rg{opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1s ease-out both}
@media (prefers-reduced-motion: reduce){.r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro,.rg{animation:none!important;opacity:1!important;transform:none!important}.rg{display:none}}
"""


def font_face(keys):
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        path = os.path.join(FONTS, fn)
        if os.path.exists(path):
            b64 = base64.b64encode(open(path, "rb").read()).decode()
        else:  # binary fonts are stored base64-encoded (fonts_b64/*.woff.b64)
            b64 = "".join(open(os.path.join(ROOT, "fonts_b64", fn + ".b64")).read().split())
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{b64}) format('woff')}}"
        )
    return "".join(out)


GAP = 12
BOTTOM = 12


SPEED = 2  # entrance animations only; looping effects keep their tempo
ENTRANCE = re.compile(
    r"(animation(?:-delay|-duration)?:(?:(?:rise|fade|grow|pop|tilein|slidein|arrowin|roll|ring) )?)(\d*\.?\d+)s")


def speed_up(markup):
    return ENTRANCE.sub(lambda m: f"{m[1]}{float(m[2]) / SPEED:.3g}s", markup)


def svg(w, h, body, fonts, label, extra_css="", left=0, right=0, bottom=BOTTOM):
    """Card of w x h drawn at x=left inside a transparent canvas, padded so rows tile exactly."""
    if left:
        body = f'<g transform="translate({left:.3f} 0)">{body}</g>'
    w, h = w + left + right, h + bottom
    css = font_face(with_kr(fonts)) + BASE_CSS + extra_css
    if os.environ.get("STATIC"):
        css += ".r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro{animation:none!important;opacity:1!important;transform:none!important}.rg{display:none}"
    return speed_up(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}" height="{h}" viewBox="0 0 {w:.3f} {h}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{css}</style>{body}</svg>"
    )


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote {os.path.relpath(path, ROOT)} ({len(content) // 1024} KB)")


def d(s):
    return f'style="animation-delay:{s:.2f}s"'


def text_lines(x, y, lines, lh, attrs):
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" {attrs}>{escape(l)}</text>'
        for i, l in enumerate(lines)
    )


# ---- ASCII 3D Torus + Vision Reticle Art (mirrors Avi's right-side ASCII block) ----
def generate_ascii_art():
    """Monochrome ASCII rendition of a concentric AI camera / vision lens:
    outer partial HUD arcs with '...' markers, dashed ring, shaded lens barrel,
    inner 0/1 binary matrix, diagonal specular wedge and two flare spots."""
    cols, rows = 60, 44
    cw, ch = 4.44, 8.2
    cx, cy = (cols - 1) / 2.0, (rows - 1) / 2.0
    R = 28.6 * cw   # outer radius in px

    def ad(a, b):
        return abs((a - b + math.pi) % (2 * math.pi) - math.pi)

    arcs = [(-165, -15), (15, 70), (110, 165)]          # top, right, bottom, left handled below
    arcs = [(-165, -15), (15, 72), (108, 165), (-72, -15 + 0)]
    arcs = [(-160, -20), (12, 70), (110, 168), (-168, -110)]
    dots_deg = [-180 + 0.0, 0.0, 90.0, -90.0]
    dots_deg = [180.0, 0.0, 88.0, -90.0]
    # put dot markers centered in the gaps between arcs
    dots_deg = [-5 + 0, 180, 90, -90]
    dots_deg = [-4.0, 176.0, 89.0, -91.0]

    out = []
    for j in range(rows):
        line = []
        for i in range(cols):
            x = (i - cx) * cw
            y = (j - cy) * ch
            r = math.hypot(x, y) / R
            th = math.atan2(y, x)
            deg = math.degrees(th)
            c = " "
            if 0.955 <= r <= 1.005:
                if any(a <= deg <= b for a, b in arcs):
                    c = "·" if False else ":"
                else:
                    for dd in dots_deg:
                        if ad(th, math.radians(dd)) < math.radians(9):
                            c = "."
            elif 0.85 <= r <= 0.885:
                k = int((th + math.pi) / (2 * math.pi) * 44)
                c = ":" if k % 2 == 0 else " "
            elif 0.615 <= r <= 0.825:
                t = (r - 0.615) / 0.21
                if t < 0.10:
                    c = "@"                       # dark inner lip of barrel
                elif t > 0.90:
                    c = "#"                       # outer rim edge
                else:
                    # brushed metal: mid tone, with specular highlights
                    lum = 0.5 + 0.5 * math.cos(th - math.radians(-45))   # 1 = lit (upper right)
                    spec = 0.0
                    for a0, wdt in ((-50, 0.35), (135, 0.30)):
                        spec = max(spec, math.exp(-(ad(th, math.radians(a0)) / wdt) ** 2))
                    band = math.exp(-((t - 0.62) / 0.22) ** 2)
                    bright = 0.45 * lum + 0.75 * spec * band
                    if bright > 0.95:
                        c = " "
                    elif bright > 0.72:
                        c = "."
                    elif bright > 0.5:
                        c = ":"
                    elif bright > 0.3:
                        c = "+"
                    else:
                        c = "*"
                    if 0.10 <= t < 0.22:
                        c = "#" if c in " *" else c
            elif r < 0.615:
                u = (x + y) / math.sqrt(2) / R * -1 + 0   # along lower-left -> upper-right axis: (-1, +1)? 
                # axis from lower-left to upper-right: direction (1,-1)
                u = (x - y) / math.sqrt(2) / R
                v = (x + y) / math.sqrt(2) / R
                f1 = math.hypot(x + 0.27 * R, y - 0.27 * R) / R     # lower-left flare
                f2 = math.hypot(x - 0.25 * R, y + 0.25 * R) / R     # upper-right flare
                if f1 < 0.085:
                    c = "@"
                elif f1 < 0.14:
                    c = "#"
                elif f2 < 0.06:
                    c = "#"
                elif f2 < 0.10:
                    c = "*"
                elif abs(v) < 0.085 and 0.02 < u < 0.50:
                    c = "=" if abs(v) < 0.05 else "+"
                elif abs(v) < 0.06 and -0.50 < u < -0.40:
                    c = "+"
                elif r > 0.565:
                    c = ":"
                else:
                    c = "1" if (i * 5 + j * 3) % 7 < 3 else "0"
            line.append(c)
        out.append("".join(line).rstrip())
    return out


# ---- ASCII brain (side view, drawn with the same glyph set as the lens) --------
# Unit-space geometry: x 0..1.36 (back -> front), y 0..1 (top -> bottom).
BRAIN_CEREBRUM = [
    (0.05, 0.50), (0.06, 0.36), (0.13, 0.23), (0.25, 0.12), (0.41, 0.05), (0.60, 0.02), (0.79, 0.03),
    (0.97, 0.09), (1.12, 0.19), (1.23, 0.32), (1.28, 0.46), (1.25, 0.57), (1.15, 0.62), (1.03, 0.62),
    (0.97, 0.68), (0.86, 0.74), (0.72, 0.75), (0.58, 0.71), (0.44, 0.69), (0.28, 0.69), (0.14, 0.63),
]
BRAIN_CEREBELLUM = [
    (0.16, 0.66), (0.30, 0.68), (0.45, 0.68), (0.55, 0.74), (0.52, 0.84), (0.40, 0.90), (0.26, 0.88), (0.16, 0.79),
]
BRAIN_STEM = [(0.57, 0.68), (0.76, 0.70), (0.73, 0.80), (0.70, 0.90), (0.69, 0.99), (0.60, 0.99), (0.59, 0.88)]
BRAIN_SULCI = [
    [(1.05, 0.55), (0.90, 0.53), (0.74, 0.47), (0.58, 0.42), (0.46, 0.38)],   # lateral fissure
    [(0.66, 0.03), (0.70, 0.13), (0.66, 0.22), (0.71, 0.31), (0.69, 0.39)],   # central sulcus
    [(0.85, 0.05), (0.88, 0.15), (0.84, 0.25), (0.88, 0.36), (0.86, 0.44)],   # precentral
    [(1.17, 0.27), (1.07, 0.24), (0.99, 0.29), (0.94, 0.25)],                 # frontal
    [(1.26, 0.43), (1.15, 0.39), (1.06, 0.44), (0.97, 0.41)],
    [(0.50, 0.05), (0.52, 0.15), (0.47, 0.24), (0.52, 0.32)],                 # postcentral
    [(0.27, 0.13), (0.34, 0.21), (0.31, 0.30), (0.37, 0.39)],                 # parietal
    [(0.07, 0.40), (0.17, 0.38), (0.23, 0.45), (0.33, 0.50)],                 # occipital
    [(0.10, 0.56), (0.21, 0.56), (0.30, 0.61)],
    [(0.90, 0.64), (0.76, 0.61), (0.62, 0.57), (0.48, 0.56), (0.40, 0.60)],   # temporal
]
BRAIN_FOLIA = [
    [(0.18, 0.74), (0.33, 0.775), (0.53, 0.765)],
    [(0.20, 0.81), (0.35, 0.84), (0.50, 0.83)],
]


def _smooth(pts, closed=False, steps=10):
    """Catmull-Rom interpolation through pts."""
    n, out = len(pts), []
    for i in range(n if closed else n - 1):
        if closed:
            p = [pts[(i + k) % n] for k in (-1, 0, 1, 2)]
        else:
            p = [pts[max(0, min(n - 1, i + k))] for k in (-1, 0, 1, 2)]
        for q in range(steps):
            t = q / steps
            out.append(tuple(
                0.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * t
                       + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                       + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * t ** 3)
                for a in (0, 1)))
    out.append(out[0] if closed else pts[-1])
    return out


def _inside(x, y, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def _dist(x, y, line):
    best = 9.0
    for (x1, y1), (x2, y2) in zip(line, line[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1e-9)))
        best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return best


def generate_ascii_brain(rows=42):
    """0/1 cortex with '#/*' rim shading, '@:' lips and blank sulci, matching the lens barrel."""
    cw, ch = 4.44, 8.2
    size = (rows - 1) * ch / 1.02
    cols = int(1.33 * size / cw) + 1
    cerebrum = _smooth(BRAIN_CEREBRUM, closed=True)
    others = [_smooth(BRAIN_CEREBELLUM, closed=True), _smooth(BRAIN_STEM, closed=True)]
    sulci = [_smooth(c) for c in BRAIN_SULCI]
    folia = [_smooth(c) for c in BRAIN_FOLIA]
    out = []
    for j in range(rows):
        line = []
        for i in range(cols):
            x, y = i * cw / size, j * ch / size
            bit = "1" if (i * 5 + j * 3) % 7 < 3 else "0"
            c = " "
            if _inside(x, y, cerebrum):
                rim, fold = _dist(x, y, cerebrum), min(_dist(x, y, s) for s in sulci)
                if rim < 0.016:
                    c = "#"
                elif fold < 0.009:
                    c = " "
                elif fold < 0.021:
                    c = ":"
                elif rim < 0.045:
                    c = "+" if x - y > 0.55 else "*"
                elif rim < 0.058:
                    c = "@"
                else:
                    c = bit
            elif _inside(x, y, others[0]):
                rim = _dist(x, y, others[0])
                c = "#" if rim < 0.016 else " " if min(_dist(x, y, s) for s in folia) < 0.012 else "+" if j % 2 else "*"
            elif _inside(x, y, others[1]):
                c = "#" if _dist(x, y, others[1]) < 0.016 else ":"
            line.append(c)
        out.append("".join(line).rstrip())
    return out


# ---- 1 · hero -----------------------------------------------------------------
HERO_STEPS = [("AI", 46, 106), ("COMPUTER VISION", 226, 226), ("WEB", 700, 346)]  # staircase, top-left -> bottom-right


def ascii_block(rows, x, y0, delay):
    return "".join(
        f'<text class="f" style="animation-delay:{delay + i * 0.018:.3f}s;animation-duration:.35s" '
        f'xml:space="preserve" x="{x}" y="{y0 + i * 8.2:.1f}">{escape(txt)}</text>'
        for i, txt in enumerate(rows) if txt
    )


def hero():
    h = 420
    art = ascii_block(generate_ascii_brain(), 74, 42, 0.25) + ascii_block(generate_ascii_art(), 548, 40, 0.45)
    # a paper-coloured outline behind each word keeps it readable on top of the ASCII art
    steps = "".join(
        f'<g class="r" {d(0.9 + i * 0.3)} font-family="{SERIF}" font-size="64" letter-spacing="0">'
        f'<text x="{x}" y="{y}" fill="{PAPER}" stroke="{PAPER}" stroke-width="9" stroke-linejoin="round" aria-hidden="true">{word}</text>'
        f'<text x="{x}" y="{y}" fill="url(#shine)">{word}</text></g>'
        for i, (word, x, y) in enumerate(HERO_STEPS)
    )
    body = f"""
<defs>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">
    <stop offset="0" stop-color="{INK}"/><stop offset=".42" stop-color="{INK}"/>
    <stop offset=".5" stop-color="{PRIMARY}"/><stop offset=".58" stop-color="{INK}"/>
    <stop offset="1" stop-color="{INK}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-{W} 0;{W} 0;{W} 0"
      keyTimes="0;.45;1" dur="7s" begin="1.6s" repeatCount="indefinite"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="7.4" fill="{INK}" fill-opacity=".72">
  {art}
</g>
{steps}
<g class="f" {d(1.8)}>
  <text x="48" y="394" font-family="{MONO}" font-size="13" fill="{INK}">github.com/Xterbase</text>
  <text class="nu" x="210" y="394" font-family="{MONO}" font-size="13" fill="{PRIMARY}">&#8599;</text>
</g>
"""
    write("hero.svg", svg(W, h, body, ["serif", "mono"], "AI · Computer Vision · Web (@Xterbase)"))


# ---- 2 · world tiles (3 columns, exact Avi proportions) -----------------------
TILE_W, TILE_H = 880 / 3 - 8, 210  # 285.33


def tile(name, label, color, on, big_lead, big_italic, blurb_lines, delay, pos):
    blurb_svg = "".join(
        f'<text class="r" {d(delay + 0.75 + i * 0.1)} x="24" y="{146 + i * 21}" font-family="{SANS}" '
        f'font-size="13.5" fill="{on}" opacity=".92">{escape(l)}</text>'
        for i, l in enumerate(blurb_lines)
    )
    body = f"""
<defs>
  <clipPath id="card"><rect width="{TILE_W}" height="{TILE_H}" rx="14"/></clipPath>
  <clipPath id="slot"><rect x="0" y="60" width="{TILE_W}" height="64"/></clipPath>
</defs>
<g class="ti" {d(delay)}>
  <g clip-path="url(#card)">
    <rect width="{TILE_W}" height="{TILE_H}" fill="{color}"/>
    <circle class="rg" {d(delay + 0.5)} cx="{TILE_W - 40}" cy="{TILE_H - 40}" r="60" fill="none" stroke="{on}" stroke-opacity=".45" stroke-width="2"/>
  </g>
  <text class="sl" {d(delay + 0.35)} x="24" y="38" font-family="{MONO}" font-size="12" letter-spacing="1.2" fill="{on}">{escape(label)}</text>
  <g class="ai" {d(delay + 0.5)}><text class="n" style="animation-delay:{delay + 1.3:.2f}s" x="250" y="38" font-family="{MONO}" font-size="14" fill="{on}">&#8594;</text></g>
  <g clip-path="url(#slot)"><g class="ro" {d(delay + 0.45)}>
    <text x="22" y="110" font-family="{SERIF}" font-size="42" fill="{on}">{escape(big_lead)} <tspan font-family="{KSERIF}">{escape(big_italic)}</tspan></text>
  </g></g>
  {blurb_svg}
</g>
"""
    write(f"{name}.svg", svg(TILE_W, TILE_H, body, ["serif", "serif-i", "sans", "mono"],
                             f"{label}: {big_lead} {big_italic}", left=4 * pos, right=8 - 4 * pos))


# ---- 3 · activity (monthly bars) ----------------------------------------------
def activity(data):
    h = 340
    monthly = data["monthly"][-12:]
    best = max(monthly[:-1] or monthly, key=lambda m: m["total"])
    top = max(best["total"], 1)
    x0, x1, base, maxh, gap = 40, 600, 292, 140, 10
    bw = (x1 - x0 - gap * (len(monthly) - 1)) / len(monthly)
    bars = []
    for i, m in enumerate(monthly):
        partial = i == len(monthly) - 1
        is_best = m is best
        bh = max(4, round(m["total"] / top * maxh)) if m["total"] > 0 else 3
        x = x0 + i * (bw + gap)
        fill = PRIMARY if is_best else ("#b6c4c0" if partial else (PAPER_DEEP if m["total"] == 0 else INK))
        label = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
        bars.append(
            f'<rect class="g" style="animation-delay:{2.2 + i * 0.07:.2f}s" x="{x:.1f}" y="{base - bh}" '
            f'width="{bw:.1f}" height="{bh}" rx="4" fill="{fill}"><title>{label}: {m["total"]:,}</title></rect>'
            f'<text class="f" style="animation-delay:{2.2 + i * 0.07:.2f}s" x="{x + bw / 2:.1f}" y="{base + 22}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}">{label}</text>'
        )
        if is_best:
            bars.append(
                f'<text class="p" style="animation-delay:3.2s" x="{x + bw / 2:.1f}" y="{base - bh - 10}" '
                f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{PRIMARY}">{m["total"]:,}</text>'
            )
    cs = data["current_streak"]["length"]
    ls = data["longest_streak"]["length"]
    streak_note = "current streak · best streak" if cs >= ls else f"current streak · best {ls}d"
    total_days = len(data["days"])
    best_date = data["best_day"]["date"]
    stats = [
        (f'{cs} <tspan font-style="italic">day{"s" if cs != 1 else ""}</tspan>', streak_note),
        (f'{data["active_days"]}<tspan fill="#94a3b8"> / {total_days}</tspan>', "active days"),
        (f'{data["best_day"]["count"]}', f"most in a day ({best_date})"),
    ]
    side = []
    for i, (big, small) in enumerate(stats):
        y = 104 + i * 92
        side.append(
            f'<g class="r" {d(2.6 + i * 0.15)}>'
            f'<text x="646" y="{y}" font-family="{SERIF}" font-size="40" fill="{INK}">{big}</text>'
            f'<text x="646" y="{y + 24}" font-family="{SANS}" font-size="13" fill="{MUTED}">{small}</text></g>'
        )
        if i < 2:
            side.append(f'<rect class="f" {d(2.6)} x="646" y="{y + 44}" width="194" height="1" fill="{RULE}"/>')
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<text class="f" {d(1.9)} x="40" y="58" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">THE LAST 12 MONTHS ON GITHUB</text>
<text class="r" {d(2.0)} x="38" y="114" font-family="{SERIF}" font-size="52" fill="{INK}">{data["total_contributions"]:,} <tspan font-style="italic" fill="{PRIMARY}">contributions</tspan></text>
{''.join(bars)}
{''.join(side)}
"""
    write("activity.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
                              f'{data["total_contributions"]:,} contributions in the last year'))


# ---- 4 · pinned repo cards (2x2 grid, width="50%" each = 434px + 6px side gap) ----
REPO_W, REPO_H = (W - GAP) / 2, 168  # 434 x 168

REPOS = [  # same repositories and order as the pins on the profile page
    (
        "Agentandem",
        ["여러 코딩 에이전트가 동료처럼 묻고 도우며", "함께 일하는 로컬 웹 보드."],
        "Rust  ·  HTML  ·  Shell",
        SECONDARY,
    ),
    (
        "Luminous",
        ["루미네선스(OSL/TL) 연대 해석을 돕는", "연구용 데이터 분석·시각화 도구."],
        "R  ·  PHP  ·  Python",
        PRIMARY,
    ),
    (
        "Cave-dashboard",
        ["동굴 환경 센서와 현장 CCTV를 통합한", "실시간·이력 모니터링 대시보드."],
        "JavaScript  ·  Python  ·  FastAPI",
        SKY,
    ),
    (
        "driver-detection",
        ["주간 RGB·야간 NIR 주행 환경의", "운전자 안전벨트 자동 라벨링·탐지."],
        "Python  ·  YOLO11n  ·  PyTorch",
        PINE,
    ),
]


def repo_card(idx, name, desc_lines, meta, color):
    col = idx % 2  # 0 = left, 1 = right
    left_pad = 0 if col == 0 else GAP / 2
    right_pad = GAP / 2 if col == 0 else 0
    delay = 4.5 + idx * 0.12
    body = f"""
<rect width="{REPO_W}" height="{REPO_H}" rx="14" fill="{PAPER}"/>
<g class="r" {d(delay)}>
  <rect x="26" y="30" width="8" height="8" rx="2" fill="{color}"/>
  <text x="42" y="39" font-family="{SANS}" font-weight="600" font-size="18" fill="{INK}">{escape(name)}</text>
  {text_lines(26, 74, desc_lines, 22, f'font-family="{SANS}" font-size="14" fill="{INK_SOFT}"')}
  <text x="26" y="{REPO_H - 24}" font-family="{MONO}" font-size="12" fill="{MUTED}">{escape(meta)}</text>
  <text x="{REPO_W - 26}" y="{REPO_H - 24}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{color}">&#8599;</text>
</g>
"""
    write(
        f"repo-{name}.svg",
        svg(REPO_W, REPO_H, body, ["sans", "sans-b", "mono"], f"{name}", left=left_pad, right=right_pad),
    )


def section_title(text, italic, theme):
    fg = "#e6edf3" if theme == "dark" else INK
    body = (
        f'<text class="r" {d(4.3)} x="2" y="46" font-family="{KSERIF}" font-size="32" fill="{fg}">{escape(text)}</text>'
    )
    write(f"title-coding-{theme}.svg", svg(W, 64, body, ["serif", "serif-i"], f"{text} {italic}", bottom=0))


# ---- 5 · emerald teal contribution graph --------------------------------------
TEAL = [PAPER_DEEP, "#ccfbf1", "#5eead4", "#14b8a6", PRIMARY, "#115e59"]


def level_for(c):
    return 0 if c == 0 else 1 if c == 1 else 2 if c <= 2 else 3 if c <= 4 else 4 if c <= 7 else 5


def heatmap(data):
    days = data["days"]
    first = datetime.date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7  # sunday = 0
    cell, step, gx, gy = 12, 15, 44, 96
    cells, months, seen = [], [], set()
    for i, day in enumerate(days):
        k = i + lead
        col, row = divmod(k, 7)
        date = datetime.date.fromisoformat(day["date"])
        if date.day <= 7 and (date.year, date.month) not in seen and row == 0:
            seen.add((date.year, date.month))
            months.append((col, date.strftime("%b")))
        c = day["count"]
        delay = 1.0 + col * 0.03 + row * 0.02
        cells.append(
            f'<rect class="p" style="animation-delay:{delay:.2f}s" x="{gx + col * step}" y="{gy + row * step}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{TEAL[level_for(c)]}">'
            f'<title>{day["date"]}: {c} contribution{"s" if c != 1 else ""}</title></rect>'
        )
    ncols = (len(days) + lead + 6) // 7
    right = gx + ncols * step - 3
    labels = "".join(
        f'<text x="{gx + col * step}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">{m}</text>'
        for col, m in months if col < ncols - 12
    )
    legend_x = right - len(TEAL) * 14
    legend = "".join(
        f'<rect x="{legend_x + i * 14}" y="{gy + 7 * step + 6}" width="11" height="11" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(TEAL)
    )
    h = gy + 7 * step + 44
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<text class="r" {d(0.8)} x="42" y="62" font-family="{SERIF}" font-size="34" fill="{INK}">{data["total_contributions"]:,} <tspan font-style="italic" fill="{PRIMARY}">contributions</tspan></text>
<text class="f" {d(0.8)} x="{right}" y="60" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">LAST 12 MONTHS</text>
{''.join(cells)}
<g class="f" {d(2.4)}>{labels}
<text x="{legend_x - 8}" y="{gy + 7 * step + 16}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{MUTED}">less</text>
{legend}
<text x="{legend_x + len(TEAL) * 14 + 2}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">more</text></g>
"""
    write("heatmap.svg", svg(W, h, body, ["serif", "serif-i", "mono"],
                             f'Contribution graph: {data["total_contributions"]:,} contributions in the last year'))


if __name__ == "__main__":
    data = json.load(open(DATA))
    hero()
    heatmap(data)
    activity(data)
    tile("focus-vision", "비전 · AI", PRIMARY, "#ffffff", "컴퓨터", "비전",
         ["YOLO11n 안전벨트 자동 라벨링·탐지,", "OpenCV·PyTorch 기반 영상 인식."], 3.1, 0)
    tile("focus-research", "연구", SECONDARY, "#ffffff", "연구", "개발",
         ["OSL/TL 연대 해석 도구 및 연구용", "데이터 분석·웹 시스템 개발."], 3.35, 1)
    tile("focus-stack", "핵심 스택", TERTIARY, INK, "10+", "skills",
         ["Python · R · JS · PHP · PyTorch", "YOLO11 · OpenCV · FastAPI · Streamlit"], 3.6, 2)
    section_title("대표 프로젝트", "", "dark")
    section_title("대표 프로젝트", "", "light")
    for idx, (name, desc_lines, meta, color) in enumerate(REPOS):
        repo_card(idx, name, desc_lines, meta, color)
