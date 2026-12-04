"""Un muñequito en pixel art (con gafas, como tú) camina sobre tu gráfico de
contribuciones del último año; cada columna se enciende cuando pasa por encima
y al final suelta un «git push».

    python scripts/contrib_walk.py

Genera assets/walk-dark.svg y assets/walk-light.svg.
"""
from __future__ import annotations

import base64
import pathlib
import re
import urllib.request

USER = "Vargas876"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"

W, H = 1200, 370
CELL, GAP = 14, 4
PX = 4                 # tamaño de cada píxel del muñequito
DUR = 18.0             # segundos por vuelta completa
EASE = "cubic-bezier(.16,1,.3,1)"
LEVEL_OPACITY = {1: .32, 2: .55, 3: .78, 4: 1}  # niveles 1-4 de GitHub, en naranja

THEMES = {
    "dark": dict(bg="#0D1117", ink="#E6EDF3", muted="#9198A1", empty="#1A2029", accent="#FF5B1F",
                 hair="#6B4A38", skin="#E9B994", glass="#E6EDF3", pants="#6E7681", shoe="#E6EDF3", pop="1.5"),
    "light": dict(bg="#FFFFFF", ink="#1F2328", muted="#59636E", empty="#EFF2F5", accent="#C2410C",
                  hair="#3A2A22", skin="#D9A57E", glass="#1F2328", pants="#59636E", shoe="#1F2328", pop=".8"),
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

MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fetch():
    """Lee el calendario público del perfil: es exactamente lo que ven los
    visitantes (si activas «Private contributions» en GitHub, también cuenta
    las privadas, de forma anónima). No necesita token."""
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "profile-readme-walk"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8")
    counts = {}
    for target, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        m = re.match(r"\s*(\d[\d,]*) contribution", text)
        counts[target] = int(m.group(1).replace(",", "")) if m else 0
    weeks: dict[int, list] = {}
    for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', td))
        wd, wk = (int(x) for x in re.match(r"contribution-day-component-(\d+)-(\d+)", attr["id"]).groups())
        weeks.setdefault(wk, []).append({
            "date": attr["data-date"], "weekday": wd, "level": int(attr["data-level"]),
            "contributionCount": counts.get(attr["id"], 0)})
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
    total = int(total.group(1).replace(",", "")) if total else sum(d["contributionCount"] for w in weeks.values() for d in w)
    return total, [sorted(weeks[k], key=lambda d: d["weekday"]) for k in sorted(weeks)]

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
         f"<style>{css}</style>",
         f'<text class="serif" x="{gx}" y="72" font-size="40">Un año de código</text>',
         f'<text class="sans" x="{gx + gw}" y="70" font-size="15" text-anchor="end">'
         f'<tspan style="fill:{t["ink"]}">{total}</tspan> contribuciones en el último año</text>']

    # Cuadrícula: cada columna salta cuando el muñequito pasa por encima.
    for c, week in enumerate(weeks):
        x = gx + c * (CELL + GAP)
        delay = ((x + CELL / 2) - (start_x + char_w / 2)) / span * DUR
        cells = []
        for d in week:
            y = gy + d["weekday"] * (CELL + GAP)
            fill, op = (t["empty"], 1) if d["level"] == 0 else (t["accent"], LEVEL_OPACITY[d["level"]])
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

    # Meses debajo, días a la izquierda y leyenda, como el calendario de GitHub.
    ly = gy + 7 * (CELL + GAP) + 22
    last = None
    for c, week in enumerate(weeks):
        month = int(week[0]["date"][5:7])
        if month != last and c < cols - 2:
            if last is not None or int(week[0]["date"][8:]) <= 7:
                o.append(f'<text class="sans" x="{gx + c * (CELL + GAP):.1f}" y="{ly}" font-size="13">{MONTHS[month - 1]}</text>')
            last = month
    for wd, name in ((1, "lun"), (3, "mié"), (5, "vie")):
        o.append(f'<text class="sans" x="{gx - 10}" y="{gy + wd * (CELL + GAP) + 11}" font-size="12" text-anchor="end">{name}</text>')
    lx, ly = gx + gw - 5 * (CELL + GAP) - 30, ly + 34
    o.append(f'<text class="sans" x="{lx - 8}" y="{ly}" font-size="12" text-anchor="end">Menos</text>')
    for i in range(5):
        fill, op = (t["empty"], 1) if i == 0 else (t["accent"], LEVEL_OPACITY[i])
        o.append(f'<rect x="{lx + i * (CELL + GAP):.1f}" y="{ly - 12}" width="{CELL}" height="{CELL}" rx="3" fill="{fill}" opacity="{op}"/>')
    o.append(f'<text class="sans" x="{lx + 5 * (CELL + GAP) + 4:.1f}" y="{ly}" font-size="12">Más</text>')
    o.append("</svg>")
    return "".join(o)


def main():
    total, weeks = fetch()
    for theme in THEMES:
        (ASSETS / f"walk-{theme}.svg").write_text(render(theme, total, weeks), encoding="utf-8")
    print(f"{total} contribuciones, {len(weeks)} semanas")


if __name__ == "__main__":
    main()
