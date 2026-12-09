#!/usr/bin/env python3
"""
multicamadas.py — transforma uma imagem em quadro multicamadas para corte a laser.

Uso:
  python multicamadas.py foto.jpg --camadas 6 --largura 200 --espessura 3

Saída (pasta <nome>_camadas/):
  camada_01.svg ... camada_NN.svg  -> 01 = fundo (inteira), NN = frente
  preview.png                      -> simulação do quadro empilhado
  camadas_grid.png                 -> todas as camadas lado a lado
  <nome>_camadas.zip               -> tudo junto

Ideia: tom claro = longe (fundo), tom escuro = perto (frente). Use --inverter
se a sua imagem for o contrário. Cada camada guarda o material de tudo que
está "dali pra frente", então as camadas de trás são mais cheias e as da
frente mais recortadas.

Dependências: pip install opencv-python numpy scipy pillow
"""
import argparse
import os
import zipfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi


# ----------------------------------------------------------------------------
# 1. Profundidade e fatiamento
# ----------------------------------------------------------------------------
def carregar(caminho, largura_mm, px_mm):
    img = Image.open(caminho).convert("RGB")
    w = int(round(largura_mm * px_mm))
    h = int(round(img.height * w / img.width))
    img = img.resize((w, h), Image.LANCZOS)
    return np.array(img)


def profundidade_ia(rgb):
    """Depth Anything V2 (baixa ~100 MB do Hugging Face na 1ª vez)."""
    from transformers import pipeline
    pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")
    d = pipe(Image.fromarray(rgb))["predicted_depth"].squeeze().detach().numpy()
    d = cv2.resize(d.astype(np.float32), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_CUBIC)
    return (d - d.min()) / (d.max() - d.min() + 1e-6)  # maior = mais perto


def mapa_profundidade(rgb, inverter, modo="tom", mistura=0.25):
    """0 = longe, 1 = perto.
    tom: luminância (paisagem, silhueta). ia: Depth Anything, misturado com o
    tom pra manter traços como olho, cabelo e sombra."""
    cinza = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    cinza = cv2.bilateralFilter(cinza, 9, 40, 9)  # suaviza sem matar borda
    tom = 1.0 - cinza.astype(np.float32) / 255.0  # escuro = perto
    if inverter:
        tom = 1.0 - tom
    if modo == "tom":
        return tom
    prof = profundidade_ia(rgb)
    fundo = prof < np.quantile(prof, 0.02) + 0.08  # fundo não ganha relevo de tom
    return np.where(fundo, prof, (1 - mistura) * prof + mistura * tom)


def detectar_fundo(rgb, tol=18):
    """Fundo liso (branco, cor chapada): cor dominante da borda, conectada à borda.
    Devolve máscara do fundo, ou None se a borda não for uniforme."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    borda = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    ref = np.median(borda, 0)
    perto_borda = np.linalg.norm(borda - ref, axis=1) < tol
    if perto_borda.mean() < 0.85:
        return None  # borda variada = cena, não fundo liso
    parecido = np.linalg.norm(lab - ref, axis=2) < tol
    rot, _ = ndi.label(parecido)
    ids = np.unique(np.concatenate([rot[0], rot[-1], rot[:, 0], rot[:, -1]]))
    fundo = np.isin(rot, ids[ids > 0])
    fundo = ndi.binary_opening(fundo, iterations=2)
    return fundo


def recortar(rgb, fundo, margem=0.06):
    # estende o fundo antes de cortar, pra moldura não comer pé/chapéu encostado na borda
    p = int(max(rgb.shape[:2]) * (margem + 0.04))
    cor = np.median(np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]), 0)
    rgb = cv2.copyMakeBorder(rgb, p, p, p, p, cv2.BORDER_CONSTANT, value=[int(c) for c in cor])
    fundo = np.pad(fundo, p, constant_values=True)
    ys, xs = np.where(~fundo)
    h, w = fundo.shape
    my, mx = int(h * margem), int(w * margem)
    y0, y1 = max(0, ys.min() - my), min(h, ys.max() + my)
    x0, x1 = max(0, xs.min() - mx), min(w, xs.max() + mx)
    return rgb[y0:y1, x0:x1]


def niveis(prof, n, fundo=None):
    """Agrupa a profundidade em n tons reais (k-means 1D), do longe ao perto.
    Com fundo detectado: fundo = camada 0, figura dividida nas n-1 restantes."""
    if fundo is not None and n > 2:
        sub = niveis(prof[~fundo], n - 1) + 1
        out = np.zeros(prof.shape, int)
        out[~fundo] = sub
        return out
    amostra = prof.reshape(-1, 1)[:: max(1, prof.size // 200_000)].astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1e-4)
    _, _, centros = cv2.kmeans(amostra, n, None, crit, 5, cv2.KMEANS_PP_CENTERS)
    centros = np.sort(centros.ravel())
    cortes = (centros[:-1] + centros[1:]) / 2
    return np.digitize(prof, cortes)  # 0..n-1


# ----------------------------------------------------------------------------
# 2. Limpeza pro laser
# ----------------------------------------------------------------------------
def moldura_mask(shape, borda_px):
    m = np.zeros(shape, bool)
    m[:borda_px, :] = m[-borda_px:, :] = True
    m[:, :borda_px] = m[:, -borda_px:] = True
    return m


def limpar(mask, min_px):
    """Remove detalhe menor que o laser/material aguenta."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (min_px, min_px))
    m = mask.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)   # tira fiapos de material
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)  # tira buracos minúsculos
    # suaviza serrilhado antes de vetorizar
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), min_px / 3) > 0.5
    return m


def ilhas_avulsas(mask, moldura, area_min_px):
    """Sem ponte: ilha pequena some, ilha grande vira peça avulsa que é colada
    em cima da camada de trás (que sempre tem material embaixo dela).
    Devolve a máscara limpa e a máscara só das avulsas (pra gravar a marcação)."""
    mask = mask | moldura
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    presos_ids = np.unique(lab[moldura])
    solta = np.ones(n + 1, bool)
    solta[0] = False
    solta[presos_ids] = False
    areas = np.bincount(lab.ravel(), minlength=n + 1)
    pequena = solta & (areas < area_min_px)
    mask &= ~pequena[lab]
    avulsa = (solta & ~pequena)[lab]
    lab2, n2 = ndi.label(~mask)  # furinhos
    if n2:
        a2 = np.bincount(lab2.ravel(), minlength=n2 + 1)
        furo = a2 < area_min_px
        furo[0] = False
        mask |= furo[lab2]
    return mask, avulsa, int(pequena.sum()), int((solta & ~pequena).sum())


def ancorar_ilhas(mask, moldura, area_min_px, ponte_px):
    """Peça solta cai no chão. Pequena: some. Grande: ganha ponte."""
    mask = mask | moldura
    removidas = pontes = 0
    for _ in range(10):
        lab, n = ndi.label(mask, structure=np.ones((3, 3)))
        if n == 0:
            break
        presos_ids = np.unique(lab[moldura & mask])
        solta = np.ones(n + 1, bool)
        solta[0] = False
        solta[presos_ids] = False
        if not solta.any():
            break
        areas = np.bincount(lab.ravel(), minlength=n + 1)
        pequena = solta & (areas < area_min_px)
        removidas += int(pequena.sum())
        mask &= ~pequena[lab]                      # some com as pequenas de uma vez
        grandes = np.flatnonzero(solta & ~pequena)
        if len(grandes) == 0:
            break
        presos = np.isin(lab, presos_ids) & mask
        dist, (iy, ix) = ndi.distance_transform_edt(~presos, return_indices=True)
        img = Image.fromarray(mask.astype(np.uint8) * 255)
        draw = ImageDraw.Draw(img)
        objs = ndi.find_objects(lab)
        for i in grandes:
            sl = objs[i - 1]
            d = np.where(lab[sl] == i, dist[sl], np.inf)
            y, x = np.unravel_index(np.argmin(d), d.shape)
            y, x = y + sl[0].start, x + sl[1].start
            draw.line([(x, y), (ix[y, x], iy[y, x])], fill=255, width=ponte_px)
            pontes += 1
        mask = (np.array(img) > 0) | mask
    # furinhos minúsculos no material (viram ponto queimado): fecha
    lab, n = ndi.label(~mask)
    if n:
        areas = np.bincount(lab.ravel(), minlength=n + 1)
        furo = areas < area_min_px
        furo[0] = False
        mask |= furo[lab]
    return mask, removidas, pontes


# ----------------------------------------------------------------------------
# 3. Vetorização
# ----------------------------------------------------------------------------
def contornos(mask, px_mm):
    pad = np.pad(mask.astype(np.uint8), 2)
    cont, _ = cv2.findContours(pad, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in cont:
        c = cv2.approxPolyDP(c, 0.6, True).reshape(-1, 2).astype(float)
        if len(c) < 3:
            continue
        c = (c - 2) / px_mm
        d.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in c) + " Z")
    return d


def para_svg(mask, px_mm, caminho, rotulo, espessura, guia=None):
    h, w = mask.shape
    d = contornos(mask, px_mm)
    g = contornos(guia, px_mm) if guia is not None and guia.any() else []
    W, H = w / px_mm, h / px_mm
    linha_guia = (f'\n  <path d="{" ".join(g)}" fill="none" stroke="#0000ff" stroke-width="0.1"/>'
                  if g else "")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" viewBox="0 0 {W:.2f} {H:.2f}">
  <!-- {rotulo} | material {espessura} mm | vermelho = corte, azul = marcação leve (onde colar as peças avulsas da camada da frente), preto = gravação -->
  <path d="{' '.join(d)}" fill="none" stroke="#ff0000" stroke-width="0.1" fill-rule="evenodd"/>{linha_guia}
  <text x="{3:.1f}" y="{H - 3:.1f}" font-family="Arial" font-size="3" fill="#000000">{rotulo}</text>
</svg>
'''
    with open(caminho, "w") as f:
        f.write(svg)
    return len(d)


# ----------------------------------------------------------------------------
# 4. Preview
# ----------------------------------------------------------------------------
def preview(camadas, caminho, tons):
    h, w = camadas[0].shape
    base = Image.new("RGB", (w, h), (30, 30, 30))
    for i, m in enumerate(camadas):
        sombra = Image.fromarray((m * 160).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(6))
        sombra = Image.fromarray(np.roll(np.array(sombra), (6, 6), (0, 1)))
        base.paste((0, 0, 0), mask=sombra)
        base.paste(tons[i], mask=Image.fromarray((m * 255).astype(np.uint8)))
    base.save(caminho)


def cores_reais(rgb, nivel, n):
    """Cor mediana da imagem em cada faixa (pra pintar/imprimir as camadas)."""
    cores = []
    for k in range(n):
        px = rgb[nivel == k]
        cores.append(tuple(int(v) for v in np.median(px, 0)) if len(px) else (128, 128, 128))
    return cores


def grid(camadas, caminho):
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
    g.save(caminho)


def paleta(n):
    a, b = np.array([236, 214, 178]), np.array([92, 58, 32])  # madeira clara -> escura
    return [tuple(int(v) for v in a + (b - a) * i / max(1, n - 1)) for i in range(n)]


# ----------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description="Imagem -> quadro multicamadas (SVG)")
    p.add_argument("imagem")
    p.add_argument("--camadas", type=int, default=6)
    p.add_argument("--largura", type=float, default=200, help="largura do quadro em mm")
    p.add_argument("--espessura", type=float, default=3, help="espessura do material em mm")
    p.add_argument("--moldura", type=float, default=10, help="borda em mm")
    p.add_argument("--min-detalhe", type=float, default=1.5, help="menor detalhe em mm")
    p.add_argument("--ilha-min", type=float, default=25, help="ilha menor que isso (mm²) some")
    p.add_argument("--ponte", type=float, default=2, help="largura da ponte em mm")
    p.add_argument("--pontes", action="store_true",
                   help="liga ilhas à moldura com ponte em vez de virarem peça avulsa")
    p.add_argument("--px-mm", type=float, default=8, help="resolução interna")
    p.add_argument("--inverter", action="store_true", help="claro = perto")
    p.add_argument("--modo", choices=["tom", "ia"], default="tom",
                   help="tom = paisagem/silhueta; ia = retrato/pet/objeto (Depth Anything)")
    p.add_argument("--mistura", type=float, default=0.7,
                   help="no modo ia, quanto do tom entra (0 = só relevo)")
    p.add_argument("--sem-fundo", action="store_true",
                   help="não detectar fundo liso (use em paisagem/cena cheia)")
    p.add_argument("--saida")
    a = p.parse_args()

    nome = os.path.splitext(os.path.basename(a.imagem))[0]
    out = a.saida or f"{nome}_camadas"
    os.makedirs(out, exist_ok=True)

    fundo = None
    if not a.sem_fundo:
        bruto = np.array(Image.open(a.imagem).convert("RGB"))
        f0 = detectar_fundo(bruto)
        if f0 is not None:
            print(f"Fundo liso detectado ({f0.mean():.0%} da imagem): vai pra camada 1, figura recortada")
            Image.fromarray(recortar(bruto, f0)).save(os.path.join(out, "_recorte.png"))
            a.imagem = os.path.join(out, "_recorte.png")
    rgb = carregar(a.imagem, a.largura, a.px_mm)
    if not a.sem_fundo:
        fundo = detectar_fundo(rgb)
    nivel = niveis(mapa_profundidade(rgb, a.inverter, a.modo, a.mistura), a.camadas, fundo)
    mold = moldura_mask(nivel.shape, int(a.moldura * a.px_mm))
    min_px = max(3, int(a.min_detalhe * a.px_mm) | 1)
    area_px = a.ilha_min * a.px_mm ** 2
    ponte_px = max(2, int(a.ponte * a.px_mm))

    camadas, avulsas = [], []
    coluna = "pontes" if a.pontes else "avulsas"
    print(f"{'camada':>7} {'removidas':>10} {coluna:>8}")
    for k in range(a.camadas):
        m = nivel >= k  # tudo que está daqui pra frente
        m = limpar(m, min_px) if k else np.ones_like(m)
        if k and len(camadas):
            m &= camadas[-1]  # nunca ter material sem apoio atrás
        if a.pontes:
            m, rem, extra = ancorar_ilhas(m, mold, area_px, ponte_px)
            av = np.zeros_like(m)
        else:
            m, av, rem, extra = ilhas_avulsas(m, mold, area_px)
        camadas.append(m)
        avulsas.append(av)
        print(f"{k + 1:>7} {rem:>10} {extra:>8}")

    arquivos = []
    for k, m in enumerate(camadas):
        guia = avulsas[k + 1] if k + 1 < len(camadas) else None
        arq = os.path.join(out, f"camada_{k + 1:02d}.svg")
        para_svg(m, a.px_mm, arq, f"C{k + 1:02d}/{a.camadas:02d}", a.espessura, guia)
        arquivos.append(arq)

    preview(camadas, os.path.join(out, "preview.png"), paleta(a.camadas))
    preview(camadas, os.path.join(out, "preview_cores.png"), cores_reais(rgb, nivel, a.camadas))
    grid(camadas, os.path.join(out, "camadas_grid.png"))
    z = os.path.join(out, f"{nome}_camadas.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in arquivos + [os.path.join(out, "preview.png")]:
            zf.write(f, os.path.basename(f))
    h, w = nivel.shape
    print(f"\nQuadro {w / a.px_mm:.0f} x {h / a.px_mm:.0f} mm, "
          f"{a.camadas} camadas x {a.espessura} mm = {a.camadas * a.espessura:.0f} mm de profundidade")
    print(f"Arquivos em: {out}/")


if __name__ == "__main__":
    main()
