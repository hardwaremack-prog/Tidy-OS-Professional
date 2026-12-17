#!/usr/bin/env python3
"""Draws the Tidy OS Professional logo and everything made from it (needs Chrome or Chromium and Playwright)."""
import pathlib, sys
from playwright.sync_api import sync_playwright
OUT = pathlib.Path(__file__).resolve().parent.parent / "art"

DEFS = """<defs>
<linearGradient id="tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a7be0"/><stop offset=".55" stop-color="#0055aa"/><stop offset="1" stop-color="#003a7a"/></linearGradient>
<linearGradient id="w" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cdd8e6"/></linearGradient>
<linearGradient id="y" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe873"/><stop offset="1" stop-color="#ffc21a"/></linearGradient>
<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="7" stdDeviation="7" flood-color="#00152e" flood-opacity=".45"/></filter>
</defs>"""


def block(x, y, s, f):
    e, d = {"w": ("#fff", "#9fb1c7"), "y": ("#fff6c2", "#d99400")}[f]
    b = s * .085
    return (f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{s*.13}" fill="{d}"/>'
            f'<rect x="{x}" y="{y}" width="{s}" height="{s-b}" rx="{s*.13}" fill="{e}"/>'
            f'<rect x="{x+b*.6}" y="{y+b*.7}" width="{s-b*1.2}" height="{s-b*2}" rx="{s*.1}" fill="url(#{f})"/>')


def mark(ox=0, oy=0, k=1, waves=True):
    """The TidyOS five-block T, top block lit, with the radio waves."""
    s, g = 100, 9
    t = [(-1, 0, "w"), (0, 0, "y"), (1, 0, "w"), (0, 1, "w"), (0, 2, "w")]
    bl = "".join(block(256 - s/2 + c*(s+g), 150 + r*(s+g), s, f) for c, r, f in t)
    wv = ""
    if waves:
        import math
        for n, (r, o) in enumerate(((46, 1), (80, .8), (114, .55))):
            a = math.radians(46)
            p = f'M{256-r*math.sin(a):.1f} {134-r*math.cos(a):.1f} A{r} {r} 0 0 1 {256+r*math.sin(a):.1f} {134-r*math.cos(a):.1f}'
            wv += f'<path d="{p}" fill="none" stroke="#ffd84d" stroke-width="17" stroke-linecap="round" opacity="{o}"/>'
    return f'<g transform="translate({ox} {oy}) scale({k})"><g transform="translate(0 {22 if waves else -60})">{wv}<g filter="url(#sh)">{bl}</g></g></g>'


def svg(w, h, body): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{DEFS}{body}</svg>'


TILE = '<rect x="10" y="10" width="492" height="492" rx="104" fill="url(#tile)"/><path d="M114 10h284a104 104 0 0 1 104 104v96C380 250 132 250 10 210v-96A104 104 0 0 1 114 10z" fill="url(#sheen)"/>'
icon = svg(512, 512, TILE + mark(20, 8, .92))
bare = svg(512, 512, mark())
small = svg(512, 512, '<rect x="10" y="10" width="492" height="492" rx="104" fill="url(#tile)"/>' + mark(-82, -78, 1.32, False))
FONT = "'Inter','Nunito Sans','DejaVu Sans',sans-serif"


def words(x, y, k=1, sub=True, anchor="start"):
    return (f'<g font-family="{FONT}" fill="#fff" text-anchor="{anchor}"><text x="{x}" y="{y}" font-size="{150*k}" font-weight="800" letter-spacing="{-4*k}">Tidy OS</text>'
            + (f'<text x="{x+4*k}" y="{y+104*k}" font-size="{55*k}" font-weight="600" fill="#ffd84d" letter-spacing="{5.2*k}">PROFESSIONAL</text>' if sub else "") + '</g>')


BG = """<defs><radialGradient id="bg" cx=".5" cy=".38" r=".85"><stop offset="0" stop-color="#1670cf"/><stop offset=".5" stop-color="#0055aa"/><stop offset="1" stop-color="#002a5c"/></radialGradient></defs><rect width="100%" height="100%" fill="url(#bg)"/>"""


def wall(w, h):
    import math
    k = h / 1080
    rings = "".join(f'<circle cx="{w*.5}" cy="{h*.40}" r="{(260+n*150)*k}" fill="none" stroke="#fff" stroke-opacity="{.085-.008*n}" stroke-width="{2.2*k}"/>' for n in range(9))
    sq = "".join(f'<rect x="{(x*w)-s*k/2}" y="{y*h-s*k/2}" width="{s*k}" height="{s*k}" rx="{s*k*.13}" fill="#fff" opacity="{o}" transform="rotate({r} {x*w} {y*h})"/>'
                 for x, y, s, o, r in ((.08, .82, 190, .05, 12), (.17, .93, 120, .04, -9), (.93, .2, 220, .045, -14), (.86, .06, 120, .04, 9), (.95, .88, 150, .035, 20), (.05, .12, 100, .03, -20)))
    return svg(w, h, BG + rings + sq + mark(w*.5 - 256*.82*k, h*.40 - 290*.82*k, .82*k) + words(w*.5, h*.72, .62*k, anchor="middle"))


files = {"logo.svg": icon, "logo-bare.svg": bare, "logo-small.svg": small,
         "banner.svg": svg(1200, 420, BG.replace('100%"', '100%" rx="28"', 1) + mark(70, 2, .8) + words(530, 208, 1))}
OUT.mkdir(exist_ok=True)
for n, t in files.items():
    (OUT / n).write_text(t)
with sync_playwright() as p:
    import shutil
    b = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), args=["--no-sandbox"])

    def png(name, code, w, h, vw, vh):
        g = b.new_page(viewport={"width": w, "height": h})
        g.set_content(f'<style>*{{margin:0}}svg{{width:{w}px;height:{h}px;display:block}}</style>' + code)
        g.screenshot(path=str(OUT / name), omit_background=True); g.close()
    for s in (512, 256, 128, 64): png(f"logo-{s}.png", icon, s, s, 512, 512)
    for s in (96, 48, 32, 24): png(f"menu-{s}.png", small, s, s, 512, 512)
    png("boot-mark.png", bare, 340, 340, 512, 512)
    wm = svg(1000, 280, words(500, 140, 1, anchor="middle"))
    png("boot-words.png", wm, 560, 157, 1000, 280)
    png("banner.png", files["banner.svg"], 1200, 420, 1200, 420)
    png("wallpaper.png", wall(3840, 2160), 3840, 2160, 3840, 2160)
from PIL import Image
Image.open(OUT / "wallpaper.png").convert("RGB").save(OUT / "wallpaper.jpg", quality=90); (OUT / "wallpaper.png").unlink()
