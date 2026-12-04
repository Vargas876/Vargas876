"""Terminal animada: se escriben comandos y aparecen sus respuestas, como si
alguien la estuviera usando en vivo.

    python scripts/whoami.py [carpeta_de_salida]

Genera whoami-dark.svg y whoami-light.svg (por defecto en assets/).
"""
from __future__ import annotations

import base64
import pathlib
import sys
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "assets"

W = 1200
FS = 18                  # tamaño de letra
CW = FS * 0.6            # ancho de un carácter en JetBrains Mono
LH = 30                  # alto de línea
TYPE = 0.045             # segundos por carácter tecleado
PAUSE = 0.45             # pausa antes de mostrar la respuesta
GAP = 0.55               # pausa antes del siguiente comando
X0, Y0 = 48, 96

PROMPT = "juan@vargas876:~$ "

# (comando, [líneas de respuesta]); cada respuesta es una lista de (texto, estilo).
SESSION = [
    ("whoami", [[("Juan Esteban Vargas", "ink"), (" — full stack developer, frontend first", "muted")]]),
    ("cat ubicacion.txt", [[("Duitama, Boyacá", "ink"), ("  ·  Ingeniería de Sistemas, UPTC", "muted")]]),
    ("ls sitios/", [[("invmuvar.com/", "acc"), ("   ", "muted"), ("maive/", "acc"), ("   ", "muted"),
                     ("cellphone-store.com/", "acc"), ("   ", "muted"), ("cafe-uptc/", "acc")]]),
    ("cat stack.txt", [[("React · Next.js · TypeScript · Node · Supabase", "ink")]]),
    ("git status", [[("En la rama main: ", "muted"), ("haciendo prácticas profesionales", "acc")],
                    [("Nada pendiente, listo para el siguiente reto.", "muted")]]),
]

THEMES = {
    "dark": dict(ink="#E6EDF3", muted="#9198A1", line="#30363D", acc="#FF5B1F", prompt="#7EE787", dot="#3D444D"),
    "light": dict(ink="#1F2328", muted="#59636E", line="#D1D9E0", acc="#C2410C", prompt="#1A7F37", dot="#C8D1DA"),
}


def b64(name):
    return base64.b64encode((FONTS / name).read_bytes()).decode()


def render(theme):
    t = THEMES[theme]
    o, defs, t_now, y = [], [], 0.4, Y0
    for i, (cmd, answer) in enumerate(SESSION):
        # Prompt visible desde que empieza su turno; el comando se teclea carácter a carácter.
        o.append(f'<text class="m" x="{X0}" y="{y}" style="fill:{t["prompt"]};opacity:0;'
                 f'animation:show 0s linear {t_now:.2f}s forwards">{escape(PROMPT)}</text>')
        cx = X0 + len(PROMPT) * CW
        dur = len(cmd) * TYPE
        defs.append(f'<clipPath id="c{i}"><rect x="{cx}" y="{y - LH + 6}" height="{LH}" width="0" '
                    f'style="animation:type{i} {dur:.2f}s steps({len(cmd)}) {t_now:.2f}s forwards"/></clipPath>')
        defs.append(f'@keyframes type{i}{{to{{width:{len(cmd) * CW:.1f}px}}}}')
        o.append(f'<text class="m" x="{cx}" y="{y}" clip-path="url(#c{i})" style="fill:{t["ink"]}">{escape(cmd)}</text>')
        t_now += dur + PAUSE
        y += LH
        for line in answer:
            spans = "".join(f'<tspan style="fill:{t[s]}">{escape(txt)}</tspan>' for txt, s in line)
            o.append(f'<text class="m" x="{X0}" y="{y}" xml:space="preserve" style="opacity:0;'
                     f'animation:show .25s ease-out {t_now:.2f}s forwards">{spans}</text>')
            y += LH
        t_now += GAP
        y += 8
    # Prompt final con cursor parpadeante.
    o.append(f'<text class="m" x="{X0}" y="{y}" style="fill:{t["prompt"]};opacity:0;'
             f'animation:show 0s linear {t_now:.2f}s forwards">{escape(PROMPT)}</text>')
    o.append(f'<rect x="{X0 + len(PROMPT) * CW + 2:.1f}" y="{y - FS + 2}" width="{CW:.1f}" height="{FS + 2}" '
             f'fill="{t["acc"]}" style="opacity:0;animation:show 0s linear {t_now:.2f}s forwards,'
             f'blink 1s steps(1) {t_now:.2f}s infinite"/>')
    H = y + 36

    keyframes = "".join(d for d in defs if d.startswith("@"))
    clips = "".join(d for d in defs if not d.startswith("@"))
    css = f"""
@font-face{{font-family:'JB';font-weight:100 800;src:url(data:font/woff2;base64,{b64('jetbrains-mono-latin.woff2')}) format('woff2');}}
.m{{font-family:'JB',ui-monospace,Consolas,monospace;font-size:{FS}px;}}
@keyframes show{{to{{opacity:1}}}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
{keyframes}
@media (prefers-reduced-motion: reduce){{text,rect{{animation:none!important;opacity:1!important}}clipPath rect{{width:100%!important}}}}
"""
    head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
            "<title>Terminal: whoami — Juan Esteban Vargas, full stack developer en Duitama, haciendo prácticas profesionales</title>",
            f"<style>{css}</style><defs>{clips}</defs>",
            # Marco mínimo: solo un borde fino y la barra con los tres puntos, sin fondo propio.
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="{t["line"]}"/>',
            f'<line x1="0" y1="48" x2="{W}" y2="48" stroke="{t["line"]}"/>']
    for k in range(3):
        head.append(f'<circle cx="{28 + k * 22}" cy="24" r="6" fill="{t["acc"] if k == 0 else t["dot"]}"/>')
    head.append(f'<text class="m" x="{W / 2}" y="30" text-anchor="middle" style="font-size:14px;fill:{t["muted"]}">'
                f'juan@vargas876 — zsh</text>')
    return "".join(head + o) + "</svg>"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (OUT / f"whoami-{theme}.svg").write_text(render(theme), encoding="utf-8")
    print("ok", OUT)


if __name__ == "__main__":
    main()
