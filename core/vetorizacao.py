"""Vetorização: máscara -> contornos em mm -> SVG pro laser."""
import cv2
import numpy as np

COR_CORTE = "#ff0000"
COR_MARCACAO = "#0000ff"
COR_GRAVACAO = "#000000"


def aneis(mask, px_mm, eps=0.6):
    """Contornos fechados da máscara, em mm.
    Devolve lista de (pontos Nx2, indice_do_pai): pai -1 = contorno externo,
    senão é um furo dentro do contorno de índice pai (índices desta lista)."""
    pad = np.pad(mask.astype(np.uint8), 2)
    cont, hier = cv2.findContours(pad, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    saida, novo_idx = [], {}
    for i, c in enumerate(cont):
        c = cv2.approxPolyDP(c, eps, True).reshape(-1, 2).astype(float)
        if len(c) < 3:
            continue
        c = (c - 2) / px_mm
        novo_idx[i] = len(saida)
        saida.append((c, int(hier[0][i][3])))
    return [(c, novo_idx.get(pai, -1) if pai >= 0 else -1) for c, pai in saida]


def caminho_d(pontos):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pontos) + " Z"


def contornos(mask, px_mm):
    return [caminho_d(c) for c, _ in aneis(mask, px_mm)]


def comprimento_mm(lista_aneis):
    """Soma dos perímetros (contornos fechados), em mm."""
    total = 0.0
    for c, _ in lista_aneis:
        total += float(np.linalg.norm(np.roll(c, -1, axis=0) - c, axis=1).sum())
    return total


def poligonos(mask, px_mm, eps=0.6):
    """Polígonos com furos, pra desenhar na tela e extrudar no 3D.
    [{"e": [[x, y], ...], "f": [[[x, y], ...], ...]}]"""
    lista = aneis(mask, px_mm, eps)
    pols = {i: {"e": np.round(c, 2).tolist(), "f": []} for i, (c, pai) in enumerate(lista) if pai < 0}
    for c, pai in lista:
        if pai >= 0 and pai in pols:
            pols[pai]["f"].append(np.round(c, 2).tolist())
    return list(pols.values())


def svg_texto(mask, px_mm, rotulo, espessura, guia=None):
    """Devolve (svg, nº de contornos de corte, comprimento de corte em mm)."""
    h, w = mask.shape
    an = aneis(mask, px_mm)
    d = [caminho_d(c) for c, _ in an]
    g = contornos(guia, px_mm) if guia is not None and guia.any() else []
    W, H = w / px_mm, h / px_mm
    linha_guia = (f'\n  <path d="{" ".join(g)}" fill="none" stroke="{COR_MARCACAO}" stroke-width="0.1"/>'
                  if g else "")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" viewBox="0 0 {W:.2f} {H:.2f}">
  <!-- {rotulo} | material {espessura} mm | vermelho = corte, azul = marcação leve (onde colar as peças avulsas da camada da frente), preto = gravação -->
  <path d="{' '.join(d)}" fill="none" stroke="{COR_CORTE}" stroke-width="0.1" fill-rule="evenodd"/>{linha_guia}
  <text x="{3:.1f}" y="{H - 3:.1f}" font-family="Arial" font-size="3" fill="{COR_GRAVACAO}">{rotulo}</text>
</svg>
'''
    return svg, len(d), comprimento_mm(an)


def para_svg(mask, px_mm, caminho, rotulo, espessura, guia=None):
    svg, n, _ = svg_texto(mask, px_mm, rotulo, espessura, guia)
    with open(caminho, "w") as f:
        f.write(svg)
    return n
