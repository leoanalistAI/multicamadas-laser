"""O fluxo completo em estágios, pra o app poder guardar em cache o que é lento.

  preparar()  -> recorte do usuário + recorte automático de fundo liso (1x por imagem)
  profundidade_bruta() (em profundidade.py) -> IA, 1x por imagem
  fatiar()    -> tudo que depende dos sliders (roda a cada ajuste)
"""
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage as ndi

from .fatiamento import niveis, redimensionar
from .fundo import detectar_fundo, recortar
from .limpeza import ancorar_ilhas, ilhas_avulsas, limpar, moldura_mask
from .params import Parametros
from .profundidade import ajustar_profundidade, mapa_profundidade


@dataclass
class Resultado:
    rgb: np.ndarray                 # imagem na resolução de trabalho
    nivel: np.ndarray               # 0..n-1 por pixel
    camadas: list                   # máscaras bool, 0 = fundo
    avulsas: list                   # máscara das peças avulsas de cada camada
    removidas: list                 # ilhas pequenas removidas por camada
    extras: list                    # nº de avulsas (ou de pontes) por camada
    perdido: list                   # fração do desenho da camada apagada na limpeza
    px_mm: float
    fundo_liso: bool                # fundo liso detectado na resolução de trabalho
    params: Parametros = field(default_factory=Parametros)

    @property
    def tamanho_mm(self):
        h, w = self.nivel.shape
        return w / self.px_mm, h / self.px_mm

    def guia(self, k):
        """Marcação azul da camada k: contorno das avulsas da camada da frente."""
        return self.avulsas[k + 1] if k + 1 < len(self.camadas) else None

    def n_pecas(self, k):
        return int(ndi.label(self.camadas[k], structure=np.ones((3, 3)))[1])


def preparar(bruto, crop=None, detectar=True):
    """crop = (x, y, w, h) em fração 0..1 da imagem. Devolve (rgb, houve_recorte_de_fundo)."""
    if crop is not None:
        H, W = bruto.shape[:2]
        x, y, w, h = crop
        x0, y0 = int(round(x * W)), int(round(y * H))
        x1, y1 = int(round((x + w) * W)), int(round((y + h) * H))
        x0, y0 = max(0, min(W - 2, x0)), max(0, min(H - 2, y0))
        bruto = bruto[y0:max(y0 + 2, min(H, y1)), x0:max(x0 + 2, min(W, x1))]
    if detectar:
        f0 = detectar_fundo(bruto)
        if f0 is not None and (~f0).any():
            return np.ascontiguousarray(recortar(bruto, f0)), True
    return np.ascontiguousarray(bruto), False


def fatiar(rgb_prep, p: Parametros, px_mm, prof_bruta=None, modelo=None, progresso=None):
    """Da imagem preparada até as máscaras finais de cada camada.
    prof_bruta: saída do modelo já em cache (modo ia). Sem ela, roda o modelo aqui."""
    avisar = progresso or (lambda fr, etapa: None)
    rgb = redimensionar(rgb_prep, p.largura, px_mm)
    fundo = detectar_fundo(rgb) if p.detectar_fundo else None
    avisar(0.05, "Calculando profundidade")
    prof_ia = ajustar_profundidade(prof_bruta, rgb.shape) if (p.modo == "ia" and prof_bruta is not None) else None
    prof = mapa_profundidade(rgb, p.inverter, p.modo, p.mistura, prof=prof_ia, modelo=modelo)
    avisar(0.15, "Separando camadas")
    nivel = niveis(prof, p.camadas, fundo)
    mold = moldura_mask(nivel.shape, int(p.moldura * px_mm))
    min_px = max(3, int(p.min_detalhe * px_mm) | 1)
    area_px = p.ilha_min * px_mm ** 2
    ponte_px = max(2, int(p.ponte * px_mm))

    camadas, avulsas, removidas, extras, perdido = [], [], [], [], []
    for k in range(p.camadas):
        avisar(0.15 + 0.85 * k / p.camadas, f"Limpando camada {k + 1} de {p.camadas}")
        bruta = nivel >= k  # tudo que está daqui pra frente
        m = limpar(bruta, min_px) if k else np.ones_like(bruta)
        if k and len(camadas):
            m &= camadas[-1]  # nunca ter material sem apoio atrás
        if p.pontes:
            m, rem, extra = ancorar_ilhas(m, mold, area_px, ponte_px)
            av = np.zeros_like(m)
        else:
            m, av, rem, extra = ilhas_avulsas(m, mold, area_px)
        camadas.append(m)
        avulsas.append(av)
        removidas.append(rem)
        extras.append(extra)
        total = int(bruta.sum())
        perdido.append(float((bruta & ~m).sum() / total) if k and total else 0.0)
    avisar(1.0, "Camadas prontas")
    return Resultado(rgb, nivel, camadas, avulsas, removidas, extras, perdido, px_mm,
                     fundo is not None, p)
