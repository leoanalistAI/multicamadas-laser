"""Carregamento na resolução de trabalho e fatiamento em níveis."""
import cv2
import numpy as np
from PIL import Image

SEMENTE = 0  # k-means sempre igual: preview e exportação dão o mesmo fatiamento


def redimensionar(rgb, largura_mm, px_mm):
    img = Image.fromarray(rgb)
    w = int(round(largura_mm * px_mm))
    h = int(round(img.height * w / img.width))
    img = img.resize((w, h), Image.LANCZOS)
    return np.array(img)


def carregar(caminho, largura_mm, px_mm):
    return redimensionar(np.array(Image.open(caminho).convert("RGB")), largura_mm, px_mm)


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
    cv2.setRNGSeed(SEMENTE)
    _, _, centros = cv2.kmeans(amostra, n, None, crit, 5, cv2.KMEANS_PP_CENTERS)
    centros = np.sort(centros.ravel())
    cortes = (centros[:-1] + centros[1:]) / 2
    return np.digitize(prof, cortes)  # 0..n-1
