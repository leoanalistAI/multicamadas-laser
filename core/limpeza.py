"""Limpeza pro laser: detalhe mínimo, ilhas, peças avulsas, pontes, furinhos."""
import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi


def moldura_mask(shape, borda_px):
    m = np.zeros(shape, bool)
    if borda_px <= 0:  # sem moldura ([-0:] pegaria a imagem inteira)
        return m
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
