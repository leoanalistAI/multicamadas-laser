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

Dependências: pip install -r requirements.txt  (modo ia: requirements-ia.txt)
A lógica mora em core/; este arquivo é só a linha de comando.
Para a interface visual: start.bat
"""
import argparse
import os
import zipfile

import numpy as np
from PIL import Image

from core.fundo import detectar_fundo
from core.params import Parametros
from core.pipeline import fatiar, preparar
from core.preview import cores_reais, grid, paleta, preview
from core.vetorizacao import para_svg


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

    params = Parametros(
        camadas=a.camadas, largura=a.largura, espessura=a.espessura, moldura=a.moldura,
        min_detalhe=a.min_detalhe, ilha_min=a.ilha_min, ponte=a.ponte, pontes=a.pontes,
        inverter=a.inverter, modo=a.modo, mistura=a.mistura, detectar_fundo=not a.sem_fundo)

    bruto = np.array(Image.open(a.imagem).convert("RGB"))
    rgb_prep, recortou = preparar(bruto, detectar=params.detectar_fundo)
    if recortou:
        f0 = detectar_fundo(bruto)
        print(f"Fundo liso detectado ({f0.mean():.0%} da imagem): vai pra camada 1, figura recortada")
        Image.fromarray(rgb_prep).save(os.path.join(out, "_recorte.png"))

    r = fatiar(rgb_prep, params, a.px_mm)

    coluna = "pontes" if a.pontes else "avulsas"
    print(f"{'camada':>7} {'removidas':>10} {coluna:>8}")
    for k in range(a.camadas):
        print(f"{k + 1:>7} {r.removidas[k]:>10} {r.extras[k]:>8}")

    arquivos = []
    for k, m in enumerate(r.camadas):
        arq = os.path.join(out, f"camada_{k + 1:02d}.svg")
        para_svg(m, a.px_mm, arq, f"C{k + 1:02d}/{a.camadas:02d}", a.espessura, r.guia(k))
        arquivos.append(arq)

    preview(r.camadas, paleta(a.camadas)).save(os.path.join(out, "preview.png"))
    preview(r.camadas, cores_reais(r.rgb, r.nivel, a.camadas)).save(os.path.join(out, "preview_cores.png"))
    grid(r.camadas).save(os.path.join(out, "camadas_grid.png"))
    z = os.path.join(out, f"{nome}_camadas.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in arquivos + [os.path.join(out, "preview.png")]:
            zf.write(f, os.path.basename(f))
    W, H = r.tamanho_mm
    print(f"\nQuadro {W:.0f} x {H:.0f} mm, "
          f"{a.camadas} camadas x {a.espessura} mm = {a.camadas * a.espessura:.0f} mm de profundidade")
    print(f"Arquivos em: {out}/")


if __name__ == "__main__":
    main()
