"""Servidor local do Multicamadas. Rode: python -m backend.main"""
import argparse
import hashlib
import io
import os
import re
import threading
import time
import webbrowser
from contextlib import asynccontextmanager
from typing import Optional

import numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel

from core.params import PRESETS, Parametros

from . import estado, exportar, servico

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dist")
LADO_MAX = 4096  # imagens maiores são reduzidas na entrada


@asynccontextmanager
async def ciclo(app):
    estado.modelo.iniciar()  # carrega o modelo de IA uma vez, sem travar a subida
    yield


app = FastAPI(title="Multicamadas", lifespan=ciclo)


@app.exception_handler(servico.ErroApp)
async def erro_app(_, e: servico.ErroApp):
    return JSONResponse({"erro": e.mensagem}, status_code=e.status)


class Pedido(BaseModel):
    imagem_id: str
    crop: Optional[list[float]] = None  # [x, y, w, h] em fração 0..1
    params: dict = {}
    cores: Optional[list[str]] = None
    nome: str = "quadro"


def _crop(c):
    if not c:
        return None
    if (len(c) != 4 or not all(0 <= v <= 1 for v in c) or c[2] <= 0.01 or c[3] <= 0.01
            or c[0] + c[2] > 1.001 or c[1] + c[3] > 1.001):
        raise servico.ErroApp("Recorte inválido")
    return c


@app.get("/api/saude")
def saude():
    m = estado.modelo
    return {"ia": m.estado, "motivo": m.motivo}


@app.get("/api/presets")
def presets():
    return {"presets": PRESETS, "padrao": Parametros().para_dict(), "limites": servico.LIMITES}


@app.post("/api/imagem")
def enviar_imagem(arquivo: UploadFile = File(...)):
    dados = arquivo.file.read()
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(dados))).convert("RGB")
    except Exception:
        raise servico.ErroApp("Não consegui abrir esse arquivo como imagem.")
    original = img.size
    if max(img.size) > LADO_MAX:
        img.thumbnail((LADO_MAX, LADO_MAX), Image.LANCZOS)
    iid = hashlib.sha1(dados).hexdigest()[:16]
    estado.imagens.put(iid, {"rgb": np.array(img), "nome": arquivo.filename or "imagem"})
    return {"id": iid, "largura": img.width, "altura": img.height,
            "largura_original": original[0], "altura_original": original[1]}


@app.post("/api/preview")
def preview(p: Pedido):
    t = time.time()
    params = servico.validar(p.params)
    r = servico.calcular(p.imagem_id, _crop(p.crop), params, servico.px_mm_preview(params.largura, params.min_detalhe))
    resp = servico.resposta_preview(r)
    rgb_prep, recortou = servico.preparado(p.imagem_id, _crop(p.crop), params.detectar_fundo)
    resp["recorte_fundo"] = recortou
    # pixels reais da imagem: o recorte de fundo liso acrescenta borda, que não conta como resolução
    img = estado.imagens.get(p.imagem_id)["rgb"]
    fx, fy = (p.crop[2], p.crop[3]) if p.crop else (1, 1)
    resp["px_fonte"] = [min(rgb_prep.shape[1], round(img.shape[1] * fx)), min(rgb_prep.shape[0], round(img.shape[0] * fy))]
    resp["tempo_ms"] = int((time.time() - t) * 1000)
    return resp


@app.post("/api/exportar")
def exportar_iniciar(p: Pedido):
    params = servico.validar(p.params)
    if estado.imagens.get(p.imagem_id) is None:
        raise servico.ErroApp("Imagem não encontrada. Envie a imagem de novo.", 404)
    if p.cores and not all(re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in p.cores):
        raise servico.ErroApp("Cor inválida")
    job = exportar.iniciar(p.imagem_id, _crop(p.crop), params, p.cores, p.nome)
    return {"id": job["id"]}


def _job(jid):
    job = estado.jobs.get(jid)
    if job is None:
        raise servico.ErroApp("Exportação não encontrada", 404)
    return job


@app.get("/api/exportar/{jid}")
def exportar_estado(jid: str):
    job = _job(jid)
    return {k: job[k] for k in ("id", "estado", "progresso", "etapa", "erro", "resumo")}


@app.get("/api/exportar/{jid}/zip")
def exportar_zip(jid: str):
    job = _job(jid)
    if job["estado"] != "pronto":
        raise servico.ErroApp("A exportação ainda não terminou", 409)
    nome = re.sub(r"[^\w\-]+", "_", job["nome"]).strip("_") or "quadro"
    return Response(job["zip"], media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{nome}_camadas.zip"'})


if os.path.isdir(DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(DIST, "assets")), name="assets")

    @app.get("/{resto:path}", include_in_schema=False)
    def pagina(resto: str):
        arq = os.path.normpath(os.path.join(DIST, resto))
        if resto and arq.startswith(DIST) and os.path.isfile(arq):
            return FileResponse(arq)
        return FileResponse(os.path.join(DIST, "index.html"))


def main():
    import uvicorn
    a = argparse.ArgumentParser(description="Multicamadas: app local")
    a.add_argument("--porta", type=int, default=8765)
    a.add_argument("--sem-navegador", action="store_true")
    args = a.parse_args()
    url = f"http://127.0.0.1:{args.porta}"
    if not args.sem_navegador:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    print(f"\n  Multicamadas rodando em {url}\n  Feche esta janela para encerrar.\n")
    uvicorn.run(app, host="127.0.0.1", port=args.porta, log_level="warning")


if __name__ == "__main__":
    main()
