"""Banner animado del perfil: una nube de partículas que pasa de tu retrato
(o tu monograma) a los símbolos de tu stack y vuelve, junto a tu ficha.

    python scripts/banner.py

Si existe assets/source/portrait.png (o .jpg) el primer estado es tu retrato
tramado; si no, es el monograma «JV.». Genera assets/banner-dark.svg y
assets/banner-light.svg. Requiere: numpy, scipy, pillow, fonttools, brotli.
"""
from __future__ import annotations

import base64
import io
import pathlib
from xml.sax.saxutils import escape

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy import ndimage
from scipy.optimize import linear_sum_assignment

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"

W, H = 1200, 640
FIELD = 520            # lado del lienzo de partículas
FX, FY = 40, 60        # esquina del lienzo
N = 2400               # partículas
ACCENT_SHARE = 0.07    # proporción de partículas en color de acento
HOLD, MOVE = 2.6, 1.4  # segundos quieto / en tránsito por estado
SEED = 876
# Recorte del retrato en fracciones (izquierda, arriba, derecha, abajo) y umbral
# de brillo a partir del cual una zona conectada al borde se toma como fondo.
PORTRAIT_CROP = (0.03, 0.06, 0.84, 0.73)
BG_THRESHOLD = 150
PORTRAIT_GAMMA = 1.6

NAME = ["Juan Esteban", "Vargas"]
ROLE = "Full stack developer — frontend como oficio"
ROWS = [
    ("Base", "Duitama, Colombia"),
    ("Estudio", "Ingeniería de Sistemas, UPTC"),
    ("Sitios", "INVMUVAR · MAIVE · Cellphone Store · Café UPTC"),
    ("Stack", "React · Next.js · TypeScript · Node"),
    ("Datos", "Supabase · MySQL · MongoDB"),
]
STATUS = "Actualmente haciendo prácticas profesionales"

# Temas que se generan. El claro usa más partículas para que el retrato se lea.
BANNER_THEMES = ("dark", "light")

THEMES = {
    "dark": dict(bg="#0D1117", ink="#E6EDF3", muted="#9198A1", line="#30363D", accent="#FF5B1F", dot="#E6EDF3", n=2400, gamma=1.6),
    "light": dict(bg="#FFFFFF", ink="#1F2328", muted="#59636E", line="#D1D9E0", accent="#C2410C", dot="#1F2328", n=4800, gamma=1.3),
}


# ------------------------------------------------------------------ fuentes
def ttf(name: str) -> io.BytesIO:
    font = TTFont(FONTS / name)
    font.flavor = None
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    return buf


def b64(name: str) -> str:
    return base64.b64encode((FONTS / name).read_bytes()).decode()


SERIF = "instrument-serif-400-latin.woff2"
SANS = "geist-latin.woff2"


# ------------------------------------------------------------------ figuras
def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("L", (FIELD, FIELD), 0)
    return im, ImageDraw.Draw(im)


def text_shape(text: str, font_file: str, size: int, bold: bool = False) -> Image.Image:
    im, d = canvas()
    font = ImageFont.truetype(ttf(font_file), size)
    if bold:
        try:
            font.set_variation_by_axes([800])
        except Exception:
            pass
    box = d.textbbox((0, 0), text, font=font)
    x = (FIELD - (box[2] - box[0])) / 2 - box[0]
    y = (FIELD - (box[3] - box[1])) / 2 - box[1]
    d.text((x, y), text, font=font, fill=255)
    return im


def react_shape() -> Image.Image:
    big = Image.new("L", (FIELD * 2, FIELD * 2), 0)
    c = FIELD
    for angle in (0, 60, 120):
        layer = Image.new("L", big.size, 0)
        ImageDraw.Draw(layer).ellipse((c - 440, c - 168, c + 440, c + 168), outline=255, width=34)
        big = Image.fromarray(np.maximum(np.array(big), np.array(layer.rotate(angle, resample=Image.BICUBIC))))
    ImageDraw.Draw(big).ellipse((c - 74, c - 74, c + 74, c + 74), fill=255)
    return big.resize((FIELD, FIELD), Image.LANCZOS)


def portrait_dither(side: int, invert: bool = False) -> np.ndarray | None:
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = ASSETS / "source" / f"portrait.{ext}"
        if not p.exists():
            continue
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        w, h = im.size
        l, t, r, b = PORTRAIT_CROP
        im = im.crop((int(l * w), int(t * h), int(r * w), int(b * h)))
        im = ImageOps.fit(im, (side, side), Image.LANCZOS, centering=(0.5, 0.4))
        lum = np.array(im.convert("L"), dtype=float)

        # Fondo: zonas claras conectadas con el borde (una pared lisa) se descartan.
        labels, _ = ndimage.label(lum > BG_THRESHOLD)
        edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
        background = np.isin(labels, edge[edge > 0])
        background = ndimage.binary_dilation(background, iterations=1)
        # Quedarse solo con la figura principal (descarta manchas sueltas).
        parts, count = ndimage.label(~background)
        if count > 1:
            sizes = ndimage.sum(np.ones_like(lum), parts, range(1, count + 1))
            background |= parts != (int(np.argmax(sizes)) + 1)

        # Realce: autocontraste solo sobre la figura; la gamma oscurece los medios
        # tonos para que la luz de la cara defina el retrato.
        fg = lum[~background]
        lo, hi = np.percentile(fg, 5), np.percentile(fg, 99.5)
        norm = np.clip((lum - lo) / max(hi - lo, 1), 0, 1)
        # Tema claro: los puntos son oscuros, así que dibujan las sombras.
        tone = (1 - norm if invert else norm) ** PORTRAIT_GAMMA
        tone[background] = 0
        # Tramado Floyd–Steinberg: los tonos claros se vuelven partículas.
        dither = Image.fromarray((tone * 255).astype(np.uint8)).convert("1", dither=Image.Dither.FLOYDSTEINBERG)
        return np.array(dither, dtype=bool)
    return None


def portrait_points(rng: np.random.Generator, invert: bool) -> np.ndarray | None:
    """Un punto por cada píxel claro del tramado. Se elige la resolución cuyo
    número de puntos se acerca más a N, para no perder la trama al muestrear."""
    if portrait_dither(64) is None:
        return None
    side = min(range(90, 260, 4), key=lambda s: abs(int(portrait_dither(s, invert).sum()) - N))
    ys, xs = np.nonzero(portrait_dither(side, invert))
    cell = FIELD / side
    pts = np.stack([xs, ys], axis=1) * cell + cell / 2
    idx = rng.choice(len(pts), size=N, replace=len(pts) < N)
    return pts[idx] + (rng.uniform(-.6, .6, (N, 2)) if len(pts) < N else 0)


def sample(mask: Image.Image, rng: np.random.Generator, n: int | None = None) -> np.ndarray:
    n = n or N
    a = np.array(mask, dtype=float) / 255.0
    ys, xs = np.nonzero(a > 0.5)
    idx = rng.choice(len(xs), size=n, replace=len(xs) < n)
    pts = np.stack([xs[idx], ys[idx]], axis=1).astype(float)
    pts += rng.uniform(-1.2, 1.2, pts.shape)
    return pts


def match(prev: np.ndarray, nxt: np.ndarray) -> np.ndarray:
    """Reordena nxt para que cada partícula viaje la menor distancia posible."""
    cost = ((prev[:, None, :] - nxt[None, :, :]) ** 2).sum(-1)
    _, cols = linear_sum_assignment(cost)
    return nxt[cols]


# ------------------------------------------------------------------ SVG
def path_d(pts: np.ndarray) -> str:
    return "".join(f"M{FX + x:.1f} {FY + y:.1f}h0" for x, y in pts)


def build_states(rng, invert: bool):
    portrait = portrait_points(rng, invert)
    first = ("Hola", portrait) if portrait is not None else ("Juan Vargas", text_shape("JV.", SERIF, 330))
    shapes = [
        first,
        ("React", react_shape()),
        ("TypeScript", text_shape("TS", SANS, 300, bold=True)),
        ("Full stack", text_shape("</>", SANS, 250, bold=True)),
    ]
    clouds = [m if isinstance(m, np.ndarray) else sample(m, rng) for _, m in shapes]
    for i in range(1, len(clouds)):
        clouds[i] = match(clouds[i - 1], clouds[i])
    # El ciclo vuelve al primer estado: reutilizar el orden de partida evita un salto.
    start = rng.uniform(0, FIELD, (N, 2))
    start = match(clouds[0], start)
    return [label for label, _ in shapes], clouds, start


def animate_d(clouds, subset):
    """Valores y tiempos para un ciclo: quieto, viaja, quieto, viaja..."""
    k = len(clouds)
    period = k * (HOLD + MOVE)
    values, times, splines, t = [], [], [], 0.0
    for i in range(k):
        d = path_d(clouds[i][subset])
        values += [d, d]
        times += [t, t + HOLD]
        t += HOLD + MOVE
    values.append(path_d(clouds[0][subset]))
    times.append(period)
    for i in range(len(values) - 1):
        splines.append("0 0 1 1" if i % 2 == 0 else ".7 0 .15 1")
    kt = ";".join(f"{x / period:.4f}" for x in times)
    return period, ";".join(values), kt, ";".join(splines)


def render(theme, labels, clouds, start, rng_mask):
    t = THEMES[theme]
    accent = rng_mask
    ink = ~rng_mask
    ease = "cubic-bezier(.16,1,.3,1)"
    css = f"""
@font-face{{font-family:'IS';src:url(data:font/woff2;base64,{b64(SERIF)}) format('woff2');}}
@font-face{{font-family:'GS';font-weight:100 900;src:url(data:font/woff2;base64,{b64(SANS)}) format('woff2');}}
.serif{{font-family:'IS',Georgia,serif;fill:{t['ink']};}}
.sans{{font-family:'GS','Segoe UI',Helvetica,Arial,sans-serif;fill:{t['muted']};}}
.ink{{fill:{t['ink']};}}
.rise{{opacity:0;transform:translateY(22px);animation:rise 1s {ease} forwards;}}
@keyframes rise{{to{{opacity:1;transform:none}}}}
.pulse{{animation:pulse 2.4s ease-in-out infinite;}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}
@media (prefers-reduced-motion: reduce){{.rise,.pulse{{animation:none;opacity:1;transform:none}}}}
"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
         "<title>Juan Esteban Vargas — Full stack developer</title>",
         f"<style>{css}</style>",
         ]  # sin fondo propio: se funde con el de GitHub

    # Partículas: entrada desde el caos y luego ciclo infinito.
    for name, subset, color, width in (("i", ink, t["dot"], 2.9), ("a", accent, t["accent"], 3.6)):
        period, values, kt, ks = animate_d(clouds, subset)
        o.append(
            f'<path d="{path_d(start[subset])}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round">'
            f'<animate id="intro{name}" attributeName="d" dur="1.8s" fill="freeze" calcMode="spline" keyTimes="0;1" '
            f'keySplines=".16 1 .3 1" values="{path_d(start[subset])};{path_d(clouds[0][subset])}"/>'
            f'<animate attributeName="d" begin="intro{name}.end" dur="{period:.2f}s" repeatCount="indefinite" '
            f'calcMode="spline" keyTimes="{kt}" keySplines="{ks}" values="{values}"/></path>')

    # Rótulo de cada estado, sincronizado con el ciclo.
    k = len(labels)
    period = k * (HOLD + MOVE)
    for i, label in enumerate(labels):
        on0 = i * (HOLD + MOVE)
        pts = [0, max(on0 - .01, 0), on0, on0 + HOLD, min(on0 + HOLD + .3, period), period]
        vals = ["0", "0", "1", "1", "0", "0"]
        if i == 0:
            pts, vals = [0, HOLD, HOLD + .3, period], ["1", "1", "0", "0"]
        kt = ";".join(f"{p / period:.4f}" for p in pts)
        first_visible = "1" if i == 0 else "0"
        o.append(f'<text class="sans" x="{FX}" y="{FY + FIELD + 30}" font-size="13" letter-spacing="1.6" '
                 f'style="fill:{t["accent"]}" opacity="{first_visible}">{escape(label.upper())}'
                 f'<animate attributeName="opacity" begin="1.8s" dur="{period:.2f}s" repeatCount="indefinite" '
                 f'keyTimes="{kt}" values="{";".join(vals)}"/></text>')

    # Ficha a la derecha.
    x0, x1 = 640, 1160
    o.append(f'<text class="serif rise" x="{x0 - 4}" y="168" font-size="88" letter-spacing="-2">{NAME[0]}</text>')
    o.append(f'<text class="serif rise" style="animation-delay:.1s" x="{x0 - 4}" y="252" font-size="88" '
             f'letter-spacing="-2">{NAME[1]}</text>')
    o.append(f'<text class="sans ink rise" style="animation-delay:.25s" x="{x0}" y="298" font-size="19">{escape(ROLE)}</text>')
    y = 352
    for i, (k_, v) in enumerate(ROWS):
        delay = .4 + i * .07
        o.append(f'<g class="rise" style="animation-delay:{delay:.2f}s">'
                 f'<line x1="{x0}" y1="{y - 20}" x2="{x1}" y2="{y - 20}" stroke="{t["line"]}"/>'
                 f'<text class="sans" x="{x0}" y="{y}" font-size="15">{k_}</text>'
                 f'<text class="sans ink" x="{x1}" y="{y}" font-size="15" text-anchor="end">{escape(v)}</text></g>')
        y += 34
    o.append(f'<line x1="{x0}" y1="{y - 20}" x2="{x1}" y2="{y - 20}" stroke="{t["line"]}"/>')
    o.append(f'<g class="rise" style="animation-delay:.9s"><circle class="pulse" cx="{x0 + 5}" cy="{y + 21}" r="5" '
             f'fill="{t["accent"]}"/><text class="sans ink" x="{x0 + 20}" y="{y + 26}" font-size="15">{escape(STATUS)}</text></g>')
    o.append("</svg>")
    return "".join(o)


def main():
    global N, PORTRAIT_GAMMA
    for theme in BANNER_THEMES:
        N, PORTRAIT_GAMMA = THEMES[theme]["n"], THEMES[theme]["gamma"]
        rng = np.random.default_rng(SEED)
        labels, clouds, start = build_states(rng, invert=theme == "light")
        accent_mask = rng.random(N) < ACCENT_SHARE
        svg = render(theme, labels, clouds, start, accent_mask)
        out = ASSETS / f"banner-{theme}.svg"
        out.write_text(svg, encoding="utf-8")
        print(out.name, f"{len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
