"""Panel con dos radares y cifras en vivo de GitHub.

    GITHUB_TOKEN=<token> python scripts/radar.py

- Radar de habilidades: assets/skills.json (autoevaluación, la editas tú).
- Radar de lenguajes: proporción de código en tus repos públicos (sin forks).
Genera assets/radar-dark.svg y assets/radar-light.svg.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import math
import os
import pathlib
import urllib.request
from xml.sax.saxutils import escape

USER = "Vargas876"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
EXCLUDE = {"CSS", "SCSS", "Shell", "Batchfile", "Dockerfile", "Makefile", "Procfile"}
MAX_LANGS = 6
MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

THEMES = {
    "dark": dict(bg="#0F0E0D", ink="#EDE8DF", muted="#A39D94", line="#2A2725", grid="#3A3633", accent="#FF5B1F"),
    "light": dict(bg="#F4F1EA", ink="#161412", muted="#5E5850", line="#DAD4C9", grid="#CFC8BC", accent="#C2410C"),
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
  }
}"""


def github():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Falta GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme-radar"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    u = body["data"]["user"]
    langs: dict[str, int] = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    kept = sorted(((n, s) for n, s in langs.items() if n not in EXCLUDE), key=lambda kv: -kv[1])[:MAX_LANGS]
    top = kept[0][1] if kept else 1
    return {
        "repos": u["repositories"]["totalCount"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "lang_count": len(langs),
        # El radar escala respecto al lenguaje principal; la etiqueta muestra el % real.
        "langs": [(n, s / top * 100, s / total * 100) for n, s in kept],
    }


def b64(name):
    return base64.b64encode((FONTS / name).read_bytes()).decode()


def radar(cx, cy, r, axes, t, title, note, delay):
    """axes: lista de (etiqueta, valor 0-100, texto del valor)."""
    n = len(axes)
    ang = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
    pt = lambda a, rad: (cx + math.cos(a) * rad, cy + math.sin(a) * rad)
    o = [f'<text class="serif" x="{cx - r - 60}" y="{cy - r - 110}" font-size="34">{escape(title)}</text>',
         f'<text class="sans" x="{cx - r - 60}" y="{cy - r - 86}" font-size="13">{escape(note)}</text>']
    for k in range(1, 5):
        ring = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(a, r * k / 4) for a in ang))
        o.append(f'<polygon points="{ring}" fill="none" stroke="{t["grid"] if k == 4 else t["line"]}"/>')
    for a in ang:
        x, y = pt(a, r)
        o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{t["line"]}"/>')
    shape = [pt(a, r * max(v, 4) / 100) for a, (_, v, _) in zip(ang, axes)]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in shape)
    o.append(f'<g class="grow" style="animation-delay:{delay}s;transform-origin:{cx}px {cy}px">'
             f'<polygon points="{pts}" fill="{t["accent"]}" fill-opacity=".16" stroke="{t["accent"]}" stroke-width="1.6" stroke-linejoin="round"/>')
    for x, y in shape:
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{t["accent"]}"/>')
    o.append("</g>")
    for a, (label, _, val) in zip(ang, axes):
        x, y = pt(a, r + 26)
        c = math.cos(a)
        anchor = "middle" if abs(c) < .3 else ("start" if c > 0 else "end")
        dy = -8 if math.sin(a) < -.5 else (14 if math.sin(a) > .5 else 4)
        o.append(f'<text class="sans ink" x="{x:.1f}" y="{y + dy:.1f}" font-size="14" text-anchor="{anchor}">{escape(label)}'
                 f'<tspan class="sans" dx="6" font-size="12">{escape(val)}</tspan></text>')
    return o


def render(theme, skills, gh, today):
    t = THEMES[theme]
    W, H = 1200, 640
    ease = "cubic-bezier(.16,1,.3,1)"
    css = f"""
@font-face{{font-family:'IS';src:url(data:font/woff2;base64,{b64('instrument-serif-400-latin.woff2')}) format('woff2');}}
@font-face{{font-family:'GS';font-weight:100 900;src:url(data:font/woff2;base64,{b64('geist-latin.woff2')}) format('woff2');}}
.serif{{font-family:'IS',Georgia,serif;fill:{t['ink']};}}
.sans{{font-family:'GS','Segoe UI',Helvetica,Arial,sans-serif;fill:{t['muted']};font-variant-numeric:tabular-nums;}}
.ink{{fill:{t['ink']};}}
.grow{{opacity:0;transform:scale(.2);animation:grow 1.4s {ease} forwards;}}
@keyframes grow{{to{{opacity:1;transform:scale(1)}}}}
@media (prefers-reduced-motion: reduce){{.grow{{animation:none;opacity:1;transform:none}}}}
"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
         "<title>Radar de habilidades y lenguajes de Juan Esteban Vargas</title>",
         f"<style>{css}</style>", f'<rect width="{W}" height="{H}" rx="18" fill="{t["bg"]}"/>']
    sk = [(a["label"], a["value"], str(a["value"])) for a in skills["axes"]]
    lg = [(n, v, f"{pct:.0f}%") for n, v, pct in gh["langs"]]
    o += radar(340, 370, 140, sk, t, "Habilidades", "Autoevaluación, de 0 a 100", .2)
    o += radar(860, 370, 140, lg, t, "Lenguajes", "Proporción de código en repos públicos", .45)
    o.append(f'<line x1="40" y1="{H - 64}" x2="{W - 40}" y2="{H - 64}" stroke="{t["line"]}"/>')
    stats = f'{gh["repos"]} repos públicos   ·   {gh["contribs"]} contribuciones en el último año   ·   {gh["lang_count"]} lenguajes'
    o.append(f'<text class="sans ink" x="40" y="{H - 28}" font-size="15">{escape(stats)}</text>')
    o.append(f'<text class="sans" x="{W - 40}" y="{H - 28}" font-size="13" text-anchor="end">'
             f'Actualizado {today.day} {MONTHS[today.month - 1]} {today.year}</text>')
    o.append("</svg>")
    return "".join(o)


def main():
    skills = json.loads((ASSETS / "skills.json").read_text(encoding="utf-8"))
    gh = github()
    today = dt.date.today()
    for theme in THEMES:
        (ASSETS / f"radar-{theme}.svg").write_text(render(theme, skills, gh, today), encoding="utf-8")
    print(json.dumps(gh, ensure_ascii=False))


if __name__ == "__main__":
    main()
