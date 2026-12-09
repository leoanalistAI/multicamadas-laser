"""Preview do quadro montado, grade de camadas e paletas."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def preview(camadas, tons, visiveis=None, escala=1.0):
    """Simulação do quadro empilhado, com sombra entre camadas.
    escala: 1.0 = 8 px/mm (sombra de 6 px). Passe px_mm / 8 em outras resoluções."""
    h, w = camadas[0].shape
    desfoque = 6 * escala
    desloc = max(1, int(round(6 * escala)))
    base = Image.new("RGB", (w, h), (30, 30, 30))
    for i, m in enumerate(camadas):
        if visiveis is not None and not visiveis[i]:
            continue
        sombra = Image.fromarray((m * 160).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(desfoque))
        sombra = Image.fromarray(np.roll(np.array(sombra), (desloc, desloc), (0, 1)))
        base.paste((0, 0, 0), mask=sombra)
        base.paste(tuple(tons[i]), mask=Image.fromarray((m * 255).astype(np.uint8)))
    return base


def cores_reais(rgb, nivel, n):
    """Cor mediana da imagem em cada faixa (pra pintar/imprimir as camadas)."""
    cores = []
    for k in range(n):
        px = rgb[nivel == k]
        cores.append(tuple(int(v) for v in np.median(px, 0)) if len(px) else (128, 128, 128))
    return cores


def grid(camadas):
    h, w = camadas[0].shape
    s = 0.25
    tw, th = int(w * s), int(h * s)
    cols = min(3, len(camadas))
    rows = -(-len(camadas) // cols)
    g = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 30) + 10), "white")
    dr = ImageDraw.Draw(g)
    for i, m in enumerate(camadas):
        t = Image.fromarray(np.where(m, 60, 235).astype(np.uint8)).resize((tw, th))
        x, y = 10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 30)
        g.paste(t, (x, y + 20))
        dr.text((x, y + 4), f"Camada {i + 1:02d}", fill="black")
    return g


def paleta(n):
    a, b = np.array([236, 214, 178]), np.array([92, 58, 32])  # madeira clara -> escura
    return [tuple(int(v) for v in a + (b - a) * i / max(1, n - 1)) for i in range(n)]


def hex_para_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_para_hex(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)
