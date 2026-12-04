"""Un muñequito en pixel art (con gafas, como tú) camina sobre tu gráfico de
contribuciones del último año; cada columna se enciende cuando pasa por encima
y al final suelta un «git push».

    GITHUB_TOKEN=<token> python scripts/contrib_walk.py

Genera assets/walk-dark.svg y assets/walk-light.svg.
"""
from __future__ import annotations

import base64
import json
import os
import pathlib
import urllib.request

USER = "Vargas876"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"

W, H = 1200, 330
CELL, GAP = 14, 4
PX = 4                 # tamaño de cada píxel del muñequito
DUR = 18.0             # segundos por vuelta completa
EASE = "cubic-bezier(.16,1,.3,1)"

THEMES = {
    "dark": dict(bg="#0F0E0D", ink="#EDE8DF", muted="#A39D94", empty="#24211F", accent="#FF5B1F",
                 hair="#6B4A38", skin="#E9B994", glass="#EDE8DF", pants="#7D766D", shoe="#EDE8DF", pop="1.5"),
    "light": dict(bg="#F4F1EA", ink="#161412", muted="#5E5850", empty="#E4DED3", accent="#C2410C",
                  hair="#3A2A22", skin="#D9A57E", glass="#161412", pants="#5E5850", shoe="#161412", pop=".8"),
}

# Sprite de 10×14. H pelo, S piel, G gafas, T camiseta, P pantalón, B zapatos.
BODY = [
    "...HHHH...",
    "..HHHHHH..",
    ".HHHHHHHH.",
    ".HSSSSSSH.",
    ".GGGSSGGG.",
    ".SGGSSGGS.",
    "..SSSSSS..",
    "..TTTTTT..",
    ".TTTTTTTT.",
    "STTTTTTTTS",
    ".TTTTTTTT.",
]
LEGS_A = ["..PP..PP..", ".PP....PP.", "BB......BB"]
LEGS_B = ["...PPPP...", "...PPPP...", "...BBBB..."]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount weekday } }
      }
    }
  }
}"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Falta GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme-walk"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [w["contributionDays"] for w in cal["weeks"]]


def b64(name):
    return base64.b64encode((FONTS / name).read_bytes()).decode()


def sprite(rows, t, y0):
    colors = {"H": t["hair"], "S": t["skin"], "G": t["glass"], "T": t["accent"], "P": t["pants"], "B": t["shoe"]}
    out = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch in colors:
                out.append(f'<rect x="{c * PX}" y="{y0 + r * PX}" width="{PX}" height="{PX}" fill="{colors[ch]}"/>')
    return "".join(out)


def render(theme, total, weeks):
    t = THEMES[theme]
    cols = len(weeks)
    gw = cols * (CELL + GAP) - GAP
    gx = (W - gw) / 2
    gy = 168
    peak = max((d["contributionCount"] for w in weeks for d in w), default=0) or 1

    start_x, end_x = gx - 120, gx + gw + 60          # el muñequito entra y sale de escena
    span = end_x - start_x
    char_w = 10 * PX

    css = f"""
@font-face{{font-family:'IS';src:url(data:font/woff2;base64,{b64('instrument-serif-400-latin.woff2')}) format('woff2');}}
@font-face{{font-family:'GS';font-weight:100 900;src:url(data:font/woff2;base64,{b64('geist-latin.woff2')}) format('woff2');}}
.serif{{font-family:'IS',Georgia,serif;fill:{t['ink']};}}
.sans{{font-family:'GS','Segoe UI',Helvetica,Arial,sans-serif;fill:{t['muted']};font-variant-numeric:tabular-nums;}}
.walker{{animation:walk {DUR}s linear infinite;}}
@keyframes walk{{from{{transform:translateX({start_x:.0f}px)}}to{{transform:translateX({end_x:.0f}px)}}}}
.bob{{animation:bob .36s steps(1) infinite;}}
@keyframes bob{{0%{{transform:translateY(0)}}50%{{transform:translateY(-{PX}px)}}}}
.fa{{animation:fa .36s steps(1) infinite;}} .fb{{animation:fb .36s steps(1) infinite;}}
@keyframes fa{{0%{{opacity:1}}50%{{opacity:0}}}}
@keyframes fb{{0%{{opacity:0}}50%{{opacity:1}}}}
.col{{transform-box:fill-box;transform-origin:center bottom;animation:pop {DUR}s {EASE} infinite;}}
@keyframes pop{{0%{{transform:none;filter:none}}1.2%{{transform:translateY(-6px);filter:brightness({t["pop"]})}}5%{{transform:none;filter:none}}100%{{transform:none}}}}
.gain{{opacity:0;animation:gain {DUR}s {EASE} infinite;}}
@keyframes gain{{0%{{opacity:0;transform:translateY(8px)}}1%{{opacity:1;transform:translateY(0)}}6%{{opacity:0;transform:translateY(-22px)}}100%{{opacity:0}}}}
.bubble{{opacity:0;animation:bubble {DUR}s {EASE} infinite;}}
@keyframes bubble{{0%,84%{{opacity:0;transform:translateY(6px)}}87%,95%{{opacity:1;transform:none}}98%,100%{{opacity:0}}}}
@media (prefers-reduced-motion: reduce){{.walker,.bob,.fa,.fb,.col,.bubble,.gain{{animation:none}}.walker{{transform:translateX({gx + gw - char_w:.0f}px)}}}}
"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
         f"<title>{total} contribuciones en el último año, con un muñequito que las recorre</title>",
         f"<style>{css}</style>", f'<rect width="{W}" height="{H}" rx="18" fill="{t["bg"]}"/>',
         f'<text class="serif" x="{gx}" y="72" font-size="40">Un año de código</text>',
         f'<text class="sans" x="{gx + gw}" y="70" font-size="15" text-anchor="end">'
         f'<tspan style="fill:{t["ink"]}">{total}</tspan> contribuciones en los últimos 12 meses</text>']

    # Cuadrícula: cada columna salta cuando el muñequito pasa por encima.
    for c, week in enumerate(weeks):
        x = gx + c * (CELL + GAP)
        delay = ((x + CELL / 2) - (start_x + char_w / 2)) / span * DUR
        cells = []
        for d in week:
            n = d["contributionCount"]
            y = gy + d["weekday"] * (CELL + GAP)
            if n == 0:
                fill, op = t["empty"], 1
            else:
                fill, op = t["accent"], .35 + .65 * min(n / peak, 1) ** .6
            cells.append(f'<rect x="{x:.1f}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{fill}" opacity="{op:.2f}"/>')
        o.append(f'<g class="col" style="animation-delay:{delay:.2f}s">{"".join(cells)}</g>')
        total_week = sum(d["contributionCount"] for d in week)
        if total_week:  # lo que «recoge» al pasar
            o.append(f'<text class="sans gain" x="{x + CELL / 2:.1f}" y="{gy - 74}" font-size="13" text-anchor="middle" '
                     f'style="fill:{t["accent"]};font-weight:600;animation-delay:{delay:.2f}s">+{total_week}</text>')

    # Muñequito: dos fotogramas de caminata alternándose, con rebote.
    top = gy - (len(BODY) + 3) * PX - 8
    # El bocadillo viaja con él y aparece cuando llega al final del año.
    bx, by = -74, top - 46
    bubble = (f'<g class="bubble"><rect x="{bx}" y="{by}" width="104" height="32" rx="8" fill="{t["ink"]}"/>'
              f'<path d="M{bx + 80} {by + 32} l8 10 l4 -10 z" fill="{t["ink"]}"/>'
              f'<text class="sans" x="{bx + 52}" y="{by + 21}" font-size="14" text-anchor="middle" '
              f'style="fill:{t["bg"]};font-weight:600">git push</text></g>')
    o.append(f'<g class="walker">{bubble}<g class="bob">'
             f'<g class="fa">{sprite(BODY + LEGS_A, t, top)}</g>'
             f'<g class="fb">{sprite(BODY + LEGS_B, t, top)}</g></g></g>')

    ly = gy + 7 * (CELL + GAP) + 26
    o.append(f'<text class="sans" x="{gx}" y="{ly}" font-size="13">Hace un año</text>')
    o.append(f'<text class="sans" x="{gx + gw}" y="{ly}" font-size="13" text-anchor="end">Hoy</text>')
    o.append("</svg>")
    return "".join(o)


def main():
    total, weeks = fetch()
    for theme in THEMES:
        (ASSETS / f"walk-{theme}.svg").write_text(render(theme, total, weeks), encoding="utf-8")
    print(f"{total} contribuciones, {len(weeks)} semanas")


if __name__ == "__main__":
    main()
