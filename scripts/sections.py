"""Títulos de sección con estilo de terminal y el bloque «stack», en SVG para
controlar fuente, espaciado y alineación (el Markdown de GitHub no lo permite).

    python scripts/sections.py

Genera en assets/: title-sitios-*.svg y stack-*.svg (claro y oscuro).
Otros scripts importan `mono_css` y `title_block` para que todos los títulos
del perfil compartan el mismo estilo.
"""
from __future__ import annotations

import base64
import pathlib
import urllib.request
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"

W = 1200
MARGIN = 40            # margen izquierdo y derecho común a todas las piezas

THEMES = {
    "dark": dict(ink="#E6EDF3", muted="#9198A1", line="#30363D", accent="#FF5B1F"),
    "light": dict(ink="#1F2328", muted="#59636E", line="#D1D9E0", accent="#C2410C"),
}

STACK = [
    ("frontend", ["react", "nextjs", "vue", "ts", "js", "tailwind", "html", "css"],
     "React · Next.js · Vue · TypeScript · Tailwind · GSAP"),
    ("backend", ["nodejs", "express", "spring", "java", "python"],
     "Node.js · Express · Spring Boot · Java · Python"),
    ("datos", ["supabase", "mysql", "mongodb"], "Supabase · MySQL · MongoDB"),
    ("flujo", ["git", "github", "vite", "vercel"], "Git · GitHub · Vite · Vercel"),
]


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def mono_css(t: dict) -> str:
    font = _b64((FONTS / "jetbrains-mono-latin.woff2").read_bytes())
    return (f"@font-face{{font-family:'JB';font-weight:100 800;src:url(data:font/woff2;base64,{font}) format('woff2');}}"
            f".mono{{font-family:'JB',ui-monospace,Consolas,monospace;fill:{t['muted']};}}"
            f".cursor{{animation:blink 1.1s steps(1) infinite;}}@keyframes blink{{50%{{opacity:0}}}}"
            f"@media (prefers-reduced-motion: reduce){{.cursor{{animation:none}}}}")


def title_block(t: dict, cmd: str, arg: str = "", note: str = "", y: float = 44, x0: float = MARGIN,
                x1: float = W - MARGIN) -> str:
    """Título como línea de comandos: «$ comando argumento ▍  ·····  # nota»."""
    size, cw = 24, 24 * 0.6
    parts = [f'<text class="mono" x="{x0}" y="{y}" font-size="{size}" font-weight="600">'
             f'<tspan style="fill:{t["accent"]}">$</tspan>'
             f'<tspan dx="{cw:.1f}" style="fill:{t["ink"]}">{escape(cmd)}</tspan>']
    if arg:
        parts.append(f'<tspan dx="{cw:.1f}" font-weight="400">{escape(arg)}</tspan>')
    parts.append("</text>")
    length = 1 + 1 + len(cmd) + (1 + len(arg) if arg else 0)
    parts.append(f'<rect class="cursor" x="{x0 + length * cw + 6:.1f}" y="{y - size + 4}" '
                 f'width="{cw * .9:.1f}" height="{size}" fill="{t["accent"]}"/>')
    if note:
        parts.append(f'<text class="mono" x="{x1}" y="{y - 2}" font-size="14" text-anchor="end"># {escape(note)}</text>')
    parts.append(f'<line x1="{x0}" y1="{y + 18}" x2="{x1}" y2="{y + 18}" stroke="{t["line"]}"/>')
    return "".join(parts)


def svg(t, w, h, body, title, extra_css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f"<title>{escape(title)}</title><style>{mono_css(t)}{extra_css}</style>{body}</svg>")


def icon(name: str, theme: str) -> str:
    url = f"https://skillicons.dev/icons?i={name}&theme={theme}"
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-sections"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return _b64(r.read())


def stack_svg(theme: str) -> str:
    t = THEMES[theme]
    body = [title_block(t, "cat", "stack.yaml", "lo que uso a diario")]
    col_w = (W - 2 * MARGIN) / 2
    size, step = 52, 62
    for i, (key, icons, names) in enumerate(STACK):
        x = MARGIN + (i % 2) * col_w
        y = 116 + (i // 2) * 150
        body.append(f'<text class="mono" x="{x}" y="{y}" font-size="18" font-weight="600">'
                    f'<tspan style="fill:{t["accent"]}">{key}</tspan><tspan>:</tspan></text>')
        for k, name in enumerate(icons):
            body.append(f'<image x="{x + k * step}" y="{y + 16}" width="{size}" height="{size}" '
                        f'href="data:image/svg+xml;base64,{icon(name, theme)}"/>')
        body.append(f'<text class="mono" x="{x}" y="{y + 16 + size + 26}" font-size="14"># {escape(names)}</text>')
    h = 116 + 2 * 150 - 20
    return svg(t, W, h, "".join(body), "Stack: " + " / ".join(n for _, _, n in STACK))


def main():
    for theme, t in THEMES.items():
        (ASSETS / f"title-sitios-{theme}.svg").write_text(
            svg(t, W, 80, title_block(t, "ls", "./sitios-en-produccion", "4 sitios en vivo"),
                "Sitios en producción"), encoding="utf-8")
        (ASSETS / f"stack-{theme}.svg").write_text(stack_svg(theme), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
