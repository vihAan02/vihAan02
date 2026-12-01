#!/usr/bin/env python3
"""Static-layout profile header: "Vihaan" as a field of rotating arrows (IBM Plex Sans Bold shapes), with three
IBM Plex Mono lines below. No video.

Usage:
  python3 tools/video2ascii/name_header.py assets/header-name.svg \
      --fonts "<dir with IBMPlexSans-Bold.woff, IBMPlexMono-Regular.woff, IBMPlexMono-SemiBold.woff>"
"""
import argparse
import base64
import os
import subprocess
import tempfile

W, H = 830, 300
BG, WHITE = "#07070d", "#f4f4f2"
PLEX_MONO = "'IBM Plex Mono', ui-monospace, Menlo, monospace"
LOOP = 13.25            # seconds for the arrows to complete their cycle
NAME, NAME_SIZE = "Vihaan", 190
LINES = [("Applied Math @ UWaterloo", 400), ("building Covalent", 400), ("seeking Summer 2027 internships", 600)]
SIZE, NAME_GAP, LINE_GAP = 16, 28, 9
ARROW_FONT = "IBMPlexSans-Bold.woff"
ARROW_STEP = 6          # px between arrows
ARROW_GROW = 5          # px added around the Plex Bold outline
ARROW_KEYS = 12         # rotation keyframes per loop


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def arrow_field(word, size, baseline, T, fonts_dir):
    """A word in IBM Plex Sans Bold drawn as a grid of arrows that follow a swirling flow field and keep
    rotating through the loop. Returns (svg, bbox)."""
    import math
    here = os.path.dirname(os.path.abspath(__file__))
    tool = os.path.join(here, "raster_text")
    if not os.path.exists(tool):
        subprocess.run(["swiftc", "-O", os.path.join(here, "raster_text.swift"), "-o", tool], check=True)
    with tempfile.TemporaryDirectory() as td:
        raw = os.path.join(td, "m.raw")
        subprocess.run([tool, os.path.join(fonts_dir, ARROW_FONT), word, str(size), str(W), str(H),
                        str(baseline), raw], check=True, capture_output=True)
        m = open(raw, "rb").read()
    def chamfer(inside):
        """3-4 chamfer distance (in thirds of a px) from each inside pixel to the nearest outside one."""
        INF = 10 ** 6
        d = [INF if v else 0 for v in inside]
        for y in range(H):
            for x in range(W):
                i = y * W + x
                if d[i]:
                    if x: d[i] = min(d[i], d[i - 1] + 3)
                    if y: d[i] = min(d[i], d[i - W] + 3)
                    if x and y: d[i] = min(d[i], d[i - W - 1] + 4)
                    if y and x < W - 1: d[i] = min(d[i], d[i - W + 1] + 4)
        for y in range(H - 1, -1, -1):
            for x in range(W - 1, -1, -1):
                i = y * W + x
                if d[i]:
                    if x < W - 1: d[i] = min(d[i], d[i + 1] + 3)
                    if y < H - 1: d[i] = min(d[i], d[i + W] + 3)
                    if x < W - 1 and y < H - 1: d[i] = min(d[i], d[i + W + 1] + 4)
                    if y < H - 1 and x: d[i] = min(d[i], d[i + W - 1] + 4)
        return d

    # thicken the letters a little so every stroke holds several arrows, then measure depth for arrow size
    out_d = chamfer([v < 128 for v in m])
    m = bytes(255 if v >= 128 or out_d[i] <= ARROW_GROW * 3 else 0 for i, v in enumerate(m))
    d = chamfer([v >= 128 for v in m])

    def psi(x, y, t):   # stream function; integer multiples of t keep the loop seamless
        return (math.sin(x / 62 + t) * math.cos(y / 38 - t) + .8 * math.sin((x - 1.3 * y) / 85 - t)
                + .45 * math.cos(x / 31 + y / 47 + 2 * t))

    pts = []
    for y in range(ARROW_STEP // 2, H, ARROW_STEP):
        for x in range(ARROW_STEP // 2, W, ARROW_STEP):
            if m[y * W + x] >= 128 and d[y * W + x] >= 4:
                pts.append((x, y, d[y * W + x] / 3))
    e = 1.0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    rows_ = []
    for x, y, dist in pts:
        angs, mags = [], []
        for k in range(ARROW_KEYS + 1):
            t = 2 * math.pi * k / ARROW_KEYS
            vx = psi(x, y + e, t) - psi(x, y - e, t)
            vy = -(psi(x + e, y, t) - psi(x - e, y, t))
            a_ = math.degrees(math.atan2(vy, vx))
            if angs:   # unwrap so each step turns the short way
                while a_ - angs[-1] > 180: a_ -= 360
                while a_ - angs[-1] < -180: a_ += 360
            angs.append(a_)
            mags.append(math.hypot(vx, vy))
        rows_.append((x, y, dist, angs, sum(mags) / len(mags)))
    ref = sorted(r[4] for r in rows_)[int(len(rows_) * .9)]   # 90th percentile flow speed = full size
    out = []
    for x, y, dist, angs, mg in rows_:
        mag = min(1.0, mg / ref)
        sc = 1.0 * (.35 + .65 * min(1.0, dist / 12)) * (.12 + .88 * mag ** 1.4)
        vals = ";".join(f"{v:.0f}" for v in angs)
        out.append(f'<g transform="translate({x} {y}) scale({sc:.2f})"><use href="#ar">'
                   f'<animateTransform attributeName="transform" type="rotate" values="{vals}" dur="{T:.3f}s" '
                   f'repeatCount="indefinite"/></use></g>')
    return "".join(out), (min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6), len(pts)


def font_face(family, path, weight):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/woff;base64,{b64}) format('woff')}}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fonts", required=True)
    a = ap.parse_args()
    cap = NAME_SIZE * .698
    y = (H - (cap + NAME_GAP + len(LINES) * SIZE + (len(LINES) - 1) * LINE_GAP)) / 2 + cap
    field, _, n = arrow_field(NAME, NAME_SIZE, y, LOOP, a.fonts)
    text = []
    for i, (s, weight) in enumerate(LINES):
        y += (LINE_GAP if i else NAME_GAP) + SIZE
        text.append(f'<text x="{W / 2}" y="{y:.1f}" font-weight="{weight}">{esc(s)}</text>')
    fonts = (font_face("IBM Plex Mono", os.path.join(a.fonts, "IBMPlexMono-Regular.woff"), 400)
             + font_face("IBM Plex Mono", os.path.join(a.fonts, "IBMPlexMono-SemiBold.woff"), 600))
    arrow = (f'<g id="ar"><path d="M-3.3 0H1" stroke="{BG}" stroke-width="2.2" stroke-linecap="round"/>'
             f'<path d="M3.5 0L.4-1.7V1.7Z" fill="{BG}" stroke="{BG}" stroke-width="1.2" stroke-linejoin="round"/>'
             f'<path d="M-3.3 0H1" stroke="{WHITE}" stroke-width=".75" stroke-linecap="round"/>'
             f'<path d="M3.5 0L.4-1.7V1.7Z" fill="{WHITE}"/></g>')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<title>Vihaan</title>
<desc>Vihaan. Applied Math @ UWaterloo, building Covalent, seeking Summer 2027 internships.</desc>
<style>{fonts}</style>
<defs>{arrow}</defs>
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>
{field}
<g text-anchor="middle" font-family="{PLEX_MONO}" font-size="{SIZE}" fill="{WHITE}">{"".join(text)}</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="#30363d"/>
</svg>
"""
    with open(a.out, "w") as f:
        f.write(svg)
    print(f"wrote {a.out}: {len(svg) / 1024:.0f} KB, {n} arrows")


if __name__ == "__main__":
    main()
