"""Exportação em resolução cheia: roda em thread e informa o progresso."""
import io
import threading
import uuid
import zipfile

from core.params import PX_MM_EXPORTAR
from core.preview import cores_reais, grid, hex_para_rgb, preview, rgb_para_hex
from core.vetorizacao import svg_texto

from . import estado, servico
from .guia_pdf import gerar_guia


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def montar_zip(r, cores, avisar, nome="quadro"):
    """Devolve (bytes do zip, resumo). Função pura sobre o Resultado."""
    n = len(r.camadas)
    p = r.params
    camadas = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for k in range(n):
            avisar(0.70 + 0.2 * k / n, f"Vetorizando camada {k + 1} de {n}")
            svg, _, _ = svg_texto(r.camadas[k], r.px_mm, f"C{k + 1:02d}/{n:02d}", p.espessura, r.guia(k))
            zf.writestr(f"camada_{k + 1:02d}.svg", svg)
            camadas.append(servico.resumo_camada(r, k))
        avisar(0.92, "Gerando preview")
        tons = [hex_para_rgb(c) for c in cores] if cores and len(cores) == n else cores_reais(r.rgb, r.nivel, n)
        zf.writestr("preview.png", _png(preview(r.camadas, tons)))
        zf.writestr("camadas_grid.png", _png(grid(r.camadas)))
        resumo = {"camadas": camadas, "indicadores": servico.indicadores(r, camadas)}
        avisar(0.96, "Montando o guia em PDF")
        hexes = [rgb_para_hex(t) for t in tons]
        zf.writestr("guia_montagem.pdf", gerar_guia(r, hexes, resumo, nome))
    return buf.getvalue(), resumo


def _rodar(job, imagem_id, crop, p, cores, nome):
    def avisar(fr, etapa):
        job["progresso"], job["etapa"] = int(fr * 100), etapa

    try:
        avisar(0.02, "Preparando imagem")
        r = servico.calcular(imagem_id, crop, p, PX_MM_EXPORTAR,
                             progresso=lambda fr, e: avisar(0.05 + 0.65 * fr, e))
        job["zip"], job["resumo"] = montar_zip(r, cores, avisar, nome)
        avisar(1.0, "Pronto")
        job["estado"] = "pronto"
    except servico.ErroApp as e:
        job.update(estado="erro", erro=e.mensagem)
    except Exception as e:
        job.update(estado="erro", erro=f"Falha na exportação: {e}")


def iniciar(imagem_id, crop, p, cores, nome):
    jid = uuid.uuid4().hex[:12]
    job = {"id": jid, "estado": "rodando", "progresso": 0, "etapa": "Na fila", "erro": None,
           "zip": None, "resumo": None, "nome": nome}
    estado.jobs.put(jid, job)
    threading.Thread(target=_rodar, args=(job, imagem_id, crop, p, cores, nome), daemon=True).start()
    return job
