"""Detecção de fundo liso e recorte da figura."""
import cv2
import numpy as np
from scipy import ndimage as ndi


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
