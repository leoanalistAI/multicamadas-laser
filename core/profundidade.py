"""Mapa de profundidade: tom (luminância) e IA (Depth Anything V2)."""
import cv2
import numpy as np
from PIL import Image

MODELO_IA = "depth-anything/Depth-Anything-V2-Small-hf"


def carregar_modelo():
    """Carrega o Depth Anything V2 (baixa ~100 MB do Hugging Face na 1ª vez).
    Chame uma vez e reaproveite o objeto."""
    from transformers import pipeline
    return pipeline("depth-estimation", model=MODELO_IA)


def profundidade_bruta(rgb, modelo):
    """Saída crua do modelo, na resolução dele. É o passo lento: guarde em cache."""
    d = modelo(Image.fromarray(rgb))["predicted_depth"].squeeze().detach().numpy()
    return d.astype(np.float32)


def ajustar_profundidade(bruta, shape):
    """Redimensiona a saída do modelo pro tamanho de trabalho e normaliza em 0..1."""
    d = cv2.resize(bruta.astype(np.float32), (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC)
    return (d - d.min()) / (d.max() - d.min() + 1e-6)  # maior = mais perto


def profundidade_ia(rgb, modelo=None):
    modelo = modelo or carregar_modelo()
    return ajustar_profundidade(profundidade_bruta(rgb, modelo), rgb.shape)


def mapa_profundidade(rgb, inverter, modo="tom", mistura=0.25, prof=None, modelo=None):
    """0 = longe, 1 = perto.
    tom: luminância (paisagem, silhueta). ia: Depth Anything, misturado com o
    tom pra manter traços como olho, cabelo e sombra.
    prof: profundidade da IA já calculada (0..1, no tamanho de rgb)."""
    cinza = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    cinza = cv2.bilateralFilter(cinza, 9, 40, 9)  # suaviza sem matar borda
    tom = 1.0 - cinza.astype(np.float32) / 255.0  # escuro = perto
    if inverter:
        tom = 1.0 - tom
    if modo == "tom":
        return tom
    if prof is None:
        prof = profundidade_ia(rgb, modelo)
    fundo = prof < np.quantile(prof, 0.02) + 0.08  # fundo não ganha relevo de tom
    return np.where(fundo, prof, (1 - mistura) * prof + mistura * tom)
