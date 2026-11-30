#!/usr/bin/env python3
"""Generate every WeHexa image asset (Android, iOS, Web/Desktop) from assets/src/*.svg.

Usage: python3 scripts/make_assets.py
Needs: rsvg-convert (librsvg), Pillow.
Output: assets/generated/
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "src"
OUT = ROOT / "assets" / "generated"
BRAND = json.loads((ROOT / "brand.json").read_text())


def svg_png(svg: Path, size: int, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), str(svg), "-o", str(out)], check=True)
    return out


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def circle_crop(img: Image.Image) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, img.size[0] - 1, img.size[1] - 1), fill=255)
    res = img.convert("RGBA")
    res.putalpha(mask)
    return res


def gradient_strip(width: int, stops):
    """Horizontal multi-stop gradient as a list of RGB tuples."""
    cols = [hex_rgb(s) for s in stops]
    seg = len(cols) - 1
    out = []
    for x in range(width):
        t = x / max(1, width - 1) * seg
        i = min(int(t), seg - 1)
        f = t - i
        a, b = cols[i], cols[i + 1]
        out.append(tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3)))
    return out


def recolor_glow(src: Path, dst: Path, stops, dark: bool):
    """Keep the soft arc shape of Element's onboarding glow, repaint it in Hexagon colours."""
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    strip = gradient_strip(w, stops)
    px = im.load()
    out = Image.new("RGBA", (w, h))
    opx = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            cr, cg, cb = strip[x]
            if dark:
                # dark variant is opaque: colourfulness carries the shape, the grey floor is kept
                m = min(r, g, b)
                k = min(1.0, (max(r, g, b) - m) / 255 * 1.6)
                opx[x, y] = (round(m + (cr - m) * k), round(m + (cg - m) * k), round(m + (cb - m) * k), a)
            else:
                # light variant is opaque on white: distance from white carries the shape
                k = 1 - min(r, g, b) / 255
                k = min(1.0, k / 0.75)
                opx[x, y] = (round(255 + (cr - 255) * k), round(255 + (cg - 255) * k), round(255 + (cb - 255) * k), a)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)


def main():
    if not shutil.which("rsvg-convert"):
        sys.exit("rsvg-convert is required (apt install librsvg2-bin / brew install librsvg)")
    if OUT.exists():
        shutil.rmtree(OUT)
    tmp = OUT / "_tmp"
    full = SRC / "icon-full.svg"
    fg = SRC / "android-foreground.svg"
    mono = SRC / "android-monochrome.svg"

    # ---------- Android ----------
    a = OUT / "android"
    dens = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
    for d, k in dens.items():
        legacy = int(48 * k)
        adaptive = int(108 * k)
        base = a / f"mipmap-{d}"
        base.mkdir(parents=True, exist_ok=True)
        sq = Image.open(svg_png(full, legacy, tmp / f"full_{legacy}.png")).convert("RGBA")
        # legacy launcher icons: rounded square + circle
        m = Image.new("L", sq.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, legacy - 1, legacy - 1), radius=int(legacy * 0.22), fill=255)
        rsq = sq.copy()
        rsq.putalpha(m)
        rsq.save(base / "ic_launcher.webp", "WEBP", lossless=True)
        circle_crop(sq).save(base / "ic_launcher_round.webp", "WEBP", lossless=True)
        Image.open(svg_png(fg, adaptive, tmp / f"fg_{adaptive}.png")).save(base / "ic_launcher_foreground.webp", "WEBP", lossless=True)
        Image.open(svg_png(mono, adaptive, tmp / f"mono_{adaptive}.png")).save(base / "ic_launcher_monochrome.webp", "WEBP", lossless=True)
    svg_png(full, 512, a / "ic_launcher-playstore.png")
    # in-app logo (circle, 330 px @xxhdpi) and FOSS logo (113 px)
    big = Image.open(svg_png(full, 330, tmp / "logo330.png"))
    for sub in ("drawable-xxhdpi", "drawable-night-xxhdpi"):
        (a / sub).mkdir(parents=True, exist_ok=True)
        circle_crop(big).save(a / sub / "element_logo.png")
    circle_crop(Image.open(svg_png(full, 113, tmp / "logo113.png"))).save(a / "drawable-xxhdpi" / "element_foss_logo.png")

    # ---------- iOS ----------
    i = OUT / "ios"
    icon1024 = Image.open(svg_png(full, 1024, tmp / "full1024.png")).convert("RGB")  # App Store icons must have no alpha
    (i).mkdir(parents=True, exist_ok=True)
    icon1024.save(i / "AppIcon-1024.png")
    circle_crop(Image.open(svg_png(full, 330, tmp / "ios330.png"))).save(i / "AppLogo-330.png")
    # vector app logo (circle) as PDF for the asset catalog
    circ = (SRC / "icon-full.svg").read_text().replace(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">',
        '<svg xmlns="http://www.w3.org/2000/svg" width="111" height="111" viewBox="0 0 1024 1024">'
        '<clipPath id="c"><circle cx="512" cy="512" r="512"/></clipPath><g clip-path="url(#c)">').replace("</svg>", "</g></svg>")
    (tmp / "logo-circle.svg").write_text(circ)
    subprocess.run(["rsvg-convert", "-f", "pdf", str(tmp / "logo-circle.svg"), "-o", str(i / "app-logo.pdf")], check=True)

    # ---------- Web / Desktop ----------
    w = OUT / "web"
    w.mkdir(parents=True, exist_ok=True)
    for s in (16, 24, 32, 48, 64, 96, 128, 180, 192, 256, 512, 1024):
        svg_png(full, s, w / f"icon-{s}.png")
    Image.open(w / "icon-256.png").save(w / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    shutil.copy(full, w / "icon.svg")
    shutil.copy(SRC / "logo-wordmark.svg", w / "logo.svg")
    shutil.copy(SRC / "glyph.svg", w / "glyph.svg")
    # round logo (Element web auth header / desktop) and Open Graph card
    shutil.copy(tmp / "logo-circle.svg", w / "logo-circle.svg")
    og = Image.new("RGB", (1200, 630), hex_rgb(BRAND["colors"]["mist"]))
    subprocess.run(["rsvg-convert", "-w", "900", str(SRC / "logo-wordmark.svg"), "-o", str(tmp / "og.png")], check=True)
    mark = Image.open(tmp / "og.png").convert("RGBA")
    og.paste(mark, ((1200 - mark.width) // 2, (630 - mark.height) // 2), mark)
    og.save(w / "opengraph.png")
    # macOS .icns / Windows .ico for Electron
    try:
        icns = w / "icon.icns"
        Image.open(w / "icon-1024.png").save(icns)
    except Exception as e:  # Pillow without icns writer
        print("warn: icns not generated:", e)
    Image.open(w / "icon-256.png").save(w / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    shutil.rmtree(tmp)
    print("assets written to", OUT)


if __name__ == "__main__":
    main()
