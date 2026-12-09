"""Imagens sintéticas de teste: uma paisagem (cena cheia) e uma figura em fundo liso."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def paisagem(w=1400, h=1000):
    y = np.linspace(0, 1, h)[:, None]
    ceu = np.dstack([255 - 60 * y, 235 - 90 * y, 200 - 40 * y]) * np.ones((1, w, 1))
    img = Image.fromarray(ceu.astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.ellipse([w * .62, h * .12, w * .78, h * .12 + w * .16], fill=(255, 250, 225))
    rng = np.random.default_rng(7)
    xs = np.arange(w)
    for i, tom in enumerate([190, 150, 110, 70, 35]):
        base = h * (0.42 + 0.11 * i)
        onda = sum(rng.uniform(15, 60) * np.sin(xs / rng.uniform(60, 260) + rng.uniform(0, 6)) for _ in range(3))
        pts = [(0, h)] + [(int(x), float(base + onda[x])) for x in xs] + [(w, h)]
        d.polygon(pts, fill=(tom, int(tom * .95), int(tom * .85)))
        if i >= 2:  # árvores: viram detalhes finos e ilhas
            for _ in range(6):
                x = int(rng.uniform(40, w - 40)); yb = base + onda[x]
                alt = rng.uniform(60, 150)
                d.polygon([(x - 22, yb + 5), (x, yb - alt), (x + 22, yb + 5)], fill=(tom - 25,) * 3)
    for _ in range(5):  # pássaros soltos no céu: ilhas pequenas e avulsas
        x, yy, r = rng.uniform(80, w * .55), rng.uniform(60, h * .3), rng.uniform(6, 30)
        d.ellipse([x - r * 2, yy - r, x + r * 2, yy + r], fill=(60, 55, 50))
    return img.filter(ImageFilter.GaussianBlur(1.2))


def figura(w=1000, h=1200):
    img = Image.new("RGB", (w, h), (250, 250, 248))
    d = ImageDraw.Draw(img)
    cx = w // 2
    d.ellipse([cx - 230, 620, cx + 230, 1100], fill=(205, 120, 70))      # corpo
    d.ellipse([cx - 170, 700, cx + 170, 1020], fill=(235, 200, 160))     # barriga
    d.ellipse([cx - 200, 260, cx + 200, 680], fill=(180, 100, 60))       # cabeça
    d.polygon([(cx - 190, 380), (cx - 150, 190), (cx - 60, 300)], fill=(120, 65, 40))  # orelhas
    d.polygon([(cx + 190, 380), (cx + 150, 190), (cx + 60, 300)], fill=(120, 65, 40))
    d.ellipse([cx - 110, 400, cx - 50, 470], fill=(25, 20, 20))          # olhos
    d.ellipse([cx + 50, 400, cx + 110, 470], fill=(25, 20, 20))
    d.ellipse([cx - 95, 412, cx - 75, 432], fill=(250, 250, 250))
    d.ellipse([cx + 65, 412, cx + 85, 432], fill=(250, 250, 250))
    d.ellipse([cx - 35, 500, cx + 35, 550], fill=(60, 30, 30))           # focinho
    d.arc([cx - 80, 520, cx + 80, 620], 20, 160, fill=(60, 30, 30), width=8)
    d.ellipse([cx - 330, 900, cx - 250, 960], fill=(90, 60, 40))         # bolinha solta
    return img.filter(ImageFilter.GaussianBlur(1.0))


def gerar(pasta):
    os.makedirs(pasta, exist_ok=True)
    a, b = os.path.join(pasta, "paisagem.png"), os.path.join(pasta, "figura.png")
    paisagem().save(a)
    figura().save(b)
    return a, b


if __name__ == "__main__":
    print(*gerar(sys.argv[1] if len(sys.argv) > 1 else "testes/imagens"), sep="\n")
