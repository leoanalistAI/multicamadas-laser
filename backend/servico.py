"""Liga o core ao app: cache dos passos lentos e montagem das respostas."""
import base64
import io

import numpy as np
from PIL import Image

from core.params import PX_MM_PREVIEW, Parametros
from core.pipeline import Resultado, fatiar, preparar
from core.preview import cores_reais, paleta, rgb_para_hex
from core.profundidade import profundidade_bruta
from core.vetorizacao import aneis, comprimento_mm, poligonos

from . import estado

LIMITES = {  # (mín, máx) do que a interface pode pedir
    "camadas": (2, 12), "largura": (50, 1200), "espessura": (0.5, 20), "moldura": (2, 60),
    "min_detalhe": (0.3, 6), "ilha_min": (0, 400), "ponte": (0.5, 10), "mistura": (0, 1),
}


class ErroApp(Exception):
    def __init__(self, mensagem, status=400):
        super().__init__(mensagem)
        self.mensagem, self.status = mensagem, status


def validar(d) -> Parametros:
    p = Parametros.de_dict(d or {})
    for nome, (a, b) in LIMITES.items():
        v = getattr(p, nome)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise ErroApp(f"Parâmetro inválido: {nome}")
        setattr(p, nome, type(getattr(Parametros(), nome))(min(b, max(a, v))))
    if p.modo not in ("tom", "ia"):
        raise ErroApp("Modo inválido")
    return p


def _chave(imagem_id, crop, detectar):
    return imagem_id, tuple(round(float(v), 5) for v in crop) if crop else None, bool(detectar)


def preparado(imagem_id, crop, detectar):
    k = _chave(imagem_id, crop, detectar)
    v = estado.preparados.get(k)
    if v is None:
        img = estado.imagens.get(imagem_id)
        if img is None:
            raise ErroApp("Imagem não encontrada. Envie a imagem de novo.", 404)
        v = preparar(img["rgb"], crop, detectar)
        estado.preparados.put(k, v)
    return v


def profundidade(imagem_id, crop, detectar, rgb_prep):
    """Saída do modelo de IA: calculada uma vez por imagem/recorte."""
    k = _chave(imagem_id, crop, detectar)
    v = estado.profundidades.get(k)
    if v is None:
        m = estado.modelo
        if not m.pronto.wait(timeout=600):
            raise ErroApp("O modelo de IA ainda está carregando. Tente de novo em instantes.", 503)
        if m.estado != "pronto":
            raise ErroApp(f"Modo IA indisponível: {m.motivo}", 409)
        with m.trava:
            v = estado.profundidades.get(k)
            if v is None:
                v = profundidade_bruta(rgb_prep, m.pipe)
                estado.profundidades.put(k, v)
    return v


def calcular(imagem_id, crop, p: Parametros, px_mm, progresso=None) -> Resultado:
    rgb_prep, _ = preparado(imagem_id, crop, p.detectar_fundo)
    prof = profundidade(imagem_id, crop, p.detectar_fundo, rgb_prep) if p.modo == "ia" else None
    with estado.trava_calculo:
        return fatiar(rgb_prep, p, px_mm, prof_bruta=prof, progresso=progresso)


def px_mm_preview(largura, min_detalhe=1.5):
    """3 px/mm; sobe até 5 quando o detalhe mínimo é fino, senão o preview
    (que não trabalha com menos de 3 px) mostraria mais perda do que a exportação."""
    alvo = min(5.0, max(PX_MM_PREVIEW, 3.2 / min_detalhe))
    return min(alvo, 1200.0 / largura)


def _png_mascara(m):
    """PNG branco com alfa = máscara (o navegador pinta com a cor da camada)."""
    la = np.dstack([np.full(m.shape, 255, np.uint8), m.astype(np.uint8) * 255])
    buf = io.BytesIO()
    Image.fromarray(la, "LA").save(buf, "PNG", optimize=False, compress_level=3)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def resumo_camada(r: Resultado, k):
    """Números de uma camada (iguais no preview e na exportação, só muda a resolução)."""
    p = r.params
    corte = comprimento_mm(aneis(r.camadas[k], r.px_mm))
    return {
        "indice": k,
        "pecas": r.n_pecas(k),
        "avulsas": 0 if p.pontes else r.extras[k],
        "pontes": r.extras[k] if p.pontes else 0,
        "removidas": r.removidas[k],
        "perdido": round(r.perdido[k], 4),
        "alerta": r.removidas[k] > 0 or r.perdido[k] > 0.08,
        "corte_mm": round(corte, 1),
    }


def indicadores(r: Resultado, camadas):
    W, H = r.tamanho_mm
    return {
        "largura_mm": round(W, 1), "altura_mm": round(H, 1),
        "profundidade_mm": round(r.params.camadas * r.params.espessura, 2),
        "pecas": sum(c["pecas"] for c in camadas),
        "avulsas": sum(c["avulsas"] for c in camadas),
        "removidas": sum(c["removidas"] for c in camadas),
        "corte_m": round(sum(c["corte_mm"] for c in camadas) / 1000, 2),
        "fundo_liso": r.fundo_liso, "px_mm": round(r.px_mm, 2),
    }


def resposta_preview(r: Resultado):
    n = len(r.camadas)
    reais, madeira = cores_reais(r.rgb, r.nivel, n), paleta(n)
    camadas = []
    for k in range(n):
        c = resumo_camada(r, k)
        g = r.guia(k)
        c.update(
            mascara=_png_mascara(r.camadas[k]),
            poligonos=poligonos(r.camadas[k], r.px_mm),
            marcacao=poligonos(g, r.px_mm) if g is not None and g.any() else [],
            cor_imagem=rgb_para_hex(reais[k]), cor_madeira=rgb_para_hex(madeira[k]),
        )
        camadas.append(c)
    h, w = r.nivel.shape
    return {"camadas": camadas, "indicadores": indicadores(r, camadas), "px": [w, h],
            "params": r.params.para_dict()}
